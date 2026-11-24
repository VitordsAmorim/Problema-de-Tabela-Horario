"""Executa CPLEX, HiGHS e GLPK sequencialmente, sem modificar a formulação UFES."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.armazenamento import area_teste, caminho_teste  # noqa: E402
from timetable.experiments.brkga import assinatura_execucao  # noqa: E402
from timetable.experiments.cplex import carregar_grade, executar, metricas_milp  # noqa: E402
from timetable.experiments.cplex_cli import ambiente_solver, carregar_config  # noqa: E402
from timetable.experiments.persistencia import escrever_atomico, serializar_json  # noqa: E402
from timetable.experiments.registros import ler_registro  # noqa: E402
from timetable.problems.ufes.contexto import montar_contexto  # noqa: E402
from timetable.solver.cplex.ufes.busca import ParametrosCPLEX  # noqa: E402

SOLVERS = ("cplex", "highs", "glpk")
TOY = "data/instances/ufes/toy_UFES.ctt"
REFERENCIA_TOY = (
    "outputs/ufes/solucoes_construtivas/campanhas/"
    "iniciais_brkga_20260922/construtivos/toy_UFES/melhor.json"
)


def caminho(valor: str) -> Path:
    arquivo = Path(valor)
    return (arquivo if arquivo.is_absolute() else RAIZ / arquivo).resolve()


def conferir(args: argparse.Namespace) -> dict:
    if (platform.python_version() != "3.11.9" or os.environ.get("PYTHONHASHSEED") != "0"
            or Path(sys.prefix).resolve() != (RAIZ / ".venv").resolve()):
        raise ValueError("Use a .venv Python 3.11.9 da raiz com PYTHONHASHSEED=0.")
    instancia = caminho(args.instancia)
    referencia = caminho(args.referencia_fixas) if args.referencia_fixas else None
    if referencia is None and instancia == caminho(TOY):
        referencia = caminho(REFERENCIA_TOY)
    slot = caminho_teste(RAIZ, "milp", problema="ufes", algoritmo="milp").resolve()
    if any(p is not None and p.is_relative_to(slot) for p in (instancia, referencia)):
        raise ValueError("A entrada e a referência devem ficar fora do slot substituível MILP.")
    contexto = montar_contexto(instancia)
    if contexto.problema.aulas_fixas and referencia is None:
        raise ValueError("A instância tem fixações: informe --referencia-fixas explicitamente.")
    _, origem = carregar_grade(referencia, instancia, contexto)
    parametros, _ = carregar_config(RAIZ / "config/ufes/milp.toml")
    parametros = replace(parametros, tempo_max_s=args.tempo_max_s, seed=args.seed,
                         threads=1, gap_relativo=0.0, gap_absoluto=0.0)
    parametros.validar()
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True, check=True,
    ).stdout.strip()
    return {
        "tipo": "comparacao_exatos_ufes", "papel": "comparacao_solvers",
        "instancia": str(instancia), "referencia_fixas": str(referencia) if referencia else None,
        "origem_referencia": origem, "solvers": list(SOLVERS),
        "parametros": asdict(parametros), "inicio_mip": False,
        "maquina": platform.node(), "python": platform.python_version(),
        "fontes_sha256": assinatura_execucao(),
        "codigo": {"tipo": "checkout_descartavel", "raiz": str(RAIZ), "commit_base": commit},
        "ambientes": {solver: ambiente_solver(solver) for solver in SOLVERS},
        "nota": "Teste funcional; o tempo do solver exclui montagem e preparação.",
    }


def trabalhador(solver: str, pasta: Path) -> None:
    plano = json.loads((pasta / "manifesto.json").read_bytes())
    if assinatura_execucao() != plano["fontes_sha256"]:
        raise ValueError("As fontes mudaram desde a conferência do lote.")
    seed = plano["parametros"]["seed"]
    executar(
        Path(plano["instancia"]), parametros=ParametrosCPLEX(**plano["parametros"]),
        codigo=plano["codigo"], destino=pasta / "resultados", run_id=f"{solver}_seed{seed}",
        referencia=Path(plano["referencia_fixas"]) if plano["referencia_fixas"] else None,
        solver=solver, protocolo=plano,
    )


def apresentar(linhas: list[dict]) -> None:
    print("\nSolver | Status | FO | Tempo solver (s) | Tempo total (s) | Gap (%)", flush=True)
    for linha in linhas:
        if linha.get("erro"):
            print(f'{linha["solver"]} | ERRO: {linha["erro"]}', flush=True)
            continue
        gap = linha["gap_relativo"]
        tempos = [f"{linha[k]:.6f}" if linha[k] is not None else "indisponivel"
                  for k in ("tempo_solver_s", "tempo_total_s")]
        print(
            f'{linha["solver"]} | {linha["status"]} | {linha["fo"]} | '
            f'{tempos[0]} | {tempos[1]} | '
            f'{100 * gap if gap is not None else "indisponivel"}', flush=True,
        )


def rodar(plano: dict) -> int:
    linhas = []
    falhou = False
    base = caminho_teste(RAIZ, "milp", problema="ufes", algoritmo="milp")
    try:
        with area_teste(RAIZ, "milp", problema="ufes", algoritmo="milp") as pasta:
            escrever_atomico(pasta / "manifesto.json", serializar_json(plano))
            (pasta / "logs").mkdir()
            for solver in SOLVERS:
                print(f'\nExecutando {solver}: teto de {plano["parametros"]["tempo_max_s"]} s, '
                      "uma thread, sem inicio MIP...", flush=True)
                with (pasta / "logs" / f"{solver}.log").open("w", encoding="utf-8") as log:
                    processo = subprocess.run(
                        [sys.executable, "-B", str(Path(__file__).resolve()),
                         "--_worker", solver, "--_pasta", str(pasta)],
                        cwd=RAIZ, stdout=log, stderr=subprocess.STDOUT,
                    )
                if processo.returncode:
                    linhas.append({"solver": solver, "erro": f"Consultar logs/{solver}.log"})
                    falhou = True
                    continue
                registro = (pasta / "resultados" / Path(plano["instancia"]).stem
                            / f'{solver}_seed{plano["parametros"]["seed"]}.json')
                r = ler_registro(registro, detalhar=True)
                linha = {
                    **metricas_milp(r),
                    "tempo_total_s": r["tempos_s"]["total_sem_persistencia"],
                    "componentes": r["depois"]["avaliacao"]["soft_custos"] if r["depois"]
                    else None, "hard_ok": bool(r["depois"] and r["depois"]["avaliacao"]["hard_ok"]),
                    "licenca": r["milp"]["ambiente"]["licenca"],
                }
                linhas.append(linha)
                print(f'{solver}: {linha["status"]}; FO={linha["fo"]}; '
                      f'gap={linha["gap_relativo"]}', flush=True)
                falhou |= r["status"] == "limite_licenca"
            validas = [linha for linha in linhas if not linha.get("erro")]
            matrizes = {linha["linear_sha256"] for linha in validas}
            if len(matrizes) != 1:
                raise ValueError("Os solvers não receberam a mesma matriz linear.")
            otimos = [linha["fo"] for linha in validas if linha["otimo_comprovado"]]
            if otimos and max(otimos) - min(otimos) > 1e-6:
                raise ValueError("Os certificados ótimos dos solvers divergem.")
            resumo = {"protocolo": plano, "resultados": linhas, "completo": not falhou}
            escrever_atomico(pasta / "resumo.json", serializar_json(resumo))
            apresentar(linhas)
            if falhou:
                raise RuntimeError("Um solver falhou; os registros foram conservados em falha/.")
    except RuntimeError:
        print(f"Saida incompleta: {base / 'falha'}", flush=True)
        raise
    print(f"\nSaida: {base / 'atual'}", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancia", default=TOY)
    parser.add_argument("--referencia-fixas")
    parser.add_argument("--tempo-max-s", type=float, default=180.0)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--conferir", action="store_true",
                        help="Confere ambiente e referência sem otimizar nem criar saídas.")
    parser.add_argument("--_worker", choices=SOLVERS, help=argparse.SUPPRESS)
    parser.add_argument("--_pasta", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args._worker:
        if args._pasta is None:
            parser.error("Worker exige a pasta do lote.")
        trabalhador(args._worker, args._pasta)
        return 0
    plano = conferir(args)
    if args.conferir:
        print(json.dumps(plano, ensure_ascii=False, indent=2))
        return 0
    return rodar(plano)


if __name__ == "__main__":
    raise SystemExit(main())
