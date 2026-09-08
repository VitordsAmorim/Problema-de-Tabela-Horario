"""Oráculo completo independente, por componente e por trajetória."""

import copy
import random

import pytest

from timetable.evaluation.incremental import InsercaoIncremental
from timetable.experiments.pipeline import montar_contexto
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.alns import _listar_candidatos_viaveis
from tests.conftest import RAIZ
from tests.test_solver_interface import rodar


@pytest.mark.parametrize("nome", ["toy_UFES.ctt", "ALG_20232.txt", "ALG_20241.txt",
                                  "VIX_20232.txt", "VIX_20241.txt"])
def test_delta_seis_componentes_em_sequencia_de_insercoes_e_remocoes(nome):
    ctx = montar_contexto(RAIZ / "data" / "instances" / nome)
    sol = Solucao()
    incremental = InsercaoIncremental(ctx.avaliador)
    rng = random.Random(178)
    aulas = list(ctx.aulas)
    rng.shuffle(aulas)
    verificadas = 0
    for aula in aulas:
        candidatos = _listar_candidatos_viaveis(
            sol=sol, problema=ctx.problema, aula=aula, doms=ctx.doms,
            cache=ctx.cache, checar_regras_de_dominio=True,
        )
        rng.shuffle(candidatos)
        for op, prof in candidatos[:5]:
            original = copy.deepcopy(sol)
            previstas = incremental.penalidades_insercao(sol, aula, op.periodo, op.recurso, prof)
            objetivo = incremental.objetivo_insercao(sol, aula, op.periodo, op.recurso, prof)
            assert sol == original
            alocar(sol, ctx.problema, aula, op.periodo, op.recurso, prof)
            completa = ctx.avaliador.avaliar(sol)
            assert previstas == completa.soft_penalidades
            assert objetivo == completa.objetivo
            desalocar(sol, ctx.problema, aula)
            assert sol == original
            verificadas += 1
        if candidatos:
            op, prof = candidatos[0]
            alocar(sol, ctx.problema, aula, op.periodo, op.recurso, prof)
    assert verificadas >= 20


def test_trajetoria_incremental_igual_completa_740_iteracoes(solucao_construtivo_toy):
    ctx = montar_contexto(RAIZ / "data" / "instances" / "toy_UFES.ctt")
    a = copy.deepcopy(solucao_construtivo_toy.solucao)
    b = copy.deepcopy(a)
    params = dict(iters=740, max_iters_sem_melhoria=741)
    completo = rodar(ctx, a, avaliacao_incremental=False, **params)
    incremental = rodar(ctx, b, avaliacao_incremental=True, **params)
    assert a == b
    assert completo.trajetoria == incremental.trajetoria
    assert completo.avaliacao_final == incremental.avaliacao_final
