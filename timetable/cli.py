"""Duas etapas explícitas: preparar os construtivos e melhorar a solução salva."""

from __future__ import annotations

import argparse
from pathlib import Path

from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.utils.run_logger import gerar_run_id


def main(argv=None):
    raiz = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instancia", nargs="?")
    parser.add_argument("--instancia", dest="instancias_cli", action="append")
    parser.add_argument("--config", type=Path, default=raiz / "config" / "experimento.toml")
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
        "--dir-excel", type=Path,
        help="Na etapa alns, salva um Excel final por instância nesta pasta.",
    )
    parser.add_argument("--iters", type=int, help="Orçamento ALNS em iterações.")
    parser.add_argument("--tempo-max-s", type=float, help="Teto de segurança do ALNS.")
    args = parser.parse_args(argv)
    config = carregar_config_experimento(args.config)
    etapa = args.etapa or config["execucao"]["etapa"]
    if args.dir_excel and etapa != "alns":
        parser.error("--dir-excel é exclusivo da etapa alns.")
    if args.construtivos and etapa != "construir":
        parser.error("--construtivos é exclusivo da etapa construir.")
    if not 0 < args.elite <= 1:
        parser.error("--elite deve estar em (0,1].")
    nomes = (
        [n.strip() for n in args.construtivos.split(",")]
        if args.construtivos
        else [n for n in CONSTRUTIVOS if config["construtivos"][n]]
    )
    if not nomes or set(nomes) - set(CONSTRUTIVOS):
        parser.error("Lista de construtivos vazia ou desconhecida.")
    paths = args.instancias_cli or (
        [args.instancia] if args.instancia else config["execucao"]["instancias"]
    )
    if args.dir_excel:
        nomes_excel = [Path(p).stem for p in paths]
        if len(set(nomes_excel)) != len(nomes_excel):
            parser.error("Instâncias com mesmo nome gerariam o mesmo Excel.")
        for nome in nomes_excel:
            if (args.dir_excel / f"{nome}.xlsx").exists():
                parser.error(f"Excel de {nome} já existe; use outra pasta em --dir-excel.")
    if args.solucao_inicial and len(paths) != 1:
        parser.error("--solucao-inicial exige exatamente uma instância.")
    params = config["parametros"]["alns"]
    if args.iters is not None:
        if args.iters < 1:
            parser.error("--iters deve ser positivo.")
        params["iters"] = args.iters
        params["max_iters_sem_melhoria"] = args.iters + 1
    if args.tempo_max_s is not None:
        if args.tempo_max_s <= 0:
            parser.error("--tempo-max-s deve ser positivo.")
        params["tempo_max_s"] = args.tempo_max_s
    dir_iniciais = args.dir_construtivos or config["execucao"]["dir_construtivos"]
    dir_iniciais = Path(dir_iniciais)
    if not dir_iniciais.is_absolute():
        dir_iniciais = raiz / dir_iniciais
    from timetable.evaluation.pesos import carregar_perfil_pesos
    cfg = ExperimentConfig(
        perfil_pesos=carregar_perfil_pesos(),
        etapa=etapa,
        variantes_janelas=config["execucao"]["variantes_janelas"],
        parametros_alns=params,
        dir_construtivos=str(dir_iniciais),
        solucao_inicial=str(args.solucao_inicial) if args.solucao_inicial else None,
    )
    run_id = gerar_run_id(args.seed)
    for path in paths:
        instancia = Path(path)
        if not instancia.is_absolute():
            instancia = raiz / instancia
        resultado = run_instance(
            caminho_instancia=instancia,
            run_id=run_id,
            args=args,
            raiz=raiz,
            seed_utilizada=args.seed,
            construtivos_a_executar=nomes,
            config=cfg,
        )
        if args.dir_excel:
            from timetable.visualization.resultado_excel import exportar_resultado_excel
            arquivo_excel = exportar_resultado_excel(resultado, args.dir_excel)
            print(f"Excel final: {arquivo_excel.resolve()}")
        if resultado.get("execucao_status") == "interrompida":
            raise SystemExit(130)


if __name__ == "__main__":
    main()
