"""Contratos dos perfis, orçamento, identidade nativa e calibração do BRKGA."""

import copy

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import irace_brkga_api as fluxo
from timetable.experiments.comparacao import adaptadores, campanha
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.motor_brkga import conferir_motor
from timetable.experiments.comparacao.protocolo import identidade, tarefas
from timetable.experiments.comparacao.sintonia import texto_parametros, valores_configuracao

pytestmark = pytest.mark.rapido


def plano_api():
    p = modelo("ufes", "brkga")
    p.update(motor_brkga="api_cpp", genes_por_aula=2, tempo_total_s=180,
             espaco_parametros="brkga_api_ufes", compilacao_api={"sha256": "binario"})
    return p


@pytest.mark.parametrize("perfil", ["24h", "semana"])
def test_maquinas_separam_pastas_e_sementes_sem_mudar_vix(monkeypatch, perfil):
    original = (RAIZ / fluxo.CONFIG).read_bytes()
    vix, pvix = fluxo.carregar(RAIZ, perfil, "VIX")
    monkeypatch.setattr(fluxo.platform, "node", lambda: "bRiSiNgR")
    local, plocal = fluxo.carregar(RAIZ, perfil, "Auto")
    assert (local, plocal) == fluxo.carregar(RAIZ, perfil, "Brisingr")
    assert local["maquina"] == "Brisingr"
    assert vix["maquina"] == "VIXNBK235659"
    assert vix["nome_calibracao"] == "calibracao_irace_brkga_api_180s"
    assert pvix["nome"] == f"irace_brkga_api_180s_{perfil}"
    for a, b in zip(fluxo.pastas(RAIZ, vix, pvix), fluxo.pastas(RAIZ, local, plocal),
                    strict=True):
        assert b == a.with_name(a.name + "_brisingr")
    sementes = []
    for config in (vix, local):
        sementes.extend(config["sementes_calibracao"])
        for p in config["perfis"].values():
            sementes.extend(p["seeds_irace"] + p["sementes_selecao"])
    assert len(sementes) == len(set(sementes))
    for chave in ("instancias", "referencia", "racing", "calibracao", "tempo_total_s"):
        assert local[chave] == vix[chave]
    assert fluxo.carregar(RAIZ, perfil, "VIX") == (vix, pvix)
    assert (RAIZ / fluxo.CONFIG).read_bytes() == original


def test_auto_vix_e_maquina_desconhecida(monkeypatch):
    monkeypatch.setattr(fluxo.platform, "node", lambda: "VIXNBK235659")
    assert fluxo.carregar(RAIZ, "24h", "Auto") == fluxo.carregar(RAIZ, "24h", "VIX")
    monkeypatch.setattr(fluxo.platform, "node", lambda: "outro")
    with pytest.raises(ValueError, match="Máquina desconhecida"):
        fluxo.carregar(RAIZ, "24h", "Auto")


def test_conferencia_recusa_vix_na_brisingr_sem_busca(monkeypatch):
    from timetable.experiments import chaves_brkga

    monkeypatch.setattr(chaves_brkga, "conferir_ambiente", lambda: {"maquina": "Brisingr"})
    for nome in chaves_brkga.THREADS:
        monkeypatch.setenv(nome, "1")
    monkeypatch.setattr(fluxo, "referencias", lambda *a: ({}, {}, []))
    monkeypatch.setattr(fluxo, "identificar", lambda *a: {})
    monkeypatch.setattr(fluxo, "conferir_binario", lambda: None)
    monkeypatch.setattr(fluxo, "conferir_r", lambda *a: None)
    monkeypatch.setattr(campanha, "executar_plano", lambda *a: pytest.fail("busca iniciada"))
    for maquina in ("VIX", "Brisingr"):
        config, perfil = fluxo.carregar(RAIZ, "24h", maquina)
        resultado = fluxo.conferir(RAIZ, config, perfil, "Rscript")
        assert resultado["buscas_executadas"] == 0
        assert resultado["maquina"] == config["maquina"]
        assert bool(resultado["pendencias"]) == (maquina == "VIX")
        assert resultado["calibracao"].endswith(config["nome_calibracao"])


def test_perfis_compartilham_protocolo_mas_separam_sementes():
    config, dia = fluxo.carregar(RAIZ, "24h")
    semana = config["perfis"]["semana"]
    assert dia["max_experiments"] * len(dia["seeds_irace"]) == 400
    assert semana["max_experiments"] * len(semana["seeds_irace"]) == 3000
    grupos = [config["sementes_calibracao"], dia["seeds_irace"], semana["seeds_irace"],
              dia["sementes_selecao"], semana["sementes_selecao"]]
    todas = [s for grupo in grupos for s in grupo]
    assert len(todas) == len(set(todas))
    assert len(dia["sementes_selecao"]) == len(semana["sementes_selecao"]) == 15
    assert config["racing"]["blockSize"] == 4


def test_calibracao_32_execucoes_sem_instancias_reservadas(monkeypatch):
    config, _ = fluxo.carregar(RAIZ, "24h")
    base = modelo("ufes", "brkga")
    monkeypatch.setattr(fluxo, "referencias", lambda *args: (
        {n: base["entradas"][n] for n in config["instancias"]}, {}, []))
    monkeypatch.setattr(fluxo, "conferir_binario", lambda: (None, {"sha256": "teste"}))
    p = fluxo.plano_calibracao(RAIZ, config)
    assert len(tarefas(p)) == 32
    assert set(p["instancias"]) == set(p["particoes"]["treino"])
    assert set(p["instancias"]) == set(config["instancias"])
    assert {"ALG_20251", "ALG_20252"}.isdisjoint(p["instancias"])
    assert not set(p["instancias"]) & set(p["particoes"]["avaliacao_final"])
    assert p["medir_desempenho"]


@pytest.mark.parametrize('genes', [1, 2, None])
def test_adaptador_envia_motor_api_e_tempo_total(monkeypatch, tmp_path, genes):
    import timetable.experiments.brkga as brkga

    recebidos = {}

    def rodar(*args, **kwargs):
        recebidos.update(kwargs)
        return {"ok": True}

    monkeypatch.setattr(brkga, "executar", rodar)
    p = plano_api()
    if genes != 2:
        p['espaco_parametros'] = 'padrao'
        if genes is None:
            p.pop('genes_por_aula')
        else:
            p['genes_por_aula'] = genes
    t = {"instancia": "ALG_20232", "seed": 123, "id": "chamada"}
    adaptadores.executar(p, t, p["configuracoes"][0], codigo={}, destino=tmp_path)
    assert recebidos["motor"] == "api_cpp"
    assert recebidos["tempo_total_s"] == 180
    assert recebidos["parametros"].criterio_parada == "tempo"
    assert recebidos['chave_compartilhada'] == (genes == 1)


def test_novo_plano_ufes_usa_um_gene_e_itc_mantem_dois():
    from timetable.experiments.comparacao.dados import modelo

    p = modelo('ufes', 'brkga')
    assert p['genes_por_aula'] == 1
    conferir_motor({**p, 'motor_brkga': 'api_cpp'})
    assert modelo('itc2007_cbctt', 'brkga')['genes_por_aula'] == 2


@pytest.mark.parametrize("campo,valor", [("genes_por_aula", 1), ("metodo", "alns"),
                                         ("problema", "itc2007_cbctt"),
                                         ("motor_brkga", "desconhecido")])
def test_motor_recusa_combinacoes_incompativeis(campo, valor):
    p = plano_api()
    p[campo] = valor
    with pytest.raises(ValueError):
        conferir_motor(p)


def test_rcl_um_recusada_inclusive_no_target():
    p = plano_api()
    with pytest.raises(ValueError, match="RCL"):
        adaptadores.parametros(p, {"parametros": {"rcl_tamanho": 1}})
    p["calibracao_temporal"] = {"dominio": [20, 42]}
    texto = texto_parametros(p)
    assert '(20, 42)' in texto and '(2, 8)' in texto


@pytest.mark.parametrize("campo,valor", [("populacao", 43), ("rcl_tamanho", 1),
                                         ("fracao_elite", .9), ("populacao", 20.5)])
def test_target_respeita_faixa_calibrada(campo, valor):
    config, _ = fluxo.carregar(RAIZ, "24h")
    p = plano_api()
    p["calibracao_temporal"] = {"dominio": [20, 42]}
    valores = {**config["referencia"], campo: valor}
    with pytest.raises(ValueError):
        valores_configuracao(p, valores)


def test_conferir_recusa_recompilacao_apos_congelar(monkeypatch, tmp_path):
    from timetable.solver.brkga import compilar_api

    p = plano_api()
    m = {"plano": p}
    m["sha256"] = identidade(m)
    campanha.gravar(tmp_path / "manifesto.json", m)
    monkeypatch.setattr(compilar_api, "conferir_binario", lambda: (None, {"sha256": "outro"}))
    with pytest.raises(ValueError, match="Compilação"):
        campanha.conferir(tmp_path)


def linha(custo):
    return {"tarefa": {}, "observacao": {"factivel": True}, "registro": {
        "desempenho": {"fases": {"decodificacao": {"max_s": custo, "n": 10},
                                  "validacao": {"max_s": .001, "n": 10}},
                        "populacao_inicial_s": 30},
        "contabilidade": {"limite_busca_s": 179},
        "orcamento": {"geracoes_completas": 5}}}


def test_dominio_reduz_populacao_e_para_se_nao_houver_margem():
    assert fluxo.dominio_populacao([linha(.5)])[0] == [20, 53]
    assert fluxo.dominio_populacao([linha(.1)])[0] == [20, 100]
    with pytest.raises(ValueError, match="não sustentam"):
        fluxo.dominio_populacao([linha(2)])
    ruim = linha(.5)
    ruim["observacao"]["factivel"] = False
    with pytest.raises(ValueError, match="factível"):
        fluxo.dominio_populacao([ruim])


def test_comprovante_conserva_orcamento_motor_e_fontes(monkeypatch, tmp_path):
    p = plano_api()
    m = {"plano": p, "ambiente": {"maquina": "teste"}, "codigo": {"commit": "abc"},
         "entradas_sha256": {"entrada.txt": "hash"}, "sha256": "manifesto"}
    monkeypatch.setattr(campanha, "conferir", lambda *args: m)
    monkeypatch.setattr(campanha, "resultados", lambda *args: (m, [linha(.5)]))
    prova = fluxo.obter_calibracao(tmp_path)
    assert prova["dominio"] == [20, 53]
    assert prova["limite_s"] == 180 and prova["genes_por_aula"] == 2
    assert prova["compilacao_api"] == p["compilacao_api"]
    assert prova["espaco_parametros"] == "brkga_api_ufes"
    assert prova["entradas_sha256"] == m["entradas_sha256"]
    assert prova["sha256"] == identidade({k: v for k, v in prova.items() if k != "sha256"})


def test_preparar_nao_executa_busca_e_retomada_nao_regrava(monkeypatch, tmp_path):
    config, perfil = fluxo.carregar(RAIZ, "24h")
    monkeypatch.setattr(fluxo, "plano_base", lambda *args: plano_api())
    monkeypatch.setattr(fluxo, "obter_calibracao", lambda *args: {"dominio": [20, 25]})
    monkeypatch.setattr(fluxo, "conferir_calibracao", lambda *args: None)
    planos = []
    monkeypatch.setattr(campanha, "preparar", lambda p, pasta: planos.append(copy.deepcopy(p)))
    monkeypatch.setattr(campanha, "executar_plano", lambda *args: pytest.fail("busca iniciada"))
    fluxo.preparar(RAIZ, config, perfil, tmp_path, tmp_path)
    assert planos[0]["max_experiments"] == 400
    assert planos[0]["configuracoes"][0]["parametros"]["populacao"] == 25
    assert config["referencia"]["populacao"] == 30
    (tmp_path / "manifesto.json").write_text("{}")
    monkeypatch.setattr(campanha, "conferir", lambda *args: {"preservado": True})
    assert fluxo.preparar(RAIZ, config, perfil, tmp_path, tmp_path) == {"preservado": True}
    assert len(planos) == 1


def test_execucao_exige_check_da_mesma_campanha(monkeypatch, tmp_path):
    monkeypatch.setattr(campanha, "conferir", lambda *args: {"sha256": "atual"})
    monkeypatch.setattr(fluxo.sintonia, "rodar_irace", lambda *a, **k: pytest.fail("racing"))
    with pytest.raises(ValueError, match="Verificar"):
        fluxo.executar(tmp_path, "Rscript")
    campanha.gravar(tmp_path / "verificacao_irace/r01/verificada.json",
                    {"manifesto_sha256": "outro"})
    with pytest.raises(ValueError, match="Verificar"):
        fluxo.executar(tmp_path, "Rscript")


@pytest.mark.parametrize("maquina", ["Brisingr", "VIX"])
def test_perfil_6h_orcamento_calibracao_propria_e_treino(monkeypatch, maquina):
    config, perfil = fluxo.carregar(RAIZ, "6h", maquina)
    normal, _ = fluxo.carregar(RAIZ, "24h", maquina)
    assert perfil["max_experiments"] == 80 and len(perfil["seeds_irace"]) == 1
    assert perfil["finalidade"] == "exploracao"
    assert config["racing"] == {**normal["racing"], "nbIterations": 2, "minNbSurvival": 2}
    assert config["nome_calibracao"] != normal["nome_calibracao"]
    usadas = set(normal["sementes_calibracao"])
    for p in normal["perfis"].values():
        usadas.update(p["seeds_irace"] + p["sementes_selecao"])
    assert not usadas.intersection(config["sementes_calibracao"])
    assert config["calibracao"] == normal["calibracao"]
    assert set(config["instancias"]) == {"ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"}
    monkeypatch.setattr(fluxo, "referencias", lambda *a: ({}, {}, []))
    for nome in ("ambiente_execucao", "identificar", "conferir_binario", "conferir_r"):
        monkeypatch.setattr(fluxo, nome, lambda *a: None)
    resultado = fluxo.conferir(RAIZ, config, perfil, "Rscript")
    assert resultado["buscas_executadas"] == 0 and not resultado["pendencias"]
    assert resultado["avaliacoes_calibracao"] == 32
    assert resultado["horas_nominais_com_preparacao"] == 5.75
    assert resultado["horas_planejadas"] == 6
    outra = "VIX" if maquina == "Brisingr" else "Brisingr"
    config_outra, perfil_outra = fluxo.carregar(RAIZ, "6h", outra)
    assert not set(config["sementes_calibracao"]) & set(config_outra["sementes_calibracao"])
    assert not set(perfil["seeds_irace"]) & set(perfil_outra["seeds_irace"])
    assert set(fluxo.pastas(RAIZ, config, perfil)).isdisjoint(
        fluxo.pastas(RAIZ, config_outra, perfil_outra))


@pytest.mark.parametrize("controles", [
    {"nbIterations": 2}, {"nbIterations": 0, "minNbSurvival": 2},
    {"nbIterations": 2, "minNbSurvival": True},
])
def test_controles_exploratorios_invalidos(controles):
    from timetable.experiments.comparacao.protocolo import validar_racing

    config, _ = fluxo.carregar(RAIZ, "24h")
    p = plano_api()
    p["racing"] = {**config["racing"], **controles}
    with pytest.raises(ValueError):
        validar_racing(p)
