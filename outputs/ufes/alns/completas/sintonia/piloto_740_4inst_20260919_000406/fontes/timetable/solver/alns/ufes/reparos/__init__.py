"""
timetable.solver.alns.ufes.reparos
========================

Operadores de reparo (reconstrução) **específicos por restrição soft** do ALNS.

Diferente dos reparos genéricos (greedy / best_insertion / regret / 2-stage,
definidos em ``timetable.solver.alns.ufes.algoritmo``), que escolhem a posição de inserção pela
FUNÇÃO OBJETIVO inteira, os reparos deste subpacote são **dirigidos a UMA soft**:
ao reinserir cada aula, escolhem, entre as posições viáveis (hard OK), aquela que
minimiza o custo daquela soft específica (desempate pela FO).

São o espelho, no reparo, dos destrutivos dedicados por soft. Cada reparo aqui
tem objetivo distinto de qualquer reparo já existente (que são todos genéricos).

Reparos disponíveis:

- ``sobrecarga_professor_repair``  → soft ``sobrecarga_professor``
- ``compactacao_curriculo_repair`` → soft ``compactacao_curriculo``
- ``janelas_professor_repair``     → soft ``janelas_professor``
- ``optativas_turno_repair``       → soft ``optativas_turno``
"""

from timetable.solver.alns.ufes.reparos.soft import (
    repair_sobrecarga_professor,
    repair_compactacao_curriculo,
    repair_janelas_professor,
    repair_optativas_turno,
)

__all__ = [
    "repair_sobrecarga_professor",
    "repair_compactacao_curriculo",
    "repair_janelas_professor",
    "repair_optativas_turno",
]
