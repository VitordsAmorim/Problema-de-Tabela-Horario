"""Taxas dos operadores: exposição correta e peso igual entre instâncias."""
import pytest

from scripts.analises.analisar_operadores_ufes import resumir_execucoes, resumir_grupo

pytestmark = pytest.mark.rapido


def operador(usos: int, melhorias: int) -> dict:
    return {"tipo_operador": "repair", "nome_operador": "exemplo",
            "vezes_usado": usos, "aceitos": usos, "melhorias": melhorias,
            "ganho_fo_total": 0.0, "prob_selecao": 1.0}


def test_taxa_por_exposicao_dentro_da_instancia():
    r = resumir_grupo([operador(1, 1), operador(99, 9)], 100)
    assert r["melhoria_corrente_pct"] == 10.0
    assert r["uso_pct"] == 50.0


def test_resumo_global_da_peso_igual_a_instancias_com_exposicoes_distintas():
    execus = [{"config": "c", "instancia": i, "seed": 1, "operadores": [o]}
              for i, o in (("pequena", operador(1, 1)), ("grande", operador(99, 9)))]
    r = resumir_execucoes(execus, ["pequena", "grande"], 100)
    taxa = r["media_igual_instancias"][0]["melhoria_corrente_pct"]
    assert taxa == pytest.approx((100.0 + 100 * 9 / 99) / 2)
    assert taxa != 10.0


def test_sem_exposicao_nao_e_evidencia_de_ineficacia():
    r = resumir_grupo([operador(0, 0)], 100)
    assert r["melhoria_corrente_pct"] is None
    assert r["aceitacao_pct"] is None
    assert r["ganho_fo_positivo_por_uso"] is None
