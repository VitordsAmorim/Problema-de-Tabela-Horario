"""Curvas da incumbente factível, inclusive sem melhorias e com parada antecipada."""

import copy

import pytest

from tests.apoio.alns import rodar
from tests.apoio.caminhos import INSTANCIA_TOY
from tests.apoio.ufes import contexto, inserir
from timetable.problems.ufes.contexto import montar_contexto
from timetable.problems.ufes.solution.solucao import Solucao

pytestmark = pytest.mark.integracao


def test_eventos_reconstroem_curva_por_iteracao(solucao_construtivo_toy):
    ctx = montar_contexto(INSTANCIA_TOY)
    sol = copy.deepcopy(solucao_construtivo_toy.solucao)
    res = rodar(ctx, sol, iters=80, max_iters_sem_melhoria=81)
    pontos = res.historico_fo
    assert pontos[0]["tipo"] == "inicial"
    assert pontos[0]["iteracao"] == pontos[0]["tempo_s"] == 0
    assert pontos[0]["objetivo"] == res.avaliacao_inicial.objetivo
    assert pontos[-1]["tipo"] == "final"
    assert pontos[-1]["iteracao"] == res.iteracoes == 80
    assert pontos[-1]["objetivo"] == res.avaliacao_final.objetivo
    assert [p["tempo_s"] for p in pontos] == sorted(p["tempo_s"] for p in pontos)
    assert all(p["hard_ok"] and p["nao_alocadas"] == 0 for p in pontos)
    assert all(p["tipo"] == "melhoria" for p in pontos[1:-1])
    for anterior, melhoria in zip(pontos, pontos[1:-1], strict=False):
        assert melhoria["objetivo"] < anterior["objetivo"]
    for it, fo in zip(res.trajetoria.iteracoes, res.trajetoria.fo_best_global, strict=False):
        assert [p for p in pontos if p["iteracao"] <= it][-1]["objetivo"] == fo


@pytest.mark.parametrize("parada", ["iteracoes", "tempo", "estagnacao", "interrupcao"])
def test_sem_melhorias_preserva_inicio_e_fim(parada):
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    parametros = {"iters": 3, "max_iters_sem_melhoria": 4}
    if parada == "tempo":
        parametros["tempo_max_s"] = 0.0
    elif parada == "estagnacao":
        parametros["max_iters_sem_melhoria"] = 1
    elif parada == "interrupcao":
        def interromper(_):
            raise KeyboardInterrupt
        parametros["progresso"] = interromper
    res = rodar(ctx, sol, **parametros)
    inicio, fim = res.historico_fo
    assert inicio["tipo"] == "inicial" and fim["tipo"] == "final"
    assert inicio["objetivo"] == fim["objetivo"] == 0
    assert fim["tempo_s"] >= inicio["tempo_s"] == 0
    assert fim["iteracao"] == res.iteracoes
    assert res.iteracoes == {"iteracoes": 3, "tempo": 0, "estagnacao": 1,
                             "interrupcao": 1}[parada]


def test_primeira_solucao_factivel_nao_se_confunde_com_fo_parcial():
    ctx, sol = contexto(), Solucao()
    res = rodar(ctx, sol, iters=2)
    inicio, melhoria, fim = res.historico_fo
    assert inicio["nao_alocadas"] == 1
    assert melhoria["tipo"] == "melhoria"
    assert melhoria["hard_ok"] and melhoria["nao_alocadas"] == 0
    assert fim["hard_ok"] and fim["nao_alocadas"] == 0
    assert melhoria["objetivo"] == fim["objetivo"]
