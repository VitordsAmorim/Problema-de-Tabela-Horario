"""Escopo da consulta visual e exportação canônica em uma execução curta real."""

import csv
import json

import pytest

from scripts.experimentos.consulta_excel_ufes import entradas, executar, plano_consulta
from timetable.experiments.registros import ler_registro, listar_registros


@pytest.mark.rapido
def test_consulta_inclui_toy_e_reservadas_sem_selecao():
    plano = plano_consulta(None, 180.0, 42)
    assert len(plano["instancias"]) == 13
    assert {"ALG_20251", "VIX_20251"} <= {
        i["nome"] for i in plano["instancias"] if i["particao"] == "treino"
    }
    assert next(i["particao"] for i in plano["instancias"]
                if i["nome"] == "ALG_20252") == "avaliacao_final"
    assert sum(i["particao"] == "avaliacao_final" for i in plano["instancias"]) == 6
    assert plano["instancias"][-1]["nome"] == "toy_UFES"
    assert plano["configuracao"]["configuracao"] == "r03_c374"
    assert plano["avaliacao_final"] is False
    assert plano["usar_para_selecao"] is False


@pytest.mark.rapido
@pytest.mark.parametrize("nomes", [["toy_UFES", "toy_UFES"], ["comp01"], []])
def test_consulta_recusa_entradas_ambiguas(nomes):
    with pytest.raises(ValueError):
        entradas(nomes)


@pytest.mark.rapido
@pytest.mark.parametrize("tempo", [0, -1, float("inf"), float("nan")])
def test_consulta_recusa_orcamento_invalido(tempo):
    with pytest.raises(ValueError):
        plano_consulta(["toy_UFES"], tempo, 42)


@pytest.mark.integracao
def test_consulta_toy_constroi_carrega_valida_e_exporta(tmp_path):
    plano = plano_consulta(["toy_UFES"], 0.1, 42)
    executar(tmp_path, plano)
    assert (tmp_path / "excel/ALNS_toy_UFES.xlsx").is_file()
    assert (tmp_path / "iniciais/manifesto.json").is_file()
    registros = [ler_registro(p) for p in listar_registros(tmp_path / "resultados")]
    assert len(registros) == 1
    registro = registros[0]
    assert registro["protocolo"]["avaliacao_final"] is False
    assert registro["orcamento"]["criterio"] == "tempo"
    assert registro["orcamento"]["teto_tempo_s"] == 0.1
    assert registro["depois"]["avaliacao"]["hard_ok"]
    assert registro["depois"]["solucao"]["nao_alocadas"] == 0
    termico = json.loads((tmp_path / "parametros/toy_UFES.json").read_bytes())
    assert termico["parametros"]["max_iters_sem_melhoria"] is None
    with (tmp_path / "resumo.csv").open(encoding="utf-8-sig", newline="") as arq:
        linha = next(csv.DictReader(arq))
    assert float(linha["fo_final"]) == registro["depois"]["avaliacao"]["objetivo"]
