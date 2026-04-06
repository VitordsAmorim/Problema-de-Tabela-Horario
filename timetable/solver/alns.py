from __future__ import annotations

import copy
import math
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from timetable.constraints.hard_checks import violacoes_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.utils.operator_metrics import OperatorMetricsCollector


DESTROY_VARIANTE = "destroy"
REPAIR_VARIANTE = "repair"


@dataclass(frozen=True)
class ALNSOperatorStat:
    tipo_operador: str
    nome_operador: str
    vezes_usado: int
    melhorias: int
    aceitos: int
    peso_final: float


@dataclass
class ResultadoALNS:
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final: ResultadoAvaliacao
    avaliacao_best_global: ResultadoAvaliacao
    iteracoes: int
    melhorias_best_global: int
    melhorias_corrente: int
    movimentos_aceitos: int
    estatisticas_operadores: List[ALNSOperatorStat]


@dataclass
class _OperatorState:
    tipo_operador: str
    nome_operador: str
    descricao_curta: str
    peso: float = 1.0
    vezes_usado: int = 0
    melhorias: int = 0
    aceitos: int = 0


DESTROY_OPERATOR_STATES: Sequence[_OperatorState] = (
    _OperatorState(
        tipo_operador="destroy",
        nome_operador="random_destroy",
        descricao_curta="Remove aleatoriamente um subconjunto de aulas alocadas.",
    ),
    _OperatorState(
        tipo_operador="destroy",
        nome_operador="worst_destroy",
        descricao_curta="Remove aulas com maior impacto negativo aproximado na FO atual.",
    ),
    _OperatorState(
        tipo_operador="destroy",
        nome_operador="unassigned_focused_destroy",
        descricao_curta="Abre espaco para aulas nao alocadas removendo bloqueadores provaveis.",
    ),
)

REPAIR_OPERATOR_STATES: Sequence[_OperatorState] = (
    _OperatorState(
        tipo_operador="repair",
        nome_operador="greedy_repair",
        descricao_curta="Reinsere aulas com heuristica gulosa deterministica.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="best_insertion_repair",
        descricao_curta="Escolhe insercoes pelo menor impacto imediato na FO.",
    ),
)


def _clonar_operadores(definicoes: Sequence[_OperatorState]) -> List[_OperatorState]:
    return [
        _OperatorState(
            tipo_operador=op.tipo_operador,
            nome_operador=op.nome_operador,
            descricao_curta=op.descricao_curta,
        )
        for op in definicoes
    ]


def _registrar_operadores_no_collector(
    operator_metrics: Optional[OperatorMetricsCollector],
    operadores: Sequence[_OperatorState],
) -> None:
    if operator_metrics is None:
        return

    for operador in operadores:
        variante = DESTROY_VARIANTE if operador.tipo_operador == "destroy" else REPAIR_VARIANTE
        operator_metrics.registrar_operador(
            operador.nome_operador,
            variante,
            operador.descricao_curta,
        )


def _escolher_por_roleta(rng: random.Random, operadores: Sequence[_OperatorState]) -> _OperatorState:
    total = sum(max(operador.peso, 0.0) for operador in operadores)
    if total <= 0.0:
        return rng.choice(list(operadores))

    alvo = rng.random() * total
    acumulado = 0.0
    for operador in operadores:
        acumulado += max(operador.peso, 0.0)
        if acumulado >= alvo:
            return operador
    return operadores[-1]


def _atualizar_peso(
    operador: _OperatorState,
    *,
    recompensa: float,
    reaction_factor: float,
    peso_minimo: float,
) -> None:
    operador.peso = max(
        peso_minimo,
        (1.0 - reaction_factor) * operador.peso + reaction_factor * recompensa,
    )


def _ids_nao_alocados(aulas: Sequence[Aula], sol: Solucao) -> List[str]:
    return [aula.id_aula for aula in aulas if not sol.esta_alocada(aula.id_aula)]


def _pontuacao_aceitacao(
    *,
    avaliacao: ResultadoAvaliacao,
    sol: Solucao,
    total_aulas: int,
    penalidade_nao_alocada: float,
) -> float:
    nao_alocadas = max(0, total_aulas - sol.total_alocadas())
    return float(avaliacao.objetivo + penalidade_nao_alocada * nao_alocadas)


def _slot_respeita_turnos(problema: Problema, aula: Aula, periodo: int) -> bool:
    if not aula.turnos_curriculos:
        return True

    for nome_turno in aula.turnos_curriculos:
        turno = problema.turnos.get(nome_turno)
        if turno is None:
            continue
        if turno.periodo_inicio <= periodo <= turno.periodo_fim:
            return True
    return False


def _candidatos_ordenados(
    problema: Problema,
    aula: Aula,
    opcoes: Sequence[OpcaoAlocacao],
) -> List[Tuple[OpcaoAlocacao, str]]:
    candidatos: List[Tuple[OpcaoAlocacao, str]] = []
    for op in opcoes:
        for professor in aula.professores:
            candidatos.append((op, professor))

    candidatos.sort(
        key=lambda item: (
            0 if _slot_respeita_turnos(problema, aula, item[0].slot.periodo) else 1,
            item[0].slot.periodo,
            item[0].slot.dia,
            item[0].recurso.codigo,
            item[1],
        )
    )
    return candidatos


def _listar_candidatos_viaveis(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[Tuple[OpcaoAlocacao, str]]:
    candidatos_viaveis: List[Tuple[OpcaoAlocacao, str]] = []

    for op, professor in _candidatos_ordenados(problema, aula, doms.get(aula.id_aula, [])):
        erros = violacoes_hard(
            sol=sol,
            problema=problema,
            aula=aula,
            slot=op.slot,
            recurso=op.recurso,
            professor=professor,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not erros:
            candidatos_viaveis.append((op, professor))

    return candidatos_viaveis


def _ordenar_aulas_para_reparo(
    ids_aulas: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
) -> List[Aula]:
    ids_unicos = sorted(set(ids_aulas))
    aulas = [aula_por_id[id_aula] for id_aula in ids_unicos if id_aula in aula_por_id]
    return sorted(
        aulas,
        key=lambda aula: (
            len(doms.get(aula.id_aula, [])),
            -len(aula.curriculos),
            -aula.alunos,
            aula.id_aula,
        ),
    )


def _repair_greedy(
    *,
    sol: Solucao,
    problema: Problema,
    ids_pendentes: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[str]:
    inseridas: List[str] = []

    for aula in _ordenar_aulas_para_reparo(ids_pendentes, aula_por_id, doms):
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        op, professor = candidatos[0]
        alocar(sol, problema, aula, op.slot, op.recurso, professor)
        inseridas.append(aula.id_aula)

    return inseridas


def _repair_best_insertion(
    *,
    sol: Solucao,
    problema: Problema,
    ids_pendentes: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[str]:
    inseridas: List[str] = []

    for aula in _ordenar_aulas_para_reparo(ids_pendentes, aula_por_id, doms):
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        melhor_op: Optional[OpcaoAlocacao] = None
        melhor_professor: Optional[str] = None
        melhor_objetivo = float("inf")

        for op, professor in candidatos:
            alocar(sol, problema, aula, op.slot, op.recurso, professor)
            objetivo_candidato = avaliador.avaliar(sol).objetivo
            desalocar(sol, problema, aula)

            chave = (op.slot.periodo, op.slot.dia, op.recurso.codigo, professor)
            chave_melhor = (
                melhor_op.slot.periodo,
                melhor_op.slot.dia,
                melhor_op.recurso.codigo,
                melhor_professor,
            ) if melhor_op is not None and melhor_professor is not None else None

            if (
                objetivo_candidato < melhor_objetivo
                or (
                    math.isclose(objetivo_candidato, melhor_objetivo)
                    and (chave_melhor is None or chave < chave_melhor)
                )
            ):
                melhor_objetivo = objetivo_candidato
                melhor_op = op
                melhor_professor = professor

        if melhor_op is None or melhor_professor is None:
            continue

        alocar(sol, problema, aula, melhor_op.slot, melhor_op.recurso, melhor_professor)
        inseridas.append(aula.id_aula)

    return inseridas


def _remover_ids(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    ids_remover: Sequence[str],
) -> List[str]:
    removidas: List[str] = []

    for id_aula in ids_remover:
        aula = aula_por_id.get(id_aula)
        if aula is None or not sol.esta_alocada(id_aula):
            continue
        desalocar(sol, problema, aula)
        removidas.append(id_aula)

    return removidas


def _random_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
) -> List[str]:
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    ids_escolhidos = rng.sample(ids_alocados, min(k, len(ids_alocados)))
    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_escolhidos)


def _worst_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int,
) -> List[str]:
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    base_objetivo = avaliador.avaliar(sol).objetivo
    amostra = ids_alocados if len(ids_alocados) <= sample_size else rng.sample(ids_alocados, sample_size)
    impactos: List[Tuple[float, str]] = []

    for id_aula in amostra:
        aula = aula_por_id[id_aula]
        alocacao_original = sol.obter(id_aula)
        if alocacao_original is None:
            continue

        desalocar(sol, problema, aula)
        objetivo_sem_aula = avaliador.avaliar(sol).objetivo
        alocar(
            sol,
            problema,
            aula,
            alocacao_original.slot,
            alocacao_original.recurso,
            alocacao_original.professor,
        )
        impactos.append((objetivo_sem_aula - base_objetivo, id_aula))

    impactos.sort(key=lambda item: (item[0], item[1]))
    ids_escolhidos = [id_aula for _, id_aula in impactos[: min(k, len(impactos))]]
    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_escolhidos)


def _unassigned_focused_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    k: int,
    rng: random.Random,
) -> List[str]:
    ids_nao_alocados = _ids_nao_alocados(aulas, sol)
    if not ids_nao_alocados:
        return _random_destroy(sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng)

    contagem_bloqueadores: Dict[str, int] = {}
    pendentes = _ordenar_aulas_para_reparo(ids_nao_alocados, aula_por_id, doms)

    for aula in pendentes:
        for op in doms.get(aula.id_aula, []):
            tempo = op.slot.id_global(problema.periodos_por_dia)

            bloqueador_recurso = sol.ocupado_recurso.get((tempo, op.recurso.codigo))
            if bloqueador_recurso is not None:
                contagem_bloqueadores[bloqueador_recurso] = contagem_bloqueadores.get(bloqueador_recurso, 0) + 1

            bloqueador_curso = sol.ocupado_curso.get((tempo, aula.codigo_curso))
            if bloqueador_curso is not None:
                contagem_bloqueadores[bloqueador_curso] = contagem_bloqueadores.get(bloqueador_curso, 0) + 1

            for professor in aula.professores:
                bloqueador_prof = sol.ocupado_professor.get((tempo, professor))
                if bloqueador_prof is not None:
                    contagem_bloqueadores[bloqueador_prof] = contagem_bloqueadores.get(bloqueador_prof, 0) + 1

            for curriculo in aula.curriculos:
                bloqueador_curriculo = sol.ocupado_curriculo.get((tempo, curriculo))
                if bloqueador_curriculo is not None:
                    contagem_bloqueadores[bloqueador_curriculo] = contagem_bloqueadores.get(bloqueador_curriculo, 0) + 1

    if not contagem_bloqueadores:
        return _random_destroy(sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng)

    ids_escolhidos = [
        id_aula
        for id_aula, _ in sorted(
            contagem_bloqueadores.items(),
            key=lambda item: (-item[1], item[0]),
        )[: min(k, len(contagem_bloqueadores))]
    ]
    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_escolhidos)


def _aplicar_destroy(
    *,
    operador: _OperatorState,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    worst_sample_size: int,
) -> List[str]:
    if operador.nome_operador == "random_destroy":
        return _random_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            k=k,
            rng=rng,
        )

    if operador.nome_operador == "worst_destroy":
        return _worst_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            avaliador=avaliador,
            k=k,
            rng=rng,
            sample_size=worst_sample_size,
        )

    if operador.nome_operador == "unassigned_focused_destroy":
        return _unassigned_focused_destroy(
            sol=sol,
            problema=problema,
            aulas=aulas,
            aula_por_id=aula_por_id,
            doms=doms,
            k=k,
            rng=rng,
        )

    raise ValueError(f"Operador destroy desconhecido: {operador.nome_operador}")


def _aplicar_repair(
    *,
    operador: _OperatorState,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    cache: HardCache,
    ids_removidas: Sequence[str],
    checar_regras_de_dominio: bool,
) -> Tuple[List[str], int]:
    ids_pendentes = list(ids_removidas) + _ids_nao_alocados(aulas, sol)
    pendentes_unicos = sorted(set(ids_pendentes))

    if operador.nome_operador == "greedy_repair":
        inseridas = _repair_greedy(
            sol=sol,
            problema=problema,
            ids_pendentes=pendentes_unicos,
            aula_por_id=aula_por_id,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    elif operador.nome_operador == "best_insertion_repair":
        inseridas = _repair_best_insertion(
            sol=sol,
            problema=problema,
            ids_pendentes=pendentes_unicos,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    else:
        raise ValueError(f"Operador repair desconhecido: {operador.nome_operador}")

    return inseridas, len(pendentes_unicos)


def _estatisticas_operadores(
    operadores_destroy: Sequence[_OperatorState],
    operadores_repair: Sequence[_OperatorState],
) -> List[ALNSOperatorStat]:
    linhas: List[ALNSOperatorStat] = []
    for operador in list(operadores_destroy) + list(operadores_repair):
        linhas.append(
            ALNSOperatorStat(
                tipo_operador=operador.tipo_operador,
                nome_operador=operador.nome_operador,
                vezes_usado=operador.vezes_usado,
                melhorias=operador.melhorias,
                aceitos=operador.aceitos,
                peso_final=round(operador.peso, 6),
            )
        )
    return linhas


def alns_search(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    iters: int = 200,
    fracao_destroy: float = 0.18,
    minimo_destroy: int = 3,
    temperatura_inicial: float = 5.0,
    taxa_resfriamento: float = 0.97,
    temperatura_minima: float = 0.05,
    penalidade_nao_alocada: float = 1000.0,
    reaction_factor: float = 0.20,
    reward_best: float = 8.0,
    reward_improve: float = 4.0,
    reward_accept: float = 1.5,
    reward_reject: float = 0.5,
    peso_minimo: float = 0.2,
    worst_sample_size: int = 12,
    debug: bool = False,
    debug_intervalo: int = 10,
    checar_regras_de_dominio: bool = True,
    rng: Optional[random.Random] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
) -> ResultadoALNS:
    """
    ALNS simples e comparavel com a Tabu Search atual.

    Estrategia:
      - escolhe um destroy e um repair por roleta ponderada;
      - cria uma solucao candidata via destroy + repair;
      - aceita sempre que melhora a pontuacao completa;
      - aceita pioras ocasionalmente via simulated annealing simples;
      - mantem melhor solucao global separada da solucao corrente.
    """
    rng = rng or random.Random()

    aula_por_id = {aula.id_aula: aula for aula in aulas}
    total_aulas = len(aulas)
    temperatura = max(temperatura_inicial, temperatura_minima)

    operadores_destroy = _clonar_operadores(DESTROY_OPERATOR_STATES)
    operadores_repair = _clonar_operadores(REPAIR_OPERATOR_STATES)
    _registrar_operadores_no_collector(operator_metrics, operadores_destroy)
    _registrar_operadores_no_collector(operator_metrics, operadores_repair)

    aval_atual = avaliador.avaliar(sol)
    score_atual = _pontuacao_aceitacao(
        avaliacao=aval_atual,
        sol=sol,
        total_aulas=total_aulas,
        penalidade_nao_alocada=penalidade_nao_alocada,
    )

    aval_inicial = aval_atual
    best_global = aval_atual
    best_score = score_atual
    best_sol = copy.deepcopy(sol)

    melhorias_best_global = 0
    melhorias_corrente = 0
    movimentos_aceitos = 0
    iteracoes_executadas = 0

    for iteracao in range(1, iters + 1):
        iteracoes_executadas = iteracao
        objetivo_antes_iter = aval_atual.objetivo

        operador_destroy = _escolher_por_roleta(rng, operadores_destroy)
        operador_repair = _escolher_por_roleta(rng, operadores_repair)
        operador_destroy.vezes_usado += 1
        operador_repair.vezes_usado += 1

        sol_candidata = copy.deepcopy(sol)

        qtd_alocadas = sol_candidata.total_alocadas()
        if qtd_alocadas == 0:
            break

        k = max(minimo_destroy, int(round(qtd_alocadas * fracao_destroy)))
        k = min(k, qtd_alocadas)

        inicio_destroy = time.perf_counter()
        ids_removidas = _aplicar_destroy(
            operador=operador_destroy,
            sol=sol_candidata,
            problema=problema,
            aulas=aulas,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            k=k,
            rng=rng,
            worst_sample_size=worst_sample_size,
        )
        duracao_destroy = time.perf_counter() - inicio_destroy

        inicio_repair = time.perf_counter()
        ids_inseridas, total_pendentes_repair = _aplicar_repair(
            operador=operador_repair,
            sol=sol_candidata,
            problema=problema,
            aulas=aulas,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            ids_removidas=ids_removidas,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        duracao_repair = time.perf_counter() - inicio_repair

        aval_candidata = avaliador.avaliar(sol_candidata)
        score_candidata = _pontuacao_aceitacao(
            avaliacao=aval_candidata,
            sol=sol_candidata,
            total_aulas=total_aulas,
            penalidade_nao_alocada=penalidade_nao_alocada,
        )

        viavel_destroy = bool(ids_removidas)
        viavel_repair = len(ids_inseridas) > 0 or total_pendentes_repair == 0

        if operator_metrics is not None:
            operator_metrics.registrar_tentativa(
                nome_operador=operador_destroy.nome_operador,
                variante=DESTROY_VARIANTE,
                descricao_curta=operador_destroy.descricao_curta,
                viavel=viavel_destroy,
                duracao_s=duracao_destroy,
                objetivo_antes=objetivo_antes_iter,
                objetivo_depois=aval_candidata.objetivo,
                observacoes=f"removidas={len(ids_removidas)}",
            )
            operator_metrics.registrar_tentativa(
                nome_operador=operador_repair.nome_operador,
                variante=REPAIR_VARIANTE,
                descricao_curta=operador_repair.descricao_curta,
                viavel=viavel_repair,
                duracao_s=duracao_repair,
                objetivo_antes=objetivo_antes_iter,
                objetivo_depois=aval_candidata.objetivo,
                observacoes=(
                    f"pendentes={total_pendentes_repair}; "
                    f"inseridas={len(ids_inseridas)}"
                ),
            )

        melhorou_corrente = score_candidata < score_atual - 1e-9
        melhorou_global = score_candidata < best_score - 1e-9

        aceito = False
        motivo_aceite = "rejeitado"

        if melhorou_corrente:
            aceito = True
            motivo_aceite = "melhora_fo"
        else:
            delta = score_candidata - score_atual
            temperatura_base = max(temperatura, temperatura_minima)
            prob_aceite = math.exp(-delta / temperatura_base) if delta > 0.0 else 1.0
            if rng.random() < prob_aceite:
                aceito = True
                motivo_aceite = "aceito_sa"

        if aceito:
            sol.alocacoes = sol_candidata.alocacoes
            sol.ocupado_recurso = sol_candidata.ocupado_recurso
            sol.ocupado_professor = sol_candidata.ocupado_professor
            sol.ocupado_curriculo = sol_candidata.ocupado_curriculo
            sol.ocupado_curso = sol_candidata.ocupado_curso

            aval_atual = aval_candidata
            score_atual = score_candidata
            movimentos_aceitos += 1
            operador_destroy.aceitos += 1
            operador_repair.aceitos += 1

            if melhorou_corrente:
                melhorias_corrente += 1
                operador_destroy.melhorias += 1
                operador_repair.melhorias += 1

            if melhorou_global:
                best_global = aval_candidata
                best_score = score_candidata
                best_sol = copy.deepcopy(sol_candidata)
                melhorias_best_global += 1

            if operator_metrics is not None:
                operator_metrics.registrar_aceite(
                    nome_operador=operador_destroy.nome_operador,
                    variante=DESTROY_VARIANTE,
                    descricao_curta=operador_destroy.descricao_curta,
                    objetivo_antes=objetivo_antes_iter,
                    objetivo_depois=aval_atual.objetivo,
                    duracao_s=duracao_destroy,
                    observacoes=f"removidas={len(ids_removidas)}",
                )
                operator_metrics.registrar_aceite(
                    nome_operador=operador_repair.nome_operador,
                    variante=REPAIR_VARIANTE,
                    descricao_curta=operador_repair.descricao_curta,
                    objetivo_antes=objetivo_antes_iter,
                    objetivo_depois=aval_atual.objetivo,
                    duracao_s=duracao_repair,
                    observacoes=(
                        f"inseridas={len(ids_inseridas)}; "
                        f"pendentes={total_pendentes_repair}"
                    ),
                )
                operator_metrics.registrar_movimento(
                    etapa="alns",
                    iteracao=iteracao,
                    nome_operador=operador_destroy.nome_operador,
                    variante=DESTROY_VARIANTE,
                    descricao_curta=operador_destroy.descricao_curta,
                    aula_1=f"removidas:{len(ids_removidas)}",
                    aula_2=", ".join(ids_removidas[:2]) if ids_removidas else None,
                    slot_antes=None,
                    slot_depois=None,
                    recurso_antes=None,
                    recurso_depois=None,
                    objetivo_antes=objetivo_antes_iter,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=viavel_destroy,
                    motivo=motivo_aceite,
                    duracao_ms=duracao_destroy * 1000.0,
                )
                operator_metrics.registrar_movimento(
                    etapa="alns",
                    iteracao=iteracao,
                    nome_operador=operador_repair.nome_operador,
                    variante=REPAIR_VARIANTE,
                    descricao_curta=operador_repair.descricao_curta,
                    aula_1=f"inseridas:{len(ids_inseridas)}",
                    aula_2=", ".join(ids_inseridas[:2]) if ids_inseridas else None,
                    slot_antes=None,
                    slot_depois=None,
                    recurso_antes=None,
                    recurso_depois=None,
                    objetivo_antes=objetivo_antes_iter,
                    objetivo_depois=aval_atual.objetivo,
                    aceito=True,
                    viavel=viavel_repair,
                    motivo=motivo_aceite,
                    duracao_ms=duracao_repair * 1000.0,
                )
        else:
            if operator_metrics is not None:
                operator_metrics.registrar_movimento(
                    etapa="alns",
                    iteracao=iteracao,
                    nome_operador=operador_destroy.nome_operador,
                    variante=DESTROY_VARIANTE,
                    descricao_curta=operador_destroy.descricao_curta,
                    aula_1=f"removidas:{len(ids_removidas)}",
                    aula_2=", ".join(ids_removidas[:2]) if ids_removidas else None,
                    slot_antes=None,
                    slot_depois=None,
                    recurso_antes=None,
                    recurso_depois=None,
                    objetivo_antes=aval_atual.objetivo,
                    objetivo_depois=aval_candidata.objetivo,
                    aceito=False,
                    viavel=viavel_destroy,
                    motivo=motivo_aceite,
                    duracao_ms=duracao_destroy * 1000.0,
                )
                operator_metrics.registrar_movimento(
                    etapa="alns",
                    iteracao=iteracao,
                    nome_operador=operador_repair.nome_operador,
                    variante=REPAIR_VARIANTE,
                    descricao_curta=operador_repair.descricao_curta,
                    aula_1=f"inseridas:{len(ids_inseridas)}",
                    aula_2=", ".join(ids_inseridas[:2]) if ids_inseridas else None,
                    slot_antes=None,
                    slot_depois=None,
                    recurso_antes=None,
                    recurso_depois=None,
                    objetivo_antes=aval_atual.objetivo,
                    objetivo_depois=aval_candidata.objetivo,
                    aceito=False,
                    viavel=viavel_repair,
                    motivo=motivo_aceite,
                    duracao_ms=duracao_repair * 1000.0,
                )

        if melhorou_global:
            recompensa = reward_best
        elif melhorou_corrente and aceito:
            recompensa = reward_improve
        elif aceito:
            recompensa = reward_accept
        else:
            recompensa = reward_reject

        _atualizar_peso(
            operador_destroy,
            recompensa=recompensa,
            reaction_factor=reaction_factor,
            peso_minimo=peso_minimo,
        )
        _atualizar_peso(
            operador_repair,
            recompensa=recompensa,
            reaction_factor=reaction_factor,
            peso_minimo=peso_minimo,
        )

        temperatura = max(temperatura_minima, temperatura * taxa_resfriamento)

        if debug and (iteracao == 1 or iteracao % debug_intervalo == 0 or iteracao == iters or melhorou_global):
            nao_alocadas_atual = total_aulas - sol.total_alocadas()
            print(
                f"[ALNS] it={iteracao:03d} "
                f"obj={aval_atual.objetivo:.4f} "
                f"best={best_global.objetivo:.4f} "
                f"nao_alocadas={nao_alocadas_atual} "
                f"aceito={aceito}"
            )

    sol.alocacoes = best_sol.alocacoes
    sol.ocupado_recurso = best_sol.ocupado_recurso
    sol.ocupado_professor = best_sol.ocupado_professor
    sol.ocupado_curriculo = best_sol.ocupado_curriculo
    sol.ocupado_curso = best_sol.ocupado_curso

    aval_final = avaliador.avaliar(sol)

    return ResultadoALNS(
        avaliacao_inicial=aval_inicial,
        avaliacao_final=aval_final,
        avaliacao_best_global=best_global,
        iteracoes=iteracoes_executadas,
        melhorias_best_global=melhorias_best_global,
        melhorias_corrente=melhorias_corrente,
        movimentos_aceitos=movimentos_aceitos,
        estatisticas_operadores=_estatisticas_operadores(
            operadores_destroy=operadores_destroy,
            operadores_repair=operadores_repair,
        ),
    )
