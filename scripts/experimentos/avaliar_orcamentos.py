"""Avaliações pareadas de orçamento, sempre a partir da mesma inicial salva."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.utils.run_logger import gerar_run_id


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancias", nargs="+", required=True)
    parser.add_argument("--sementes", nargs="+", type=int, default=[42, 43, 44])
    parser.add_argument("--orcamentos", nargs="+", type=int, default=[740, 1500])
    parser.add_argument("--teto-s", type=float, default=3600)
    parser.add_argument("--config", type=Path, default=RAIZ / "config" / "ufes" / "experimento.toml")
    args = parser.parse_args(argv)
    if any(i < 1 for i in args.orcamentos) or args.teto_s <= 0:
        parser.error("Orçamentos e teto devem ser positivos.")
    config = carregar_config_experimento(args.config)
    params = config["parametros"]["alns"]
    dir_iniciais = Path(config["execucao"]["dir_construtivos"])
    if not dir_iniciais.is_absolute():
        dir_iniciais = RAIZ / dir_iniciais
    campanha = gerar_run_id(0)
    for instancia in args.instancias:
        path = Path(instancia)
        if not path.is_absolute():
            path = RAIZ / path
        for seed in args.sementes:
            for iters in args.orcamentos:
                p = {
                    **params,
                    "iters": iters,
                    "max_iters_sem_melhoria": iters + 1,
                    "tempo_max_s": args.teto_s,
                }
                run_instance(
                    caminho_instancia=path,
                    run_id=f"{campanha}_s{seed}_i{iters}",
                    args=args,
                    raiz=RAIZ,
                    seed_utilizada=seed,
                    construtivos_a_executar=list(CONSTRUTIVOS),
                    config=ExperimentConfig(parametros_alns=p, dir_construtivos=str(dir_iniciais)),
                )


if __name__ == "__main__":
    main()
