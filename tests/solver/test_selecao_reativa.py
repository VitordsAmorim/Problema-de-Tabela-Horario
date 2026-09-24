"""Contratos das equações, janelas e exploração sem alterar o gerador aleatório."""
import random

import pytest

from timetable.solver.alns.selecao.selecao_reativa import SelecaoReativa

pytestmark = pytest.mark.integracao


def test_probabilidade_usa_segmento_e_nao_media_acumulada():
    s = SelecaoReativa(["A", "B"], B=2)
    s.registrar("A", 1000)
    s.registrar("B", 10)
    s.atualizar()
    s.registrar("A", 10)
    s.registrar("B", 100)
    s.atualizar()
    stats = s.snapshot_estatisticas()
    assert stats["A"]["pontuacao_media_execucao"] == 505
    assert stats["B"]["pontuacao_media_execucao"] == 55
    assert stats["A"]["prob"] == pytest.approx(100 / 101)
    for nm, media in [("A", 10), ("B", 100)]:
        janela = stats[nm]["ultima_atualizacao"]
        assert janela["media_utilizada"] == janela["media_observada"] == media
        assert janela["iteracao_inicio"] == 3 and janela["iteracao_fim"] == 4
        assert janela["n_observacoes"] == 1 and not janela["imputada"]
        assert janela["q"] == (1 / media) ** 2
        assert stats[nm]["n_usos_pendentes"] == 0


def test_imputacao_media_das_medias_e_janela_pendente():
    s = SelecaoReativa(["A", "B", "C"], B=4)
    for _ in range(3):
        s.registrar("A", 10)
    s.registrar("B", 30)
    s.atualizar()
    antes = s.snapshot_estatisticas()
    c = antes["C"]["ultima_atualizacao"]
    assert c["media_observada"] is None and c["n_observacoes"] == 0
    assert c["media_utilizada"] == 20 and c["imputada"]
    s.registrar("C", 50)
    depois = s.snapshot_estatisticas()
    assert depois["C"]["n_usos_pendentes"] == 1
    assert depois["C"]["ultima_atualizacao"] == c
    assert depois["C"]["prob"] == antes["C"]["prob"]
    assert depois["C"]["pontuacao_media_execucao"] == 50
    c["media_utilizada"] = -1
    assert s.snapshot_estatisticas()["C"]["ultima_atualizacao"]["media_utilizada"] == 20


def test_sem_observacoes_preserva_distribuicao_e_ultima_janela():
    s = SelecaoReativa(["A", "B"])
    assert s.snapshot_estatisticas()["A"]["ultima_atualizacao"] is None
    s.atualizar()
    assert s.snapshot_probabilidades() == {"A": 0.5, "B": 0.5}
    s.registrar("A", 10)
    s.atualizar()
    antes = s.snapshot_estatisticas()
    s.atualizar()
    assert s.snapshot_estatisticas() == antes


def test_zero_usa_eps_e_probabilidades_normalizadas():
    s = SelecaoReativa(["A", "B"], eps=0.5, delta=2)
    s.registrar("A", 0)
    s.registrar("B", 2)
    s.atualizar()
    assert s.snapshot_probabilidades() == {"A": 4 / 4.25, "B": 0.25 / 4.25}


def test_aquecimento_sem_reposicao_nao_reinicia_e_snapshot_nao_sorteia():
    rng = random.Random(42)
    s = SelecaoReativa(["A", "B", "C"], rng=rng)
    assert {s.escolher() for _ in range(3)} == {"A", "B", "C"}
    estado = rng.getstate()
    s.snapshot_estatisticas()
    s.snapshot_probabilidades()
    assert rng.getstate() == estado
    s.registrar("A", 10)
    s.atualizar()
    assert s._operadores_pendentes == []


def test_json_do_solver_reproduz_ultima_janela_e_preserva_segmento_parcial(
    solucao_construtivo_toy
):
    import copy

    from tests.apoio.alns import rodar
    from tests.apoio.caminhos import RAIZ
    from timetable.problems.ufes.contexto import montar_contexto
    ctx = montar_contexto(RAIZ / "data/instances/ufes/toy_UFES.ctt")
    sol = copy.deepcopy(solucao_construtivo_toy.solucao)
    resultado = rodar(ctx, sol, iters=25, max_iters_sem_melhoria=26, selecao_reativa_b=10)
    t = resultado.trajetoria
    for tipo, nomes in [("destroy", t.operador_destroy), ("repair", t.operador_repair)]:
        stats = [x for x in resultado.estatisticas_operadores if x.tipo_operador == tipo]
        soma_q = sum(x.ultima_atualizacao["q"] for x in stats)
        for x in stats:
            janela = x.ultima_atualizacao
            valores = [t.pontuacao_candidata[i] for i in range(10, 20)
                       if nomes[i] == x.nome_operador]
            assert janela["iteracao_inicio"] == 11 and janela["iteracao_fim"] == 20
            assert janela["n_observacoes"] == len(valores)
            assert janela["media_observada"] == (sum(valores) / len(valores) if valores else None)
            assert janela["q"] == (1 / max(janela["media_utilizada"], janela["eps"])) ** janela["delta"]
            assert x.prob_selecao == janela["q"] / soma_q
            assert x.n_usos_pendentes == nomes[20:].count(x.nome_operador)
