"""
timetable.problems.ufes.domain.recursos
=========================

Modelagem dos recursos fisicos (sala, laboratorio) e selecao daqueles
elegiveis para cada aula.

Um recurso possui tipo (sala comum, laboratorio de informatica, ...) e
capacidade. A funcao recursos_eligiveis filtra o universo de recursos
do problema mantendo so os compativeis com a aula em termos de tipo
e capacidade - etapa essencial para limitar o dominio.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Literal

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema

TipoRecurso = Literal["SALA", "LAB"]
"""
Tipo de recurso físico.

Valores possíveis:
    - "SALA": sala de aula
    - "LAB": laboratório
"""


@dataclass(frozen=True)
class Recurso:
    """
    Representar um recurso físico no qual uma aula pode ser alocada.

    Estrutura conceitual da entidade Recurso (equivalente a uma `struct` em C):

        Recurso {
            tipo       : TipoRecurso
            codigo     : str
            capacidade : int
        }

    Um recurso representa um local físico disponível para alocação (por exemplo, uma sala de aula ou um laboratório). No modelo adotado, o recurso define o aspecto espacial da decisão de alocação, sendo combinado com uma aula e um periodo para formar uma alocação completa.

    Attributes:
        tipo:
            Tipo do recurso físico. Deve assumir um dos valores definidos em `TipoRecurso`: "SALA" ou "LAB".
        codigo:
            Identificador do recurso na instância do problema (por exemplo, "rA","rB", "lab1").
        capacidade:
            Capacidade máxima do recurso (por exemplo, número de lugares).
    """

    tipo: TipoRecurso
    codigo: str
    capacidade: int


def recursos_eligiveis(problema: Problema, aula: Aula) -> List[Recurso]:
    """
    Determinar os recursos físicos elegíveis para uma aula.

    A elegibilidade é definida por dois critérios:
    1) Compatibilidade de tipo:
       - aulas do tipo "S" utilizam salas ("SALA");
       - aulas do tipo "L" utilizam laboratórios ("LAB").
    2) Capacidade:
       - o recurso deve possuir `capacidade >= aula.alunos`.

    Args:
        problema:
            Instância do problema contendo os recursos físicos disponíveis,
            incluindo salas e laboratórios.
        aula:
            Aula para a qual se deseja obter os recursos elegíveis.

    Returns:
        Lista de `Recurso` compatíveis com a aula, filtrados por tipo e capacidade.
        A lista pode ser vazia caso não existam recursos que atendam aos critérios.

    Raises:
        ValueError:
            Se `aula.tipo` não for um valor esperado ("S" ou "L").
    """
    if aula.tipo == "S":
        candidatos = [Recurso("SALA", cod, sala.capacidade) for cod, sala in problema.salas.items()]
    elif aula.tipo == "L":
        candidatos = [
            Recurso("LAB", cod, lab.capacidade) for cod, lab in problema.laboratorios.items()
        ]
    else:
        raise ValueError(f"Tipo de aula inválido: {aula.tipo!r} em {aula.id_aula}")

    elegiveis = [r for r in candidatos if r.capacidade >= aula.alunos]
    return elegiveis
