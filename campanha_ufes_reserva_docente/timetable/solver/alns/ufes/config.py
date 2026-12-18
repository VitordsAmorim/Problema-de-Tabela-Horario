"""Valores-base do ALNS UFES; condições de ativação em docs/espaco_de_busca.md."""

DESTROY_OPS_ATIVOS = None

REPAIR_OPS_ATIVOS = None

SELECAO_OPERADOR = "selecao_reativa"

PARAMETROS_ALNS = {
    "avaliacao_incremental": True,
    "destroy_ops_ativos": DESTROY_OPS_ATIVOS,
    "repair_ops_ativos": REPAIR_OPS_ATIVOS,
    "selecao_operador": SELECAO_OPERADOR,
    "selecao_reativa_b": 100,
    "selecao_reativa_delta": 2.0,
    "iters": 1500,
    "fracao_destroy": 0.18,
    "minimo_destroy": 3,
    "temperatura_inicial": 50.0,
    "temperatura_minima": 0.05,
    "penalidade_nao_alocada": 1000.0,
    "reaction_factor": 0.20,
    "tamanho_segmento": 100,
    "reward_best": 8.0,  # melhorou o best global
    "reward_improve": 4.0,  # melhorou a solução corrente
    "reward_accept": 1.5,  # aceito pelo SA sem melhoria
    "reward_reject": 0.5,  # rejeitado
    "peso_minimo": 0.0,
    "max_iters_sem_melhoria": 500,
    "tempo_max_s": 3600,
    "worst_sample_size": 12,
    "debug": False,
    "debug_intervalo": 10,
    "checar_regras_de_dominio": True,
    "destroy_limit_decrescente": False,
    "destroy_pct_inicial": 0.30,  # 30% das aulas, regra ITC-2007 pequena
    "destroy_delta": 3,
    "penalidade_adaptativa": False,
    "penalidade_alpha": 1.001,
    "penalidade_p_max": None,  # None = estimar pelos pesos_soft
    "normalizar_pesos_por_tempo": True,
    "operador_referencia_tempo": "2stage_best_repair",
    "reheat_ativo": False,
    "reheat_iters": 1_500,
    "reheat_psi": 0.04,
    "usar_scores_kiefer": True,
    "sigma1": 30.0,
    "sigma2": 15.0,
    "sigma3": 18.0,
    "repair_k_regret": 5,
    "repair_noise_insercao": 0.04,
    "repair_p_max_noise": None,
    "repair_noise_prioridade": 6,
    "destroy_kappa": 5.0,
    "destroy_beta": 1.0,
}

# Base explícita para ler cenários e controles anteriores aos extremos absolutos.
# Não deve ser usada para preencher o novo cenário de sintonia.
PARAMETROS_ALNS_LEGADOS = {
    **PARAMETROS_ALNS,
    "temperatura_inicial_modo": "auto",
    "temperatura_inicial": 5.0,
    "fracao_piora_inicial": 0.05,
    "taxa_resfriamento": 0.97,
    "temperatura_minima": 0.05,
    "razao_declinio": None,
    "resfriamento_modo": "geometrico",
}
