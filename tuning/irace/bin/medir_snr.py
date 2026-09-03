#!/usr/bin/env python3
"""
tuning/irace/bin/medir_snr.py
=============================

Mede a RAZAO SINAL/RUIDO do ALNS, em dois horizontes, sem usar o irace.

A PERGUNTA QUE ISTO RESPONDE
----------------------------
O piloto sintetico de 03/09 (bin/piloto_racing.ps1) localizou o penhasco do
racing entre SNR 0,5 e 0,25, e a campanha real de 01/09 caiu no ponto de
colapso: 12 blocos e 2 eliminacoes, que no sintetico corresponde a SNR 0,25.

Em 03/09 o orcamento por avaliacao subiu de 100 para 200 iteracoes com a
HIPOTESE de que horizonte maior faz o efeito dos parametros acumular enquanto o
ruido nao cresce na mesma proporcao. Ninguem mediu isso. Se o SNR NAO crescer
com o horizonte, as ~39 h da campanha respondem a pergunta errada, e o caminho
passa a ser o profiling do solver.

O QUE E MEDIDO
--------------
Para cada instancia e cada horizonte, roda-se k configuracoes contrastantes em
m sementes cada, e decompoe-se a FO como no modelo do runner sintetico:

    y_ij = media + efeito_configuracao_i + efeito_semente_j + residuo_ij

  sigma_config   desvio dos efeitos de configuracao. E o SINAL.
  sigma_semente  desvio dos efeitos de semente. E o efeito de BLOCO, que o
                 Friedman remove ao ranquear dentro do bloco: nao atrapalha.
  sigma_residuo  desvio do residuo, ou seja a INTERACAO configuracao x semente.
                 E o unico ruido que muda POSTO dentro do bloco, portanto o
                 unico que derruba o teste.

    SNR = sigma_config / sigma_residuo

Essa e exatamente a razao `efeito/ruido` do piloto sintetico, entao o numero
medido aqui e comparavel a curva de lá.

VIES A DECLARAR
---------------
As k configuracoes NAO sao uma amostra do espaco: sao os dois cantos extremos
mais o default, escolhidos em 02/09 por darem FO 11, 13 e 14 em VIX_20232. Isso
faz `sigma_config` medir algo mais parecido com a AMPLITUDE do espaco que com o
desvio tipico, e portanto SUPERESTIMA o sinal. O SNR real sobre o espaco
inteiro tende a ser MENOR que o medido aqui. Ou seja: se o SNR medido ja for
baixo, a conclusao e segura; se der alto, precisa de amostra aleatoria do espaco
para confirmar.

PROTOCOLO, identico ao do target_runner
---------------------------------------
Um unico `random.Random(semente)` alimenta o construtivo E o ALNS, e o
construtivo roda ANTES. Como ele nao depende dos parametros do ALNS, todas as
configuracoes de uma mesma semente partem da MESMA solucao inicial, que e o que
preserva o pareamento. Construtivo fixo em fo_gulosa_cpp, variante V3 de
janelas, selecao_reativa.

USO
    python tuning/irace/bin/medir_snr.py --parallel 6
    python tuning/irace/bin/medir_snr.py --horizontes 100,200,400 --sementes 5
    python tuning/irace/bin/medir_snr.py --resumir outputs/tuning/snr/<arquivo>.jsonl
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import statistics as st
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Sequence

_AQUI = Path(__file__).resolve().parent
_RAIZ = _AQUI.parents[2]

# Configuracoes contrastantes medidas em 2026-09-02 em VIX_20232 (semente
# 1234567, 100 iteracoes): FO 11, 13 e 14 respectivamente.
CONFIGS: Dict[str, Dict[str, Any]] = {
    "default": dict(minimo_destroy=3, fracao_destroy=0.18, fracao_piora_inicial=0.05,
                    razao_declinio=0.0476, penalidade_nao_alocada=1000.0,
                    repair_k_regret=5, repair_noise_insercao=0.04,
                    repair_noise_prioridade=6),
    "frio_destroymin": dict(minimo_destroy=1, fracao_destroy=0.05, fracao_piora_inicial=0.01,
                            razao_declinio=0.0001, penalidade_nao_alocada=100.0,
                            repair_k_regret=2, repair_noise_insercao=0.0,
                            repair_noise_prioridade=1),
    "quente_destroymax": dict(minimo_destroy=10, fracao_destroy=0.40, fracao_piora_inicial=0.30,
                              razao_declinio=0.1, penalidade_nao_alocada=10000.0,
                              repair_k_regret=8, repair_noise_insercao=0.20,
                              repair_noise_prioridade=12),
}

VARIANTE_JANELAS = "v3"
CONSTRUTIVO = "fo_gulosa_cpp"


# ══════════════════════════════════════════════════════════════════════════════
# Worker: UMA avaliacao por processo, como faz o target_runner
# ══════════════════════════════════════════════════════════════════════════════


def worker(config: str, seed: int, instancia: str, iters: int) -> int:
    sys.path.insert(0, str(_RAIZ))
    os.chdir(_RAIZ)
    import random

    from timetable.experiments.pipeline import montar_contexto
    from timetable.solver.base import SOLVERS
    from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_EXPLOSAO
    from timetable.solver.construtivo import construir_solucao

    p = dict(PARAMETROS_ALNS)
    p.update(CONFIGS[config])
    p.update(iters=iters, max_iters_sem_melhoria=iters + 1, tempo_max_s=None, debug=False)

    ctx = montar_contexto(f"data/instances/{instancia}", variante_janelas=VARIANTE_JANELAS)
    rng = random.Random(seed)              # MESMO rng para construtivo e ALNS
    resc = construir_solucao(CONSTRUTIVO, ctx.problema, ctx.aulas, ctx.doms,
                             cache=ctx.cache, avaliador=ctx.avaliador, rng=rng,
                             explosao_config=PARAMETROS_EXPLOSAO)
    fo_ini = float(ctx.avaliador.avaliar(resc.solucao).objetivo)
    t0 = time.perf_counter()
    res = SOLVERS["alns_proposto"](resc.solucao, ctx, params=p, rng=rng)
    dt = time.perf_counter() - t0
    b = res.resultado_bruto
    print(json.dumps(dict(
        config=config, seed=seed, inst=Path(instancia).stem, iters=iters,
        fo_ini=fo_ini, fo_best=float(res.avaliacao_best.objetivo),
        hard_ok=bool(res.avaliacao_best.hard_ok),
        iteracoes=int(res.iteracoes), melhorias=int(b.melhorias_best_global),
        s=round(dt, 1), beta=b.cronograma_efetivo.get("taxa_resfriamento"),
    )))
    return 0


# ══════════════════════════════════════════════════════════════════════════════
# Estatistica: decomposicao de dois fatores, sem dependencia externa
# ══════════════════════════════════════════════════════════════════════════════


def decompor(y: Dict[tuple, float], configs: Sequence[str],
             seeds: Sequence[int]) -> Dict[str, float]:
    """
    y[(config, seed)] -> FO. Devolve sigma_config, sigma_semente, sigma_residuo
    e SNR. Modelo aditivo y_ij = m + a_i + b_j + r_ij.
    """
    vals = [y[(c, s)] for c in configs for s in seeds]
    m = st.mean(vals)
    a = {c: st.mean([y[(c, s)] for s in seeds]) - m for c in configs}
    b = {s: st.mean([y[(c, s)] for c in configs]) - m for s in seeds}
    r = [y[(c, s)] - m - a[c] - b[s] for c in configs for s in seeds]

    k, n = len(configs), len(seeds)
    gl_res = (k - 1) * (n - 1)
    sig_c = math.sqrt(sum(v * v for v in a.values()) / (k - 1)) if k > 1 else 0.0
    sig_s = math.sqrt(sum(v * v for v in b.values()) / (n - 1)) if n > 1 else 0.0
    sig_r = math.sqrt(sum(v * v for v in r) / gl_res) if gl_res > 0 else float("nan")
    return dict(media=m, sigma_config=sig_c, sigma_semente=sig_s,
                sigma_residuo=sig_r, snr=(sig_c / sig_r if sig_r else float("inf")))


def kendall_w(y: Dict[tuple, float], configs: Sequence[str],
              seeds: Sequence[int]) -> float:
    """W de Kendall sobre a tabela configuracao x semente (postos por semente)."""
    k, n = len(configs), len(seeds)
    if k < 2 or n < 2:
        return float("nan")
    somas = {c: 0.0 for c in configs}
    for s in seeds:
        ordem = sorted(configs, key=lambda c: y[(c, s)])
        i = 0
        while i < len(ordem):
            j = i
            while j + 1 < len(ordem) and y[(ordem[j + 1], s)] == y[(ordem[i], s)]:
                j += 1
            posto = (i + j) / 2 + 1
            for q in range(i, j + 1):
                somas[ordem[q]] += posto
            i = j + 1
    media = n * (k + 1) / 2
    ss = sum((v - media) ** 2 for v in somas.values())
    return 12 * ss / (n * n * (k ** 3 - k))


# ══════════════════════════════════════════════════════════════════════════════


def resumir(linhas: List[Dict[str, Any]]) -> None:
    horizontes = sorted({r["iters"] for r in linhas})
    instancias = sorted({r["inst"] for r in linhas})
    configs = [c for c in CONFIGS if any(r["config"] == c for r in linhas)]

    print("\n" + "=" * 78)
    print("SNR DO ALNS: sinal dos parametros contra ruido de interacao")
    print("=" * 78)
    print(f"{'instancia':12s} {'iters':>5s} {'sig_conf':>9s} {'sig_sem':>8s} "
          f"{'sig_res':>8s} {'SNR':>6s} {'W':>5s} {'n':>3s}")
    print("-" * 78)
    tabela = {}
    for inst in instancias:
        for h in horizontes:
            sub = [r for r in linhas if r["inst"] == inst and r["iters"] == h]
            seeds = sorted({r["seed"] for r in sub})
            y = {(r["config"], r["seed"]): r["fo_best"] for r in sub}
            if len(y) != len(configs) * len(seeds):
                print(f"{inst:12s} {h:5d}   INCOMPLETO ({len(y)} de "
                      f"{len(configs)*len(seeds)} avaliacoes)")
                continue
            d = decompor(y, configs, seeds)
            w = kendall_w(y, configs, seeds)
            tabela[(inst, h)] = d
            print(f"{inst:12s} {h:5d} {d['sigma_config']:9.2f} {d['sigma_semente']:8.2f} "
                  f"{d['sigma_residuo']:8.2f} {d['snr']:6.2f} {w:5.2f} {len(seeds):3d}")

    print("\nO SNR CRESCE COM O HORIZONTE?")
    for inst in instancias:
        vals = [(h, tabela[(inst, h)]["snr"]) for h in horizontes if (inst, h) in tabela]
        if len(vals) < 2:
            continue
        seq = "  ->  ".join(f"I={h}: {s:.2f}" for h, s in vals)
        cresce = vals[-1][1] > vals[0][1]
        fator = vals[-1][1] / vals[0][1] if vals[0][1] else float("inf")
        print(f"  {inst:12s} {seq}   ({'CRESCE' if cresce else 'NAO CRESCE'}, "
              f"fator {fator:.2f})")

    print("\nCOMO LER, CONTRA A CURVA DO PILOTO SINTETICO DE 03/09")
    print("  SNR >= 0,5  o racing elimina (9 a 17 eventos por corrida)")
    print("  SNR = 0,25  o racing colapsa (2 a 5 eventos) <- onde a campanha de 01/09 caiu")
    print("\nVIES DECLARADO: as 3 configuracoes sao os dois cantos extremos mais o")
    print("default, nao uma amostra do espaco. Isso SUPERESTIMA o sinal, entao o SNR")
    print("real sobre o espaco tende a ser MENOR que o medido acima. SNR baixo aqui e")
    print("conclusao segura; SNR alto exige confirmar com amostra aleatoria.")


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[4])
    ap.add_argument("--worker", nargs=4, metavar=("CONFIG", "SEED", "INSTANCIA", "ITERS"),
                    help="uso interno: roda UMA avaliacao e imprime JSON")
    ap.add_argument("--horizontes", default="100,400",
                    help="orcamentos em iteracoes, separados por virgula (default 100,400)")
    ap.add_argument("--sementes", type=int, default=5)
    ap.add_argument("--semente-base", type=int, default=42)
    ap.add_argument("--instancias", default="ALG_20232.txt,VIX_20232.txt")
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--resumir", default=None, help="so resume um .jsonl ja existente")
    args = ap.parse_args(argv)

    if args.worker:
        c, s, i, it = args.worker
        return worker(c, int(s), i, int(it))

    if args.resumir:
        linhas = [json.loads(l) for l in Path(args.resumir).read_text(encoding="utf-8").splitlines() if l.strip()]
        resumir(linhas)
        return 0

    horizontes = [int(x) for x in args.horizontes.split(",")]
    instancias = args.instancias.split(",")
    seeds = [args.semente_base + i for i in range(args.sementes)]
    tarefas = [(c, s, inst, h) for h in horizontes for inst in instancias
               for c in CONFIGS for s in seeds]

    carimbo = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    saida = Path(args.saida) if args.saida else (
        _RAIZ / "outputs" / "tuning" / "snr" / f"snr_{carimbo}.jsonl")
    saida.parent.mkdir(parents=True, exist_ok=True)

    print(f"configuracoes .... {len(CONFIGS)}: {', '.join(CONFIGS)}")
    print(f"sementes ......... {seeds}")
    print(f"instancias ....... {instancias}")
    print(f"horizontes ....... {horizontes} iteracoes")
    print(f"avaliacoes ....... {len(tarefas)}")
    print(f"paralelismo ...... {args.parallel}")
    print(f"saida ............ {saida}\n")

    py = os.environ.get("TT_PYTHON") or sys.executable

    def rodar(t):
        c, s, inst, h = t
        proc = subprocess.run(
            [py, str(Path(__file__).resolve()), "--worker", c, str(s), inst, str(h)],
            cwd=str(_RAIZ), capture_output=True, text=True)
        if proc.returncode != 0:
            return dict(erro=proc.stderr.strip()[:300], config=c, seed=s,
                        inst=Path(inst).stem, iters=h)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    t_ini = time.perf_counter()
    linhas: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        for k, r in enumerate(pool.map(rodar, tarefas), 1):
            linhas.append(r)
            with open(saida, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
            if "erro" in r:
                print(f"  [{k:3d}/{len(tarefas)}] ERRO {r['config']} {r['inst']} "
                      f"I={r['iters']}: {r['erro'][:80]}")
            else:
                print(f"  [{k:3d}/{len(tarefas)}] {r['config']:18s} {r['inst']:11s} "
                      f"I={r['iters']:4d} sem={r['seed']} FO {r['fo_ini']:7.0f} -> "
                      f"{r['fo_best']:7.0f}  {r['s']:6.1f}s")
    print(f"\nparede: {(time.perf_counter()-t_ini)/60:.1f} min")

    bons = [r for r in linhas if "erro" not in r]
    if len(bons) < len(linhas):
        print(f"ATENCAO: {len(linhas)-len(bons)} avaliacoes falharam.")
    if bons:
        resumir(bons)
    print(f"\nJSONL: {saida}")
    return 0 if len(bons) == len(linhas) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
