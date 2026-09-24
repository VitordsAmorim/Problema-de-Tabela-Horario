"""Avaliações pareadas de orçamento, sempre a partir da mesma inicial salva."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.core.caminhos import caminho_projeto  # noqa: E402
from timetable.experiments.armazenamento import (  # noqa: E402
    area_preservada,
    area_teste,
    caminho_teste,
)
from timetable.experiments.catalogo import (  # noqa: E402
    caminho_output,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.config_io import carregar_config_experimento  # noqa: E402
from timetable.experiments.iniciais import congelar_iniciais  # noqa: E402
from timetable.experiments.protocolo import congelar_protocolo_cli  # noqa: E402
from timetable.experiments.registros import consolidar_registros  # noqa: E402
from timetable.experiments.revisoes import raiz_dados, relancar  # noqa: E402
from timetable.experiments.runner import ExperimentConfig, run_instance  # noqa: E402
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instancias", nargs="+", required=True)
    parser.add_argument("--sementes", nargs="+", type=int, default=[42, 43, 44])
    parser.add_argument("--orcamentos", nargs="+", type=int, default=[740, 1500])
    parser.add_argument("--teto-s", type=float, default=3600)
    parser.add_argument("--config", type=Path, default=RAIZ / "config" / "ufes" / "experimento.toml")
    parser.add_argument("--preservar", metavar="NOME",
                        help="Preserva uma campanha de sensibilidade; padrão reutiliza teste.")
    args = parser.parse_args(argv)
    retorno = relancar(RAIZ, ["scripts/experimentos/avaliar_orcamentos.py",
                             *(argv if argv is not None else sys.argv[1:])],
                       preservar=bool(args.preservar))
    if retorno is not None:
        raise SystemExit(retorno)
    if args.preservar:
        from timetable.experiments.revisoes import conferir_entrada
        conferir_entrada(RAIZ, args.config)
    if any(i < 1 for i in args.orcamentos) or not math.isfinite(args.teto_s) or args.teto_s <= 0:
        parser.error("Orçamentos e teto devem ser positivos.")
    if (len(set(args.sementes)) != len(args.sementes)
            or len(set(args.orcamentos)) != len(args.orcamentos)):
        parser.error("Não repita sementes ou orçamentos.")
    instancias = [caminho_projeto(p, raiz=RAIZ) for p in args.instancias]
    if len({p.stem for p in instancias}) != len(instancias):
        parser.error("As instâncias devem ter nomes únicos.")
    config = carregar_config_experimento(args.config)
    params = config["parametros"]["alns"]
    dir_iniciais = Path(config["execucao"]["dir_construtivos"])
    if not dir_iniciais.is_absolute():
        dir_iniciais = RAIZ / dir_iniciais
    dir_iniciais = caminho_output(dir_iniciais)
    tarefas = [
        {"id": f"{path.stem}:s{seed}:i{iters}", "instancia": path.stem,
         "seed_alns": seed, "iters": iters, "grupo": f"iters_{iters}"}
        for path in instancias for seed in args.sementes for iters in args.orcamentos
    ]
    area = (area_preservada(
        raiz_dados(), args.preservar, finalidade="sensibilidade", tarefas=tarefas,
        metadados={"estudo": "orcamentos", "parametros_base": params, "teto_s": args.teto_s,
                   "seed_construcao": config["execucao"]["seed_construcao"]},
    ) if args.preservar else area_teste(raiz_dados(), "orcamentos", finalidade="desempenho"))
    perfil_pesos = carregar_perfil_pesos(RAIZ / "config/ufes/pesos_soft.toml")
    with area as destino:
        if args.preservar:
            congelar_protocolo_cli(destino, RAIZ, instancias)
            congelar_iniciais(
                {path: dir_iniciais / path.stem / "melhor.json" for path in instancias},
                destino / "construtivos", seed_esperada=config["execucao"]["seed_construcao"],
            )
            dir_iniciais = destino / "construtivos"
        completas = True
        for path in instancias:
            for seed in args.sementes:
                for iters in args.orcamentos:
                    parametros = {**params, "iters": iters,
                                  "max_iters_sem_melhoria": iters + 1,
                                  "tempo_max_s": args.teto_s}
                    resultado = run_instance(
                        caminho_instancia=path, run_id=f"s{seed}_i{iters}", args=args,
                        raiz=RAIZ, seed_utilizada=seed, construtivos_a_executar=[],
                        config=ExperimentConfig(
                            parametros_alns=parametros, dir_construtivos=str(dir_iniciais),
                            diretorio_resultados=str(destino / "resultados"),
                            seed_construcao_esperada=config["execucao"]["seed_construcao"],
                            manifesto_iniciais_obrigatorio=True, perfil_pesos=perfil_pesos,
                        ),
                    )
                    avaliacao = resultado["depois"]["avaliacao"]
                    valida = (resultado["execucao_status"] == "concluida"
                              and resultado["orcamento"]["orcamento_completo"])
                    completas = completas and valida
                    if args.preservar:
                        registrar_tarefa(
                            destino, f"{path.stem}:s{seed}:i{iters}",
                            estado=resultado["execucao_status"], valido=valida,
                            factivel=avaliacao["hard_ok"], fo=avaliacao["objetivo"],
                            componentes=avaliacao["soft_custos"],
                            orcamento=resultado["orcamento"], tempo_s=resultado["tempos_s"]["alns"],
                        )
                    if resultado["execucao_status"] == "interrompida":
                        raise SystemExit(130)
        consolidar_registros(destino / "resultados")
        if not completas and not args.preservar:
            raise RuntimeError("Teste de orçamento incompleto; última conclusão preservada.")
    final = (resolver_campanha(raiz_dados(), args.preservar) if args.preservar
             else caminho_teste(raiz_dados(), "orcamentos", finalidade="desempenho") / "atual")
    print(f"Avaliação de orçamentos: {final}")


if __name__ == "__main__":
    main()
