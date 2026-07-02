"""
timetable.solver.alns_kiefer.parametros
=======================================

Parametros do ALNS conforme **Tabela 3** de Kiefer et al. (2017),
"Adaptive large neighborhood search for the curriculum-based course
timetabling problem", Annals of Operations Research, 252(2):255-282.
"""
from __future__ import annotations

from typing import Any, Dict


PARAMETROS_ALNS_KIEFER: Dict[str, Any] = {
    "psi": 0.04,
    "T_end": 0.02,
    "reheat_iters": 60_000,
    "sigma1": 30,
    "sigma2": 15,
    "sigma3": 18,
    "reaction_factor": 0.16,
    "segmento_iters": 100,
    "alpha_inviabilidade": 1.001,
    "destroy_pct_pequena": 0.30,
    "destroy_pct_grande": 0.25,
    "limiar_grande": 280,
    "delta": 3,
    "beta_relatedness": 1.0,
    "kappa": 5.0,
    "eta_2stage_mean": 1.3,
    "noise_prioridade": 6,
    "noise_insercao": 0.04,
    "destroy_operadores": (
        "random", "related", "worst", "random_penalty", "random_period",
        "room_day", "isolation_capacity", "spread_stability",
        "curriculum", "teacher",
    ),
    "repair_operadores": (
        "2stage_best", "2stage_mean", "2stage_best_noise", "2stage_mean_noise",
        "greedy", "regret", "greedy_noise", "regret_noise",
    ),
    "regras_prioridade": ("SD", "LD", "random"),
    "regras_sala": ("greatest", "match"),
    "regret_k": 5,
    "operador_referencia_tempo": "2stage_best",
    "iters_max": None,
    "tempo_max_s": 480.0,
    "max_iters_sem_melhoria_global": None,
    # Flags de ablation (Tabela 11)
    "destroy_limit_decrescente": True,
    "reheats_ativados": True,
    "aceitar_inviaveis": True,
    "adaptar_pesos": True,
    # Debug
    "debug": False,
    "debug_intervalo": 100,
    "log_trajetoria_a_cada": 100,
    "checar_regras_de_dominio": True,
}


GRUPO_OPERADOR: Dict[str, str] = {
    "random":             "destroy",
    "related":            "destroy",
    "worst":              "destroy",
    "random_penalty":     "destroy",
    "random_period":      "destroy",
    "room_day":           "destroy",
    "isolation_capacity": "destroy",
    "spread_stability":   "destroy",
    "curriculum":         "destroy",
    "teacher":            "destroy",
    "2stage_best":        "2stage",
    "2stage_mean":        "2stage",
    "2stage_best_noise":  "2stage",
    "2stage_mean_noise":  "2stage",
    "greedy":             "greedy",
    "greedy_noise":       "greedy",
    "regret":             "regret",
    "regret_noise":       "regret",
}


def grupo_do_operador(nome: str, tipo: str) -> str:
    """Retorna o grupo do operador (Secao 4.4 do artigo)."""
    return GRUPO_OPERADOR.get(nome, tipo)


def destroy_pct_inicial(parametros: Dict[str, Any], total_aulas: int) -> float:
    """Retorna d_s ou d_l conforme tamanho da instancia (Secao 3.1.3)."""
    limiar = int(parametros.get("limiar_grande", 280))
    if total_aulas < limiar:
        return float(parametros["destroy_pct_pequena"])
    return float(parametros["destroy_pct_grande"])
