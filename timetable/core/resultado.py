"""Envelope do resultado; avaliações e soluções pertencem a cada problema."""

from dataclasses import dataclass
from typing import Any


@dataclass
class ResultadoSolver:
    """Envelope comum que associa o método à solução, às avaliações e às métricas específicas."""
    nome_solver: str
    avaliacao_final: Any
    avaliacao_best: Any
    solucao_best: Any
    iteracoes: int
    resultado_bruto: Any
