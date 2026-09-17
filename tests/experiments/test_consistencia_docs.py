# -*- coding: utf-8 -*-
"""
Teste de consistencia entre a documentacao e o codigo.

Motivo: em 2026-09-05 uma auditoria encontrou 20 divergencias em 8 arquivos,
todas do mesmo tipo. O espaco de busca mudou duas vezes em tres dias (D9 em
02/09, entrada de `selecao_reativa_delta` em 04/09) e os documentos que
repetiam a contagem nao acompanharam, com contradicao dentro do mesmo arquivo.

Este teste roda o `scripts/manutencao/verificar_consistencia_docs.py`, que extrai a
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

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts/manutencao"))

verificar_consistencia_docs = pytest.importorskip(
    "verificar_consistencia_docs",
    reason="scripts/manutencao/verificar_consistencia_docs.py indisponivel (dependencias do projeto)",
)


def test_documentacao_bate_com_o_codigo() -> None:
    falhas = verificar_consistencia_docs.verificar()
    if falhas:
        detalhe = "\n\n".join(str(f) for f in falhas)
        pytest.fail(
            f"{len(falhas)} divergencia(s) entre documentacao e codigo.\n\n{detalhe}\n\n"
            "Corrija o texto, ou o padrao em scripts/manutencao/verificar_consistencia_docs.py se o "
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


def test_intervalo_documentado_divergente_e_detectado():
    texto = (RAIZ / "docs/espaco_de_busca.md").read_text(encoding="utf-8")
    assert not verificar_consistencia_docs.verificar_tabela_parametros(texto)
    adulterado = texto.replace("| 80–140 |", "| 80–150 |", 1)
    assert adulterado != texto
    falhas = verificar_consistencia_docs.verificar_tabela_parametros(adulterado)
    assert len(falhas) == 1
    assert falhas[0].descricao == "selecao_reativa_b"


def test_parametro_omitido_da_tabela_e_detectado():
    texto = (RAIZ / "docs/espaco_de_busca.md").read_text(encoding="utf-8")
    adulterado = "\n".join(l for l in texto.splitlines()
                           if not l.startswith("| destroy_kappa |"))
    falhas = verificar_consistencia_docs.verificar_tabela_parametros(adulterado)
    assert falhas and "nomes e ordem" in falhas[0].descricao


def test_link_para_documento_removido_e_detectado(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    (tmp_path / "outputs").mkdir()
    (tmp_path / "tuning/irace").mkdir(parents=True)
    (tmp_path / "Artigo_Dissertacao/pseudocodigos").mkdir(parents=True)
    for nome in ("README.md", "outputs/README.md", "tuning/irace/README.md",
                 "Artigo_Dissertacao/pseudocodigos/README.md"):
        (tmp_path / nome).write_text("# Índice\n", encoding="utf-8")
    (tmp_path / "docs/README.md").write_text(
        "[Antigo](guia_removido.md)\n[Interno](#secao)\n"
        "[Web](https://example.org/artigo)\n", encoding="utf-8")
    monkeypatch.setattr(verificar_consistencia_docs, "RAIZ", tmp_path)
    falhas = verificar_consistencia_docs.verificar_links_guias()
    assert len(falhas) == 1
    assert falhas[0].encontrado == "guia_removido.md"
