"""Controle de ablação: mesmo aquecimento e RNG, probabilidades constantes."""

from .selecao_reativa import SelecaoReativa


class SelecaoUniforme(SelecaoReativa):
    """Mantém o portfólio e a coleta de métricas; a FO não orienta a escolha."""

    def atualizar(self) -> None:
        """Abre outro segmento de métricas sem alterar as probabilidades uniformes."""
        self._inicio_segmento = sum(self._contagem_total.values()) + 1
        self._soma_fo = dict.fromkeys(self.operadores, 0.0)
        self._contagem = dict.fromkeys(self.operadores, 0)
