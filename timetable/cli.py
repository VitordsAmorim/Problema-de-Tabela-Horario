"""
timetable.cli
=============

Ponto de entrada do projeto de tabela-horario.

Executa o pipeline completo (parsing -> construtivos -> melhoria -> exportacoes)
para uma ou varias instancias.

  - Sem argumento posicional: executa para todas as instancias listadas em
    INSTANCIAS (constante no topo deste arquivo) e ao final gera o arquivo
    consolidado outputs/experimentos/_consolidado/comparativo_instancias.xlsx.
  - Com argumento posicional: executa apenas para a instancia informada
    (modo override, util para testes rapidos). Nesse modo o XLSX consolidado
    nao e gerado (so faz sentido com varias instancias).

Exemplos:
    python -m timetable.cli                                   # todas em INSTANCIAS
    python -m timetable.cli data/instances/ALG_20232.txt      # so essa instancia
    python -m timetable.cli --seed 123                        # todas, seed 123

Construtivos e algoritmos de melhoria: ver flags EXECUTAR_* no topo.
Parametros de Tabu/ALNS ficam em timetable/solver/config.py.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_EXPLOSAO, PARAMETROS_TABU
from timetable.utils.comparativo_exporter import exportar_comparativo_instancias
from timetable.utils.config_snapshot import criar_config_snapshot, salvar_config_snapshot
from timetable.utils.logging_setup import setup_logging
from timetable.utils.random_utils import configurar_seed
from timetable.utils.run_logger import gerar_run_id

# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURACAO — edite aqui o que executar
# ══════════════════════════════════════════════════════════════════════════════

# Instancias a executar (caminhos relativos a raiz do projeto).
# Editar livremente: adicionar/remover entradas conforme necessidade.
INSTANCIAS: List[str] = [
    "data/instances/ALG_20232.txt",
    "data/instances/ALG_20241.txt",
    "data/instances/VIX_20232.txt",
    "data/instances/VIX_20241.txt",
    "data/instances/toy_UFES.ctt",
]

# Variantes da restricao janelas_professor:
#   v1 - gaps internos (span - qtd_aulas)
#   v2 - aulas isoladas, todos os dias penalizados
#   v3 - aulas isoladas, dias com aula unica isentos
VARIANTES_JANELAS: List[str] = ["v1", "v2", "v3"]

# Construtivos (True/False)
EXECUTAR_GULOSO        = True
EXECUTAR_ALEATORIO     = True
EXECUTAR_FO_GULOSA_CPP = True
EXECUTAR_FO_ELITE      = True

# Algoritmos de melhoria — desativados por padrao (parametros em solver/config.py)
EXECUTAR_TABU_PURO    = False
EXECUTAR_TABU_HIBRIDO = False
EXECUTAR_ALNS         = False

# Logs e exportacoes
ENABLE_RUN_LOGS     = True   # Salva 1 JSON por instancia em outputs/logs/runs/
GERAR_PDFS_HORARIOS = False  # PDFs/XLSX de horarios, grades e analise_fo (por instancia)


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════

def _parse_args(raiz: Path) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa o solver de tabela-horario para 1 ou varias instancias.",
    )
    parser.add_argument(
        "instancia",
        nargs="?",
        default=None,
        help=(
            "Caminho para uma instancia .ctt/.txt (override). "
            "Se omitido, executa todas as instancias listadas em INSTANCIAS."
        ),
    )
    parser.add_argument("--seed",  type=int,   default=42,  help="Seed para reprodutibilidade. Padrao: 42.")
    parser.add_argument(
        "--elite", type=float, default=0.5, metavar="FRAC",
        help="Percentual de elite para fo_elite (0 < elite <= 1). Padrao: 0.5.",
    )
    parser.add_argument(
        "--visualizar-construcao", action="store_true", default=False,
        help="Captura snapshots e gera HTML navegavel para fo_gulosa_cpp.",
    )
    parser.add_argument(
        "--dir-visual", default=None, metavar="DIR",
        help="Diretorio para snapshots/HTML. Padrao: outputs/visualizacao_construcao/.",
    )
    parser.add_argument(
        "--log-level", default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Nivel minimo de log emitido. Padrao: INFO.",
    )
    return parser.parse_args()


def _construtivos_ativos() -> List[str]:
    pares = [
        ("guloso",        EXECUTAR_GULOSO),
        ("aleatorio",     EXECUTAR_ALEATORIO),
        ("fo_gulosa_cpp", EXECUTAR_FO_GULOSA_CPP),
        ("fo_elite",      EXECUTAR_FO_ELITE),
    ]
    ativos = [n for n, f in pares if f]
    if not ativos:
        raise RuntimeError("Nenhum construtivo habilitado. Ative ao menos um EXECUTAR_* no topo de cli.py.")
    return ativos


def _resolver_caminho_instancia(caminho: str, raiz: Path) -> Path:
    p = Path(caminho).expanduser()
    if not p.is_absolute():
        p = raiz / p
    p = p.resolve()
    if not p.exists():
        raise FileNotFoundError(f"Instancia nao encontrada: {p}")
    return p


# ══════════════════════════════════════════════════════════════════════════════
# Entry point
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    args = _parse_args(raiz)

    # Configura logging cedo, antes de qualquer mensagem do pipeline.
    setup_logging(level=args.log_level)

    if not (0.0 < args.elite <= 1.0):
        raise ValueError(f"--elite deve estar em (0, 1]. Recebido: {args.elite}.")

    construtivos_a_executar = _construtivos_ativos()
    seed_utilizada          = configurar_seed(seed=args.seed)
    run_id                  = gerar_run_id(seed_utilizada)

    # Modo override (1 instancia via CLI) vs modo lista (INSTANCIAS).
    if args.instancia is not None:
        instancias_a_executar = [_resolver_caminho_instancia(args.instancia, raiz)]
    else:
        instancias_a_executar = [_resolver_caminho_instancia(s, raiz) for s in INSTANCIAS]

    print("--- PIPELINE EXPERIMENTAL ---")
    print(f"Run ID                   : {run_id}")
    print(f"Seed                     : {seed_utilizada}")
    print(f"Construtivos             : {', '.join(construtivos_a_executar)}")
    print(f"Variantes janelas        : {', '.join(VARIANTES_JANELAS)}")
    print(f"Instancias ({len(instancias_a_executar)})         : {', '.join(p.name for p in instancias_a_executar)}")

    cfg = ExperimentConfig(
        variantes_janelas=VARIANTES_JANELAS,
        executar_tabu_puro=EXECUTAR_TABU_PURO,
        executar_tabu_hibrido=EXECUTAR_TABU_HIBRIDO,
        executar_alns=EXECUTAR_ALNS,
        enable_run_logs=ENABLE_RUN_LOGS,
        gerar_pdfs_horarios=GERAR_PDFS_HORARIOS,
    )

    # ── Snapshot de configuracao para reprodutibilidade ─────────────────
    # Grava em outputs/experimentos/_consolidado/config_snapshot_ultimo.json um
    # registro completo: args, flags, parametros, hash do commit git,
    # versao do Python, plataforma e SHA-256 das instancias.
    dir_experimentos_base = raiz / "outputs" / "experimentos"
    dir_consolidado = dir_experimentos_base / "_consolidado"
    snapshot = criar_config_snapshot(
        run_id=run_id,
        seed=seed_utilizada,
        args=args,
        raiz=raiz,
        instancias=instancias_a_executar,
        construtivos_a_executar=construtivos_a_executar,
        cli_constants={
            "INSTANCIAS": INSTANCIAS,
            "VARIANTES_JANELAS": VARIANTES_JANELAS,
            "EXECUTAR_GULOSO": EXECUTAR_GULOSO,
            "EXECUTAR_ALEATORIO": EXECUTAR_ALEATORIO,
            "EXECUTAR_FO_GULOSA_CPP": EXECUTAR_FO_GULOSA_CPP,
            "EXECUTAR_FO_ELITE": EXECUTAR_FO_ELITE,
            "EXECUTAR_TABU_PURO": EXECUTAR_TABU_PURO,
            "EXECUTAR_TABU_HIBRIDO": EXECUTAR_TABU_HIBRIDO,
            "EXECUTAR_ALNS": EXECUTAR_ALNS,
            "ENABLE_RUN_LOGS": ENABLE_RUN_LOGS,
            "GERAR_PDFS_HORARIOS": GERAR_PDFS_HORARIOS,
        },
        solver_params={
            "PARAMETROS_TABU": PARAMETROS_TABU,
            "PARAMETROS_ALNS": PARAMETROS_ALNS,
            "PARAMETROS_EXPLOSAO": PARAMETROS_EXPLOSAO,
        },
    )
    path_snapshot = salvar_config_snapshot(snapshot, dir_consolidado / "config_snapshot_ultimo.json")
    print(f"Config snapshot          : {path_snapshot.relative_to(raiz)}")

    todas_linhas: List[dict] = []
    for caminho in instancias_a_executar:
        linhas_inst = run_instance(
            caminho_instancia=caminho,
            run_id=run_id,
            args=args,
            raiz=raiz,
            seed_utilizada=seed_utilizada,
            construtivos_a_executar=construtivos_a_executar,
            config=cfg,
        )
        todas_linhas.extend(linhas_inst)

    # XLSX consolidado cross-instance — apenas no modo lista (>= 2 instancias)
    if args.instancia is None and len(instancias_a_executar) >= 2:
        path_consolidado = exportar_comparativo_instancias(
            linhas=todas_linhas,
            caminho_saida=dir_consolidado / "comparativo_instancias.xlsx",
            construtivos_ativos=construtivos_a_executar,
            variantes_ativas=VARIANTES_JANELAS,
        )
        print(f"\nComparativo consolidado: {path_consolidado}")

    print("\nConcluido.")


if __name__ == "__main__":
    main()
