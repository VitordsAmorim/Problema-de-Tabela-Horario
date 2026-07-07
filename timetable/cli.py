"""
timetable.cli
=============

Ponto de entrada do projeto de tabela-horario.

Executa o pipeline completo (parsing -> construtivos -> melhoria -> exportacoes)
para uma ou varias instancias.

  - Sem argumento posicional: executa para todas as instancias listadas em
    INSTANCIAS (constante no topo deste arquivo) e ao final gera o arquivo
    consolidado outputs/comparativo_instancias.xlsx.
  - Com argumento posicional: executa apenas para a instancia informada
    (modo override, util para testes rapidos). Nesse modo o XLSX consolidado
    nao e gerado (so faz sentido com varias instancias).

Layout de saidas (outputs/):
  outputs/
    comparativo_instancias.xlsx     # cross-instance (multi-instancia)
    config_snapshot_ultimo.json     # snapshot de configuracao do ultimo run
    instancias/<nome_instancia>/    # artefatos POR instancia
        experimento.xlsx            # detalhe da execucao (multiplas abas)
        horarios.xlsx               # grades + aba "Analise FO"
        analise_fo.pdf
        horarios_por_sala.pdf
        grades_curriculos.pdf
        grades_professores.pdf
    logs/runs/                      # 1 JSON por (run x instancia), com retencao
    visualizacao_construcao/        # opcional (--visualizar-construcao)

Exemplos:
    python -m timetable.cli                                   # todas em INSTANCIAS
    python -m timetable.cli data/instances/ALG_20232.txt      # so essa instancia
    python -m timetable.cli --seed 123                        # todas, seed 123

Construtivos e algoritmos de melhoria: ver flags EXECUTAR_* no topo.
Parametros de Tabu/ALNS ficam em timetable/solver/config.py.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import List

from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.solver.config import (
    PARAMETROS_ALNS,
    PARAMETROS_ALNS_SBPO,
    PARAMETROS_EXPLOSAO,
    PARAMETROS_TABU,
)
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
# DECISAO (com orientador): usar SOMENTE a v3 como formulacao padrao
# (ver CHANGELOG "Janelas do professor" e Excel aba "Qual atende").
# Para reativar as tres, use: ["v1", "v2", "v3"].
VARIANTES_JANELAS: List[str] = ["v3"]  # v1/v2 desativadas por ora

# Construtivos (True/False)
EXECUTAR_GULOSO_RESTRICAO_MRV_LCV = True  # guloso orientado por restricao (MRV+LCV, det.)
EXECUTAR_ALEATORIO = True
EXECUTAR_FO_GULOSA_CPP = True
EXECUTAR_FO_ELITE = True

# Algoritmos de melhoria — desativados por padrao (parametros em solver/config.py)
EXECUTAR_TABU_PURO = False
EXECUTAR_TABU_HIBRIDO = False
EXECUTAR_ALNS = True  # ALNS habilitado nas rodadas comparativas

# Qual implementacao de ALNS ativar quando EXECUTAR_ALNS=True:
#   "proposto" -> ALNS proposto do projeto (timetable/solver/alns.py).
#                 ("atual" e aceito como ALIAS de compatibilidade -> "proposto".)
#   "sbpo"     -> ALNS fiel ao artigo SBPO 2024 (timetable/solver/alns_sbpo.py).
#   "ambos"    -> roda OS DOIS a partir da MESMA solucao construtiva e gera um
#                 comparativo automatico por instancia
#                 (outputs/instancias/<inst>/comparativo_alns_metodos.xlsx).
#                 Dobra o tempo de execucao do ALNS. Nesse modo o exportador
#                 canonico (linhas/PDF pos-ALNS) usa o resultado do "sbpo".
# Por padrao "proposto": a chamada ao ALNS-SBPO fica DESATIVADA (preservada no
# runner para comparacao futura). Parametros: PARAMETROS_ALNS em solver/config.py
# (variante proposto) e PARAMETROS_ALNS_SBPO (variante sbpo).
ALNS_VARIANTE: str = "proposto"

# Como distribuir as rodadas ALNS entre construtivos quando EXECUTAR_ALNS=True:
#   "todos"  → roda ALNS em cada par (variante x construtivo). Mais completo,
#              gera 3 x 4 = 12 rodadas ALNS por instancia.
#   "focado" → roda ALNS apenas no MELHOR construtivo de cada variante (3
#              rodadas por instancia). Criterio: hard_ok primeiro, depois
#              menos nao_alocadas, depois menor FO.
#   "unico"  → roda ALNS apenas no melhor par global (1 rodada por instancia).
#              Criterio: hard_ok primeiro, depois menos nao_alocadas, depois
#              menor FO. Mais rapido; util durante desenvolvimento.
ALNS_MODO: str = "unico"

# Logs e exportacoes
ENABLE_RUN_LOGS = True  # Salva 1 JSON por instancia em outputs/logs/runs/
GERAR_PDFS_HORARIOS = True  # PDFs/XLSX de horarios, grades e analise_fo (por instancia)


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
    parser.add_argument(
        "--seed", type=int, default=42, help="Seed para reprodutibilidade. Padrao: 42."
    )
    parser.add_argument(
        "--elite",
        type=float,
        default=0.5,
        metavar="FRAC",
        help="Percentual de elite para fo_elite (0 < elite <= 1). Padrao: 0.5.",
    )
    parser.add_argument(
        "--visualizar-construcao",
        action="store_true",
        default=False,
        help="Captura snapshots e gera HTML navegavel para fo_gulosa_cpp.",
    )
    parser.add_argument(
        "--dir-visual",
        default=None,
        metavar="DIR",
        help="Diretorio para snapshots/HTML. Padrao: outputs/visualizacao_construcao/.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Nivel minimo de log emitido. Padrao: INFO.",
    )
    return parser.parse_args()


def _construtivos_ativos() -> List[str]:
    pares = [
        ("guloso_restricao_mrv_lcv", EXECUTAR_GULOSO_RESTRICAO_MRV_LCV),
        ("aleatorio", EXECUTAR_ALEATORIO),
        ("fo_gulosa_cpp", EXECUTAR_FO_GULOSA_CPP),
        ("fo_elite", EXECUTAR_FO_ELITE),
    ]
    ativos = [n for n, f in pares if f]
    if not ativos:
        raise RuntimeError(
            "Nenhum construtivo habilitado. Ative ao menos um EXECUTAR_* no topo de cli.py."
        )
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
    seed_utilizada = configurar_seed(seed=args.seed)
    run_id = gerar_run_id(seed_utilizada)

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
    # Alias de compatibilidade: "atual" (nome antigo) -> "proposto".
    _alns_variante = ALNS_VARIANTE.lower().strip()
    if _alns_variante == "atual":
        _alns_variante = "proposto"

    print(
        f"ALNS                     : {'ligado' if EXECUTAR_ALNS else 'desligado'} (modo={ALNS_MODO}, variante={_alns_variante})"
    )
    print(
        f"Instancias ({len(instancias_a_executar)})         : {', '.join(p.name for p in instancias_a_executar)}"
    )

    if ALNS_MODO.lower().strip() not in ("todos", "focado", "unico"):
        raise ValueError(
            f"ALNS_MODO deve ser 'todos', 'focado' ou 'unico' (em cli.py); recebido: {ALNS_MODO!r}."
        )

    if _alns_variante not in ("sbpo", "proposto", "ambos"):
        raise ValueError(
            f"ALNS_VARIANTE deve ser 'sbpo', 'proposto' ou 'ambos' (em cli.py; "
            f"'atual' aceito como alias); recebido: {ALNS_VARIANTE!r}."
        )

    cfg = ExperimentConfig(
        variantes_janelas=VARIANTES_JANELAS,
        executar_tabu_puro=EXECUTAR_TABU_PURO,
        executar_tabu_hibrido=EXECUTAR_TABU_HIBRIDO,
        executar_alns=EXECUTAR_ALNS,
        enable_run_logs=ENABLE_RUN_LOGS,
        gerar_pdfs_horarios=GERAR_PDFS_HORARIOS,
        alns_modo=ALNS_MODO.lower().strip(),
        alns_variante=_alns_variante,
    )

    # ── Snapshot de configuracao para reprodutibilidade ─────────────────
    # Grava em outputs/config_snapshot_ultimo.json um registro completo:
    # args, flags, parametros, hash do commit git, versao do Python,
    # plataforma e SHA-256 das instancias.
    dir_outputs = raiz / "outputs"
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
            "EXECUTAR_GULOSO_RESTRICAO_MRV_LCV": EXECUTAR_GULOSO_RESTRICAO_MRV_LCV,
            "EXECUTAR_ALEATORIO": EXECUTAR_ALEATORIO,
            "EXECUTAR_FO_GULOSA_CPP": EXECUTAR_FO_GULOSA_CPP,
            "EXECUTAR_FO_ELITE": EXECUTAR_FO_ELITE,
            "EXECUTAR_TABU_PURO": EXECUTAR_TABU_PURO,
            "EXECUTAR_TABU_HIBRIDO": EXECUTAR_TABU_HIBRIDO,
            "EXECUTAR_ALNS": EXECUTAR_ALNS,
            "ALNS_MODO": ALNS_MODO,
            "ALNS_VARIANTE": ALNS_VARIANTE,
            "ENABLE_RUN_LOGS": ENABLE_RUN_LOGS,
            "GERAR_PDFS_HORARIOS": GERAR_PDFS_HORARIOS,
        },
        solver_params={
            "PARAMETROS_TABU": PARAMETROS_TABU,
            "PARAMETROS_ALNS": PARAMETROS_ALNS,
            "PARAMETROS_ALNS_SBPO": PARAMETROS_ALNS_SBPO,
            "PARAMETROS_EXPLOSAO": PARAMETROS_EXPLOSAO,
        },
    )
    path_snapshot = salvar_config_snapshot(snapshot, dir_outputs / "config_snapshot_ultimo.json")
    print(f"Config snapshot          : {path_snapshot.relative_to(raiz)}")

    t_inicio_total = time.perf_counter()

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
            caminho_saida=dir_outputs / "comparativo_instancias.xlsx",
            construtivos_ativos=construtivos_a_executar,
            variantes_ativas=VARIANTES_JANELAS,
        )
        print(f"\nComparativo consolidado: {path_consolidado}")

    tempo_total_min = (time.perf_counter() - t_inicio_total) / 60
    alns_desc = f"ALNS={ALNS_MODO}" if EXECUTAR_ALNS else "ALNS=desligado"
    print(
        f"\nInstâncias: {', '.join(p.name for p in instancias_a_executar)} | Variantes: {', '.join(VARIANTES_JANELAS)} | {alns_desc}"
    )
    print(f"Tempo total: {tempo_total_min:.1f} min")

    print("\nConcluido.")


if __name__ == "__main__":
    main()
