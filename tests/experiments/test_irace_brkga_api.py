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


def plano_api(genes=2):
    p = modelo("ufes", "brkga")
    espaco = "brkga_api_ufes_uma_chave" if genes == 1 else "brkga_api_ufes"
    p.update(motor_brkga="api_cpp", genes_por_aula=genes, tempo_total_s=180,
             espaco_parametros=espaco, compilacao_api={"sha256": "binario"})
    return p


@pytest.mark.parametrize("perfil", ["24h", "semana"])
def test_maquinas_separam_pastas_e_sementes_sem_mudar_vix(monkeypatch, perfil):
    original = (RAIZ / fluxo.CONFIG).read_bytes()
    vix, pvix = fluxo.carregar(RAIZ, perfil, "VIX", genes_por_aula=2)
    monkeypatch.setattr(fluxo.platform, "node", lambda: "bRiSiNgR")
    local, plocal = fluxo.carregar(RAIZ, perfil, "Auto", genes_por_aula=2)
    assert (local, plocal) == fluxo.carregar(RAIZ, perfil, "Brisingr", genes_por_aula=2)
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
    assert fluxo.carregar(RAIZ, perfil, "VIX", genes_por_aula=2) == (vix, pvix)
    assert (RAIZ / fluxo.CONFIG).read_bytes() == original


@pytest.mark.parametrize("perfil", ["6h", "24h", "semana"])
@pytest.mark.parametrize("maquina", ["VIX", "Brisingr"])
def test_um_gene_padrao_isola_sementes_e_pastas_do_legado(perfil, maquina):
    original = (RAIZ / fluxo.CONFIG).read_bytes()
    novo, perfil_novo = fluxo.carregar(RAIZ, perfil, maquina)
    antigo, perfil_antigo = fluxo.carregar(RAIZ, perfil, maquina, genes_por_aula=2)
    assert novo["genes_por_aula"] == 1
    assert antigo["genes_por_aula"] == 2
    assert (novo, perfil_novo) == fluxo.carregar(RAIZ, perfil, maquina, genes_por_aula=1)
    assert set(fluxo.pastas(RAIZ, novo, perfil_novo)).isdisjoint(
        fluxo.pastas(RAIZ, antigo, perfil_antigo))
    sufixo = "_1gene_brisingr" if maquina == "Brisingr" else "_1gene"
    assert novo["nome_calibracao"].endswith(sufixo)
    assert perfil_novo["nome"].endswith(sufixo)
    assert novo["sementes_calibracao"] == [s + 100000 for s in antigo["sementes_calibracao"]]
    for campo in ("seeds_irace", "sementes_selecao"):
        assert perfil_novo[campo] == [s + 100000 for s in perfil_antigo[campo]]
    for campo in ("instancias", "referencia", "racing", "calibracao", "tempo_total_s"):
        assert novo[campo] == antigo[campo]
    assert (RAIZ / fluxo.CONFIG).read_bytes() == original


@pytest.mark.parametrize("genes", [0, 3, True, 1.0, "1"])
def test_representacao_invalida_nao_carrega_perfil(genes):
    with pytest.raises(ValueError, match="gene"):
        fluxo.carregar(RAIZ, "24h", genes_por_aula=genes)


@pytest.mark.parametrize("genes", [1, 2])
def test_plano_base_preserva_representacao_ate_o_target(monkeypatch, genes):
    config, _ = fluxo.carregar(RAIZ, "24h", genes_por_aula=genes)
    monkeypatch.setattr(fluxo, "referencias", lambda *a: ({}, {}, []))
    monkeypatch.setattr(fluxo, "conferir_binario", lambda: (None, {"sha256": "binario"}))
    plano = fluxo.plano_base(RAIZ, config)
    assert plano["genes_por_aula"] == genes
    assert plano["espaco_parametros"] == plano_api(genes)["espaco_parametros"]
    conferir_motor(plano)
    assert valores_configuracao(plano, config["referencia"]) == config["referencia"]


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
        assert resultado["genes_por_aula"] == 1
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


def test_modelos_uma_chave_e_rejeicao_do_plano_itc_legado():
    from timetable.experiments.comparacao.dados import modelo

    p = modelo('ufes', 'brkga')
    assert p['genes_por_aula'] == 1
    conferir_motor({**p, 'motor_brkga': 'api_cpp'})
    itc = modelo('itc2007_cbctt', 'brkga')
    assert itc['genes_por_aula'] == 1 and itc['motor_brkga'] == 'api_cpp'
    conferir_motor(itc)
    for campo in ('genes_por_aula', 'motor_brkga', 'decodificador_brkga'):
        with pytest.raises(ValueError, match='histórica'):
            conferir_motor({k: v for k, v in itc.items() if k != campo})
    with pytest.raises(ValueError, match='histórica'):
        conferir_motor(dict(itc, genes_por_aula=2))
    duplo = dict(itc, genes_por_aula=2, decodificador_brkga='itc_duas_chaves_mrv_posicoes_rcl_v2')
    conferir_motor(duplo)
    with pytest.raises(ValueError, match='histórica'):
        conferir_motor({k: v for k, v in duplo.items() if k != 'genes_por_aula'})
    with pytest.raises(ValueError, match='histórica'):
        conferir_motor(dict(duplo, decodificador_brkga='itc_prioridades_mrv_rcl_v1'))
    with pytest.raises(ValueError, match='API C'):
        conferir_motor(dict(duplo, motor_brkga='python'))


@pytest.mark.parametrize("campo,valor", [("genes_por_aula", 1), ("metodo", "alns"),
                                         ("problema", "itc2007_cbctt"),
                                         ("motor_brkga", "desconhecido")])
def test_motor_recusa_combinacoes_incompativeis(campo, valor):
    p = plano_api()
    p[campo] = valor
    with pytest.raises(ValueError):
        conferir_motor(p)


@pytest.mark.parametrize("genes", [1, 2])
def test_rcl_um_recusada_inclusive_no_target(genes):
    p = plano_api(genes)
    with pytest.raises(ValueError, match="RCL"):
        adaptadores.parametros(p, {"parametros": {"rcl_tamanho": 1}})
    p["calibracao_temporal"] = {"dominio": [20, 42]}
    texto = texto_parametros(p)
    assert '(20, 42)' in texto and '(2, 8)' in texto


@pytest.mark.parametrize("genes", [1, 2])
@pytest.mark.parametrize("campo,valor", [("populacao", 43), ("rcl_tamanho", 1),
                                         ("fracao_elite", .9), ("populacao", 20.5)])
def test_target_respeita_faixa_calibrada(campo, valor, genes):
    config, _ = fluxo.carregar(RAIZ, "24h")
    p = plano_api(genes)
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


@pytest.mark.parametrize("genes", [1, 2])
def test_comprovante_conserva_orcamento_motor_e_fontes(monkeypatch, tmp_path, genes):
    p = plano_api(genes)
    m = {"plano": p, "ambiente": {"maquina": "teste"}, "codigo": {"commit": "abc"},
         "entradas_sha256": {"entrada.txt": "hash"}, "sha256": "manifesto"}
    monkeypatch.setattr(campanha, "conferir", lambda *args: m)
    monkeypatch.setattr(campanha, "resultados", lambda *args: (m, [linha(.5)]))
    prova = fluxo.obter_calibracao(tmp_path)
    assert prova["dominio"] == [20, 53]
    assert prova["limite_s"] == 180 and prova["genes_por_aula"] == genes
    assert prova["compilacao_api"] == p["compilacao_api"]
    assert prova["espaco_parametros"] == p["espaco_parametros"]
    assert prova["entradas_sha256"] == m["entradas_sha256"]
    assert prova["sha256"] == identidade({k: v for k, v in prova.items() if k != "sha256"})


@pytest.mark.parametrize("genes", [1, 2])
def test_calibracao_nao_pode_ser_reutilizada_entre_representacoes(genes):
    p = plano_api(genes)
    prova = {"espaco_parametros": p["espaco_parametros"], "motor_brkga": "api_cpp",
             "genes_por_aula": 3 - genes, "compilacao_api": p["compilacao_api"]}
    prova["sha256"] = identidade(prova)
    p["calibracao_temporal"] = prova
    with pytest.raises(ValueError, match="genes_por_aula"):
        fluxo.conferir_calibracao(p)


@pytest.mark.parametrize("genes", [1, 2])
def test_preparar_nao_executa_busca_e_retomada_nao_regrava(monkeypatch, tmp_path, genes):
    config, perfil = fluxo.carregar(RAIZ, "24h", genes_por_aula=genes)
    monkeypatch.setattr(fluxo, "plano_base", lambda *args: plano_api(genes))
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
    manifesto = {"preservado": True, "plano": planos[0]}
    monkeypatch.setattr(campanha, "conferir", lambda *args: manifesto)
    assert fluxo.preparar(RAIZ, config, perfil, tmp_path, tmp_path) == manifesto
    assert len(planos) == 1


@pytest.mark.parametrize("genes", [1, 2])
@pytest.mark.parametrize("etapa", ["calibrar", "preparar"])
def test_retomada_recusa_representacao_divergente_sem_busca(
    monkeypatch, tmp_path, genes, etapa,
):
    config, perfil = fluxo.carregar(RAIZ, "24h", genes_por_aula=genes)
    (tmp_path / "manifesto.json").write_text("{}")
    monkeypatch.setattr(campanha, "conferir", lambda *a: {"plano": plano_api(3 - genes)})
    monkeypatch.setattr(campanha, "executar_plano", lambda *a: pytest.fail("busca iniciada"))
    monkeypatch.setattr(campanha, "preparar", lambda *a: pytest.fail("manifesto sobrescrito"))
    with pytest.raises(ValueError, match="Representação"):
        if etapa == "calibrar":
            fluxo.calibrar(RAIZ, config, tmp_path)
        else:
            fluxo.preparar(RAIZ, config, perfil, tmp_path, tmp_path)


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
