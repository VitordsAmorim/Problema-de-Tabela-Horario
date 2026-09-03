#!/usr/bin/env python3
"""
tuning/irace/bin/profile_alns.py
================================

Perfila UMA execucao do ALNS com cProfile e responde onde vai o tempo da
iteracao. Existe porque a medicao de 2026-09-01 (bin/medir_paralelismo.py)
mostrou 96 iteracoes em 60 s na maquina do experimento, cerca de 0,6 s por
iteracao, duas a tres ordens de grandeza abaixo do que a literatura de CB-CTT
pratica. Enquanto isso nao mudar, nenhuma campanha de irace de um dia sintoniza
um ALNS que de fato busca.

O construtivo roda FORA do perfil: o objeto e a iteracao do ALNS.

Uso:
    python tuning/irace/bin/profile_alns.py                    # 30 iteracoes
    python tuning/irace/bin/profile_alns.py --iters 100 --top 40
    python tuning/irace/bin/profile_alns.py --saida perfil.prof # p/ snakeviz
"""

from __future__ import annotations

import argparse
import cProfile
import io
import pstats
import random
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[3]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from timetable.experiments.pipeline import montar_contexto  # noqa: E402
from timetable.solver.base import SOLVERS  # noqa: E402
from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_EXPLOSAO  # noqa: E402
from timetable.solver.construtivo import construir_solucao  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[3])
    ap.add_argument("--instancia", default="data/instances/ALG_20232.txt")
    ap.add_argument("--iters", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--saida", default=None, help="Grava o .prof para inspecao externa.")
    args = ap.parse_args()

    caminho = Path(args.instancia)
    if not caminho.is_absolute():
        caminho = _RAIZ / caminho

    params = dict(PARAMETROS_ALNS)
    params["iters"] = args.iters
    params["max_iters_sem_melhoria"] = args.iters + 1
    params["tempo_max_s"] = 10**6  # o orcamento aqui e iteracoes, nao tempo
    params["debug"] = False

    rng = random.Random(args.seed)
    ctx = montar_contexto(caminho, variante_janelas="v3")
    resc = construir_solucao(
        "fo_gulosa_cpp", ctx.problema, ctx.aulas, ctx.doms,
        cache=ctx.cache, avaliador=ctx.avaliador, rng=rng,
        explosao_config=PARAMETROS_EXPLOSAO,
    )

    print(f"instancia ... {args.instancia} ({len(ctx.aulas)} aulas)")
    print(f"iteracoes ... {args.iters}\n")

    prof = cProfile.Profile()
    prof.enable()
    res = SOLVERS["alns_proposto"](resc.solucao, ctx, params=params, rng=rng)
    prof.disable()

    st = pstats.Stats(prof)
    total = st.total_tt
    it = int(res.iteracoes) or args.iters
    print(f"tempo total no perfil ... {total:.2f} s")
    print(f"iteracoes executadas .... {it}")
    print(f"por iteracao ............ {total/it:.3f} s\n")

    buf = io.StringIO()
    st.stream = buf
    st.sort_stats("tottime").print_stats(args.top)
    print("== TOP por tottime (tempo no proprio codigo, sem as chamadas filhas) ==")
    print(buf.getvalue())

    buf2 = io.StringIO()
    st.stream = buf2
    st.sort_stats("cumtime").print_stats(args.top)
    print("== TOP por cumtime (tempo acumulado, inclui filhas) ==")
    print(buf2.getvalue())

    if args.saida:
        st.dump_stats(args.saida)
        print(f"perfil bruto gravado em {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
