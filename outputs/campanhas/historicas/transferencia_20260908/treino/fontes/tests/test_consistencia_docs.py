# -*- coding: utf-8 -*-
"""
Teste de consistencia entre a documentacao e o codigo.

Motivo: em 2026-09-05 uma auditoria encontrou 20 divergencias em 8 arquivos,
todas do mesmo tipo. O espaco de busca mudou duas vezes em tres dias (D9 em
02/09, entrada de `selecao_reativa_delta` em 04/09) e os documentos que
repetiam a contagem nao acompanharam, com contradicao dentro do mesmo arquivo.

Este teste roda o `scripts/verificar_consistencia_docs.py`, que extrai a
verdade do codigo (parameters.txt, default.txt, scenario.txt, PARAMETROS_ALNS,
assinatura de alns_search) e a compara com os numeros declarados nos .md e nos
comentarios dos .txt.

FALHA AQUI NAO E BUG DE CODIGO: e documento desatualizado. A mensagem diz o
arquivo, a linha, o que o codigo diz e o que o texto diz.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

verificar_consistencia_docs = pytest.importorskip(
    "verificar_consistencia_docs",
    reason="scripts/verificar_consistencia_docs.py indisponivel (dependencias do projeto)",
)


def test_documentacao_bate_com_o_codigo() -> None:
    falhas = verificar_consistencia_docs.verificar()
    if falhas:
        detalhe = "\n\n".join(str(f) for f in falhas)
        pytest.fail(
            f"{len(falhas)} divergencia(s) entre documentacao e codigo.\n\n{detalhe}\n\n"
            "Corrija o texto, ou o padrao em scripts/verificar_consistencia_docs.py se o "
            "paragrafo foi reescrito de proposito.",
            pytrace=False,
        )


def test_verdade_extraida_e_coerente() -> None:
    """Sanidade da propria extracao: sem isso o teste acima poderia passar vazio."""
    v = verificar_consistencia_docs.coletar_verdade()
    assert v.n_espaco > 0, "nenhum parametro lido do parameters.txt"
    assert v.n_dicionario > v.n_espaco, "PARAMETROS_ALNS menor que o espaco de busca"
    assert v.max_experiments > 0
    assert v.exp_por_parametro == round(v.max_experiments / v.n_espaco)
    assert len(verificar_consistencia_docs.CHECAGENS) >= 20, (
        "a tabela de checagens encolheu; alguem removeu conferencias em vez de corrigir texto"
    )
