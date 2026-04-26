"""
timetable.cli
=============

Ponto de entrada do projeto de tabela-horario.

Modo padrão de execução (multi-construtivo):
    Executa todos os 4 construtivos a partir do mesmo ponto de partida
    (mesmos domínios, cache e seed) e registra todos os resultados no Excel.
    O controle de quais construtivos executar é feito por flags booleanas
    dentro de main() — não há necessidade de argumento de linha de comando.

Como executar na raiz do repositorio:

    python -m timetable.cli
    python -m timetable.cli data/instances/ALG_20232.txt
    python -m timetable.cli data/instances/ALG_20232.txt --seed 42
    python -m timetable.cli data/instances/ALG_20232.txt --seed 42 --elite 0.5

Construtivos disponíveis (controlados por flags internas):
    guloso       – MRV dinâmico + LCV aproximado (baseline determinístico).
    aleatorio    – MRV dinâmico + seleção aleatória entre candidatos viáveis.
    fo_gulosa_cpp – MRV dinâmico + candidato de menor impacto na FO soft (equivalente ao construtor_ic C++).
    fo_elite     – MRV dinâmico + aleatório dentro dos top --elite% pela FO.

Algoritmos de melhoria (controlados por flags em main()):
    Tabu Search pura, Tabu Search híbrida, ALNS.
    Por padrão todas as flags de melhoria estão em False.
    Para ativar, edite as flags EXECUTAR_TABU_PURO, EXECUTAR_TABU_HIBRIDO
    e EXECUTAR_ALNS dentro de main(). Os parâmetros ficam em solver/config.py.
"""

from __future__ import annotations

import argparse
import copy
import random
from pathlib import Path
from typing import Any, Dict

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.alns import alns_search
from timetable.solver.config import PARAMETROS_ALNS, PARAMETROS_EXPLOSAO, PARAMETROS_TABU
from timetable.solver.construtivo import CONSTRUTIVOS_DISPONIVEIS, construir_solucao
from timetable.solver.ruin_recriate import RuinRecriateConfig
from timetable.solver.tabu_search import tabu_search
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


def _parse_args(raiz: Path) -> argparse.Namespace:
    caminho_padrao = raiz / "data" / "instances" / "ALG_20232.txt"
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
        "--seed",
        type=int,
        default=42,
        help="Seed para reprodutibilidade. Padrao: 42.",
    )
    parser.add_argument(
        "--elite",
        type=float,
        default=0.5,
        metavar="FRAC",
        help=(
            "Percentual de elite para o construtivo fo_elite (0 < elite <= 1). "
            "Ignorado pelos demais construtivos. Padrao: 0.5."
        ),
    )
    parser.add_argument(
        "--visualizar-construcao",
        action="store_true",
        default=False,
        help=(
            "Captura snapshots passo a passo do construtivo fo_gulosa_cpp e gera "
            "um HTML navegavel. Sem este flag, nenhum overhead de instrumentacao "
            "e adicionado. Saida padrao: outputs/visualizacao_construcao/."
        ),
    )
    parser.add_argument(
        "--dir-visual",
        default=None,
        metavar="DIR",
        help=(
            "Diretorio de saida para snapshots JSON e HTML de visualizacao. "
            "Padrao: outputs/visualizacao_construcao/."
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
    max_run_logs    = 2

    # ------------------------------------------------------------------
    # Controle de quais construtivos executar
    # Altere as flags abaixo para ativar/desativar cada um.
    # ------------------------------------------------------------------
    EXECUTAR_GULOSO    = True
    EXECUTAR_ALEATORIO = True
    EXECUTAR_FO_GULOSA_CPP = True   # Equivalente ao construtor_ic (C++): MRV + menor ΔFO
    EXECUTAR_FO_ELITE  = True

    # ------------------------------------------------------------------
    # Algoritmos de melhoria — desativados por padrão.
    # Altere as flags abaixo para True para ativar cada algoritmo.
    # Parâmetros de cada algoritmo ficam em timetable/solver/config.py.
    # ------------------------------------------------------------------
    EXECUTAR_TABU_PURO    = False  # Tabu Search sem Ruin & Recreate
    EXECUTAR_TABU_HIBRIDO = False  # Tabu Search com Ruin & Recreate
    EXECUTAR_ALNS         = False  # Adaptive Large Neighborhood Search

    construtivos_a_executar: list[str] = []
    if EXECUTAR_GULOSO:
        construtivos_a_executar.append("guloso")
    if EXECUTAR_ALEATORIO:
        construtivos_a_executar.append("aleatorio")
    if EXECUTAR_FO_GULOSA_CPP:
        construtivos_a_executar.append("fo_gulosa_cpp")
    if EXECUTAR_FO_ELITE:
        construtivos_a_executar.append("fo_elite")

    if not construtivos_a_executar:
        raise RuntimeError("Nenhum construtivo habilitado. Ative ao menos um flag EXECUTAR_* em main().")

    # ------------------------------------------------------------------
    # Parâmetros oriundos da linha de comando
    # ------------------------------------------------------------------
    percentual_elite = args.elite
    seed_arg         = args.seed

    if not (0.0 < percentual_elite <= 1.0):
        raise ValueError(
            f"O argumento --elite deve estar no intervalo (0, 1]. "
            f"Valor recebido: {percentual_elite}."
        )

    # Parâmetros dos algoritmos de melhoria vêm de timetable/solver/config.py
    parametros_tabu = PARAMETROS_TABU
    parametros_alns = PARAMETROS_ALNS

    timer = Timer()
    seed_utilizada = configurar_seed(seed=seed_arg)
    run_id = gerar_run_id(seed_utilizada)

    print("--- PIPELINE EXPERIMENTAL ---")
    print(f"Construtivos habilitados : {', '.join(construtivos_a_executar)}")
    print(f"Seed utilizada           : {seed_utilizada}")
    print(f"Percentual de elite      : {percentual_elite:.2%}  (usado em fo_elite)")
    ativos = [n for n, f in [("tabu_puro", EXECUTAR_TABU_PURO), ("tabu_hibrido", EXECUTAR_TABU_HIBRIDO), ("alns", EXECUTAR_ALNS)] if f]
    print(f"Algoritmos de melhoria   : {', '.join(ativos) if ativos else 'desativados'}")
    print("Lendo:", caminho_instancia)
    print("Existe:", caminho_instancia.exists(), "\n")

    dir_logs = raiz / "outputs" / "logs"
    dir_logs.mkdir(parents=True, exist_ok=True)
    dir_experimentos = raiz / "outputs" / "experimentos"

    experimento = ExperimentLogger(
        run_id=run_id,
        seed=seed_utilizada,
        instancia=caminho_instancia,
        algoritmo_principal="Comparacao multi-construtivo",
        observacoes=(
            f"Execucao paralela de {len(construtivos_a_executar)} construtivos "
            f"({', '.join(construtivos_a_executar)}) a partir do mesmo ponto de partida, "
            f"seed={seed_utilizada}."
        ),
    )
    # ------------------------------------------------------------------
    # Parsing, expansão e domínios (compartilhados por todos os construtivos)
    # ------------------------------------------------------------------
    experimento.iniciar_etapa("parsing")
    timer.start("Parsing instancia")
    problema = load_ctt(caminho_instancia, debug=True)
    timer.stop("Parsing instancia")
    experimento.finalizar_etapa("parsing")

    # Pesos lidos diretamente da seção PESOS_SOFT: do arquivo de entrada.
    # Se o arquivo não tiver essa seção, usa os defaults abaixo como fallback.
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

    # ------------------------------------------------------------------
    # Variantes da restrição janelas_professor
    #   v1 – gaps internos (span − qtd_aulas): métrica original
    #   v2 – aulas isoladas, todos os dias penalizados (inclusive dia único)
    #   v3 – aulas isoladas, dias com apenas 1 aula isentos de penalidade
    # ------------------------------------------------------------------
    VARIANTES_JANELAS = ["v1", "v2", "v3"]
    DESCRICAO_VARIANTES_JANELAS = {
        "v1": "gaps internos (span - qtd_aulas)",
        "v2": "aulas isoladas — todos os dias penalizados",
        "v3": "aulas isoladas — dias com aula única isentos",
    }

    # ------------------------------------------------------------------
    # Loop principal: 3 variantes × N construtivos = até 12 experimentos
    # ------------------------------------------------------------------
    total_aulas = len(aulas)

    # Prepara coletor de snapshots — só ativo para fo_gulosa_cpp quando solicitado
    _snapshot_habilitado = args.visualizar_construcao
    _dir_visual = Path(args.dir_visual) if args.dir_visual else raiz / "outputs" / "visualizacao_construcao"
    _snapshot_collector_fo = None
    if _snapshot_habilitado and "fo_gulosa_cpp" in construtivos_a_executar:
        from timetable.visualization.snapshots import SnapshotCollector
        _snapshot_collector_fo = SnapshotCollector()
        print("\n[VISUAL] Captura de snapshots ativada para fo_gulosa_cpp.")

    # Armazena resultados de todas as combinações (variante × construtivo)
    todos_resultados: Dict[str, Dict[str, Dict[str, Any]]] = {}
    # {variante -> {nome_c -> {"sol", "res", "alocadas", "nao_alocadas", "falhas"}}}

    for variante in VARIANTES_JANELAS:
        print(
            f"\n{'='*60}\n"
            f"VARIANTE JANELAS_PROFESSOR: {variante} "
            f"— {DESCRICAO_VARIANTES_JANELAS[variante]}\n"
            f"{'='*60}"
        )

        avaliador_v = Avaliador(
            problema,
            aulas,
            cache_hard=cache,
            pesos_soft=pesos_soft,
            variante_janelas=variante,
        )

        todos_resultados[variante] = {}
        eh_variante_principal = (variante == "v1")

        for nome_c in construtivos_a_executar:
            # rng independente: mesma seed base → resultados reproduzíveis entre variantes
            rng_c = random.Random(seed_utilizada)
            timer_label = f"Construtivo {nome_c} ({variante})"

            print(f"\n--- CONSTRUTIVO: {nome_c.upper()} [{variante}] ---")
            experimento.iniciar_etapa(f"construtivo_{nome_c}_{variante}")
            timer.start(timer_label)

            # Coletor de snapshots: apenas v1 + fo_gulosa_cpp (zero overhead nos demais)
            _snap = (
                _snapshot_collector_fo
                if eh_variante_principal and nome_c == "fo_gulosa_cpp"
                else None
            )

            # operator_metrics: rastreado apenas para v1 (evita contagem duplicada)
            _metrics = experimento.operator_metrics if eh_variante_principal else None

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

            timer.stop(timer_label)

            sol_c          = resultado_c.solucao
            res_c          = avaliador_v.avaliar(sol_c)
            alocadas_c     = sol_c.total_alocadas()
            nao_alocadas_c = total_aulas - alocadas_c

            experimento.finalizar_etapa(
                f"construtivo_{nome_c}_{variante}",
                objetivo_depois=res_c.objetivo,
            )

            # Solução e falhas: registradas apenas para a variante principal (v1)
            # para manter compatibilidade com as abas de solução existentes.
            if eh_variante_principal:
                experimento.registrar_solucao(origem=nome_c, sol=sol_c, aulas=aulas)
                experimento.registrar_falhas_guloso(resultado_c.falhas, aulas)

            # Comparação de métodos — inclui variante para filtro no Excel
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
                    f"hard_ok={res_c.hard_ok}; "
                    f"falhas={len(resultado_c.falhas)}; "
                    f"elite={percentual_elite:.0%}" if nome_c == "fo_elite" else
                    f"hard_ok={res_c.hard_ok}; falhas={len(resultado_c.falhas)}"
                ),
            )

            # Aba de comparação cruzada (variante × construtivo)
            experimento.registrar_resultado_variante(
                variante=variante,
                construtivo=nome_c,
                res=res_c,
                alocadas=alocadas_c,
                nao_alocadas=nao_alocadas_c,
                tempo_s=timer.as_dict().get(timer_label),
            )

            todos_resultados[variante][nome_c] = {
                "sol":          sol_c,
                "res":          res_c,
                "alocadas":     alocadas_c,
                "nao_alocadas": nao_alocadas_c,
                "falhas":       resultado_c.falhas,
            }

            print(
                f"CONSTRUTIVO {nome_c.upper()} [{variante}] | "
                f"FO={res_c.objetivo:.4f} | hard_ok={res_c.hard_ok} | "
                f"alocadas={alocadas_c} | nao_alocadas={nao_alocadas_c}"
            )
            if eh_variante_principal and resultado_c.falhas:
                print(f"  Falhas de alocacao ({len(resultado_c.falhas)}):")
                for falha in resultado_c.falhas[:5]:
                    print(
                        f"    - {falha.id_aula} | tentativas={falha.tentativas} | "
                        f"motivo={falha.motivo_exemplo}"
                    )

    # ------------------------------------------------------------------
    # Seleciona o melhor resultado entre todas as 12 combinações
    # (variante × construtivo) para exportação de PDFs e resumo.
    # ------------------------------------------------------------------
    # Para fins de exportação e resumo, usa os resultados da variante v1
    # (mantém comportamento original) e também avalia o melhor global.
    resultados_construtivos: Dict[str, Dict[str, Any]] = todos_resultados["v1"]
    avaliador = Avaliador(
        problema,
        aulas,
        cache_hard=cache,
        pesos_soft=pesos_soft,
        variante_janelas="v1",
    )

    # ------------------------------------------------------------------
    # Geração do HTML de visualização (se ativado)
    # ------------------------------------------------------------------
    if _snapshot_habilitado and _snapshot_collector_fo is not None and len(_snapshot_collector_fo) > 0:
        nome_inst = caminho_instancia.stem
        path_json = _dir_visual / nome_inst / "snapshots_construcao.json"
        path_html = _dir_visual / nome_inst / "construcao.html"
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
            periodos_por_dia=problema.periodos_por_dia,
            nome_instancia=nome_inst,
            nome_construtivo="fo_gulosa_cpp",
            curriculos_dict=curriculos_dict,
        )
        print(f"\n[VISUAL] Snapshots JSON : {path_json}")
        print(f"[VISUAL] HTML navegavel : {path_html}")

    # ------------------------------------------------------------------
    # Tabu Search — pura e/ou híbrida
    # Controlado por EXECUTAR_TABU_PURO e EXECUTAR_TABU_HIBRIDO acima.
    # ------------------------------------------------------------------
    sol_inicial_tabu = resultados_construtivos.get("guloso", {}).get("sol")
    res_inicial_tabu = resultados_construtivos.get("guloso", {}).get("res")

    modos_tabu = []
    if EXECUTAR_TABU_PURO:
        modos_tabu.append(False)
    if EXECUTAR_TABU_HIBRIDO:
        modos_tabu.append(True)

    if modos_tabu and sol_inicial_tabu is None:
        raise RuntimeError("Tabu Search requer o construtivo 'guloso' habilitado.")

    tabu_resultados: Dict[str, Dict[str, Any]] = {}
    for usar_ruin_recriate in modos_tabu:
        info_tabu = _executar_tabu(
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
        tabu_resultados[info_tabu["nome"]] = info_tabu

    # ------------------------------------------------------------------
    # ALNS — Adaptive Large Neighborhood Search
    # Controlado por EXECUTAR_ALNS acima.
    # ------------------------------------------------------------------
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
            sol=sol_inicial_alns,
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
        experimento.registrar_solucao(origem="alns", sol=sol_inicial_alns, aulas=aulas)
        experimento.registrar_soft_detalhes(
            metodo="alns",
            res_antes=res_inicial_alns,
            res_depois=res_alns,
        )
        experimento.registrar_comparacao_metodo(
            metodo="alns",
            objetivo_inicial=res_inicial_alns.objetivo,
            objetivo_final=res_alns.objetivo,
            tempo_total_s=timer.as_dict().get("ALNS"),
            iteracoes=alns.iteracoes,
            melhorias=alns.melhorias_best_global,
            alocadas_finais=sol_inicial_alns.total_alocadas(),
            nao_alocadas_finais=total_aulas - sol_inicial_alns.total_alocadas(),
            observacoes=(
                f"aceitos={alns.movimentos_aceitos}; "
                f"melhorias_corrente={alns.melhorias_corrente}"
            ),
        )

    # ------------------------------------------------------------------
    # Resumo executivo — melhor construtivo viável (hard_ok + menor FO)
    # Critério de seleção (em ordem de prioridade):
    #   1. Soluções viáveis (hard_ok=True) antes de inviáveis
    #   2. Menor número de aulas não alocadas
    #   3. Menor FO (desempate final)
    # ------------------------------------------------------------------
    melhor_nome = min(
        resultados_construtivos,
        key=lambda n: (
            not resultados_construtivos[n]["res"].hard_ok,   # viáveis primeiro
            resultados_construtivos[n]["nao_alocadas"],      # menos aulas faltando
            resultados_construtivos[n]["res"].objetivo,      # menor FO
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

    # ------------------------------------------------------------------
    # Exportação TXT — formato compatível com construtor_ic (C++)
    # Salva em: data/saidas_construtivo/{instancia}/saida_melhor_{construtivo}.txt
    # ------------------------------------------------------------------
    dir_saidas_construtivo = raiz / "data" / "saidas_construtivo"
    path_txt = salvar_solucao_txt(
        sol=melhor_info["sol"],
        aula_por_id={a.id_aula: a for a in aulas},
        fo=melhor_info["res"].objetivo,
        nome_construtivo=melhor_nome,
        nome_instancia=caminho_instancia.stem,
        dir_saida=dir_saidas_construtivo,
    )
    print(f"\nSolucao TXT salva em    : {path_txt}")

    # ------------------------------------------------------------------
    # Exportação PDF — melhor construtivo
    # ------------------------------------------------------------------
    experimento.iniciar_etapa("exportacao_pdfs_melhor_construtivo", objetivo_antes=melhor_info["res"].objetivo)
    timer.start("Exportando PDFs (melhor construtivo)")
    print("\n--- EXPORTANDO GRADES (MELHOR CONSTRUTIVO) ---")
    dir_pdf = raiz / "outputs" / "horarios_pdf" / "melhor_construtivo"
    saidas_pdf = exportar_pdfs(problema, aulas, melhor_info["sol"], dir_pdf)
    print("PDF - Horario por sala:", saidas_pdf["por_sala"])
    print("PDF - Curriculos      :", saidas_pdf["curriculos"])
    print("PDF - Professores     :", saidas_pdf["professores"])
    path_analise_fo = exportar_pdf_analise_fo(
        res=melhor_info["res"],
        pesos_soft=pesos_soft,
        dir_pdf=dir_pdf,
        nome_construtivo=melhor_nome,
        variante_janelas="v1",
    )
    print("PDF - Analise FO      :", path_analise_fo)
    path_xlsx_horarios = exportar_excel_horarios(
        problema, aulas, melhor_info["sol"],
        dir_xlsx=dir_pdf,
        nome_arquivo="horarios.xlsx",
    )
    print("XLSX - Horarios       :", path_xlsx_horarios)
    timer.stop("Exportando PDFs (melhor construtivo)")
    experimento.finalizar_etapa("exportacao_pdfs_melhor_construtivo", objetivo_depois=melhor_info["res"].objetivo)

    # ------------------------------------------------------------------
    # Exportação XLSX — inclui todos os construtivos
    # ------------------------------------------------------------------
    experimento.iniciar_etapa("exportacao_xlsx")
    path_xlsx = exportar_experimento_xlsx(experimento, dir_experimentos)
    experimento.finalizar_etapa("exportacao_xlsx")
    # Segunda chamada com caminho fixo para sobrescrever o arquivo (sem retenção)
    path_xlsx = exportar_experimento_xlsx(
        experimento,
        dir_experimentos,
        caminho_arquivo=path_xlsx,
        max_arquivos=1,
    )

    # ------------------------------------------------------------------
    # Resultado final no terminal — tabela de todas as 12 combinações
    # ------------------------------------------------------------------
    print("\n--- RESULTADO ---")
    print(f"Seed utilizada          : {seed_utilizada}")
    print(f"Total de aulas          : {total_aulas}")
    print(f"Variantes executadas    : {', '.join(VARIANTES_JANELAS)}")
    print(f"Construtivos executados : {', '.join(construtivos_a_executar)}")
    print("")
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
                f"{info_c['alocadas']:>8}  "
                f"{info_c['nao_alocadas']:>8}"
            )
    print("")
    print(f"Melhor (v1): {melhor_nome} | FO={resultados_construtivos[melhor_nome]['res'].objetivo:.4f}")

    # ------------------------------------------------------------------
    # Run summary (JSON)
    # ------------------------------------------------------------------
    summary: Dict[str, Any] = {
        "run_id": run_id,
        "seed": seed_utilizada,
        "percentual_elite": percentual_elite,
        "instancia": str(caminho_instancia),
        "construtivos_executados": list(construtivos_a_executar),
        "variantes_janelas_executadas": VARIANTES_JANELAS,
        "total_aulas": total_aulas,
        "melhor_construtivo_v1": melhor_nome,
        "tempos_s": timer.as_dict(),
        "experimento_xlsx": str(path_xlsx),
        "comparacao_metodos": experimento.comparacao_metodos,
        # Resultados de v1 (compatibilidade com formato anterior)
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
        # Resultados de todas as combinações (variante × construtivo)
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

    path_run = salvar_run_summary(
        dir_logs=dir_logs,
        run_id=run_id,
        payload=summary,
        enabled=enable_run_logs,
        salvar_latest=True,
        max_runs=max_run_logs,
    )


if __name__ == "__main__":
    main()
