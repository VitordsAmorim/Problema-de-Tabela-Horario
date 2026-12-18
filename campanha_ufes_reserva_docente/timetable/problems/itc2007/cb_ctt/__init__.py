"""Track 3 (CB-CTT/UD2): modelo e avaliação independentes da UFES."""

from .avaliacao import avaliar
from .modelo import Alocacao, Disciplina, Instancia, Sala, Solucao
from .parser import ler_instancia
from .solucao import escrever_solucao, ler_solucao

__all__ = ["Alocacao", "Disciplina", "Instancia", "Sala", "Solucao", "avaliar",
           "ler_instancia", "ler_solucao", "escrever_solucao"]
