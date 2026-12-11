"""Integração dos extremos térmicos com a execução e os registros UFES."""

import random
from itertools import count
from unittest.mock import patch

import pytest

from tests.apoio.ufes import contexto, inserir
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.mecanismos import Orcamento
from timetable.solver.alns.ufes import algoritmo
from timetable.solver.alns.ufes.algoritmo import alns_search
from timetable.solver.alns.ufes.parametros import ParametrosALNS
from timetable.solver.alns.ufes.preparacao import preparar_busca

pytestmark = pytest.mark.rapido


def test_extremos_absolutos_independem_da_pontuacao_inicial():
    parametros = ParametrosALNS.de_mapeamento({
        "iters": 4, "temperatura_inicial": 100, "temperatura_minima": 1,
    })
    preparadas = []
    for completa in (False, True):
        ctx, sol = contexto(), Solucao()
        if completa:
            inserir(ctx, sol)
        preparadas.append(preparar_busca(sol, ctx, parametros, random.Random(42), None))
    assert preparadas[0].estado.pontuacao != preparadas[1].estado.pontuacao
    assert preparadas[0].controle.cronograma_efetivo == preparadas[1].controle.cronograma_efetivo
    assert preparadas[0].controle.temperatura == 100


def test_execucao_registra_curva_geometrica_absoluta_e_resultado_factivel():
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    parametros = ParametrosALNS.de_mapeamento({
        "iters": 4, "temperatura_inicial": 100, "temperatura_minima": 1,
    })
    resultado = alns_search(sol, ctx, parametros=parametros, rng=random.Random(42))
    assert resultado.iteracoes == 4
    assert resultado.avaliacao_final.hard_ok
    assert resultado.trajetoria.temperatura == pytest.approx([10 ** 1.5, 10, 10 ** .5, 1])
    assert resultado.cronograma_efetivo["parametrizacao"] == "absoluta"
    assert resultado.cronograma_efetivo["temperatura_inicial"] == 100
    assert resultado.cronograma_efetivo["temperatura_minima"] == 1
    assert resultado.cronograma_efetivo["horizonte_iteracoes"] == 4


def test_execucao_temporal_continua_apos_horizonte_termico_no_piso():
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    parametros = ParametrosALNS.de_mapeamento({
        "iters": 2, "temperatura_inicial": 100, "temperatura_minima": 1,
        "tempo_max_s": 1, "max_iters_sem_melhoria": None,
    })
    ticks = count()
    with patch("time.perf_counter", side_effect=lambda: next(ticks) / 100):
        resultado = alns_search(
            sol, ctx, parametros=parametros, rng=random.Random(42), criterio_parada="tempo",
        )
    assert resultado.iteracoes > 2
    assert resultado.cronograma_efetivo["horizonte_iteracoes"] == 2
    assert resultado.trajetoria.temperatura[:2] == pytest.approx([10, 1])
    assert set(resultado.trajetoria.temperatura[2:]) == {1.0}
    assert resultado.avaliacao_final.hard_ok


@pytest.mark.parametrize(("termico", "instantes", "esperado"), [
    ({"temperatura_inicial_modo": "fixo", "temperatura_inicial": 1}, [106, 109],
     {"iteracao": 0, "tempo_s": 2, "no_prazo": True}),
    ({"iters": 2}, [106, 109, 115], {"iteracao": 2, "tempo_s": 9, "no_prazo": True}),
    ({"iters": 8}, [106, 109], None),
    ({"iters": 1}, [120], {"iteracao": 1, "tempo_s": 20, "no_prazo": False}),
])
def test_instante_do_primeiro_piso_no_relogio_da_busca(monkeypatch, termico, instantes, esperado):
    ctx, sol = contexto(), Solucao()
    inserir(ctx, sol)
    parametros = ParametrosALNS.de_mapeamento({
        "temperatura_inicial": 4, "temperatura_minima": 1, "tempo_max_s": 20,
        "max_iters_sem_melhoria": None, **termico,
    })
    agora = 102
    relogio = Orcamento(None, 20, None, 100, lambda: agora, prazo_monotonico=120)
    resfriar = algoritmo.resfriar
    passos = iter(instantes)

    def atualizar(*args):
        nonlocal agora
        agora = next(passos)
        return resfriar(*args)

    def progresso(info):
        nonlocal agora
        if info["iteracao"] == len(instantes):
            agora = 120

    monkeypatch.setattr(algoritmo, "resfriar", atualizar)
    r = alns_search(sol, ctx, parametros=parametros, rng=random.Random(42), progresso=progresso,
                    criterio_parada="tempo", orcamento_temporal=relogio)
    assert r.primeiro_piso == esperado
    assert r.iteracoes == len(instantes)
