"""
timetable.problems.ufes.evaluation.f_objetivo
===============================

Combinacao ponderada das penalidades soft.

Recebe a lista de SoftResult produzida pelos componentes e um dicionario
de pesos {nome_componente: peso} e devolve:

    (custo_total, custos_ponderados_por_nome,
     penalidades_brutas_por_nome, detalhes_por_nome)

Essa quadrupla e o "raw" da funcao objetivo - o avaliador a usa para
construir relatorios e expor o valor f(s) consumido pela busca local.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from timetable.problems.ufes.evaluation.components import SoftResult


def combinar_softs(
    resultados: List[SoftResult],
    pesos_soft: Dict[str, float] | None = None,
) -> Tuple[float, Dict[str, float], Dict[str, float], Dict[str, Any]]:
    """Aplica os pesos explícitos e devolve total, custos, penalidades brutas e detalhes."""
    from timetable.problems.ufes.evaluation.pesos import validar_pesos
    pesos_soft = validar_pesos(pesos_soft)

    total = 0.0
    custos: Dict[str, float] = {}
    penalidades: Dict[str, float] = {}
    detalhes: Dict[str, Any] = {}

    for r in resultados:
        w = float(pesos_soft[r.nome])
        custo = float(r.penalidade) * w

        penalidades[r.nome] = float(r.penalidade)
        custos[r.nome] = float(custo)
        detalhes[r.nome] = r.breakdown

        total += custo

    return total, custos, penalidades, detalhes
