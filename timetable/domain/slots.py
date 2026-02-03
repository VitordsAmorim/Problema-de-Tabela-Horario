from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator, Tuple

from timetable.parsing.parser_ctt import Problema


@dataclass(frozen=True, order=True)
class Slot:
    """
    Representa um slot de tempo: (dia, período)

    - dia: 0..dias-1
    - periodo: 0..periodos_por_dia-1
    """
    dia: int
    periodo: int

    def id_global(self, periodos_por_dia: int) -> int:
        """Converte (dia, periodo) para um índice global."""
        return self.dia * periodos_por_dia + self.periodo

    @staticmethod
    def de_id_global(t: int, periodos_por_dia: int) -> "Slot":
        """Converte índice global para (dia, periodo)."""
        dia = t // periodos_por_dia
        periodo = t % periodos_por_dia
        return Slot(dia, periodo)


def gerar_slots(problema: Problema) -> Iterator[Slot]:
    """Gera todos os slots possíveis do problema."""
    for d in range(problema.dias):
        for p in range(problema.periodos_por_dia):
            yield Slot(d, p)


def chave_slot(slot: Slot) -> Tuple[int, int]:
    """Só um helper para usar como chave simples (dia, periodo)."""
    return (slot.dia, slot.periodo)
