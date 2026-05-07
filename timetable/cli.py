"""
timetable.cli
=============

Ponto de entrada do projeto de tabela-horario.

Executa o pipeline completo (parsing -> construtivos -> melhoria -> exportacoes)
para uma ou varias instancias.

  - Sem argumento posicional: executa para todas as instancias listadas em
    INSTANCIAS (constante no topo deste arquivo) e ao final gera o arquivo
    consolidado outputs/experimentos/<run_id>/comparativo_instancias.xlsx.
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
import copy
import random
import time
from pathlib import Path
from typing import Any, Dict, List

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.alns import alns_search
from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_EXPLOSAO, PARAMETROS_TABU
from timetable.solver.construtivo import construir_solucao
from timetable.solver.ruin_recriate import RuinRecriateConfig
from timetable.solver.tabu_search import tabu_search
from timetable.utils.comparativo_exporter import (
    construir_linha_comparativo,
    exportar_comparativo_instancias,
)
from timetable.utils.experiment_exporter import exportar_experimento_xlsx
from timetable.utils.experiment_logger import ExperimentLogger
from timetable.utils.metrics import Timer
from timetable.utils.random_utils import configurar_seed
from timetable.utils.run_logger import gerar_run_id, salvar_run_summary
from timetable.utils.solution_writer import salvar_solucao_txt
from timetable.visualization.construction_html import gerar_html_construcao
from timetable.visualization.export_pipeline import exportar_excel_horarios, exportar_pdfs
from timetable.visualization.export_softs_pdf import exportar_pdf_analise_fo
from timetable.visualization.prints_soft import print_softs_todas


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


def _serializar_ruin_result(resultado) -> dict | None:
    if resultado is None:
        return None
    return {
        "removidas":           resultado.removidas,
        "reinseridas":         resultado.reinseridas,
        "nao_alocadas_antes":  resultado.nao_alocadas_antes,
        "nao_alocadas_depois": resultado.nao_alocadas_depois,
        "aulas_removidas":     list(resultado.aulas_removidas),
        "aulas_reinseridas":   list(resultado.aulas_reinseridas),
        "aulas_fora_final":    list(resultado.aulas_fora_final),
    }


def _nome_tabu(usar_ruin_recriate: bool) -> str:
    return "tabu_hibrido" if usar_ruin_recriate else "tabu_puro"


def _titulo_tabu(usar_ruin_recriate: bool) -> str:
    return "TABU HIBRIDO" if usar_ruin_recriate else "TABU PURO"


def _timer_tabu(usar_ruin_recriate: bool) -> str:
    return "Tabu Hibrido" if usar_ruin_recriate else "Tabu Puro"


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
    problema, aulas, doms, avaliador, cache,
    experimento: ExperimentLogger,
    timer: Timer,
    res_gulosa,
    parametros_tabu: Dict[str, Any],
    seed_utilizada: int,
) -> Dict[str, Any]:
    nome_metodo = _nome_tabu(usar_ruin_recriate)
    titulo      = _titulo_tabu(usar_ruin_recriate)
    timer_label = _timer_tabu(usar_ruin_recriate)

    sol = copy.deepcopy(sol_inicial)
    rng = random.Random(seed_utilizada)

    print(f"\n--- {titulo} ---")
    experimento.iniciar_etapa(nome_metodo, objetivo_antes=res_gulosa.objetivo)
    timer.start(timer_label)
    tabu = tabu_search(
        sol=sol, problema=problema, aulas=aulas, doms=doms,
        avaliador=avaliador, cache=cache,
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
    experimento.registrar_solucao(origem=nome_metodo, sol=sol, aulas=aulas)
    experimento.registrar_soft_detalhes(metodo=nome_metodo, res_antes=res_gulosa, res_depois=resultado)

    total_aulas    = len(aulas)
    alocadas       = sol.total_alocadas()
    nao_alocadas   = total_aulas - alocadas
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
    print(f"{titulo} | delta={delta_objetivo:.4f} | alocadas={alocadas} | nao_alocadas={nao_alocadas}")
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
        "nome": nome_metodo, "sol": sol, "resultado": resultado, "tabu": tabu,
        "timer_label": timer_label, "alocadas": alocadas, "nao_alocadas": nao_alocadas,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Pipeline por instancia
# ══════════════════════════════════════════════════════════════════════════════

def _executar_pipeline_instancia(
    *,
    caminho_instancia: Path,
    run_id: str,
    args: argparse.Namespace,
    raiz: Path,
    seed_utilizada: int,
    construtivos_a_executar: List[str],
) -> List[dict]:
    """
    Executa o pipeline completo para UMA instancia. Gera todos os artefatos
    (XLSX detalhado, TXT, JSON, opcionalmente PDFs) e retorna a lista de
    linhas para o consolidador cross-instance.
    """
    nome_instancia       = caminho_instancia.stem
    percentual_elite     = args.elite
    parametros_tabu      = PARAMETROS_TABU
    parametros_alns      = PARAMETROS_ALNS

    timer = Timer()

    print(f"\n{'='*64}")
    print(f"  INSTANCIA: {caminho_instancia.name}")
    print(f"  Seed: {seed_utilizada} | Construtivos: {', '.join(construtivos_a_executar)}")
    print(f"{'='*64}")

    dir_logs         = raiz / "outputs" / "logs"
    dir_logs.mkdir(parents=True, exist_ok=True)
    dir_experimentos = raiz / "outputs" / "experimentos" / run_id / nome_instancia

    experimento = ExperimentLogger(
        run_id=f"{run_id}_{nome_instancia}",
        seed=seed_utilizada,
        instancia=caminho_instancia,
        algoritmo_principal="Comparacao multi-construtivo",
        observacoes=(
            f"Execucao paralela de {len(construtivos_a_executar)} construtivos "
            f"({', '.join(construtivos_a_executar)}); seed={seed_utilizada}."
        ),
    )

    # ── Parsing / expansao / dominios ────────────────────────────────────────
    experimento.iniciar_etapa("parsing")
    timer.start("Parsing instancia")
    problema = load_ctt(caminho_instancia, debug=False)
    timer.stop("Parsing instancia")
    experimento.finalizar_etapa("parsing")

    _PESOS_SOFT_PADRAO: Dict[str, float] = {
        "estabilidade_sala":    2.0,
        "janelas_professor":    1.0,
        "estabilidade_horario": 3.0,
        "compactacao_curriculo": 1.0,
        "optativas_turno":      1.0,
    }
    pesos_soft = problema.pesos_soft if problema.pesos_soft else _PESOS_SOFT_PADRAO

    experimento.registrar_metadata(
        pesos_soft=pesos_soft,
        parametros_construtivo={
            "construtivos_habilitados": construtivos_a_executar,
            "seed": seed_utilizada,
            "percentual_elite": percentual_elite,
            "heuristica_escolha_aula": "MRV dinâmico (idêntico em todos os construtivos)",
        },
        parametros_tabu=parametros_tabu,
        parametros_alns=parametros_alns,
        tabu_modo_execucao="desativado",
        metodos_melhoria_planejados=[],
    )

    experimento.iniciar_etapa("expansao")
    timer.start("Expansao de aulas")
    aulas = expandir_aulas(problema)
    timer.stop("Expansao de aulas")
    experimento.finalizar_etapa("expansao")

    experimento.iniciar_etapa("dominios")
    timer.start("Construcao de dominios")
    doms = dominios(problema, aulas)
    timer.stop("Construcao de dominios")
    experimento.finalizar_etapa("dominios")

    cache       = construir_cache_hard(problema)
    total_aulas = len(aulas)

    # ── Snapshots opcionais ──────────────────────────────────────────────────
    _snapshot_habilitado   = args.visualizar_construcao
    _dir_visual            = Path(args.dir_visual) if args.dir_visual else raiz / "outputs" / "visualizacao_construcao"
    _snapshot_collector_fo = None
    if _snapshot_habilitado and "fo_gulosa_cpp" in construtivos_a_executar:
        from timetable.visualization.snapshots import SnapshotCollector
        _snapshot_collector_fo = SnapshotCollector()
        print("\n[VISUAL] Captura de snapshots ativada para fo_gulosa_cpp.")

    # ── Loop principal: variantes x construtivos ────────────────────────────
    todos_resultados: Dict[str, Dict[str, Dict[str, Any]]] = {}
    linhas_comparativo: List[dict] = []

    for variante in VARIANTES_JANELAS:
        avaliador_v = Avaliador(
            problema, aulas, cache_hard=cache, pesos_soft=pesos_soft,
            variante_janelas=variante,
        )
        todos_resultados[variante] = {}
        eh_variante_principal = (variante == VARIANTES_JANELAS[0])

        for nome_c in construtivos_a_executar:
            rng_c       = random.Random(seed_utilizada)
            timer_label = f"Construtivo {nome_c} ({variante})"

            experimento.iniciar_etapa(f"construtivo_{nome_c}_{variante}")
            timer.start(timer_label)

            _snap = _snapshot_collector_fo if (eh_variante_principal and nome_c == "fo_gulosa_cpp") else None
            _metrics = experimento.operator_metrics if eh_variante_principal else None

            t0 = time.perf_counter()
            resultado_c = construir_solucao(
                nome_c, problema, aulas, doms,
                cache=cache, avaliador=avaliador_v,
                operator_metrics=_metrics, rng=rng_c,
                percentual_elite=percentual_elite,
                snapshot_collector=_snap,
                explosao_config=PARAMETROS_EXPLOSAO,
            )
            tempo_c = time.perf_counter() - t0
            timer.stop(timer_label)

            sol_c          = resultado_c.solucao
            res_c          = avaliador_v.avaliar(sol_c)
            alocadas_c     = sol_c.total_alocadas()
            nao_alocadas_c = total_aulas - alocadas_c

            experimento.finalizar_etapa(f"construtivo_{nome_c}_{variante}", objetivo_depois=res_c.objetivo)

            if eh_variante_principal:
                experimento.registrar_solucao(origem=nome_c, sol=sol_c, aulas=aulas)
                experimento.registrar_falhas_guloso(resultado_c.falhas, aulas)

            experimento.registrar_comparacao_metodo(
                metodo=nome_c, variante_janelas=variante,
                objetivo_inicial=0.0, objetivo_final=res_c.objetivo,
                tempo_total_s=timer.as_dict().get(timer_label),
                iteracoes=0, melhorias=0,
                alocadas_finais=alocadas_c, nao_alocadas_finais=nao_alocadas_c,
                observacoes=(
                    f"hard_ok={res_c.hard_ok}; falhas={len(resultado_c.falhas)}; elite={percentual_elite:.0%}"
                    if nome_c == "fo_elite"
                    else f"hard_ok={res_c.hard_ok}; falhas={len(resultado_c.falhas)}"
                ),
            )
            experimento.registrar_resultado_variante(
                variante=variante, construtivo=nome_c, res=res_c,
                alocadas=alocadas_c, nao_alocadas=nao_alocadas_c,
                tempo_s=timer.as_dict().get(timer_label),
            )

            todos_resultados[variante][nome_c] = {
                "sol": sol_c, "res": res_c,
                "alocadas": alocadas_c, "nao_alocadas": nao_alocadas_c,
                "falhas": resultado_c.falhas,
            }

            linhas_comparativo.append(construir_linha_comparativo(
                nome_instancia=caminho_instancia.name,
                variante=variante, construtivo=nome_c, res=res_c,
                aulas_alocadas=alocadas_c, nao_alocadas=nao_alocadas_c,
                total_aulas=total_aulas, n_falhas=len(resultado_c.falhas),
                tempo_s=tempo_c,
            ))

            if eh_variante_principal and resultado_c.falhas:
                print(f"  Falhas de alocacao ({len(resultado_c.falhas)}):")
                for falha in resultado_c.falhas[:5]:
                    print(f"    - {falha.id_aula} | tentativas={falha.tentativas} | motivo={falha.motivo_exemplo}")

    # ── Variante de referencia (primeira da lista) ──────────────────────────
    variante_ref = VARIANTES_JANELAS[0]
    resultados_construtivos = todos_resultados[variante_ref]
    avaliador = Avaliador(
        problema, aulas, cache_hard=cache, pesos_soft=pesos_soft,
        variante_janelas=variante_ref,
    )

    # ── HTML de visualizacao (se ativado) ───────────────────────────────────
    if _snapshot_habilitado and _snapshot_collector_fo is not None and len(_snapshot_collector_fo) > 0:
        path_json = _dir_visual / nome_instancia / "snapshots_construcao.json"
        path_html = _dir_visual / nome_instancia / "construcao.html"
        _snapshot_collector_fo.salvar_json(path_json)
        curriculos_dict = {
            cur_id: {
                "cursos": list(getattr(cur, "cursos_obrigatorios", []))
                          + list(getattr(cur, "cursos_optativos", [])),
            }
            for cur_id, cur in problema.curriculos.items()
        }
        gerar_html_construcao(
            snapshots_json=path_json, output_html=path_html,
            dias=problema.dias, periodos_por_dia=problema.periodos_por_dia,
            nome_instancia=nome_instancia, nome_construtivo="fo_gulosa_cpp",
            curriculos_dict=curriculos_dict,
        )
        print(f"\n[VISUAL] Snapshots JSON : {path_json}")
        print(f"[VISUAL] HTML navegavel : {path_html}")

    # ── Tabu Search ─────────────────────────────────────────────────────────
    sol_inicial_tabu = resultados_construtivos.get("guloso", {}).get("sol")
    res_inicial_tabu = resultados_construtivos.get("guloso", {}).get("res")
    modos_tabu = []
    if EXECUTAR_TABU_PURO:    modos_tabu.append(False)
    if EXECUTAR_TABU_HIBRIDO: modos_tabu.append(True)
    if modos_tabu and sol_inicial_tabu is None:
        raise RuntimeError("Tabu Search requer o construtivo 'guloso' habilitado.")

    for usar_ruin_recriate in modos_tabu:
        _executar_tabu(
            usar_ruin_recriate=usar_ruin_recriate,
            sol_inicial=sol_inicial_tabu,
            problema=problema, aulas=aulas, doms=doms,
            avaliador=avaliador, cache=cache,
            experimento=experimento, timer=timer,
            res_gulosa=res_inicial_tabu, parametros_tabu=parametros_tabu,
            seed_utilizada=seed_utilizada,
        )

    # ── ALNS ────────────────────────────────────────────────────────────────
    if EXECUTAR_ALNS:
        sol_inicial_alns = copy.deepcopy(resultados_construtivos.get("guloso", {}).get("sol"))
        res_inicial_alns = resultados_construtivos.get("guloso", {}).get("res")
        if sol_inicial_alns is None:
            raise RuntimeError("ALNS requer o construtivo 'guloso' habilitado.")
        rng_alns = random.Random(seed_utilizada)
        print("\n--- ALNS ---")
        experimento.iniciar_etapa("alns", objetivo_antes=res_inicial_alns.objetivo)
        timer.start("ALNS")
        alns = alns_search(
            sol=sol_inicial_alns, problema=problema, aulas=aulas, doms=doms,
            avaliador=avaliador, cache=cache,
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
        experimento.registrar_solucao(origem="alns", sol=sol_inicial_alns, aulas=aulas)
        experimento.registrar_soft_detalhes(metodo="alns", res_antes=res_inicial_alns, res_depois=res_alns)
        experimento.registrar_comparacao_metodo(
            metodo="alns",
            objetivo_inicial=res_inicial_alns.objetivo,
            objetivo_final=res_alns.objetivo,
            tempo_total_s=timer.as_dict().get("ALNS"),
            iteracoes=alns.iteracoes,
            melhorias=alns.melhorias_best_global,
            alocadas_finais=sol_inicial_alns.total_alocadas(),
            nao_alocadas_finais=total_aulas - sol_inicial_alns.total_alocadas(),
            observacoes=f"aceitos={alns.movimentos_aceitos}; melhorias_corrente={alns.melhorias_corrente}",
        )

    # ── Resumo executivo (melhor construtivo na variante de referencia) ─────
    melhor_nome = min(
        resultados_construtivos,
        key=lambda n: (
            not resultados_construtivos[n]["res"].hard_ok,
            resultados_construtivos[n]["nao_alocadas"],
            resultados_construtivos[n]["res"].objetivo,
        ),
    )
    melhor_info = resultados_construtivos[melhor_nome]
    ref_nome    = "guloso" if "guloso" in resultados_construtivos else construtivos_a_executar[0]
    ref_info    = resultados_construtivos[ref_nome]

    experimento.definir_resumo_execucao(
        total_aulas=total_aulas,
        alocadas_guloso=ref_info["alocadas"],
        nao_alocadas_guloso=ref_info["nao_alocadas"],
        alocadas_final=melhor_info["alocadas"],
        nao_alocadas_final=melhor_info["nao_alocadas"],
        objetivo_guloso=ref_info["res"].objetivo,
        objetivo_final=melhor_info["res"].objetivo,
    )

    # ── Exportacao TXT (formato C++) ────────────────────────────────────────
    salvar_solucao_txt(
        sol=melhor_info["sol"],
        aula_por_id={a.id_aula: a for a in aulas},
        fo=melhor_info["res"].objetivo,
        nome_construtivo=melhor_nome,
        nome_instancia=nome_instancia,
        dir_saida=raiz / "data" / "saidas_construtivo",
    )

    # ── Exportacao PDF (opcional, controlada por GERAR_PDFS_HORARIOS) ──────
    if GERAR_PDFS_HORARIOS:
        experimento.iniciar_etapa("exportacao_pdfs_melhor_construtivo", objetivo_antes=melhor_info["res"].objetivo)
        timer.start("Exportando PDFs (melhor construtivo)")
        dir_pdf = dir_experimentos / "horarios_pdf"
        exportar_pdfs(problema, aulas, melhor_info["sol"], dir_pdf)
        exportar_pdf_analise_fo(
            res=melhor_info["res"], pesos_soft=pesos_soft,
            dir_pdf=dir_pdf, nome_construtivo=melhor_nome, variante_janelas=variante_ref,
        )
        exportar_excel_horarios(
            problema, aulas, melhor_info["sol"],
            dir_xlsx=dir_pdf, nome_arquivo="horarios.xlsx",
        )
        timer.stop("Exportando PDFs (melhor construtivo)")
        experimento.finalizar_etapa("exportacao_pdfs_melhor_construtivo", objetivo_depois=melhor_info["res"].objetivo)

    # ── Exportacao XLSX detalhado da instancia ──────────────────────────────
    experimento.iniciar_etapa("exportacao_xlsx")
    path_xlsx = exportar_experimento_xlsx(
        experimento, dir_experimentos,
        caminho_arquivo=dir_experimentos / f"{run_id}_{nome_instancia}.xlsx",
        max_arquivos=1,
    )
    experimento.finalizar_etapa("exportacao_xlsx")

    # ── Resumo no terminal ──────────────────────────────────────────────────
    print(f"\n--- RESULTADO ({nome_instancia}) ---")
    col_w_c = max(len(n) for n in construtivos_a_executar)
    print(f"  {'variante':<8}  {'construtivo':<{col_w_c}}  {'FO':>9}  {'hard_ok'}  {'alocadas':>8}  {'faltando':>8}")
    print(f"  {'-'*8}  {'-'*col_w_c}  {'-'*9}  {'-'*7}  {'-'*8}  {'-'*8}")
    for variante in VARIANTES_JANELAS:
        for nome_c in construtivos_a_executar:
            info_c = todos_resultados[variante][nome_c]
            print(
                f"  {variante:<8}  {nome_c:<{col_w_c}}  "
                f"{info_c['res'].objetivo:9.4f}  "
                f"{str(info_c['res'].hard_ok):<7}  "
                f"{info_c['alocadas']:>8}  {info_c['nao_alocadas']:>8}"
            )
    print(f"\nMelhor ({variante_ref}): {melhor_nome} | FO={melhor_info['res'].objetivo:.4f}")

    # ── Run summary (1 JSON por instancia) ──────────────────────────────────
    summary: Dict[str, Any] = {
        "run_id":                       run_id,
        "instancia":                    str(caminho_instancia),
        "nome_instancia":               nome_instancia,
        "seed":                         seed_utilizada,
        "percentual_elite":             percentual_elite,
        "construtivos_executados":      list(construtivos_a_executar),
        "variantes_janelas_executadas": VARIANTES_JANELAS,
        "total_aulas":                  total_aulas,
        f"melhor_construtivo_{variante_ref}": melhor_nome,
        "tempos_s":                     timer.as_dict(),
        "experimento_xlsx":             str(path_xlsx),
        "comparacao_metodos":           experimento.comparacao_metodos,
        "resultados_construtivos": {
            nome_c: {
                "objetivo":         info_c["res"].objetivo,
                "hard_ok":          info_c["res"].hard_ok,
                "alocadas":         info_c["alocadas"],
                "nao_alocadas":     info_c["nao_alocadas"],
                "n_falhas":         len(info_c["falhas"]),
                "soft_custos":      info_c["res"].soft_custos,
                "soft_penalidades": info_c["res"].soft_penalidades,
            }
            for nome_c, info_c in resultados_construtivos.items()
        },
        "resultados_todas_variantes": {
            f"{variante}_{nome_c}": {
                "variante_janelas": variante,
                "construtivo":      nome_c,
                "objetivo":         info_c["res"].objetivo,
                "hard_ok":          info_c["res"].hard_ok,
                "alocadas":         info_c["alocadas"],
                "nao_alocadas":     info_c["nao_alocadas"],
                "soft_penalidades": info_c["res"].soft_penalidades,
            }
            for variante, res_variante in todos_resultados.items()
            for nome_c, info_c in res_variante.items()
        },
    }
    salvar_run_summary(
        dir_logs=dir_logs,
        run_id=f"{run_id}_{nome_instancia}",
        payload=summary,
        enabled=ENABLE_RUN_LOGS,
        salvar_latest=True,
        max_runs=max(1, len(INSTANCIAS)),
    )

    return linhas_comparativo


# ══════════════════════════════════════════════════════════════════════════════
# Entry point
# ══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    args = _parse_args(raiz)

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

    todas_linhas: List[dict] = []
    for caminho in instancias_a_executar:
        linhas_inst = _executar_pipeline_instancia(
            caminho_instancia=caminho,
            run_id=run_id,
            args=args,
            raiz=raiz,
            seed_utilizada=seed_utilizada,
            construtivos_a_executar=construtivos_a_executar,
        )
        todas_linhas.extend(linhas_inst)

    # XLSX consolidado cross-instance — apenas no modo lista (>= 2 instancias)
    if args.instancia is None and len(instancias_a_executar) >= 2:
        dir_run = raiz / "outputs" / "experimentos" / run_id
        path_consolidado = exportar_comparativo_instancias(
            linhas=todas_linhas,
            caminho_saida=dir_run / "comparativo_instancias.xlsx",
            construtivos_ativos=construtivos_a_executar,
            variantes_ativas=VARIANTES_JANELAS,
        )
        print(f"\nComparativo consolidado: {path_consolidado}")

    print("\nConcluido.")


if __name__ == "__main__":
    main()
