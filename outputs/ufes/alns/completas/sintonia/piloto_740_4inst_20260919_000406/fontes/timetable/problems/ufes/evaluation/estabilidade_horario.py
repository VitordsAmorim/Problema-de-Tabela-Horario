"""
timetable.problems.ufes.evaluation.estabilidade_horario
=========================================

Soft de estabilidade de horario: penaliza dispersao temporal das aulas
de um mesmo curso ao longo da semana, premiando alocacoes em horarios
recorrentes (mesmo horario em dias distintos).
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.problems.ufes.evaluation.components import SoftResult


def estabilidade_horario(sol: Solucao, aula_por_id: Dict[str, Aula]) -> SoftResult:
    """
    Penaliza instabilidade de horário (período) dentro do mesmo curso.

    Para cada curso:
      - coleta os períodos das aulas alocadas desse curso;
      - encontra o período modal (mais frequente);
      - penalidade = n_aulas - freq_modal
        (quantas aulas ficaram fora do período mais comum).
    """
    periodos_por_curso: Dict[str, List[int]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue
        aula = aula_por_id.get(id_aula)
        if aula is None:
            continue

        periodos_por_curso.setdefault(aula.codigo_curso, []).append(al.periodo.horario)

    penalidade_total = 0.0
    detalhe_por_curso: Dict[str, Any] = {}

    for cod_curso, periodos in sorted(periodos_por_curso.items()):
        if not periodos:
            detalhe_por_curso[cod_curso] = {
                "periodos": [],
                "freq_por_periodo": {},
                "periodo_modal": None,
                "freq_modal": 0,
                "penalidade": 0.0,
            }
            continue

        cont = Counter(periodos)
        freq_modal = max(cont.values())
        # Desempate de apresentação; a penalidade depende somente da frequência.
        periodo_modal = min(h for h, n in cont.items() if n == freq_modal)

        n = len(periodos)
        pen = n - freq_modal  # >= 0

        penalidade_total += float(pen)
        detalhe_por_curso[cod_curso] = {
            "periodos": sorted(periodos),
            "freq_por_periodo": dict(sorted(cont.items())),
            "periodo_modal": int(periodo_modal),
            "freq_modal": int(freq_modal),
            "n_aulas": int(n),
            "penalidade": float(pen),
        }

    return SoftResult(
        nome="estabilidade_horario",
        penalidade=float(penalidade_total),
        breakdown={
            "por_curso": detalhe_por_curso,
            "penalidade_total": float(penalidade_total),
        },
    )
