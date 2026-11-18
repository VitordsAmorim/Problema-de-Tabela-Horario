"""
timetable.problems.ufes.evaluation.estabilidade_sala
======================================

Soft de estabilidade de sala: penaliza alocacao de aulas do mesmo curso
em recursos fisicos distintos ao longo da semana, incentivando que cada
curso ocupe sempre a(s) mesma(s) sala(s).
"""

from __future__ import annotations

from typing import Any, Dict

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.problems.ufes.evaluation.components import SoftResult


def estabilidade_sala(sol: Solucao, aula_por_id: Dict[str, Aula]) -> SoftResult:
    """Conta, por disciplina, os recursos distintos além do primeiro e detalha essa penalidade."""
    recursos_por_curso: Dict[str, set[str]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue
        aula = aula_por_id.get(id_aula)
        if aula is None:
            continue
        recursos_por_curso.setdefault(aula.codigo_curso, set()).add(al.recurso.codigo)

    penalidade_total = 0.0
    detalhe_por_curso: Dict[str, Any] = {}

    for cod_curso, recursos in recursos_por_curso.items():
        k = len(recursos)
        pen = max(0, k - 1)
        penalidade_total += float(pen)

        detalhe_por_curso[cod_curso] = {
            "salas_distintas": sorted(recursos),
            "qtd_salas": k,
            "penalidade": float(pen),
        }

    return SoftResult(
        nome="estabilidade_sala",
        penalidade=float(penalidade_total),
        breakdown={"por_curso": detalhe_por_curso},
    )
