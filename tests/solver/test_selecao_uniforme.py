"""O controle conserva aquecimento e sorteios, sem realimentação pela FO."""

import random

import pytest

from timetable.solver.alns.selecao import SelecaoReativa, SelecaoUniforme

pytestmark = pytest.mark.rapido


def test_uniforme_mesmos_sorteios_sem_atualizacao_e_fo_nao_altera_probabilidade():
    a, b = random.Random(42), random.Random(42)
    reativa = SelecaoReativa(["a", "b", "c"], rng=a)
    uniforme = SelecaoUniforme(["a", "b", "c"], rng=b)
    escolhas = []
    for i in range(30):
        x, y = reativa.escolher(), uniforme.escolher()
        assert x == y and a.getstate() == b.getstate()
        escolhas.append(y)
        uniforme.registrar(y, 1 if y == "a" else 1e9)
        if i % 5 == 4:
            antes = b.getstate()
            uniforme.atualizar()
            assert antes == b.getstate()
    assert set(escolhas[:3]) == {"a", "b", "c"}
    assert uniforme.snapshot_probabilidades() == dict.fromkeys(["a", "b", "c"], 1 / 3)
    stats = uniforme.snapshot_estatisticas()
    assert sum(x["n_usos_execucao"] for x in stats.values()) == 30
    assert all(x["ultima_atualizacao"] is None for x in stats.values())
