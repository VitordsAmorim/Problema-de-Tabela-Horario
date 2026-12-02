"""Gera as figuras temporais do ALNS e do BRKGA de uma chave a partir dos registros UFES."""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

RAIZ = Path(__file__).resolve().parents[2]
ARTIGO = RAIZ / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX"
SEMESTRES = ("20232", "20241", "20251", "20252", "20261", "20262")
CAMPUS = {"ALG": "Alegre", "VIX": "Vitória"}
Serie = list[tuple[float, float]]
RECORTES = {"alns": "ufes_r02_20_sementes_180s.json", "brkga": "brkga_r02_5_sementes_180s.json"}


def carregar(metodo: str, raiz_dados: Path) -> tuple[dict[str, list[Serie]], int]:
    from timetable.experiments.comparacao.analise import eventos
    from timetable.experiments.comparacao.protocolo import identidade
    from timetable.experiments.registros import ler_registro

    recorte = json.loads((ARTIGO / "tabelas" / RECORTES[metodo]).read_bytes())
    campanha = raiz_dados / recorte["campanha"]
    chave_seed = f"seed_{metodo}"
    limite = recorte["tempo_total_s"]
    por_semente: dict[str, dict[int, Serie]] = {g["instancia"]: {} for g in recorte["grupos"]}
    for item in recorte["registros"]:
        r = ler_registro(campanha / item["registro"])
        nome = Path(r["instancia"]).stem
        seed = item[chave_seed]
        if (identidade(r) != item["registro_sha256"] or r["tipo"] != f"execucao_{metodo}"
                or r["contabilidade"]["limite_s"] != limite or seed in por_semente[nome]):
            raise ValueError(f"Registro divergente do recorte: {item['id']}")
        serie = [(t, fo) for t, fo, _ in eventos(r) if 0 <= t <= limite]
        if (serie[-1][1] if serie else None) != item["fo"]:
            raise ValueError(f"FO final divergente do recorte: {item['id']}")
        por_semente[nome][seed] = serie
    for g in recorte["grupos"]:
        sementes = por_semente[g["instancia"]]
        finais = [s[-1][1] for s in sementes.values() if s]
        if set(sementes) != set(recorte["sementes"]) or len(finais) != g["factiveis"]:
            raise ValueError(f"Contagem divergente do recorte: {g['instancia']}")
        medidas = {
            "melhor": min(finais, default=None), "pior": max(finais, default=None),
            "media": statistics.mean(finais) if finais else None,
            "desvio": statistics.stdev(finais) if len(finais) > 1 else None,
        }
        for nome, valor in medidas.items():
            if valor != g[nome] and (valor is None or g[nome] is None
                                     or not math.isclose(valor, g[nome])):
                raise ValueError(f"{nome} divergente do recorte: {g['instancia']}")
    return {nome: list(sementes.values()) for nome, sementes in por_semente.items()}, limite


def desenhar_painel(eixo: Axes, series: list[Serie], limite: int) -> None:
    """Cada incumbente permanece disponível até uma melhoria ou o limite contabilizado."""
    validas = [np.asarray(serie, dtype=float) for serie in series if serie]
    eixo.set_title(f"n = {len(validas)}/{len(series)}", loc="right", fontsize=7.2)
    if not validas:
        eixo.text(0.5, 0.5, "Sem grade factível", transform=eixo.transAxes,
                  ha="center", va="center", fontsize=8, color="#414a50")
        eixo.set_yticks([])
        return
    inicio_comum = max(s[0, 0] for s in validas)
    for s in validas:
        tempos, fos = s.T
        if (not np.isfinite(s).all() or np.any(np.diff(tempos) < 0)
                or np.any(np.diff(fos) > 0) or tempos[0] < 0 or tempos[-1] > limite):
            raise ValueError("Trajetória incompatível com o relógio ou com a FO incumbente.")
        anteriores = tempos < inicio_comum
        if np.any(anteriores):
            eixo.step([*tempos[anteriores], inicio_comum], [*fos[anteriores], fos[anteriores][-1]],
                      where="post", color="#79868d", lw=0.55)
    # A união dos instantes preserva mudanças breves e dispensa interpolação entre soluções.
    x = np.unique(np.concatenate([[inicio_comum, limite], *[s[:, 0] for s in validas]]))
    x = x[x >= inicio_comum]
    valores = np.array([s[np.searchsorted(s[:, 0], x, side="right") - 1, 1] for s in validas])
    eixo.fill_between(x, valores.min(axis=0), valores.max(axis=0), step="post", color="#b3d9e8")
    eixo.step(x, valores.mean(axis=0), where="post", lw=1.15, color="#145577")
    eixo.yaxis.set_major_locator(MaxNLocator(nbins=3, integer=True, min_n_ticks=2))


def desenhar_curvas(curvas: dict[str, list[Serie]], tempo_total: int, destino: Path) -> None:
    instancias = {f"{campus}_{semestre}" for campus in CAMPUS for semestre in SEMESTRES}
    if set(curvas) != instancias:
        raise ValueError("A figura requer as doze instâncias UFES das tabelas do artigo.")
    with plt.rc_context({"pdf.fonttype": 42, "font.size": 8, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.linewidth": 0.55}):
        figura, eixos = plt.subplots(6, 2, sharex=True, figsize=(6.35, 6.6))
        for linha, semestre in enumerate(SEMESTRES):
            for coluna, (campus, nome) in enumerate(CAMPUS.items()):
                eixo = eixos[linha, coluna]
                eixo.set_title(f"{nome} · {semestre[:4]}/{semestre[4]}", loc="left",
                               fontsize=8.5, fontweight="bold")
                eixo.set_xlim(0, tempo_total)
                eixo.set_xticks(np.linspace(0, tempo_total, 4))
                eixo.tick_params(labelsize=7.2, length=2, width=0.5, pad=2)
                eixo.grid(axis="y", color="#cdd1d4", linewidth=0.45)
                eixo.set_axisbelow(True)
                desenhar_painel(eixo, curvas[f"{campus}_{semestre}"], tempo_total)
        figura.subplots_adjust(left=0.107, right=0.977, bottom=0.11, top=0.967,
                               hspace=0.63, wspace=0.31)
        figura.supylabel("Melhor FO factível", x=0.004, fontsize=8.5)
        figura.supxlabel("Tempo total contabilizado (s)", y=0.053, fontsize=8.5)
        figura.legend(handles=[
            Line2D([], [], color="#79868d", lw=0.8, label="Sementes antes da média"),
            Line2D([], [], color="#145577", lw=1.25, label="Média"),
            Patch(facecolor="#b3d9e8", label="Mínimo–máximo"),
        ], ncol=3, loc="lower center", frameon=False, fontsize=7.7)
        figura.savefig(destino, metadata={"CreationDate": None})
        plt.close(figura)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metodo", choices=RECORTES)
    parser.add_argument("--raiz-dados", type=Path, default=RAIZ,
                        help="Diretório que contém outputs/ com a coleta preservada.")
    args = parser.parse_args()
    raiz_dados = args.raiz_dados.resolve()
    # O catálogo resolve os identificadores lógicos pela raiz vigente na sua importação.
    os.environ["TIMETABLE_REPOSITORIO"] = str(raiz_dados)
    curvas, orcamento = carregar(args.metodo, raiz_dados)
    n_sementes = len(next(iter(curvas.values())))
    saida = ARTIGO / f"figuras/resultados/fo_tempo_{args.metodo}_r02_{n_sementes}_sementes.pdf"
    desenhar_curvas(curvas, orcamento, saida)
    print(saida)
