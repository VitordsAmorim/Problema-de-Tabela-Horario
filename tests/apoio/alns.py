"""Execuções ALNS curtas com parâmetros explícitos e semente controlada."""

import random

from timetable.solver.alns.ufes.algoritmo import alns_search
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS
from timetable.solver.alns.ufes.parametros import ParametrosALNS


def params(**overrides):
    return {
        **PARAMETROS_ALNS,
        "iters": 10,
        "max_iters_sem_melhoria": 11,
        "tempo_max_s": None,
        "normalizar_pesos_por_tempo": False,
        **overrides,
    }


def rodar(ctx, sol, **overrides):
    extras = {
        nome: overrides.pop(nome)
        for nome in ("progresso", "operator_metrics", "criterio_parada")
        if nome in overrides
    }
    return alns_search(
        sol=sol,
        contexto=ctx,
        rng=random.Random(42),
        parametros=ParametrosALNS.de_mapeamento(params(**overrides)),
        **extras,
    )
