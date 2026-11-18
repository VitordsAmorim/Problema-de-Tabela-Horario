"""
timetable.problems.ufes.evaluation.components
===============================

Tipos compartilhados pelos componentes da funcao objetivo.

A classe SoftResult e o contrato comum retornado por cada calculo soft:
nome do componente, penalidade total e um dicionario de detalhamento
por entidade (curso, curriculo, professor) usado nas exportacoes e PDFs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class SoftResult:
    """Transporta a penalidade bruta e sua decomposição antes da aplicação do peso."""
    nome: str
    penalidade: float
    breakdown: Dict[str, Any]  # detalhado (por curso/currículo/professor etc.)
