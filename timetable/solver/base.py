"""Interface e registro do ALNS UFES."""

from __future__ import annotations

import random
from collections.abc import Mapping
from typing import Any

from timetable.core.resultado import ResultadoSolver
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.ufes.algoritmo import alns_search
from timetable.solver.alns.ufes.estado import ContextoALNS
from timetable.solver.alns.ufes.parametros import ParametrosALNS


def solver_alns_proposto(
    sol: Solucao,
    ctx: ContextoALNS,
    *,
    params: Mapping[str, Any] | ParametrosALNS,
    rng: random.Random,
    **extras,
) -> ResultadoSolver:
    """Adapta os parâmetros ao ALNS UFES e empacota sua saída no contrato comum dos solvers."""
    parametros = (
        params if isinstance(params, ParametrosALNS) else ParametrosALNS.de_mapeamento(params)
    )
    res = alns_search(
        sol=sol,
        contexto=ctx,
        parametros=parametros,
        rng=rng,
        **extras,
    )
    return ResultadoSolver(
        "alns_proposto", res.avaliacao_final, res.avaliacao_best_global, sol, res.iteracoes, res
    )


SOLVERS = {"alns_proposto": solver_alns_proposto}
