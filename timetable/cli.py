"""
timetable.cli
=============

Ponto de entrada do projeto de tabela-horario.

Como executar na raiz do repositorio:
    python -m timetable.cli
    python -m timetable.cli data/brutos/toy_UFES.ctt
    python -m timetable.cli data/brutos/ALG_20232.txt --tabu-modo ambos
"""

from __future__ import annotations

import argparse
import copy
import random
from pathlib import Path
from typing import Any, Dict, Optional

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.alns import alns_search
from timetable.solver.construtivo import construir_solucao_gulosa
from timetable.solver.ruin_recriate import RuinRecriateConfig
from timetable.solver.tabu_search import ResultadoTabu, tabu_search
from timetable.utils.experiment_exporter import exportar_experimento_xlsx
from timetable.utils.experiment_logger import ExperimentLogger
from timetable.utils.metrics import Timer
from timetable.utils.random_utils import configurar_seed
from timetable.utils.run_logger import gerar_run_id, salvar_run_summary
from timetable.utils.solution_serializer import serializar_solucao
from timetable.visualization.export_pipeline import exportar_pdfs
from timetable.visualization.prints_soft import print_softs_todas


def _parse_args(raiz: Path) -> argparse.Namespace:
    caminho_padrao = raiz / "data" / "brutos" / "ALG_20232.txt"
    parser = argparse.ArgumentParser(
        description="Executa o solver de tabela-horario para uma instancia de entrada.",
    )
    parser.add_argument(
        "instancia",
        nargs="?",
        default=str(caminho_padrao),
        help=f"Caminho para a instancia .ctt/.txt. Padrao: {caminho_padrao}",
    )
    parser.add_argument(
        "--tabu-modo",
        choices=("puro", "hibrido", "ambos"),
        default="ambos",
        help=(
            "Escolhe se executa apenas a Tabu Search pura, apenas a versao "
            "hibrida com ruin-recreate, ou ambas. Padrao: hibrido."
        ),
    )
    return parser.parse_args()


def _serializar_ruin_result(resultado) -> dict | None:
    if resultado is None:
        return None
    return {
        "removidas": resultado.removidas,
        "reinseridas": resultado.reinseridas,
        "nao_alocadas_antes": resultado.nao_alocadas_antes,
        "nao_alocadas_depois": resultado.nao_alocadas_depois,
        "aulas_removidas": list(resultado.aulas_removidas),
        "aulas_reinseridas": list(resultado.aulas_reinseridas),
        "aulas_fora_final": list(resultado.aulas_fora_final),
    }


def _nome_tabu(usar_ruin_recriate: bool) -> str:
    return "tabu_hibrido" if usar_ruin_recriate else "tabu_puro"


def _titulo_tabu(usar_ruin_recriate: bool) -> str:
    return "TABU HIBRIDO" if usar_ruin_recriate else "TABU PURO"


def _timer_tabu(usar_ruin_recriate: bool) -> str:
    return "Tabu Hibrido" if usar_ruin_recriate else "Tabu Puro"


def _origem_solucao_tabu(usar_ruin_recriate: bool) -> str:
    return "tabu_hibrido" if usar_ruin_recriate else "tabu_puro"


def _modos_tabu_configurados(tabu_modo: str) -> list[bool]:
    return {
        "puro": [False],
        "hibrido": [True],
        "ambos": [False, True],
    }[tabu_modo]


def _nomes_metodos_tabu(tabu_modo: str) -> list[str]:
    return [_nome_tabu(usar_rr) for usar_rr in _modos_tabu_configurados(tabu_modo)]


def _criar_config_ruin(parametros_tabu: Dict[str, Any]) -> RuinRecriateConfig:
    cfg = parametros_tabu["ruin_recriate_config"]
    return RuinRecriateConfig(
        fracao_ruina=cfg["fracao_ruina"],
        minimo_ruina=cfg["minimo_ruina"],
        max_tentativas_por_aula=cfg["max_tentativas_por_aula"],
        priorizar_nao_alocadas=cfg["priorizar_nao_alocadas"],
        debug=cfg["debug"],
        checar_regras_de_dominio=cfg["checar_regras_de_dominio"],
    )


def _executar_tabu(
    *,
    usar_ruin_recriate: bool,
    sol_inicial,
    problema,
    aulas,
    doms,
    avaliador,
    cache,
    experimento: ExperimentLogger,
    timer: Timer,
    res_gulosa,
    parametros_tabu: Dict[str, Any],
    seed_utilizada: int,
) -> Dict[str, Any]:
    nome_metodo = _nome_tabu(usar_ruin_recriate)
    titulo = _titulo_tabu(usar_ruin_recriate)
    timer_label = _timer_tabu(usar_ruin_recriate)

    sol = copy.deepcopy(sol_inicial)
    rng = random.Random(seed_utilizada)

    print(f"\n--- {titulo} ---")
    experimento.iniciar_etapa(nome_metodo, objetivo_antes=res_gulosa.objetivo)
    timer.start(timer_label)
    tabu = tabu_search(
        sol=sol,
        problema=problema,
        aulas=aulas,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        iters=parametros_tabu["iters"],
        amostras_por_iter=parametros_tabu["amostras_por_iter"],
        tenure=parametros_tabu["tenure"],
        p_relocate=parametros_tabu["p_relocate"],
        debug=parametros_tabu["debug"],
        debug_intervalo=parametros_tabu.get("debug_intervalo", 10),
        checar_regras_de_dominio=parametros_tabu["checar_regras_de_dominio"],
        usar_ruin_recriate=usar_ruin_recriate,
        max_iters_sem_melhoria=parametros_tabu["max_iters_sem_melhoria"],
        ruin_recriate_config=_criar_config_ruin(parametros_tabu),
        operator_metrics=experimento.operator_metrics,
        rng=rng,
        nome_etapa=nome_metodo,
    )
    timer.stop(timer_label)

    resultado = tabu.avaliacao_final
    experimento.finalizar_etapa(nome_metodo, objetivo_depois=resultado.objetivo)
    experimento.registrar_solucao(origem=_origem_solucao_tabu(usar_ruin_recriate), sol=sol, aulas=aulas)
    experimento.registrar_soft_detalhes(
        metodo=nome_metodo,
        res_antes=res_gulosa,
        res_depois=resultado,
    )

    total_aulas = len(aulas)
    alocadas = sol.total_alocadas()
    nao_alocadas = total_aulas - alocadas
    delta_objetivo = resultado.objetivo - res_gulosa.objetivo

    experimento.registrar_comparacao_metodo(
        metodo=nome_metodo,
        objetivo_inicial=res_gulosa.objetivo,
        objetivo_final=resultado.objetivo,
        tempo_total_s=timer.as_dict().get(timer_label),
        iteracoes=tabu.iters,
        melhorias=tabu.melhorias_best_global,
        alocadas_finais=alocadas,
        nao_alocadas_finais=nao_alocadas,
        observacoes=(
            f"vizinhanca_avaliada={tabu.vizinhanca_avaliada}; "
            f"movimentos_aplicados={tabu.movimentos_aplicados}; "
            f"ruin_apps={tabu.ruin_recriate_aplicacoes}"
        ),
    )

    print_softs_todas(res_gulosa, resultado)
    print(f"{titulo} | objetivo inicial: {res_gulosa.objetivo:.4f}")
    print(f"{titulo} | objetivo final  : {resultado.objetivo:.4f}")
    print(
        f"{titulo} | delta={delta_objetivo:.4f} | "
        f"alocadas={alocadas} | nao_alocadas={nao_alocadas}"
    )
    print(
        f"{titulo} | iters={tabu.iters} | viz_avaliada={tabu.vizinhanca_avaliada} | "
        f"mov_aplicados={tabu.movimentos_aplicados} | melhoras_best={tabu.melhorias_best_global}"
    )
    if usar_ruin_recriate:
        print(
            f"{titulo} | ruin_recriate_aplicacoes={tabu.ruin_recriate_aplicacoes} | "
            f"melhorias_rr_best={tabu.ruin_recriate_melhorias_best_global}"
        )

    return {
        "nome": nome_metodo,
        "sol": sol,
        "resultado": resultado,
        "tabu": tabu,
        "timer_label": timer_label,
        "alocadas": alocadas,
        "nao_alocadas": nao_alocadas,
    }


def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    args = _parse_args(raiz)

    caminho_instancia = Path(args.instancia).expanduser()
    if not caminho_instancia.is_absolute():
        caminho_instancia = Path.cwd() / caminho_instancia
    caminho_instancia = caminho_instancia.resolve()

    if not caminho_instancia.exists():
        raise FileNotFoundError(f"Instancia nao encontrada: {caminho_instancia}")

    enable_run_logs = True
    max_run_logs = 2
    exportar_pdf_guloso = True
    exportar_pdf_final = True

    pesos_soft = {
        "estabilidade_sala": 2.0,
        "janelas_professor": 1.0,
        "estabilidade_horario": 3.0,
        "compactacao_curriculo": 1.0,
        "optativas_turno": 1.0,
    }
    parametros_construtivo = {
        "debug": True,
        "checar_regras_de_dominio": True,
        "heuristica_escolha_aula": "MRV dinamico",
        "heuristica_escolha_candidato": "LCV aproximado",
    }
    parametros_tabu = {
        "iters": 200,
        "amostras_por_iter": 1000,
        "tenure": 12,
        "p_relocate": 0.6,
        "debug": True,
        "debug_intervalo": 10,
        "checar_regras_de_dominio": True,
        "usar_ruin_recriate": True,
        "max_iters_sem_melhoria": 12,
        "ruin_recriate_config": {
            "fracao_ruina": 0.18,
            "minimo_ruina": 3,
            "max_tentativas_por_aula": None,
            "priorizar_nao_alocadas": True,
            "debug": True,
            "checar_regras_de_dominio": True,
        },
    }
    parametros_alns = {
        "iters": 200,
        "fracao_destroy": 0.18,
        "minimo_destroy": 3,
        "temperatura_inicial": 5.0,
        "taxa_resfriamento": 0.97,
        "temperatura_minima": 0.05,
        "penalidade_nao_alocada": 1000.0,
        "reaction_factor": 0.20,
        "reward_best": 8.0,
        "reward_improve": 4.0,
        "reward_accept": 1.5,
        "reward_reject": 0.5,
        "peso_minimo": 0.2,
        "worst_sample_size": 12,
        "debug": True,
        "debug_intervalo": 10,
        "checar_regras_de_dominio": True,
    }

    timer = Timer()
    seed_utilizada = configurar_seed(seed=42)
    run_id = gerar_run_id(seed_utilizada)

    print(f"Seed utilizada: {seed_utilizada}")
    print("Lendo:", caminho_instancia)
    print("Existe:", caminho_instancia.exists(), "\n")

    metodos_tabu_planejados = _nomes_metodos_tabu(args.tabu_modo)
    metodos_melhoria_planejados = [*metodos_tabu_planejados, "alns"]
    print("--- PIPELINE EXPERIMENTAL ---")
    print(f"Modo tabu selecionado: {args.tabu_modo}")
    print("Metodos de melhoria planejados:", ", ".join(metodos_melhoria_planejados))
    print("")

    dir_logs = raiz / "outputs" / "logs"
    dir_logs.mkdir(parents=True, exist_ok=True)
    dir_experimentos = raiz / "outputs" / "experimentos"

    experimento = ExperimentLogger(
        run_id=run_id,
        seed=seed_utilizada,
        instancia=caminho_instancia,
        algoritmo_principal="Construtivo guloso + Tabu Search(s) + ALNS",
        observacoes=(
            "Comparacao reproduzivel entre Tabu pura, Tabu hibrida e ALNS "
            "a partir da mesma solucao gulosa, seed e instancia."
        ),
    )
    experimento.registrar_metadata(
        pesos_soft=pesos_soft,
        parametros_construtivo=parametros_construtivo,
        parametros_tabu=parametros_tabu,
        parametros_alns=parametros_alns,
        tabu_modo_execucao=args.tabu_modo,
        metodos_melhoria_planejados=metodos_melhoria_planejados,
    )

    experimento.iniciar_etapa("parsing")
    timer.start("Parsing instancia")
    problema = load_ctt(caminho_instancia, debug=True)
    timer.stop("Parsing instancia")
    experimento.finalizar_etapa("parsing")

    print("\n--- SALAS LIDAS DO PROBLEMA ---")
    for codigo, sala in problema.salas.items():
        print(f"{codigo} | capacidade={sala.capacidade}")

    experimento.iniciar_etapa("expansao")
    timer.start("Expansao de aulas")
    aulas = expandir_aulas(problema)
    timer.stop("Expansao de aulas")
    experimento.finalizar_etapa("expansao")

    print("\n--- EXPANSAO DAS AULAS ---")
    print("Total de aulas:", len(aulas))

    experimento.iniciar_etapa("dominios")
    timer.start("Construcao de dominios")
    doms = dominios(problema, aulas)
    timer.stop("Construcao de dominios")
    experimento.finalizar_etapa("dominios")

    print("\n--- DOMINIOS ---")
    largura_id = max(len(aula.id_aula) for aula in aulas)
    for aula in aulas:
        print(f"{aula.id_aula:<{largura_id}} -> {len(doms[aula.id_aula]):>4} opcoes")

    cache = construir_cache_hard(problema)
    avaliador = Avaliador(
        problema,
        aulas,
        cache_hard=cache,
        pesos_soft=pesos_soft,
    )

    experimento.iniciar_etapa("construtivo")
    timer.start("Construtivo guloso")
    print("\n--- CONSTRUTIVO GULOSO ---")
    resultado = construir_solucao_gulosa(
        problema,
        aulas,
        doms,
        cache=cache,
        avaliador=avaliador,
        operator_metrics=experimento.operator_metrics,
        debug=parametros_construtivo["debug"],
        checar_regras_de_dominio=parametros_construtivo["checar_regras_de_dominio"],
    )
    timer.stop("Construtivo guloso")

    sol_gulosa = resultado.solucao
    falhas = resultado.falhas
    res_gulosa = avaliador.avaliar(sol_gulosa)
    experimento.finalizar_etapa("construtivo", objetivo_depois=res_gulosa.objetivo)
    experimento.registrar_solucao(origem="guloso", sol=sol_gulosa, aulas=aulas)
    experimento.registrar_falhas_guloso(falhas, aulas)

    saidas_guloso = {}
    if exportar_pdf_guloso:
        experimento.iniciar_etapa("exportacao_pdfs_guloso", objetivo_antes=res_gulosa.objetivo)
        timer.start("Exportando PDFs (guloso)")
        print("\n--- EXPORTANDO GRADES (GULOSO) ---")
        dir_pdf_guloso = raiz / "outputs" / "horarios_pdf" / "01_guloso"
        saidas_guloso = exportar_pdfs(problema, aulas, sol_gulosa, dir_pdf_guloso)
        print("PDF[GULOSO] - Horario por sala:", saidas_guloso["por_sala"])
        print("PDF[GULOSO] - Curriculos:", saidas_guloso["curriculos"])
        print("PDF[GULOSO] - Professores:", saidas_guloso["professores"])
        timer.stop("Exportando PDFs (guloso)")
        experimento.finalizar_etapa("exportacao_pdfs_guloso", objetivo_depois=res_gulosa.objetivo)
    else:
        experimento.registrar_etapa_pulada("exportacao_pdfs_guloso", objetivo_atual=res_gulosa.objetivo)

    tabu_resultados: Dict[str, Dict[str, Any]] = {}
    modos_tabu = _modos_tabu_configurados(args.tabu_modo)

    for usar_ruin_recriate in modos_tabu:
        info_tabu = _executar_tabu(
            usar_ruin_recriate=usar_ruin_recriate,
            sol_inicial=sol_gulosa,
            problema=problema,
            aulas=aulas,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            experimento=experimento,
            timer=timer,
            res_gulosa=res_gulosa,
            parametros_tabu=parametros_tabu,
            seed_utilizada=seed_utilizada,
        )
        tabu_resultados[info_tabu["nome"]] = info_tabu

    referencia_tabu = tabu_resultados.get("tabu_hibrido") or tabu_resultados.get("tabu_puro")
    if referencia_tabu is None:
        raise RuntimeError("Nenhuma execucao de Tabu Search foi realizada.")

    saidas_final = {}
    if exportar_pdf_final:
        experimento.iniciar_etapa("exportacao_pdfs_final", objetivo_antes=referencia_tabu["resultado"].objetivo)
        timer.start("Exportando PDFs (final)")
        print("\n--- EXPORTANDO GRADES (FINAL / TABU REFERENCIA) ---")
        dir_pdf_final = raiz / "outputs" / "horarios_pdf" / "02_final"
        saidas_final = exportar_pdfs(problema, aulas, referencia_tabu["sol"], dir_pdf_final)
        print("PDF[FINAL] - Horario por sala:", saidas_final["por_sala"])
        print("PDF[FINAL] - Curriculos:", saidas_final["curriculos"])
        print("PDF[FINAL] - Professores:", saidas_final["professores"])
        timer.stop("Exportando PDFs (final)")
        experimento.finalizar_etapa("exportacao_pdfs_final", objetivo_depois=referencia_tabu["resultado"].objetivo)
    else:
        experimento.registrar_etapa_pulada("exportacao_pdfs_final", objetivo_atual=referencia_tabu["resultado"].objetivo)

    sol_para_alns = copy.deepcopy(sol_gulosa)
    rng_alns = random.Random(seed_utilizada)

    print("\n--- ALNS ---")
    experimento.iniciar_etapa("alns", objetivo_antes=res_gulosa.objetivo)
    timer.start("ALNS")
    alns = alns_search(
        sol=sol_para_alns,
        problema=problema,
        aulas=aulas,
        doms=doms,
        avaliador=avaliador,
        cache=cache,
        iters=parametros_alns["iters"],
        fracao_destroy=parametros_alns["fracao_destroy"],
        minimo_destroy=parametros_alns["minimo_destroy"],
        temperatura_inicial=parametros_alns["temperatura_inicial"],
        taxa_resfriamento=parametros_alns["taxa_resfriamento"],
        temperatura_minima=parametros_alns["temperatura_minima"],
        penalidade_nao_alocada=parametros_alns["penalidade_nao_alocada"],
        reaction_factor=parametros_alns["reaction_factor"],
        reward_best=parametros_alns["reward_best"],
        reward_improve=parametros_alns["reward_improve"],
        reward_accept=parametros_alns["reward_accept"],
        reward_reject=parametros_alns["reward_reject"],
        peso_minimo=parametros_alns["peso_minimo"],
        worst_sample_size=parametros_alns["worst_sample_size"],
        debug=parametros_alns["debug"],
        debug_intervalo=parametros_alns.get("debug_intervalo", 10),
        checar_regras_de_dominio=parametros_alns["checar_regras_de_dominio"],
        rng=rng_alns,
        operator_metrics=experimento.operator_metrics,
    )
    timer.stop("ALNS")

    res_alns = alns.avaliacao_final
    experimento.finalizar_etapa("alns", objetivo_depois=res_alns.objetivo)
    experimento.registrar_solucao(origem="alns", sol=sol_para_alns, aulas=aulas)
    experimento.registrar_soft_detalhes(
        metodo="alns",
        res_antes=res_gulosa,
        res_depois=res_alns,
    )
    experimento.registrar_alns_operadores(
        [
            {
                "tipo_operador": linha.tipo_operador,
                "nome_operador": linha.nome_operador,
                "vezes_usado": linha.vezes_usado,
                "melhorias": linha.melhorias,
                "aceitos": linha.aceitos,
                "peso_final": linha.peso_final,
            }
            for linha in alns.estatisticas_operadores
        ]
    )
    experimento.registrar_comparacao_metodo(
        metodo="alns",
        objetivo_inicial=res_gulosa.objetivo,
        objetivo_final=res_alns.objetivo,
        tempo_total_s=timer.as_dict().get("ALNS"),
        iteracoes=alns.iteracoes,
        melhorias=alns.melhorias_best_global,
        alocadas_finais=sol_para_alns.total_alocadas(),
        nao_alocadas_finais=len(aulas) - sol_para_alns.total_alocadas(),
        observacoes=(
            f"aceitos={alns.movimentos_aceitos}; "
            f"melhorias_corrente={alns.melhorias_corrente}"
        ),
    )

    print_softs_todas(res_gulosa, res_alns)
    print(f"ALNS | objetivo inicial: {res_gulosa.objetivo:.4f}")
    print(f"ALNS | objetivo final  : {res_alns.objetivo:.4f}")
    print(
        f"ALNS | delta={res_alns.objetivo - res_gulosa.objetivo:.4f} | "
        f"alocadas={sol_para_alns.total_alocadas()} | "
        f"nao_alocadas={len(aulas) - sol_para_alns.total_alocadas()}"
    )
    print(
        f"ALNS | iters={alns.iteracoes} | aceitos={alns.movimentos_aceitos} | "
        f"melhorias_corrente={alns.melhorias_corrente} | melhoras_best={alns.melhorias_best_global}"
    )

    total_aulas = len(aulas)
    alocadas_guloso = sol_gulosa.total_alocadas()
    nao_alocadas_guloso = total_aulas - alocadas_guloso
    alocadas_alns = sol_para_alns.total_alocadas()
    nao_alocadas_alns = total_aulas - alocadas_alns

    experimento.definir_resumo_execucao(
        total_aulas=total_aulas,
        alocadas_guloso=alocadas_guloso,
        nao_alocadas_guloso=nao_alocadas_guloso,
        alocadas_final=referencia_tabu["alocadas"],
        nao_alocadas_final=referencia_tabu["nao_alocadas"],
        objetivo_guloso=res_gulosa.objetivo,
        objetivo_final=referencia_tabu["resultado"].objetivo,
    )

    print("\n--- RESULTADO ---")
    print("Metodos realmente executados:", ", ".join([*tabu_resultados.keys(), "alns"]))
    print(f"Total de aulas: {total_aulas}")
    for nome_metodo in ("tabu_puro", "tabu_hibrido"):
        info = tabu_resultados.get(nome_metodo)
        if info is None:
            continue
        print(
            f"{nome_metodo} | objetivo={info['resultado'].objetivo:.4f} | "
            f"alocadas={info['alocadas']} | nao_alocadas={info['nao_alocadas']}"
        )
    print(
        f"alns | objetivo={res_alns.objetivo:.4f} | "
        f"alocadas={alocadas_alns} | nao_alocadas={nao_alocadas_alns}"
    )

    if falhas:
        print("\nExemplos de falhas do construtivo:")
        for falha in falhas[:10]:
            print(
                f" - {falha.id_aula} | tentativas={falha.tentativas} | "
                f"motivo={falha.motivo_exemplo}"
            )

    experimento.iniciar_etapa("exportacao_xlsx", objetivo_antes=res_alns.objetivo)
    path_xlsx = exportar_experimento_xlsx(experimento, dir_experimentos)
    experimento.finalizar_etapa("exportacao_xlsx", objetivo_depois=res_alns.objetivo)
    path_xlsx = exportar_experimento_xlsx(
        experimento,
        dir_experimentos,
        caminho_arquivo=path_xlsx,
    )

    resultado_summary: Dict[str, Any] = {
        "total_aulas": total_aulas,
        "alocadas_guloso": alocadas_guloso,
        "nao_alocadas_guloso": nao_alocadas_guloso,
        "alns": {
            "alocadas_final": alocadas_alns,
            "nao_alocadas_final": nao_alocadas_alns,
            "objetivo_final": res_alns.objetivo,
        },
    }
    avaliacao_summary: Dict[str, Any] = {
        "antes": {
            "hard_ok": res_gulosa.hard_ok,
            "violacoes_hard": res_gulosa.violacoes_hard[:50],
            "objetivo": res_gulosa.objetivo,
            "soft_custos": res_gulosa.soft_custos,
            "soft_penalidades": res_gulosa.soft_penalidades,
        },
        "alns": {
            "hard_ok": res_alns.hard_ok,
            "violacoes_hard": res_alns.violacoes_hard[:50],
            "objetivo": res_alns.objetivo,
            "soft_custos": res_alns.soft_custos,
            "soft_penalidades": res_alns.soft_penalidades,
        },
        "alns_search": {
            "iters": alns.iteracoes,
            "movimentos_aceitos": alns.movimentos_aceitos,
            "melhorias_corrente": alns.melhorias_corrente,
            "melhorias_best_global": alns.melhorias_best_global,
            "best_global_objetivo": alns.avaliacao_best_global.objetivo,
            "operadores": [
                {
                    "tipo_operador": linha.tipo_operador,
                    "nome_operador": linha.nome_operador,
                    "vezes_usado": linha.vezes_usado,
                    "melhorias": linha.melhorias,
                    "aceitos": linha.aceitos,
                    "peso_final": linha.peso_final,
                }
                for linha in alns.estatisticas_operadores
            ],
        },
    }
    solucoes_summary: Dict[str, Any] = {
        "gulosa": serializar_solucao(sol_gulosa, aulas=aulas),
        "alns": serializar_solucao(sol_para_alns, aulas=aulas),
    }

    for nome_metodo in ("tabu_puro", "tabu_hibrido"):
        info = tabu_resultados.get(nome_metodo)
        if info is None:
            continue

        resultado_summary[nome_metodo] = {
            "alocadas_final": info["alocadas"],
            "nao_alocadas_final": info["nao_alocadas"],
            "objetivo_final": info["resultado"].objetivo,
        }
        avaliacao_summary[nome_metodo] = {
            "hard_ok": info["resultado"].hard_ok,
            "violacoes_hard": info["resultado"].violacoes_hard[:50],
            "objetivo": info["resultado"].objetivo,
            "soft_custos": info["resultado"].soft_custos,
            "soft_penalidades": info["resultado"].soft_penalidades,
        }
        avaliacao_summary[f"{nome_metodo}_search"] = {
            "modo": info["tabu"].modo,
            "iters": info["tabu"].iters,
            "vizinhanca_avaliada": info["tabu"].vizinhanca_avaliada,
            "movimentos_aplicados": info["tabu"].movimentos_aplicados,
            "melhorias_best_global": info["tabu"].melhorias_best_global,
            "best_global_objetivo": info["tabu"].avaliacao_best_global.objetivo,
            "ruin_recriate_aplicacoes": info["tabu"].ruin_recriate_aplicacoes,
            "ruin_recriate_melhorias_best_global": info["tabu"].ruin_recriate_melhorias_best_global,
            "ruin_recriate_ultima": _serializar_ruin_result(info["tabu"].ruin_recriate_ultima),
        }
        solucoes_summary[nome_metodo] = serializar_solucao(info["sol"], aulas=aulas)

    avaliacao_summary["depois"] = {
        "hard_ok": referencia_tabu["resultado"].hard_ok,
        "violacoes_hard": referencia_tabu["resultado"].violacoes_hard[:50],
        "objetivo": referencia_tabu["resultado"].objetivo,
        "soft_custos": referencia_tabu["resultado"].soft_custos,
        "soft_penalidades": referencia_tabu["resultado"].soft_penalidades,
    }
    avaliacao_summary["tabu_search"] = avaliacao_summary[f"{referencia_tabu['nome']}_search"]
    solucoes_summary["final"] = serializar_solucao(referencia_tabu["sol"], aulas=aulas)
    solucoes_summary["tabu"] = serializar_solucao(referencia_tabu["sol"], aulas=aulas)
    resultado_summary["tabu"] = resultado_summary[referencia_tabu["nome"]]

    summary = {
        "run_id": run_id,
        "seed": seed_utilizada,
        "instancia": str(caminho_instancia),
        "tabu_modo_execucao": args.tabu_modo,
        "metodos_melhoria_planejados": metodos_melhoria_planejados,
        "metodos_melhoria_executados": [*tabu_resultados.keys(), "alns"],
        "tempos_s": timer.as_dict(),
        "experimento_xlsx": str(path_xlsx),
        "resultado": resultado_summary,
        "comparacao_metodos": experimento.comparacao_metodos,
        "saidas": {
            "guloso": {
                "por_sala": str(saidas_guloso.get("por_sala", "")),
                "curriculos": str(saidas_guloso.get("curriculos", "")),
                "professores": str(saidas_guloso.get("professores", "")),
            },
            "tabu_referencia": {
                "por_sala": str(saidas_final.get("por_sala", "")),
                "curriculos": str(saidas_final.get("curriculos", "")),
                "professores": str(saidas_final.get("professores", "")),
                "metodo": referencia_tabu["nome"],
            },
            "final": {
                "por_sala": str(saidas_final.get("por_sala", "")),
                "curriculos": str(saidas_final.get("curriculos", "")),
                "professores": str(saidas_final.get("professores", "")),
            },
        },
        "avaliacao": avaliacao_summary,
        "solucoes": solucoes_summary,
    }

    path_run = salvar_run_summary(
        dir_logs=dir_logs,
        run_id=run_id,
        payload=summary,
        enabled=enable_run_logs,
        salvar_latest=True,
        max_runs=max_run_logs,
    )

    if path_run is not None:
        print("Log da execucao salvo em:", path_run)
    print("Experimento XLSX salvo em:", path_xlsx)
    timer.resumo()


if __name__ == "__main__":
    main()
