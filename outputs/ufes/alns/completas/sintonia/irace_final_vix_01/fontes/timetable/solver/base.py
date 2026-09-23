"""Interface do único solver de produção: ALNS proposto com seleção reativa."""

from __future__ import annotations

import inspect
import random
from dataclasses import dataclass
from typing import Any

from timetable.solver.alns import alns_search


@dataclass
class ResultadoSolver:
    nome_solver: str
    avaliacao_final: Any
    avaliacao_best: Any
    solucao_best: Any
    iteracoes: int
    resultado_bruto: Any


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
