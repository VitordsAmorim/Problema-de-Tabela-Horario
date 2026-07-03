"""
timetable.domain.slots
======================

Definição da unidade temporal ``Periodo`` (par dia × horário) e geração do
conjunto completo de períodos de uma instância.

Terminologia (professores / artigo):
    - **horário**: índice do horário dentro do dia (0..horarios_por_dia-1).
    - **período**: par ``(dia, horário)`` — ex.: "segunda às 10h".
    - **timeslot**: período + sala (ver ``Timeslot`` em ``domain.dominio``).

Períodos são imutáveis e hashable — usados como chave em virtualmente todos
os índices de conflito (cache hard, vizinhanças, exportações).

Compatibilidade: o nome antigo ``Periodo`` e o atributo antigo ``.horario``
(que era o índice do horário) seguem disponíveis como **aliases DEPRECATED** —
migrar para ``Periodo`` e ``.horario``.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator, Tuple

from timetable.parsing.parser_ctt import Problema


@dataclass(frozen=True, order=True)
class Periodo:
    """
    Unidade temporal do problema: um par ``(dia, horário)``.

    Corresponde a "um período" na terminologia dos professores/artigo
    (ex.: "segunda às 10h"). Combinado com uma sala, forma um *timeslot*.

    Attributes:
        dia: índice do dia (0..dias-1).
        horario: índice do horário dentro do dia (0..horarios_por_dia-1).
    """

    dia: int
    horario: int


    def id_global(self, horarios_por_dia: int) -> int:
        """Índice global linear: ``id = dia * horarios_por_dia + horario``."""
        return self.dia * horarios_por_dia + self.horario

    @staticmethod
    def de_id_global(t: int, horarios_por_dia: int) -> "Periodo":
        """Inverso de ``id_global``: recupera ``(dia, horário)`` de um índice."""
        dia = t // horarios_por_dia
        horario = t % horarios_por_dia
        return Periodo(dia, horario)




def gerar_slots(problema: Problema) -> Iterator[Periodo]:
    """Gerar todos os períodos possíveis do problema (dia × horário)."""
    for d in range(problema.dias):
        for h in range(problema.horarios_por_dia):
            yield Periodo(d, h)


def chave_slot(periodo: Periodo) -> Tuple[int, int]:
    """Par ``(dia, horário)`` correspondente ao período."""
    return (periodo.dia, periodo.horario)
