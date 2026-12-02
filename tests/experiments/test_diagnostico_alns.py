"""Diagnóstico distingue candidatas parciais, treino reservado e fatores da seleção."""

import copy
import json
from types import SimpleNamespace

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import diagnostico_alns
from timetable.experiments.comparacao import sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import validar_plano

pytestmark = pytest.mark.rapido


def test_candidatas_parciais_sao_contadas_mesmo_com_incumbente_completa():
    r = SimpleNamespace(
        iteracoes=3, avaliacao_inicial=SimpleNamespace(objetivo=20),
        trajetoria=SimpleNamespace(
            n_removidas=[3, 1, 0], n_inseridas=[2, 2, 0],
            penalidade_inviavel=[10, 10, 10], pontuacao_candidata=[18, 25, 18],
            aceito=[True, False, True], n_aulas_inviaveis=[1, 1, 1],
            fo_corrente=[8, 8, 8], temperatura=[3, 2, 1],
        ), n_inviaveis_geradas=2, n_inviaveis_aceitas=2, movimentos_aceitos=2,
        estatisticas_operadores=[
            SimpleNamespace(tipo_operador="destroy", prob_selecao=.5),
            SimpleNamespace(tipo_operador="destroy", prob_selecao=.5)],
        historico_fo=[{"tipo": "inicial", "iteracao": 0}],
    )
    m = diagnostico_alns.metricas_trajetoria(r)
    assert m["candidatas_parciais"] == m["parciais_aceitas"] == 2
    assert m["pioras_pontuacao"] == 1 and m["pioras_aceitas"] == 0
    assert m["iteracoes_sem_melhorar_best"] == 3
    assert m["distribuicoes"]["destroy"]["entropia_normalizada_final"] == pytest.approx(1)
    r.estatisticas_operadores[1].prob_selecao = None
    assert diagnostico_alns.metricas_trajetoria(r)["distribuicoes"]["destroy"] == {
        "entropia_normalizada_final": None, "probabilidade_maxima_final": None,
    }
    r.n_inviaveis_geradas = 0
    with pytest.raises(ValueError, match="canônicos"):
        diagnostico_alns.metricas_trajetoria(r)


def test_configuracao_padrao_preserva_teste_e_iniciais():
    p, _, hashes = diagnostico_alns.conferir(RAIZ / "config/ufes/diagnostico_alns.toml", RAIZ)
    assert set(p["instancias"]) == set(diagnostico_alns.TREINO_UFES_HISTORICO)
    assert set(p["instancias"]) < set(modelo("ufes", "alns")["particoes"]["treino"])
    assert len(p["sementes"]) == 3 and len(hashes) == 12


def test_estudo_isola_fatores_e_nao_reutiliza_sementes():
    p, cfg, _ = diagnostico_alns.conferir(
        RAIZ / "config/ufes/diagnostico_alns.toml", RAIZ, estudo=True,
    )
    assert len(p["variantes"]) * len(p["sementes"]) * len(p["instancias"]) == 96
    assert not set(p["sementes"]) & set(cfg["sementes_alns"])
    assert p["maquina"] == "VIXNBK235659"
    base = cfg["parametros"]
    controles = p["variantes"]
    ps = [diagnostico_alns.parametros_controle(base, v, 40) for v in controles]
    referencia, cronograma = ps[0]
    extensao, termico_extensao = ps[-2]
    recalculado, termico_recalculado = ps[-1]
    assert termico_extensao == cronograma
    assert referencia["taxa_resfriamento"] == extensao["taxa_resfriamento"]
    assert termico_recalculado["iters_orcamento"] == 1480
    assert recalculado["taxa_resfriamento"] ** 2 == pytest.approx(
        referencia["taxa_resfriamento"])
    assert referencia["temperatura_minima"] == recalculado["temperatura_minima"]
    for controle, (params, _) in zip(controles[1:6], ps[1:6], strict=True):
        diferentes = {k for k in params if params[k] != referencia[k]}
        assert diferentes == set(controle["alteracoes"])


def test_estudo_recusa_maquina_errada_antes_de_criar_saida(tmp_path, monkeypatch):
    monkeypatch.setattr(diagnostico_alns.platform, "node", lambda: "Brisingr")
    saida = RAIZ / "outputs/ufes/alns/campanhas/nao_criar_maquina_errada"
    with pytest.raises(ValueError, match="máquina declarada"):
        diagnostico_alns.executar(
            RAIZ / "config/ufes/diagnostico_alns.toml", saida, estudo=True,
            maquina_livre=True,
        )
    assert not saida.exists()


def test_estudo_recusa_plano_externo_e_destinos_fora_da_campanha(tmp_path):
    config = RAIZ / "config/ufes/diagnostico_alns.toml"
    base = RAIZ / "outputs/ufes/alns/campanhas"
    with pytest.raises(ValueError, match="config/ da revisão"):
        diagnostico_alns.validar_caminhos_estudo(tmp_path / "externo.toml", base / "x", RAIZ)
    for saida in (base, base / "x/subpasta", tmp_path / "fora"):
        with pytest.raises(ValueError, match="destino direto"):
            diagnostico_alns.validar_caminhos_estudo(config, saida, RAIZ)


def test_diagnostico_recusa_teste_reservado_antes_de_ler_configuracao(tmp_path):
    path = tmp_path / "diagnostico.toml"
    path.write_text('versao=1\niters=740\ninstancias=["ALG_20261"]\n'
                    'sementes=[1,2]\nmodos=["uniforme","selecao_reativa"]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="treino UFES"):
        diagnostico_alns.conferir(path, tmp_path)


def test_resumo_nao_completa_matriz_com_pares_ausentes():
    p = {"instancias": ["i"], "sementes": [11, 13], "modos": ["selecao_reativa", "uniforme"]}
    linhas = [{"instancia": "i", "seed": 11, "modo": "selecao_reativa", "fo_final": 10,
               "diagnostico": {"candidatas_parciais": 5}}]
    r = diagnostico_alns.resumir(linhas, p)
    assert not r["completo"] and r["pares"][0]["uniforme_menos_reativa"]["n"] == 0
    with pytest.raises(ValueError, match="duplicada"):
        diagnostico_alns.resumir(linhas * 2, p)


def test_selecao_ufes_usa_treino_sem_exigir_validacao(tmp_path, monkeypatch):
    p = modelo("ufes", "alns")
    (tmp_path / "manifesto.json").write_text(json.dumps({"plano": p, "sha256": "teste"}))
    monkeypatch.setattr(sintonia, "coletar_elites", lambda _: (p["configuracoes"], [17]))
    novo = sintonia.plano_selecao(tmp_path, nome="selecao", sementes=[31, 37])
    assert novo["instancias"] == p["particoes"]["treino"] and not p["particoes"]["validacao"]


def test_racing_reduzido_exige_amostra_declarada_e_justificativa():
    p = modelo("ufes", "alns")
    p.update(etapa="sintonia", tempo_total_s=10, seeds_irace=[17], max_experiments=20,
             instancias=["ALG_20232", "ALG_20241"])
    with pytest.raises(ValueError, match="amostra declarada"):
        validar_plano(p, RAIZ, preservado=False)
    p["instancias_sintonia"] = p["instancias"].copy()
    with pytest.raises(ValueError, match="justificativa"):
        validar_plano(p, RAIZ, preservado=False)
    p["justificativa_amostragem"] = "Amostragem exploratória aprovada antes do racing."
    validar_plano(p, RAIZ, preservado=False)


def test_categorico_exige_somente_parametros_ativos_e_nao_aceita_na_ativo():
    p = modelo("ufes", "alns", espaco_parametros="alns_ufes_selecao")
    from timetable.solver.alns.ufes.config import PARAMETROS_ALNS_LEGADOS

    vals = {k: PARAMETROS_ALNS_LEGADOS[k] for k in sintonia.dominios(p)}
    vals.update(p["configuracoes"][0]["parametros"])
    assert sintonia.valores_configuracao(p, vals)["selecao_reativa_b"] == 100
    vals["selecao_operador"] = "uniforme"
    with pytest.raises(ValueError, match="inativo"):
        sintonia.valores_configuracao(p, vals)
    vals.update(selecao_reativa_b="NA", selecao_reativa_delta="")
    convertido = sintonia.valores_configuracao(p, vals, csv_irace=True)
    assert set(convertido) == set(vals) - {"selecao_reativa_b", "selecao_reativa_delta"}
    vals["selecao_operador"] = "selecao_reativa"
    with pytest.raises(ValueError, match="incompleta"):
        sintonia.valores_configuracao(p, vals, csv_irace=True)
    outro = copy.deepcopy(p)
    outro["metodo"] = "brkga"
    with pytest.raises(ValueError, match="somente ao ALNS UFES"):
        sintonia.arquivo_parametros(outro)
