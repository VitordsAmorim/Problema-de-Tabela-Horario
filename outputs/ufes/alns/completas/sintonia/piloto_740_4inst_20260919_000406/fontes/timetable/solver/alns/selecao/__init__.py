"""
timetable.solver.alns.selecao
========================

Estratégias de seleção dos operadores (destruição/reparo) do ALNS.

O ALNS oferece três modos (config ``SELECAO_OPERADOR``):

- ``"selecao_reativa"``: **PADRÃO, método da dissertação.** Probabilidades
  recalculadas periodicamente a partir da FO média de cada operador no segmento
  (inspirado no GRASP com α reativo: Prais & Ribeiro 2000; adaptação de Souza,
  2024), implementada aqui em :mod:`selecao_reativa`.
- ``"roleta_pesos"`` : roleta proporcional ao peso adaptativo (Ropke & Pisinger,
  2006), implementada em ``timetable.solver.alns.ufes.algoritmo`` (``_escolher_por_roleta``).
- ``"uniforme"``   : todos os operadores com a mesma probabilidade.

Os dois últimos existem como **tratamentos de comparação**, hoje **adiados**
(decisão de 2026-08-13): a versão-base e a campanha de sintonia rodam só com a
seleção reativa. Protocolo do comparativo preservado em
``docs/comparacao_modos_selecao.md``.
"""

from timetable.solver.alns.selecao.selecao_reativa import SelecaoReativa

__all__ = ["SelecaoReativa"]
