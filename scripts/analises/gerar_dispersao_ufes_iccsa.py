"""Gera a figura de dispersão da campanha histórica de 48 h para o artigo ICCSA.

Executar na raiz: python scripts/analises/gerar_dispersao_ufes_iccsa.py [--idioma en]
Requer os CSVs locais das campanhas de meta-heurísticas e de referência MILP.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path
from statistics import quantiles

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from gerar_graficos_fo_tempo_vix_48h import CAMPANHA, INSTANCIAS, METODOS, RAIZ

UFES = RAIZ / "outputs/ufes"
EXECUCOES = UFES / "alns/campanhas" / CAMPANHA / "execucoes.csv"
CERTIFICADOS = UFES / "milp/campanhas/referencia_milp_ufes_3600s/analise/execucoes.csv"
SAIDA = RAIZ / "Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/figuras/dispersao_ufes_48h.pdf"


def ler_csv(caminho: Path, sha256: str) -> list[dict[str, str]]:
    if hashlib.sha256(caminho.read_bytes()).hexdigest() != sha256:
        raise ValueError(f"SHA-256 divergente para {caminho}")
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def carregar_excessos() -> dict[tuple[str, str], list[float]]:
    certificados = ler_csv(
        CERTIFICADOS, "a1d73f171fe3843a962805dcf6839737b831cac6fdffa9309b9f25da35466c04"
    )
    otimos = {
        linha["instancia"]: float(linha["fo"])
        for linha in certificados
        if linha["solver"] == "cplex" and linha["otimo_comprovado"] == "True"
    }
    execucoes = ler_csv(
        EXECUCOES, "8e2ca6f2b25f7229576f76defde00f072ad7319569bedf55b1d565a949324023"
    )
    excessos = {(instancia, metodo): [] for instancia in INSTANCIAS for metodo in METODOS}
    for linha in execucoes:
        if linha["fo_ate_180s"]:
            instancia = linha["instancia"]
            excesso = float(linha["fo_ate_180s"]) - otimos[instancia]
            excessos[instancia, linha["metodo"]].append(excesso)
    return excessos


def gerar(idioma: str = "pt") -> None:
    rotulo, titulo = {
        "pt": ("Excesso sobre o ótimo (pontos de FO)", "Dispersão da FO na UFES a 180 s"),
        "en": ("Cost above the optimum (points)", "UFES timetable costs at 180 s"),
    }[idioma]
    saida = SAIDA if idioma == "pt" else SAIDA.with_stem(f"{SAIDA.stem}_{idioma}")
    excessos = carregar_excessos()
    plt.rcParams.update({"font.size": 8.5, "pdf.fonttype": 42})
    fig, eixo = plt.subplots(figsize=(122 / 25.4, 89 / 25.4))
    fig.subplots_adjust(left=0.19, right=0.965, bottom=0.14, top=0.91)
    marcadores = {"alns": ("o", "0.12"), "brkga": ("s", "white")}
    legenda = []
    for metodo, (marca, fundo) in marcadores.items():
        legenda.append(Line2D([], [], color="0.12", marker=marca, markerfacecolor=fundo,
                              markersize=4, linewidth=1.3, label=metodo.upper()))
        for posicao, instancia in enumerate(INSTANCIAS):
            valores = excessos[instancia, metodo]
            if not valores:
                eixo.text(15, posicao, "BRKGA  0/40", va="center", color="0.22", fontsize=8)
                continue
            q1, mediana, q3 = quantiles(valores, n=4, method="inclusive")
            eixo.hlines(posicao, q1**0.5, q3**0.5, color="0.12", linewidth=1.3)
            eixo.vlines([q1**0.5, q3**0.5], posicao - 0.13, posicao + 0.13,
                        color="0.12", linewidth=0.9)
            eixo.plot(mediana**0.5, posicao, marker=marca, markerfacecolor=fundo,
                      markeredgecolor="0.12", markersize=3.8)
    marcas = [0, 25, 100, 225, 400, 900, 1600]
    eixo.set_xticks([x**0.5 for x in marcas], labels=[str(x) for x in marcas])
    eixo.set_yticks(range(len(INSTANCIAS)), labels=INSTANCIAS)
    eixo.set_xlim(-0.5, 40.55)
    eixo.set_ylim(len(INSTANCIAS) - 0.45, -0.5)
    eixo.set_xlabel(rotulo, labelpad=3)
    eixo.grid(axis="x", color="0.87", linewidth=0.5)
    eixo.set_axisbelow(True)
    eixo.axhline(5.5, color="0.68", linewidth=0.55)
    eixo.spines[["left", "top", "right"]].set_visible(False)
    eixo.spines["bottom"].set_color("0.45")
    eixo.tick_params(axis="y", length=0, pad=3)
    eixo.tick_params(axis="x", length=3, color="0.45", pad=2)
    eixo.legend(handles=legenda, loc="lower center", bbox_to_anchor=(0.49, 1.00),
                ncols=2, frameon=False, borderpad=0, handlelength=1.5)
    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(saida, metadata={"Title": titulo, "CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idioma", choices=("pt", "en"), default="pt")
    gerar(parser.parse_args().idioma)
