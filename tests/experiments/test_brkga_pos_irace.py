"""A coleta das seis pendentes preserva a configuração e não refaz o treino."""

import copy
import json
import sys

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import brkga_pos_irace as fluxo
from timetable.experiments.comparacao import campanha, protocolo

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("perfil,tempo", [("180s", 180), ("10min", 40)])
def test_matriz_congelada_preserva_particoes_e_primeira_elite(perfil, tempo):
    c = fluxo.carregar(RAIZ, perfil)
    p = fluxo.plano_base(RAIZ, c)
    protocolo.validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    tarefas = protocolo.tarefas(p)
    assert len(tarefas) == 12 and len({t["id"] for t in tarefas}) == 12
    assert set(p["instancias"]) == set(p["particoes"]["avaliacao_final"])
    assert not set(p["instancias"]) & set(p["particoes"]["treino"])
    assert len(p["particoes"]["treino"]) == 4
    assert p["configuracoes"][0]["id"] == "cfg3"
    assert p["tempo_total_s"] == tempo and p["parallel"] == 1
    assert p["motor_brkga"] == "api_cpp" and p["genes_por_aula"] == 2
    for n in p["instancias"]:
        assert {t["seed"] for t in tarefas if t["instancia"] == n} == set(c["sementes"])
        assert "medicao_construcao" not in p["entradas"][n]
    assert p["independencia_teste"] == "nao_declarada"


def test_perfil_40s_preserva_plano_cientifico_e_fontes_historicas():
    from timetable.experiments.comparacao.dados import modelo

    fonte = RAIZ / fluxo.PLANO_HISTORICO
    config = RAIZ / fluxo.CONFIG
    bytes_antes = fonte.read_bytes(), config.read_bytes()
    antigo = json.loads(bytes_antes[0])["plano"]
    atual = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ, "10min"))
    diferentes = {"compilacao_api", "fontes_auxiliares_sha256"}
    assert {k: v for k, v in atual.items() if k not in diferentes} == {
        k: v for k, v in antigo.items() if k not in diferentes}
    assert "VIX_20251" in atual["particoes"]["avaliacao_final"]
    assert "ALG_20252" not in atual["entradas"]
    assert "VIX_20251" in modelo("ufes", "brkga")["particoes"]["treino"]
    fontes = atual["fontes_auxiliares_sha256"]
    assert fontes[fluxo.PLANO_HISTORICO] == fluxo.sha256_arquivo(fonte)
    assert fontes[fluxo.CONFIG] == fluxo.sha256_arquivo(config)
    origem = atual["origem_irace"]["arquivo"]
    assert fontes[origem] == antigo["fontes_auxiliares_sha256"][origem]
    assert bytes_antes == (fonte.read_bytes(), config.read_bytes())


def test_perfil_10min_separa_pasta_e_sementes_sem_mudar_configuracao():
    original = fluxo.carregar(RAIZ)
    curto = fluxo.carregar(RAIZ, "10min")
    assert fluxo.pastas(RAIZ, original) != fluxo.pastas(RAIZ, curto)
    assert not set(original["sementes"]) & set(curto["sementes"])
    for campo in ("configuracao", "entradas", "instancias", "origem", "parallel"):
        assert original[campo] == curto[campo]
    p = fluxo.plano_base(RAIZ, curto)
    assert len(protocolo.tarefas(p)) * p["tempo_total_s"] == 480
    p["perfil_execucao"] = "180s"
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, RAIZ)


def test_alg_20262_adicional_tem_so_duas_tarefas_e_sementes_novas(tmp_path):
    c = fluxo.carregar(RAIZ, "ALG_20262_40s")
    p = fluxo.plano_base(RAIZ, c)
    protocolo.validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    tarefas = protocolo.tarefas(p)
    assert len(tarefas) == 2
    assert {t["instancia"] for t in tarefas} == {"ALG_20262"}
    assert {t["seed"] for t in tarefas} == {2026123301, 2026123302}
    assert p["tempo_total_s"] == 40
    assert len(tarefas) * p["tempo_total_s"] == 80
    for perfil in ("180s", "10min"):
        anterior = fluxo.carregar(RAIZ, perfil)
        assert not set(c["sementes"]) & set(anterior["sementes"])
        assert fluxo.pastas(RAIZ, c) != fluxo.pastas(RAIZ, anterior)
        assert c["configuracao"] == anterior["configuracao"]
        assert c["entradas"]["ALG_20262"] == anterior["entradas"]["ALG_20262"]
    assert p["coleta_complementar"]["campanha_anterior"].endswith("2sementes_40s")
    assert fluxo.status(tmp_path, len(tarefas))["previstas"] == 2
    p["instancias"].append("ALG_20261")
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, RAIZ)


def test_resumo_adicional_preserva_insucessos_e_identifica_origem(tmp_path, monkeypatch):
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ, "ALG_20262_40s"))
    linhas = [{"tarefa": t, "observacao": {"factivel": False, "fo": None}}
              for t in protocolo.tarefas(p)]
    monkeypatch.setattr(campanha, "resultados", lambda *a: (
        {"plano": p, "sha256": "adicional"}, linhas))
    r = fluxo.resumir(tmp_path)
    assert len(r["grupos"]) == 1
    assert r["grupos"][0]["execucoes"] == 2
    assert r["grupos"][0]["factiveis"] == 0
    assert r["grupos"][0]["media"] is None
    assert r["coleta_complementar"] == p["coleta_complementar"]


@pytest.mark.parametrize("campo,valor", [
    ("tempo_total_s", 120), ("parallel", 2), ("sementes", [1, 2]),
    ("motor_brkga", "python"), ("genes_por_aula", 1),
    ("instancias", ["ALG_20261"]), ("independencia_teste", "confirmada"),
])
def test_recusa_alteracao_do_plano(campo, valor):
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    p[campo] = valor
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, RAIZ)


def test_recusa_referencia_trocada():
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    p["entradas"]["ALG_20261"]["inicial_sha256"] = "outro"
    with pytest.raises(ValueError, match="congelado"):
        fluxo.conferir_plano_congelado(p, RAIZ)


def test_recusa_parametros_diferentes_da_elite(monkeypatch):
    ler = campanha.ler

    def adulterado(path):
        r = ler(path)
        if path == RAIZ / fluxo.CONFIG:
            r["configuracao"]["parametros"]["populacao"] = 50
        return r

    monkeypatch.setattr(campanha, "ler", adulterado)
    with pytest.raises(ValueError, match="elite selecionada"):
        fluxo.carregar(RAIZ)


def test_nao_permite_uso_das_reservadas_em_piloto():
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    p["etapa"] = "piloto"
    with pytest.raises(ValueError, match="partição treino"):
        protocolo.validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)


def test_conferir_nao_prepara_nem_executa(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["brkga_pos_irace", "conferir"])
    monkeypatch.setattr(fluxo, "raiz_dados", lambda: RAIZ)
    monkeypatch.setattr(fluxo, "conferir", lambda *a: {"buscas_executadas": 0})
    monkeypatch.setattr(fluxo, "preparar", lambda *a: pytest.fail("Preparação indevida"))
    monkeypatch.setattr(campanha, "executar_plano", lambda *a: pytest.fail("Busca indevida"))
    fluxo.main()
    assert '"buscas_executadas": 0' in capsys.readouterr().out


def test_completo_exige_declaracao_de_maquina_ociosa(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["brkga_pos_irace", "completo"])
    monkeypatch.setattr(fluxo, "raiz_dados", lambda: RAIZ)
    monkeypatch.setattr(fluxo, "conferir", lambda *a: {"buscas_executadas": 0})
    monkeypatch.setattr(fluxo, "preparar", lambda *a: pytest.fail("Preparação indevida"))
    with pytest.raises(SystemExit) as exc:
        fluxo.main()
    assert exc.value.code == 2


def test_retomada_conserva_manifesto(tmp_path, monkeypatch):
    (tmp_path / "manifesto.json").write_text("{}")
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ))
    monkeypatch.setattr(campanha, "conferir", lambda *a: {"plano": p})
    monkeypatch.setattr(campanha, "preparar", lambda *a: pytest.fail("Sobrescrita indevida"))
    assert fluxo.preparar(RAIZ, fluxo.carregar(RAIZ), tmp_path)["plano"] == p


@pytest.mark.parametrize("auditoria", [
    {"conflitos": [{"seed": 2026123101}], "erros": []},
    {"conflitos": [], "erros": [{"erro": "Registro inválido"}]},
])
def test_conflito_ou_erro_na_auditoria_impede_preparacao(tmp_path, monkeypatch, auditoria):
    monkeypatch.setattr(fluxo, "auditar_sementes", lambda *a, **k: auditoria)
    monkeypatch.setattr(campanha, "preparar", lambda *a: pytest.fail("Preparação indevida"))
    with pytest.raises(ValueError, match="Auditoria"):
        fluxo.preparar(RAIZ, fluxo.carregar(RAIZ), tmp_path)
    assert not (tmp_path / "manifesto.json").exists()


@pytest.mark.parametrize("perfil,tempo", [("180s", 180), ("10min", 40)])
def test_resumo_usa_apenas_factiveis_sem_escolher_configuracao(tmp_path, monkeypatch, perfil, tempo):
    p = fluxo.plano_base(RAIZ, fluxo.carregar(RAIZ, perfil))
    linhas = [{"tarefa": t, "observacao": {"factivel": True, "fo": 100}}
              for t in protocolo.tarefas(p)]
    linhas[0]["observacao"] = {"factivel": False, "fo": 0}
    monkeypatch.setattr(campanha, "resultados", lambda *a: (
        {"plano": copy.deepcopy(p), "sha256": "original"}, linhas))
    r = fluxo.resumir(tmp_path)
    assert len(r["grupos"]) == 6
    assert r["perfil"] == perfil and r["tempo_total_por_execucao_s"] == tempo
    assert r["grupos"][0]["execucoes"] == 2 and r["grupos"][0]["factiveis"] == 1
    assert r["grupos"][0]["n"] == 1
    assert "ranking" not in r and r["independencia_teste"] == "nao_declarada"


def test_status_antes_de_iniciar(tmp_path):
    assert fluxo.status(tmp_path) == {"etapa": "nao_iniciada", "previstas": 12, "concluidas": 0}
