from __future__ import annotations
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Aula:
    """
    Representa uma aula individual (lecture/event no ITC).

    Exemplo de id:
        TecCos#1, TecCos#2, Prog#1, ...
    """
    id_aula: str           # TecCos#1
    codigo_curso: str      # TecCos
    indice: int            # 1, 2, 3, ...
    professores: List[str]
    tipo: str              # 'S' (sala) ou 'L' (laboratório)
    alunos: int
    curriculos: List[str] # currículos aos quais a aula pertence
