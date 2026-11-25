"""Contratos do mecanismo comum sem depender de objetos UFES."""

import copy
import random

import pytest

from timetable.solver.alns.mecanismos import (
    Orcamento,
    aceitar_candidata,
    capturar_incumbente,
    chave_incumbente,
    preparar_cronograma,
    preparar_cronograma_absoluto,
    resfriar,
)

pytestmark = pytest.mark.rapido


def test_aceitacao_empate_consume_sorteio_e_melhora_nao():
    rng = random.Random(42)
    antes = rng.getstate()
    args = dict(consistente=True, melhorou_global=False, melhorou_corrente=False,
                score_candidata=10, score_atual=10, temperatura=1,
                temperatura_minima=.05, rng=rng)
    assert aceitar_candidata(**args) == (True, "aceito_sa")
    assert rng.getstate() != antes
    antes = rng.getstate()
    assert aceitar_candidata(**{**args, "melhorou_global": True}) == (True, "melhora_fo")
    assert rng.getstate() == antes
    assert aceitar_candidata(**{**args, "consistente": False}) == (False, "violacao_hard")
    assert rng.getstate() == antes


def test_incumbente_copia_independente_e_prioridade_da_factibilidade():
    sol = {"grade": [1, 2]}
    chave = chave_incumbente(True, 0, 100)
    assert chave < chave_incumbente(False, 1, 0)
    _, _, copia = capturar_incumbente(sol, 100, chave, copy.deepcopy)
    sol["grade"].clear()
    assert copia == {"grade": [1, 2]}


def test_orcamento_preserva_ordem_de_paradas_e_numero_de_iteracoes():
    def relogio():
        raise AssertionError("Estagnação deve ser verificada antes do relógio")

    orcamento = Orcamento(3, 10, 2, 0, relogio)
    assert list(orcamento.iteracoes()) == [1, 2, 3]
    assert orcamento.motivo_parada(2) == "estagnacao"
    assert Orcamento(3, 10, None, 0, lambda: 10).motivo_parada(0) == "tempo"
    assert Orcamento(3, None, None, 0, relogio).motivo_parada(0) is None


@pytest.mark.parametrize("prazo", [float("nan"), float("inf"), float("-inf")])
def test_prazo_monotonico_nao_finito_e_recusado(prazo):
    with pytest.raises(ValueError, match="prazo monotônico"):
        Orcamento(None, 10, None, 5, lambda: 5, prazo_monotonico=prazo)


@pytest.mark.parametrize("teto", [None, 0, -1, float("nan"), float("inf")])
def test_prazo_monotonico_preserva_exigencia_de_teto(teto):
    with pytest.raises(ValueError, match="positivo e finito"):
        Orcamento(None, teto, None, 5, lambda: 5, prazo_monotonico=15)


def test_cronograma_derivado_e_fo_zero():
    t, piso, taxa, meta = preparar_cronograma(
        score_atual=0, temperatura_inicial_modo="auto", temperatura_inicial=5,
        fracao_piora_inicial=.05, temperatura_minima=.05, taxa_resfriamento=.97,
        razao_declinio=.0476, iters=740,
    )
    assert t > piso > 0 and meta["derivado"]
    assert resfriar(t, piso, taxa) > piso
    assert taxa ** 740 == pytest.approx(.0476)


@pytest.mark.parametrize("t0, minima", [(10, .001), (10, 5), (500, .001), (500, 5)])
def test_cronograma_absoluto_atinge_piso_no_horizonte_e_o_preserva(t0, minima):
    horizonte = 740
    temperatura, piso, taxa, meta = preparar_cronograma_absoluto(
        temperatura_inicial=t0, temperatura_minima=minima, iters=horizonte,
    )
    assert temperatura == t0
    assert piso == minima
    assert 0 < taxa < 1
    for _ in range(horizonte // 2):
        temperatura = resfriar(temperatura, piso, taxa)
    assert temperatura == pytest.approx((t0 * minima) ** 0.5)
    for _ in range(horizonte // 2):
        temperatura = resfriar(temperatura, piso, taxa)
    assert temperatura == pytest.approx(minima)
    for _ in range(10):
        temperatura = resfriar(temperatura, piso, taxa)
    assert temperatura == minima
    assert meta["parametrizacao"] == "absoluta"
    assert meta["resfriamento_modo"] == "geometrico"
    assert meta["horizonte_iteracoes"] == horizonte
    assert meta["temperatura_inicial"] == t0
    assert meta["temperatura_minima"] == minima
    assert meta["taxa_resfriamento"] == taxa


@pytest.mark.parametrize("t0, minima", [
    (0, .01), (-1, .01), (1, 0), (1, -.01), (1, 1), (1, 2),
    (float("nan"), .01), (float("inf"), .01), (1, float("nan")),
    (1, float("inf")), (True, .01), (1, False),
])
def test_cronograma_absoluto_rejeita_extremos_invalidos(t0, minima):
    with pytest.raises(ValueError, match="0 < Tmin < T0"):
        preparar_cronograma_absoluto(
            temperatura_inicial=t0, temperatura_minima=minima, iters=740,
        )


@pytest.mark.parametrize("horizonte", [0, -1, 1.5, True, None])
def test_cronograma_absoluto_exige_horizonte_inteiro_positivo(horizonte):
    with pytest.raises(ValueError, match="horizonte inteiro positivo"):
        preparar_cronograma_absoluto(
            temperatura_inicial=50, temperatura_minima=.05, iters=horizonte,
        )
