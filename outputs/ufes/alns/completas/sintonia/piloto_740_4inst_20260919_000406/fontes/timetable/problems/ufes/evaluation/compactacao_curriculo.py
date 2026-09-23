"""
timetable.problems.ufes.evaluation.compactacao_curriculo
==========================================

Soft de compactacao dos curriculos: penaliza dias em que um curriculo
tem poucas aulas isoladas (gaps internos), incentivando aulas concentradas
em poucos dias da semana.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set
from timetable.problems.ufes.evaluation.components import SoftResult
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.solution.solucao import Solucao


def compactacao_curriculo(
    sol: Solucao,
    aula_por_id: Dict[str, Aula],
    *,
    dias: int,
    horarios_por_dia: int,
) -> SoftResult:
    """
    Curriculum Compactness (ITC-style simplificada):
    Para cada currículo e dia, penaliza aulas isoladas:
      - uma aula no período p é isolada se NÃO existe aula no currículo em p-1 nem em p+1.

    Penalidade total = soma de isoladas em todos os currículos/dias.
    """
    # ocupação: curriculo -> dia -> set(periodos)
    ocup: Dict[str, Dict[int, Set[int]]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue
        aula = aula_por_id.get(id_aula)
        if aula is None:
            continue

        d = al.periodo.dia
        p = al.periodo.horario

        for cur in getattr(aula, "curriculos", []):
            ocup.setdefault(cur, {}).setdefault(d, set()).add(p)

    penalidade_total = 0.0
    detalhe_por_curr: Dict[str, Any] = {}

    for cur, por_dia in ocup.items():
        pen_cur = 0.0
        dias_det: Dict[int, Any] = {}

        for d in range(dias):
            periodos = sorted(por_dia.get(d, set()))
            if not periodos:
                dias_det[d] = {"periodos": [], "isoladas": [], "penalidade": 0.0}
                continue

            s = set(periodos)
            isoladas: List[int] = []
            for p in periodos:
                tem_ant = (p - 1) in s
                tem_pos = (p + 1) in s
                if not tem_ant and not tem_pos:
                    isoladas.append(p)

            pen_dia = float(len(isoladas))
            pen_cur += pen_dia

            dias_det[d] = {
                "periodos": periodos,
                "isoladas": isoladas,
                "penalidade": pen_dia,
            }

        penalidade_total += pen_cur
        detalhe_por_curr[cur] = {
            "penalidade": float(pen_cur),
            "por_dia": dias_det,
        }

    return SoftResult(
        nome="compactacao_curriculo",
        penalidade=float(penalidade_total),
        breakdown={"por_curriculo": detalhe_por_curr},
    )
