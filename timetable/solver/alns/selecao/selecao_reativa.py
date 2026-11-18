"""Seleção reativa de destrutivos e reparos, com distribuições independentes.

Após aquecimento sem reposição, a escolha usa as probabilidades atuais. A cada B
iterações, qi = (1 / max(Mi, eps)) ** delta e Pi = qi / soma(q). Mi é a média da
pontuação das candidatas do segmento: FO soft mais penalidade por faltantes,
como na aceitação SA. Operador sem uso recebe a média das médias observadas.

Estatísticas acumuladas não orientam Pi. O controle uniforme reutiliza escolhas
e métricas, mantendo Pi = 1/n. Referência: Algoritmo 2 do pseudocódigo do projeto.
"""

from __future__ import annotations

import copy
import random
from typing import Dict, List, Sequence


class SelecaoReativa:
    """Distribuição reativa de probabilidades sobre um conjunto de operadores."""

    def __init__(
        self,
        operadores: Sequence[str],
        *,
        B: int = 100,
        delta: float = 2.0,
        rng: random.Random | None = None,
        eps: float = 1e-9,
    ) -> None:
        """Inicializa probabilidades uniformes, aquecimento e estatísticas separadas por
        segmento.
        """
        if not operadores:
            raise ValueError("SelecaoReativa: lista de operadores vazia.")
        # `operadores` e o conjunto O do texto (Eqs. 1 e 2 do pseudocodigo).
        self.operadores: List[str] = list(operadores)
        self.B = max(1, int(B))
        self.delta = float(delta)
        self.rng = rng or random.Random()
        self.eps = float(eps)

        n = len(self.operadores)
        # Pi inicial uniforme (Alg. 2 do pseudocodigo; Alg. 7 em Souza, 2024).
        self.prob: Dict[str, float] = {nm: 1.0 / n for nm in self.operadores}
        # Histórico do segmento: soma das FOs e nº de escolhas por operador
        # (o "history" do algoritmo: quantas vezes escolhido e quanto rendeu).
        self._soma_fo: Dict[str, float] = {nm: 0.0 for nm in self.operadores}
        self._contagem: Dict[str, int] = {nm: 0 for nm in self.operadores}
        # Acumuladores do RUN INTEIRO, NAO sao zerados por atualizar().
        # Servem somente para relatório da pontuação acumulada; não geram Pi.
        # A última janela é registrada separadamente.
        # O _soma_fo/_contagem acima guarda apenas o
        # segmento corrente e e zerado a cada B iteracoes).
        self._soma_fo_total: Dict[str, float] = {nm: 0.0 for nm in self.operadores}
        self._contagem_total: Dict[str, int] = {nm: 0 for nm in self.operadores}
        self._inicio_segmento = 1
        self._ultima_atualizacao: dict[str, dict] = {}
        # Warm-up: garante que cada operador seja escolhido ao menos 1 vez antes
        # de a seleção passar a ser guiada pelas probabilidades. Sorteia sem
        # reposição entre os operadores pendentes; quando a lista esvazia,
        # entra a fase reativa (sorteio por Pi). É o `pend` do Algoritmo 2
        # do pseudocódigo: fila de OPERADORES, não de aulas.
        self._operadores_pendentes: List[str] = list(self.operadores)

    # ------------------------------------------------------------------
    def escolher(self) -> str:
        """
        Sorteia um operador. Durante o warm-up (enquanto houver operadores nunca
        escolhidos), retorna um deles; depois, sorteia conforme as probabilidades.
        """
        if self._operadores_pendentes:
            i = self.rng.randrange(len(self._operadores_pendentes))
            return self._operadores_pendentes.pop(i)
        alvo = self.rng.random()
        acumulado = 0.0
        for nm in self.operadores:
            acumulado += self.prob[nm]
            if acumulado >= alvo:
                return nm
        return self.operadores[-1]

    # ------------------------------------------------------------------
    def registrar(self, nome: str, fo: float) -> None:
        """Registra a FO obtida na iteração em que ``nome`` foi usado."""
        if nome in self._soma_fo:
            self._soma_fo[nome] += float(fo)
            self._contagem[nome] += 1
            self._soma_fo_total[nome] += float(fo)
            self._contagem_total[nome] += 1

    # ------------------------------------------------------------------
    def atualizar(self) -> None:
        """
        Recalcula a distribuição a partir do histórico do segmento
        (Eqs. 1 e 2 do pseudocódigo) e zera o histórico. Deve ser chamada a cada
        ``B`` iterações.
        """
        usados = [nm for nm in self.operadores if self._contagem[nm] > 0]
        if usados:
            medias = {nm: self._soma_fo[nm] / self._contagem[nm] for nm in usados}
            media_global = sum(medias.values()) / len(medias)
            # Mi: usados -> própria média; não usados -> média global (neutro).
            mi = {nm: medias.get(nm, media_global) for nm in self.operadores}
            q = {nm: (1.0 / max(mi[nm], self.eps)) ** self.delta for nm in self.operadores}
            soma_q = sum(q.values())
            if soma_q > 0:
                self.prob = {nm: q[nm] / soma_q for nm in self.operadores}
                fim = sum(self._contagem_total.values())
                self._ultima_atualizacao = {
                    nm: {
                        "iteracao_inicio": self._inicio_segmento,
                        "iteracao_fim": fim,
                        "n_observacoes": self._contagem[nm],
                        "media_observada": medias.get(nm),
                        "media_utilizada": mi[nm],
                        "imputada": self._contagem[nm] == 0,
                        "q": q[nm],
                        "delta": self.delta,
                        "eps": self.eps,
                    }
                    for nm in self.operadores
                }
        self._inicio_segmento = sum(self._contagem_total.values()) + 1
        # Se ninguém foi usado no segmento, mantém a distribuição anterior.
        self._soma_fo = {nm: 0.0 for nm in self.operadores}
        self._contagem = {nm: 0 for nm in self.operadores}

    # ------------------------------------------------------------------
    def snapshot_probabilidades(self) -> Dict[str, float]:
        """Cópia da distribuição atual (para logging/exportação)."""
        return dict(self.prob)

    # ------------------------------------------------------------------
    def snapshot_estatisticas(self) -> dict[str, dict]:
        """Separa a pontuação acumulada da janela que gerou a probabilidade.

        A pontuação inclui aulas ausentes e pertence ao par destruição/reparo.
        Probabilidade final não é uma estimativa de contribuição individual.
        Sem atualização, a distribuição é inicial e a janela é None.
        """
        saida = {}
        for nm in self.operadores:
            n = self._contagem_total[nm]
            saida[nm] = {
                "prob": self.prob[nm],
                "pontuacao_media_execucao": (self._soma_fo_total[nm] / n) if n else None,
                "n_usos_execucao": n,
                "ultima_atualizacao": copy.deepcopy(self._ultima_atualizacao.get(nm)),
                "n_usos_pendentes": self._contagem[nm],
            }
        return saida
