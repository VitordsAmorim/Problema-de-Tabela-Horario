"""
timetable.experiments.runner
============================

Orquestrador do pipeline experimental para uma instancia.

Recebe uma instancia, configuracao de execucao e parametros, e executa o
fluxo completo: parsing -> dominio -> construtivos -> melhoria opcional
(tabu/ALNS) -> avaliacao -> exportacao de artefatos.

Devolve uma lista de "linhas comparativas" prontas para serem agregadas
cross-instance pelo modulo aggregator (ou pelo cli.py).

Esta separacao mantem o cli.py enxuto (so argparse + invocacao) e permite
que outros frontends (notebooks, app Streamlit) chamem o pipeline
programaticamente sem duplicar codigo.
"""

from __future__ import annotations

import argparse
import copy
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.experiments.pipeline import PESOS_SOFT_PADRAO, ContextoPipeline
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.base import SOLVERS
from timetable.solver.config import (
    PARAMETROS_ALNS,
    PARAMETROS_ALNS_SBPO,
    PARAMETROS_EXPLOSAO,
    PARAMETROS_TABU,
)
from timetable.solver.construtivo import construir_solucao
from timetable.utils.comparativo_exporter import construir_linha_comparativo
from timetable.utils.experiment_exporter import exportar_experimento_xlsx
from timetable.utils.experiment_logger import ExperimentLogger
from timetable.utils.instance_readme import escrever_readme_instancia
from timetable.utils.metrics import Timer
from timetable.utils.run_logger import salvar_run_summary
from timetable.utils.solution_writer import salvar_solucao_txt
from timetable.visualization.construction_html import gerar_html_construcao
from timetable.visualization.export_pipeline import exportar_excel_horarios, exportar_pdfs
from timetable.visualization.export_softs_pdf import (
    exportar_pdf_analise_fo,
    exportar_pdf_comparativo_alns,
)
from timetable.visualization.prints_soft import print_softs_todas


@dataclass(frozen=True)
class ExperimentConfig:
    """
    Bundle de flags de execucao do pipeline.

    Encapsula o que antes eram constantes module-level em cli.py, deixando
    a funcao run_instance() pura e testavel sem precisar editar cli.py.

    Campo ``alns_modo`` controla como o ALNS é distribuído entre construtivos
    quando ``executar_alns=True``:
      - "todos"  → roda ALNS em cada par (variante × construtivo). 12 rodadas.
      - "focado" → roda ALNS apenas no MELHOR construtivo de cada variante,
                   por critério (hard_ok > nao_alocadas > FO). 3 rodadas.
      - "unico"  → roda ALNS apenas no melhor par global (1 rodada).
    """

    variantes_janelas: List[str]
    executar_tabu_puro: bool
    executar_tabu_hibrido: bool
    executar_alns: bool
    enable_run_logs: bool
    gerar_pdfs_horarios: bool
    alns_modo: str = "todos"
    # Qual implementação de ALNS executar quando ``executar_alns=True``:
    #   "sbpo"  → ALNS fiel ao artigo SBPO 2024 (timetable.solver.alns_sbpo).
    #   "proposto" → ALNS proposto do projeto (timetable.solver.alns). "atual" = alias.
    #   "ambos" → roda os dois a partir da mesma solução construtiva e gera
    #             um comparativo por instância (exports canônicos usam "sbpo").
    alns_variante: str = "sbpo"
    # Parametros efetivos dos solvers (defaults de solver/config.py + overrides
    # das tabelas [parametros.*] do TOML). ``None`` = usar os dicts default do
    # codigo, preservando o comportamento historico de quem instancia este
    # config programaticamente (testes, notebooks).
    parametros_tabu: Optional[Dict[str, Any]] = None
    parametros_alns: Optional[Dict[str, Any]] = None
    parametros_alns_sbpo: Optional[Dict[str, Any]] = None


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


def _contexto_para_solver(
    *,
    problema,
    aulas,
    doms,
    cache,
    avaliador,
) -> ContextoPipeline:
    """
    Empacota os objetos ja montados (e instrumentados) pelo runner em um
    ``ContextoPipeline`` para o dispatch uniforme via ``SOLVERS``.
    """
    return ContextoPipeline(
        problema=problema,
        aulas=aulas,
        doms=doms,
        cache=cache,
        avaliador=avaliador,
        pesos_soft=dict(avaliador.pesos_soft),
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
    # Dispatch uniforme via registro SOLVERS (adaptador converte o dict de
    # parametros — inclusive ruin_recriate_config — para a assinatura real).
    ctx_solver = _contexto_para_solver(
        problema=problema, aulas=aulas, doms=doms, cache=cache, avaliador=avaliador
    )
    resultado_solver = SOLVERS["tabu"](
        sol,
        ctx_solver,
        params={**parametros_tabu, "usar_ruin_recriate": usar_ruin_recriate},
        rng=rng,
        operator_metrics=experimento.operator_metrics,
        nome_etapa=nome_metodo,
    )
    tabu = resultado_solver.resultado_bruto
    timer.stop(timer_label)

    resultado = tabu.avaliacao_final
    experimento.finalizar_etapa(nome_metodo, objetivo_depois=resultado.objetivo)
    experimento.registrar_solucao(origem=nome_metodo, sol=sol, aulas=aulas)
    experimento.registrar_soft_detalhes(
        metodo=nome_metodo, res_antes=res_gulosa, res_depois=resultado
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
        f"{titulo} | delta={delta_objetivo:.4f} | alocadas={alocadas} | nao_alocadas={nao_alocadas}"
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


def _executar_alns_em_construtivo(
    *,
    sol_inicial,
    res_inicial,
    avaliador,
    cache,
    problema,
    aulas,
    doms,
    parametros_alns: Dict[str, Any],
    seed_utilizada: int,
    nome_construtivo: str,
    variante: str,
    experimento: ExperimentLogger,
    timer: Timer,
    registrar_no_experimento: bool,
    alns_variante: str = "sbpo",
    parametros_alns_sbpo: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Executa o ALNS partindo de ``sol_inicial`` (já clonada externamente, se
    necessário). Retorna um dicionário com métricas resumidas para o
    consolidador comparativo:

        {
            "fo_antes":        float,
            "fo_depois":       float,
            "iters":           int,
            "aceitos":         int,
            "melhorias_best":  int,
            "tempo_s":         float,
            "sol_pos_alns":    Solucao,   # solução após ALNS (best global)
            "res_pos_alns":    ResultadoAvaliacao,
        }

    ``registrar_no_experimento`` controla se as chamadas a
    ``experimento.iniciar_etapa/finalizar_etapa/registrar_*`` devem ser
    emitidas. Tipicamente passa-se ``True`` apenas para o par
    (variante_ref × construtivo de referência), evitando que ``solucao_alns``
    seja sobrescrita repetidamente. As métricas para o XLSX consolidado são
    sempre retornadas independentemente desse flag.
    """
    etapa_nome = f"alns_{alns_variante}_{nome_construtivo}_{variante}"
    timer_label = f"ALNS-{alns_variante} ({nome_construtivo} | {variante})"

    sol_alns = copy.deepcopy(sol_inicial)
    rng_alns = random.Random(seed_utilizada)

    if registrar_no_experimento:
        experimento.iniciar_etapa("alns", objetivo_antes=res_inicial.objetivo)
    timer.start(timer_label)
    t0 = time.perf_counter()
    # ──────────────────────────────────────────────────────────────────────
    # DESPACHO ENTRE OS DOIS ALNS (seletor ``alns_variante``) via registro
    # SOLVERS (timetable/solver/base.py):
    #   - "sbpo"     → adaptador "alns_sbpo" (fiel ao artigo SBPO 2024).
    #   - "proposto" → adaptador "alns_proposto" (ALNS do projeto).
    # Os adaptadores repassam TODAS as chaves do dict de parametros aceitas
    # pela assinatura do solver real (mesma convencao do baseline de
    # regressao em scripts/baseline_pre_unificacao.py).
    # ──────────────────────────────────────────────────────────────────────
    ctx_solver = _contexto_para_solver(
        problema=problema, aulas=aulas, doms=doms, cache=cache, avaliador=avaliador
    )
    if (alns_variante or "sbpo").lower().strip() == "sbpo":
        nome_solver = "alns_sbpo"
        p = parametros_alns_sbpo or PARAMETROS_ALNS_SBPO
    else:
        nome_solver = "alns_proposto"
        p = parametros_alns
    resultado_solver = SOLVERS[nome_solver](
        sol_alns,
        ctx_solver,
        params=p,
        rng=rng_alns,
        operator_metrics=experimento.operator_metrics if registrar_no_experimento else None,
    )
    alns = resultado_solver.resultado_bruto
    tempo_s = time.perf_counter() - t0
    timer.stop(timer_label)

    res_pos = alns.avaliacao_final
    if registrar_no_experimento:
        experimento.finalizar_etapa("alns", objetivo_depois=res_pos.objetivo)
        experimento.registrar_solucao(origem="alns", sol=sol_alns, aulas=aulas)
        experimento.registrar_soft_detalhes(
            metodo="alns", res_antes=res_inicial, res_depois=res_pos
        )
        experimento.registrar_comparacao_metodo(
            metodo="alns",
            objetivo_inicial=res_inicial.objetivo,
            objetivo_final=res_pos.objetivo,
            tempo_total_s=tempo_s,
            iteracoes=alns.iteracoes,
            melhorias=alns.melhorias_best_global,
            alocadas_finais=sol_alns.total_alocadas(),
            nao_alocadas_finais=len(aulas) - sol_alns.total_alocadas(),
            observacoes=(
                f"construtivo_inicial={nome_construtivo}; "
                f"variante={variante}; "
                f"aceitos={alns.movimentos_aceitos}; "
                f"melhorias_corrente={alns.melhorias_corrente}"
            ),
        )

    return {
        "fo_antes": float(res_inicial.objetivo),
        "fo_depois": float(res_pos.objetivo),
        "iters": int(alns.iteracoes),
        "aceitos": int(alns.movimentos_aceitos),
        "melhorias_best": int(alns.melhorias_best_global),
        "tempo_s": float(tempo_s),
        "sol_pos_alns": sol_alns,
        "res_pos_alns": res_pos,
        "etapa_nome": etapa_nome,
        "alns_resultado": alns,
    }


# ══════════════════════════════════════════════════════════════════════════════
# Pipeline por instancia
# ══════════════════════════════════════════════════════════════════════════════


def run_instance(
    *,
    caminho_instancia: Path,
    run_id: str,
    args: argparse.Namespace,
    raiz: Path,
    seed_utilizada: int,
    construtivos_a_executar: List[str],
    config: "ExperimentConfig",
) -> List[dict]:
    """
    Executa o pipeline completo para UMA instancia. Gera todos os artefatos
    (XLSX detalhado, TXT, JSON, opcionalmente PDFs) e retorna a lista de
    linhas para o consolidador cross-instance.
    """
    nome_instancia = caminho_instancia.stem
    percentual_elite = args.elite
    # Parametros efetivos: os enviados pelo cli.py (defaults + overrides do
    # TOML) ou, se ausentes, os dicts default de solver/config.py.
    parametros_tabu = config.parametros_tabu or PARAMETROS_TABU
    parametros_alns = config.parametros_alns or PARAMETROS_ALNS
    parametros_alns_sbpo = config.parametros_alns_sbpo or PARAMETROS_ALNS_SBPO

    timer = Timer()

    print(f"\n{'='*64}")
    print(f"  INSTANCIA: {caminho_instancia.name}")
    print(f"  Seed: {seed_utilizada} | Construtivos: {', '.join(construtivos_a_executar)}")
    print(f"{'='*64}")

    dir_logs = raiz / "outputs" / "logs"
    dir_logs.mkdir(parents=True, exist_ok=True)
    # Pasta unica por instancia: aglutina experimento.xlsx, horarios.xlsx e PDFs.
    dir_instancia = raiz / "outputs" / "instancias" / nome_instancia
    dir_instancia.mkdir(parents=True, exist_ok=True)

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

    # Pesos default centralizados em timetable/experiments/pipeline.py
    # (mesma fonte usada por app e scripts — fim da copia local).
    pesos_soft = problema.pesos_soft if problema.pesos_soft else PESOS_SOFT_PADRAO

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

    cache = construir_cache_hard(problema)
    total_aulas = len(aulas)

    # ── Snapshots opcionais ──────────────────────────────────────────────────
    _snapshot_habilitado = args.visualizar_construcao
    _dir_visual = (
        Path(args.dir_visual) if args.dir_visual else raiz / "outputs" / "visualizacao_construcao"
    )
    _snapshot_collector_fo = None
    if _snapshot_habilitado and "fo_gulosa_cpp" in construtivos_a_executar:
        from timetable.visualization.snapshots import SnapshotCollector

        _snapshot_collector_fo = SnapshotCollector()
        print("\n[VISUAL] Captura de snapshots ativada para fo_gulosa_cpp.")

    # ── Loop principal: variantes x construtivos ────────────────────────────
    todos_resultados: Dict[str, Dict[str, Dict[str, Any]]] = {}
    linhas_comparativo: List[dict] = []
    # Comparativo entre os dois ALNS (preenchido apenas no modo "ambos").
    linhas_comparativo_metodos: List[dict] = []

    alns_modo_norm = (config.alns_modo or "todos").lower().strip()
    if alns_modo_norm not in ("todos", "focado", "unico"):
        raise ValueError(
            f"config.alns_modo deve ser 'todos', 'focado' ou 'unico'; recebido: "
            f"{config.alns_modo!r}"
        )

    # ╔══════════════════════════════════════════════════════════════╗
    # ║  PASSO 1 — Rodar todos os construtivos para todas as         ║
    # ║  variantes. O ALNS é diferido para depois: no modo 'unico'   ║
    # ║  precisamos do ranking global antes de decidir quem recebe.  ║
    # ╚══════════════════════════════════════════════════════════════╝
    avaliadores_v: Dict[str, Any] = {}
    all_buffers: Dict[str, Dict[str, Any]] = {}

    for variante in config.variantes_janelas:
        avaliador_v = Avaliador(
            problema,
            aulas,
            cache_hard=cache,
            pesos_soft=pesos_soft,
            variante_janelas=variante,
        )
        avaliadores_v[variante] = avaliador_v
        todos_resultados[variante] = {}
        eh_variante_principal = variante == config.variantes_janelas[0]

        buffer_variante: Dict[str, Dict[str, Any]] = {}

        for nome_c in construtivos_a_executar:
            rng_c = random.Random(seed_utilizada)
            timer_label = f"Construtivo {nome_c} ({variante})"

            experimento.iniciar_etapa(f"construtivo_{nome_c}_{variante}")
            timer.start(timer_label)

            _snap = (
                _snapshot_collector_fo
                if (eh_variante_principal and nome_c == "fo_gulosa_cpp")
                else None
            )
            _metrics = experimento.operator_metrics if eh_variante_principal else None

            t0 = time.perf_counter()
            resultado_c = construir_solucao(
                nome_c,
                problema,
                aulas,
                doms,
                cache=cache,
                avaliador=avaliador_v,
                operator_metrics=_metrics,
                rng=rng_c,
                percentual_elite=percentual_elite,
                snapshot_collector=_snap,
                explosao_config=PARAMETROS_EXPLOSAO,
            )
            tempo_c = time.perf_counter() - t0
            timer.stop(timer_label)

            sol_c = resultado_c.solucao
            res_c = avaliador_v.avaliar(sol_c)
            alocadas_c = sol_c.total_alocadas()
            nao_alocadas_c = total_aulas - alocadas_c

            experimento.finalizar_etapa(
                f"construtivo_{nome_c}_{variante}", objetivo_depois=res_c.objetivo
            )

            if eh_variante_principal:
                experimento.registrar_solucao(origem=nome_c, sol=sol_c, aulas=aulas)
                experimento.registrar_falhas_guloso_restricao(resultado_c.falhas, aulas)

            experimento.registrar_comparacao_metodo(
                metodo=nome_c,
                variante_janelas=variante,
                objetivo_inicial=0.0,
                objetivo_final=res_c.objetivo,
                tempo_total_s=timer.as_dict().get(timer_label),
                iteracoes=0,
                melhorias=0,
                alocadas_finais=alocadas_c,
                nao_alocadas_finais=nao_alocadas_c,
                observacoes=(
                    f"hard_ok={res_c.hard_ok}; falhas={len(resultado_c.falhas)}; elite={percentual_elite:.0%}"
                    if nome_c == "fo_elite"
                    else f"hard_ok={res_c.hard_ok}; falhas={len(resultado_c.falhas)}"
                ),
            )
            experimento.registrar_resultado_variante(
                variante=variante,
                construtivo=nome_c,
                res=res_c,
                alocadas=alocadas_c,
                nao_alocadas=nao_alocadas_c,
                tempo_s=timer.as_dict().get(timer_label),
            )

            buffer_variante[nome_c] = {
                "sol": sol_c,
                "res": res_c,
                "alocadas": alocadas_c,
                "nao_alocadas": nao_alocadas_c,
                "falhas": resultado_c.falhas,
                "tempo_c": tempo_c,
                "n_exp_tent": resultado_c.n_explosoes_tentadas,
                "n_exp_suc": resultado_c.n_explosoes_sucesso,
            }

            if eh_variante_principal and resultado_c.falhas:
                print(f"  Falhas de alocacao ({len(resultado_c.falhas)}):")
                for falha in resultado_c.falhas[:5]:
                    print(
                        f"    - {falha.id_aula} | tentativas={falha.tentativas} | motivo={falha.motivo_exemplo}"
                    )

        all_buffers[variante] = buffer_variante

    # ╔══════════════════════════════════════════════════════════════╗
    # ║  Determinar alvos do ALNS conforme alns_modo                 ║
    # ║    todos  → todos os 12 pares (variante × construtivo)       ║
    # ║    focado → melhor construtivo de cada variante (3 rodadas)  ║
    # ║    unico  → melhor par global (1 rodada)                     ║
    # ╚══════════════════════════════════════════════════════════════╝
    def _ranking_key(v: str, n: str) -> tuple:
        b = all_buffers[v][n]
        return (not b["res"].hard_ok, b["nao_alocadas"], b["res"].objetivo)

    if config.executar_alns:
        if alns_modo_norm == "todos":
            alns_targets: Dict[str, List[str]] = {
                v: list(all_buffers[v].keys()) for v in config.variantes_janelas
            }
            for v in config.variantes_janelas:
                print(f"\n[ALNS] variante={v}: modo=todos (todos os construtivos ativos)")
        elif alns_modo_norm == "focado":
            alns_targets = {}
            for v in config.variantes_janelas:
                melhor_c = min(all_buffers[v], key=lambda n, _v=v: _ranking_key(_v, n))
                alns_targets[v] = [melhor_c]
                print(
                    f"\n[ALNS] variante={v}: modo=focado "
                    f"(melhor={melhor_c}, FO={all_buffers[v][melhor_c]['res'].objetivo:.4f})"
                )
        else:  # unico
            melhor_variante, melhor_c_global = min(
                ((v, n) for v in config.variantes_janelas for n in all_buffers[v]),
                key=lambda vn: _ranking_key(vn[0], vn[1]),
            )
            alns_targets = {
                v: ([melhor_c_global] if v == melhor_variante else [])
                for v in config.variantes_janelas
            }
            print(
                f"\n[ALNS] modo=unico: melhor global = "
                f"variante={melhor_variante}, construtivo={melhor_c_global}, "
                f"FO={all_buffers[melhor_variante][melhor_c_global]['res'].objetivo:.4f}"
            )
    else:
        alns_targets = {v: [] for v in config.variantes_janelas}

    # ╔══════════════════════════════════════════════════════════════╗
    # ║  PASSO 2 — Executar ALNS nos alvos e construir               ║
    # ║  todos_resultados / linhas_comparativo.                      ║
    # ╚══════════════════════════════════════════════════════════════╝
    for variante in config.variantes_janelas:
        avaliador_v = avaliadores_v[variante]
        buffer_variante = all_buffers[variante]
        eh_variante_principal = variante == config.variantes_janelas[0]
        construtivos_para_alns = alns_targets[variante]

        for nome_c, pacote in buffer_variante.items():
            sol_c = pacote["sol"]
            res_c = pacote["res"]
            alocadas_c = pacote["alocadas"]
            nao_alocadas_c = pacote["nao_alocadas"]
            tempo_c = pacote["tempo_c"]

            alns_info_linha: dict | None = None
            if nome_c in construtivos_para_alns and sol_c is not None and res_c is not None:
                if alns_modo_norm == "unico":
                    eh_par_referencia = True
                else:
                    eh_par_referencia = (
                        eh_variante_principal and nome_c == "guloso_restricao_mrv_lcv"
                    )

                # Quais ALNS rodar neste par. No modo "ambos", roda os dois a
                # partir da MESMA solução construtiva (cada chamada clona sol_c
                # internamente, então são independentes e comparáveis).
                _variante_cfg = (config.alns_variante or "sbpo").lower().strip()
                if _variante_cfg == "atual":  # alias de compatibilidade (nome antigo)
                    _variante_cfg = "proposto"
                modo_ambos = _variante_cfg == "ambos"
                variantes_a_rodar = ["sbpo", "proposto"] if modo_ambos else [_variante_cfg]

                pacotes_por_variante: Dict[str, Dict[str, Any]] = {}
                for idx, av in enumerate(variantes_a_rodar):
                    # No "ambos", apenas a 1ª (sbpo) registra no experimento,
                    # para não sobrescrever a etapa "alns" e a solução canônica.
                    registrar = eh_par_referencia and (idx == 0)
                    print(
                        f"\n--- ALNS[{av}] ({nome_c} | {variante}) "
                        f"FO_inicial={res_c.objetivo:.4f} ---"
                    )
                    pac = _executar_alns_em_construtivo(
                        sol_inicial=sol_c,
                        res_inicial=res_c,
                        avaliador=avaliador_v,
                        cache=cache,
                        problema=problema,
                        aulas=aulas,
                        doms=doms,
                        parametros_alns=parametros_alns,
                        seed_utilizada=seed_utilizada,
                        nome_construtivo=nome_c,
                        variante=variante,
                        experimento=experimento,
                        timer=timer,
                        registrar_no_experimento=registrar,
                        alns_variante=av,
                        parametros_alns_sbpo=parametros_alns_sbpo,
                    )
                    pacotes_por_variante[av] = pac
                    # Exporta o CSV de estatísticas por destrutivo apenas para a
                    # execução representativa do ALNS "proposto" (que usa os 16
                    # destrutivos de alns_destroy_ops.py). Uma linha por operador.
                    if av == "proposto" and eh_par_referencia:
                        try:
                            from timetable.experiments.destrutivos_stats import (
                                exportar_destrutivos_csv,
                            )

                            _csv_destr = exportar_destrutivos_csv(
                                resultado_alns=pac["alns_resultado"],
                                nome_instancia=nome_instancia,
                                dir_saida=raiz / "outputs" / "analises" / "destrutivos",
                            )
                            print(f"[destrutivos] CSV salvo: {_csv_destr}")
                        except Exception as _e_destr:  # nunca interrompe o experimento
                            print(f"[destrutivos] falha ao exportar CSV: {_e_destr}")
                        # Espelho para os operadores de REPARO (9 genéricos +
                        # 4 soft-específicos). Uma linha por operador.
                        try:
                            from timetable.experiments.reparos_stats import (
                                exportar_reparos_csv,
                            )

                            _csv_rep = exportar_reparos_csv(
                                resultado_alns=pac["alns_resultado"],
                                nome_instancia=nome_instancia,
                                dir_saida=raiz / "outputs" / "analises" / "reparos",
                            )
                            print(f"[reparos] CSV salvo: {_csv_rep}")
                        except Exception as _e_rep:  # nunca interrompe o experimento
                            print(f"[reparos] falha ao exportar CSV: {_e_rep}")
                    print(
                        f"ALNS[{av}] ({nome_c} | {variante}) | "
                        f"FO_pos={pac['fo_depois']:.4f} "
                        f"ganho={pac['fo_antes'] - pac['fo_depois']:+.4f} "
                        f"iters={pac['iters']} aceitos={pac['aceitos']} "
                        f"melhorias_best={pac['melhorias_best']}"
                    )

                # Pacote canônico p/ os exports existentes: "ambos" → sbpo.
                av_canonico = "sbpo" if modo_ambos else variantes_a_rodar[0]
                alns_pacote = pacotes_por_variante[av_canonico]
                alns_info_linha = {
                    "fo_antes": alns_pacote["fo_antes"],
                    "fo_depois": alns_pacote["fo_depois"],
                    "iters": alns_pacote["iters"],
                    "aceitos": alns_pacote["aceitos"],
                    "melhorias_best": alns_pacote["melhorias_best"],
                    "tempo_s": alns_pacote["tempo_s"],
                    "sol_pos_alns": alns_pacote["sol_pos_alns"],
                    "res_pos_alns": alns_pacote["res_pos_alns"],
                }

                # Linha de comparação direta entre os dois métodos (só "ambos").
                if modo_ambos:
                    ps = pacotes_por_variante["sbpo"]
                    pa = pacotes_por_variante["proposto"]
                    linhas_comparativo_metodos.append(
                        {
                            "instancia": caminho_instancia.name,
                            "variante": variante,
                            "construtivo": nome_c,
                            "fo_inicial": float(res_c.objetivo),
                            "sbpo_fo": ps["fo_depois"],
                            "sbpo_ganho": ps["fo_antes"] - ps["fo_depois"],
                            "sbpo_iters": ps["iters"],
                            "sbpo_aceitos": ps["aceitos"],
                            "sbpo_melhorias_best": ps["melhorias_best"],
                            "sbpo_tempo_s": ps["tempo_s"],
                            "proposto_fo": pa["fo_depois"],
                            "proposto_ganho": pa["fo_antes"] - pa["fo_depois"],
                            "proposto_iters": pa["iters"],
                            "proposto_aceitos": pa["aceitos"],
                            "proposto_melhorias_best": pa["melhorias_best"],
                            "proposto_tempo_s": pa["tempo_s"],
                        }
                    )

            todos_resultados[variante][nome_c] = {
                "sol": sol_c,
                "res": res_c,
                "alocadas": alocadas_c,
                "nao_alocadas": nao_alocadas_c,
                "falhas": pacote["falhas"],
                "alns": alns_info_linha,
            }

            linhas_comparativo.append(
                construir_linha_comparativo(
                    nome_instancia=caminho_instancia.name,
                    variante=variante,
                    construtivo=nome_c,
                    res=res_c,
                    aulas_alocadas=alocadas_c,
                    nao_alocadas=nao_alocadas_c,
                    total_aulas=total_aulas,
                    n_falhas=len(pacote["falhas"]),
                    tempo_s=tempo_c,
                    n_explosoes_tentadas=pacote["n_exp_tent"],
                    n_explosoes_sucesso=pacote["n_exp_suc"],
                    alns_info=alns_info_linha,
                )
            )

    # ── Comparativo entre os dois ALNS (apenas no modo "ambos") ─────────────
    if (config.alns_variante or "").lower().strip() == "ambos" and linhas_comparativo_metodos:
        from timetable.utils.comparativo_alns_exporter import (
            exportar_comparativo_alns_metodos,
            imprimir_comparativo_alns_metodos,
        )

        imprimir_comparativo_alns_metodos(linhas_comparativo_metodos)
        path_cmp_alns = exportar_comparativo_alns_metodos(
            linhas=linhas_comparativo_metodos,
            caminho_saida=dir_instancia / "comparativo_alns_metodos.xlsx",
        )
        print(f"\nComparativo ALNS (sbpo x atual): {path_cmp_alns}")

    # ── Variante de referencia (primeira da lista) ──────────────────────────
    variante_ref = config.variantes_janelas[0]
    resultados_construtivos = todos_resultados[variante_ref]
    avaliador = Avaliador(
        problema,
        aulas,
        cache_hard=cache,
        pesos_soft=pesos_soft,
        variante_janelas=variante_ref,
    )

    # ── HTML de visualizacao (se ativado) ───────────────────────────────────
    if (
        _snapshot_habilitado
        and _snapshot_collector_fo is not None
        and len(_snapshot_collector_fo) > 0
    ):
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
            snapshots_json=path_json,
            output_html=path_html,
            dias=problema.dias,
            horarios_por_dia=problema.horarios_por_dia,
            nome_instancia=nome_instancia,
            nome_construtivo="fo_gulosa_cpp",
            curriculos_dict=curriculos_dict,
        )
        print(f"\n[VISUAL] Snapshots JSON : {path_json}")
        print(f"[VISUAL] HTML navegavel : {path_html}")

    # ── Tabu Search ─────────────────────────────────────────────────────────
    sol_inicial_tabu = resultados_construtivos.get("guloso_restricao_mrv_lcv", {}).get("sol")
    res_inicial_tabu = resultados_construtivos.get("guloso_restricao_mrv_lcv", {}).get("res")
    modos_tabu = []
    if config.executar_tabu_puro:
        modos_tabu.append(False)
    if config.executar_tabu_hibrido:
        modos_tabu.append(True)
    if modos_tabu and sol_inicial_tabu is None:
        raise RuntimeError(
            "Tabu Search requer o construtivo 'guloso_restricao_mrv_lcv' habilitado."
        )

    for usar_ruin_recriate in modos_tabu:
        _executar_tabu(
            usar_ruin_recriate=usar_ruin_recriate,
            sol_inicial=sol_inicial_tabu,
            problema=problema,
            aulas=aulas,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            experimento=experimento,
            timer=timer,
            res_gulosa=res_inicial_tabu,
            parametros_tabu=parametros_tabu,
            seed_utilizada=seed_utilizada,
        )

    # ── ALNS ────────────────────────────────────────────────────────────────
    # O ALNS agora é executado DENTRO do loop principal (uma vez por par
    # variante × construtivo) — modo amplo — ou apenas no melhor construtivo
    # por variante — modo focado, conforme config.alns_modo. As métricas são
    # integradas a cada linha via construir_linha_comparativo(..., alns_info=...).
    # Ver _executar_alns_em_construtivo() acima.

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
    ref_nome = "guloso" if "guloso" in resultados_construtivos else construtivos_a_executar[0]
    ref_info = resultados_construtivos[ref_nome]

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
    # Saída gerada vai para outputs/ (data/ contém apenas entradas; as
    # soluções C++ de referência permanecem em data/solucoes_cpp como insumo
    # de comparação, não como destino de escrita).
    salvar_solucao_txt(
        sol=melhor_info["sol"],
        aula_por_id={a.id_aula: a for a in aulas},
        fo=melhor_info["res"].objetivo,
        nome_construtivo=melhor_nome,
        nome_instancia=nome_instancia,
        dir_saida=raiz / "outputs" / "solucoes",
    )

    # ── Exportacao PDF (opcional, controlada por config.gerar_pdfs_horarios) ──────
    if config.gerar_pdfs_horarios:
        experimento.iniciar_etapa(
            "exportacao_pdfs_melhor_construtivo", objetivo_antes=melhor_info["res"].objetivo
        )
        timer.start("Exportando PDFs (melhor construtivo)")

        # ── Pasta 1: melhor resultado dos construtivos ───────────────────────
        dir_melhor = dir_instancia / "melhor_construtivo"
        exportar_pdfs(problema, aulas, melhor_info["sol"], dir_melhor)
        exportar_pdf_analise_fo(
            res=melhor_info["res"],
            pesos_soft=pesos_soft,
            dir_pdf=dir_melhor,
            nome_construtivo=melhor_nome,
            variante_janelas=variante_ref,
        )
        exportar_excel_horarios(
            problema,
            aulas,
            melhor_info["sol"],
            dir_xlsx=dir_melhor,
            nome_arquivo="01_horarios.xlsx",
            res=melhor_info["res"],
            pesos_soft=pesos_soft,
            nome_construtivo=melhor_nome,
            variante_janelas=variante_ref,
        )

        # ── Pasta 2: resultado pós-ALNS (se ALNS foi executado) ─────────────
        alns_sol = None
        alns_res = None
        alns_nome_c = None
        alns_variante = None
        for _v in config.variantes_janelas:
            for _n, _info in todos_resultados[_v].items():
                _alns = _info.get("alns")
                if _alns and _alns.get("sol_pos_alns") is not None:
                    if alns_res is None or _alns["fo_depois"] < alns_res.objetivo:
                        alns_sol = _alns["sol_pos_alns"]
                        alns_res = _alns["res_pos_alns"]
                        alns_nome_c = _n
                        alns_variante = _v

        if alns_sol is not None:
            dir_alns = dir_instancia / "pos_alns"
            exportar_pdfs(problema, aulas, alns_sol, dir_alns)
            exportar_pdf_analise_fo(
                res=alns_res,
                pesos_soft=pesos_soft,
                dir_pdf=dir_alns,
                nome_construtivo=f"alns_{alns_nome_c}",
                variante_janelas=alns_variante,
            )
            exportar_excel_horarios(
                problema,
                aulas,
                alns_sol,
                dir_xlsx=dir_alns,
                nome_arquivo="01_horarios.xlsx",
                res=alns_res,
                pesos_soft=pesos_soft,
                nome_construtivo=f"alns_{alns_nome_c}",
                variante_janelas=alns_variante,
            )
            exportar_pdf_comparativo_alns(
                res_antes=melhor_info["res"],
                res_depois=alns_res,
                pesos_soft=pesos_soft,
                nome_construtivo=melhor_nome,
                variante_janelas=variante_ref,
                dir_saida=dir_instancia,
            )

        timer.stop("Exportando PDFs (melhor construtivo)")
        experimento.finalizar_etapa(
            "exportacao_pdfs_melhor_construtivo", objetivo_depois=melhor_info["res"].objetivo
        )

    # ── Exportacao XLSX detalhado da instancia ──────────────────────────────
    experimento.iniciar_etapa("exportacao_xlsx")
    path_xlsx = exportar_experimento_xlsx(
        experimento,
        dir_instancia,
        caminho_arquivo=dir_instancia / "experimento.xlsx",
        max_arquivos=1,
    )
    experimento.finalizar_etapa("exportacao_xlsx")

    # ── Resumo no terminal ──────────────────────────────────────────────────
    print(f"\n--- RESULTADO ({nome_instancia}) ---")
    col_w_c = max(len(n) for n in construtivos_a_executar)
    print(
        f"  {'variante':<8}  {'construtivo':<{col_w_c}}  {'FO':>9}  {'hard_ok'}  {'alocadas':>8}  {'faltando':>8}"
    )
    print(f"  {'-'*8}  {'-'*col_w_c}  {'-'*9}  {'-'*7}  {'-'*8}  {'-'*8}")
    for variante in config.variantes_janelas:
        for nome_c in construtivos_a_executar:
            info_c = todos_resultados[variante][nome_c]
            print(
                f"  {variante:<8}  {nome_c:<{col_w_c}}  "
                f"{info_c['res'].objetivo:9.4f}  "
                f"{str(info_c['res'].hard_ok):<7}  "
                f"{info_c['alocadas']:>8}  {info_c['nao_alocadas']:>8}"
            )
    print(f"\nMelhor ({variante_ref}): {melhor_nome} | FO={melhor_info['res'].objetivo:.4f}")

    # Resultado pós-ALNS (se executado)
    for _v in config.variantes_janelas:
        for _n, _info in todos_resultados[_v].items():
            _alns = _info.get("alns")
            if _alns and _alns.get("sol_pos_alns") is not None:
                ganho = _alns["fo_antes"] - _alns["fo_depois"]
                print(
                    f"Pós-ALNS ({_v}): {_n} | "
                    f"FO={_alns['fo_depois']:.4f} "
                    f"(antes={_alns['fo_antes']:.4f}, ganho={ganho:+.4f})"
                )

    # ── Run summary (1 JSON por instancia) ──────────────────────────────────
    summary: Dict[str, Any] = {
        "run_id": run_id,
        "instancia": str(caminho_instancia),
        "nome_instancia": nome_instancia,
        "seed": seed_utilizada,
        "percentual_elite": percentual_elite,
        "construtivos_executados": list(construtivos_a_executar),
        "variantes_janelas_executadas": config.variantes_janelas,
        "total_aulas": total_aulas,
        f"melhor_construtivo_{variante_ref}": melhor_nome,
        "tempos_s": timer.as_dict(),
        "experimento_xlsx": str(path_xlsx),
        "comparacao_metodos": experimento.comparacao_metodos,
        "resultados_construtivos": {
            nome_c: {
                "objetivo": info_c["res"].objetivo,
                "hard_ok": info_c["res"].hard_ok,
                "alocadas": info_c["alocadas"],
                "nao_alocadas": info_c["nao_alocadas"],
                "n_falhas": len(info_c["falhas"]),
                "soft_custos": info_c["res"].soft_custos,
                "soft_penalidades": info_c["res"].soft_penalidades,
            }
            for nome_c, info_c in resultados_construtivos.items()
        },
        "resultados_todas_variantes": {
            f"{variante}_{nome_c}": {
                "variante_janelas": variante,
                "construtivo": nome_c,
                "objetivo": info_c["res"].objetivo,
                "hard_ok": info_c["res"].hard_ok,
                "alocadas": info_c["alocadas"],
                "nao_alocadas": info_c["nao_alocadas"],
                "soft_penalidades": info_c["res"].soft_penalidades,
            }
            for variante, res_variante in todos_resultados.items()
            for nome_c, info_c in res_variante.items()
        },
    }
    # nome do arquivo = nome da instancia (sobrescreve a cada run).
    # O run_id fica registrado dentro do proprio payload para rastreabilidade.
    salvar_run_summary(
        dir_logs=dir_logs,
        nome_arquivo=nome_instancia,
        payload=summary,
        enabled=config.enable_run_logs,
    )

    return linhas_comparativo
