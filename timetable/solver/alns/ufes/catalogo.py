"""Catálogo canônico e contadores dos operadores de cada execução UFES."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from timetable.solver.alns.ufes.destrutivos import (
    DESCRICOES_DESTROY as _ALNS_DESCRICOES_DESTROY,
)
from timetable.solver.alns.ufes.destrutivos import (
    DESTROY_OPS_DISPONIVEIS as _ALNS_DESTROY_OPS,
)
from timetable.utils.operator_metrics import OperatorMetricsCollector

DESTROY_VARIANTE = "destroy"
REPAIR_VARIANTE = "repair"


@dataclass
class _OperatorState:
    """Identifica um operador e acumula seu uso, aceitações e ganhos durante uma busca."""
    tipo_operador: str
    nome_operador: str
    descricao_curta: str
    peso: float = 1.0
    vezes_usado: int = 0
    melhorias: int = 0
    aceitos: int = 0
    ganho_fo: float = 0.0


DESTROY_OPERATOR_STATES: Sequence[_OperatorState] = tuple(
    _OperatorState(
        tipo_operador="destroy",
        nome_operador=nome,
        descricao_curta=_ALNS_DESCRICOES_DESTROY.get(nome, nome),
    )
    for nome in _ALNS_DESTROY_OPS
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
    # ------------------------------------------------------------------
    # Adicionados de Kiefer et al. (2017): Algoritmos 4 e 5.
    # ------------------------------------------------------------------
    _OperatorState(
        tipo_operador="repair",
        nome_operador="regret_repair",
        descricao_curta="5-regret: prioriza aulas com pior custo de oportunidade.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="greedy_noise_repair",
        descricao_curta="Greedy com ruido uniforme no custo de insercao.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="regret_noise_repair",
        descricao_curta="5-regret com ruido uniforme no custo de insercao.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="2stage_best_repair",
        descricao_curta="2-stage: prioridade SD/LD/random + atribuicao melhor primeiro.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="2stage_best_noise_repair",
        descricao_curta="2-stage best com ruido na prioridade (nu) e no custo (mu).",
    ),
    # ------------------------------------------------------------------
    # Reparos soft-especificos (timetable/solver/reparos/): reinserem na
    # posicao viavel de menor custo de UMA soft (desempate pela FO).
    # ------------------------------------------------------------------
    _OperatorState(
        tipo_operador="repair",
        nome_operador="sobrecarga_professor_repair",
        descricao_curta="Reinsere minimizando a soft sobrecarga_professor (dupla jornada, noturno->matutino).",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="compactacao_curriculo_repair",
        descricao_curta="Reinsere minimizando a soft compactacao_curriculo (aulas isoladas no dia do curriculo).",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="janelas_professor_repair",
        descricao_curta="Reinsere minimizando períodos vagos entre aulas do professor no mesmo dia.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="optativas_turno_repair",
        descricao_curta="Reinsere minimizando a soft optativas_turno (optativa fora do turno do curriculo).",
    ),
)


def _clonar_operadores(definicoes: Sequence[_OperatorState]) -> List[_OperatorState]:
    """Cria estados novos para impedir que contadores vazem entre execuções."""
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
    """Apresenta ao coletor os nomes, tipos e descrições dos operadores ativos."""
    if operator_metrics is None:
        return

    for operador in operadores:
        variante = DESTROY_VARIANTE if operador.tipo_operador == "destroy" else REPAIR_VARIANTE
        operator_metrics.registrar_operador(
            operador.nome_operador,
            variante,
            operador.descricao_curta,
        )
