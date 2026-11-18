"""Compara versões usando as mesmas iniciais, sementes e trajetórias completas.

Ferramenta de regressão entre versões; não substitui a carga estrita da CLI.
O arquivo de referência fornece explicitamente as iniciais antigas, revalidadas.
"""
import argparse
import json
import os
import platform
import random
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.artefatos import (  # noqa: E402
    carregar_inicial_padrao,
    escrever_json,
    estado_solucao,
    restaurar_solucao,
    sha256_arquivo,
)
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.solver.alns.ufes.config import PARAMETROS_ALNS  # noqa: E402
from timetable.solver.base import SOLVERS  # noqa: E402


def main():
    """Compara versões pelos mesmos estados iniciais, sementes e trajetórias completas."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--saida", type=Path, required=True)
    p.add_argument("--referencia", type=Path)
    p.add_argument("--instancias", nargs="+", default=["toy_UFES.ctt", "ALG_20232.txt"])
    p.add_argument("--iters", type=int, default=200)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0" or a.iters < 1:
        p.error("Defina PYTHONHASHSEED=0; iters deve ser positivo.")
    if a.saida.exists():
        p.error("A saída já existe; use um novo arquivo.")
    ref = json.loads(a.referencia.read_text(encoding="utf-8")) if a.referencia else None
    params = {**PARAMETROS_ALNS, "iters": a.iters,
              "max_iters_sem_melhoria": a.iters + 1, "tempo_max_s": 1e6}
    if ref:
        params = ref["parametros"]
        a.seed = ref["seed"]
        a.instancias = list(ref["instancias"])
    resultado = {"python": sys.version, "plataforma": platform.platform(),
                 "pythonhashseed": os.environ["PYTHONHASHSEED"], "seed": a.seed,
                 "parametros": params, "instancias": {},
                 "commit": subprocess.check_output(
                     ["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip(),
                 "fontes_sha256": {str(f.relative_to(RAIZ)): sha256_arquivo(f)
                                   for f in sorted((RAIZ / "timetable").rglob("*.py"))}}
    iguais = True
    for nome in a.instancias:
        path = RAIZ / "data/instances/ufes" / nome
        ctx = montar_contexto(path)
        sha = sha256_arquivo(path)
        if ref:
            anterior = ref["instancias"][nome]
            if sha != anterior["sha256"] or ctx.perfil_pesos != anterior["perfil_pesos"]:
                raise ValueError("Entrada/pesos mudaram; comparação não controlada.")
            sol = restaurar_solucao(anterior["antes"]["solucao"], ctx)
        else:
            sol, _ = carregar_inicial_padrao(path, ctx)
        antes = json.loads(json.dumps(estado_solucao(sol, ctx)))
        if ref and antes != anterior["antes"]:
            raise ValueError("Avaliação da inicial mudou entre versões.")
        inicio = time.perf_counter()
        r = SOLVERS["alns_proposto"](sol, ctx, params=params, rng=random.Random(a.seed))
        duracao = time.perf_counter() - inicio
        rodada = {"sha256": sha, "perfil_pesos": ctx.perfil_pesos, "antes": antes,
                  "depois": json.loads(json.dumps(estado_solucao(sol, ctx))), "tempo_s": duracao,
                  "iteracoes": r.iteracoes, "trajetoria": asdict(r.resultado_bruto.trajetoria)}
        if ref:
            # Novos campos de diagnóstico não alteram campos históricos da trajetória.
            rodada["equivalente"] = (
                rodada["depois"] == anterior["depois"]
                and rodada["iteracoes"] == anterior["iteracoes"]
                and all(rodada["trajetoria"].get(k) == v
                        for k, v in anterior["trajetoria"].items()))
            iguais &= rodada["equivalente"]
            rodada["razao_tempo_referencia_atual"] = anterior["tempo_s"] / duracao
        resultado["instancias"][nome] = rodada
        print(f"{nome}: {r.iteracoes} iterações, {duracao:.3f}s, "
              f"FO={r.avaliacao_final.objetivo}, equivalente={rodada.get('equivalente')}",
              flush=True)
    resultado["equivalente"] = iguais if ref else None
    escrever_json(a.saida, resultado, exclusivo=True)
    return 0 if iguais else 1


if __name__ == "__main__":
    raise SystemExit(main())
