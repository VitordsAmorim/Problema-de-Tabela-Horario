"""Interface do único solver de produção: ALNS proposto com seleção reativa."""

from __future__ import annotations

import inspect
import random

from timetable.core.resultado import ResultadoSolver

from timetable.solver.alns.ufes.algoritmo import alns_search


def _filtrar_params(func, params):
    aceitos = set(inspect.signature(func).parameters)
    desconhecidos = set(params) - aceitos
    if desconhecidos:
        raise ValueError(f"Parâmetros desconhecidos: {sorted(desconhecidos)}")
    return dict(params)


def solver_alns_proposto(sol, ctx, *, params: dict, rng: random.Random, **extras):
    res = alns_search(
        sol=sol,
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        avaliador=ctx.avaliador,
        cache=ctx.cache,
        rng=rng,
        **_filtrar_params(alns_search, params),
        **extras,
    )
    return ResultadoSolver(
        "alns_proposto", res.avaliacao_final, res.avaliacao_best_global, sol, res.iteracoes, res
    )


SOLVERS = {"alns_proposto": solver_alns_proposto}
