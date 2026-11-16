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
    monkeypatch.setattr(fluxo, "plano_base", lambda *args: {
        **plano_api(), "sementes": config["sementes_calibracao"]})
    p = fluxo.plano_calibracao(RAIZ, config)
    assert len(tarefas(p)) == 32
    assert set(p["instancias"]) == set(p["particoes"]["treino"])
    assert not set(p["instancias"]) & set(p["particoes"]["avaliacao_final"])
    assert p["medir_desempenho"]


def test_adaptador_envia_motor_api_e_tempo_total(monkeypatch, tmp_path):
    import timetable.experiments.brkga as brkga

    recebidos = {}

    def rodar(*args, **kwargs):
        recebidos.update(kwargs)
        return {"ok": True}

    monkeypatch.setattr(brkga, "executar", rodar)
    p = plano_api()
    t = {"instancia": "ALG_20232", "seed": 123, "id": "chamada"}
    adaptadores.executar(p, t, p["configuracoes"][0], codigo={}, destino=tmp_path)
    assert recebidos["motor"] == "api_cpp"
    assert recebidos["tempo_total_s"] == 180
    assert recebidos["parametros"].criterio_parada == "tempo"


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
