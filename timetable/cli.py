"""
timetable.cli
=============

Ponto de entrada do projeto de tabela-horario.

Executa o pipeline completo (parsing -> construtivos -> melhoria -> exportacoes)
para uma ou varias instancias.

Configuracao
------------
A configuracao de execucao vive em ``config/experimento.toml`` (instancias,
construtivos, ALNS, overrides de parametros de solver). Ordem de precedencia:

    defaults do codigo  <  arquivo TOML  <  argumentos de CLI

  - Sem argumento posicional: executa para todas as instancias configuradas.
  - Com argumento posicional: executa apenas para a instancia informada
    (modo override, util para testes rapidos).

Layout de saidas (outputs/):
  outputs/
    config_snapshot_ultimo.json     # snapshot de configuracao do ultimo run
    instancias/<nome_instancia>/    # artefatos POR instancia
        horarios.xlsx               # grades + aba "Analise FO"
        analise_fo.pdf
        horarios_por_sala.pdf
        grades_curriculos.pdf
        grades_professores.pdf
    logs/runs/                      # 1 JSON por (run x instancia), com retencao
    visualizacao_construcao/        # opcional (--visualizar-construcao)

Exemplos:
    python -m timetable.cli                                   # config padrao
    python -m timetable.cli data/instances/ALG_20232.txt      # so essa instancia
    python -m timetable.cli --seed 123                        # seed alternativa
    python -m timetable.cli --config meu_experimento.toml     # outro TOML
    python -m timetable.cli --instancia data/instances/toy_UFES.ctt \
        --alns-variante proposto --alns-modo focado           # overrides de CLI
    python -m timetable.cli --construtivos guloso_restricao_mrv_lcv,fo_elite

Parametros default de Tabu/ALNS ficam em timetable/solver/config.py; overrides
parciais podem ser declarados nas tabelas [parametros.*] do TOML.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.solver.config import PARAMETROS_EXPLOSAO
from timetable.utils.config_snapshot import criar_config_snapshot, salvar_config_snapshot
from timetable.utils.logging_setup import setup_logging
from timetable.utils.random_utils import configurar_seed
from timetable.utils.run_logger import gerar_run_id

# Ordem canonica dos construtivos (tambem define a ordem de execucao padrao).
_CONSTRUTIVOS_CONHECIDOS: List[str] = [
    "guloso_restricao_mrv_lcv",
    "aleatorio",
    "fo_gulosa_cpp",
    "fo_elite",
]

# Caminho default do arquivo de configuracao (relativo a raiz do projeto).
_CONFIG_PADRAO_REL = Path("config") / "experimento.toml"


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
            "Se omitido, executa todas as instancias configuradas."
        ),
    )
    parser.add_argument(
        "--config",
        default=None,
        metavar="PATH",
        help=(
            "Arquivo TOML de configuracao do experimento. "
            f"Padrao: {_CONFIG_PADRAO_REL} (se existir; senao, defaults do codigo)."
        ),
    )
    parser.add_argument(
        "--instancia",
        dest="instancias_cli",
        action="append",
        default=None,
        metavar="PATH",
        help=(
            "Restringe a execucao a esta instancia (repetivel: use varias vezes "
            "para executar um subconjunto). Sobrepoe a lista do TOML."
        ),
    )
    parser.add_argument(
        "--construtivos",
        default=None,
        metavar="NOME1,NOME2",
        help=(
            "Lista de construtivos a executar, separados por virgula. "
            f"Nomes validos: {', '.join(_CONSTRUTIVOS_CONHECIDOS)}. "
            "Sobrepoe as flags do TOML."
        ),
    )
    parser.add_argument(
        "--alns-variante",
        default=None,
        # SBPO desvinculado (2026-08-12): "sbpo" e "ambos" removidos das opcoes.
        choices=["proposto", "nenhum"],
        help=(
            "Implementacao de ALNS a executar ('nenhum' desliga o ALNS). "
            "Sobrepoe o TOML. NOTA: 'sbpo' e 'ambos' estao desativados desde "
            "2026-08-12 (ver timetable/solver/base.py)."
        ),
    )
    parser.add_argument(
        "--alns-modo",
        default=None,
        choices=["todos", "focado", "unico"],
        help="Distribuicao do ALNS entre construtivos. Sobrepoe o TOML.",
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


def _resolver_arquivo_config(args: argparse.Namespace, raiz: Path) -> Optional[Path]:
    """
    Resolve o TOML de configuracao: ``--config`` explicito tem prioridade;
    sem ele, usa ``config/experimento.toml`` se existir; senao, ``None``
    (somente defaults do codigo).
    """
    if args.config is not None:
        p = Path(args.config).expanduser()
        if not p.is_absolute():
            # Tenta relativo ao cwd; se nao existir, relativo a raiz do projeto.
            p = p.resolve() if p.exists() else (raiz / p).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Arquivo de configuracao nao encontrado: {p}")
        return p
    padrao = raiz / _CONFIG_PADRAO_REL
    return padrao if padrao.exists() else None


def _aplicar_overrides_cli(config: Dict[str, Any], args: argparse.Namespace) -> Dict[str, Any]:
    """
    Aplica os argumentos de CLI por cima da configuracao efetiva (defaults do
    codigo + TOML), devolvendo um dict com os overrides aplicados (para
    registro no snapshot).
    """
    overrides: Dict[str, Any] = {}

    if args.alns_variante is not None:
        if args.alns_variante == "nenhum":
            config["alns"]["executar"] = False
        else:
            config["alns"]["executar"] = True
            config["alns"]["variante"] = args.alns_variante
        overrides["alns_variante"] = args.alns_variante

    if args.alns_modo is not None:
        config["alns"]["modo"] = args.alns_modo
        overrides["alns_modo"] = args.alns_modo

    if args.construtivos is not None:
        nomes = [n.strip() for n in args.construtivos.split(",") if n.strip()]
        invalidos = [n for n in nomes if n not in _CONSTRUTIVOS_CONHECIDOS]
        if invalidos:
            raise ValueError(
                f"Construtivo(s) desconhecido(s) em --construtivos: {', '.join(invalidos)}. "
                f"Validos: {', '.join(_CONSTRUTIVOS_CONHECIDOS)}."
            )
        config["construtivos"] = {n: (n in nomes) for n in _CONSTRUTIVOS_CONHECIDOS}
        overrides["construtivos"] = nomes

    if args.instancias_cli:
        config["execucao"]["instancias"] = list(args.instancias_cli)
        overrides["instancias"] = list(args.instancias_cli)

    return overrides


def _construtivos_ativos(config: Dict[str, Any]) -> List[str]:
    flags = config["construtivos"]
    ativos = [n for n in _CONSTRUTIVOS_CONHECIDOS if flags.get(n)]
    if not ativos:
        raise RuntimeError(
            "Nenhum construtivo habilitado. Ative ao menos um na secao "
            "[construtivos] do TOML ou via --construtivos."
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

    # ── Carga da configuracao: defaults < TOML < CLI ────────────────────
    path_config = _resolver_arquivo_config(args, raiz)
    config = carregar_config_experimento(path_config)
    overrides_cli = _aplicar_overrides_cli(config, args)

    exec_cfg = config["execucao"]
    alns_cfg = config["alns"]
    parametros = config["parametros"]

    variantes_janelas: List[str] = list(exec_cfg["variantes_janelas"])
    executar_alns: bool = bool(alns_cfg["executar"])
    alns_modo: str = str(alns_cfg["modo"]).lower().strip()
    # Alias de compatibilidade: "atual" (nome antigo) -> "proposto".
    alns_variante: str = str(alns_cfg["variante"]).lower().strip()
    if alns_variante == "atual":
        alns_variante = "proposto"

    if alns_modo not in ("todos", "focado", "unico"):
        raise ValueError(
            f"alns.modo deve ser 'todos', 'focado' ou 'unico'; recebido: {alns_cfg['modo']!r}."
        )
    # SBPO desvinculado (2026-08-12) — mensagem explicita em vez de KeyError.
    if alns_variante in ("sbpo", "ambos"):
        raise ValueError(
            f"alns.variante = {alns_cfg['variante']!r} esta DESATIVADO desde 2026-08-12. "
            "O ALNS-SBPO foi desvinculado da producao (registro SOLVERS) enquanto a "
            "campanha de sintonia do ALNS proposto esta em andamento. O codigo do solver "
            "nao foi removido: veja as instrucoes de reativacao no bloco 'ALNS-SBPO "
            "desvinculado' em timetable/solver/base.py. Use 'proposto'."
        )
    if alns_variante != "proposto":
        raise ValueError(
            f"alns.variante deve ser 'proposto' ('atual' aceito como alias); "
            f"recebido: {alns_cfg['variante']!r}."
        )

    # Tabu desvinculado (2026-08-12) — mensagem explicita em vez de KeyError.
    _tabu_ligados = [
        chave
        for chave in ("executar_tabu_puro", "executar_tabu_hibrido")
        if bool(exec_cfg[chave])
    ]
    if _tabu_ligados:
        raise ValueError(
            f"{' e '.join(_tabu_ligados)} = true, mas a Busca Tabu esta DESATIVADA "
            "desde 2026-08-12. Ela foi desvinculada da producao (registro SOLVERS) "
            "enquanto a campanha de sintonia do ALNS proposto esta em andamento. "
            "O codigo do solver nao foi removido: veja as instrucoes de reativacao "
            "no bloco 'Solvers desvinculados da producao' em timetable/solver/base.py. "
            "Mantenha ambas as flags como false em config/experimento.toml."
        )

    construtivos_a_executar = _construtivos_ativos(config)
    seed_utilizada = configurar_seed(seed=args.seed)
    run_id = gerar_run_id(seed_utilizada)

    # Modo override (1 instancia posicional) vs modo lista (config).
    if args.instancia is not None:
        instancias_a_executar = [_resolver_caminho_instancia(args.instancia, raiz)]
    else:
        instancias_a_executar = [
            _resolver_caminho_instancia(s, raiz) for s in exec_cfg["instancias"]
        ]

    print("--- PIPELINE EXPERIMENTAL ---")
    print(f"Run ID                   : {run_id}")
    print(f"Seed                     : {seed_utilizada}")
    print(f"Config                   : {path_config if path_config else '(defaults do codigo)'}")
    print(f"Construtivos             : {', '.join(construtivos_a_executar)}")
    print(f"Variantes janelas        : {', '.join(variantes_janelas)}")
    print(
        f"ALNS                     : {'ligado' if executar_alns else 'desligado'} "
        f"(modo={alns_modo}, variante={alns_variante})"
    )
    print(
        f"Instancias ({len(instancias_a_executar)})         : "
        f"{', '.join(p.name for p in instancias_a_executar)}"
    )

    cfg = ExperimentConfig(
        variantes_janelas=variantes_janelas,
        executar_tabu_puro=bool(exec_cfg["executar_tabu_puro"]),
        executar_tabu_hibrido=bool(exec_cfg["executar_tabu_hibrido"]),
        executar_alns=executar_alns,
        enable_run_logs=bool(exec_cfg["enable_run_logs"]),
        gerar_xlsx_horarios=bool(exec_cfg["gerar_xlsx_horarios"]),
        alns_modo=alns_modo,
        alns_variante=alns_variante,
        parametros_tabu=parametros["tabu"],
        parametros_alns=parametros["alns"],
        parametros_alns_sbpo=parametros["alns_sbpo"],
    )

    # ── Snapshot de configuracao para reprodutibilidade ─────────────────
    # Grava em outputs/config_snapshot_ultimo.json um registro completo da
    # CONFIG EFETIVA (defaults + TOML + overrides de CLI): args, flags,
    # parametros mesclados, hash do commit git, versao do Python,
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
            # Config efetiva (mantem os nomes historicos p/ comparabilidade
            # entre snapshots antigos e novos).
            "INSTANCIAS": exec_cfg["instancias"],
            "VARIANTES_JANELAS": variantes_janelas,
            "EXECUTAR_GULOSO_RESTRICAO_MRV_LCV": config["construtivos"][
                "guloso_restricao_mrv_lcv"
            ],
            "EXECUTAR_ALEATORIO": config["construtivos"]["aleatorio"],
            "EXECUTAR_FO_GULOSA_CPP": config["construtivos"]["fo_gulosa_cpp"],
            "EXECUTAR_FO_ELITE": config["construtivos"]["fo_elite"],
            "EXECUTAR_TABU_PURO": exec_cfg["executar_tabu_puro"],
            "EXECUTAR_TABU_HIBRIDO": exec_cfg["executar_tabu_hibrido"],
            "EXECUTAR_ALNS": executar_alns,
            "ALNS_MODO": alns_modo,
            "ALNS_VARIANTE": alns_variante,
            "ENABLE_RUN_LOGS": exec_cfg["enable_run_logs"],
            "GERAR_XLSX_HORARIOS": exec_cfg["gerar_xlsx_horarios"],
        },
        solver_params={
            # Parametros EFETIVOS (defaults de solver/config.py + overrides
            # das tabelas [parametros.*] do TOML).
            "PARAMETROS_TABU": parametros["tabu"],
            "PARAMETROS_ALNS": parametros["alns"],
            "PARAMETROS_ALNS_SBPO": parametros["alns_sbpo"],
            "PARAMETROS_EXPLOSAO": PARAMETROS_EXPLOSAO,
        },
        extra={
            "config_toml": {
                "arquivo": config["origem"],
                "overrides_parametros": config["overrides_parametros"],
            },
            "overrides_cli": overrides_cli,
        },
    )
    path_snapshot = salvar_config_snapshot(snapshot, dir_outputs / "config_snapshot_ultimo.json")
    print(f"Config snapshot          : {path_snapshot.relative_to(raiz)}")

    t_inicio_total = time.perf_counter()

    for caminho in instancias_a_executar:
        run_instance(
            caminho_instancia=caminho,
            run_id=run_id,
            args=args,
            raiz=raiz,
            seed_utilizada=seed_utilizada,
            construtivos_a_executar=construtivos_a_executar,
            config=cfg,
        )

    tempo_total_min = (time.perf_counter() - t_inicio_total) / 60
    alns_desc = f"ALNS={alns_modo}" if executar_alns else "ALNS=desligado"
    print(
        f"\nInstâncias: {', '.join(p.name for p in instancias_a_executar)} | "
        f"Variantes: {', '.join(variantes_janelas)} | {alns_desc}"
    )
    print(f"Tempo total: {tempo_total_min:.1f} min")

    print("\nConcluido.")


if __name__ == "__main__":
    main()
