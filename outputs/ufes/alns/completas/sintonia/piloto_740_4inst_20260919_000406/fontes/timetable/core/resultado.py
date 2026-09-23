"""Envelope do resultado; avaliações e soluções pertencem a cada problema."""

from dataclasses import dataclass
from typing import Any


@dataclass
class ResultadoSolver:
    nome_solver: str
    avaliacao_final: Any
    avaliacao_best: Any
    solucao_best: Any
    iteracoes: int
    resultado_bruto: Any
