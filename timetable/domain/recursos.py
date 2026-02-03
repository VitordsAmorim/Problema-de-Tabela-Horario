from __future__ import annotations
from dataclasses import dataclass
from typing import List, Literal

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema


TipoRecurso = Literal["SALA", "LAB"]


@dataclass(frozen=True)
class Recurso:
    """
    Recurso físico onde uma aula ocorre.
    Pode ser uma Sala ou um Laboratório.
    """
    tipo: TipoRecurso     # "SALA" ou "LAB"
    codigo: str           # ex.: rA, rB, lab1
    capacidade: int


def recursos_eligiveis(problema: Problema, aula: Aula) -> List[Recurso]:
    """
    Retorna os recursos possíveis para a aula, considerando:
    - tipo da aula (S -> salas, L -> labs)
    - capacidade >= alunos
    """
    if aula.tipo == "S":
        candidatos = [
            Recurso("SALA", cod, sala.capacidade)
            for cod, sala in problema.salas.items()
        ]
    elif aula.tipo == "L":
        candidatos = [
            Recurso("LAB", cod, lab.capacidade)
            for cod, lab in problema.laboratorios.items()
        ]
    else:
        raise ValueError(f"Tipo de aula inválido: {aula.tipo!r} em {aula.id_aula}")

    # filtra por capacidade
    elegiveis = [r for r in candidatos if r.capacidade >= aula.alunos]
    return elegiveis
