"""Contrato científico do espaço conjunto UFES, separado dos cenários históricos."""

import re

import pytest

from timetable.experiments.comparacao.dados import modelo, referencia_ufes_11
from timetable.experiments.comparacao.sintonia import (
    arquivo_parametros,
    dominios,
    texto_parametros,
    valores_configuracao,
)

pytestmark = pytest.mark.rapido


def test_espaco_conjunto_contem_dominios_aprovados_sem_condicionais_ou_log():
    plano = modelo("ufes", "alns")
    assert plano["espaco_parametros"] == "alns_ufes_11"
    texto = texto_parametros(plano)
    esperado = {
        "fracao_destroy": ("r", 0.05, 0.40),
        "worst_sample_size": ("i", 12, 48),
        "destroy_kappa": ("r", 1, 10),
        "repair_k_regret": ("i", 2, 8),
        "repair_noise_insercao": ("r", 0, 0.20),
        "repair_noise_prioridade": ("i", 0, 12),
        "selecao_reativa_b": ("i", 80, 140),
        "selecao_reativa_delta": ("r", 0.5, 12),
        "temperatura_inicial": ("r", 10, 500),
        "temperatura_minima": ("r", 0.001, 5),
        "penalidade_nao_alocada": ("r", 100, 10000),
    }
    obtido = {}
    for linha in texto.splitlines():
        if not linha or linha.startswith(("#", "[", "digits")):
            continue
        m = re.fullmatch(r'(\w+)\s+""\s+([ri])\s+\(([^,]+),\s*([^)]*)\)', linha)
        assert m is not None, linha
        obtido[m[1]] = (m[2], float(m[3]), float(m[4]))
    assert obtido == esperado
    assert set(dominios(plano)) == set(esperado)
    assert set(referencia_ufes_11()["parametros"]) == set(esperado)


def test_referencia_nova_e_valida_e_nao_e_resultado_sintonizado():
    plano = modelo("ufes", "alns")
    ref = referencia_ufes_11()
    assert "exploratória" in ref["descricao"]
    assert valores_configuracao(plano, ref["parametros"]) == ref["parametros"]
    assert plano["configuracoes"][0]["parametros"] == {**ref["parametros"], **ref["fixos"]}
    assert ref["fixos"]["minimo_destroy"] == 3
    assert ref["fixos"]["destroy_beta"] == 1
    assert not any(ref["fixos"][k] for k in (
        "destroy_limit_decrescente", "penalidade_adaptativa", "reheat_ativo"))
    assert not set(plano["instancias"]) & set(plano["particoes"]["avaliacao_final"])
    assert plano["calibracao_temporal"] is None


@pytest.mark.parametrize("nome,valor", [
    ("worst_sample_size", 11), ("worst_sample_size", 12.5),
    ("repair_k_regret", 9), ("repair_noise_prioridade", True),
    ("temperatura_inicial", 501), ("temperatura_minima", 0),
    ("penalidade_nao_alocada", float("nan")),
    ("selecao_reativa_delta", float("inf")),
])
def test_target_recusa_valores_fora_do_contrato(nome, valor):
    plano = modelo("ufes", "alns")
    valores = referencia_ufes_11()["parametros"]
    valores[nome] = valor
    with pytest.raises(ValueError):
        valores_configuracao(plano, valores)


def test_target_recusa_dimensao_ausente_ou_termo_termico_antigo():
    plano = modelo("ufes", "alns")
    valores = referencia_ufes_11()["parametros"]
    valores.pop("worst_sample_size")
    with pytest.raises(ValueError, match="incompleta"):
        valores_configuracao(plano, valores)
    valores = referencia_ufes_11()["parametros"]
    valores["razao_declinio"] = 0.0476
    with pytest.raises(ValueError, match="desconhecido"):
        valores_configuracao(plano, valores)


@pytest.mark.parametrize("nome,valor", [
    ("minimo_destroy", 1), ("destroy_beta", 2), ("penalidade_adaptativa", True),
    ("reheat_ativo", True), ("destroy_limit_decrescente", True),
    ("repair_p_max_noise", 1100), ("destroy_ops_ativos", ["random_destroy"]),
])
def test_execucao_recusa_mudar_decisoes_fixas_do_cenario(nome, valor):
    from timetable.experiments.comparacao.adaptadores import parametros

    plano = modelo("ufes", "alns")
    plano["tempo_total_s"] = 180
    cfg = plano["configuracoes"][0]
    cfg["parametros"][nome] = valor
    with pytest.raises(ValueError, match="Parâmetro fixo"):
        parametros(plano, cfg)


def test_calibracao_altera_somente_b_e_target_respeita_limite_efetivo():
    plano = modelo("ufes", "alns")
    antes = texto_parametros(plano)
    plano["calibracao_temporal"] = {"dominio": [80, 100]}
    depois = texto_parametros(plano)
    assert depois == antes.replace('(80, 140)', '(80, 100)')
    valores = referencia_ufes_11()["parametros"]
    valores["selecao_reativa_b"] = 101
    with pytest.raises(ValueError, match="fora do domínio"):
        valores_configuracao(plano, valores)


def test_espaco_historico_permanece_explicito_com_dez_dimensoes():
    plano = modelo("ufes", "alns", espaco_parametros="padrao")
    assert "alns_reativo_740_4inst" in str(arquivo_parametros(plano))
    assert len(dominios(plano)) == 10
    assert "razao_declinio" in plano["configuracoes"][0]["parametros"]
    assert "temperatura_inicial" not in dominios(plano)


@pytest.mark.parametrize("problema,metodo", [("itc2007_cbctt", "alns"), ("ufes", "brkga")])
def test_espaco_onze_nao_e_aplicado_a_outro_modelo_ou_metodo(problema, metodo):
    with pytest.raises(ValueError, match="somente ao ALNS UFES"):
        modelo(problema, metodo, espaco_parametros="alns_ufes_11")
