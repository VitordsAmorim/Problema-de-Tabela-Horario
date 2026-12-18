"""Consulta de resultados e comparação auditável com a referência UFES."""

from .registros import carregar_solucao_alns, localizar_resultado_alns
from .relatorio import montar_relatorio

__all__ = ["carregar_solucao_alns", "localizar_resultado_alns", "montar_relatorio"]
