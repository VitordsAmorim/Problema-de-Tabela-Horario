"""
timetable.evaluation.janelas_professor (v1)
===========================================

Períodos vagos entre aulas do professor (identificador histórico v1).

Definicao: penaliza, por dia, a quantidade de buracos entre a primeira
e a ultima aula do professor. Formalmente: gaps = span_dia - qtd_aulas_dia.

E a primeira formulacao implementada; mantida para comparacao historica
nos experimentos. Veja janelas_professor_v2.py e _v3.py para formulacoes
alternativas.
"""

from __future__ import annotations

from typing import Any, Dict, List

from timetable.models.aula import Aula
from timetable.solution.solucao import Solucao
from timetable.evaluation.components import SoftResult


def periodos_vagos_professor(
    sol: Solucao,
    aula_por_id: Dict[str, Aula],
    dias: int,
) -> SoftResult:
    """
    Penaliza janelas (gaps) no horário de cada professor, por dia.

    Para cada professor e cada dia:
      - considera os períodos onde ele tem aula;
      - gaps = (max_periodo - min_periodo + 1) - qtd_aulas_no_dia
      - soma gaps no total.
    """
    # prof -> dia -> lista de periodos
    periodos_por_prof_dia: Dict[str, Dict[int, List[int]]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue

        prof = getattr(al, "professor", None)
        if not prof:
            continue

        dia = al.periodo.dia
        horario = al.periodo.horario

        periodos_por_prof_dia.setdefault(prof, {}).setdefault(dia, []).append(horario)

    penalidade_total = 0.0
    detalhe: Dict[str, Any] = {"por_professor": {}}

    for prof, por_dia in periodos_por_prof_dia.items():
        detalhe_prof: Dict[str, Any] = {"dias": {}, "penalidade": 0.0}
        pen_prof = 0

        for d in range(dias):
            ps = por_dia.get(d, [])
            if len(ps) <= 1:
                # zero ou uma aula no dia => sem janela
                detalhe_prof["dias"][d] = {
                    "periodos": sorted(ps),
                    "gaps": 0,
                }
                continue

            ps_sorted = sorted(ps)
            pmin = ps_sorted[0]
            pmax = ps_sorted[-1]
            span = pmax - pmin + 1
            gaps = span - len(ps_sorted)

            pen_prof += gaps
            detalhe_prof["dias"][d] = {
                "periodos": ps_sorted,
                "gaps": int(gaps),
                "pmin": int(pmin),
                "pmax": int(pmax),
            }

        detalhe_prof["penalidade"] = float(pen_prof)
        detalhe["por_professor"][prof] = detalhe_prof
        penalidade_total += float(pen_prof)

    return SoftResult(
        nome="janelas_professor",
        penalidade=float(penalidade_total),
        breakdown=detalhe,
    )


# Preserva importações históricas. Esta métrica não participa da FO de produção.
janelas_professor = periodos_vagos_professor
