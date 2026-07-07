from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

import random
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao
from timetable.constraints.hard_preprocess import HardCache
from timetable.constraints.hard_checks import pode_alocar as pode_alocar_hard
from timetable.solution.operacoes import alocar, desalocar
from timetable.domain.dominio import Timeslot, filtrar_dominio

# Swap completo (periodo+recurso) com rollback interno
from timetable.solver.moves import tentar_swap_completo
from timetable.solver.types import RelocateResult
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.utils.operator_metrics import (
    OperatorMetricsCollector,
    formatar_alocacao,
    formatar_recurso,
    formatar_slot,
)

OPERADOR_SWAP = "swap"
VARIANTE_SWAP = "tradicional_busca_local"
DESCRICAO_SWAP = "Troca completa entre duas aulas ja alocadas dentro da busca local."

OPERADOR_RELOCATE = "relocate"
VARIANTE_RELOCATE = "guiado_periodo_modal"
DESCRICAO_RELOCATE = (
    "Move uma aula para uma opcao viavel guiando a escolha pelo horario modal do curso."
)


# ---------------------------------------------------------------------
# Resultados
# ---------------------------------------------------------------------


@dataclass
class ResultadoBuscaLocal:
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final: ResultadoAvaliacao

    melhorias: int
    movimentos_tentados: int
    movimentos_viaveis: int
    movimentos_aceitos: int

    swaps_tentados: int
    swaps_viaveis: int
    swaps_aceitos: int

    relocates_tentados: int
    relocates_viaveis: int
    relocates_aceitos: int


# ---------------------------------------------------------------------
# Relocate (move 1 aula para um periodo vazio/compatível)
# ---------------------------------------------------------------------


def _tentar_relocate_preservando_professor(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    op: Timeslot,
    cache: HardCache,
    *,
    checar_regras_de_dominio: bool = True,
) -> Tuple[RelocateResult, Optional[Tuple]]:
    """
    Tenta mover uma aula já alocada para (op.periodo, op.recurso), preservando professor.
    Retorna também o "estado anterior" necessário para rollback, se aplicável.
    """
    al_ant = sol.alocacoes.get(aula.id_aula)
    if al_ant is None:
        return RelocateResult(False, f"{aula.id_aula} não está alocada"), None

    slot_ant, recurso_ant, prof_ant = al_ant.periodo, al_ant.recurso, al_ant.professor

    # Se não muda nada, não conta como viável
    if slot_ant == op.periodo and recurso_ant.codigo == op.recurso.codigo:
        return RelocateResult(False, "Relocate não muda nada"), None

    # remove
    desalocar(sol, problema, aula)

    # tenta alocar no novo lugar (HARD + regras de domínio)
    ok = pode_alocar_hard(
        sol,
        problema,
        aula,
        op.periodo,
        op.recurso,
        prof_ant,
        cache,
        checar_regras_de_dominio,
    )

    if not ok:
        # rollback imediato
        alocar(sol, problema, aula, slot_ant, recurso_ant, prof_ant)
        return RelocateResult(False, "HARD falhou no relocate"), None

    # confirma
    alocar(sol, problema, aula, op.periodo, op.recurso, prof_ant)

    # estado anterior p/ rollback posterior (caso objetivo não melhore)
    estado_anterior = (slot_ant, recurso_ant, prof_ant)
    return RelocateResult(True, None), estado_anterior


def _rollback_relocate(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    estado_anterior: Tuple,
) -> None:
    """
    Faz rollback do relocate voltando a aula para (slot_ant, recurso_ant, prof_ant).
    """
    slot_ant, recurso_ant, prof_ant = estado_anterior
    # remove de onde está agora e volta
    desalocar(sol, problema, aula)
    alocar(sol, problema, aula, slot_ant, recurso_ant, prof_ant)


# ---------------------------------------------------------------------
# Busca local (Swap + Relocate)
# ---------------------------------------------------------------------


def melhorar_busca_local(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    max_iter: int = 200,
    vizinhanca_por_iter: int = 3000,
    p_relocate: float = 0.6,
    eps: float = 1e-9,
    debug: bool = False,
    checar_regras_de_dominio: bool = True,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
) -> ResultadoBuscaLocal:
    """
    Busca local simples (Hill Climbing) usando dois movimentos:
      - SWAP completo (periodo+recurso) entre 2 aulas já alocadas;
      - RELOCATE (mover 1 aula para (periodo,recurso) do seu domínio), preservando professor.

    Regra de aceitação:
      - aceita apenas se o objetivo (soft ponderado) diminuir estritamente.

    Observação:
      - Swap já faz rollback interno quando HARD falha.
      - Relocate faz rollback se HARD falha e também se a solução não melhorar.
    """
    aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}

    def ids_alocadas() -> List[str]:
        return list(sol.alocacoes.keys())

    # Avaliação inicial
    best = avaliador.avaliar(sol)
    inicial = best

    melhorias = 0

    movimentos_tentados = 0
    movimentos_viaveis = 0
    movimentos_aceitos = 0

    swaps_tentados = 0
    swaps_viaveis = 0
    swaps_aceitos = 0

    relocates_tentados = 0
    relocates_viaveis = 0
    relocates_aceitos = 0

    for it in range(1, max_iter + 1):
        ids = ids_alocadas()
        if len(ids) < 2:
            break

        melhorou_nessa_iter = False

        for _ in range(vizinhanca_por_iter):
            movimentos_tentados += 1

            # decide movimento
            usar_relocate = random.random() < p_relocate

            if usar_relocate:
                relocates_tentados += 1

                a_id = random.choice(ids)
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

                # tenta guiar relocate para o período modal do curso (se existir)
                curso = aula.codigo_curso

                # períodos atuais do curso na solução
                periodos_atual = []
                for id2, al2 in sol.alocacoes.items():
                    a2 = aula_por_id.get(id2)
                    if a2 and a2.codigo_curso == curso:
                        periodos_atual.append(al2.periodo.horario)

                periodo_alvo = None
                if periodos_atual:
                    from collections import Counter

                    periodo_alvo = Counter(periodos_atual).most_common(1)[0][0]

                if periodo_alvo is not None:
                    opcoes_alvo = [op for op in opcoes if op.periodo.horario == periodo_alvo]
                    if opcoes_alvo:
                        op = random.choice(opcoes_alvo)
                    else:
                        op = random.choice(opcoes)
                else:
                    op = random.choice(opcoes)

                alocacao_antes = sol.alocacoes.get(a_id)
                slot_antes, recurso_antes = formatar_alocacao(alocacao_antes)
                objetivo_mov_antes = best.objetivo
                inicio_tentativa = time.perf_counter()
                res_rel, estado_ant = _tentar_relocate_preservando_professor(
                    sol,
                    problema,
                    aula,
                    op,
                    cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa
                if not res_rel.ok:
                    if operator_metrics is not None:
                        operator_metrics.registrar_tentativa(
                            nome_operador=OPERADOR_RELOCATE,
                            variante=VARIANTE_RELOCATE,
                            descricao_curta=DESCRICAO_RELOCATE,
                            viavel=False,
                            duracao_s=duracao_tentativa,
                        )
                    continue

                # Movimento viável (HARD ok)
                movimentos_viaveis += 1
                relocates_viaveis += 1

                novo = avaliador.avaliar(sol)
                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_RELOCATE,
                        variante=VARIANTE_RELOCATE,
                        descricao_curta=DESCRICAO_RELOCATE,
                        viavel=True,
                        duracao_s=duracao_tentativa,
                        objetivo_antes=objetivo_mov_antes,
                        objetivo_depois=novo.objetivo,
                    )
                if novo.objetivo < best.objetivo - eps:
                    # aceita
                    best = novo
                    melhorias += 1
                    movimentos_aceitos += 1
                    relocates_aceitos += 1
                    melhorou_nessa_iter = True

                    if operator_metrics is not None:
                        operator_metrics.registrar_aceite(
                            nome_operador=OPERADOR_RELOCATE,
                            variante=VARIANTE_RELOCATE,
                            descricao_curta=DESCRICAO_RELOCATE,
                            objetivo_antes=objetivo_mov_antes,
                            objetivo_depois=novo.objetivo,
                        )
                        operator_metrics.registrar_movimento(
                            etapa="busca_local",
                            iteracao=it,
                            nome_operador=OPERADOR_RELOCATE,
                            variante=VARIANTE_RELOCATE,
                            descricao_curta=DESCRICAO_RELOCATE,
                            aula_1=a_id,
                            aula_2=None,
                            slot_antes=slot_antes,
                            slot_depois=formatar_slot(op.periodo),
                            recurso_antes=recurso_antes,
                            recurso_depois=formatar_recurso(op.recurso),
                            objetivo_antes=objetivo_mov_antes,
                            objetivo_depois=novo.objetivo,
                            aceito=True,
                            viavel=True,
                            motivo="Relocate aceito por melhorar estritamente a FO.",
                            duracao_ms=duracao_tentativa * 1000.0,
                        )

                    if debug:
                        logger.info(
                            f"[BL] it={it:03d} REL | objetivo {inicial.objetivo:.4f} -> {best.objetivo:.4f} | +{melhorias}"
                        )
                    break
                else:
                    # rollback objetivo
                    if estado_ant is None:
                        # não deveria acontecer, pois r.ok True implica estado_ant != None
                        raise RuntimeError("Relocate ok sem estado anterior para rollback.")
                    _rollback_relocate(sol, problema, aula, estado_ant)
                    continue

            else:
                swaps_tentados += 1

                a_id, b_id = random.sample(ids, 2)
                aula_a = aula_por_id.get(a_id)
                aula_b = aula_por_id.get(b_id)
                if aula_a is None or aula_b is None:
                    continue

                al_a_antes = sol.alocacoes.get(a_id)
                al_b_antes = sol.alocacoes.get(b_id)
                objetivo_mov_antes = best.objetivo
                inicio_tentativa = time.perf_counter()
                res_swap = tentar_swap_completo(
                    sol,
                    problema,
                    aula_a,
                    aula_b,
                    cache=cache,
                    checar_regras_de_dominio=checar_regras_de_dominio,
                )
                duracao_tentativa = time.perf_counter() - inicio_tentativa
                if not res_swap.ok:
                    if operator_metrics is not None:
                        operator_metrics.registrar_tentativa(
                            nome_operador=OPERADOR_SWAP,
                            variante=VARIANTE_SWAP,
                            descricao_curta=DESCRICAO_SWAP,
                            viavel=False,
                            duracao_s=duracao_tentativa,
                        )
                    continue

                # Movimento viável (HARD ok)
                movimentos_viaveis += 1
                swaps_viaveis += 1

                novo = avaliador.avaliar(sol)
                if operator_metrics is not None:
                    operator_metrics.registrar_tentativa(
                        nome_operador=OPERADOR_SWAP,
                        variante=VARIANTE_SWAP,
                        descricao_curta=DESCRICAO_SWAP,
                        viavel=True,
                        duracao_s=duracao_tentativa,
                        objetivo_antes=objetivo_mov_antes,
                        objetivo_depois=novo.objetivo,
                    )
                if novo.objetivo < best.objetivo - eps:
                    # aceita
                    best = novo
                    melhorias += 1
                    movimentos_aceitos += 1
                    swaps_aceitos += 1
                    melhorou_nessa_iter = True

                    if operator_metrics is not None:
                        slot_a_antes, recurso_a_antes = formatar_alocacao(al_a_antes)
                        slot_b_antes, recurso_b_antes = formatar_alocacao(al_b_antes)
                        operator_metrics.registrar_aceite(
                            nome_operador=OPERADOR_SWAP,
                            variante=VARIANTE_SWAP,
                            descricao_curta=DESCRICAO_SWAP,
                            objetivo_antes=objetivo_mov_antes,
                            objetivo_depois=novo.objetivo,
                        )
                        operator_metrics.registrar_movimento(
                            etapa="busca_local",
                            iteracao=it,
                            nome_operador=OPERADOR_SWAP,
                            variante=VARIANTE_SWAP,
                            descricao_curta=DESCRICAO_SWAP,
                            aula_1=a_id,
                            aula_2=b_id,
                            slot_antes=f"{a_id}:{slot_a_antes} | {b_id}:{slot_b_antes}",
                            slot_depois=f"{a_id}:{slot_b_antes} | {b_id}:{slot_a_antes}",
                            recurso_antes=f"{a_id}:{recurso_a_antes} | {b_id}:{recurso_b_antes}",
                            recurso_depois=f"{a_id}:{recurso_b_antes} | {b_id}:{recurso_a_antes}",
                            objetivo_antes=objetivo_mov_antes,
                            objetivo_depois=novo.objetivo,
                            aceito=True,
                            viavel=True,
                            motivo="Swap aceito por melhorar estritamente a FO.",
                            duracao_ms=duracao_tentativa * 1000.0,
                        )

                    if debug:
                        logger.info(
                            f"[BL] it={it:03d} SWP | objetivo {inicial.objetivo:.4f} -> {best.objetivo:.4f} | +{melhorias}"
                        )
                    break
                else:
                    # rollback: swap de volta (deve funcionar)
                    back = tentar_swap_completo(
                        sol,
                        problema,
                        aula_a,
                        aula_b,
                        cache=cache,
                        checar_regras_de_dominio=checar_regras_de_dominio,
                    )
                    if not back.ok:
                        raise RuntimeError(
                            f"Rollback do swap falhou ({aula_a.id_aula}, {aula_b.id_aula}): {back.motivo}"
                        )
                    continue

        if not melhorou_nessa_iter:
            if debug:
                logger.debug(f"[BL] it={it:03d} sem melhoria -> para")
            break

    final = best

    return ResultadoBuscaLocal(
        avaliacao_inicial=inicial,
        avaliacao_final=final,
        melhorias=melhorias,
        movimentos_tentados=movimentos_tentados,
        movimentos_viaveis=movimentos_viaveis,
        movimentos_aceitos=movimentos_aceitos,
        swaps_tentados=swaps_tentados,
        swaps_viaveis=swaps_viaveis,
        swaps_aceitos=swaps_aceitos,
        relocates_tentados=relocates_tentados,
        relocates_viaveis=relocates_viaveis,
        relocates_aceitos=relocates_aceitos,
    )
