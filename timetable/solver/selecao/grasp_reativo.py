"""
timetable.solver.selecao.grasp_reativo
======================================

Seleção de operadores do ALNS por **probabilidades no estilo GRASP com α
reativo**, adaptada para escolher operadores de destruição/reparo em vez do
parâmetro α de um construtivo.

Ideia (Filipe Gomes Arante de Souza, 2024 — "Reactive α GRASP", Alg. 7; e
Prais & Ribeiro, 2000):

- Há um conjunto A de candidatos. No artigo, A = {α1, ..., αn}; aqui,
  **A = conjunto de operadores** (um conjunto para destruição e outro para
  reparo).
- Cada candidato i tem uma probabilidade Pi de ser escolhido. No início,
  Pi = 1/n (uniforme).
- A cada ``B`` iterações a distribuição é recalculada com base no desempenho
  observado no segmento:

      Mi = média da função objetivo (FO) das soluções produzidas quando o
           operador i foi usado no segmento;
      qi = (1 / Mi) ** delta;                    (Eq. 3.20 do trabalho)
      Pi = qi / sum_j(qj).                        (Eq. 3.19 do trabalho)

  Como o problema é de MINIMIZAÇÃO, operadores que levam a FO média mais
  baixa recebem qi maior e, portanto, Pi maior. O expoente ``delta`` (> 0)
  controla o quão agressiva é a preferência pelos melhores.

Observações de projeto:

- São mantidas DUAS distribuições independentes: uma para os operadores de
  destruição e outra para os de reparo (escolhidos separadamente por
  iteração, como no Algoritmo 1 do artigo SBPO 2024).
- Operadores não usados em um segmento recebem, na atualização, a média
  global do segmento como Mi (valor neutro), de modo que continuam
  selecionáveis (evita zerar probabilidades e perder diversificação).
- ``Mi`` usa a FO da solução produzida (menor = melhor), fiel ao trabalho de
  referência. Caso se prefira medir "contribuição" (ganho de FO), basta
  alterar o valor passado em :meth:`registrar` e inverter o expoente.
- **Warm-up:** enquanto houver operadores nunca escolhidos, a seleção força um
  deles (sorteio sem reposição), garantindo ao menos uma observação de cada
  operador antes de a preferência começar a concentrar. Depois, a escolha passa
  a ser guiada 100% pelas probabilidades.
"""

from __future__ import annotations

import random
from typing import Dict, List, Sequence


class SelecaoGraspReativa:
    """Distribuição reativa de probabilidades sobre um conjunto de operadores."""

    def __init__(
        self,
        nomes: Sequence[str],
        *,
        B: int = 100,
        delta: float = 2.0,
        rng: random.Random | None = None,
        eps: float = 1e-9,
    ) -> None:
        if not nomes:
            raise ValueError("SelecaoGraspReativa: lista de operadores vazia.")
        self.nomes: List[str] = list(nomes)
        self.B = max(1, int(B))
        self.delta = float(delta)
        self.rng = rng or random.Random()
        self.eps = float(eps)

        n = len(self.nomes)
        # Pi inicial uniforme (linha 1 do Algoritmo 7).
        self.prob: Dict[str, float] = {nm: 1.0 / n for nm in self.nomes}
        # Histórico do segmento: soma das FOs e nº de escolhas por operador
        # (o "history" do algoritmo: quantas vezes escolhido e quanto rendeu).
        self._soma_fo: Dict[str, float] = {nm: 0.0 for nm in self.nomes}
        self._contagem: Dict[str, int] = {nm: 0 for nm in self.nomes}
        # Warm-up: garante que cada operador seja escolhido ao menos 1 vez antes
        # de a seleção passar a ser guiada pelas probabilidades. Sorteia sem
        # reposição entre os "pendentes"; quando a lista esvazia, entra a fase
        # reativa (sorteio por Pi).
        self._pendentes: List[str] = list(self.nomes)

    # ------------------------------------------------------------------
    def escolher(self) -> str:
        """
        Sorteia um operador. Durante o warm-up (enquanto houver operadores nunca
        escolhidos), retorna um deles; depois, sorteia conforme as probabilidades.
        """
        if self._pendentes:
            return self._pendentes.pop(self.rng.randrange(len(self._pendentes)))
        alvo = self.rng.random()
        acumulado = 0.0
        for nm in self.nomes:
            acumulado += self.prob[nm]
            if acumulado >= alvo:
                return nm
        return self.nomes[-1]

    # ------------------------------------------------------------------
    def registrar(self, nome: str, fo: float) -> None:
        """Registra a FO obtida na iteração em que ``nome`` foi usado."""
        if nome in self._soma_fo:
            self._soma_fo[nome] += float(fo)
            self._contagem[nome] += 1

    # ------------------------------------------------------------------
    def atualizar(self) -> None:
        """
        Recalcula a distribuição a partir do histórico do segmento
        (Eqs. 3.19 e 3.20) e zera o histórico. Deve ser chamada a cada
        ``B`` iterações.
        """
        usados = [nm for nm in self.nomes if self._contagem[nm] > 0]
        if usados:
            medias = {nm: self._soma_fo[nm] / self._contagem[nm] for nm in usados}
            media_global = sum(medias.values()) / len(medias)
            # Mi: usados -> própria média; não usados -> média global (neutro).
            mi = {nm: medias.get(nm, media_global) for nm in self.nomes}
            q = {nm: (1.0 / max(mi[nm], self.eps)) ** self.delta for nm in self.nomes}
            soma_q = sum(q.values())
            if soma_q > 0:
                self.prob = {nm: q[nm] / soma_q for nm in self.nomes}
        # Se ninguém foi usado no segmento, mantém a distribuição anterior.
        self._soma_fo = {nm: 0.0 for nm in self.nomes}
        self._contagem = {nm: 0 for nm in self.nomes}

    # ------------------------------------------------------------------
    def snapshot_probabilidades(self) -> Dict[str, float]:
        """Cópia da distribuição atual (para logging/exportação)."""
        return dict(self.prob)
