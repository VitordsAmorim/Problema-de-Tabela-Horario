"""
timetable.solver.alns_kiefer.aceitacao
======================================

Componentes do esquema de aceitação por Simulated Annealing, do destroy
limit decrescente, das temperatura reheats e da penalidade adaptativa
para inviabilidade — fielmente conforme Seções 3.1.2 a 3.1.5 de Kiefer
et al. (2017).

Componentes:
    - inicializar_temperatura_sa
    - cooling_rate_iteracao
    - atualizar_temperatura
    - aceitar_simulated_annealing
    - calcular_destroy_limit
    - reheat_temperatura
    - atualizar_penalidade_inviabilidade
"""
from __future__ import annotations

import math
import random
from typing import Optional, Tuple

from timetable.solver.alns_kiefer.estado import (
    EstadoDestroyLimit,
    EstadoInviabilidade,
    EstadoSA,
)


# =====================================================================
# Simulated Annealing — Seção 3.1.2
# =====================================================================

def inicializar_temperatura_sa(
    *,
    objetivo_inicial: float,
    psi: float,
    temperatura_alvo: float,
    iters_esperadas_total: int,
) -> EstadoSA:
    """
    Inicializa o estado do SA com T_0 implícito (Kirkpatrick et al. 1983).

    T_0 é definido de modo que uma solução ψ% pior que a inicial seja
    aceita com probabilidade 50 %:

        e^(-(ψ·f₀)/T_0) = 0.5  ⇒  T_0 = -ψ·f₀ / ln(0.5)

    Args:
        objetivo_inicial: f(s_0), objetivo da solução inicial.
        psi: fração ψ (ex.: 0.04 = 4 %).
        temperatura_alvo: T_end (ex.: 0.02).
        iters_esperadas_total: ν, número médio total de iterações
            pré-estimado (cinco execuções de aquecimento, conforme texto).

    Returns:
        EstadoSA inicializado.
    """
    f0 = max(objetivo_inicial, 1e-9)
    t0 = -psi * f0 / math.log(0.5)
    t0 = max(t0, temperatura_alvo)
    return EstadoSA(
        temperatura_atual=t0,
        temperatura_inicial=t0,
        temperatura_alvo=temperatura_alvo,
        iters_esperadas_total=iters_esperadas_total,
        iters_sem_melhora_global=0,
    )


def cooling_rate_iteracao(
    estado: EstadoSA,
    *,
    iteracao_atual: int,
    tempo_consumido_s: float,
    tempo_total_s: Optional[float],
) -> float:
    """
    Calcula a cooling rate ρ_i para esta iteração (Lewis & Thompson 2015):

        μ_i = ν · (1 − t_i / t_end)
        ρ_i = (T_end / T_i)^(1/μ_i)

    Args:
        estado: estado SA corrente.
        iteracao_atual: índice i.
        tempo_consumido_s: t_i.
        tempo_total_s: t_end (se None, usa estimativa via iterações).

    Returns:
        ρ_i ∈ (0, 1]. Retorna 1.0 (sem resfriamento) quando μ_i ≤ 0
        ou quando T_i já está em ou abaixo de T_end.
    """
    if estado.temperatura_atual <= estado.temperatura_alvo:
        return 1.0

    # Estimativa do número de iterações restantes
    if tempo_total_s is not None and tempo_total_s > 0:
        fracao_resta = max(0.0, 1.0 - tempo_consumido_s / tempo_total_s)
    elif estado.iters_esperadas_total > 0:
        fracao_resta = max(
            0.0,
            1.0 - iteracao_atual / max(1, estado.iters_esperadas_total),
        )
    else:
        fracao_resta = 0.0

    mu_i = estado.iters_esperadas_total * fracao_resta
    if mu_i <= 1.0:
        return 1.0

    razao = estado.temperatura_alvo / estado.temperatura_atual
    if razao <= 0.0:
        return 1.0
    return razao ** (1.0 / mu_i)


def atualizar_temperatura(estado: EstadoSA, cooling_rate: float) -> None:
    """Aplica resfriamento: T_{i+1} = T_i · ρ_i, com piso em T_end."""
    estado.temperatura_atual = max(
        estado.temperatura_alvo,
        estado.temperatura_atual * cooling_rate,
    )


def aceitar_simulated_annealing(
    *,
    objetivo_corrente: float,
    objetivo_candidato: float,
    temperatura: float,
    rng: random.Random,
) -> Tuple[bool, str]:
    """
    Critério de Kirkpatrick et al. (1983):

        prob = min(1, exp(-(f(s') - f(s)) / T))

    Returns:
        (aceito, motivo) — motivo ∈ {"melhora", "aceito_sa", "rejeitado"}.
    """
    delta = objetivo_candidato - objetivo_corrente
    if delta <= 0.0:
        return True, "melhora"

    if temperatura <= 1e-12:
        return False, "rejeitado"

    prob = math.exp(-delta / temperatura)
    if rng.random() < prob:
        return True, "aceito_sa"
    return False, "rejeitado"


# =====================================================================
# Destroy limit decrescente — Seção 3.1.3
# =====================================================================

def inicializar_destroy_limit(
    *,
    n_max_inicial: int,
    delta: int,
    iters_esperadas_total: int,
) -> EstadoDestroyLimit:
    """
    Pré-computa o expoente do decaimento:

        n_max(i) = ⌊n_0_max − i^y⌋

    com y = log_m((δ-1)/δ · n_0_max), m = ν (iterações esperadas totais).
    """
    n_max_inicial = max(1, int(n_max_inicial))
    delta = max(2, int(delta))
    m = max(2, int(iters_esperadas_total))

    alvo = (delta - 1) / delta * n_max_inicial
    alvo = max(alvo, 1e-9)
    expoente = math.log(alvo) / math.log(m)

    return EstadoDestroyLimit(
        n_max_inicial=n_max_inicial,
        n_max_corrente=n_max_inicial,
        delta=delta,
        _expoente=expoente,
    )


def calcular_destroy_limit(
    estado: EstadoDestroyLimit,
    iteracao: int,
) -> int:
    """
    Retorna n_max(i) — fórmula explícita da Seção 3.1.3.

    Garante n_max(i) ≥ ⌊n_0_max / δ⌋ no final.
    """
    if iteracao <= 0:
        return estado.n_max_inicial

    decremento = iteracao ** estado._expoente
    n = int(estado.n_max_inicial - decremento)
    piso = max(1, estado.n_max_inicial // estado.delta)
    return max(piso, n)


# =====================================================================
# Reheats — Seção 3.1.4
# =====================================================================

def reheat_temperatura(
    estado_sa: EstadoSA,
    estado_destroy: EstadoDestroyLimit,
    *,
    objetivo_incumbente: float,
    psi: float,
) -> None:
    """
    Reaquece a temperatura conforme Connolly (1992):
        T = -ψ · f(incumbente) / ln(0.5)

    e restaura o destroy limit ao valor inicial. Mecanismo de escape
    de ótimos locais (Seção 3.1.4).
    """
    f = max(objetivo_incumbente, 1e-9)
    estado_sa.temperatura_atual = -psi * f / math.log(0.5)
    estado_sa.temperatura_atual = max(
        estado_sa.temperatura_atual, estado_sa.temperatura_alvo
    )
    estado_sa.iters_sem_melhora_global = 0
    estado_destroy.n_max_corrente = estado_destroy.n_max_inicial


# =====================================================================
# Penalidade adaptativa de inviabilidade — Seção 3.1.5
# =====================================================================

def inicializar_penalidade_inviabilidade(
    *,
    objetivo_inicial: float,
    total_aulas: int,
    p_max: float,
    alpha: float,
) -> EstadoInviabilidade:
    """
    Inicializa a penalidade p = max(1, p_avg), com p_avg = f₀ / n.
    """
    p_avg = (
        objetivo_inicial / total_aulas if total_aulas > 0 else 1.0
    )
    p_inicial = max(1.0, p_avg)
    return EstadoInviabilidade(
        penalidade_atual=p_inicial,
        p_avg=p_avg,
        p_max=p_max,
        alpha=alpha,
    )


def atualizar_penalidade_inviabilidade(
    estado: EstadoInviabilidade,
    *,
    aceita_inviavel: bool,
    aceita_viavel: bool,
) -> None:
    """
    Atualiza p conforme Gendreau et al. (1994):

        - aceita viável: p = max(1, p / α)
        - aceita inviável: p = min(p · α, p_max)
    """
    if aceita_viavel:
        estado.penalidade_atual = max(1.0, estado.penalidade_atual / estado.alpha)
    elif aceita_inviavel:
        estado.penalidade_atual = min(estado.penalidade_atual * estado.alpha, estado.p_max)


def calcular_p_max(
    *,
    p_stab: float,
    p_cap_por_aula: float,
    p_comp_por_aula: float,
) -> float:
    """
    Estimativa de p_max conforme Seção 3.1.5:

        p_max = p_STAB + max_{c ∈ C}( max_r(p_CAP·s_cr) + p_COMP·|{cu : c ∈ K_cu}|)

    No artigo, esta é a maior penalidade possível de uma aula deslocada.
    Aqui usamos uma estimativa simplificada usando os pesos soft do projeto.
    """
    return max(1.0, p_stab + p_cap_por_aula + p_comp_por_aula)
