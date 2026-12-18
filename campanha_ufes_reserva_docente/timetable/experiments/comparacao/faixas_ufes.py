"""Configurações de diagnóstico das faixas UFES; não são rodadas de irace."""

import copy

PONTOS_FAIXAS = {
    "worst_sample_size": (12, 24, 48),
    "destroy_kappa": (9.645645, 10, 15, 20),
    "repair_k_regret": (8, 10, 12),
    "repair_noise_insercao": (0, 0.000985, 0.001, 0.005),
    "temperatura_inicial": (10, 500),
    "temperatura_minima": (0.001, 5),
    "penalidade_nao_alocada": (100, 5000, 10000),
}

PREFIXOS = {
    "worst_sample_size": "amostra",
    "destroy_kappa": "kappa",
    "repair_k_regret": "regret",
    "repair_noise_insercao": "ruido",
    "temperatura_inicial": "t0",
    "temperatura_minima": "tmin",
    "penalidade_nao_alocada": "penalidade",
}


def configuracoes_faixas(referencia: dict) -> list[dict]:
    """Varia um fator por vez, preservando os demais valores da referência."""
    base = copy.deepcopy(referencia)
    base["referencia"] = True
    saida = [base]
    for nome, pontos in PONTOS_FAIXAS.items():
        for valor in pontos:
            parametros = {**base["parametros"], nome: valor}
            if any(c["parametros"] == parametros for c in saida):
                continue
            sufixo = str(valor).replace(".", "p")
            saida.append({
                "id": f"{PREFIXOS[nome]}_{sufixo}",
                "parametros": parametros,
                "fator_diagnostico": nome,
                "valor_diagnostico": valor,
            })
    return saida
