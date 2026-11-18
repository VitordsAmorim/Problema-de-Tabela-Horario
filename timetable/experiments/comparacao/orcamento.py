"""Contabilidade temporal explícita; tempos históricos não são medidos novamente."""

import math


def saldo_tempo(total: float, preparacao: float, construcao: float = 0.0) -> float:
    """Desconta preparação e construção do limite total, recusando saldo não positivo."""
    valores = (total, preparacao, construcao)
    if any(not math.isfinite(v) or v < 0 for v in valores) or total <= 0:
        raise ValueError("Tempos devem ser finitos e não negativos; orçamento deve ser positivo")
    saldo = total - preparacao - construcao
    if saldo <= 0:
        raise ValueError("Preparação e construção esgotam o orçamento: rever o piloto")
    return saldo


def contabilidade(total: float, preparacao: float, construcao: float) -> dict:
    """Registra o tempo creditado à inicial e o saldo disponível para a busca."""
    return {
        "escopo": "total_contabilizado",
        "limite_s": total,
        "preparacao_s": preparacao,
        "construcao_creditada_s": construcao,
        "origem_tempo_construcao": "inicial_salva",
        "deslocamento_curva_s": preparacao + construcao,
        "limite_busca_s": saldo_tempo(total, preparacao, construcao),
    }
