"""Regressões sem preservar a trajetória dos operadores defeituosos arquivados."""

import copy
import random

import pytest

from timetable.solver.construtivo import construir_solucao
from tests.test_solver_interface import rodar
from timetable.experiments.pipeline import montar_contexto
from tests.conftest import INSTANCIA_TOY


def test_fo_construtivo_mrv_lcv_permanece_26(ctx_toy, solucao_construtivo_toy):
    res = ctx_toy["avaliador"].avaliar(solucao_construtivo_toy.solucao)
    assert res.hard_ok and res.objetivo == pytest.approx(26.0)


def test_construtivo_reprodutivel(ctx_toy):
    c = ctx_toy

    def construir():
        return construir_solucao(
            "fo_gulosa_cpp",
            c["problema"],
            c["aulas"],
            c["doms"],
            cache=c["cache"],
            avaliador=c["avaliador"],
            rng=random.Random(42),
        )

    assert construir().solucao == construir().solucao


def test_alns_reprodutivel_e_nao_perde_melhor_admissivel(solucao_construtivo_toy):
    ctx = montar_contexto(INSTANCIA_TOY)
    a = copy.deepcopy(solucao_construtivo_toy.solucao)
    b = copy.deepcopy(a)
    inicial = ctx.avaliador.avaliar(a)
    r1, r2 = rodar(ctx, a, iters=30), rodar(ctx, b, iters=30)
    assert a == b and r1.trajetoria == r2.trajetoria
    assert r1.avaliacao_final.hard_ok
    assert r1.avaliacao_final.objetivo <= inicial.objetivo
    assert r1.trajetoria.fo_best_global == sorted(r1.trajetoria.fo_best_global, reverse=True)
