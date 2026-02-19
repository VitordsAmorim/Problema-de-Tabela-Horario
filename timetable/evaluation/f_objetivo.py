from __future__ import annotations

from typing import Any, Dict, List, Tuple

from timetable.evaluation.components import SoftResult


def combinar_softs(
    resultados: List[SoftResult],
    pesos_soft: Dict[str, float] | None = None,
) -> Tuple[float, Dict[str, float], Dict[str, float], Dict[str, Any]]:
    pesos_soft = pesos_soft or {}

    total = 0.0
    custos: Dict[str, float] = {}
    penalidades: Dict[str, float] = {}
    detalhes: Dict[str, Any] = {}

    for r in resultados:
        w = float(pesos_soft.get(r.nome, 1.0))
        custo = float(r.penalidade) * w

        penalidades[r.nome] = float(r.penalidade)
        custos[r.nome] = float(custo)
        detalhes[r.nome] = r.breakdown

        total += custo

    return total, custos, penalidades, detalhes
