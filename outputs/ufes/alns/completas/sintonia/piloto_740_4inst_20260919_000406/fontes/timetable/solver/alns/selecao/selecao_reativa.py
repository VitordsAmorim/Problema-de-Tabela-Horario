"""
timetable.solver.alns.selecao.selecao_reativa
========================================

**Seleção reativa de operadores:** mecanismo de escolha dos operadores de
destruição e reparo do ALNS por distribuições de probabilidade que se ajustam
ao desempenho observado.

É o mecanismo da versão-base da dissertação; corresponde ao Algoritmo 2
(``SelecaoReativa``) do pseudocódigo em
``Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex``.

Inspiração: o **GRASP com α reativo** (Prais & Ribeiro, 2000; F. G. A. de
Souza, 2024: "Reactive α GRASP", Alg. 7), onde a mesma mecânica reativa é
aplicada ao parâmetro α de um construtivo. Aqui ela é adaptada para escolher
*operadores* em vez de valores de α: daí o nome próprio "seleção reativa de
operadores" em lugar de "GRASP reativo" (ver a decisão de nomenclatura em
``timetable/solver/config.py``, bloco ``SELECAO_OPERADOR``).

Ideia:

- Há um conjunto A de candidatos. No artigo, A = {α1, ..., αn}; aqui,
  **A = conjunto de operadores** (um conjunto para destruição e outro para
  reparo).
- Cada candidato i tem uma probabilidade Pi de ser escolhido. No início,
  Pi = 1/n (uniforme).
- A cada ``B`` iterações a distribuição é recalculada com base no desempenho
  observado no segmento:

      Mi = média da função objetivo (FO) das soluções produzidas quando o
           operador i foi usado no segmento;
      qi = (1 / Mi) ** delta;                    (Eq. 1 do pseudocodigo do projeto;
                                                  Eq. 3.20 em Souza, 2024)
      Pi = qi / sum_j(qj).                        (Eq. 2 do pseudocodigo do projeto;
                                                  Eq. 3.19 em Souza, 2024)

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
  referência. Mudar para ganhos de FO exige outra definição de qualidade,
  especialmente para ganhos nulos ou negativos; seria outro experimento.
- **Qual FO é registrada (decisão de 2026-08-12):** o chamador credita
  ``f(s') = softs + penalidade por aula não alocada``, a MESMA função que o
  Simulated Annealing usa para aceitar ou rejeitar a candidata, como manda o
  Alg. 1 do pseudocódigo. Até esta data registrava-se apenas a FO soft, o que
  **premiava o operador que falhava**: uma solução com aulas fora tem menos
  violações soft e, portanto, FO soft menor, o reparo malsucedido parecia
  melhor e ganhava probabilidade. Ver ``timetable/solver/alns.py`` (bloco
  "Seleção reativa: Registrar") e o CHANGELOG.
- **Warm-up:** enquanto houver operadores nunca escolhidos, a seleção força um
  deles (sorteio sem reposição), garantindo ao menos uma observação de cada
  operador antes de a preferência começar a concentrar. Depois, a escolha passa
  a ser guiada 100% pelas probabilidades.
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
        if not operadores:
            raise ValueError("SelecaoReativa: lista de operadores vazia.")
        # `operadores` e o conjunto O do texto (Eqs. 1 e 2 do pseudocodigo).
        # Renomeado de `nomes` em 2026-09-05 para alinhar codigo e notacao.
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
