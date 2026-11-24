"""Contrato da sequência, falhas antes do racing e retomada com evidências intactas."""

import copy
import json
from contextlib import nullcontext

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import irace_sequencia as fluxo
from timetable.experiments import irace_sequencia_preparacao as prep
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.protocolo import identidade, validar_plano

pytestmark = pytest.mark.rapido


@pytest.fixture
def planos():
    c = json.loads((RAIZ / fluxo.CONFIG).read_bytes())
    return c, json.loads((RAIZ / c["plano_base"]).read_bytes())


def test_plano_autorizado_e_brkga_compartilham_as_seis_referencias(planos):
    c, base = planos
    original = copy.deepcopy(base)
    fluxo.conferir_config(c, base)
    p = prep.plano_brkga(base, c["brkga"], {"sha256": "binario"})
    validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    for cfg in p["configuracoes"]:
        params, rcl = parametros(p, cfg)
        assert params.tempo_max_s == 180 and rcl >= 2
    assert p["entradas"] == base["entradas"]
    assert p["motor_brkga"] == "api_cpp" and p["genes_por_aula"] == 2
    assert "iniciais_fixas" not in p
    assert "horizonte_resfriamento_iteracoes" not in p
    assert set(p["instancias"]) == fluxo.TREINO
    assert base == original


@pytest.mark.parametrize("alteracao", ["maquina", "treino", "semente", "orcamento", "final"])
def test_recusa_desvios_antes_de_qualquer_execucao(planos, alteracao):
    c, p = planos
    if alteracao == "maquina":
        c["maquina"] = "Brisingr"
    elif alteracao == "treino":
        p["instancias"][0] = "ALG_20261"
    elif alteracao == "semente":
        c["brkga"]["sementes_selecao"][0] = c["alns"]["sementes_piloto"][0]
    elif alteracao == "orcamento":
        c["brkga"]["max_experiments"] = 1000
    else:
        c["avaliacao_final"] = True
    with pytest.raises(ValueError):
        fluxo.conferir_config(c, p)


def test_outra_maquina_nao_grava_nem_compila(planos, monkeypatch, tmp_path):
    c, p = planos
    monkeypatch.setattr(fluxo, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(fluxo.platform, "node", lambda: "Brisingr")
    monkeypatch.setattr(fluxo, "compilar", lambda: pytest.fail("Não deve compilar"))
    with pytest.raises(ValueError, match="VIXNBK235659"):
        fluxo.executar(c, p, "Rscript")
    assert list(tmp_path.iterdir()) == []


def test_calibracao_insuficiente_nao_alarga_b_automaticamente(planos, monkeypatch):
    c, p = planos
    calibrado = {**p, "horizonte_resfriamento_iteracoes": 2000,
                 "calibracao_temporal": {"dominio": [80, 139]}}
    monkeypatch.setattr(prep.piloto, "calibrar", lambda *a: copy.deepcopy(calibrado))
    monkeypatch.setattr(prep.piloto, "conferir_calibracao", lambda p: None)
    with pytest.raises(ValueError, match="não sustenta"):
        prep.calibrar_alns(p, {}, c["alns"])
    calibrado["calibracao_temporal"]["dominio"] = [80, 220]
    pronto = prep.calibrar_alns(p, {}, c["alns"])
    assert pronto["calibracao_temporal"]["dominio"] == [80, 140]
    assert pronto["horizonte_resfriamento_iteracoes"] == 2000
    assert pronto["max_experiments"] == 900
    assert len(pronto["seeds_irace"]) == 2
    assert pronto["decisoes_experimentais"]["sementes_final"] == []


@pytest.fixture
def coordenador(planos, tmp_path, monkeypatch):
    c, p = planos
    passos = []
    for rel in (fluxo.CONFIG, c["plano_base"]):
        destino = tmp_path / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes((RAIZ / rel).read_bytes())
    dll = tmp_path / "api.dll"
    dll.write_bytes(b"api")
    monkeypatch.setattr(fluxo, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(fluxo, "conferir_ambiente", lambda *a: {"python": "3.11.9"})
    monkeypatch.setattr(fluxo.campanha, "codigo_atual", lambda: {"commit": "teste"})
    monkeypatch.setattr(fluxo, "conferir_binario", lambda: (dll, {"sha256": "api"}))
    monkeypatch.setattr(fluxo, "conferir_carregamento_api", lambda p: None)
    monkeypatch.setattr(fluxo, "auditar_sementes", lambda *a: {})
    monkeypatch.setattr(fluxo, "impedir_suspensao", nullcontext)
    monkeypatch.setattr(prep, "preparar_iniciais", lambda *a: copy.deepcopy(p))
    monkeypatch.setattr(fluxo, "medir_piloto", lambda *a, **k:
                        passos.append("medir") or {"completo": True})
    monkeypatch.setattr(prep, "calibrar_alns", lambda base, resumo, perfil:
                        prep.configurar_sintonia(base, perfil))
    monkeypatch.setattr(fluxo, "conferir_confirmacao", lambda *a: passos.append("confirmar"))
    monkeypatch.setattr(fluxo.campanha, "preparar", lambda *a: passos.append("preparar_brkga"))
    monkeypatch.setattr(fluxo.campanha, "executar_plano", lambda *a:
                        passos.append("calibracao_brkga"))
    monkeypatch.setattr(fluxo.irace_brkga_api, "obter_calibracao", lambda *a: {"dominio": [20, 80]})

    def concluir(plano, pasta, perfil, rscript):
        passos.append(plano["metodo"])
        return {"vencedor_sem_empate": None, "avaliacao_final": False}

    monkeypatch.setattr(fluxo, "concluir_metodo", concluir)
    return c, p, passos, tmp_path


def test_sequencia_so_avanca_apos_alns_e_retoma_pilotos(coordenador):
    c, p, passos, raiz = coordenador
    destino = fluxo.executar(c, p, "Rscript")
    assert passos.index("confirmar") < passos.index("alns") < passos.index("calibracao_brkga")
    assert passos.index("calibracao_brkga") < passos.index("brkga")
    assert fluxo.campanha.ler(destino / "estado.json")["status"] == "concluido"
    assert passos.count("medir") == 2
    passos.clear()
    fluxo.executar(c, p, "Rscript")
    assert "medir" not in passos
    arquivo = destino / "fluxo.json"
    congelado = fluxo.campanha.ler(arquivo)
    congelado["codigo"] = {"commit": "outro"}
    fluxo.campanha.gravar(arquivo, congelado)
    with pytest.raises(ValueError, match="Retomada"):
        fluxo.executar(c, p, "Rscript")


def test_campanha_de_uma_chave_calibra_e_sintoniza_somente_brkga(coordenador, monkeypatch):
    anterior, base, passos, raiz = coordenador
    perfil_json = (RAIZ / fluxo.CONFIG_UMA_CHAVE).read_bytes()
    (raiz / fluxo.CONFIG_UMA_CHAVE).write_bytes(perfil_json)
    c = json.loads(perfil_json)
    legado = fluxo.pastas(raiz, anterior)
    novos = fluxo.pastas(raiz, c)
    assert set(legado.values()).isdisjoint(novos.values())
    monkeypatch.setattr(fluxo, "preparar_referencias_brkga", lambda *a: copy.deepcopy(base))
    monkeypatch.setattr(prep, "preparar_iniciais", lambda *a: pytest.fail("Preparação do ALNS"))
    planos = []
    monkeypatch.setattr(fluxo.campanha, "preparar", lambda plano, pasta: planos.append(plano))

    def concluir(plano, pasta, perfil, rscript):
        planos.append(plano)
        assert pasta == novos["brkga"]
        return {"avaliacao_final": False}

    monkeypatch.setattr(fluxo, "concluir_metodo", concluir)
    destino = fluxo.executar(c, base, "Rscript")
    assert passos == ["calibracao_brkga"]
    assert fluxo.campanha.ler(destino / "concluido.json") == {"brkga": {"avaliacao_final": False}}
    piloto, sintonia = planos
    assert piloto["genes_por_aula"] == sintonia["genes_por_aula"] == 1
    assert set(piloto["instancias"]) == fluxo.TREINO
    assert len(piloto["configuracoes"]) * len(piloto["sementes"]) * len(fluxo.TREINO) == 48
    assert sintonia["calibracao_temporal"]["dominio"] == [20, 80]
    assert sintonia["seeds_irace"] == [1531201, 1531202] and sintonia["max_experiments"] == 900
    assert len(sintonia["decisoes_experimentais"]["sementes_selecao"]) == 5
    assert sintonia["espaco_parametros"] == "brkga_api_ufes_uma_chave"
    referencia = sintonia["configuracoes"][0]["parametros"]
    assert fluxo.sintonia.valores_configuracao(sintonia, referencia) == referencia
    with pytest.raises(ValueError, match="fora do domínio"):
        fluxo.sintonia.valores_configuracao(sintonia, dict(referencia, populacao=81))
    with pytest.raises(ValueError, match="uma chave"):
        fluxo.sintonia.arquivo_parametros(dict(sintonia, genes_por_aula=2))


def test_referencias_vix_divergentes_impedem_calibracao(planos, tmp_path):
    c = json.loads((RAIZ / fluxo.CONFIG_UMA_CHAVE).read_bytes())
    _, base = planos
    arquivo = tmp_path / c["config_referencias"]
    arquivo.parent.mkdir(parents=True)
    arquivo.write_bytes(b"{}")
    with pytest.raises(ValueError, match="ausente ou divergente"):
        fluxo.preparar_referencias_brkga(c, base, tmp_path)


def test_importacao_referencias_encaminha_um_gene_ao_decoder(planos, tmp_path, monkeypatch):
    config = json.loads((RAIZ / fluxo.CONFIG_UMA_CHAVE).read_bytes())
    _, base = planos
    arquivo = tmp_path / config["config_referencias"]
    arquivo.parent.mkdir(parents=True)
    arquivo.write_bytes(b"{}")
    config["referencias_sha256"] = fluxo.sha256_arquivo(arquivo)
    original_config = copy.deepcopy(config)
    original_base = copy.deepcopy(base)
    entradas = {
        nome: {**base["entradas"][nome], "maquina_construcao": "VIXNBK235659",
               "inicial_sha256": f"hash_inicial_{nome}"}
        for nome in config["instancias"]
    }
    chamadas = []

    def importar(config_decoder, raiz):
        chamadas.append(config_decoder)
        assert raiz == tmp_path
        assert config_decoder["genes_por_aula"] == 1
        assert config_decoder["brkga"]["genes_por_aula"] == 1
        return entradas, {"colecao/manifesto.json": "hash_colecao"}, []

    monkeypatch.setattr(fluxo.irace_brkga_api, "referencias", importar)
    pronto = fluxo.preparar_referencias_brkga(config, base, tmp_path)
    assert len(chamadas) == 1
    assert config == original_config and "genes_por_aula" not in config
    assert base == original_base
    for nome in config["instancias"]:
        assert pronto["entradas"][nome]["maquina_construcao"] == "VIXNBK235659"
        assert pronto["entradas"][nome]["inicial_sha256"] == entradas[nome]["inicial_sha256"]
    assert pronto["fontes_auxiliares_sha256"] == {
        "colecao/manifesto.json": "hash_colecao",
        config["config_referencias"]: config["referencias_sha256"],
    }


def test_falha_alns_preserva_erro_e_nao_inicia_brkga(coordenador, monkeypatch):
    c, p, passos, raiz = coordenador

    def falhar(*args):
        raise RuntimeError("falha técnica")

    monkeypatch.setattr(fluxo, "concluir_metodo", falhar)
    with pytest.raises(RuntimeError, match="falha técnica"):
        fluxo.executar(c, p, "Rscript")
    estado = fluxo.campanha.ler(fluxo.pastas(raiz, c)["controle"] / "estado.json")
    assert estado["status"] == "interrompido"
    assert "falha técnica" in estado["erro"]
    assert "calibracao_brkga" not in passos


def test_selecao_empate_preserva_todas_candidatas_e_nao_repete_check(planos, tmp_path, monkeypatch):
    c, base = planos
    p = prep.configurar_sintonia(base, c["alns"])
    manifesto = {"sha256": identidade(p)}
    monkeypatch.setattr(fluxo.campanha, "preparar", lambda *a: manifesto)
    chamadas = []

    def rodar(pasta, rscript, **kw):
        chamadas.append("check" if kw.get("check") else "racing")
        if kw.get("check"):
            fluxo.campanha.gravar(pasta / "verificacao_irace/r01/verificada.json", {
                "manifesto_sha256": manifesto["sha256"],
                "seed_irace": p["seeds_irace"][0], "seed_target": 1234567})

    candidatas = [{"id": "referencia"}, {"id": "elite"}]
    monkeypatch.setattr(fluxo.sintonia, "rodar_irace", rodar)
    monkeypatch.setattr(fluxo.sintonia, "plano_selecao", lambda *a, **kw:
                        {"configuracoes": candidatas})
    monkeypatch.setattr(fluxo.campanha, "executar_plano", lambda *a: None)
    monkeypatch.setattr(fluxo.analise, "resumir", lambda *a: {"vencedor_sem_empate": None})
    for _ in range(2):
        r = fluxo.concluir_metodo(p, tmp_path, c["alns"], "Rscript")
        assert r["configuracao"] is None and r["decisao_pendente"]
        assert not r["avaliacao_final"]
    assert chamadas == ["check", "racing", "racing"]
    assert candidatas == [{"id": "referencia"}, {"id": "elite"}]


def test_auditoria_recusa_semente_previamente_usada(planos, tmp_path, monkeypatch):
    c, _ = planos
    arquivo = tmp_path / "outputs/ufes/alns/campanhas/antiga/resultado.json"
    monkeypatch.setattr(fluxo, "listar_registros", lambda p: [arquivo])
    monkeypatch.setattr(fluxo, "ler_registro", lambda p:
                        {"seed_alns": c["alns"]["sementes_selecao"][0]})
    with pytest.raises(ValueError, match="já usada"):
        fluxo.auditar_sementes(tmp_path, c, fluxo.pastas(tmp_path, c))
