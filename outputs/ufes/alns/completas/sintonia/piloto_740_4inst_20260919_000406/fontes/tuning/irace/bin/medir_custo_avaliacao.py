#!/usr/bin/env python3
"""
tuning/irace/bin/medir_custo_avaliacao.py
=========================================

Mede a DISTRIBUICAO do custo por avaliacao do irace, para dimensionar a
campanha, e nao um ponto.

POR QUE ESTE SCRIPT EXISTE
--------------------------
O modelo de custo do `scenario.txt` (190 a 200 s por avaliacao, parede de
12,2 h) veio do `--check` de 01/09/2026: tres observacoes de UMA configuracao
em UMA instancia. Ele nao se reproduz. Na configuracao `default`, a mesma nos
dois `--check`, mediu-se 306 s (01/09, Windows), 90 s (02/09, Windows) e 72 s
(02/09, Linux).

A causa da estimativa ruim e estrutural: o custo por avaliacao depende
fortemente da CONFIGURACAO. Medido em 02/09 em VIX_20232, com a mesma semente
e 100 iteracoes, o custo vai de 13 s (canto frio, destruicao minima,
repair_k_regret = 2) a 168 s (canto quente, destruicao maxima, k_regret = 8):
FATOR DE 13. Estimar a parede de uma campanha a partir de um ponto do espaco
nao tem como funcionar; o que se precisa e da MEDIA SOBRE O ESPACO.

PROTOCOLO
---------
1. Sorteia N configuracoes UNIFORMEMENTE dos dominios do `parameters.txt`,
   log-uniforme onde o tipo e `r,log`, descartando as que violam a secao
   `[forbidden]`. E exatamente a distribuicao da PRIMEIRA ITERACAO do irace.
2. Uma avaliacao de cada em cada instancia de treino, pelo wrapper real
   (`target-runner.bat` no Windows, `target-runner` no resto), com o mesmo
   orcamento em iteracoes da campanha e `--parallel` processos simultaneos,
   para incluir a contencao.
3. Reporta media, mediana, quartis, minimo e maximo do tempo por avaliacao,
   por instancia e no total, e dimensiona `maxExperiments` a partir da media.

VIES CONHECIDO, A DECLARAR
--------------------------
A media sobre amostra uniforme vale para a ITERACAO 1. O irace concentra nas
elites depois; se destruicao grande vencer o racing, o custo medio sobe ao
longo da campanha e a parede estoura. Por isso o relatorio inclui a correlacao
de Spearman entre cada parametro e o tempo: se `fracao_destroy` e
`repair_k_regret` tiverem correlacao alta, a estimativa e um PISO, nao uma
previsao.

USO
---
    # Windows, reproduzindo a campanha (o launcher usa o .bat):
    python tuning/irace/bin/medir_custo_avaliacao.py -n 12 --parallel 6

    # so o encanamento, rapido:
    python tuning/irace/bin/medir_custo_avaliacao.py -n 3 --iters 10 --parallel 3

Saida: relatorio em stdout e um CSV por avaliacao em --saida (default
outputs/tuning/custo/custo_avaliacao_<carimbo>.csv).
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import os
import re
import statistics as st
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_AQUI = Path(__file__).resolve().parent
_RAIZ = _AQUI.parents[2]
sys.path.insert(0, str(_RAIZ))
sys.path.insert(0, str(_AQUI))

from smoke_test import (  # noqa: E402
    escolher_runner,
    ler_parametros,
    montar_argv,
    sortear_config,
)

import random  # noqa: E402


# ══════════════════════════════════════════════════════════════════════════════
# Secao [forbidden] do parameters.txt (o smoke_test nao a interpreta)
# ══════════════════════════════════════════════════════════════════════════════


def ler_proibidas(caminho: Path) -> List[str]:
    """Devolve as expressoes da secao ``[forbidden]``, ja em sintaxe Python."""
    expr: List[str] = []
    dentro = False
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        s = linha.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("["):
            dentro = s.lower().startswith("[forbidden")
            continue
        if dentro:
            expr.append(s.replace("&", " and ").replace("|", " or "))
    return expr


def e_proibida(config: Dict[str, str], proibidas: Sequence[str]) -> bool:
    if not proibidas:
        return False
    amb = {k: float(v) for k, v in config.items() if _numerico(v)}
    for e in proibidas:
        try:
            if eval(e, {"__builtins__": {}}, amb):  # noqa: S307 - arquivo do projeto
                return True
        except Exception:
            continue  # expressao com parametro inativo: nao se aplica
    return False


def _numerico(v: str) -> bool:
    try:
        float(v)
        return True
    except ValueError:
        return False


# ══════════════════════════════════════════════════════════════════════════════
# Execucao
# ══════════════════════════════════════════════════════════════════════════════


def ler_instancias(caminho: Path) -> List[str]:
    """Caminhos unicos do train.txt/test.txt, preservando a ordem."""
    vistos: List[str] = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        s = linha.strip()
        if s and not s.startswith("#") and s not in vistos:
            vistos.append(s)
    return vistos


def prefixo_runner(modo: str, iters: int, tempo_max_s: float) -> Tuple[List[str], str]:
    """
    Como o smoke_test, com uma diferenca: no Windows o padrao e o .bat.

    O `escolher_runner` em modo auto prefere o wrapper bash quando ha bash no
    PATH, o que no Windows com Git Bash instalado NAO reproduz a campanha: o
    `run_irace.ps1` chama o `.bat`. Medir com um wrapper e rodar com outro
    mede o overhead errado.
    """
    if modo == "auto" and os.name == "nt":
        bat = _RAIZ / "tuning" / "irace" / "target-runner.bat"
        if bat.exists():
            return ([str(bat)], "target-runner.bat (padrao no Windows)")
    return escolher_runner(modo, tempo_max_s, iters)


def rodar_uma(
    prefixo: Sequence[str],
    idx: int,
    instancia: str,
    seed: int,
    argv: Sequence[str],
    ambiente: Dict[str, str],
) -> Dict[str, Any]:
    cmd = list(prefixo) + [str(idx), "1", str(seed), instancia] + list(argv)
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd, cwd=str(_RAIZ), env=ambiente, capture_output=True, text=True
    )
    parede = time.perf_counter() - t0
    custo: Optional[float] = None
    interno: Optional[float] = None
    if proc.returncode == 0:
        partes = proc.stdout.strip().split()
        if len(partes) >= 2:
            try:
                custo, interno = float(partes[0]), float(partes[1])
            except ValueError:
                pass
    return dict(
        config=idx,
        instancia=Path(instancia).stem,
        seed=seed,
        parede_s=round(parede, 2),
        interno_s=interno,
        custo=custo,
        rc=proc.returncode,
        erro=(proc.stderr.strip()[:200] if proc.returncode != 0 else ""),
    )


# ══════════════════════════════════════════════════════════════════════════════
# Estatistica
# ══════════════════════════════════════════════════════════════════════════════


def quartis(xs: Sequence[float]) -> Tuple[float, float]:
    ordenado = sorted(xs)
    n = len(ordenado)
    if n < 4:
        return ordenado[0], ordenado[-1]
    q = st.quantiles(ordenado, n=4, method="inclusive")
    return q[0], q[2]


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Correlacao de Spearman sem dependencia externa (rank + Pearson)."""
    def postos(v: Sequence[float]) -> List[float]:
        ordem = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(ordem):
            j = i
            while j + 1 < len(ordem) and v[ordem[j + 1]] == v[ordem[i]]:
                j += 1
            media = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[ordem[k]] = media
            i = j + 1
        return r

    a, b = postos(xs), postos(ys)
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
    return num / den if den else 0.0


# ══════════════════════════════════════════════════════════════════════════════


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[4])
    ap.add_argument("--cenario", default="alns_proposto")
    ap.add_argument("-n", "--n-configs", type=int, default=12)
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--iters", type=int, default=100,
                    help="Orcamento por avaliacao, em iteracoes (o mesmo da campanha).")
    ap.add_argument("--tempo-max-s", type=float, default=600.0,
                    help="TETO de seguranca, nao o orcamento.")
    ap.add_argument("--seed", type=int, default=42,
                    help="Semente do SORTEIO das configuracoes e das avaliacoes.")
    ap.add_argument("--instancias", default=None,
                    help="Arquivo de instancias (default: o train.txt do cenario).")
    ap.add_argument("--runner", default="auto", choices=["auto", "bash", "bat", "python"])
    ap.add_argument("--parede-h", type=float, default=12.0,
                    help="Parede-alvo, em horas, para dimensionar maxExperiments.")
    ap.add_argument("--saida", default=None)
    argv = list(sys.argv[1:] if argv is None else argv)
    args = ap.parse_args(argv)
    if not args.saida:
        from timetable.experiments.armazenamento import executar_diagnostico

        return executar_diagnostico(_RAIZ, "desempenho", lambda pasta: main(
            [*argv, "--saida", str(pasta / "custo_avaliacao.csv")]))

    cen = _RAIZ / "tuning" / "irace" / "scenarios" / args.cenario
    params = ler_parametros(cen / "parameters.txt")
    proibidas = ler_proibidas(cen / "parameters.txt")
    inst_file = Path(args.instancias) if args.instancias else (
        _RAIZ / "tuning" / "irace" / "instances" / "train.txt")
    instancias = ler_instancias(inst_file)
    prefixo, rotulo = prefixo_runner(args.runner, args.iters, args.tempo_max_s)

    # Sorteio das configuracoes, descartando as proibidas.
    rng = random.Random(args.seed)
    configs: List[Dict[str, str]] = []
    tentativas = 0
    while len(configs) < args.n_configs and tentativas < args.n_configs * 100:
        tentativas += 1
        c = sortear_config(params, rng)
        if not e_proibida(c, proibidas):
            configs.append(c)
    if len(configs) < args.n_configs:
        raise SystemExit("nao foi possivel sortear configuracoes validas suficientes")

    # O ORCAMENTO NUNCA E HERDADO DA SESSAO (mesma correcao do run_irace.ps1 em
    # 31/08): variavel de ambiente persiste entre invocacoes e ja fez uma
    # campanha rodar com teto de 10 s em silencio.
    ambiente = dict(os.environ)
    ambiente["TT_IRACE_ITERS"] = str(args.iters)
    ambiente["TT_IRACE_TEMPO_MAX_S"] = str(args.tempo_max_s)
    ambiente.setdefault("TT_IRACE_SOLVER", "alns_proposto")
    ambiente.setdefault("TT_IRACE_CONSTRUTIVO", "fo_gulosa_cpp")

    print(f"cenario ......... {args.cenario}")
    print(f"parametros ...... {len(params)}")
    print(f"configuracoes ... {args.n_configs} (sorteio uniforme, semente {args.seed})")
    print(f"instancias ...... {len(instancias)}: "
          f"{', '.join(Path(i).stem for i in instancias)}")
    print(f"avaliacoes ...... {args.n_configs * len(instancias)}")
    print(f"orcamento ....... {args.iters} iteracoes, teto de {args.tempo_max_s:.0f} s")
    print(f"paralelismo ..... {args.parallel} processos")
    print(f"runner .......... {rotulo}\n")

    tarefas = [
        (i + 1, inst, args.seed + j, montar_argv(c, params))
        for i, c in enumerate(configs)
        for j, inst in enumerate(instancias)
    ]
    t_ini = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futuros = [
            pool.submit(rodar_uma, prefixo, idx, inst, seed, argv, ambiente)
            for idx, inst, seed, argv in tarefas
        ]
        linhas = []
        for k, f in enumerate(futuros, 1):
            r = f.result()
            linhas.append(r)
            marca = "ok " if r["rc"] == 0 else "ERRO"
            print(f"  [{k:3d}/{len(futuros)}] {marca} config {r['config']:2d} "
                  f"{r['instancia']:12s} parede={r['parede_s']:7.1f}s "
                  f"custo={r['custo']}")
    parede_total = time.perf_counter() - t_ini

    falhas = [r for r in linhas if r["rc"] != 0]
    bons = [r for r in linhas if r["rc"] == 0]
    if falhas:
        print(f"\n{len(falhas)} avaliacao(oes) FALHARAM. Primeiro erro:\n  "
              f"{falhas[0]['erro']}")
    if not bons:
        return 1

    # ── Relatorio ────────────────────────────────────────────────────────────
    print("\n" + "=" * 74)
    print("CUSTO POR AVALIACAO (parede, segundos)")
    print("=" * 74)
    print(f"{'conjunto':14s} {'n':>3s} {'media':>8s} {'mediana':>8s} {'Q1':>8s} "
          f"{'Q3':>8s} {'min':>8s} {'max':>8s}")
    grupos: Dict[str, List[float]] = {"TODAS": [r["parede_s"] for r in bons]}
    for r in bons:
        grupos.setdefault(r["instancia"], []).append(r["parede_s"])
    for nome in list(grupos)[1:] + ["TODAS"]:
        v = grupos[nome]
        q1, q3 = quartis(v)
        print(f"{nome:14s} {len(v):3d} {st.mean(v):8.1f} {st.median(v):8.1f} "
              f"{q1:8.1f} {q3:8.1f} {min(v):8.1f} {max(v):8.1f}")

    media = st.mean(grupos["TODAS"])
    razao = max(grupos["TODAS"]) / min(grupos["TODAS"])
    print(f"\nrazao max/min entre configuracoes: {razao:.1f}x")
    print("Lembrete: o orcamento em ITERACOES iguala iteracoes, nao TRABALHO.")

    # ── Correlacao parametro x tempo ─────────────────────────────────────────
    print("\n" + "=" * 74)
    print("CORRELACAO DE SPEARMAN ENTRE PARAMETRO E TEMPO")
    print("=" * 74)
    print("Alta em fracao_destroy/repair_k_regret significa que, se o racing")
    print("preferir configuracoes caras, o custo medio SOBE ao longo da campanha,")
    print("e a media abaixo e um PISO da parede, nao uma previsao.\n")
    tempos_por_config: Dict[int, float] = {}
    for r in bons:
        tempos_por_config.setdefault(r["config"], 0.0)
        tempos_por_config[r["config"]] += r["parede_s"]
    ids = sorted(tempos_por_config)
    ys = [tempos_por_config[i] for i in ids]
    for p in params:
        nome = p["nome"]
        xs = []
        for i in ids:
            v = configs[i - 1].get(nome)
            xs.append(float(v) if v is not None and _numerico(v) else float("nan"))
        if any(x != x for x in xs):
            continue
        print(f"  {nome:26s} rho = {spearman(xs, ys):+.2f}")

    # ── Dimensionamento ──────────────────────────────────────────────────────
    print("\n" + "=" * 74)
    print("DIMENSIONAMENTO DA CAMPANHA")
    print("=" * 74)
    alvo_s = args.parede_h * 3600
    cabe = int(alvo_s * args.parallel / media)
    piso = 200 * len(params)
    print(f"custo medio por avaliacao ..... {media:.1f} s")
    print(f"parede-alvo ................... {args.parede_h:.1f} h com "
          f"parallel = {args.parallel}")
    print(f"experimentos que cabem ........ ~{cabe}")
    print(f"  por parametro ............... ~{cabe // len(params)} "
          f"(regra de bolso: 200)")
    print(f"piso da regra de bolso ........ {piso} experimentos "
          f"= {piso * media / args.parallel / 3600:.1f} h")
    print("\nA fase de teste do irace consome orcamento ADICIONAL: "
          "linhas do test.txt x elites.")
    print(f"parede desta medicao: {parede_total/60:.1f} min")

    # ── CSV ──────────────────────────────────────────────────────────────────
    carimbo = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    with open(saida, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["# cenario", args.cenario, "iters", args.iters,
                    "parallel", args.parallel, "seed", args.seed,
                    "runner", rotulo, "data", carimbo])
        nomes = [p["nome"] for p in params]
        w.writerow(["config", "instancia", "seed", "parede_s", "interno_s",
                    "custo", "rc"] + nomes)
        for r in linhas:
            c = configs[r["config"] - 1]
            w.writerow([r["config"], r["instancia"], r["seed"], r["parede_s"],
                        r["interno_s"], r["custo"], r["rc"]]
                       + [c.get(n, "NA") for n in nomes])
    print(f"\nCSV por avaliacao: {saida}")
    return 0 if not falhas else 1


if __name__ == "__main__":
    raise SystemExit(main())
