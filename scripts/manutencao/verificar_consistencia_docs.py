#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/manutencao/verificar_consistencia_docs.py

Confere que os NUMEROS declarados na documentacao batem com o codigo.

POR QUE ESTE SCRIPT EXISTE
--------------------------
Em 2026-09-05 uma auditoria encontrou 20 divergencias em 8 arquivos, todas do
mesmo tipo: o espaco de busca mudou (D9 em 02/09, entrada de
`selecao_reativa_delta` em 04/09) e os documentos que repetiam a contagem nao
acompanharam. Havia contradicao dentro do MESMO arquivo, com "9 parametros" em
um paragrafo e "as 8 declaracoes" no seguinte.

Os guias principais concentram execução e armazenamento. Números necessários
ao protocolo, à explicação do modelo e ao artigo continuam conferidos contra
as fontes; links dos índices e READMEs ativos também precisam ter destino.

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
    python scripts/manutencao/verificar_consistencia_docs.py          # 0 = tudo bate
    python scripts/manutencao/verificar_consistencia_docs.py -v       # lista o que conferiu
Roda tambem como teste: tests/experiments/test_consistencia_docs.py
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, List, Optional
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

from timetable.solver.alns.ufes.config import PARAMETROS_ALNS  # noqa: E402

try:                                  # 3.11+
    import tomllib as _toml
except ModuleNotFoundError:           # 3.10
    import tomli as _toml  # type: ignore[no-redef]

P_EXPERIMENTO = RAIZ / "config" / "ufes" / "experimento.toml"
P_ARTIGO = "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex"
P_CENARIO_VIGENTE = RAIZ / "tuning/irace/scenarios/alns_reativo_740_4inst"


def orcamento_racing_vigente() -> int:
    return int(ler_opcao_scenario(
        (P_CENARIO_VIGENTE / "scenario.txt").read_text(encoding="utf-8"), "maxExperiments"))


def ler_iters_avaliacao_final() -> int:
    """`iters` de [parametros.alns] no experimento.toml.

    E o orcamento da AVALIACAO FINAL, em iteracoes por causa da decisao D9.
    Provisorio por construcao: saiu do custo da configuracao DEFAULT e deve ser
    recalibrado com o custo da configuracao SINTONIZADA depois da campanha (item
    descrito em docs/EXPERIMENTOS.md). As checagens abaixo existem para que, no dia em
    que ele mudar, o paragrafo de limitacoes do artigo NAO fique para tras em
    silencio: ele cita este numero e dois derivados dele.
    """
    dados = _toml.loads(P_EXPERIMENTO.read_text(encoding="utf-8"))
    try:
        return int(dados["parametros"]["alns"]["iters"])
    except KeyError as e:
        raise SystemExit(
            f"VERIFICADOR: nao achei [parametros.alns].iters em {P_EXPERIMENTO}: {e}"
        ) from e

# Reaproveita os leitores e a classificacao do gerador da planilha: uma fonte
# so para "o que e sintonizado, derivado, orcamento, fixo e inerte".
from scripts.analises.gerar_planilha_parametros import (  # noqa: E402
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
    # Orcamento da AVALIACAO FINAL, em iteracoes, e o periodo do recalculo da
    # selecao reativa. Os dois juntos determinam quantas vezes a distribuicao
    # e atualizada e por quanto tempo ela fica uniforme, numeros que o artigo
    # declara no paragrafo de limitacoes.
    iters_final: int
    selecao_reativa_b: int

    @property
    def atualizacoes_final(self) -> int:
        """Quantas vezes a distribuicao e recalculada na avaliacao final.

        O recalculo roda em `if iteracao % selecao_reativa_b == 0`
        (timetable/solver/alns/ufes/algoritmo.py), logo floor(iters / B).
        """
        return self.iters_final // self.selecao_reativa_b

    @property
    def pct_uniforme_final(self) -> int:
        """Fracao do horizonte da avaliacao final em regime uniforme, em %.

        A primeira atualizacao acontece na iteracao B, entao a distribuicao
        inicial 1/n governa as B primeiras iteracoes de um horizonte de `iters`.
        Arredondado, porque o artigo declara "cerca de X%".
        """
        return round(100 * self.selecao_reativa_b / self.iters_final)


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
        iters_final=ler_iters_avaliacao_final(),
        selecao_reativa_b=int(PARAMETROS_ALNS["selecao_reativa_b"]),
        exp_por_parametro=round(max_exp / len(nomes)),
        nomes_espaco=nomes,
    )


# ---------------------------------------------------------------------------
# As declaracoes, capturadas por ancora
# ---------------------------------------------------------------------------

# Numeros por extenso. Texto academico em portugues escreve numero pequeno por
# extenso ("sete atualizacoes"), e uma declaracao escrita assim precisa ser
# conferida do mesmo jeito que uma escrita em digito. Sem isso, a alternativa
# seria reescrever a prosa para caber no verificador, que e o rabo abanando o
# cachorro.
NUM_PT = {
    "zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "três": 3,
    "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9,
    "dez": 10, "onze": 11, "doze": 12, "treze": 13, "quatorze": 14,
    "catorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17,
    "dezoito": 18, "dezenove": 19, "vinte": 20,
}


def por_extenso(s: str) -> int:
    """Converte numero por extenso, ou digito, em int."""
    s = s.strip().lower()
    if s.isdigit():
        return int(s)
    if s not in NUM_PT:
        raise SystemExit(
            f"VERIFICADOR: nao sei converter o numeral {s!r} para inteiro.\n"
            "Acrescente a entrada em NUM_PT neste script."
        )
    return NUM_PT[s]


@dataclass
class Checagem:
    arquivo: str
    padrao: str          # regex com UM grupo de captura, o numero declarado
    esperado: Callable[[Verdade], int]
    descricao: str
    # Como ler o grupo capturado. `int` serve para digito; `por_extenso` aceita
    # tambem numero escrito em palavra.
    converter: Callable[[str], int] = int


CHECAGENS: List[Checagem] = [
    # ---- docs/espaco_de_busca.md -----------------------------------------
    Checagem("docs/espaco_de_busca.md", r"[Dd]os (\d+) parâmetros\s*\n?> ?que o solver aceita",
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

    # ---- artigo do SBPO: o paragrafo de limitacoes -------------------------
    # POR QUE ESTAS CINCO CHECAGENS EXISTEM. O paragrafo de limitacoes do artigo
    # declara o orcamento da avaliacao final e DOIS numeros derivados dele: o
    # numero de atualizacoes da distribuicao e a fracao do horizonte em regime
    # uniforme. Esse orcamento (`iters` em [parametros.alns]) e PROVISORIO por
    # construcao: saiu do custo da configuracao DEFAULT e sera recalibrado com o
    # custo da configuracao SINTONIZADA depois da campanha. No dia em que ele
    # mudar, os tres numeros do artigo mudam junto, e a maneira de descobrir isso
    # nao pode ser reler o paragrafo por acaso.
    Checagem(P_ARTIGO, r"a avaliação final executa (\d+) iterações",
             lambda v: v.iters_final,
             "artigo, limitacoes: orcamento da avaliacao final"),
    Checagem(P_ARTIGO,
             r"a avaliação final executa \d+ iterações, ou\s+(\w+)\s+atualizações",
             lambda v: v.atualizacoes_final,
             "artigo, limitacoes: atualizacoes da distribuicao = floor(iters/B)",
             converter=por_extenso),
    Checagem(P_ARTIGO,
             r"durante cerca de\s+\$(\d+)\\%\$ dele na configuração avaliada",
             lambda v: v.pct_uniforme_final,
             "artigo, limitacoes: fracao do horizonte em regime uniforme = B/iters"),
    Checagem(P_ARTIGO, r"a primeira atualização ocorre na iteração \$B = (\d+)\$",
             lambda v: v.selecao_reativa_b,
             "artigo, limitacoes: periodo B na primeira atualizacao"),
    Checagem(P_ARTIGO, r"\$\|\\mathcal\{R\}\| = \d+\$ e \$B = (\d+)\$",
             lambda v: v.selecao_reativa_b,
             "artigo, limitacoes: periodo B na configuracao avaliada"),

    # ---- Guia consolidado: as repetições dos documentos retirados saíram. --
    Checagem("docs/EXPERIMENTOS.md", r"com (\w+) parâmetros e \d+ iterações",
             lambda v: v.n_espaco, "protocolo: tamanho do espaco", converter=por_extenso),
    Checagem("docs/EXPERIMENTOS.md", r"com \w+ parâmetros e (\d+) iterações",
             lambda v: int(_toml.loads((P_CENARIO_VIGENTE / "protocolo.toml").read_text(
                 encoding="utf-8"))["iters"]), "protocolo: iteracoes do target"),

    # O índice identifica o cenário; o protocolo concentra seus orçamentos.
    Checagem("tuning/irace/README.md", r"seleção reativa e (\w+) parâmetros",
             lambda v: v.n_espaco, "abertura: dimensão do espaço", converter=por_extenso),
    Checagem("docs/EXPERIMENTOS.md", r"as (\d+) declarações são exercitadas",
             lambda v: v.n_espaco, "ausência de parâmetros condicionais"),
    Checagem("docs/EXPERIMENTOS.md", r"três rodadas de ([\d.]+) avaliações",
             lambda v: orcamento_racing_vigente(), "orçamento do cenário",
             converter=lambda s: int(s.replace(".", ""))),
    Checagem("docs/EXPERIMENTOS.md", r"aproximadamente\s+(\d+) avaliações por parâmetro",
             lambda v: round(orcamento_racing_vigente() / v.n_espaco),
             "quociente aritmético do orçamento"),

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


def verificar_tabela_parametros(texto: str) -> List[Falha]:
    """Confere domínios, tipos e defaults, além da contagem das declarações."""
    params, _ = ler_parameters(P_PARAMETERS)
    defaults = ler_default(P_DEFAULT)
    linhas = re.findall(
        r"^\| ([a-z_]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", texto, re.M
    )
    nomes = [p["nome"] for p in params]
    falhas = []
    if [linha[0] for linha in linhas] != nomes:
        falhas.append(Falha("docs/espaco_de_busca.md", None,
                            "nomes e ordem da tabela de parametros", nomes,
                            [linha[0] for linha in linhas]))
        return falhas
    for p, (nome, tipo, dominio, padrao) in zip(params, linhas, strict=False):
        tipo_esperado = "inteiro" if p["tipo"].startswith("i") else "real"
        if "log" in p["tipo"]:
            tipo_esperado += ", log"
        esperado = (tipo_esperado, float(p["minimo"]), float(p["maximo"]),
                    float(defaults[nome]))
        try:
            minimo, maximo = dominio.strip().split("–")
            numeros = [float(n.strip().replace(".", "").replace(",", "."))
                       for n in (minimo, maximo, padrao)]
            encontrado = (tipo.strip(), *numeros)
        except ValueError:
            encontrado = (tipo, dominio, padrao)
        if encontrado != esperado:
            falhas.append(Falha("docs/espaco_de_busca.md", None, nome,
                                esperado, encontrado))
    return falhas


GUIAS_OBRIGATORIOS = (
    "README.md", "docs/EXECUCAO_WINDOWS.md", "outputs/README.md", "scripts/README.md",
    "tests/README.md", "tuning/irace/README.md", "data/pacotes_instancias/README.md",
    "Artigo_Dissertacao/pseudocodigos/README.md",
)


def verificar_links_guias() -> List[Falha]:
    """Confere guias e READMEs ativos, sem exigir atualização de registros históricos."""
    arquivos = {RAIZ / nome for nome in GUIAS_OBRIGATORIOS}
    arquivos.update(
        p for p in (RAIZ / "docs").rglob("*.md")
        if not {"historico", "gerados"}.intersection(p.relative_to(RAIZ / "docs").parts)
    )
    for pasta in ("scripts", "tests", "timetable", "config", "tuning/irace"):
        arquivos.update(
            p for p in (RAIZ / pasta).rglob("README.md")
            if "fixtures" not in p.relative_to(RAIZ).parts
        )
    falhas = []
    for arquivo in sorted(arquivos):
        if not arquivo.is_file():
            falhas.append(Falha(str(arquivo.relative_to(RAIZ)), None,
                                "guia ausente", "arquivo existente", "ausente"))
            continue
        texto = arquivo.read_text(encoding="utf-8")
        for m in re.finditer(r"\[[^\]\n]+\]\(([^)\n]+)\)", texto):
            alvo = unquote(m.group(1).strip().strip("<>").split("#", 1)[0])
            if not alvo or re.match(r"^[a-zA-Z][\w+.-]*:", alvo):
                continue
            if not (arquivo.parent / alvo).exists():
                falhas.append(Falha(str(arquivo.relative_to(RAIZ)),
                                    texto.count("\n", 0, m.start()) + 1,
                                    "link local sem destino", "arquivo existente", alvo))
    return falhas


def verificar(verbose: bool = False) -> List[Falha]:
    v = coletar_verdade()
    falhas = verificar_links_guias()
    guia = RAIZ / "docs/espaco_de_busca.md"
    if guia.is_file():
        falhas.extend(verificar_tabela_parametros(guia.read_text(encoding="utf-8")))

    # --- 1. coerencia estrutural, antes de olhar texto ---------------------
    try:
        conferir_cobertura(montar_classificacao(v.nomes_espaco))
    except SystemExit as e:
        falhas.append(Falha("timetable/solver/alns/ufes/config.py", None,
                            "classificacao nao cobre PARAMETROS_ALNS", "cobertura total", str(e)))

    defaults = ler_default(P_DEFAULT)
    if list(defaults) != v.nomes_espaco:
        falhas.append(Falha("tuning/irace/scenarios/alns_reativo_740/default.txt", None,
                            "colunas do default.txt divergem do parameters.txt (o arquivo e "
                            "POSICIONAL: nomes e ordem tem de bater)",
                            v.nomes_espaco, list(defaults)))

    if v.max_experiments <= 0:
        falhas.append(Falha(str(P_SCENARIO), None,
                            "orçamento de racing inválido", "> 0", v.max_experiments))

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
                            "nenhuma ficha de parametros; rode scripts/analises/gerar_planilha_parametros.py",
                            "1 arquivo", 0))
    else:
        ficha = fichas[-1]
        for fonte in (P_PARAMETERS, P_DEFAULT, P_SCENARIO):
            if fonte.stat().st_mtime > ficha.stat().st_mtime:
                falhas.append(Falha(f"docs/{ficha.name}", None,
                                    f"a ficha e mais antiga que {fonte.name}; regere com "
                                    f"scripts/analises/gerar_planilha_parametros.py",
                                    "ficha mais nova que as fontes", "ficha vencida"))
                break

    # O cenário antigo é um registro preservado: suas contagens são conferidas
    # contra seus próprios arquivos, nunca contra o cenário novo de dez parâmetros.
    historico = RAIZ / "tuning/irace/scenarios/alns_proposto"
    params_antigos, _ = ler_parameters(historico / "parameters.txt")
    max_antigo = int(ler_opcao_scenario(
        (historico / "scenario.txt").read_text(encoding="utf-8"), "maxExperiments"))
    v_antigo = replace(v, n_espaco=len(params_antigos), max_experiments=max_antigo,
                       exp_por_parametro=round(max_antigo / len(params_antigos)))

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
        encontrado = c.converter(m.group(1))
        base = v_antigo if c.arquivo.startswith("tuning/irace/scenarios/alns_proposto/") else v
        esperado = c.esperado(base)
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
        print("Verdade extraida do codigo:")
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
