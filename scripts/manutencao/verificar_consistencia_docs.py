#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Confere domínios, números declarados, ficha corrente e links dos guias."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

from timetable.solver.alns.ufes.config import (  # noqa: E402
    PARAMETROS_ALNS as PARAMETROS_ATUAIS,
)
from timetable.solver.alns.ufes.config import (  # noqa: E402
    PARAMETROS_ALNS_LEGADOS as PARAMETROS_ALNS,
)
from timetable.solver.alns.ufes.parametros import ParametrosALNS  # noqa: E402

try:                                  # 3.11+
    import tomllib as _toml
except ModuleNotFoundError:           # 3.10
    import tomli as _toml  # type: ignore[no-redef]

P_EXPERIMENTO = RAIZ / "config" / "ufes" / "experimento.toml"
P_ARTIGO = "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex"
P_CENARIO_VIGENTE = RAIZ / "tuning/irace/scenarios/alns_reativo_740_4inst"


def plano_alns_temporal() -> dict:
    """Configuração congelada usada pela coleta temporal descrita no artigo."""
    return json.loads((RAIZ / "config/ufes/alns_r02_brisingr.json").read_bytes())


def recorte_artigo(nome: str) -> dict:
    pasta = (RAIZ / P_ARTIGO).parent / "tabelas"
    return json.loads((pasta / nome).read_bytes())


def sementes_proxima_avaliacao(problema: str) -> int:
    """Lê o orçamento de sementes da próxima avaliação oficial no guia do protocolo."""
    guia = (RAIZ / "docs/EXPERIMENTOS.md").read_text(encoding="utf-8")
    linha = re.search(
        rf"^\| Nova avaliação oficial ALNS–BRKGA {problema} \| (\d+) sementes pareadas \|",
        guia, re.M,
    )
    if linha is None:
        raise SystemExit(f"VERIFICADOR: orçamento da próxima avaliação {problema} ausente no guia.")
    return int(linha[1])


def orcamento_racing_vigente() -> int:
    return int(ler_opcao_scenario(
        (P_CENARIO_VIGENTE / "scenario.txt").read_text(encoding="utf-8"), "maxExperiments"))


def ler_iters_avaliacao_final() -> int:
    """Horizonte operacional de [parametros.alns] no perfil UFES."""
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
    # Referência legada por iterações, ainda documentada no guia de reprodução.
    # O artigo usa o plano temporal, lido separadamente por plano_alns_temporal.
    iters_final: int
    selecao_reativa_b: int
    repeticoes_48h: int
    totais_48h: dict[str, dict[str, int]]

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
        Arredondado para a consulta do perfil legado.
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
    resumo_48h = recorte_artigo("resumo_ufes_vix_48h.json")
    repeticoes = {grupo["execucoes"] for grupo in resumo_48h["grupos"]}
    if len(repeticoes) != 1:
        raise SystemExit("VERIFICADOR: o resumo de 48 h não tem uma contagem comum por grupo.")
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
        repeticoes_48h=repeticoes.pop(),
        totais_48h=resumo_48h["por_metodo"],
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
    Checagem("docs/espaco_de_busca.md", r"\| \*\*Total em `PARAMETROS_ALNS_LEGADOS`\*\* \| \*\*(\d+)\*\* \|",
             lambda v: v.n_dicionario, "secao 10: total"),
    Checagem("docs/espaco_de_busca.md", r"\| Só na assinatura, invisíveis ao `config\.py` \| (\d+) \|",
             lambda v: v.n_so_assinatura, "secao 10: so na assinatura"),
    Checagem("docs/espaco_de_busca.md", r"\*\*Dos (\d+) parâmetros do dicionário",
             lambda v: v.n_dicionario, "fecho: total"),
    Checagem("docs/espaco_de_busca.md", r"\*\*Dos \d+ parâmetros do dicionário, (\d+) não têm efeito",
             lambda v: v.n_inertes, "fecho: inertes"),

    Checagem(P_ARTIGO, r"primeira atualização ocorre na iteração \$B=(\d+)\$",
             lambda v: plano_alns_temporal()["configuracao"]["parametros"]["selecao_reativa_b"],
             "artigo: período reativo da configuração temporal"),
    Checagem(P_ARTIGO, r"\$H=(\d+)\$",
             lambda v: plano_alns_temporal()["horizonte_resfriamento_iteracoes"],
             "artigo: horizonte térmico calibrado"),
    Checagem(P_ARTIGO, r"Cada execução dispõe de (\d+) segundos totais",
             lambda v: plano_alns_temporal()["tempo_total_s"],
             "artigo: orçamento total por execução"),
    Checagem(P_ARTIGO,
             r"A campanha de 48~h na UFES realizou (\d+) execuções por instância e método",
             lambda v: v.repeticoes_48h, "campanha de 48 h: repetições por instância e método"),
    Checagem(P_ARTIGO, r"As (\d+) execuções sequenciais somam 48~h nominais",
             lambda v: sum(m["concluidas"] for m in v.totais_48h.values()),
             "campanha de 48 h: execuções concluídas dos dois métodos"),
    Checagem(P_ARTIGO, r"As (\d+) execuções factíveis do ALNS melhoraram suas respectivas iniciais",
             lambda v: v.totais_48h["alns"]["factiveis"], "campanha de 48 h: ALNS factíveis"),
    Checagem(P_ARTIGO, r"Houve grade factível em (\d+) das \d+ execuções do BRKGA",
             lambda v: v.totais_48h["brkga"]["factiveis"], "campanha de 48 h: BRKGA factíveis"),
    Checagem(P_ARTIGO, r"Houve grade factível em \d+ das (\d+) execuções do BRKGA",
             lambda v: v.totais_48h["brkga"]["concluidas"], "campanha de 48 h: BRKGA concluídas"),
    Checagem(P_ARTIGO, r"As próximas avaliações oficiais na UFES e no ITC usarão (\d+) sementes",
             lambda v: sementes_proxima_avaliacao("UFES"), "próxima avaliação UFES: sementes"),
    Checagem(P_ARTIGO, r"As próximas avaliações oficiais na UFES e no ITC usarão (\d+) sementes",
             lambda v: sementes_proxima_avaliacao("ITC"), "próxima avaliação ITC: sementes"),
    Checagem("Artigo_Dissertacao/tabelas/alns_ufes_20_sementes_180s.tex",
             r"As (\d+) sementes de\s+cada instância",
             lambda v: len(plano_alns_temporal()["sementes"]),
             "tabela do ALNS: sementes por instância"),
    Checagem("Artigo_Dissertacao/tabelas/brkga_ufes_uma_chave_180s.tex",
             r"(\w+) sementes por instância",
             lambda v: len(recorte_artigo("brkga_r02_5_sementes_180s.json")["sementes"]),
             "tabela do BRKGA de uma chave: sementes por instância", converter=por_extenso),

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
        falhas.append(Falha("tuning/irace/scenarios/alns_reativo_740_4inst/default.txt", None,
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
                            "e remova as derivadas anteriores",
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
        esperado = c.esperado(v)
        if encontrado != esperado:
            falhas.append(Falha(c.arquivo, linha, c.descricao, esperado, encontrado))
        elif verbose:
            print(f"  ok  {c.arquivo}:{linha}  {c.descricao} = {encontrado}")

    return falhas


def verificar_espaco_temporal_ufes() -> List[Falha]:
    """Confronta as decisões da matriz com o espaço temporal e os nomes aceitos."""
    fonte = RAIZ / "tuning/irace/comparacao/alns_ufes_11_parameters.txt"
    parametros, _ = ler_parameters(fonte)
    texto = (RAIZ / "docs/espaco_de_busca.md").read_text(encoding="utf-8")
    matriz = texto.split("<!-- matriz-parametros-inicio -->")[1].split(
        "<!-- matriz-parametros-fim -->")[0]
    linhas = [
        [valor.strip().replace("`", "") for valor in linha.split("|")[1:-1]]
        for linha in matriz.splitlines() if linha.startswith("|")
    ][2:]
    escolhidas = {linha[1]: linha for linha in linhas if linha[3].startswith("SIM")}
    falhas = []
    if {linha[1] for linha in linhas} != ParametrosALNS.nomes_aceitos():
        falhas.append(Falha("docs/espaco_de_busca.md", None, "inventário da revisão",
                            sorted(ParametrosALNS.nomes_aceitos()),
                            sorted(linha[1] for linha in linhas)))
    nomes = {parametro["nome"] for parametro in parametros}
    if nomes != set(escolhidas) or len(parametros) != 11:
        falhas.append(Falha(str(fonte), None, "sintonia conjunta dos 11",
                            sorted(escolhidas), sorted(nomes)))
    if not nomes.issubset(PARAMETROS_ATUAIS):
        falhas.append(Falha(str(fonte), None, "parâmetros atuais do solver",
                            "nenhuma chave legada", sorted(nomes - set(PARAMETROS_ATUAIS))))
    for parametro in parametros:
        nome = parametro["nome"]
        if nome not in escolhidas:
            continue
        faixa = escolhidas[nome][2]
        dominio = re.search(r"(Real linear|Inteiro) ([\d.,]+)–([\d.,]+)", faixa)
        esperado = (
            "Inteiro" if parametro["tipo"] == "i" else "Real linear",
            float(parametro["minimo"]), float(parametro["maximo"]),
        )
        encontrado = None if dominio is None else (
            dominio[1], float(dominio[2].replace(".", "").replace(",", ".")),
            float(dominio[3].replace(".", "").replace(",", ".")),
        )
        if "log" in parametro["tipo"] or encontrado != esperado:
            falhas.append(Falha("docs/espaco_de_busca.md", None, nome,
                                esperado, encontrado))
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
    falhas.extend(verificar_espaco_temporal_ufes())
    from scripts.analises.gerar_tabela_instancias_ufes import DESTINO, gerar_tabela

    if not DESTINO.is_file() or DESTINO.read_text(encoding="utf-8") != gerar_tabela():
        falhas.append(Falha(str(DESTINO), None, "caracterização UFES compartilhada",
                            "tabela gerada das entradas e partições correntes", "desatualizada"))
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
