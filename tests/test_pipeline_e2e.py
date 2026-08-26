"""
Teste de ponta a ponta do pipeline experimental (``run_instance``).

MOTIVO DESTE ARQUIVO
--------------------
Entre 2026-07-21 e 2026-08-25 o pipeline esteve QUEBRADO sem que ninguém
notasse: o commit ``e3ec4de`` removeu a definição de ``path_xlsx`` e deixou a
referência no dict ``summary``, de modo que TODA execução de ``run_instance``
abortava com ``NameError`` no último passo — depois de já ter feito todo o
trabalho e escrito as exportações. Numa execução multi-instância, a primeira
instância derrubava a corrida inteira.

Os testes que existiam (parser, modelo, regressão de FO, registro SOLVERS)
exercitam os COMPONENTES e passavam todos. Nenhum deles chamava o orquestrador
de ponta a ponta, que é onde o defeito estava. Este arquivo fecha essa lacuna.

O teste é deliberadamente barato: instância ``toy_UFES``, ALNS desligado,
saídas em diretório temporário. Roda em menos de um segundo e não escreve nada
dentro do repositório.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from tests.conftest import INSTANCIA_TOY

# FO exata do construtivo `fo_gulosa_cpp` na toy_UFES, variante v3, semente 42.
# Mesmo oráculo da tabela do artigo (Tabela "Resultados dos construtivos").
FO_ESPERADA_FO_GULOSA = 6.0
TOTAL_AULAS_TOY = 16


def _args_minimos() -> argparse.Namespace:
    """Namespace com os únicos três atributos que ``run_instance`` lê de ``args``."""
    return argparse.Namespace(elite=0.5, visualizar_construcao=False, dir_visual=None)


@pytest.fixture()
def resultado_e2e(tmp_path: Path):
    """
    Executa ``run_instance`` na toy_UFES com ALNS desligado, gravando em tmp_path.

    Devolve o payload do JSON de run. Se o pipeline abortar em qualquer ponto,
    a exceção sobe aqui e todos os testes deste módulo falham — que é
    exatamente o comportamento desejado.
    """
    from timetable.experiments.runner import ExperimentConfig, run_instance

    config = ExperimentConfig(
        variantes_janelas=["v3"],
        executar_tabu_puro=False,
        executar_tabu_hibrido=False,
        executar_alns=False,
        enable_run_logs=True,
        gerar_xlsx_horarios=False,
        alns_modo="unico",
        alns_variante="proposto",
    )

    run_instance(
        caminho_instancia=INSTANCIA_TOY,
        run_id="teste_e2e",
        args=_args_minimos(),
        raiz=tmp_path,
        seed_utilizada=42,
        construtivos_a_executar=[
            "guloso_restricao_mrv_lcv",
            "aleatorio",
            "fo_gulosa_cpp",
            "fo_elite",
        ],
        config=config,
    )

    caminho_json = tmp_path / "outputs" / "logs" / "runs" / f"{INSTANCIA_TOY.stem}.json"
    assert caminho_json.exists(), (
        "run_instance terminou sem escrever o JSON de run. É o sintoma do defeito "
        "de 2026-07-21: o pipeline faz todo o trabalho e morre ao montar o summary."
    )
    return json.loads(caminho_json.read_text(encoding="utf-8"))


def test_run_instance_completa_e_grava_o_summary(resultado_e2e):
    """O pipeline roda de ponta a ponta e o JSON de run tem as chaves esperadas."""
    for chave in ("run_id", "seed", "total_aulas", "tempos_s", "resultados_construtivos"):
        assert chave in resultado_e2e, f"chave ausente no summary: {chave!r}"
    assert resultado_e2e["run_id"] == "teste_e2e"
    assert resultado_e2e["seed"] == 42
    assert resultado_e2e["total_aulas"] == TOTAL_AULAS_TOY


def test_todos_os_construtivos_produzem_solucao_viavel(resultado_e2e):
    """Na toy_UFES os quatro construtivos alocam tudo e não violam hard."""
    resultados = resultado_e2e["resultados_construtivos"]
    assert len(resultados) == 4
    for nome, r in resultados.items():
        assert r["hard_ok"] is True, f"{nome}: solução viola restrição rígida"
        assert r["nao_alocadas"] == 0, f"{nome}: {r['nao_alocadas']} aulas não alocadas"
        assert r["alocadas"] == TOTAL_AULAS_TOY


def test_fo_do_melhor_construtivo_bate_com_o_oraculo(resultado_e2e):
    """
    Ancora o número que vai para a tabela do artigo.

    Se este assert quebrar, ou houve regressão, ou a FO mudou de propósito —
    e nesse caso a tabela do artigo precisa ser regerada junto.
    """
    fo = resultado_e2e["resultados_construtivos"]["fo_gulosa_cpp"]["objetivo"]
    assert fo == pytest.approx(FO_ESPERADA_FO_GULOSA), (
        f"FO do fo_gulosa_cpp na toy_UFES (v3, semente 42) mudou: "
        f"esperado {FO_ESPERADA_FO_GULOSA}, obtido {fo}"
    )


def test_sem_alns_o_summary_nao_traz_o_bloco_alns(resultado_e2e):
    """Com `executar_alns=False`, o bloco "alns" existe e fica vazio."""
    assert resultado_e2e.get("alns") == {}
