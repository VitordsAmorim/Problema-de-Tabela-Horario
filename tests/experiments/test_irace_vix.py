"""Guardas do protocolo VIX, retomada e confirmação anterior ao racing."""

import copy
import json

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import irace_vix as fluxo

pytestmark = pytest.mark.rapido


@pytest.fixture
def planos():
    config = json.loads((RAIZ / fluxo.CONFIG).read_bytes())
    plano = json.loads((RAIZ / config["plano_base"]).read_bytes())
    return config, plano


def test_recusa_outra_maquina_antes_de_gravar_ou_executar(planos, monkeypatch):
    config, plano = planos
    monkeypatch.setattr(fluxo.platform, "node", lambda: "Brisingr")
    monkeypatch.setattr(fluxo.campanha, "codigo_atual",
                        lambda: pytest.fail("Verificação deveria parar antes"))
    with pytest.raises(ValueError, match="exclusiva"):
        fluxo.executar(config, plano, rscript="Rscript", maquina_ociosa=True)


def test_recusa_sementes_reutilizadas_e_teste_reservado(planos):
    config, plano = planos
    fluxo.conferir_config(config, plano)
    plano["instancias"].append("ALG_20261")
    with pytest.raises(ValueError, match="autorizada"):
        fluxo.conferir_config(config, plano)
    plano["instancias"].pop()
    config["sementes_selecao"][0] = config["sementes_piloto"][0]
    with pytest.raises(ValueError, match="distintos"):
        fluxo.conferir_config(config, plano)


def test_etapa_preservada_retoma_e_recusa_artefato_alterado(tmp_path):
    chamadas = []

    def acao(pasta):
        chamadas.append(pasta)
        (pasta / "registro.json").write_text("original", encoding="utf-8")
        return {"fo": 25}

    assert fluxo.etapa_preservada(tmp_path, "piloto", acao) == {"fo": 25}
    assert fluxo.etapa_preservada(tmp_path, "piloto", acao) == {"fo": 25}
    assert len(chamadas) == 1
    (chamadas[0] / "registro.json").write_text("alterado", encoding="utf-8")
    with pytest.raises(ValueError, match="Artefatos alterados"):
        fluxo.etapa_preservada(tmp_path, "piloto", acao)


def test_calibracao_local_limita_b_e_preserva_orcamento(planos, monkeypatch):
    config, base = planos
    calibrado = copy.deepcopy(base)
    calibrado.update(horizonte_resfriamento_iteracoes=2000,
                     calibracao_temporal={"dominio": [80, 180], "sha256": "anterior"})
    monkeypatch.setattr(fluxo.piloto, "calibrar", lambda *a: copy.deepcopy(calibrado))
    monkeypatch.setattr(fluxo.piloto, "conferir_calibracao", lambda p: None)
    plano = fluxo.plano_calibrado(base, {}, config)
    assert plano["calibracao_temporal"]["dominio"] == [80, 140]
    assert plano["calibracao_temporal"]["dominio_tecnico"] == [80, 180]
    assert plano["horizonte_resfriamento_iteracoes"] == 2000
    assert plano["max_experiments"] == 360
    assert plano["decisoes_experimentais"]["sementes_final"] == []
    calibrado["calibracao_temporal"]["dominio"] = [80, 139]
    with pytest.raises(ValueError, match="não sustenta"):
        fluxo.plano_calibrado(base, {}, config)


def test_confirmacao_exige_todas_as_sementes_factibilidade_e_horizonte(planos):
    config, plano = planos
    temp = plano["configuracoes"][0]["parametros"]
    linhas = [{"instancia": n, "seed": s, "factivel": True, "faltantes": 0,
               "passos": 700, "configuracao": "referencia", "cronograma_efetivo": {
                   "horizonte_iteracoes": plano["horizonte_resfriamento_iteracoes"],
                   "temperatura_inicial": temp["temperatura_inicial"],
                   "temperatura_minima": temp["temperatura_minima"]}}
              for n in plano["instancias"] for s in config["sementes_confirmacao"]]
    fluxo.conferir_confirmacao({"medicoes": linhas}, plano, config)
    with pytest.raises(ValueError, match="não cobre"):
        fluxo.conferir_confirmacao({"medicoes": linhas[:-1]}, plano, config)
    linhas[0]["passos"] = 699
    with pytest.raises(ValueError, match="não sustenta"):
        fluxo.conferir_confirmacao({"medicoes": linhas}, plano, config)
    linhas[0]["passos"] = 700
    linhas[0]["factivel"] = False
    with pytest.raises(ValueError, match="não sustenta"):
        fluxo.conferir_confirmacao({"medicoes": linhas}, plano, config)


def test_fluxo_so_inicia_racing_apos_confirmar_e_reavalia_elites(planos, tmp_path, monkeypatch):
    config, base = planos
    passos = []
    monkeypatch.setattr(fluxo, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(fluxo.platform, "node", lambda: "VIXNBK235659")
    monkeypatch.setattr(fluxo, "ambiente", lambda: {"python": "3.11.9", "pythonhashseed": "0"})
    monkeypatch.setattr(fluxo.campanha, "codigo_atual", lambda: {"commit": "teste"})
    monkeypatch.setattr(fluxo.subprocess, "run", lambda *a, **k: None)

    def remedir(plano, destino, **kw):
        passos.append("remedicao")
        return plano

    def medir(plano, destino, sementes, *, representativas):
        passos.append("piloto" if representativas else "confirmacao")
        return {"medicoes": [], "sementes": sementes}

    def calibrar(plano, resumo, config):
        passos.append("calibrar")
        return {**plano, "etapa": "sintonia", "max_experiments": 360}

    def confirmar(resumo, plano, config):
        passos.append("validar_confirmacao")

    def preparar_iniciais(plano, destino, saida):
        passos.append("iniciais")
        return plano

    def preparar(plano, destino):
        passos.append("preparar_" + plano["etapa"])

    def rodar(pasta, rscript, **kw):
        passos.append("check" if kw.get("check") else "racing")

    def elites(pasta, *, nome, sementes):
        assert sementes == config["sementes_selecao"]
        passos.append("elites")
        return {"etapa": "selecao", "configuracoes": [{"id": "referencia"}, {"id": "elite"}]}

    monkeypatch.setattr(fluxo, "remedir", remedir)
    monkeypatch.setattr(fluxo, "medir_piloto", medir)
    monkeypatch.setattr(fluxo, "plano_calibrado", calibrar)
    monkeypatch.setattr(fluxo, "conferir_confirmacao", confirmar)
    monkeypatch.setattr(fluxo.iniciais, "preparar_iniciais", preparar_iniciais)
    monkeypatch.setattr(fluxo.campanha, "preparar", preparar)
    monkeypatch.setattr(fluxo.sintonia, "rodar_irace", rodar)
    monkeypatch.setattr(fluxo.sintonia, "plano_selecao", elites)
    monkeypatch.setattr(fluxo.campanha, "executar_plano", lambda p: passos.append("selecao"))
    monkeypatch.setattr(fluxo.analise, "resumir", lambda p: {"vencedor_sem_empate": None})
    pasta = fluxo.executar(config, base, rscript="Rscript", maquina_ociosa=True)
    assert passos == ["remedicao", "piloto", "calibrar", "confirmacao", "validar_confirmacao",
                      "iniciais", "preparar_sintonia", "check", "racing", "elites",
                      "preparar_selecao", "selecao"]
    assert fluxo.campanha.ler(pasta / "concluido.json")["avaliacao_final"] is False
    passos.clear()
    fluxo.executar(config, base, rscript="Rscript", maquina_ociosa=True)
    assert "remedicao" not in passos and "piloto" not in passos and "confirmacao" not in passos
