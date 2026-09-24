"""Regressões sem preservar a trajetória dos operadores defeituosos arquivados."""

import copy
import random

import pytest

from tests.apoio.alns import rodar
from tests.apoio.caminhos import INSTANCIA_TOY
from timetable.problems.ufes.contexto import montar_contexto
from timetable.solver.construtivos.ufes.construtivo import construir_solucao

pytestmark = pytest.mark.regressao


def test_fo_construtivo_mrv_lcv_com_pesos_antigos():
    # Mantém os seis pesos antigos explicitamente, usando a métrica vigente.
    # O total coincide neste caso; isso não equivale a restaurar a fórmula v3.
    # As execuções atuais da Toy usam o perfil unificado, testado separadamente.
    ctx = montar_contexto(INSTANCIA_TOY, pesos_soft={
        "estabilidade_sala": 2, "estabilidade_horario": 1, "janelas_professor": 3,
        "compactacao_curriculo": 1, "optativas_turno": 1, "sobrecarga_professor": 4,
    })
    construida = construir_solucao(
        "guloso_restricao_mrv_lcv", ctx.problema, ctx.aulas, ctx.doms,
        cache=ctx.cache, avaliador=ctx.avaliador, rng=random.Random(7),
    )
    res = ctx.avaliador.avaliar(construida.solucao)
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
