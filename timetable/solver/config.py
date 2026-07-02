"""
timetable.solver.config
=======================

Parâmetros de configuração dos algoritmos de melhoria (Tabu Search e ALNS).

Edite os valores aqui para ajustar o comportamento sem precisar mexer no cli.py.
"""

# ----------------------------------------------------------------------
# Tabu Search
# ----------------------------------------------------------------------
PARAMETROS_TABU = {
    # Número de iterações do Tabu Search
    "iters": 200,
    # Candidatos avaliados por iteração (vizinhança amostrada)
    "amostras_por_iter": 1000,
    # Tamanho da lista tabu (tenure)
    "tenure": 12,
    # Probabilidade de aplicar relocate em vez de swap a cada iteração
    "p_relocate": 0.6,
    # Ativa prints de depuração durante a busca
    "debug": False,
    # Intervalo de iterações entre prints de progresso (quando debug=True)
    "debug_intervalo": 10,
    # Aplica verificações extras de domínio nas restrições hard
    "checar_regras_de_dominio": True,
    # Usa a variante híbrida com Ruin & Recreate (ver EXECUTAR_TABU_HIBRIDO no cli.py)
    "usar_ruin_recriate": True,
    # Critério de parada antecipada: máximo de iterações sem melhoria
    "max_iters_sem_melhoria": 12,
    # Configuração do operador Ruin & Recreate usado na variante híbrida
    "ruin_recriate_config": {
        # Fração de aulas destruídas por aplicação
        "fracao_ruina": 0.18,
        # Mínimo de aulas destruídas por aplicação
        "minimo_ruina": 3,
        # Máximo de tentativas por aula no recriate (None = sem limite)
        "max_tentativas_por_aula": None,
        # Prioriza aulas não alocadas na fase de recriate
        "priorizar_nao_alocadas": True,
        # Ativa prints de depuração dentro do ruin & recreate
        "debug": False,
        # Aplica verificações extras de domínio no recriate
        "checar_regras_de_dominio": True,
    },
}

# ----------------------------------------------------------------------
# Explosão — Reparo por Cadeia de Ejeção (Ejection Chain Repair)
# ----------------------------------------------------------------------
# Ativado automaticamente no construtivo quando uma aula não pode ser
# alocada por nenhum candidato viável.
#
# max_profundidade:
#   None   → ilimitado (a cadeia roda até esgotar opções ou ter sucesso).
#   int    → limite fixo de passos (ex.: 20).
#   "auto" → limite dinâmico = int(total_aulas × fator_limite).
#
# fator_limite:
#   Usado apenas quando max_profundidade == "auto".
#   Exemplo: total_aulas=60, fator_limite=0.5 → limite=30.
# ----------------------------------------------------------------------
PARAMETROS_EXPLOSAO = {
    "ativada":          True,
    "max_profundidade": None,   # None = ilimitado
    "fator_limite":     0.5,    # referência para o modo "auto"
}

# ----------------------------------------------------------------------
# ALNS — Kiefer et al. (2017) replicação fiel
# ----------------------------------------------------------------------
# A replicação dos parâmetros da Tabela 3 do artigo vive em
# ``timetable.solver.alns_kiefer.parametros.PARAMETROS_ALNS_KIEFER`` e
# é importada por ``timetable.solver.alns_kiefer``. Esses parâmetros
# NÃO devem ser editados aqui — preservar valores publicados é parte
# do protocolo de reprodutibilidade científica.
#
# Para usar:
#   from timetable.solver.alns_kiefer import (
#       alns_kiefer_search, PARAMETROS_ALNS_KIEFER,
#       rodar_experimento_alns_kiefer,
#   )
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Seleção de destrutivos ativos no ALNS "atual" (alns_search)
# ----------------------------------------------------------------------
# Permite LIGAR/DESLIGAR operadores de destruição para os experimentos
# comparativos. Vale apenas para o ALNS "atual" (Kiefer); o ALNS-SBPO usa
# seu próprio conjunto de destrutivos.
#
#   None  → usa TODOS os 16 operadores ativos (comportamento padrão).
#   lista → usa SOMENTE os nomes listados, ex.:
#       DESTROY_OPS_ATIVOS = ["random_destroy", "worst_destroy", "worst_curso_destroy"]
#
# Nomes válidos (timetable/solver/alns_destroy_ops.py → DESTROY_OPS_DISPONIVEIS):
#   random_destroy, worst_destroy, worst_curso_destroy, related_destroy,
#   random_penalty_destroy, random_period_destroy, room_day_destroy,
#   isolation_capacity_destroy, spread_stability_destroy, curriculum_destroy,
#   teacher_destroy, unassigned_focused_destroy, worst_turno_destroy,
#   janelas_professor_destroy, sobrecarga_professor_destroy, optativas_turno_destroy
DESTROY_OPS_ATIVOS = None

# ----------------------------------------------------------------------
# Modo de seleção dos operadores (destruição e reparo) no ALNS "atual"
# ----------------------------------------------------------------------
#   "roleta_pesos"  → roleta proporcional ao peso adaptativo (Ropke & Pisinger, 2006) — padrão.
#   "uniforme"      → todos os operadores com a MESMA probabilidade de escolha.
#   "grasp_reativo" → probabilidades recalculadas a cada B iterações no estilo
#                     GRASP com α reativo (qi=(1/Mi)^delta, Pi=qi/Σqj); ver
#                     timetable/solver/selecao/grasp_reativo.py.
# Nos três modos os pesos continuam sendo atualizados; muda só o critério de
# ESCOLHA, permitindo comparar os esquemas com a mesma mecânica.
SELECAO_OPERADOR = "roleta_pesos"

# ----------------------------------------------------------------------
# ALNS (Adaptive Large Neighborhood Search) — versão própria do projeto
# ----------------------------------------------------------------------
PARAMETROS_ALNS = {
    # Subconjunto de destrutivos ativos (None = todos). Editar em DESTROY_OPS_ATIVOS acima.
    "destroy_ops_ativos": DESTROY_OPS_ATIVOS,
    # Modo de seleção de operadores. Editar em SELECAO_OPERADOR acima.
    "selecao_operador": SELECAO_OPERADOR,
    # Parâmetros da seleção "grasp_reativo" (só usados quando SELECAO_OPERADOR="grasp_reativo"):
    #   B = nº de iterações entre recálculos das probabilidades; delta = expoente.
    "grasp_reativo_b": 100,
    "grasp_reativo_delta": 2.0,
    # Número máximo de iterações do ALNS (limite superior; pode encerrar
    # antes via `max_iters_sem_melhoria` ou `tempo_max_s`).
    "iters": 1500,
    # Fração de aulas destruídas por iteração
    "fracao_destroy": 0.18,
    # Mínimo de aulas destruídas por iteração
    "minimo_destroy": 3,
    # ── Critério de aceitação (Simulated Annealing) ──────────────────────
    # Temperatura inicial:
    #   "fixo" → usa literalmente `temperatura_inicial` abaixo.
    #   "auto" → calcula T₀ = -X · f(s₀) / ln(0.5) com X=fracao_piora_inicial,
    #            garantindo que uma piora de X% sobre a FO inicial seja
    #            aceita com prob ≈ 0.5 (Kirkpatrick generalizado).
    "temperatura_inicial_modo": "auto",
    "temperatura_inicial":      5.0,
    "fracao_piora_inicial":     0.05,
    # Taxa de resfriamento geométrico por iteração
    "taxa_resfriamento": 0.97,
    # Temperatura mínima (piso do resfriamento)
    "temperatura_minima": 0.05,
    # ── Penalidade por aulas não alocadas no score de aceitação ──────────
    "penalidade_nao_alocada": 1000.0,
    # ── Atualização adaptativa dos pesos (Ropke & Pisinger 2006) ─────────
    # Fator de reação α na média ponderada.
    "reaction_factor": 0.20,
    # Tamanho do segmento (iterações). >0 ativa o esquema R&P clássico
    # (acumular dentro do segmento; atualizar no fim). 0 → EMA por iteração.
    "tamanho_segmento": 100,
    # ── Pontuação dos operadores (σ₁, σ₂, σ₃, σ₄) ────────────────────────
    "reward_best":    8.0,   # melhorou o best global
    "reward_improve": 4.0,   # melhorou a solução corrente
    "reward_accept":  1.5,   # aceito pelo SA sem melhoria
    "reward_reject":  0.5,   # rejeitado
    # Peso mínimo garantido para cada operador.
    # 0.0 = fiel ao artigo de Kiefer (sem piso). Operadores que nunca
    # produzem score convergem assintoticamente para zero conforme
    # w^(k) = (1-r)^k · w^(0), sendo "esquecidos" suavemente pela roleta.
    # >0 mantém diversidade mínima às custas de desviar do artigo.
    "peso_minimo": 0.0,
    # ── Critério híbrido de parada (qualquer um ativa o break) ───────────
    # Iterações consecutivas sem melhorar o best global; None desativa.
    "max_iters_sem_melhoria": 500,
    # Orçamento de tempo por chamada do ALNS (segundos); None desativa.
    "tempo_max_s": 1200,
    # ── Operador worst_destroy ───────────────────────────────────────────
    # Tamanho da amostra para avaliar impacto sem custar O(N).
    "worst_sample_size": 12,
    # ── Debug / runtime ──────────────────────────────────────────────────
    "debug": False,
    "debug_intervalo": 10,
    "checar_regras_de_dominio": True,

    # =================================================================
    # Features adaptativas inspiradas em Kiefer et al. (2017)
    # =================================================================
    # Todas opt-in. Para replicar o comportamento "estilo Kiefer", basta
    # ativar as cinco. Defaults adaptados ao porte do projeto.
    #
    # (1) Destroy limit decrescente — Sec. 3.1.3 do artigo.
    #     n_max parte de destroy_pct_inicial * total_aulas e decai até
    #     ~n0_max/destroy_delta no fim da busca.
    "destroy_limit_decrescente": True,
    "destroy_pct_inicial":       0.30,  # 30% das aulas, regra ITC-2007 pequena
    "destroy_delta":             3,

    # (2) Penalidade adaptativa para inviabilidade — Sec. 3.1.5.
    #     Substitui penalidade_nao_alocada constante; ajusta α a cada
    #     iteração aceita.
    "penalidade_adaptativa": True,
    "penalidade_alpha":      1.001,
    "penalidade_p_max":      None,   # None = estimar pelos pesos_soft

    # (3) Normalização dos pesos pelo tempo médio dos operadores
    #     (Sec. 3.1.1, Pisinger & Ropke 2007). Aplica-se só ao repair.
    # O artigo (parágrafo "We decided to pick the 2-stage best operator")
    # usa 2-stage best como referência t_ref. Mantemos fiel.
    "normalizar_pesos_por_tempo":   True,
    "operador_referencia_tempo":    "2stage_best_repair",

    # (4) Reheats — Sec. 3.1.4. Após N iters sem melhora, T é reaquecida
    #     E o destroy limit é restaurado ao valor inicial.
    #     Default ajustado ao porte do projeto: artigo usa 60_000,
    #     mas o ALNS aqui roda mais devagar e em menos iterações totais.
    "reheat_ativo": True,
    "reheat_iters": 1_500,
    "reheat_psi":   0.04,

    # (5) Esquema de scores Kiefer (σ1=30, σ2=15, σ3=18). Quando False,
    #     usa reward_best/improve/accept/reject acima.
    "usar_scores_kiefer": True,
    "sigma1": 30.0,
    "sigma2": 15.0,
    "sigma3": 18.0,

    # (6) Parametros dos novos operadores de reparo (Kiefer Alg. 4 e 5)
    #     k = 5 (5-regret), ruido mu = 0.04 (no custo) e nu = 6 (na prioridade),
    #     eta = 1.3 (suavizacao do 2-stage mean).
    "repair_k_regret":          5,
    "repair_noise_insercao":    0.04,
    "repair_p_max_noise":       None,
    "repair_eta":               1.3,
    "repair_noise_prioridade":  6,
}

# ----------------------------------------------------------------------
# ALNS — réplica fiel do artigo SBPO 2024 (Inácio et al.)
# ----------------------------------------------------------------------
# Variante implementada em ``timetable.solver.alns_sbpo.alns_sbpo_search``.
# É uma segunda metaheurística ALNS, independente do PARAMETROS_ALNS acima,
# usada para comparação metodológica. Mantém a estrutura do Algoritmo 1 do
# artigo: SA com restart de temperatura, scores σ1/σ2/σ3, atualização de
# pesos por segmento φ, parada por tempo (ω_MAX), 4 destroy + 3 repair.
#
# Valores do artigo (Tabela 2, calibrados para o roteamento florestal):
#   T_i=300, T_f=0.0015, β=0.985, η=500, σ1=50, σ2=10, σ3=7, φ=50, λ=40%.
# Aqui mantemos os parâmetros do SA/scores fiéis ao artigo e ADAPTAMOS ao
# timetabling apenas o que o porte exige (documentado em cada campo):
#   - λ (fracao_destroy): o artigo usa 0.40; no timetabling cada avaliação da
#     FO é cara, então usamos 0.20 como default operacional. Para replicar o
#     artigo, mude para 0.40.
#   - tempo_max_s (ω_MAX): orçamento por chamada do ALNS; ajustar ao porte da
#     instância (no artigo era proporcional ao nº de talhões).
# ----------------------------------------------------------------------
PARAMETROS_ALNS_SBPO = {
    # ── Simulated Annealing (artigo, Tabela 2) ───────────────────────────
    "temperatura_inicial": 300.0,    # T_i
    "temperatura_final":   0.0015,   # T_f
    "taxa_resfriamento":   0.985,    # beta
    "iters_por_ciclo":     500,      # eta — iterações por nível de temperatura
    # ── Pontuação adaptativa (artigo) ────────────────────────────────────
    "sigma1":            50.0,       # melhorou o best global
    "sigma2":            10.0,       # melhorou a corrente (mas não o best)
    "sigma3":             7.0,       # piorou mas foi aceita pelo SA
    "tamanho_segmento":  50,         # phi — periodicidade da atualização de pesos
    "reaction_factor":    0.10,      # r da média ponderada dos pesos
    "peso_minimo":        0.0,       # 0.0 = fiel ao artigo (sem piso)
    # ── Destruição / Reconstrução ────────────────────────────────────────
    # λ: artigo usa 0.40; 0.20 é o default operacional p/ timetabling (ver nota).
    "fracao_destroy":      0.20,
    "minimo_destroy":      2,
    "worst_sample_size":   20,       # amostra do "remoção do pior" (desempenho)
    "k_regret":            2,        # k da inserção do arrependimento
    # ── Aceitação / penalidade ───────────────────────────────────────────
    # Penalidade por aula não alocada no score de aceitação (mesma do ALNS
    # atual, para comparação justa). O artigo penaliza inviabilidade na FO.
    "penalidade_nao_alocada": 1000.0,
    # ── Critério de parada (1ª modificação do artigo: por TEMPO) ─────────
    "tempo_max_s":             60.0,  # ω_MAX (segundos) — ajustar ao porte
    "iters":                   None,  # teto opcional de iterações (None = só tempo)
    "max_iters_sem_melhoria":  None,  # parada por estagnação (None = desativado)
    # ── Runtime ──────────────────────────────────────────────────────────
    "checar_regras_de_dominio": True,
    "debug": False,
    "debug_intervalo": 50,
}
