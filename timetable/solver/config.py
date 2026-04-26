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
# ALNS (Adaptive Large Neighborhood Search)
# ----------------------------------------------------------------------
PARAMETROS_ALNS = {
    # Número de iterações do ALNS
    "iters": 200,
    # Fração de aulas destruídas por iteração
    "fracao_destroy": 0.18,
    # Mínimo de aulas destruídas por iteração
    "minimo_destroy": 3,
    # Temperatura inicial do critério de aceitação (Simulated Annealing)
    "temperatura_inicial": 5.0,
    # Taxa de resfriamento geométrico por iteração
    "taxa_resfriamento": 0.97,
    # Temperatura mínima (parada do resfriamento)
    "temperatura_minima": 0.05,
    # Penalidade por aula não alocada no score de aceitação
    "penalidade_nao_alocada": 1000.0,
    # Fator de reação para atualização de pesos dos operadores
    "reaction_factor": 0.20,
    # Recompensa quando o operador gera melhor solução global
    "reward_best": 8.0,
    # Recompensa quando o operador melhora a solução corrente
    "reward_improve": 4.0,
    # Recompensa quando o operador é aceito (sem melhoria)
    "reward_accept": 1.5,
    # Penalidade quando o operador é rejeitado
    "reward_reject": 0.5,
    # Peso mínimo garantido para cada operador
    "peso_minimo": 0.2,
    # Tamanho da amostra para o operador worst_destroy
    "worst_sample_size": 12,
    # Ativa prints de depuração durante a busca
    "debug": False,
    # Intervalo de iterações entre prints de progresso (quando debug=True)
    "debug_intervalo": 10,
    # Aplica verificações extras de domínio no repair
    "checar_regras_de_dominio": True,
}
