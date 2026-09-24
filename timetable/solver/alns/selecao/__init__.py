"""
timetable.solver.alns.selecao
========================

Estratégias de seleção dos operadores (destruição/reparo) do ALNS.

A produção aceita somente ``selecao_reativa``:

- ``"selecao_reativa"``: **PADRÃO, método da dissertação.** Probabilidades
  recalculadas periodicamente a partir da FO média de cada operador no segmento
  (inspirado no GRASP com α reativo: Prais & Ribeiro 2000; adaptação de Souza,
  2024), implementada aqui em :mod:`selecao_reativa`.
Os auxiliares históricos de roleta por pesos e seleção uniforme estão preservados
em ``timetable.solver.alns.ufes.operadores``, mas esses modos são recusados pelo
solver de produção. Não são alternativas habilitadas para campanhas atuais.
"""

from timetable.solver.alns.selecao.selecao_reativa import SelecaoReativa

__all__ = ["SelecaoReativa"]
