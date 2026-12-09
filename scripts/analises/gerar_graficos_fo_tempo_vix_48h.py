"""Gráficos FO x tempo, um por instância e método, da campanha pareada ALNS x BRKGA de 48 h.

Uso, na raiz do repositório, com a .venv (Python >= 3.11, numpy, matplotlib):

    python scripts/analises/gerar_graficos_fo_tempo_vix_48h.py extrair
    python scripts/analises/gerar_graficos_fo_tempo_vix_48h.py plotar

``extrair`` lê os 960 registros da campanha com as mesmas funções do pacote ``timetable``
usadas na figura do artigo (``ler_registro`` e ``eventos``). Para cada registro, confere
o SHA-256 de identidade, o tipo, o limite de 180 s, a FO em 180 s de ``execucoes.csv`` e a
monotonicidade da incumbente. Grava ``dados/trajetorias_fo_tempo.csv``: uma linha por
melhoria da incumbente factível; execução sem grade factível vira uma linha com
``tempo_s`` e ``fo`` vazios.

``plotar`` usa apenas esse CSV e a tabela do CPLEX com z*; não importa ``timetable``.
Pastas geradas em ``--saida``:

    1_faixa_e_media/            réplica individual dos painéis do artigo
    2_trajetorias_40_sementes/  as 40 trajetórias e a média em vermelho
    3_evolucao_sugestoes/       leque de quantis, ALNS x BRKGA por instância, visão geral
    dados/                      trajetórias e resumo por instante de controle
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import re
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
CAMPANHA = "comparacao_alns_brkga_vix_48h"
SAIDA_PADRAO = RAIZ / "outputs/graficos/trabalho/fo_tempo_vix_48h"
TEX_ZSTAR = RAIZ / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/milp_ufes_consolidado.tex"
LIMITE = 180.0
SEMESTRES = ("20232", "20241", "20251", "20252", "20261", "20262")
CAMPUS = {"ALG": "Alegre", "VIX": "Vitória"}
INSTANCIAS = tuple(f"{c}_{s}" for c in CAMPUS for s in SEMESTRES)
METODOS = ("alns", "brkga")
ROTULO = {"alns": "ALNS", "brkga": "BRKGA"}
N_SEMENTES = 40
CAMPOS = ("metodo", "instancia", "semente", "tempo_s", "fo")
CONTROLES_S = (1, 2, 5, 10, 20, 30, 45, 60, 90, 120, 135, 150, 180)

# Cores: as duas primeiras pastas repetem a figura do artigo; a terceira usa azul (ALNS)
# e laranja (BRKGA), par distinguível por daltônicos.
COR = {
    "faixa": "#b3d9e8", "media_artigo": "#145577", "antes": "#79868d",
    "linha_semente": "#3b6e8f", "media_vermelha": "#d62728", "grade": "#d5d9dc",
}
PALETA = {
    "alns": {"claro": "#dde9f3", "medio": "#aecde4", "forte": "#6ea6cd", "linha": "#0b4f75",
             "alvos": ("#c6dbef", "#6baed6", "#2171b5", "#08306b")},
    "brkga": {"claro": "#fbe7d3", "medio": "#f7c597", "forte": "#ee9a50", "linha": "#a3480a",
              "alvos": ("#fdd0a2", "#fd8d3c", "#d94801", "#7f2704")},
}


# --------------------------------------------------------------------------------------
# 1. Carga: registros da campanha -> CSV de trajetórias
# --------------------------------------------------------------------------------------

def gravar_csv(caminho: Path, linhas: list[tuple], campos: tuple[str, ...] = CAMPOS) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(campos)
        escritor.writerows(linhas)


def extrair(raiz_dados: Path, saida: Path, instancias: list[str]) -> None:
    os.environ["TIMETABLE_REPOSITORIO"] = str(raiz_dados)
    from timetable.experiments.comparacao.analise import eventos
    from timetable.experiments.comparacao.protocolo import identidade
    from timetable.experiments.registros import ler_registro

    tabela = raiz_dados / "outputs/ufes/alns/campanhas" / CAMPANHA / "execucoes.csv"
    with tabela.open(encoding="utf-8-sig", newline="") as f:
        execucoes = list(csv.DictReader(f))
    parciais = saida / "dados" / "parciais"
    for inst in instancias:
        linhas: list[tuple] = []
        contagem: dict[str, int] = defaultdict(int)
        for e in (x for x in execucoes if x["instancia"] == inst):
            metodo = e["metodo"]
            r = ler_registro(raiz_dados / e["registro"])
            if (identidade(r) != e["registro_sha256"] or r["tipo"] != f"execucao_{metodo}"
                    or float(r["contabilidade"]["limite_s"]) != LIMITE):
                raise ValueError(f"Registro divergente de execucoes.csv: {e['registro']}")
            serie = [(float(t), float(fo)) for t, fo, _ in eventos(r) if 0 <= t <= LIMITE]
            esperado = float(e["fo_ate_180s"]) if e["fo_ate_180s"] else None
            if (serie[-1][1] if serie else None) != esperado:
                raise ValueError(f"FO em 180 s divergente de execucoes.csv: {e['registro']}")
            if any(b[0] < a[0] or b[1] > a[1] for a, b in pairwise(serie)):
                raise ValueError(f"Relógio fora de ordem ou FO incumbente crescente: {e['registro']}")
            contagem[metodo] += 1
            if serie:
                linhas += [(metodo, inst, e["semente"], f"{t:.6f}", f"{fo:g}") for t, fo in serie]
            else:
                linhas.append((metodo, inst, e["semente"], "", ""))
        if any(contagem[m] != N_SEMENTES for m in METODOS):
            raise ValueError(f"{inst}: esperadas {N_SEMENTES} execuções por método: {dict(contagem)}")
        gravar_csv(parciais / f"trajetorias_{inst}.csv", linhas)
        print(inst, dict(contagem), len(linhas), "linhas", flush=True)
    if all((parciais / f"trajetorias_{i}.csv").exists() for i in INSTANCIAS):
        todas: list[tuple] = []
        for i in INSTANCIAS:
            with (parciais / f"trajetorias_{i}.csv").open(encoding="utf-8", newline="") as f:
                todas += [tuple(linha[campo] for campo in CAMPOS) for linha in csv.DictReader(f)]
        destino = saida / "dados" / "trajetorias_fo_tempo.csv"
        gravar_csv(destino, todas)
        print(destino, len(todas), "linhas", flush=True)


# --------------------------------------------------------------------------------------
# 2. Tratamento: trajetórias em degrau, matrizes por instante, quantis
# --------------------------------------------------------------------------------------

Trajetorias = dict[tuple[str, str], dict[int, np.ndarray]]


def ler_trajetorias(caminho: Path) -> Trajetorias:
    bruto: dict[tuple[str, str], dict[int, list]] = defaultdict(lambda: defaultdict(list))
    with caminho.open(encoding="utf-8", newline="") as f:
        for linha in csv.DictReader(f):
            serie = bruto[(linha["metodo"], linha["instancia"])][int(linha["semente"])]
            if linha["tempo_s"]:
                serie.append((float(linha["tempo_s"]), float(linha["fo"])))
    dados = {chave: {s: np.asarray(v, dtype=float).reshape(-1, 2) for s, v in sorted(d.items())}
             for chave, d in bruto.items()}
    for inst in INSTANCIAS:
        sementes = [set(dados[(m, inst)]) for m in METODOS]
        if any(len(s) != N_SEMENTES for s in sementes) or sementes[0] != sementes[1]:
            raise ValueError(f"{inst}: sementes ausentes ou não pareadas entre os métodos")
    return dados


def ler_zstar(tex: Path) -> dict[str, float]:
    texto = tex.read_text(encoding="utf-8")
    achados = re.findall(r"^(ALG|VIX)\\_(\d{5})\s*&\s*([\d.]+)\s*&", texto, flags=re.M)
    z = {f"{c}_{s}": float(v.replace(".", "")) for c, s, v in achados}
    if set(z) != set(INSTANCIAS):
        raise ValueError(f"z* incompleto em {tex}: {sorted(z)}")
    return z


def matriz(series: list[np.ndarray], x: np.ndarray) -> np.ndarray:
    """FO incumbente de cada execução em cada instante; +inf antes da primeira grade factível."""
    m = np.full((len(series), len(x)), np.inf)
    for i, s in enumerate(series):
        if len(s):
            idx = np.searchsorted(s[:, 0], x, side="right") - 1
            ok = idx >= 0
            m[i, ok] = s[idx[ok], 1]
    return m


def quantis(m: np.ndarray, qs: tuple[float, ...]) -> list[np.ndarray]:
    """Quantil com interpolação linear entre estatísticas de ordem (tipo 7 de Hyndman e Fan).

    Execução sem grade conta como +inf, isto é, como a pior. O quantil fica indefinido (NaN)
    quando depende de uma execução ainda sem grade.
    """
    ordenada = np.sort(m, axis=0)
    n = ordenada.shape[0]
    saida = []
    for q in qs:
        h = (n - 1) * q
        lo, hi = int(np.floor(h)), int(np.ceil(h))
        g = h - lo
        with np.errstate(invalid="ignore"):
            v = ordenada[lo] if g == 0 else ordenada[lo] + g * (ordenada[hi] - ordenada[lo])
        saida.append(np.where(np.isfinite(v), v, np.nan))
    return saida


def media_completa(m: np.ndarray) -> np.ndarray:
    """Média só nos instantes em que todas as execuções já têm grade factível."""
    completa = np.isfinite(m).all(axis=0)
    media = np.full(m.shape[1], np.nan)
    media[completa] = m[:, completa].mean(axis=0)
    return media


def grade_tempo(series: list[np.ndarray]) -> np.ndarray:
    validas = [s[:, 0] for s in series if len(s)]
    if not validas:
        return np.array([LIMITE])
    return np.unique(np.concatenate([[LIMITE], *validas]))


def br(v: float, casas: int = 1) -> str:
    texto = f"{v:,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def titulo(inst: str) -> str:
    campus, semestre = inst.split("_")
    return f"{CAMPUS[campus]} · {semestre[:4]}/{semestre[4]}"


def resumo_final(series: list[np.ndarray], z: float) -> str:
    finais = np.array([s[-1, 1] for s in series if len(s)])
    if not len(finais):
        return f"Em 180 s: nenhuma das {len(series)} execuções obteve grade factível · z* (CPLEX) = {br(z, 0)}"
    desvio = br(finais.std(ddof=1), 1) if len(finais) > 1 else "n/d"
    return (f"Em 180 s ({len(finais)}/{len(series)} com grade): média {br(finais.mean(), 1)}"
            f" · desvio {desvio} · mediana {br(float(np.median(finais)), 1)}"
            f" · melhor {br(finais.min(), 0)} · pior {br(finais.max(), 0)}"
            f" · z* (CPLEX) = {br(z, 0)} · gap da média {br(100 * (finais.mean() - z) / z, 2)}%")


# --------------------------------------------------------------------------------------
# 3. Figuras
# --------------------------------------------------------------------------------------

def estilo():
    import matplotlib.pyplot as plt
    return plt.rc_context({"pdf.fonttype": 42, "font.size": 10, "axes.spines.top": False,
                           "axes.spines.right": False, "axes.linewidth": 0.6,
                           "axes.titlesize": 11})


def eixo_tempo_linear(ax) -> None:
    from matplotlib.ticker import MultipleLocator
    ax.set_xlim(0, LIMITE)
    ax.xaxis.set_major_locator(MultipleLocator(20))
    ax.xaxis.set_minor_locator(MultipleLocator(5))
    ax.grid(which="major", color=COR["grade"], lw=0.5)
    ax.set_axisbelow(True)
    ax.set_xlabel("Tempo total contabilizado (s)")


def eixo_tempo_log(ax, inicio: float) -> None:
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    ax.set_xscale("log")
    esquerda = min(inicio * 0.92, 0.5) if inicio < 1 else inicio * 0.92
    ax.set_xlim(esquerda, LIMITE * 1.02)
    marcas = [v for v in (0.5, 1, 2, 5, 10, 20, 30, 60, 120, 180) if esquerda <= v <= LIMITE * 1.02]
    ax.xaxis.set_major_locator(FixedLocator(marcas))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: br(v, 1).removesuffix(",0")))
    ax.grid(which="major", color=COR["grade"], lw=0.5)
    ax.set_axisbelow(True)


def eixo_gap_symlog(ax, maximo: float) -> None:
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    ax.set_yscale("symlog", linthresh=1, linscale=0.6)
    topo = max(maximo, 2) * 1.35
    ax.set_ylim(-0.15, topo)
    marcas = [v for v in (0, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000) if v <= topo]
    ax.yaxis.set_major_locator(FixedLocator(marcas))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: br(v, 0)))


def sem_grade(ax, metodo: str) -> None:
    ax.text(0.5, 0.5, f"{ROTULO[metodo]}: nenhuma das 40 execuções obteve grade factível em 180 s",
            transform=ax.transAxes, ha="center", va="center", color="#414a50")
    ax.set_yticks([])


def cabecalho(ax, inst: str, metodo: str, series: list[np.ndarray]) -> None:
    n = sum(1 for s in series if len(s))
    ax.set_title(f"{titulo(inst)}  ({inst})", loc="left", fontweight="bold")
    ax.set_title(f"{ROTULO[metodo]} · n = {n}/{len(series)}", loc="right")


def fig_faixa(series: list[np.ndarray], inst: str, metodo: str, z: float):
    """Réplica de um painel do artigo: faixa mínimo-máximo e média, tempo linear."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator

    fig, ax = plt.subplots(figsize=(10, 5.4))
    cabecalho(ax, inst, metodo, series)
    eixo_tempo_linear(ax)
    ax.set_ylabel("Melhor FO factível")
    validas = [s for s in series if len(s)]
    if not validas:
        sem_grade(ax, metodo)
    else:
        inicio = max(s[0, 0] for s in validas)
        for s in validas:
            antes = s[:, 0] < inicio
            if antes.any():
                ax.step([*s[antes, 0], inicio], [*s[antes, 1], s[antes, 1][-1]], where="post",
                        color=COR["antes"], lw=0.7)
        x = np.unique(np.concatenate([[inicio, LIMITE], *[s[:, 0] for s in validas]]))
        x = x[x >= inicio]
        m = matriz(validas, x)
        ax.fill_between(x, m.min(axis=0), m.max(axis=0), step="post", color=COR["faixa"], lw=0)
        ax.step(x, m.mean(axis=0), where="post", lw=1.7, color=COR["media_artigo"])
        ax.yaxis.set_major_locator(MaxNLocator(nbins=9, integer=True))
    ax.legend(handles=[
        Line2D([], [], color=COR["antes"], lw=0.9, label="Sementes antes da média"),
        Line2D([], [], color=COR["media_artigo"], lw=1.7, label="Média"),
        Patch(facecolor=COR["faixa"], label="Mínimo–máximo"),
    ], ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.13), frameon=False)
    fig.text(0.5, 0.015, resumo_final(series, z), ha="center", fontsize=8.5, color="#414a50")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.2)
    return fig


def fig_trajetorias(series: list[np.ndarray], inst: str, metodo: str, z: float):
    """As 40 trajetórias em degrau e a média em vermelho, tempo linear."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import MaxNLocator

    fig, ax = plt.subplots(figsize=(10, 5.4))
    cabecalho(ax, inst, metodo, series)
    eixo_tempo_linear(ax)
    ax.set_ylabel("Melhor FO factível")
    validas = [s for s in series if len(s)]
    if not validas:
        sem_grade(ax, metodo)
        alcas = []
    else:
        for s in validas:
            ax.step(np.r_[s[:, 0], LIMITE], np.r_[s[:, 1], s[-1, 1]], where="post",
                    color=COR["linha_semente"], alpha=0.35, lw=0.9)
        inicio = max(s[0, 0] for s in validas)
        x = np.unique(np.concatenate([[inicio, LIMITE], *[s[:, 0] for s in validas]]))
        x = x[x >= inicio]
        ax.step(x, matriz(validas, x).mean(axis=0), where="post", color=COR["media_vermelha"],
                lw=2.4, zorder=5)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=9, integer=True))
        alcas = [
            Line2D([], [], color=COR["linha_semente"], alpha=0.6, lw=1.2,
                   label=f"Execuções individuais ({len(validas)} sementes)"),
            Line2D([], [], color=COR["media_vermelha"], lw=2.4,
                   label=f"Média (a partir de {br(inicio, 1)} s, quando todas têm grade)"),
        ]
    if alcas:
        ax.legend(handles=alcas, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.13),
                  frameon=False)
    fig.text(0.5, 0.015, resumo_final(series, z), ha="center", fontsize=8.5, color="#414a50")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.2)
    return fig


def fig_leque(series: list[np.ndarray], inst: str, metodo: str, z: float):
    """Leque de quantis em tempo logarítmico, com média, z* e eixo secundário de gap."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator

    p = PALETA[metodo]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    cabecalho(ax, inst, metodo, series)
    validas = [s for s in series if len(s)]
    if not validas:
        sem_grade(ax, metodo)
        ax.set_xticks([])
        fig.subplots_adjust(left=0.08, right=0.9, top=0.92, bottom=0.22)
        return fig
    x = grade_tempo(series)
    m = matriz(series, x)
    q0, q10, q25, q50, q75, q90, q100 = quantis(m, (0, .1, .25, .5, .75, .9, 1))
    ax.fill_between(x, q0, q100, step="post", color=p["claro"], lw=0)
    ax.fill_between(x, q10, q90, step="post", color=p["medio"], lw=0)
    ax.fill_between(x, q25, q75, step="post", color=p["forte"], lw=0)
    ax.step(x, q50, where="post", color=p["linha"], lw=2)
    ax.step(x, media_completa(m), where="post", color=COR["media_vermelha"], lw=1.2, ls="--")
    ax.axhline(z, color="black", lw=1, ls=":")
    eixo_tempo_log(ax, min(s[0, 0] for s in validas))
    ax.set_xlabel("Tempo total contabilizado (s), escala logarítmica")
    ax.set_ylabel("Melhor FO factível")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=9, integer=True))
    sec = ax.secondary_yaxis("right", functions=(lambda f: 100 * (f - z) / z,
                                                 lambda g: z * (1 + g / 100)))
    sec.set_ylabel("Gap para z* (%)")
    ax.legend(handles=[
        Patch(facecolor=p["claro"], label="Mínimo–máximo"),
        Patch(facecolor=p["medio"], label="P10–P90"),
        Patch(facecolor=p["forte"], label="P25–P75"),
        Line2D([], [], color=p["linha"], lw=2, label="Mediana"),
        Line2D([], [], color=COR["media_vermelha"], lw=1.2, ls="--", label="Média"),
        Line2D([], [], color="black", lw=1, ls=":", label=f"z* (CPLEX) = {br(z, 0)}"),
    ], ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, fontsize=9)
    fig.text(0.5, 0.015, resumo_final(series, z), ha="center", fontsize=8.5, color="#414a50")
    fig.subplots_adjust(left=0.08, right=0.9, top=0.92, bottom=0.22)
    return fig


def desenhar_gap(ax, dados: Trajetorias, inst: str, z: float, x: np.ndarray,
                 melhor: bool = True) -> float:
    """Mediana e P25-P75 do gap dos dois métodos no mesmo eixo; devolve o maior valor desenhado."""
    maximo = 0.0
    for metodo in METODOS:
        p = PALETA[metodo]
        series = list(dados[(metodo, inst)].values())
        g = 100 * (matriz(series, x) - z) / z
        q0, q25, q50, q75 = quantis(g, (0, .25, .5, .75))
        ax.fill_between(x, q25, q75, step="post", color=p["medio"], alpha=0.75, lw=0)
        ax.step(x, q50, where="post", color=p["linha"], lw=1.8)
        if melhor:
            ax.step(x, q0, where="post", color=p["linha"], lw=0.8, ls=":")
        if np.isfinite(q75).any():
            maximo = max(maximo, float(np.nanmax(q75)))
    ax.axhline(0, color="black", lw=0.8)
    return maximo


def fig_comparacao(dados: Trajetorias, inst: str, z: float):
    """Painel por instância: gap dos dois métodos, tempo até o alvo e pares por semente."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    todas = [s for m in METODOS for s in dados[(m, inst)].values()]
    x = grade_tempo(todas)
    inicio = min((s[0, 0] for s in todas if len(s)), default=0.5)
    fig = plt.figure(figsize=(10.5, 12.5))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.3, 1, 0.75], hspace=0.62, wspace=0.1)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = [fig.add_subplot(gs[1, 0]), None]
    ax2[1] = fig.add_subplot(gs[1, 1], sharey=ax2[0])
    ax3 = fig.add_subplot(gs[2, :])

    # (a) gap
    maximo = desenhar_gap(ax1, dados, inst, z, x)
    eixo_tempo_log(ax1, inicio)
    eixo_gap_symlog(ax1, maximo)
    ax1.set_ylabel("Gap para z* (%)")
    ax1.set_title(f"{titulo(inst)}  ({inst}), z* (CPLEX) = {br(z, 0)}", loc="left",
                  fontweight="bold")
    ax1.set_title("(a) gap das 40 execuções", loc="right", fontsize=10)
    ax1.legend(handles=[
        Line2D([], [], color=PALETA["alns"]["linha"], lw=1.8, label="ALNS mediana"),
        Patch(facecolor=PALETA["alns"]["medio"], label="ALNS P25–P75"),
        Line2D([], [], color=PALETA["alns"]["linha"], lw=0.8, ls=":", label="ALNS melhor"),
        Line2D([], [], color=PALETA["brkga"]["linha"], lw=1.8, label="BRKGA mediana"),
        Patch(facecolor=PALETA["brkga"]["medio"], label="BRKGA P25–P75"),
        Line2D([], [], color=PALETA["brkga"]["linha"], lw=0.8, ls=":", label="BRKGA melhor"),
    ], ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.09), fontsize=8.5, frameon=False,
       columnspacing=1.2, handlelength=1.8)

    # (b) fração das execuções que já atingiram cada alvo
    alvos = (("grade factível", None), ("gap ≤ 10%", 10.0), ("gap ≤ 5%", 5.0), ("ótimo z*", 0.0))
    for ax, metodo in zip(ax2, METODOS, strict=True):
        series = list(dados[(metodo, inst)].values())
        m = matriz(series, x)
        for (nome, limiar), cor in zip(alvos, PALETA[metodo]["alvos"], strict=True):
            atingiu = np.isfinite(m) if limiar is None else m <= z * (1 + limiar / 100) + 1e-9
            ax.step(x, 100 * atingiu.mean(axis=0), where="post", color=cor, lw=1.8, label=nome)
        eixo_tempo_log(ax, inicio)
        ax.set_ylim(-3, 103)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_title(f"(b) {ROTULO[metodo]}: execuções que já atingiram o alvo", loc="left",
                     fontsize=10)
        ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=8.5,
                  frameon=False, columnspacing=0.9, handlelength=1.4)
    ax2[0].set_ylabel("% das 40 execuções")
    plt.setp(ax2[1].get_yticklabels(), visible=False)

    # (c) pares de mesma semente
    sementes = sorted(dados[("alns", inst)])
    fa = matriz([dados[("alns", inst)][s] for s in sementes], x)
    fb = matriz([dados[("brkga", inst)][s] for s in sementes], x)
    nenhum = ~np.isfinite(fa) & ~np.isfinite(fb)
    alns_melhor = (fa < fb) & ~nenhum
    empate = (fa == fb) & ~nenhum
    brkga_melhor = (fb < fa) & ~nenhum
    camadas = [(alns_melhor, PALETA["alns"]["linha"], "ALNS melhor"),
               (empate, "#9e9e9e", "Empate"),
               (brkga_melhor, PALETA["brkga"]["forte"], "BRKGA melhor"),
               (nenhum, "#eeeeee", "Nenhum com grade")]
    base = np.zeros(len(x))
    for mascara, cor, nome in camadas:
        topo = base + 100 * mascara.mean(axis=0)
        ax3.fill_between(x, base, topo, step="post", color=cor, lw=0, label=nome)
        base = topo
    eixo_tempo_log(ax3, inicio)
    ax3.set_ylim(0, 100)
    ax3.set_yticks([0, 25, 50, 75, 100])
    ax3.set_ylabel("% dos 40 pares")
    ax3.set_xlabel("Tempo total contabilizado (s), escala logarítmica")
    ax3.set_title("(c) pares de mesma semente: quem tem a menor FO em cada instante", loc="left",
                  fontsize=10)
    ax3.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.36), frameon=False,
               fontsize=9)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.95, bottom=0.1)
    return fig


def fig_grade_gap(dados: Trajetorias, z: dict[str, float]):
    """Visão geral 6 x 2 no formato do artigo: os dois métodos no mesmo painel, em gap."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    with plt.rc_context({"font.size": 8, "axes.titlesize": 8.5}):
        fig, eixos = plt.subplots(6, 2, figsize=(7.5, 10.5), sharex=True)
        todas = [s for v in dados.values() for s in v.values() if len(s)]
        inicio = min(s[0, 0] for s in todas)
        for linha, semestre in enumerate(SEMESTRES):
            for coluna, campus in enumerate(CAMPUS):
                inst = f"{campus}_{semestre}"
                ax = eixos[linha, coluna]
                series = [s for m in METODOS for s in dados[(m, inst)].values()]
                x = grade_tempo(series)
                maximo = desenhar_gap(ax, dados, inst, z[inst], x, melhor=False)
                eixo_tempo_log(ax, inicio)
                eixo_gap_symlog(ax, maximo)
                ax.set_title(titulo(inst), loc="left", fontweight="bold")
                ax.set_title(f"z* = {br(z[inst], 0)}", loc="right", fontsize=7.5)
                ax.tick_params(labelsize=7, length=2, pad=2)
                n_b = sum(1 for s in dados[("brkga", inst)].values() if len(s))
                if n_b == 0:
                    ax.text(0.98, 0.9, "BRKGA: 0/40 com grade", transform=ax.transAxes,
                            ha="right", va="top", fontsize=7, color=PALETA["brkga"]["linha"])
        fig.supylabel("Gap para z* (%), mediana e P25–P75 das 40 execuções", fontsize=8.5)
        fig.supxlabel("Tempo total contabilizado (s), escala logarítmica", fontsize=8.5, y=0.045)
        fig.legend(handles=[
            Line2D([], [], color=PALETA["alns"]["linha"], lw=1.6, label="ALNS mediana"),
            Patch(facecolor=PALETA["alns"]["medio"], label="ALNS P25–P75"),
            Line2D([], [], color=PALETA["brkga"]["linha"], lw=1.6, label="BRKGA mediana"),
            Patch(facecolor=PALETA["brkga"]["medio"], label="BRKGA P25–P75"),
        ], ncol=4, loc="lower center", frameon=False, fontsize=8)
        fig.subplots_adjust(left=0.1, right=0.98, top=0.97, bottom=0.09, hspace=0.55, wspace=0.22)
    return fig


def fig_mapa_calor(dados: Trajetorias, z: dict[str, float]):
    """Mapa de calor do gap mediano: instância x tempo, um painel por método."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import SymLogNorm
    from matplotlib.ticker import FuncFormatter

    todas = [s for v in dados.values() for s in v.values() if len(s)]
    inicio = min(s[0, 0] for s in todas)
    bordas = np.geomspace(inicio, LIMITE, 91)
    pontos = bordas[:-1]  # valor da incumbente no início de cada célula
    valores = {}
    for metodo in METODOS:
        linhas = []
        for inst in INSTANCIAS:
            g = 100 * (matriz(list(dados[(metodo, inst)].values()), pontos) - z[inst]) / z[inst]
            linhas.append(quantis(g, (0.5,))[0])
        valores[metodo] = np.vstack(linhas)
    vmax = max(float(np.nanmax(v)) for v in valores.values())
    norma = SymLogNorm(linthresh=1, linscale=0.6, vmin=0, vmax=vmax)
    cmap = plt.get_cmap("magma_r").copy()
    cmap.set_bad("#d9d9d9")
    fig, eixos = plt.subplots(1, 2, figsize=(12, 5.4), sharey=True)
    fig.subplots_adjust(left=0.08, bottom=0.2, top=0.9, right=0.86, wspace=0.08)
    for ax, metodo in zip(eixos, METODOS, strict=True):
        malha = ax.pcolormesh(bordas, np.arange(len(INSTANCIAS) + 1), np.ma.masked_invalid(valores[metodo]),
                              cmap=cmap, norm=norma, shading="flat")
        eixo_tempo_log(ax, inicio)
        ax.grid(False)
        ax.set_xlim(inicio, LIMITE)
        ax.set_title(f"{ROTULO[metodo]}: gap mediano das 40 execuções", loc="left", fontweight="bold")
        ax.set_xlabel("Tempo total contabilizado (s), escala logarítmica")
        ax.axhline(6, color="white", lw=2)
    eixos[0].set_yticks(np.arange(len(INSTANCIAS)) + 0.5, INSTANCIAS)
    eixos[0].invert_yaxis()
    barra = fig.colorbar(malha, cax=fig.add_axes([0.88, 0.2, 0.015, 0.7]),
                         ticks=[v for v in (0, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000) if v <= vmax])
    barra.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: br(v, 0)))
    barra.set_label("Gap para z* (%), escala simétrica logarítmica")
    fig.text(0.08, 0.025, "Cinza: mediana indefinida (metade ou mais das execuções ainda sem grade"
             " factível). A linha branca separa Alegre de Vitória.", fontsize=8.5, color="#414a50")
    return fig


def resumo_controles(dados: Trajetorias, z: dict[str, float]) -> list[tuple]:
    linhas = []
    x = np.asarray(CONTROLES_S, dtype=float)
    for metodo in METODOS:
        for inst in INSTANCIAS:
            m = matriz(list(dados[(metodo, inst)].values()), x)
            for j, t in enumerate(CONTROLES_S):
                v = m[:, j][np.isfinite(m[:, j])]
                n = len(v)
                media = v.mean() if n else np.nan
                linhas.append((
                    metodo, inst, t, n, m.shape[0], f"{media:.4f}" if n else "",
                    f"{v.std(ddof=1):.4f}" if n > 1 else "", f"{np.median(v):g}" if n else "",
                    f"{v.min():g}" if n else "", f"{v.max():g}" if n else "", f"{z[inst]:g}",
                    f"{100 * (media - z[inst]) / z[inst]:.4f}" if n else "",
                    f"{100 * (np.median(v) - z[inst]) / z[inst]:.4f}" if n else "",
                ))
    return linhas


def salvar(fig, destino_png: Path, pdf=None, dpi: int = 200) -> None:
    import matplotlib.pyplot as plt
    destino_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino_png, dpi=dpi, metadata={"Software": None})
    if pdf is not None:
        pdf.savefig(fig)
    plt.close(fig)


def plotar(trajetorias: Path, tex_zstar: Path, saida: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.backends.backend_pdf import PdfPages

    dados = ler_trajetorias(trajetorias)
    z = ler_zstar(tex_zstar)
    p1 = saida / "1_faixa_e_media"
    p2 = saida / "2_trajetorias_40_sementes"
    p3 = saida / "3_evolucao_sugestoes"
    for pasta in (p1, p2):
        pasta.mkdir(parents=True, exist_ok=True)
    with estilo():
        with PdfPages(p1 / "todas_as_figuras.pdf") as pdf1, PdfPages(p2 / "todas_as_figuras.pdf") as pdf2:
            for metodo in METODOS:
                for inst in INSTANCIAS:
                    series = list(dados[(metodo, inst)].values())
                    salvar(fig_faixa(series, inst, metodo, z[inst]), p1 / f"{metodo}_{inst}.png", pdf1)
                    salvar(fig_trajetorias(series, inst, metodo, z[inst]), p2 / f"{metodo}_{inst}.png", pdf2)
        pa = p3 / "a_leque_quantis_tempo_log"
        pb = p3 / "b_alns_x_brkga_por_instancia"
        pc = p3 / "c_visao_geral"
        for pasta in (pa, pb, pc):
            pasta.mkdir(parents=True, exist_ok=True)
        with PdfPages(pa / "todas_as_figuras.pdf") as pdf:
            for metodo in METODOS:
                for inst in INSTANCIAS:
                    series = list(dados[(metodo, inst)].values())
                    salvar(fig_leque(series, inst, metodo, z[inst]), pa / f"{metodo}_{inst}.png", pdf)
        with PdfPages(pb / "todas_as_figuras.pdf") as pdf:
            for inst in INSTANCIAS:
                salvar(fig_comparacao(dados, inst, z[inst]), pb / f"comparacao_{inst}.png", pdf)
        fig = fig_grade_gap(dados, z)
        fig.savefig(pc / "gap_mediano_12_instancias.pdf")
        salvar(fig, pc / "gap_mediano_12_instancias.png", dpi=250)
        fig = fig_mapa_calor(dados, z)
        fig.savefig(pc / "mapa_calor_gap_mediano.pdf")
        salvar(fig, pc / "mapa_calor_gap_mediano.png")
    gravar_csv(saida / "dados" / "resumo_por_instante.csv", resumo_controles(dados, z), (
        "metodo", "instancia", "tempo_s", "n_com_grade", "n_execucoes", "media", "desvio",
        "mediana", "melhor", "pior", "z_estrela", "gap_media_pct", "gap_mediana_pct"))
    print("Figuras em", saida)


def sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="etapa", required=True)
    pe = sub.add_parser("extrair", help="Registros da campanha -> dados/trajetorias_fo_tempo.csv")
    pe.add_argument("--raiz-dados", type=Path, default=RAIZ)
    pe.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    pe.add_argument("--instancias", nargs="+", choices=INSTANCIAS, default=list(INSTANCIAS))
    pp = sub.add_parser("plotar", help="CSV de trajetórias -> pastas de figuras")
    pp.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    pp.add_argument("--trajetorias", type=Path, default=None)
    pp.add_argument("--tex-zstar", type=Path, default=TEX_ZSTAR)
    args = parser.parse_args()
    if args.etapa == "extrair":
        extrair(args.raiz_dados.resolve(), args.saida.resolve(), args.instancias)
    else:
        csv_traj = args.trajetorias or args.saida / "dados" / "trajetorias_fo_tempo.csv"
        print("trajetorias_fo_tempo.csv sha256:", sha256(csv_traj))
        plotar(csv_traj, args.tex_zstar, args.saida)
