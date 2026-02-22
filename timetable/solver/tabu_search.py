from __future__ import annotations

import copy
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from timetable.constraints.hard_checks import pode_alocar as pode_alocar_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.moves import tentar_swap_completo

from timetable.domain.slots import Slot
from timetable.domain.recursos import Recurso
from typing import Union, Literal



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

    iters: int
    vizinhanca_avaliada: int
    movimentos_aplicados: int
    melhorias_best_global: int



@dataclass(frozen=True)
class AcaoRelocate:
    kind: Literal["rel"]
    aula_id: str
    op: OpcaoAlocacao
    key_volta: TabuKey
    obj: float


@dataclass(frozen=True)
class AcaoSwap:
    kind: Literal["swp"]
    aula_a: str
    aula_b: str
    key_a: TabuKey
    key_b: TabuKey
    obj: float


Acao = Union[AcaoRelocate, AcaoSwap]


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
    checar_regras_de_dominio: bool = True,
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

    for it in range(1, iters + 1):
        tabu = {k: exp for k, exp in tabu.items() if exp >= it}

        ids = list(sol.alocacoes.keys())
        if len(ids) < 2:
            break

        melhor_obj = float("inf")

        melhor_acao: Optional[Acao] = None


        for _ in range(amostras_por_iter):
            viz_avaliada += 1

            if random.random() < p_relocate:
                # ------ CANDIDATO RELOCATE ------
                a_id = random.choice(ids)
                aula = aula_por_id.get(a_id)
                if aula is None:
                    continue

                opcoes = doms.get(a_id, [])
                if not opcoes:
                    continue

                op = random.choice(opcoes)

                key_volta = _pos_key(sol, a_id)
                if key_volta is None:
                    continue

                # aplica temporariamente
                estado_ant = _relocate_apply(
                    sol, problema, aula, op, cache, checar_regras_de_dominio=checar_regras_de_dominio
                )
                if estado_ant is None:
                    continue

                cand = avaliador.avaliar(sol)
                _relocate_rollback(sol, problema, aula, estado_ant)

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
                    )

            else:
                # ------ CANDIDATO SWAP ------
                a_id, b_id = random.sample(ids, 2)
                aula_a = aula_por_id.get(a_id)
                aula_b = aula_por_id.get(b_id)
                if aula_a is None or aula_b is None:
                    continue

                key_a = _pos_key(sol, a_id)
                key_b = _pos_key(sol, b_id)
                if key_a is None or key_b is None:
                    continue

                # aplica temporariamente
                r = tentar_swap_completo(
                    sol, problema, aula_a, aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                if not r.ok:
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
                    )
        if melhor_acao is None:
            if debug:
                print(f"[TABU] it={it:03d} sem candidato")
            break


        if melhor_acao.kind == "rel":
            aula = aula_por_id[melhor_acao.aula_id]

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
            tabu_adicionar(melhor_acao.key_volta, it)

        elif melhor_acao.kind == "swp":
            aula_a = aula_por_id[melhor_acao.aula_a]
            aula_b = aula_por_id[melhor_acao.aula_b]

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
            tabu_adicionar(melhor_acao.key_a, it)
            tabu_adicionar(melhor_acao.key_b, it)

        else:
            raise RuntimeError(f"kind inválido em melhor_acao: {melhor_acao.kind}")







        # atualiza best global
        if aval_atual.objetivo < best_global.objetivo:
            best_global = aval_atual
            best_sol = copy.deepcopy(sol)
            melhoras_best += 1

        if debug:
            print(f"[TABU] it={it:03d} obj={aval_atual.objetivo:.4f} best={best_global.objetivo:.4f} tabu={len(tabu)}")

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
        iters=it,
        vizinhanca_avaliada=viz_avaliada,
        movimentos_aplicados=movs_aplicados,
        melhorias_best_global=melhoras_best,
    )