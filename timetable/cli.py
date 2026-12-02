"""Seleção de problema/método; ALNS com inicial salva ou BRKGA com população própria."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any

from timetable.core.caminhos import caminho_projeto
from timetable.experiments.catalogo import caminho_output
from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.execucao_ufes import executar
from timetable.experiments.revisoes import conferir_entrada, raiz_dados, relancar
from timetable.experiments.runner import ExperimentConfig

RAIZ_SAIDAS = raiz_dados()


def _parser_ufes(raiz: Path) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metodo", choices=["alns", "brkga", "milp", "cplex"], default="alns")
    parser.add_argument(
        "--problema",
        choices=["ufes", "itc", "itc2007_cbctt"],
        default="ufes",
        help="UFES por padrão; ITC usa configuração e operadores próprios.",
    )
    parser.add_argument("instancia", nargs="?")
    parser.add_argument("--instancia", dest="instancias_cli", action="append")
    parser.add_argument(
        "--config", type=Path, default=raiz / "config" / "ufes" / "experimento.toml"
    )
    parser.add_argument("--etapa", choices=["construir", "alns"])
    parser.add_argument("--seed", type=int, default=42, help="Semente da etapa executada.")
    parser.add_argument("--elite", type=float, default=0.5)
    parser.add_argument(
        "--construtivos", help="Lista separada por vírgulas; somente na construção."
    )
    parser.add_argument(
        "--solucao-inicial", type=Path, help="Arquivo explícito, para uma instância."
    )
    parser.add_argument("--dir-construtivos", type=Path)
    parser.add_argument(
        "--seed-construcao",
        type=int,
        help="Semente esperada na inicial salva; independente da semente ALNS.",
    )
    parser.add_argument(
        "--excel",
        action="store_true",
        help="Exporta Excel dentro da mesma área de saída do teste/campanha.",
    )
    parser.add_argument(
        "--dir-excel",
        type=Path,
        help="Na etapa alns, salva um Excel final por instância nesta pasta.",
    )
    parser.add_argument(
        "--criterio-parada",
        choices=["tempo", "iteracoes"],
        default="tempo",
        help="Tempo por padrão; iterações somente para controles explícitos.",
    )
    parser.add_argument(
        "--iters",
        type=int,
        help="Horizonte térmico; só limita a busca com --criterio-parada iteracoes.",
    )
    parser.add_argument("--tempo-max-s", type=float, help="Orçamento de busca ALNS em segundos.")
    parser.add_argument(
        "--preservar",
        metavar="NOME",
        help="Preserva campanha com plano e classificação automática de conclusão.",
    )
    parser.add_argument(
        "--perfil-saida",
        choices=["compacto", "diagnostico"],
        default="compacto",
        help="Diagnóstico conserva a trajetória integral.",
    )
    return parser


def _instancias(
    args: argparse.Namespace, padrao: list[str], parser: argparse.ArgumentParser
) -> list[Path]:
    paths = args.instancias_cli or ([args.instancia] if args.instancia else padrao)
    nomes = [Path(p).stem for p in paths]
    repetidos = len(set(nomes)) != len(nomes)
    if args.dir_excel:
        if repetidos:
            parser.error("Instâncias com mesmo nome gerariam o mesmo Excel.")
        for nome in nomes:
            if (args.dir_excel / f"ALNS_{nome}.xlsx").exists():
                parser.error(f"Excel de {nome} já existe; use outra pasta em --dir-excel.")
    if args.solucao_inicial and len(paths) != 1:
        parser.error("--solucao-inicial exige exatamente uma instância.")
    if repetidos:
        parser.error("As instâncias devem ter nomes únicos na mesma execução.")
    return [caminho_projeto(p) for p in paths]


def _ajustar_orcamento(
    args: argparse.Namespace, params: dict[str, Any], parser: argparse.ArgumentParser
) -> None:
    if args.iters is not None:
        if args.iters < 1:
            parser.error("--iters deve ser positivo.")
        params["iters"] = args.iters
    # Os fluxos da CLI não encerram por ausência de melhoria.
    params["max_iters_sem_melhoria"] = None
    if args.tempo_max_s is not None:
        if not math.isfinite(args.tempo_max_s) or args.tempo_max_s <= 0:
            parser.error("--tempo-max-s deve ser positivo.")
        params["tempo_max_s"] = args.tempo_max_s
    if args.criterio_parada == "tempo" and (
        params["tempo_max_s"] is None
        or not math.isfinite(params["tempo_max_s"])
        or params["tempo_max_s"] <= 0
    ):
        parser.error("O critério tempo exige orçamento positivo e finito.")


def _executar_ufes(argv: list[str], raiz: Path) -> None:
    parser = _parser_ufes(raiz)
    args = parser.parse_args(argv)
    retorno = relancar(raiz, ["-m", "timetable.cli", *argv], preservar=bool(args.preservar))
    if retorno is not None:
        if retorno:
            raise SystemExit(retorno)
        return
    if args.preservar:
        conferir_entrada(raiz, args.config)
    config = carregar_config_experimento(args.config)
    etapa = args.etapa or config["execucao"]["etapa"]
    if (args.dir_excel or args.excel) and etapa != "alns":
        parser.error("--dir-excel é exclusivo da etapa alns.")
    if args.dir_excel and args.excel:
        parser.error("Use --excel ou --dir-excel, não ambos.")
    if args.construtivos and etapa != "construir":
        parser.error("--construtivos é exclusivo da etapa construir.")
    if not 0 < args.elite <= 1:
        parser.error("--elite deve estar em (0,1].")
    nomes = (
        [n.strip() for n in args.construtivos.split(",")]
        if args.construtivos
        else [n for n in CONSTRUTIVOS if config["construtivos"].get(n)]
    )
    if not nomes or set(nomes) - set(CONSTRUTIVOS):
        parser.error("Lista de construtivos vazia ou desconhecida.")
    entradas = _instancias(args, config["execucao"]["instancias"], parser)
    params = config["parametros"]["alns"]
    _ajustar_orcamento(args, params, parser)
    diretorio = args.dir_construtivos or config["execucao"]["dir_construtivos"]
    if diretorio is None:
        parser.error("Informe dir_construtivos na configuração ou use --dir-construtivos.")
    dir_iniciais = caminho_output(raiz / diretorio)
    if args.solucao_inicial:
        args.solucao_inicial = caminho_output(args.solucao_inicial)
    cfg = ExperimentConfig(
        etapa=etapa,
        variantes_janelas=config["execucao"]["variantes_janelas"],
        criterio_parada=args.criterio_parada,
        parametros_alns=params,
        construcao_exclusiva=True,
        perfil_armazenamento=args.perfil_saida,
        seed_construcao_esperada=(
            args.seed_construcao
            if args.seed_construcao is not None
            else config["execucao"]["seed_construcao"]
        ),
        manifesto_iniciais_obrigatorio=config["execucao"]["manifesto_iniciais_obrigatorio"],
    )
    destino = executar(
        args, cfg, entradas, nomes, dir_iniciais=dir_iniciais, raiz=raiz, raiz_saidas=RAIZ_SAIDAS
    )
    print(f"Saída {'preservada' if args.preservar else 'substituível'}: {destino}")


def main(argv: list[str] | None = None) -> None:
    if argv is None:
        argv = sys.argv[1:]
    seletor = argparse.ArgumentParser(add_help=False)
    seletor.add_argument("--problema", choices=["ufes", "itc", "itc2007_cbctt"], default="ufes")
    # "cplex" é o nome anterior do método MILP e equivale a --metodo milp --solver cplex.
    seletor.add_argument("--metodo", choices=["alns", "brkga", "milp", "cplex"], default="alns")
    escolha, argumentos = seletor.parse_known_args(argv)
    if escolha.metodo in {"milp", "cplex"}:
        if escolha.problema != "ufes":
            seletor.error("MILP (CPLEX/HiGHS/GLPK) está implementado somente para UFES")
        from timetable.experiments.cplex_cli import main as main_milp

        return main_milp(argumentos, metodo=escolha.metodo)
    if escolha.metodo == "brkga":
        from timetable.experiments.brkga_cli import main as main_brkga

        return main_brkga(escolha.problema, argumentos)
    if escolha.problema != "ufes":
        from timetable.experiments.itc_cli import main as main_itc

        return main_itc(argumentos)
    _executar_ufes(argv, Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    main()
