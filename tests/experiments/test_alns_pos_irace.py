"""A coleta congelada não altera a escolha nem promove o treino a teste independente."""

import copy
import sys

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import alns_pos_irace as fluxo
from timetable.experiments.comparacao import adaptadores, campanha, protocolo

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("perfil,total", [("20sementes", 200), ("5h", 100)])
def test_execucoes_preservam_parametros_particoes_e_orcamento(perfil, total):
    c = fluxo.carregar(RAIZ, perfil)
    p = fluxo.plano_base(RAIZ, c)
    fluxo.conferir_plano_congelado(p, RAIZ)
    assert len(protocolo.tarefas(p)) == total
    assert len(p["particoes"]["treino"]) == 4
    assert len(p["particoes"]["avaliacao_final"]) == 6
    assert set(p["entradas"]) == set(p["instancias"])
    assert p["instancias_sintonia"] == p["particoes"]["treino"]
    assert "toy_UFES" not in p["instancias"]
    assert p["independencia_teste"] == "nao_declarada"
    parametros, _ = adaptadores.parametros(p, p["configuracoes"][0])
    assert parametros["criterio_parada"] == "tempo"
    assert parametros["tempo_max_s"] == 180 and parametros["iters"] == 4943
    assert parametros["temperatura_inicial"] == 143.991013
    assert parametros["temperatura_minima"] == 0.479538
    assert parametros["selecao_reativa_b"] == 128
    assert parametros["max_iters_sem_melhoria"] is None


def test_perfil_curto_separa_sementes_e_pasta_e_informa_5h(monkeypatch, tmp_path):
    completo = fluxo.carregar(RAIZ)
    curto = fluxo.carregar(RAIZ, "5h")
    assert not set(curto["sementes"]) & set(completo["sementes"])
    assert fluxo.pastas(RAIZ, curto) != fluxo.pastas(RAIZ, completo)
    for k in ("configuracao", "tempo_total_s", "horizonte_resfriamento_iteracoes",
              "instancias_sha256", "construtivos_novas", "seed_construcao_novas"):
        assert curto[k] == completo[k]
    for nome in ("ambiente_execucao", "identificar", "carregar_inicial", "montar_contexto"):
        monkeypatch.setattr(fluxo, nome, lambda *a, **k: None)
    r = fluxo.conferir(RAIZ, curto)
    assert r["horas_nominais"] == 5 and r["execucoes"] == 100
    assert fluxo.status(tmp_path, r["execucoes"])["buscas_alns_planejadas"] == 100
    p = fluxo.plano_base(RAIZ, curto)
    p["perfil_execucao"] = "20sementes"
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, RAIZ)


@pytest.mark.parametrize("campo,valor", [
    ("tempo_total_s", 120), ("horizonte_resfriamento_iteracoes", 740),
    ("parallel", 2), ("sementes", [1, 2]), ("metodo", "brkga"),
    ("independencia_teste", "confirmada"),
])
def test_congelamento_recusa_alteracao(campo, valor):
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    p[campo] = valor
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, RAIZ)


def test_recusa_configuracao_diferente_da_vencedora(monkeypatch):
    ler = campanha.ler

    def adulterado(path):
        r = ler(path)
        if path == RAIZ / fluxo.CONFIG:
            r["configuracao"]["parametros"]["repair_k_regret"] = 8
        return r

    monkeypatch.setattr(campanha, "ler", adulterado)
    with pytest.raises(ValueError, match="selecionada"):
        fluxo.carregar(RAIZ)


def test_nao_aceita_reservadas_em_piloto():
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    p["etapa"] = "piloto"
    with pytest.raises(ValueError, match="partição treino"):
        protocolo.validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)


def test_conferir_nao_constroi_nem_executa(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["alns_pos_irace", "conferir"])
    monkeypatch.setattr(fluxo, "conferir", lambda *a: {"pendencias": [], "buscas_executadas": 0})
    monkeypatch.setattr(fluxo, "preparar", lambda *a: pytest.fail("preparação indevida"))
    monkeypatch.setattr(campanha, "executar_plano", lambda *a: pytest.fail("busca indevida"))
    fluxo.main()
    assert '"buscas_executadas": 0' in capsys.readouterr().out


def test_retomada_nao_reconstroi(tmp_path, monkeypatch):
    (tmp_path / "manifesto.json").write_text("{}")
    monkeypatch.setattr(campanha, "conferir", lambda *a: {"preservado": True})
    monkeypatch.setattr(fluxo, "remedir", lambda *a, **k: pytest.fail("remedição indevida"))
    assert fluxo.preparar(RAIZ, fluxo.carregar(RAIZ), tmp_path) == {"preservado": True}


def test_preparacao_recusa_revisao_trocada(tmp_path, monkeypatch):
    campanha.gravar(tmp_path / "preparacao/pedido.json", {"codigo": "anterior"})
    monkeypatch.setattr(fluxo, "identificar", lambda *a: {"commit": "novo"})
    monkeypatch.setattr(fluxo, "remedir", lambda *a, **k: pytest.fail("remedição indevida"))
    with pytest.raises(ValueError, match="mesma revisão"):
        fluxo.preparar(RAIZ, fluxo.carregar(RAIZ), tmp_path)


def test_resumo_separa_particoes_e_nao_escolhe_vencedor(tmp_path, monkeypatch):
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    linhas = [{"tarefa": t, "observacao": {"factivel": True, "fo": 100}}
              for t in protocolo.tarefas(p)]
    monkeypatch.setattr(campanha, "resultados", lambda *a: (
        {"plano": copy.deepcopy(p), "sha256": "original"}, linhas))
    r = fluxo.resumir(tmp_path)
    assert len(r["grupos"]) == 10 and all(g["n"] == 20 for g in r["grupos"])
    assert [g["particao"] for g in r["grupos"]].count("treino") == 4
    assert "vencedor_sem_empate" not in r and "ranking" not in r
    assert r["independencia_teste"] == "nao_declarada"


def test_status_antes_da_preparacao(tmp_path):
    assert fluxo.status(tmp_path)["etapa"] == "nao_iniciada"
