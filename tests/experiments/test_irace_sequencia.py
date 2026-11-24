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
    original_base = copy.deepcopy(base)

    def preparar(config, plano, pasta, raiz_dados, codigo):
        assert config["novas_iniciais"] == ["ALG_20251", "VIX_20251"]
        assert config["instancias"] == plano["instancias"]
        assert pasta == novos["controle"] / "preparacao" and raiz_dados == raiz
        passos.append("referencias_treino")
        return copy.deepcopy(plano)

    monkeypatch.setattr(prep, "preparar_iniciais", preparar)
    planos = []
    monkeypatch.setattr(fluxo.campanha, "preparar", lambda plano, pasta: planos.append(plano))

    def concluir(plano, pasta, perfil, rscript):
        planos.append(plano)
        assert pasta == novos["brkga"]
        return {"avaliacao_final": False}

    monkeypatch.setattr(fluxo, "concluir_metodo", concluir)
    destino = fluxo.executar(c, base, "Rscript")
    assert passos == ["referencias_treino", "calibracao_brkga"]
    assert base == original_base
    assert fluxo.campanha.ler(destino / "concluido.json") == {"brkga": {"avaliacao_final": False}}
    piloto, sintonia = planos
    assert piloto["genes_por_aula"] == sintonia["genes_por_aula"] == 1
    assert set(piloto["instancias"]) == fluxo.TREINO
    assert len(piloto["configuracoes"]) * len(piloto["sementes"]) * len(fluxo.TREINO) == 48
    assert sintonia["calibracao_temporal"]["dominio"] == [20, 80]
    assert sintonia["seeds_irace"] == [1731201, 1731202] and sintonia["max_experiments"] == 900
    assert len(sintonia["decisoes_experimentais"]["sementes_selecao"]) == 5
    assert sintonia["espaco_parametros"] == "brkga_api_ufes_uma_chave"
    referencia = sintonia["configuracoes"][0]["parametros"]
    assert fluxo.sintonia.valores_configuracao(sintonia, referencia) == referencia
    with pytest.raises(ValueError, match="fora do domínio"):
        fluxo.sintonia.valores_configuracao(sintonia, dict(referencia, populacao=81))
    with pytest.raises(ValueError, match="uma chave"):
        fluxo.sintonia.arquivo_parametros(dict(sintonia, genes_por_aula=2))


@pytest.mark.parametrize("config_path", [fluxo.CONFIG, fluxo.CONFIG_UMA_CHAVE])
def test_novos_perfis_separam_treino_pastas_e_sementes_historicas(config_path, planos):
    config = json.loads((RAIZ / config_path).read_bytes())
    _, base = planos
    fluxo.conferir_config(config, base)
    assert config["novas_iniciais"] == ["ALG_20251", "VIX_20251"]
    assert "VIX_20251" in config["instancias"] and "ALG_20252" not in config["instancias"]
    assert all(p.name.endswith("_treino_3x3") for p in fluxo.pastas(RAIZ, config).values())
    antigas = set()
    for inicio in (1510000, 1520000, 1530000):
        antigas.update(inicio + s for s in (1001, 1002, 1101, 1102, 1201, 1202,
                                             1301, 1302, 1303, 1304, 1305))
    for metodo in fluxo.metodos(config):
        perfil = config[metodo]
        atuais = {s for campo in ("sementes_piloto", "sementes_confirmacao",
                                   "seeds_irace", "sementes_selecao")
                  for s in perfil.get(campo, [])}
        assert atuais.isdisjoint(antigas)
    antigo = copy.deepcopy(base)
    antigo["instancias"] = ["ALG_20252" if n == "VIX_20251" else n
                            for n in antigo["instancias"]]
    with pytest.raises(ValueError, match="seis instâncias de treino"):
        fluxo.conferir_config(config, antigo)


@pytest.mark.parametrize("config_path", [fluxo.CONFIG, fluxo.CONFIG_UMA_CHAVE])
def test_conferir_preparacao_so_le_quatro_iniciais(config_path, planos, monkeypatch, tmp_path):
    from timetable.experiments import artefatos
    from timetable.problems.ufes import contexto

    config = json.loads((RAIZ / config_path).read_bytes())
    _, base = planos
    original = copy.deepcopy(base)
    chamadas = []
    contexto_falso = object()
    monkeypatch.setattr(contexto, "montar_contexto", lambda p: contexto_falso)

    def carregar(caminho, instancia, ctx, **kwargs):
        nome = instancia.stem
        entrada = base["entradas"][nome]
        assert caminho == tmp_path / entrada["inicial"] and ctx is contexto_falso
        assert kwargs == {"seed_esperada": entrada["seed_construcao"],
                          "sha256_esperado": entrada["inicial_sha256"],
                          "manifesto_obrigatorio": True}
        chamadas.append(nome)

    monkeypatch.setattr(artefatos, "carregar_inicial", carregar)
    monkeypatch.setattr(prep.estudo_construtivos, "executar",
                        lambda *a, **k: pytest.fail("Conferência não constrói soluções"))
    monkeypatch.setattr(fluxo.campanha, "executar_plano",
                        lambda *a: pytest.fail("Conferência não executa buscas"))
    esperado = ["ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"]
    assert fluxo.conferir_preparacao(config, base, tmp_path) == {
        "referencias_conferidas": esperado,
        "preparacao_pendente": ["ALG_20251", "VIX_20251"], "buscas_executadas": 0,
    }
    assert chamadas == esperado and base == original
    assert list(tmp_path.iterdir()) == []


def test_conferir_preparacao_recusa_inicial_divergente(planos, monkeypatch, tmp_path):
    from timetable.experiments import artefatos
    from timetable.problems.ufes import contexto

    config, base = planos
    monkeypatch.setattr(contexto, "montar_contexto", lambda p: object())

    def falhar(*args, **kwargs):
        raise ValueError("Hash da inicial divergente")

    monkeypatch.setattr(artefatos, "carregar_inicial", falhar)
    with pytest.raises(ValueError, match="Hash da inicial divergente"):
        fluxo.conferir_preparacao(config, base, tmp_path)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("config_path", [fluxo.CONFIG, fluxo.CONFIG_UMA_CHAVE])
def test_preparo_novo_treino_preserva_quatro_e_seleciona_duas(config_path, planos,
                                                           monkeypatch, tmp_path):
    config = json.loads((RAIZ / config_path).read_bytes())
    _, base = planos
    original = copy.deepcopy(base)
    etapas = []
    existentes = ["ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"]

    def etapa(pasta, nome, tarefa):
        etapas.append(nome)
        return tarefa(pasta / nome)

    def remedir(plano, destino, **kwargs):
        assert plano["instancias"] == existentes
        return copy.deepcopy(plano)

    def estudar(destino, raiz, nomes, sementes, referencia, codigo, ambiente):
        assert nomes == ["ALG_20251", "VIX_20251"]
        assert sementes == list(range(1001, 1101)) and referencia is None
        etapas.append("estudo_duas_novas")

    def exportar(estudo, conjunto, **kwargs):
        for nome in config["novas_iniciais"]:
            caminho = conjunto / nome / "melhor.json"
            caminho.parent.mkdir(parents=True)
            caminho.write_text(json.dumps({"seed_construcao": 1050}), encoding="utf-8")

    monkeypatch.setattr(prep, "etapa_preservada", etapa)
    monkeypatch.setattr(prep.selecao_iniciais, "remedir", remedir)
    monkeypatch.setattr(prep.estudo_construtivos, "executar", estudar)
    monkeypatch.setattr(prep.selecao_iniciais, "exportar", exportar)
    monkeypatch.setattr(prep.iniciais, "preparar_iniciais",
                        lambda plano, pasta, saida: copy.deepcopy(plano))
    pronto = prep.preparar_iniciais(config, base, tmp_path / "preparo", tmp_path, {})
    assert etapas == ["remedicao", "estudo_duas_novas", "selecao_novas", "iniciais"]
    assert pronto["instancias"] == config["instancias"]
    for nome in existentes:
        assert pronto["entradas"][nome] == original["entradas"][nome]
    for nome in config["novas_iniciais"]:
        entrada = pronto["entradas"][nome]
        assert entrada["seed_construcao"] == 1050
        assert entrada["inicial_sha256"] == fluxo.sha256_arquivo(tmp_path / entrada["inicial"])
    assert pronto["entradas"]["ALG_20252"] == original["entradas"]["ALG_20252"]
    assert base == original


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
