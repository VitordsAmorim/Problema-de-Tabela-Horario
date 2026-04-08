from __future__ import annotations

from typing import Any, Dict, List

from timetable.models.aula import Aula
from timetable.solution.solucao import Solucao
from timetable.evaluation.components import SoftResult


def sobrecarga_professor(
    sol: Solucao,
    aula_por_id: Dict[str, Aula],
    periodos_por_dia: int,
    dias: int,
) -> SoftResult:
    """
    Penaliza sobrecarga de transição noturno→matutino por professor.

    Para cada par de dias consecutivos (D, D+1):
      - se o professor tem aula no último período do dia D
        E no primeiro período do dia D+1,
        penalidade += 1.

    Equivale à restrição S6 do construtor_ic (C++), com peso original 1000.
    """
    # prof -> dia -> set de períodos alocados
    periodos_por_prof_dia: Dict[str, Dict[int, List[int]]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue

        prof = getattr(al, "professor", None)
        if not prof:
            continue

        dia = al.slot.dia
        periodo = al.slot.periodo

        periodos_por_prof_dia.setdefault(prof, {}).setdefault(dia, []).append(periodo)

    penalidade_total = 0.0
    detalhe: Dict[str, Any] = {"por_professor": {}}

    ultimo_periodo = periodos_por_dia - 1
    primeiro_periodo = 0

    for prof, por_dia in periodos_por_prof_dia.items():
        ocorrencias: List[Dict[str, int]] = []

        for d in range(dias - 1):           # D vai de 0 até dias-2
            periodos_d    = por_dia.get(d,     [])
            periodos_d1   = por_dia.get(d + 1, [])

            tem_noturno   = ultimo_periodo   in periodos_d
            tem_matutino  = primeiro_periodo in periodos_d1

            if tem_noturno and tem_matutino:
                ocorrencias.append({"dia_noturno": d, "dia_matutino": d + 1})

        pen_prof = float(len(ocorrencias))
        penalidade_total += pen_prof

        detalhe["por_professor"][prof] = {
            "penalidade": pen_prof,
            "ocorrencias": ocorrencias,
        }

    return SoftResult(
        nome="sobrecarga_professor",
        penalidade=float(penalidade_total),
        breakdown=detalhe,
    )
