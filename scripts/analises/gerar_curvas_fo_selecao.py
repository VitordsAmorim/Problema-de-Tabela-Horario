"""Deriva curvas de FO por tempo da seleção UFES, sem executar buscas."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

CONFIGS = ("r03_c374", "referencia", "r02_c393")
INSTANCIAS = ("ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241")
CORES = {"r03_c374": "#125c91", "referencia": "#b85d19", "r02_c393": "#26836c"}
ROTULOS = {
    "r03_c374": "Média r03_c374",
    "referencia": "Média referência",
    "r02_c393": "Média r02_c393",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def carregar(raiz: Path):
    sys.path.insert(0, str(raiz))
    from timetable.experiments.registros import ler_registro, listar_registros

    pasta = raiz / "outputs/ufes/alns/irace/selecao_irace_10000_bloco01"
    resumo = json.loads((pasta / "resumo.json").read_bytes())
    assert resumo["completo"] and resumo["validas"] == 960
    grupos = defaultdict(list)
    for path in listar_registros(pasta / "outputs/execucoes"):
        nome = path.stem.split("_seed")[0]
        if nome not in CONFIGS:
            continue
        r = ler_registro(path)
        instancia = Path(r["instancia"]).stem
        h = r["alns"]["historico_fo"]
        assert h[0]["tipo"] == "inicial" and h[-1]["tipo"] == "final"
        assert all(e["hard_ok"] and e["nao_alocadas"] == 0 for e in h)
        tempos = np.array([e["tempo_s"] for e in h], dtype=float)
        fos = np.array([e["objetivo"] for e in h], dtype=float)
        assert np.isfinite(tempos).all() and np.isfinite(fos).all()
        assert tempos[0] == 0 and np.all(np.diff(tempos) >= 0)
        assert np.all(np.diff(fos) <= 0)
        assert fos[-1] == r["depois"]["avaliacao"]["objetivo"]
        assert r["orcamento"]["iteracoes_executadas"] == 740
        assert r["orcamento"]["orcamento_completo"]
        grupos[(instancia, nome)].append({
            "seed": r["seed_alns"], "t": tempos, "fo": fos,
            "tempo_final": float(tempos[-1]), "fo_final": float(fos[-1]),
        })
    for instancia in INSTANCIAS:
        for nome in CONFIGS:
            rs = grupos[(instancia, nome)]
            assert len(rs) == 15
            assert {r["seed"] for r in rs} == set(range(20261001, 20261016))
            g = next(g for g in resumo["grupos"]
                     if Path(g["instancia"]).stem == instancia and g["config"] == nome)
            assert math.isclose(statistics.mean(r["fo_final"] for r in rs), g["fo"]["media"])
    return pasta, grupos


def curva_media(rs: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    limite = min(r["tempo_final"] for r in rs)
    pontos = np.unique(np.concatenate([
        np.array([0, limite]),
        *[r["t"][r["t"] <= limite] for r in rs],
    ]))
    valores = np.array([
        r["fo"][np.searchsorted(r["t"], pontos, side="right") - 1] for r in rs
    ])
    assert valores.shape == (15, len(pontos))
    media = valores.mean(axis=0)
    assert np.all(np.diff(media) <= 1e-9)
    assert pontos[-1] <= min(r["tempo_final"] for r in rs)
    return pontos, media


def painel(ax, instancia: str, grupos, medias, detalhe: bool):
    for r in grupos[(instancia, "r03_c374")]:
        ax.step(r["t"], r["fo"], where="post", color="#929aa3", alpha=0.32, lw=0.65)
    for nome in CONFIGS:
        x, y = medias[(instancia, nome)]
        ax.step(x, y, where="post", color=CORES[nome],
                lw=2.8 if nome == "r03_c374" else 1.8,
                linestyle="-" if nome == "r03_c374" else ("--" if nome == "referencia" else ":"))
        ax.plot(x[-1], y[-1], marker="o", markersize=3.5, color=CORES[nome])
    if detalhe:
        valores = []
        for nome in CONFIGS:
            x, y = medias[(instancia, nome)]
            indices = np.searchsorted(x, 10, side="right") - 1
            valores.extend(y[indices:].tolist())
        inferior, superior = min(valores), max(valores)
        margem = max(2, (superior - inferior) * 0.12)
        ax.set_ylim(inferior - margem, superior + margem)
        ax.set_xlim(10, max(r["tempo_final"] for r in grupos[(instancia, "r03_c374")]))
    else:
        ax.set_xlim(0, max(r["tempo_final"] for r in grupos[(instancia, "r03_c374")]))
    ax.set_title(instancia.replace("_", " "), fontsize=13, fontweight="bold")
    ax.set_xlabel("Tempo de busca ALNS (s)")
    ax.set_ylabel("Melhor FO factível")
    ax.grid(alpha=0.18)


def main():
    """Deriva curvas temporais da seleção preservada sem executar ALNS."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    raiz = args.raiz.resolve()
    pasta, grupos = carregar(raiz)
    destino = raiz / "artigo_dissertacao/Artigo_SBPO2026_LaTeX/figuras/resultados/fo_tempo_ufes"
    destino.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
        "pdf.fonttype": 42,
    })
    medias = {k: curva_media(v) for k, v in grupos.items()}
    legendas = [Line2D([0], [0], color=CORES[n], lw=2.8 if n == CONFIGS[0] else 1.8,
                       linestyle="-" if n == CONFIGS[0] else ("--" if n == "referencia" else ":"),
                       label=ROTULOS[n]) for n in CONFIGS]
    legendas.append(Line2D([0], [0], color="#929aa3", lw=0.8,
                          label="15 execuções r03_c374"))
    arquivos = []
    for detalhe in (False, True):
        nome = "curvas_media_detalhe" if detalhe else "curvas_media"
        fig, axes = plt.subplots(2, 2, figsize=(8.8, 6.8))
        for ax, instancia in zip(axes.flat, INSTANCIAS, strict=True):
            painel(ax, instancia, grupos, medias, detalhe)
        fig.subplots_adjust(left=0.095, right=0.985, bottom=0.10, top=0.90,
                            hspace=0.42, wspace=0.30)
        fig.legend(handles=legendas, loc="upper center", ncol=2, frameon=False,
                   bbox_to_anchor=(0.53, 1.005), fontsize=10.5)
        for extensao in ("pdf", "png"):
            path = destino / f"{nome}.{extensao}"
            fig.savefig(path, dpi=220, metadata={"CreationDate": None} if extensao == "pdf" else None)
            arquivos.append(path)
        plt.close(fig)
    for instancia in INSTANCIAS:
        fig, ax = plt.subplots(figsize=(6.8, 4.2), layout="constrained")
        painel(ax, instancia, grupos, medias, False)
        ax.legend(handles=legendas, frameon=False, fontsize=9, loc="upper right")
        path = destino / f"{instancia.lower()}.png"
        fig.savefig(path, dpi=220)
        arquivos.append(path)
        plt.close(fig)
    dados = {
        "tipo": "curvas_selecao_ufes", "novas_buscas_executadas": False,
        "gerador_sha256": sha(Path(__file__)),
        "fonte": pasta.relative_to(raiz).as_posix(),
        "arquivos_fontes_sha256": {
            "resumo.json": sha(pasta / "resumo.json"),
            "colecao.sqlite3": sha(pasta / "outputs/execucoes/colecao.sqlite3"),
        },
        "configuracoes": list(CONFIGS), "iteracoes": 740,
        "sementes": list(range(20261001, 20261016)), "execucoes": 180,
        "media": "aritmética por instante; degraus; 15 sementes; termina na primeira conclusão do grupo",
        "tempo": "busca ALNS medida; exclui preparação, construção e persistência",
        "grupos": [{
            "instancia": i, "config": c, "n": len(grupos[(i, c)]),
            "fo_final_media": statistics.mean(r["fo_final"] for r in grupos[(i, c)]),
            "tempo_comum_s": float(medias[(i, c)][0][-1]),
            "curva_media": {"tempo_s": medias[(i, c)][0].tolist(),
                            "fo": medias[(i, c)][1].tolist()},
        } for i in INSTANCIAS for c in CONFIGS],
        "figuras_sha256": {p.name: sha(p) for p in arquivos},
    }
    (destino / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"execucoes": 180, "grupos": 12,
                      "figuras": [p.name for p in arquivos], "destino": str(destino)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
