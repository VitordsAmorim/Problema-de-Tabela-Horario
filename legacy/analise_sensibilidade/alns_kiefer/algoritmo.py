"""
timetable.solver.alns_kiefer.algoritmo
======================================

Implementação fiel do **Algoritmo 1** de Kiefer et al. (2017),
"Adaptive large neighborhood search for the curriculum-based course
timetabling problem", Annals of Operations Research 252(2):255–282.

Pseudo-código (transcrição literal do artigo, p. 262):

    Algorithm 1 Adaptive large neighborhood search
    1:  input: solution x, evaluation function f, segment size s,
        maximum number of removals n_max
    2:  operators: weights w = 1, computation times t, scores π = 0,
        computation times in last segment τ = 0
    3:  best solution x_b = x, iteration i = 0
    4:  while time limit not reached do
    5:    roulette wheel selection of destroy and repair
          operators d and r employing w
    6:    draw # lectures to remove n ∈ [1, n_max]
    7:    x' = r(d(x, n))
    8:    if x' accepted then
    9:      x = x'
    10:   end if
    11:   if f(x') < f(x_b) then
    12:     x_b = x'
    13:   end if
    14:   update π_d, π_r, τ_d, τ_r
    15:   i = i + 1
    16:   if i mod s = 0 then
    17:     update t w.r.t. τ
    18:     update w w.r.t. π and t
    19:     π = 0, τ = 0
    20:   end if
    21:   decrease n_max
    22:   if no new x_b for h iterations then
    23:     increase probability of accepting
            worsening solutions, increase n_max
    24:   end if
    25: end while
    26: return x_b
"""
from __future__ import annotations

import copy
import logging
import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao

from timetable.solver.alns_kiefer.aceitacao import (
    aceitar_simulated_annealing,
    atualizar_penalidade_inviabilidade,
    atualizar_temperatura,
    calcular_destroy_limit,
    calcular_p_max,
    cooling_rate_iteracao,
    inicializar_destroy_limit,
    inicializar_penalidade_inviabilidade,
    inicializar_temperatura_sa,
    reheat_temperatura,
)
from timetable.solver.alns_kiefer.destroy import (
    DESTROY_OPERADORES,
    _precomputar_conflitos_entre_cursos,
    aplicar_destroy,
)
from timetable.solver.alns_kiefer.estado import (
    EstatisticasIteracao,
    OperadorState,
    TrajetoriaBusca,
)
from timetable.solver.alns_kiefer.parametros import (
    PARAMETROS_ALNS_KIEFER,
    destroy_pct_inicial,
    grupo_do_operador,
)
from timetable.solver.alns_kiefer.repair import (
    REPAIR_OPERADORES,
    aplicar_repair,
)
from timetable.solver.alns_kiefer.selecao import (
    atualizar_pesos_segmento,
    escolher_por_roleta,
    pesos_atuais,
    tempo_medio_referencia_atual,
)


logger = logging.getLogger(__name__)


@dataclass
class ResultadoALNSKiefer:
    """
    Resultado de uma execução completa do ALNS.
    Contém tudo que é necessário para reprodutibilidade científica.
    """
    # Avaliações
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final_corrente: ResultadoAvaliacao
    avaliacao_best_global: ResultadoAvaliacao
    # Contadores de execução
    iteracoes_executadas: int
    melhorias_best_global: int
    melhorias_corrente: int
    movimentos_aceitos: int
    n_reheats: int
    n_inviaveis_geradas: int
    n_inviaveis_aceitas: int
    # Iteração em que o best global foi encontrado (Tabela 7 — coluna "Found").
    # Mantém 0 quando nenhuma melhoria global ocorreu (best == inicial).
    iteracao_do_best_global: int = 0
    # Soluções inviáveis (com aulas não alocadas) geradas, agregadas por
    # grupo de operador de reparo (Tabela 7 — colunas "2-stage", "Greedy",
    # "Regret"). Exemplo: {"2stage": 1234, "greedy": 567, "regret": 321}.
    inviaveis_por_grupo: Dict[str, int] = field(default_factory=dict)
    # Total de chamadas por grupo de operador de reparo, no mesmo formato.
    # Permite computar % de inviáveis por grupo conforme Tabela 7.
    chamadas_por_grupo: Dict[str, int] = field(default_factory=dict)
    # Estado adaptativo final
    operadores_destroy: List[OperadorState] = field(default_factory=list)
    operadores_repair: List[OperadorState] = field(default_factory=list)
    # Trajetória da busca (para gráficos)
    trajetoria: TrajetoriaBusca = field(default_factory=TrajetoriaBusca)
    # Lista de estatísticas por iteração (opcional)
    iteracoes: List[EstatisticasIteracao] = field(default_factory=list)
    # Parâmetros usados (snapshot da Tabela 3)
    parametros: Dict[str, Any] = field(default_factory=dict)
    # Tempo total (s)
    tempo_total_s: float = 0.0
    # Seed usada
    seed: Optional[int] = None


def _estimar_iters_totais(
    *,
    sol_inicial: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    parametros: Dict[str, Any],
    tempo_max_s: float,
    rng_seed: int,
    n_amostras: int = 3,
) -> int:
    """
    Pré-estima o número total de iterações com uma rodada curta de
    "aquecimento" (Section 3.1.2: "five runs" no artigo; aqui usamos
    n_amostras=3 por economia, parâmetro ajustável).

    Retorna a média de iterações observadas em rodadas de 5s cada.
    """
    if tempo_max_s <= 0:
        return 1000  # fallback razoável

    duracao_amostra_s = min(5.0, tempo_max_s * 0.05)
    if duracao_amostra_s < 0.5:
        # tempo muito curto, apenas estima por proporção
        return max(100, int(tempo_max_s * 50))

    iters_medias = []
    for k in range(n_amostras):
        sol_amostra = copy.deepcopy(sol_inicial)
        rng = random.Random(rng_seed + 1000 + k)
        contador, _ = _executar_amostragem(
            sol=sol_amostra,
            problema=problema,
            aulas=aulas,
            doms=doms,
            cache=cache,
            avaliador=avaliador,
            parametros=parametros,
            duracao_max_s=duracao_amostra_s,
            rng=rng,
        )
        iters_medias.append(contador)

    iters_por_segundo = max(1.0, sum(iters_medias) / (n_amostras * duracao_amostra_s))
    return max(100, int(iters_por_segundo * tempo_max_s))


def _executar_amostragem(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    parametros: Dict[str, Any],
    duracao_max_s: float,
    rng: random.Random,
) -> Tuple[int, float]:
    """
    Execução curta para estimar iters/s. Usa apenas random+greedy
    para custo previsível. Retorna (n_iters, tempo_consumido).
    """
    aula_por_id = {a.id_aula: a for a in aulas}
    contador = 0
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < duracao_max_s:
        contador += 1
        sol_copia = copy.deepcopy(sol)
        # destroy random pequeno
        n = max(1, min(5, sol_copia.total_alocadas()))
        ids = list(sol_copia.alocacoes.keys())
        if not ids:
            break
        # Não precisamos chamar os ops reais — só simular custo de avaliação
        avaliador.avaliar(sol_copia)
    return contador, time.perf_counter() - t0


def alns_kiefer_search(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    parametros: Optional[Dict[str, Any]] = None,
    tempo_max_s: Optional[float] = None,
    iters_max: Optional[int] = None,
    seed: Optional[int] = None,
    pre_estimar_iters: bool = True,
) -> ResultadoALNSKiefer:
    """
    Executa o ALNS conforme Algoritmo 1 do artigo de Kiefer et al. (2017).

    Args:
        sol: solução inicial (modificada **in-place**; ao final contém o
            best global encontrado).
        problema: instância do problema.
        aulas: lista expandida de aulas.
        doms: domínios por id_aula.
        avaliador: avaliador da FO (com pesos soft configurados).
        cache: cache de pré-processamento hard.
        parametros: dicionário no formato da Tabela 3 (default:
            PARAMETROS_ALNS_KIEFER).
        tempo_max_s: orçamento de tempo em segundos. Sobrescreve o valor
            em ``parametros``. Critério principal de parada (ITC-2007 usa 480s).
        iters_max: limite alternativo de iterações.
        seed: seed do RNG para reprodutibilidade.
        pre_estimar_iters: se True, faz uma fase curta de aquecimento
            para estimar ν (número total de iterações), conforme Seção 3.1.2.

    Returns:
        ``ResultadoALNSKiefer`` com tudo o necessário para auditoria
        científica (operadores, trajetória, parâmetros, iterações).
    """
    parametros = dict(parametros or PARAMETROS_ALNS_KIEFER)
    if tempo_max_s is not None:
        parametros["tempo_max_s"] = tempo_max_s
    if iters_max is not None:
        parametros["iters_max"] = iters_max

    seed = seed if seed is not None else 42
    rng = random.Random(seed)

    aula_por_id = {a.id_aula: a for a in aulas}
    total_aulas = len(aulas)

    # -----------------------------------------------------------------
    # Pré-computações
    # -----------------------------------------------------------------
    conflitos_por_par = _precomputar_conflitos_entre_cursos(aulas)

    aval_inicial = avaliador.avaliar(sol)
    obj_inicial = aval_inicial.objetivo

    # Estimativa de p_max para inviabilidade e ruído (Seção 3.1.5)
    pesos_soft = problema.pesos_soft or {}
    p_stab = float(pesos_soft.get("estabilidade_sala", 1.0))
    p_cap = float(pesos_soft.get("compactacao_curriculo", 1.0))
    p_comp = float(pesos_soft.get("compactacao_curriculo", 1.0))
    p_max = calcular_p_max(p_stab=p_stab, p_cap_por_aula=p_cap, p_comp_por_aula=p_comp)

    # -----------------------------------------------------------------
    # Estimativa de iterações totais (ν) — Seção 3.1.2
    # -----------------------------------------------------------------
    tempo_orc = float(parametros.get("tempo_max_s") or 480.0)
    if pre_estimar_iters and tempo_orc >= 1.0:
        iters_esperadas = _estimar_iters_totais(
            sol_inicial=sol,
            problema=problema,
            aulas=aulas,
            doms=doms,
            cache=cache,
            avaliador=avaliador,
            parametros=parametros,
            tempo_max_s=tempo_orc,
            rng_seed=seed,
        )
    else:
        iters_esperadas = int(parametros.get("iters_max") or 10_000)

    # -----------------------------------------------------------------
    # Estados adaptativos: temperatura, destroy limit, inviabilidade
    # -----------------------------------------------------------------
    estado_sa = inicializar_temperatura_sa(
        objetivo_inicial=obj_inicial,
        psi=float(parametros["psi"]),
        temperatura_alvo=float(parametros["T_end"]),
        iters_esperadas_total=iters_esperadas,
    )

    pct_inicial = destroy_pct_inicial(parametros, total_aulas)
    n_max_inicial = max(1, int(round(pct_inicial * total_aulas)))
    estado_destroy = inicializar_destroy_limit(
        n_max_inicial=n_max_inicial,
        delta=int(parametros["delta"]),
        iters_esperadas_total=iters_esperadas,
    )

    estado_inviab = inicializar_penalidade_inviabilidade(
        objetivo_inicial=obj_inicial,
        total_aulas=total_aulas,
        p_max=p_max,
        alpha=float(parametros["alpha_inviabilidade"]),
    )

    # -----------------------------------------------------------------
    # Estados dos operadores (pesos iniciais = 1)
    # -----------------------------------------------------------------
    nomes_destroy = list(parametros.get("destroy_operadores", DESTROY_OPERADORES))
    nomes_repair = list(parametros.get("repair_operadores", REPAIR_OPERADORES))

    ops_destroy = [
        OperadorState(nome=n, tipo="destroy", grupo=grupo_do_operador(n, "destroy"))
        for n in nomes_destroy
    ]
    ops_repair = [
        OperadorState(nome=n, tipo="repair", grupo=grupo_do_operador(n, "repair"))
        for n in nomes_repair
    ]

    sigma1 = float(parametros["sigma1"])
    sigma2 = float(parametros["sigma2"])
    sigma3 = float(parametros["sigma3"])
    reaction_factor = float(parametros["reaction_factor"])
    segmento_iters = int(parametros["segmento_iters"])
    reheat_iters = int(parametros["reheat_iters"])

    # Flags de ablation (Tabela 11 do artigo) — defaults reproduzem o ALNS
    # completo. Quando False, desligam o componente correspondente.
    flag_destroy_decrescente = bool(parametros.get("destroy_limit_decrescente", True))
    flag_reheats = bool(parametros.get("reheats_ativados", True))
    flag_aceitar_inviaveis = bool(parametros.get("aceitar_inviaveis", True))
    flag_adaptar_pesos = bool(parametros.get("adaptar_pesos", True))

    # -----------------------------------------------------------------
    # Tracking do best global
    # -----------------------------------------------------------------
    aval_atual = aval_inicial
    obj_atual_efetivo = obj_inicial  # FO + penalidade · n_inviaveis
    aval_best = aval_inicial
    obj_best = obj_inicial
    sol_best = copy.deepcopy(sol)

    melhorias_best_global = 0
    melhorias_corrente = 0
    movimentos_aceitos = 0
    n_reheats = 0
    n_inviaveis_geradas = 0
    n_inviaveis_aceitas = 0
    # Iteração em que o best global foi encontrado (Tabela 7 — "Found"):
    # quando nenhuma melhoria global ocorre, fica 0 e o best == inicial.
    iteracao_do_best_global = 0

    trajetoria = TrajetoriaBusca()
    iteracoes_log: List[EstatisticasIteracao] = []
    log_a_cada = int(parametros.get("log_trajetoria_a_cada", 100))
    debug = bool(parametros.get("debug", False))
    checar_regras_dom = bool(parametros.get("checar_regras_de_dominio", True))

    t_inicio = time.perf_counter()

    # =================================================================
    # LOOP PRINCIPAL — Algoritmo 1
    # =================================================================
    iteracao = 0
    while True:
        agora = time.perf_counter()
        elapsed = agora - t_inicio

        # Critério de parada por tempo
        if tempo_orc and elapsed >= tempo_orc:
            break
        # Critério de parada por iterações
        if parametros.get("iters_max") and iteracao >= int(parametros["iters_max"]):
            break
        # Critério de parada por estagnação total
        if (
            parametros.get("max_iters_sem_melhoria_global")
            and estado_sa.iters_sem_melhora_global
            >= int(parametros["max_iters_sem_melhoria_global"])
        ):
            break

        iteracao += 1

        # -------------------------------------------------------------
        # Linha 5: Seleção por roleta dos operadores
        # -------------------------------------------------------------
        op_destroy = escolher_por_roleta(rng, ops_destroy)
        op_repair = escolher_por_roleta(rng, ops_repair)

        # -------------------------------------------------------------
        # Linha 6: Número de aulas a remover
        # -------------------------------------------------------------
        if flag_destroy_decrescente:
            n_max_iter = calcular_destroy_limit(estado_destroy, iteracao)
        else:
            # Ablation "ALNS without decreasing the destroy limit" (Tabela 11):
            # mantém n_max constante no valor inicial durante toda a busca.
            n_max_iter = estado_destroy.n_max_inicial
        n_remover = rng.randint(1, max(1, n_max_iter))
        n_remover = min(n_remover, sol.total_alocadas())

        # -------------------------------------------------------------
        # Linha 7: x' = r(d(x, n))
        # -------------------------------------------------------------
        sol_candidata = copy.deepcopy(sol)

        t_destroy = time.perf_counter()
        ids_removidas = aplicar_destroy(
            op_destroy.nome,
            sol=sol_candidata, problema=problema, aulas=aulas,
            aula_por_id=aula_por_id, avaliador=avaliador,
            n=n_remover, rng=rng,
            beta=float(parametros["beta_relatedness"]),
            kappa=float(parametros["kappa"]),
            conflitos_por_par=conflitos_por_par,
        )
        dur_destroy = time.perf_counter() - t_destroy

        # Aulas a inserir: as removidas + as que estavam não-alocadas
        ids_alvo = set(ids_removidas) | {
            a.id_aula for a in aulas if not sol_candidata.esta_alocada(a.id_aula)
        }
        aulas_para_inserir = [aula_por_id[i] for i in ids_alvo if i in aula_por_id]

        t_repair = time.perf_counter()
        ids_inseridas = aplicar_repair(
            op_repair.nome,
            sol=sol_candidata, problema=problema,
            aulas_a_inserir=aulas_para_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng,
            regras_prioridade=parametros["regras_prioridade"],
            regras_sala=parametros["regras_sala"],
            eta=float(parametros["eta_2stage_mean"]),
            noise_prioridade=int(parametros["noise_prioridade"]),
            noise_insercao=float(parametros["noise_insercao"]),
            p_max=p_max,
            k_regret=int(parametros["regret_k"]),
            checar_regras_de_dominio=checar_regras_dom,
        )
        dur_repair = time.perf_counter() - t_repair

        # -------------------------------------------------------------
        # Avaliação
        # -------------------------------------------------------------
        aval_candidata = avaliador.avaliar(sol_candidata)
        n_inviaveis = total_aulas - sol_candidata.total_alocadas()
        eh_inviavel = n_inviaveis > 0
        if eh_inviavel:
            n_inviaveis_geradas += 1
            # Atribui a inviabilidade ao repair operator usado (Seção 4.4
            # do artigo — Tabela 7 agrega por grupo: 2-stage / greedy / regret).
            op_repair.total_inviaveis_geradas += 1
        obj_candidata_efetivo = (
            aval_candidata.objetivo
            + estado_inviab.penalidade_atual * n_inviaveis
        )

        # -------------------------------------------------------------
        # Linha 8-13: aceitação e atualização do best
        # -------------------------------------------------------------
        if eh_inviavel and not flag_aceitar_inviaveis:
            # Ablation "ALNS without accepting infeasible solutions"
            # (Tabela 11): rejeita inviáveis sem consultar o SA.
            aceito, motivo = False, "rejeitado_inviavel"
        else:
            aceito, motivo = aceitar_simulated_annealing(
                objetivo_corrente=obj_atual_efetivo,
                objetivo_candidato=obj_candidata_efetivo,
                temperatura=estado_sa.temperatura_atual,
                rng=rng,
            )

        melhorou_corrente = obj_candidata_efetivo < obj_atual_efetivo - 1e-9
        melhorou_global = aval_candidata.objetivo < obj_best - 1e-9 and not eh_inviavel

        score_d = 0.0
        score_r = 0.0

        if aceito:
            sol = sol_candidata
            aval_atual = aval_candidata
            obj_atual_efetivo = obj_candidata_efetivo
            movimentos_aceitos += 1
            op_destroy.total_aceitos += 1
            op_repair.total_aceitos += 1

            if melhorou_corrente:
                op_destroy.total_melhorias_correntes += 1
                op_repair.total_melhorias_correntes += 1
                melhorias_corrente += 1
                # σ2: novo melhor que corrente (inédito)
                score_d = sigma2
                score_r = sigma2
            else:
                # σ3: aceito, pior, inédito
                score_d = sigma3
                score_r = sigma3

            if melhorou_global:
                aval_best = aval_candidata
                obj_best = aval_candidata.objetivo
                sol_best = copy.deepcopy(sol)
                melhorias_best_global += 1
                op_destroy.total_melhorias_globais += 1
                op_repair.total_melhorias_globais += 1
                estado_sa.iters_sem_melhora_global = 0
                # σ1: novo melhor global → overwrite (mais alto)
                score_d = sigma1
                score_r = sigma1
                # Registra a iteração em que o best global foi atingido
                # (Tabela 7 — coluna "Found").
                iteracao_do_best_global = iteracao
            else:
                estado_sa.iters_sem_melhora_global += 1

            if eh_inviavel:
                n_inviaveis_aceitas += 1

            atualizar_penalidade_inviabilidade(
                estado_inviab,
                aceita_inviavel=eh_inviavel,
                aceita_viavel=not eh_inviavel,
            )
        else:
            estado_sa.iters_sem_melhora_global += 1

        # -------------------------------------------------------------
        # Linha 14: atualizar π e τ
        # -------------------------------------------------------------
        op_destroy.score_segmento += score_d
        op_destroy.chamadas_segmento += 1
        op_destroy.tempo_segmento += dur_destroy
        op_destroy.total_chamadas += 1

        op_repair.score_segmento += score_r
        op_repair.chamadas_segmento += 1
        op_repair.tempo_segmento += dur_repair
        op_repair.total_chamadas += 1

        # -------------------------------------------------------------
        # Linha 16-20: ao final do segmento, atualizar pesos
        # -------------------------------------------------------------
        # Quando ``flag_adaptar_pesos`` é False (ablation "Uniform operator
        # selection" da Tabela 11), pulamos a atualização e os pesos
        # permanecem em 1.0 — equivalente à seleção uniforme.
        if flag_adaptar_pesos and iteracao % segmento_iters == 0:
            # Para destroy: sem normalização por tempo (artigo)
            atualizar_pesos_segmento(
                ops_destroy,
                reaction_factor=reaction_factor,
                normalizar_por_tempo=False,
            )
            # Para repair: COM normalização pelo operador de referência
            tempo_ref = tempo_medio_referencia_atual(
                ops_repair, str(parametros.get("operador_referencia_tempo", "2stage_best"))
            )
            atualizar_pesos_segmento(
                ops_repair,
                reaction_factor=reaction_factor,
                tempo_medio_referencia=tempo_ref,
                normalizar_por_tempo=True,
            )

        # -------------------------------------------------------------
        # Linha 21: decrescer destroy limit (já feito por calcular_destroy_limit)
        # -------------------------------------------------------------

        # -------------------------------------------------------------
        # Linha 22-24: reheat se h iterações sem novo best
        # -------------------------------------------------------------
        # ``flag_reheats`` desliga o reheat (ablation "ALNS without
        # temperature reheats" da Tabela 11).
        if flag_reheats and estado_sa.iters_sem_melhora_global >= reheat_iters:
            reheat_temperatura(
                estado_sa,
                estado_destroy,
                objetivo_incumbente=aval_atual.objetivo,
                psi=float(parametros["psi"]),
            )
            n_reheats += 1

        # -------------------------------------------------------------
        # Resfriamento por iteração (Lewis & Thompson 2015)
        # -------------------------------------------------------------
        rho = cooling_rate_iteracao(
            estado_sa,
            iteracao_atual=iteracao,
            tempo_consumido_s=elapsed,
            tempo_total_s=tempo_orc,
        )
        atualizar_temperatura(estado_sa, rho)

        # -------------------------------------------------------------
        # Logs e trajetória
        # -------------------------------------------------------------
        if log_a_cada > 0 and (iteracao % log_a_cada == 0 or iteracao == 1):
            trajetoria.registrar(
                iteracao=iteracao,
                objetivo_corrente=aval_atual.objetivo,
                objetivo_best=obj_best,
                temperatura=estado_sa.temperatura_atual,
                destroy_n=n_max_iter,
                penalidade=estado_inviab.penalidade_atual,
                n_inviaveis=n_inviaveis,
                pesos_destroy=pesos_atuais(ops_destroy),
                pesos_repair=pesos_atuais(ops_repair),
            )

        iteracoes_log.append(
            EstatisticasIteracao(
                iteracao=iteracao,
                n_removidas=len(ids_removidas),
                n_inseridas=len(ids_inseridas),
                operador_destroy=op_destroy.nome,
                operador_repair=op_repair.nome,
                objetivo_antes=aval_atual.objetivo,
                objetivo_depois=aval_candidata.objetivo,
                aceito=aceito,
                melhorou_global=melhorou_global,
                melhorou_corrente=melhorou_corrente,
                motivo_aceitacao=motivo,
                temperatura=estado_sa.temperatura_atual,
                penalidade_inviavel=estado_inviab.penalidade_atual,
                duracao_destroy_s=dur_destroy,
                duracao_repair_s=dur_repair,
                n_inviaveis_aceitas=n_inviaveis_aceitas,
            )
        )

        if debug and iteracao % int(parametros.get("debug_intervalo", 100)) == 0:
            logger.info(
                "[ALNS-Kiefer] it=%d best=%.3f atual=%.3f T=%.4f n_max=%d ops=%s+%s acc=%s",
                iteracao, obj_best, aval_atual.objetivo,
                estado_sa.temperatura_atual, n_max_iter,
                op_destroy.nome, op_repair.nome, motivo,
            )

    # ===================================================================
    # Restaura best global na solução in-place
    # ===================================================================
    sol.alocacoes = sol_best.alocacoes
    sol.ocupado_recurso = sol_best.ocupado_recurso
    sol.ocupado_professor = sol_best.ocupado_professor
    sol.ocupado_curriculo = sol_best.ocupado_curriculo
    sol.ocupado_curso = sol_best.ocupado_curso

    # ===================================================================
    # Agregação por grupo de operador (Tabela 7 — Seção 4.4 do artigo)
    # ===================================================================
    inviaveis_por_grupo: Dict[str, int] = {}
    chamadas_por_grupo: Dict[str, int] = {}
    for op in ops_repair:
        g = op.grupo or "repair"
        inviaveis_por_grupo[g] = (
            inviaveis_por_grupo.get(g, 0) + op.total_inviaveis_geradas
        )
        chamadas_por_grupo[g] = (
            chamadas_por_grupo.get(g, 0) + op.total_chamadas
        )

    return ResultadoALNSKiefer(
        avaliacao_inicial=aval_inicial,
        avaliacao_final_corrente=aval_atual,
        avaliacao_best_global=aval_best,
        iteracoes_executadas=iteracao,
        melhorias_best_global=melhorias_best_global,
        melhorias_corrente=melhorias_corrente,
        movimentos_aceitos=movimentos_aceitos,
        n_reheats=n_reheats,
        n_inviaveis_geradas=n_inviaveis_geradas,
        n_inviaveis_aceitas=n_inviaveis_aceitas,
        iteracao_do_best_global=iteracao_do_best_global,
        inviaveis_por_grupo=inviaveis_por_grupo,
        chamadas_por_grupo=chamadas_por_grupo,
        operadores_destroy=ops_destroy,
        operadores_repair=ops_repair,
        trajetoria=trajetoria,
        iteracoes=iteracoes_log,
        parametros=parametros,
        tempo_total_s=time.perf_counter() - t_inicio,
        seed=seed,
    )
