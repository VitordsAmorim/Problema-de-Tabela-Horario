#!/usr/bin/env python3
"""
tuning/irace/bin/medir_paralelismo.py
=====================================

Mede quantas ITERACOES do ALNS cabem num orcamento de tempo fixo, em funcao do
numero de processos simultaneos. Serve para escolher `parallel` no scenario.txt
com dado em vez de palpite.

POR QUE ISSO IMPORTA
--------------------
O orcamento da campanha e contado em TEMPO (`tempo_max_s`). Duas avaliacoes so
sao comparaveis se receberem a mesma capacidade de computo. Isso vale em CPU
homogenea; nao vale automaticamente num processador HIBRIDO. A maquina do
experimento (i5-1334U, 10 nucleos / 12 threads) tem 2 P-cores e 8 E-cores, e um
E-core executa menos iteracoes que um P-core no mesmo segundo. Se o escalonador
espalhar os workers entre os dois tipos, configuracoes identicas recebem
orcamentos efetivos diferentes, e o racing passa a medir sorte de escalonamento
junto com qualidade de parametro.

COMO O SCRIPT MEDE
------------------
Roda K processos SIMULTANEOS com a MESMA configuracao, a MESMA semente, a MESMA
instancia e o MESMO tempo_max_s. Em hardware homogeneo e sem contencao, os K
processos deveriam executar aproximadamente o MESMO numero de iteracoes. A
dispersao observada e a medida direta da heterogeneidade.

Leitura do resultado:
  razao max/min ~ 1.0 a 1.15  -> homogeneo, `parallel = K` e seguro
  razao max/min > ~1.3        -> os workers cairam em nucleos de tipos
                                 diferentes; reduza `parallel` ou troque o
                                 orcamento de tempo para iteracoes
A comparacao entre K = 1 e K maior mostra, alem disso, quanto de throughput por
processo se perde por contencao e throttling.

Uso:
    python tuning/irace/bin/medir_paralelismo.py                 # K = 1,4,6
    python tuning/irace/bin/medir_paralelismo.py -k 1,2,4,6,8 --tempo-max-s 45
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

# ATENCAO (licao de 01/09/2026): NAO dimensione campanha medindo uma instancia
# so. ALG_20232 (94 aulas, um turno) custa ~1,0 s por iteracao; VIX_20232 (65
# aulas, DOIS turnos) custa ~2,7 s, tres vezes mais, porque o que pesa e o
# tamanho do dominio de cada aula, nao o numero de aulas. Rode nas duas e use a
# media ponderada pela composicao do train.txt.
INSTANCIA_PADRAO = "data/instances/ufes/ALG_20232.txt"
CONSTRUTIVO = "fo_gulosa_cpp"
VARIANTE_JANELAS = "periodos_vagos"


def _worker(instancia: str, tempo_max_s: float, seed: int) -> int:
    """Roda UMA avaliacao e devolve o numero de iteracoes executadas."""
    from timetable.problems.ufes.contexto import montar_contexto
    from timetable.solver.base import SOLVERS
    from timetable.solver.alns.ufes.config import PARAMETROS_ALNS

    params = dict(PARAMETROS_ALNS)
    params["tempo_max_s"] = tempo_max_s
    # Tetos altos, nao None: a parada tem de ser o TEMPO, e o solver soma esses
    # campos (None quebraria com TypeError).
    params["iters"] = 10**9
    params["max_iters_sem_melhoria"] = 10**9
    params["debug"] = False

    caminho = Path(instancia)
    if not caminho.is_absolute():
        caminho = _RAIZ / caminho

    rng = random.Random(seed)
    ctx = montar_contexto(caminho, variante_janelas=VARIANTE_JANELAS)
    from timetable.experiments.artefatos import carregar_inicial_padrao
    sol, origem_inicial = carregar_inicial_padrao(caminho, ctx)
    t0 = time.perf_counter()
    res = SOLVERS["alns_proposto"](sol, ctx, params=params, rng=rng)
    elapsed = time.perf_counter() - t0
    print(json.dumps({"iteracoes": int(res.iteracoes), "segundos": round(elapsed, 2)}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[3])
    ap.add_argument("--instancia", default=INSTANCIA_PADRAO)
    ap.add_argument("--tempo-max-s", type=float, default=30.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("-k", "--paralelismos", default="1,4,6",
                    help="Lista de numeros de processos simultaneos, separados por virgula.")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.worker:
        return _worker(args.instancia, args.tempo_max_s, args.seed)

    ks = [int(x) for x in args.paralelismos.split(",") if x.strip()]
    print(f"instancia ..... {args.instancia}")
    print(f"tempo_max_s ... {args.tempo_max_s}")
    print(f"semente ....... {args.seed} (IDENTICA em todos os processos)")
    print()
    print(f"{'K':>3}  {'min':>8}  {'mediana':>8}  {'max':>8}  {'max/min':>8}  {'CV':>6}  it/s por proc")
    print("-" * 72)

    base_it_s = None
    for k in ks:
        cmd = [sys.executable, str(Path(__file__).resolve()), "--worker",
               "--instancia", args.instancia,
               "--tempo-max-s", str(args.tempo_max_s),
               "--seed", str(args.seed)]
        procs = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, cwd=str(_RAIZ)) for _ in range(k)]
        iters = []
        for p in procs:
            out, err = p.communicate()
            linha = [l for l in out.splitlines() if l.strip().startswith("{")]
            if not linha:
                print(f"{k:>3}  FALHOU: {err.strip().splitlines()[-1] if err.strip() else 'sem saida'}")
                iters = []
                break
            iters.append(json.loads(linha[-1])["iteracoes"])
        if not iters:
            continue
        mn, mx = min(iters), max(iters)
        med = statistics.median(iters)
        cv = (statistics.pstdev(iters) / statistics.mean(iters)) if len(iters) > 1 else 0.0
        it_s = statistics.mean(iters) / args.tempo_max_s
        if base_it_s is None:
            base_it_s = it_s
        print(f"{k:>3}  {mn:>8}  {med:>8.0f}  {mx:>8}  {mx/mn:>8.2f}  {cv:>6.1%}  "
              f"{it_s:>8.1f}  ({it_s/base_it_s:.0%} do K=1)")

    print()
    print("Leitura: max/min proximo de 1.0 indica nucleos equivalentes; acima de ~1.3")
    print("indica workers em nucleos de tipos diferentes (P-core contra E-core), o que")
    print("torna o orcamento por TEMPO desigual entre avaliacoes do racing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
