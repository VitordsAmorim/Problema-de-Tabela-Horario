"""Seleção de problema/método; ALNS com inicial salva ou BRKGA com população própria."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from timetable.core.caminhos import caminho_projeto
from timetable.experiments.armazenamento import area_preservada, area_teste, caminho_teste
from timetable.experiments.catalogo import caminho_output, registrar_tarefa, resolver_campanha
from timetable.experiments.config_io import carregar_config_experimento
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.registros import consolidar_registros
from timetable.experiments.revisoes import raiz_dados, relancar
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.utils.run_logger import gerar_run_id

RAIZ_SAIDAS = raiz_dados()

def main(argv=None):
    """Encaminha o problema e o método à CLI correspondente e organiza a execução UFES."""
    seletor = argparse.ArgumentParser(add_help=False)
    seletor.add_argument("--problema", choices=["ufes", "itc", "itc2007_cbctt"], default="ufes")
    # "cplex" é o nome anterior do método MILP e equivale a --metodo milp --solver cplex.
    seletor.add_argument("--metodo", choices=["alns", "brkga", "milp", "cplex"], default="alns")
    escolha, argumentos = seletor.parse_known_args(argv)
    if escolha.metodo in {"milp", "cplex"}:
        if escolha.problema != "ufes":
            seletor.error('MILP (CPLEX/HiGHS/GLPK) está implementado somente para UFES')
        from timetable.experiments.cplex_cli import main as main_milp
        return main_milp(argumentos, metodo=escolha.metodo)
    if escolha.metodo == "brkga":
        from timetable.experiments.brkga_cli import main as main_brkga
        return main_brkga(escolha.problema, argumentos)
    if escolha.problema != "ufes":
        from timetable.experiments.itc_cli import main as main_itc
        return main_itc(argumentos)
    raiz = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metodo", choices=["alns", "brkga", "milp", "cplex"], default="alns")
    parser.add_argument("--problema", choices=["ufes", "itc", "itc2007_cbctt"], default="ufes",
                        help="UFES por padrão; ITC usa configuração e operadores próprios.")
    parser.add_argument("instancia", nargs="?")
    parser.add_argument("--instancia", dest="instancias_cli", action="append")
    parser.add_argument("--config", type=Path, default=raiz / "config" / "ufes" / "experimento.toml")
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
    parser.add_argument("--seed-construcao", type=int,
                        help="Semente esperada na inicial salva; independente da semente ALNS.")
    parser.add_argument("--excel", action="store_true",
                        help="Exporta Excel dentro da mesma área de saída do teste/campanha.")
    parser.add_argument(
        "--dir-excel", type=Path,
        help="Na etapa alns, salva um Excel final por instância nesta pasta.",
    )
    parser.add_argument("--criterio-parada", choices=["tempo", "iteracoes"], default="tempo",
                        help="Tempo por padrão; iterações somente para controles explícitos.")
    parser.add_argument("--iters", type=int,
                        help="Horizonte térmico; só limita a busca com --criterio-parada iteracoes.")
    parser.add_argument("--tempo-max-s", type=float, help="Orçamento de busca ALNS em segundos.")
    parser.add_argument("--preservar", metavar="NOME",
                        help="Preserva campanha com plano e classificação automática de conclusão.")
    parser.add_argument("--perfil-saida", choices=["compacto", "diagnostico"],
                        default="compacto", help="Diagnóstico conserva a trajetória integral.")
    args = parser.parse_args(argv)
    retorno = relancar(raiz, ["-m", "timetable.cli", *(argv if argv is not None else sys.argv[1:])],
                       preservar=bool(args.preservar))
    if retorno is not None:
        if retorno:
            raise SystemExit(retorno)
        return
    if args.preservar:
        from timetable.experiments.revisoes import conferir_entrada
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
            if (args.dir_excel / f"ALNS_{nome}.xlsx").exists():
                parser.error(f"Excel de {nome} já existe; use outra pasta em --dir-excel.")
    if args.solucao_inicial and len(paths) != 1:
        parser.error("--solucao-inicial exige exatamente uma instância.")
    if len({Path(p).stem for p in paths}) != len(paths):
        parser.error("As instâncias devem ter nomes únicos na mesma execução.")
    params = config["parametros"]["alns"]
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
            params["tempo_max_s"] is None or not math.isfinite(params["tempo_max_s"])
            or params["tempo_max_s"] <= 0):
        parser.error("O critério tempo exige orçamento positivo e finito.")
    dir_iniciais = args.dir_construtivos or config["execucao"]["dir_construtivos"]
    dir_iniciais = Path(dir_iniciais)
    if not dir_iniciais.is_absolute():
        dir_iniciais = raiz / dir_iniciais
    dir_iniciais = caminho_output(dir_iniciais)
    if args.solucao_inicial:
        args.solucao_inicial = caminho_output(args.solucao_inicial)
    categoria = "construtivo" if etapa == "construir" else "alns"
    seed_inicial = (args.seed_construcao if args.seed_construcao is not None
                    else config["execucao"]["seed_construcao"])
    tarefas = [{"id": Path(p).stem, "instancia": Path(p).stem, "seed": args.seed}
               for p in paths]
    area = (area_preservada(
                RAIZ_SAIDAS, args.preservar, algoritmo=categoria, tarefas=tarefas,
                finalidade="construcao" if etapa == "construir" else "avaliacao_final",
                metadados={"etapa": etapa, "parametros_alns": params,
                           "criterio_parada": args.criterio_parada,
                           "seed_construcao": seed_inicial,
                           "perfil_armazenamento": args.perfil_saida},
            ) if args.preservar
            else area_teste(RAIZ_SAIDAS, categoria))
    from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos
    with area as destino:
        if args.preservar:
            from timetable.experiments.protocolo import congelar_protocolo_cli

            congelar_protocolo_cli(destino, raiz, [caminho_projeto(p) for p in paths])
        # Construção de teste nunca sobrescreve a inicial indicada pelo TOML de produção.
        if etapa == "construir" and not args.dir_construtivos:
            dir_iniciais = destino / ("construtivos" if args.preservar else "iniciais")
        if etapa == "alns" and args.preservar:
            from timetable.experiments.iniciais import congelar_iniciais

            entradas = [caminho_projeto(p) for p in paths]
            fontes = {p: args.solucao_inicial or dir_iniciais / p.stem / "melhor.json"
                      for p in entradas}
            dir_iniciais = destino / "construtivos"
            congelar_iniciais(fontes, dir_iniciais, seed_esperada=seed_inicial)
        run_id = gerar_run_id(args.seed) if args.preservar else "ultimo"
        for path in paths:
            instancia = caminho_projeto(path)
            if not instancia.is_absolute():
                instancia = raiz / instancia
            inicial_teste = (caminho_teste(RAIZ_SAIDAS, "construtivo") / "atual/iniciais"
                             / instancia.stem / "melhor.json")
            inicial = None if args.preservar else args.solucao_inicial
            if (etapa == "alns" and not args.preservar and not args.dir_construtivos
                    and not inicial and inicial_teste.exists()):
                inicial = inicial_teste
            cfg = ExperimentConfig(
                perfil_pesos=carregar_perfil_pesos(), etapa=etapa,
                variantes_janelas=config["execucao"]["variantes_janelas"],
                criterio_parada=args.criterio_parada,
                parametros_alns=params, dir_construtivos=str(dir_iniciais),
                solucao_inicial=str(inicial) if inicial else None,
                diretorio_resultados=str(destino / "resultados"),
                construcao_exclusiva=True,
                perfil_armazenamento=args.perfil_saida,
                seed_construcao_esperada=seed_inicial,
                manifesto_iniciais_obrigatorio=(bool(args.preservar) or (
                    config["execucao"]["manifesto_iniciais_obrigatorio"]
                    and not inicial and not args.dir_construtivos)),
            )
            resultado = run_instance(
                caminho_instancia=instancia, run_id=run_id, args=args, raiz=raiz,
                seed_utilizada=args.seed, construtivos_a_executar=nomes, config=cfg,
            )
            if args.preservar:
                av = resultado["melhor" if etapa == "construir" else "depois"]["avaliacao"]
                valido = (etapa == "construir" or (
                    resultado["execucao_status"] == "concluida"
                    and resultado["orcamento"]["orcamento_completo"]))
                registrar_tarefa(
                    destino, instancia.stem, valido=valido, factivel=av["hard_ok"],
                    fo=av["objetivo"], estado=resultado.get("execucao_status", "concluida"),
                    componentes=av["soft_custos"],
                    motivo=resultado.get("orcamento", {}).get("motivo_parada"),
                )
            if args.dir_excel or args.excel:
                from timetable.visualization.resultado_excel import exportar_resultado_excel
                arquivo_excel = exportar_resultado_excel(
                    resultado, args.dir_excel or destino / "excel"
                )
                print(f"Excel final: {arquivo_excel.resolve()}")
            if resultado.get("execucao_status") == "interrompida":
                raise SystemExit(130)
            if not args.preservar and etapa == "alns":
                if not resultado["orcamento"]["orcamento_completo"]:
                    raise RuntimeError("Teste truncado; última execução completa preservada.")
        if args.preservar and etapa == "construir" and not args.dir_construtivos:
            from timetable.experiments.iniciais import registrar_manifesto

            registrar_manifesto(dir_iniciais)
        if etapa == "alns":
            consolidar_registros(destino / "resultados")
    final = (resolver_campanha(RAIZ_SAIDAS, args.preservar, algoritmo=categoria)
             if args.preservar else caminho_teste(RAIZ_SAIDAS, categoria) / "atual")
    print(f"Saída {'preservada' if args.preservar else 'substituível'}: {final}")


if __name__ == "__main__":
    main()
