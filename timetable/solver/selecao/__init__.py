"""
timetable.solver.selecao
========================

Estratégias de seleção dos operadores (destruição/reparo) do ALNS.

Hoje o ALNS oferece três modos (config ``SELECAO_OPERADOR``):

- ``"roleta_pesos"`` : roleta proporcional ao peso adaptativo (Ropke & Pisinger,
  2006) — implementada em ``timetable.solver.alns`` (``_escolher_por_roleta``).
- ``"uniforme"``   : todos os operadores com a mesma probabilidade.
- ``"grasp_reativo"``: probabilidades recalculadas periodicamente no estilo
  do GRASP com α reativo (Prais & Ribeiro 2000; adaptação de Souza, 2024) —
  implementada aqui em :mod:`grasp_reativo`.
"""

from timetable.solver.selecao.grasp_reativo import SelecaoGraspReativa

__all__ = ["SelecaoGraspReativa"]
