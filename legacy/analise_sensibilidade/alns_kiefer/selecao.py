"""
timetable.solver.alns_kiefer.selecao
====================================

Mecanismo adaptativo de seleção por roleta e atualização de pesos por
segmento, conforme Seção 3.1.1 de Kiefer et al. (2017).

Fórmula de atualização (idêntica à do artigo):

    w_j^novo = w_j^antigo (1 − r) + r · (π_j / φ_j) · (t_ref / t_j)

onde:
    π_j: score acumulado do operador j no segmento
    φ_j: número de chamadas do operador j no segmento
    t_j: tempo computacional médio do operador j
    t_ref: tempo médio do operador de referência (2-stage best, conforme
           escolha do artigo)
    r: reaction factor

O fator (t_ref / t_j) é OMITIDO para operadores que não são de reparo
(ou seja, ele aplica-se apenas à roleta de reparo, conforme o artigo).
Para destroy operators, a fórmula reduz a:

    w_j^novo = w_j^antigo (1 − r) + r · (π_j / φ_j)

O tempo médio também é atualizado:

    t_j^novo = t_j^antigo (1 − r) + r · (τ_j / φ_j)

onde τ_j é o tempo total acumulado do operador j no segmento.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional, Sequence

from timetable.solver.alns_kiefer.estado import OperadorState


def escolher_por_roleta(
    rng: random.Random,
    operadores: Sequence[OperadorState],
) -> OperadorState:
    """
    Seleciona um operador por roleta ponderada (Seção 3.1.1).

    Probabilidade do operador j: w_j / Σ_i w_i.

    Args:
        rng: gerador aleatório com seed controlada.
        operadores: sequência de operadores candidatos.

    Returns:
        O operador escolhido.
    """
    pesos_positivos = [max(op.peso, 0.0) for op in operadores]
    total = sum(pesos_positivos)
    if total <= 0.0:
        return rng.choice(list(operadores))

    alvo = rng.random() * total
    acumulado = 0.0
    for op, w in zip(operadores, pesos_positivos):
        acumulado += w
        if acumulado >= alvo:
            return op
    return operadores[-1]


def atualizar_pesos_segmento(
    operadores: Sequence[OperadorState],
    *,
    reaction_factor: float,
    tempo_medio_referencia: Optional[float] = None,
    normalizar_por_tempo: bool = False,
    peso_minimo: float = 1e-6,
) -> None:
    """
    Atualiza pesos e tempos médios ao final de um segmento, conforme
    Pisinger & Ropke (2007) e Seção 3.1.1 de Kiefer et al. (2017).

    Args:
        operadores: lista de operadores cujos contadores de segmento serão usados.
        reaction_factor: fator de reação r ∈ [0, 1].
        tempo_medio_referencia: t_ref para normalização. Tipicamente o
            tempo médio do operador 2-stage best. Quando ``normalizar_por_tempo``
            for True e este valor for None, a normalização é ignorada.
        normalizar_por_tempo: se True, aplica o fator (t_ref / t_j). Conforme
            o artigo, isso deve ser ativado apenas para operadores de reparo.
        peso_minimo: piso para o peso (evita extinção de operadores).
    """
    r = reaction_factor

    for op in operadores:
        # --- Atualizar tempo médio do operador ---
        if op.chamadas_segmento > 0:
            tempo_medio_segmento = op.tempo_segmento / op.chamadas_segmento
            op.tempo_medio = op.tempo_medio * (1.0 - r) + r * tempo_medio_segmento
        # Se não foi chamado no segmento, mantém o tempo médio anterior.

        # --- Atualizar peso ---
        if op.chamadas_segmento > 0:
            score_medio = op.score_segmento / op.chamadas_segmento

            if (
                normalizar_por_tempo
                and tempo_medio_referencia is not None
                and op.tempo_medio > 1e-12
            ):
                fator_tempo = tempo_medio_referencia / op.tempo_medio
            else:
                fator_tempo = 1.0

            op.peso = op.peso * (1.0 - r) + r * score_medio * fator_tempo
            op.peso = max(op.peso, peso_minimo)

        # Reset dos contadores de segmento
        op.reiniciar_segmento()
        op.historico_pesos.append(op.peso)


def pesos_atuais(operadores: Sequence[OperadorState]) -> Dict[str, float]:
    """Snapshot dos pesos correntes para logging/trajetória."""
    return {op.nome: round(op.peso, 6) for op in operadores}


def tempo_medio_referencia_atual(
    operadores: Sequence[OperadorState],
    nome_referencia: str,
) -> Optional[float]:
    """
    Retorna o tempo médio atual do operador de referência, se existir.
    O artigo usa "2-stage best" — ver Seção 3.1.1.
    """
    for op in operadores:
        if op.nome == nome_referencia:
            return op.tempo_medio if op.tempo_medio > 0 else None
    return None
