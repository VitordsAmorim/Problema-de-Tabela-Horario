from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

from timetable.domain.slots import Slot
from timetable.domain.recursos import Recurso


@dataclass(frozen=True)
class Alocacao:
    """
    Uma decisão completa para uma aula:
    - slot: (dia, período)
    - recurso: sala ou laboratório
    - professor: professor escolhido (entre os aptos)
    """
    slot: Slot
    recurso: Recurso
    professor: str


@dataclass
class Solucao:
    """
    Representa uma solução (parcial ou completa).

    Estrutura:
    - alocacoes: decisão principal (id_aula -> Alocacao)
    - índices: usados para checar restrições HARD em O(1)
    """
    alocacoes: Dict[str, Alocacao] = field(default_factory=dict)

    # Índices (slot_global, entidade) -> id_aula
    ocupado_recurso: Dict[Tuple[int, str], str] = field(default_factory=dict)
    ocupado_professor: Dict[Tuple[int, str], str] = field(default_factory=dict)
    ocupado_curriculo: Dict[Tuple[int, str], str] = field(default_factory=dict)
    ocupado_curso: Dict[Tuple[int, str], str] = field(default_factory=dict)


    def esta_alocada(self, id_aula: str) -> bool:
        return id_aula in self.alocacoes

    def obter(self, id_aula: str) -> Optional[Alocacao]:
        return self.alocacoes.get(id_aula)

    def total_alocadas(self) -> int:
        return len(self.alocacoes)
