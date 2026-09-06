#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/verificar_consistencia_docs.py

Confere que os NUMEROS declarados na documentacao batem com o codigo.

POR QUE ESTE SCRIPT EXISTE
--------------------------
Em 2026-09-05 uma auditoria encontrou 20 divergencias em 8 arquivos, todas do
mesmo tipo: o espaco de busca mudou (D9 em 02/09, entrada de
`selecao_reativa_delta` em 04/09) e os documentos que repetiam a contagem nao
acompanharam. Havia contradicao dentro do MESMO arquivo, com "9 parametros" em
um paragrafo e "as 8 declaracoes" no seguinte.

Repetir um numero em oito lugares e uma decisao ruim que ja esta tomada: os
documentos existem, sao lidos por gente, e transformar todos em ponteiros para
uma fonte unica tornaria a leitura pior. A alternativa e esta: manter a
repeticao e AUTOMATIZAR a conferencia.

O QUE E VERDADE E O QUE E DECLARACAO
------------------------------------
A verdade vem do codigo, sempre:
  - `parameters.txt`            quantos parametros o irace sintoniza
  - `default.txt`               a candidata inicial, que tem de bater coluna a coluna
  - `scenario.txt`              `maxExperiments`
  - `PARAMETROS_ALNS`           quantos parametros o solver aceita
  - assinatura de `alns_search` quais existem so no codigo
A declaracao vem dos .md e dos comentarios dos .txt, capturada por ancora
textual. Se a ancora sumir (alguem reescreveu o paragrafo), isso TAMBEM e
falha: o texto precisa ser reconferido, nao ignorado em silencio.

O QUE ESTE SCRIPT NAO FAZ
-------------------------
Nao confere prosa, nao confere numeros de MEDICAO (tempos, FO, desvios) e nao
julga registro historico. Uma frase como "44,5% do dominio de beta nao
completava o declinio em I = 100" e um registro datado, correto, e continua
correto depois de o orcamento virar 200. Confundir registro historico com
afirmacao no presente foi metade do problema; o script so olha as afirmacoes
que descrevem o ESTADO ATUAL.

USO
---
    python scripts/verificar_consistencia_docs.py          # 0 = tudo bate
    python scripts/verificar_consistencia_docs.py -v       # lista o que conferiu
Roda tambem como teste: tests/test_consistencia_docs.py
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

from timetable.solver.config import PARAMETROS_ALNS  # noqa: E402

# Reaproveita os leitores e a classificacao do gerador da planilha: uma fonte
# so para "o que e sintonizado, derivado, orcamento, fixo e inerte".
from gerar_planilha_parametros import (  # noqa: E402
    P_DEFAULT,
    P_PARAMETERS,
    P_SCENARIO,
    SO_ASSINATURA,
    conferir_cobertura,
    ler_default,
    ler_opcao_scenario,
    ler_parameters,
    montar_classificacao,
)


# ---------------------------------------------------------------------------
# A verdade, extraida do codigo
# ---------------------------------------------------------------------------

@dataclass
class Verdade:
    n_espaco: int
    n_dicionario: int
    n_so_assinatura: int
    n_inertes: int
    n_fixos_ativos: int
    n_derivados: int
    n_orcamento: int
    max_experiments: int
    exp_por_parametro: int
    nomes_espaco: List[str]


def coletar_verdade() -> Verdade:
    params, _ = ler_parameters(P_PARAMETERS)
    nomes = [p["nome"] for p in params]
    cls = montar_classificacao(nomes)
    contagem: dict = {}
    for v in cls.values():
        contagem[v] = contagem.get(v, 0) + 1
    max_exp = int(ler_opcao_scenario(
        P_SCENARIO.read_text(encoding="utf-8", errors="replace"), "maxExperiments"))
    return Verdade(
        n_espaco=len(nomes),
        n_dicionario=len(PARAMETROS_ALNS),
        n_so_assinatura=len(SO_ASSINATURA),
        n_inertes=contagem.get("Inerte", 0),
        n_fixos_ativos=contagem.get("Fixo e ativo", 0),
        n_derivados=contagem.get("Derivado dos sintonizados", 0),
        n_orcamento=contagem.get("Orcamento, fixado por fora", 0),
        max_experiments=max_exp,
        exp_por_parametro=round(max_exp / len(nomes)),
        nomes_espaco=nomes,
    )


# ---------------------------------------------------------------------------
# As declaracoes, capturadas por ancora
# ---------------------------------------------------------------------------

@dataclass
class Checagem:
    arquivo: str
    padrao: str          # regex com UM grupo de captura, o numero declarado
    esperado: Callable[[Verdade], int]
    descricao: str


CHECAGENS: List[Checagem] = [
    # ---- docs/espaco_de_busca.md -----------------------------------------
    Checagem("docs/espaco_de_busca.md", r"dos (\d+) parâmetros\s*\n?> ?que o solver aceita",
             lambda v: v.n_dicionario, "cabecalho: total do PARAMETROS_ALNS"),
    Checagem("docs/espaco_de_busca.md", r"\*\*(\d+) são sintonizados\*\*",
             lambda v: v.n_espaco, "cabecalho: quantos o irace sintoniza"),
    Checagem("docs/espaco_de_busca.md", r"## 1\. O que o irace sintoniza: (\d+) parâmetros",
             lambda v: v.n_espaco, "titulo da secao 1"),
    Checagem("docs/espaco_de_busca.md", r"## 2\. Derivados em tempo de execução: (\d+) parâmetros",
             lambda v: v.n_derivados, "titulo da secao 2"),
    Checagem("docs/espaco_de_busca.md", r"## 3\. Orçamento: (\d+) parâmetros",
             lambda v: v.n_orcamento, "titulo da secao 3"),
    Checagem("docs/espaco_de_busca.md", r"\*\*Nenhum parâmetro condicional\.\*\* As (\d+) declarações",
             lambda v: v.n_espaco, "secao 1: declaracoes exercitadas"),
    Checagem("docs/espaco_de_busca.md", r"\| Sintonizados pelo irace \| \*\*(\d+)\*\* \|",
             lambda v: v.n_espaco, "secao 10: sintonizados"),
    Checagem("docs/espaco_de_busca.md", r"\| Fixos e ativos \| (\d+) \|",
             lambda v: v.n_fixos_ativos, "secao 10: fixos e ativos"),
    Checagem("docs/espaco_de_busca.md", r"\| \*\*Total em `PARAMETROS_ALNS`\*\* \| \*\*(\d+)\*\* \|",
             lambda v: v.n_dicionario, "secao 10: total"),
    Checagem("docs/espaco_de_busca.md", r"\| Só na assinatura, invisíveis ao `config\.py` \| (\d+) \|",
             lambda v: v.n_so_assinatura, "secao 10: so na assinatura"),
    Checagem("docs/espaco_de_busca.md", r"\*\*Dos (\d+) parâmetros do dicionário",
             lambda v: v.n_dicionario, "fecho: total"),
    Checagem("docs/espaco_de_busca.md", r"\*\*Dos \d+ parâmetros do dicionário, (\d+) não têm efeito",
             lambda v: v.n_inertes, "fecho: inertes"),

    # ---- docs/PENDENCIAS.md ----------------------------------------------
    Checagem("docs/PENDENCIAS.md", r"\*\*Espaço de busca:\*\* \*\*(\d+) parâmetros\*\*",
             lambda v: v.n_espaco, "resumo fixo: tamanho do espaco"),
    Checagem("docs/PENDENCIAS.md", r"Nenhum parâmetro condicional: as (\d+) declarações",
             lambda v: v.n_espaco, "resumo fixo: declaracoes"),

    # ---- docs/decisoes.md -------------------------------------------------
    Checagem("docs/decisoes.md",
             r"\| Tamanho do espaço de busca \| \d+ parâmetros \| \*\*(\d+) parâmetros\*\*",
             lambda v: v.n_espaco, "tabela de revisoes: valor vigente"),

    # ---- docs/roteiro_dissertacao.md --------------------------------------
    Checagem("docs/roteiro_dissertacao.md", r"O espaço vigente tem (\d+) parâmetros",
             lambda v: v.n_espaco, "nota da Fase 4"),

    # ---- tuning/irace/README.md -------------------------------------------
    Checagem("tuning/irace/README.md",
             r"\| \*\*atual \(\d{4}-\d{2}-\d{2}\)\*\* \| \*\*(\d+)\*\* \|",
             lambda v: v.n_espaco, "secao 5b: linha atual da tabela"),
    Checagem("tuning/irace/README.md", r"e as (\d+) declarações são exercitadas",
             lambda v: v.n_espaco, "secao 5b: declaracoes"),
    Checagem("tuning/irace/README.md", r"Com os (\d+) parâmetros vigentes",
             lambda v: v.n_espaco, "secao 5b: exp por parametro (n)"),
    Checagem("tuning/irace/README.md", r"são \*\*(\d+) experimentos por parâmetro\*\*",
             lambda v: v.exp_por_parametro, "secao 5b: exp por parametro (valor)"),
    Checagem("tuning/irace/README.md", r"Situação em \d{4}-\d{2}-\d{2}: (\d+) parâmetros",
             lambda v: v.n_espaco, "secao 6: custo computacional (n)"),
    Checagem("tuning/irace/README.md", r"ou (\d+) experimentos por parâmetro",
             lambda v: v.exp_por_parametro, "secao 6: custo computacional (valor)"),

    # ---- tuning/irace/scenarios/alns_proposto/scenario.txt ----------------
    # O rotulo "VIGENTE" separa este bloco dos blocos historicos do mesmo
    # arquivo, que trazem a mesma conta com os numeros da epoca (1200 / 8 = 150).
    Checagem("tuning/irace/scenarios/alns_proposto/scenario.txt",
             r"EFEITO NO ORCAMENTO, VIGENTE: \d+ / (\d+) = \d+ experimentos por parametro",
             lambda v: v.n_espaco, "bloco vigente: divisor"),
    Checagem("tuning/irace/scenarios/alns_proposto/scenario.txt",
             r"EFEITO NO ORCAMENTO, VIGENTE: (\d+) / \d+ = \d+ experimentos por parametro",
             lambda v: v.max_experiments, "bloco vigente: maxExperiments"),
    Checagem("tuning/irace/scenarios/alns_proposto/scenario.txt",
             r"EFEITO NO ORCAMENTO, VIGENTE: \d+ / \d+ = (\d+) experimentos por parametro",
             lambda v: v.exp_por_parametro, "bloco vigente: quociente"),
    Checagem("tuning/irace/scenarios/alns_proposto/scenario.txt",
             r"CONTINUA SEM PARAMETRO CONDICIONAL: as (\d+) declaracoes",
             lambda v: v.n_espaco, "bloco de 04/09: declaracoes"),
    Checagem("tuning/irace/scenarios/alns_proposto/scenario.txt",
             r"cada avaliacao envia (\d+) switches\.\n?## *\n?## RESSALVA",
             lambda v: v.n_espaco, "bloco de 04/09: switches enviados"),

    # ---- tuning/irace/scenarios/alns_proposto/parameters.txt --------------
    Checagem("tuning/irace/scenarios/alns_proposto/parameters.txt",
             r"## EFEITO NA CONTAGEM: espaco de \d+ -> (\d+) parametros",
             lambda v: v.n_espaco, "secao do delta: contagem"),
    Checagem("tuning/irace/scenarios/alns_proposto/parameters.txt",
             r"maxExperiments = (\d+) sao \d+ experimentos por parametro",
             lambda v: v.max_experiments, "secao do delta: maxExperiments"),
    Checagem("tuning/irace/scenarios/alns_proposto/parameters.txt",
             r"maxExperiments = \d+ sao (\d+) experimentos por parametro",
             lambda v: v.exp_por_parametro, "secao do delta: quociente"),
]


@dataclass
class Falha:
    arquivo: str
    linha: Optional[int]
    descricao: str
    esperado: object
    encontrado: object

    def __str__(self) -> str:
        onde = f"{self.arquivo}:{self.linha}" if self.linha else self.arquivo
        return (f"{onde}\n"
                f"    {self.descricao}\n"
                f"    codigo diz {self.esperado!r}, o texto diz {self.encontrado!r}")


def verificar(verbose: bool = False) -> List[Falha]:
    v = coletar_verdade()
    falhas: List[Falha] = []

    # --- 1. coerencia estrutural, antes de olhar texto ---------------------
    try:
        conferir_cobertura(montar_classificacao(v.nomes_espaco))
    except SystemExit as e:
        falhas.append(Falha("timetable/solver/config.py", None,
                            "classificacao nao cobre PARAMETROS_ALNS", "cobertura total", str(e)))

    defaults = ler_default(P_DEFAULT)
    if list(defaults) != v.nomes_espaco:
        falhas.append(Falha("tuning/irace/scenarios/alns_proposto/default.txt", None,
                            "colunas do default.txt divergem do parameters.txt (o arquivo e "
                            "POSICIONAL: nomes e ordem tem de bater)",
                            v.nomes_espaco, list(defaults)))

    if v.exp_por_parametro < 200:
        falhas.append(Falha("tuning/irace/scenarios/alns_proposto/scenario.txt", None,
                            "maxExperiments caiu abaixo da regra de bolso de 200 por parametro",
                            ">= 200", v.exp_por_parametro))

    # --- 2. a planilha corrente ficou para tras? ---------------------------
    # Ordenada por mtime, nao por nome: o nome carrega a data do relogio de quem
    # gerou, e um relogio em UTC produz nome do dia seguinte a noite.
    fichas = sorted((RAIZ / "docs").glob("parametros_espaco_busca_alns_proposto_*.xlsx"),
                    key=lambda f: f.stat().st_mtime)
    if len(fichas) > 1:
        falhas.append(Falha("docs/", None,
                            "ha mais de uma ficha de parametros em docs/. Ficha paralela e o "
                            "defeito que este verificador existe para impedir: mantenha uma so "
                            "e mova as antigas para docs/historico/",
                            "1 ficha", [f.name for f in fichas]))
    if not fichas:
        falhas.append(Falha("docs/", None,
                            "nenhuma ficha de parametros; rode scripts/gerar_planilha_parametros.py",
                            "1 arquivo", 0))
    else:
        ficha = fichas[-1]
        for fonte in (P_PARAMETERS, P_DEFAULT, P_SCENARIO):
            if fonte.stat().st_mtime > ficha.stat().st_mtime:
                falhas.append(Falha(f"docs/{ficha.name}", None,
                                    f"a ficha e mais antiga que {fonte.name}; regere com "
                                    f"scripts/gerar_planilha_parametros.py",
                                    "ficha mais nova que as fontes", "ficha vencida"))
                break

    # --- 3. as declaracoes nos documentos ----------------------------------
    for c in CHECAGENS:
        caminho = RAIZ / c.arquivo
        if not caminho.exists():
            falhas.append(Falha(c.arquivo, None, "arquivo nao existe", "existir", "ausente"))
            continue
        texto = caminho.read_text(encoding="utf-8", errors="replace")
        m = re.search(c.padrao, texto)
        if m is None:
            falhas.append(Falha(c.arquivo, None,
                                f"{c.descricao}: ancora nao encontrada. O paragrafo foi reescrito? "
                                f"Reconfira o numero e ajuste o padrao neste script",
                                c.padrao, "ancora ausente"))
            continue
        linha = texto.count("\n", 0, m.start()) + 1
        encontrado = int(m.group(1))
        esperado = c.esperado(v)
        if encontrado != esperado:
            falhas.append(Falha(c.arquivo, linha, c.descricao, esperado, encontrado))
        elif verbose:
            print(f"  ok  {c.arquivo}:{linha}  {c.descricao} = {encontrado}")

    return falhas


def main() -> int:
    ap = argparse.ArgumentParser(description="Confere os numeros da documentacao contra o codigo.")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    v = coletar_verdade()
    if args.verbose:
        print(f"Verdade extraida do codigo:")
        print(f"  espaco de busca ......... {v.n_espaco} parametros")
        print(f"  PARAMETROS_ALNS ......... {v.n_dicionario} chaves "
              f"({v.n_fixos_ativos} fixos ativos, {v.n_inertes} inertes)")
        print(f"  so na assinatura ........ {v.n_so_assinatura}")
        print(f"  maxExperiments .......... {v.max_experiments} "
              f"({v.exp_por_parametro} por parametro)")
        print()

    falhas = verificar(verbose=args.verbose)
    if not falhas:
        print(f"OK  {len(CHECAGENS)} declaracoes conferidas, todas batem com o codigo.")
        return 0
    print(f"FALHOU  {len(falhas)} divergencia(s) entre documentacao e codigo:\n")
    for f in falhas:
        print(f)
        print()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
