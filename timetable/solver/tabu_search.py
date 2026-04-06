from __future__ import annotations

import copy
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from timetable.constraints.hard_checks import pode_alocar as pode_alocar_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao, filtrar_dominio
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.moves import tentar_swap_completo
from timetable.solver.ruin_recriate import (
    RuinRecriateConfig,
    ResultadoRuinRecriate,
    ruin_and_recriate,
)

from timetable.domain.slots import Slot
from timetable.domain.recursos import Recurso
from typing import Union, Literal
from timetable.utils.operator_metrics import (
    OperatorMetricsCollector,
    formatar_alocacao,
    formatar_recurso,
    formatar_slot,
)


OPERADOR_RELOCATE = "relocate"
VARIANTE_RELOCATE_BASE = "tradicional_tabu"
DESCRICAO_RELOCATE = (
    "Move uma aula alocada para outra opcao viavel do dominio, amostrado dentro da Tabu Search."
)

OPERADOR_SWAP = "swap"
VARIANTE_SWAP_BASE = "tradicional_tabu"
DESCRICAO_SWAP = "Troca completa entre duas aulas ja alocadas, amostrada dentro da Tabu Search."

OPERADOR_RUIN = "ruin_recriate"
VARIANTE_RUIN_BASE = "padrao_mrv"
DESCRICAO_RUIN = (
    "Remove subconjunto de aulas e reconstrui tentando melhorar FO e inserir nao alocadas."
)



# ----------------------------
# Tipos / helpers
# ----------------------------

# Key tabu: "não voltar essa aula para essa posição"
TabuKey = Tuple[str, int, int, str]  # (id_aula, dia, periodo, recurso_codigo)

# Estado anterior p/ rollback do relocate
EstadoRelocate = Tuple[Slot, Recurso, str]  # (slot_ant, recurso_ant, prof_ant)

def _pos_key(sol: Solucao, id_aula: str) -> Optional[TabuKey]:
    al = sol.alocacoes.get(id_aula)
    if al is None:
        return None
    return (id_aula, al.slot.dia, al.slot.periodo, al.recurso.codigo)


def _relocate_apply(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    op: OpcaoAlocacao,
    cache: HardCache,
    *,
    checar_regras_de_dominio: bool,
) -> Optional[EstadoRelocate]:
    """
    Aplica relocate preservando professor.
    Retorna estado anterior para rollback; None se não conseguiu.
    """
    al_ant = sol.alocacoes.get(aula.id_aula)
    if al_ant is None:
        return None

    # não muda nada
    if al_ant.slot == op.slot and al_ant.recurso.codigo == op.recurso.codigo:
        return None

    slot_ant: Slot = al_ant.slot
    recurso_ant: Recurso = al_ant.recurso
    prof_ant: str = al_ant.professor

    # remove
    desalocar(sol, problema, aula)

    # checa HARD + regras de domínio
    ok = pode_alocar_hard(
        sol,
        problema,
        aula,
        op.slot,
        op.recurso,
        prof_ant,
        cache,
        checar_regras_de_dominio,
    )
    if not ok:
        # rollback imediato
        alocar(sol, problema, aula, slot_ant, recurso_ant, prof_ant)
        return None

    # confirma
    alocar(sol, problema, aula, op.slot, op.recurso, prof_ant)
    return (slot_ant, recurso_ant, prof_ant)


def _relocate_rollback(
        sol: Solucao,
        problema: Problema,
        aula: Aula,
        estado: EstadoRelocate
    ) -> None:

    """Volta aula para o estado anterior."""
    slot_ant, recurso_ant, prof_ant = estado
    desalocar(sol, problema, aula)
    alocar(sol, problema, aula, slot_ant, recurso_ant, prof_ant)


# ----------------------------
# Resultado
# ----------------------------

@dataclass
class ResultadoTabu:
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final: ResultadoAvaliacao
    avaliacao_best_global: ResultadoAvaliacao
    modo: str

    iters: int
    vizinhanca_avaliada: int
    movimentos_aplicados: int
    melhorias_best_global: int
    ruin_recriate_aplicacoes: int
    ruin_recriate_melhorias_best_global: int
    ruin_recriate_ultima: Optional[ResultadoRuinRecriate] = None



@dataclass(frozen=True)
class AcaoRelocate:
    kind: Literal["rel"]
    aula_id: str
    op: OpcaoAlocacao
    key_volta: TabuKey
    obj: float
    objetivo_antes: float
    duracao_s: float
    slot_antes: Optional[str]
    slot_depois: Optional[str]
    recurso_antes: Optional[str]
    recurso_depois: Optional[str]


@dataclass(frozen=True)
class AcaoSwap:
    kind: Literal["swp"]
    aula_a: str
    aula_b: str
    key_a: TabuKey
    key_b: TabuKey
    obj: float
    objetivo_antes: float
    duracao_s: float
    slot_antes: Optional[str]
    slot_depois: Optional[str]
    recurso_antes: Optional[str]
    recurso_depois: Optional[str]


Acao = Union[AcaoRelocate, AcaoSwap]


def _configurar_modo_tabu(usar_ruin_recriate: bool) -> Tuple[str, str, str, str, str]:
    nome_modo = "tabu_hibrido" if usar_ruin_recriate else "tabu_puro"
    prefixo_log = "[TABU+RR]" if usar_ruin_recriate else "[TABU_PURO]"
    variante_relocate = f"{VARIANTE_RELOCATE_BASE}_{nome_modo}"
    variante_swap = f"{VARIANTE_SWAP_BASE}_{nome_modo}"
    variante_ruin = f"{VARIANTE_RUIN_BASE}_{nome_modo}"
    return nome_modo, prefixo_log, variante_relocate, variante_swap, variante_ruin


# ----------------------------
# Tabu Search
# ----------------------------

def tabu_search(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    iters: int = 200,
    amostras_por_iter: int = 1200,
    tenure: int = 25,
    p_relocate: float = 0.7,
    debug: bool = False,
    debug_intervalo: int = 10,
    checar_regras_de_dominio: bool = True,
    usar_ruin_recriate: bool = True,
    max_iters_sem_melhoria: int = 30,
    ruin_recriate_config: Optional[RuinRecriateConfig] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    rng: Optional[random.Random] = None,
    nome_etapa: Optional[str] = None,
) -> ResultadoTabu:
    """
    Tabu Search (amostrada) usando movimentos:
      - relocate (1 aula -> (slot,recurso) do domínio), preservando professor;
      - swap completo (2 aulas).

    Estratégia:
      - a cada iteração, amostra N candidatos; escolhe o melhor (menor objetivo)
        dentre os não-tabu;
      - aspiração: movimento tabu é permitido se melhora o best_global;
      - aplica o melhor candidato mesmo que NÃO melhore o estado atual (sai de platôs);
      - tabu armazena "voltar para posição anterior" por 'tenure' passos.
    """
    aula_por_id = {a.id_aula: a for a in aulas}
    rng_obj: Any = rng if rng is not None else random
    nome_modo, prefixo_log, variante_relocate, variante_swap, variante_ruin = _configurar_modo_tabu(
        usar_ruin_recriate
    )
    etapa_movimentos = nome_etapa or nome_modo

    # estado atual e melhor global
    aval_atual = avaliador.avaliar(sol)
    aval_inicial = aval_atual
    best_global = aval_atual
    best_sol = copy.deepcopy(sol)  # snapshot da melhor solução encontrada

    # tabu: key -> expira em iteração
    tabu: Dict[TabuKey, int] = {}

    def tabu_ativo(key: TabuKey, it: int) -> bool:
        return tabu.get(key, -1) > it

    def tabu_adicionar(key: TabuKey, it: int) -> None:
        # proíbe até it+tenure
        tabu[key] = it + tenure

    viz_avaliada = 0
    movs_aplicados = 0
    melhoras_best = 0
    ruin_apps = 0
    ruin_melhoras_best = 0
    iters_sem_melhoria = 0
    ultimo_ruin_result: Optional[ResultadoRuinRecriate] = None

    if ruin_recriate_config is None:
        ruin_recriate_config = RuinRecriateConfig(
            fracao_ruina=0.10,
            minimo_ruina=1,
            max_tentativas_por_aula=200,
            priorizar_nao_alocadas=True,
            debug=debug,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )

    for it in range(1, iters + 1):
        tabu = {k: exp for k, exp in tabu.items() if exp >= it}

        ids = list(sol.alocacoes.keys())
        if len(ids) < 2:
            break

        melhor_obj = float("inf")

        melhor_acao: Optional[Acao] = None


        for _ in range(amostras_por_iter):
            viz_avaliada += 1

            if rng_obj.random() < p_relocate:
                # ------ CANDIDATO RELOCATE ------
                a_id = rng_obj.choice(ids)
                aula = aula_por_id.get(a_id)
                if aula is None:
                    continue

                opcoes_estaticas = doms.get(a_id, [])
                if not opcoes_estaticas:
                    continue

                # Filtragem dinâmica: elimina opções trivialmente inviáveis
                al_atual = sol.alocacoes.get(a_id)
                prof_atual = al_atual.professor if al_atual else None
                opcoes = filtrar_dominio(sol, problema, aula, opcoes_estaticas, prof_atual)
                if not opcoes:
                    continue

                op = rng_obj.choice(opcoes)

                key_volta = _pos_key(sol, a_id)
                if key_volta is None:
                    continue

                alocacao_antes = sol.alocacoes.get(a_id)
                slot_antes, recurso_antes = formatar_alocacao(alocacao_antes)
                inicio_tentativa = time.perf_counter()
                # aplica temporariamente
                estado_ant = _relocate_apply(
                    sol, problema, aula, op, cache, checar_regras_de_dominio=checar_regras_de_dominio
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa
                if estado_ant is None:
                    if operator_metrics is not None:
                        operator_metrics.registrar_tentativa(
                            nome_operador=OPERADOR_RELOCATE,
                            variante=variante_relocate,
                            descricao_curta=DESCRICAO_RELOCATE,
                            viavel=False,
                            duracao_s=duracao_tentativa,
                        )
                    continue

                cand = avaliador.avaliar(sol)
                _relocate_rollback(sol, problema, aula, estado_ant)

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_RELOCATE,
                        variante=variante_relocate,
                        descricao_curta=DESCRICAO_RELOCATE,
                        viavel=True,
                        duracao_s=duracao_tentativa,
                        objetivo_antes=aval_atual.objetivo,
                        objetivo_depois=cand.objetivo,
                    )

                # tabu check + aspiração
                eh_tabu = tabu_ativo(key_volta, it)
                if eh_tabu and cand.objetivo >= best_global.objetivo:
                    continue

                if cand.objetivo < melhor_obj:
                    melhor_obj = cand.objetivo
                    # melhor_acao = ("rel", a_id, op, estado_ant, key_volta, cand.objetivo)
                    melhor_acao = AcaoRelocate(
                        kind="rel",
                        aula_id=a_id,
                        op=op,
                        key_volta=key_volta,
                        obj=cand.objetivo,
                        objetivo_antes=aval_atual.objetivo,
                        duracao_s=duracao_tentativa,
                        slot_antes=slot_antes,
                        slot_depois=formatar_slot(op.slot),
                        recurso_antes=recurso_antes,
                        recurso_depois=formatar_recurso(op.recurso),
                    )

            else:
                # ------ CANDIDATO SWAP ------
                a_id, b_id = rng_obj.sample(ids, 2)
                aula_a = aula_por_id.get(a_id)
                aula_b = aula_por_id.get(b_id)
                if aula_a is None or aula_b is None:
                    continue

                key_a = _pos_key(sol, a_id)
                key_b = _pos_key(sol, b_id)
                if key_a is None or key_b is None:
                    continue

                alocacao_a_antes = sol.alocacoes.get(a_id)
                alocacao_b_antes = sol.alocacoes.get(b_id)
                slot_a_antes, recurso_a_antes = formatar_alocacao(alocacao_a_antes)
                slot_b_antes, recurso_b_antes = formatar_alocacao(alocacao_b_antes)
                inicio_tentativa = time.perf_counter()
                # aplica temporariamente
                r = tentar_swap_completo(
                    sol, problema, aula_a, aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa
                if not r.ok:
                    if operator_metrics is not None:
                        operator_metrics.registrar_tentativa(
                            nome_operador=OPERADOR_SWAP,
                            variante=variante_swap,
                            descricao_curta=DESCRICAO_SWAP,
                            viavel=False,
                            duracao_s=duracao_tentativa,
                        )
                    continue

                cand = avaliador.avaliar(sol)

                # rollback (swap de volta)
                back = tentar_swap_completo(
                    sol, problema, aula_a, aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                if not back.ok:
                    raise RuntimeError("Rollback swap falhou durante avaliação de candidato.")

                duracao_tentativa = time.perf_counter() - inicio_tentativa

                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_SWAP,
                        variante=variante_swap,
                        descricao_curta=DESCRICAO_SWAP,
                        viavel=True,
                        duracao_s=duracao_tentativa,
                        objetivo_antes=aval_atual.objetivo,
                        objetivo_depois=cand.objetivo,
                    )

                # tabu check + aspiração
                eh_tabu = tabu_ativo(key_a, it) or tabu_ativo(key_b, it)
                if eh_tabu and cand.objetivo >= best_global.objetivo:
                    continue

                if cand.objetivo < melhor_obj:
                    melhor_obj = cand.objetivo
                    # melhor_acao = ("swp", a_id, b_id, key_a, key_b, cand.objetivo)
                    melhor_acao = AcaoSwap(
                        kind="swp",
                        aula_a=a_id,
                        aula_b=b_id,
                        key_a=key_a,
                        key_b=key_b,
                        obj=cand.objetivo,
                        objetivo_antes=aval_atual.objetivo,
                        duracao_s=duracao_tentativa,
                        slot_antes=f"{a_id}:{slot_a_antes} | {b_id}:{slot_b_antes}",
                        slot_depois=f"{a_id}:{slot_b_antes} | {b_id}:{slot_a_antes}",
                        recurso_antes=f"{a_id}:{recurso_a_antes} | {b_id}:{recurso_b_antes}",
                        recurso_depois=f"{a_id}:{recurso_b_antes} | {b_id}:{recurso_a_antes}",
                    )
        if melhor_acao is None:
            if debug:
                print(f"{prefixo_log} it={it:03d} sem candidato")
            break


        if melhor_acao.kind == "rel":
            aula = aula_por_id[melhor_acao.aula_id]

            inicio_aplicacao = time.perf_counter()
            estado_ant_real = _relocate_apply(
                sol,
                problema,
                aula,
                melhor_acao.op,
                cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if estado_ant_real is None:
                continue

            movs_aplicados += 1
            aval_atual = avaliador.avaliar(sol)
            duracao_aplicacao = time.perf_counter() - inicio_aplicacao
            tabu_adicionar(melhor_acao.key_volta, it)

            if operator_metrics is not None:
                operator_metrics.registrar_aceite(
                    nome_operador=OPERADOR_RELOCATE,
                    variante=variante_relocate,
                    descricao_curta=DESCRICAO_RELOCATE,
                    duracao_s=duracao_aplicacao,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    acumular_objetivos=False,
                )
                operator_metrics.registrar_movimento(
                    etapa=etapa_movimentos,
                    iteracao=it,
                    nome_operador=OPERADOR_RELOCATE,
                    variante=variante_relocate,
                    descricao_curta=DESCRICAO_RELOCATE,
                    aula_1=melhor_acao.aula_id,
                    aula_2=None,
                    slot_antes=melhor_acao.slot_antes,
                    slot_depois=melhor_acao.slot_depois,
                    recurso_antes=melhor_acao.recurso_antes,
                    recurso_depois=melhor_acao.recurso_depois,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=True,
                    motivo="Melhor relocate da iteracao aplicado pela Tabu Search.",
                    duracao_ms=(melhor_acao.duracao_s + duracao_aplicacao) * 1000.0,
                )

        elif melhor_acao.kind == "swp":
            aula_a = aula_por_id[melhor_acao.aula_a]
            aula_b = aula_por_id[melhor_acao.aula_b]

            inicio_aplicacao = time.perf_counter()
            r = tentar_swap_completo(
                sol,
                problema,
                aula_a,
                aula_b,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if not r.ok:
                continue

            movs_aplicados += 1
            aval_atual = avaliador.avaliar(sol)
            duracao_aplicacao = time.perf_counter() - inicio_aplicacao
            tabu_adicionar(melhor_acao.key_a, it)
            tabu_adicionar(melhor_acao.key_b, it)

            if operator_metrics is not None:
                operator_metrics.registrar_aceite(
                    nome_operador=OPERADOR_SWAP,
                    variante=variante_swap,
                    descricao_curta=DESCRICAO_SWAP,
                    duracao_s=duracao_aplicacao,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    acumular_objetivos=False,
                )
                operator_metrics.registrar_movimento(
                    etapa=etapa_movimentos,
                    iteracao=it,
                    nome_operador=OPERADOR_SWAP,
                    variante=variante_swap,
                    descricao_curta=DESCRICAO_SWAP,
                    aula_1=melhor_acao.aula_a,
                    aula_2=melhor_acao.aula_b,
                    slot_antes=melhor_acao.slot_antes,
                    slot_depois=melhor_acao.slot_depois,
                    recurso_antes=melhor_acao.recurso_antes,
                    recurso_depois=melhor_acao.recurso_depois,
                    objetivo_antes=melhor_acao.objetivo_antes,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=True,
                    motivo="Melhor swap da iteracao aplicado pela Tabu Search.",
                    duracao_ms=(melhor_acao.duracao_s + duracao_aplicacao) * 1000.0,
                )

        else:
            raise RuntimeError(f"kind inválido em melhor_acao: {melhor_acao.kind}")







        melhorou_best_global = aval_atual.objetivo < best_global.objetivo

        # atualiza best global
        if melhorou_best_global:
            best_global = aval_atual
            best_sol = copy.deepcopy(sol)
            melhoras_best += 1

        if debug and (it == 1 or it % debug_intervalo == 0 or it == iters or melhorou_best_global):
            print(
                f"{prefixo_log} it={it:03d} obj={aval_atual.objetivo:.4f} "
                f"best={best_global.objetivo:.4f} tabu={len(tabu)}"
            )

        if melhorou_best_global:
            iters_sem_melhoria = 0
        else:
            iters_sem_melhoria += 1

        if (
            usar_ruin_recriate
            and max_iters_sem_melhoria > 0
            and iters_sem_melhoria >= max_iters_sem_melhoria
        ):
            objetivo_antes_ruin = aval_atual.objetivo
            inicio_ruin = time.perf_counter()
            ultimo_ruin_result = ruin_and_recriate(
                sol=sol,
                problema=problema,
                aulas=aulas,
                doms=doms,
                cache=cache,
                rng=rng_obj,
                config=ruin_recriate_config,
            )
            ruin_apps += 1
            aval_atual = avaliador.avaliar(sol)
            duracao_ruin = time.perf_counter() - inicio_ruin

            if operator_metrics is not None:
                observacoes_ruin = (
                    f"removidas={ultimo_ruin_result.removidas}; "
                    f"reinseridas={ultimo_ruin_result.reinseridas}; "
                    f"fora_final={ultimo_ruin_result.nao_alocadas_depois}"
                )
                operator_metrics.registrar_tentativa(
                    nome_operador=OPERADOR_RUIN,
                    variante=variante_ruin,
                    descricao_curta=DESCRICAO_RUIN,
                    viavel=True,
                    duracao_s=duracao_ruin,
                    objetivo_antes=objetivo_antes_ruin,
                    objetivo_depois=aval_atual.objetivo,
                    observacoes=observacoes_ruin,
                )
                operator_metrics.registrar_aceite(
                    nome_operador=OPERADOR_RUIN,
                    variante=variante_ruin,
                    descricao_curta=DESCRICAO_RUIN,
                    objetivo_antes=objetivo_antes_ruin,
                    objetivo_depois=aval_atual.objetivo,
                    observacoes=observacoes_ruin,
                )
                operator_metrics.registrar_movimento(
                    etapa=etapa_movimentos,
                    iteracao=it,
                    nome_operador=OPERADOR_RUIN,
                    variante=variante_ruin,
                    descricao_curta=DESCRICAO_RUIN,
                    aula_1=f"removidas:{ultimo_ruin_result.removidas}",
                    aula_2=f"reinseridas:{ultimo_ruin_result.reinseridas}",
                    slot_antes=None,
                    slot_depois=None,
                    recurso_antes=None,
                    recurso_depois=None,
                    objetivo_antes=objetivo_antes_ruin,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=True,
                    motivo=observacoes_ruin,
                    duracao_ms=duracao_ruin * 1000.0,
                )

            if aval_atual.objetivo < best_global.objetivo:
                best_global = aval_atual
                best_sol = copy.deepcopy(sol)
                melhoras_best += 1
                ruin_melhoras_best += 1

            iters_sem_melhoria = 0
            tabu.clear()

            if debug:
                print(
                    f"{prefixo_log} it={it:03d} "
                    f"obj={aval_atual.objetivo:.4f} "
                    f"best={best_global.objetivo:.4f} "
                    f"removidas={ultimo_ruin_result.removidas} "
                    f"reinseridas={ultimo_ruin_result.reinseridas} "
                    f"fora={ultimo_ruin_result.nao_alocadas_depois}"
                )

    # ao final, devolve a melhor solução global encontrada
    sol.alocacoes = best_sol.alocacoes
    sol.ocupado_recurso = best_sol.ocupado_recurso
    sol.ocupado_professor = best_sol.ocupado_professor
    sol.ocupado_curriculo = best_sol.ocupado_curriculo
    sol.ocupado_curso = best_sol.ocupado_curso

    aval_final = avaliador.avaliar(sol)

    return ResultadoTabu(
        avaliacao_inicial=aval_inicial,
        avaliacao_final=aval_final,
        avaliacao_best_global=best_global,
        modo=nome_modo,
        iters=it,
        vizinhanca_avaliada=viz_avaliada,
        movimentos_aplicados=movs_aplicados,
        melhorias_best_global=melhoras_best,
        ruin_recriate_aplicacoes=ruin_apps,
        ruin_recriate_melhorias_best_global=ruin_melhoras_best,
        ruin_recriate_ultima=ultimo_ruin_result,
    )
