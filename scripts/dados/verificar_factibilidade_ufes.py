"""Verifica entradas UFES e procura uma testemunha factível, sem executar ALNS."""

from __future__ import annotations

import argparse
import os
import platform
import random
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.artefatos import (  # noqa: E402
    assinatura_modelo,
    escrever_json,
    estado_solucao,
    restaurar_solucao,
    sha256_arquivo,
)
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.solver.construtivos.ufes.construtivo import construir_solucao  # noqa: E402


def verificar(arquivo: Path, sementes: list[int]) -> dict:
    """Entrada inválida ou busca sem sucesso nunca são prova de inviabilidade."""
    registro = {
        "arquivo": str(arquivo.resolve()), "instancia": arquivo.stem,
        "sha256": sha256_arquivo(arquivo), "status": "entrada_invalida",
        "factibilidade_comprovada": False, "tentativas": [],
    }
    try:
        ctx = montar_contexto(arquivo)
    except (ValueError, KeyError) as exc:
        registro["erro_entrada"] = str(exc)
        return registro
    p = ctx.problema
    registro.update(
        nome_declarado=p.nome, disciplinas=len(p.cursos), aulas=len(ctx.aulas),
        professores=len({prof for c in p.cursos.values() for prof in c.professores}),
        salas=len(p.salas), laboratorios=len(p.laboratorios), curriculos=len(p.curriculos),
        aulas_fixas=len(p.aulas_fixas), perfil_pesos=ctx.perfil_pesos,
        dominios_vazios=sorted(k for k, v in ctx.doms.items() if not v),
        status="factibilidade_nao_comprovada",
    )
    for seed in sementes:
        inicio = time.perf_counter()
        resultado = construir_solucao(
            "fo_gulosa_cpp", p, ctx.aulas, ctx.doms, cache=ctx.cache,
            avaliador=ctx.avaliador, rng=random.Random(seed),
        )
        estado = estado_solucao(resultado.solucao, ctx)
        # Recria os índices a partir das alocações e aplica a checagem completa.
        restaurada = restaurar_solucao(estado["solucao"], ctx)
        reavaliada = estado_solucao(restaurada, ctx)
        if estado != reavaliada:
            raise RuntimeError("A avaliação da testemunha divergiu após reconstruir os índices")
        av = estado["avaliacao"]
        completa = restaurada.total_alocadas() == len(ctx.aulas)
        registro["tentativas"].append({
            "seed_construcao": seed, "construtivo": "fo_gulosa_cpp",
            "tempo_s": time.perf_counter() - inicio, "completa": completa,
            "alocadas": restaurada.total_alocadas(),
            "faltantes": estado["solucao"]["nao_alocadas"], "avaliacao": av,
        })
        if completa and av["hard_ok"]:
            registro.update(
                status="factivel_comprovada", factibilidade_comprovada=True,
                testemunha=estado, seed_testemunha=seed,
            )
            break
    if sha256_arquivo(arquivo) != registro["sha256"]:
        raise RuntimeError("A entrada mudou durante a verificação")
    return registro


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("instancias", nargs="+", type=Path)
    ap.add_argument("--sementes", nargs="+", type=int, default=[42])
    ap.add_argument("--saida", required=True, type=Path)
    args = ap.parse_args()
    if (not args.sementes or min(args.sementes) < 1
            or len(set(args.sementes)) != len(args.sementes)):
        ap.error("Informe sementes positivas e distintas")
    if (platform.python_version() != "3.11.9"
            or Path(sys.prefix).resolve() != (RAIZ / ".venv").resolve()
            or os.environ.get("PYTHONHASHSEED") != "0"):
        ap.error("Use a .venv Python 3.11.9 do projeto com PYTHONHASHSEED=0")
    fontes = [*args.instancias, RAIZ / "config/ufes/pesos_soft.toml", Path(__file__)]
    if args.saida.resolve() in {p.resolve() for p in fontes}:
        ap.error("A saída não pode sobrescrever uma entrada, pesos ou o próprio script")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=RAIZ, check=True, capture_output=True, text=True,
    ).stdout.strip()
    registros = [verificar(p, args.sementes) for p in args.instancias]
    escrever_json(args.saida, {
        "tipo": "diagnostico_factibilidade_ufes", "avaliacao_final": False,
        "usar_para_selecao": False, "python": platform.python_version(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "maquina": platform.node(),
        "commit_base": commit, "modelo_sha256": assinatura_modelo(),
        "script_sha256": sha256_arquivo(__file__),
        "working_tree": "Diagnóstico local; não é campanha científica commitada",
        "sementes_construcao": args.sementes, "entradas": registros,
        "limite": "Falha de leitura ou construção não prova inviabilidade matemática.",
    })
    for r in registros:
        print(f"{r['instancia']}: {r['status']} {r.get('erro_entrada', '')}")
    return 0 if all(r["factibilidade_comprovada"] for r in registros) else 1


if __name__ == "__main__":
    raise SystemExit(main())
