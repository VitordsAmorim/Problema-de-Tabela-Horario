"""
timetable.solver.alns.ufes.features
==============================

Componentes adaptativos adicionados ao ALNS do projeto, inspirados em
Kiefer, Hartl & Schnell (2017), "Adaptive large neighborhood search for
the curriculum-based course timetabling problem", Annals of Operations
Research 252(2):255-282.

Este módulo concentra as 5 melhorias estruturais incorporadas:

    1. ``DestroyLimitDecrescente``:     Seção 3.1.3 do artigo
    2. ``PenalidadeInviabAdaptativa``: Seção 3.1.5
    3. ``NormalizadorPesosTempo``:      Seção 3.1.1 (Pisinger & Ropke 2007)
    4. ``Reheater``:                    Seção 3.1.4 (com restauração do destroy limit)
    5. (operadores extras vivem em ``alns.py`` para minimizar dependências)

A função ``alns_search`` do projeto consome estes componentes via
parâmetros opt-in para preservar retrocompatibilidade.

Adaptações ao porte do problema do projeto
------------------------------------------
- ``h`` (reheat_iters) padrão = 5 000 em vez de 60 000: o projeto opera
  com instâncias de ~30-300 aulas, com 50-200 iters/s, então 5 000
  iterações representa ~25-100 s sem melhora, gatilho realista.
- ``δ`` (destroy decrease) preservado em 3, conforme artigo.
- ``α`` (penalidade inviabilidade) preservado em 1.001.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

# =====================================================================
# 1. Destroy limit decrescente
# =====================================================================


@dataclass
class DestroyLimitDecrescente:
    """
    Limite superior n_max para o número de aulas destruídas por iteração,
    decrescente ao longo da busca.

    Fórmula (Kiefer 2017, Seção 3.1.3):

        n_max(i) = ⌊n_0_max − i^y⌋
        com y = log_m((δ-1)/δ · n_0_max)
        e   m = iters_esperadas_total

    Pisos garantidos:
        - n_max(i) ≥ ⌊n_0_max / δ⌋ no fim da busca.
        - n_max(i) ≥ 1 sempre.

    Attributes:
        n_max_inicial: n_0_max, valor de partida (ex.: 30% das aulas).
        delta: parâmetro de decréscimo (δ = 3 no artigo).
        iters_esperadas: m, número total esperado de iterações.
        ativo: se False, n_max permanece constante (== n_max_inicial).
    """

    n_max_inicial: int
    delta: int = 3
    iters_esperadas: int = 10_000
    ativo: bool = True
    _expoente: float = field(init=False, default=0.0)

    def __post_init__(self) -> None:
        """Ajusta limites mínimos e deriva o expoente usado para reduzir a remoção ao longo da
        busca.
        """
        n0 = max(1, int(self.n_max_inicial))
        d = max(2, int(self.delta))
        m = max(2, int(self.iters_esperadas))
        alvo = max(1e-9, (d - 1) / d * n0)
        self._expoente = math.log(alvo) / math.log(m)
        self.n_max_inicial = n0
        self.delta = d
        self.iters_esperadas = m

    def n_max(self, iteracao: int) -> int:
        """Retorna n_max para a iteração corrente."""
        if not self.ativo or iteracao <= 0:
            return self.n_max_inicial
        piso = max(1, self.n_max_inicial // self.delta)
        decremento = iteracao**self._expoente
        return max(piso, int(self.n_max_inicial - decremento))

    def restaurar_inicial(self) -> None:
        """Restaura n_max ao valor inicial (chamado durante reheat)."""
        # Esta classe é determinística por iteração; o "restaurar" é
        # implementado externamente pelo Reheater zerando o contador i.
        pass


# =====================================================================
# 2. Penalidade adaptativa para inviabilidade
# =====================================================================


@dataclass
class PenalidadeInviabAdaptativa:
    """
    Penalidade por aula não alocada que se autorregula durante a busca
    (Kiefer 2017, Seção 3.1.5; Gendreau et al. 1994).

    Atualização:
        - aceita viável:   p = max(1, p/α)
        - aceita inviável: p = min(p·α, p_max)

    Args:
        p_inicial: penalidade inicial (ex.: f₀ / n_aulas).
        p_max: teto da penalidade.
        alpha: fator multiplicativo de ajuste (1.001 conforme artigo).
        ativo: se False, retorna sempre p_inicial.
    """

    p_inicial: float
    p_max: float
    alpha: float = 1.001
    ativo: bool = True
    p_atual: float = field(init=False)

    def __post_init__(self) -> None:
        """Inicializa a penalidade corrente com piso de uma unidade."""
        self.p_atual = max(1.0, self.p_inicial)

    def valor(self) -> float:
        """Fornece a penalidade adaptada ou a inicial quando a adaptação está desligada."""
        return self.p_atual if self.ativo else self.p_inicial

    def registrar_aceite(self, *, eh_inviavel: bool) -> None:
        """Atualiza p conforme a viabilidade da solução aceita."""
        if not self.ativo:
            return
        if eh_inviavel:
            self.p_atual = min(self.p_atual * self.alpha, self.p_max)
        else:
            self.p_atual = max(1.0, self.p_atual / self.alpha)


# =====================================================================
# 3. Normalizador de pesos pelo tempo computacional médio
# =====================================================================


@dataclass
class TempoOperadorTracker:
    """
    Rastreia tempo médio computacional acumulado por operador, dentro
    de um segmento. Usado para o esquema de normalização da Seção 3.1.1
    do artigo:

        w_j^novo = (1-r) w_j^velho + r · (π_j / φ_j) · (t_ref / t_j)

    O operador de referência é tipicamente o de maior custo estável
    (no artigo: 2-stage best). Aqui, usamos best_insertion_repair como
    análogo (também caro).
    """

    tempo_total_por_op: Dict[str, float] = field(default_factory=dict)
    chamadas_por_op: Dict[str, int] = field(default_factory=dict)
    tempo_medio_por_op: Dict[str, float] = field(default_factory=dict)

    def registrar(self, nome_op: str, duracao_s: float) -> None:
        """Acumula duração em segundos e chamadas do operador no segmento corrente."""
        self.tempo_total_por_op[nome_op] = self.tempo_total_por_op.get(nome_op, 0.0) + duracao_s
        self.chamadas_por_op[nome_op] = self.chamadas_por_op.get(nome_op, 0) + 1

    def finalizar_segmento(self, reaction_factor: float) -> None:
        """
        Atualiza tempo_medio via EMA ao final de um segmento:

            t_j^novo = (1-r) t_j^velho + r · (τ_j / φ_j)
        """
        r = reaction_factor
        for nome in list(self.tempo_total_por_op.keys()):
            phi = self.chamadas_por_op.get(nome, 0)
            if phi <= 0:
                continue
            tempo_medio_segmento = self.tempo_total_por_op[nome] / phi
            t_velho = self.tempo_medio_por_op.get(nome, 0.0)
            self.tempo_medio_por_op[nome] = (
                t_velho * (1.0 - r) + r * tempo_medio_segmento
                if t_velho > 0
                else tempo_medio_segmento
            )
        # Limpa contadores do segmento
        self.tempo_total_por_op.clear()
        self.chamadas_por_op.clear()

    def tempo_referencia(self, nome_referencia: str) -> Optional[float]:
        """Devolve a média válida da referência, ou None se ainda não há medida utilizável."""
        t = self.tempo_medio_por_op.get(nome_referencia)
        return t if (t is not None and t > 1e-9) else None

    def fator_normalizacao(self, nome_op: str, nome_referencia: str) -> float:
        """
        Retorna t_ref / t_j (≥ 1 se o operador for mais barato que a referência).
        Retorna 1.0 se faltar informação.
        """
        t_ref = self.tempo_referencia(nome_referencia)
        t_op = self.tempo_medio_por_op.get(nome_op)
        if t_ref is None or t_op is None or t_op <= 1e-9:
            return 1.0
        return t_ref / t_op


# =====================================================================
# 4. Reheater: combina reheat de temperatura + restauração destroy
# =====================================================================


@dataclass
class Reheater:
    """
    Detecta estagnação de ``h`` iterações sem novo melhor global e,
    quando dispara, executa três ações conjuntas (Seção 3.1.4 do artigo):

        1. Aumenta a temperatura (T = -ψ · f(incumbente) / ln 0.5).
        2. Restaura o destroy limit ao valor inicial (zera o contador
           que controla o decaimento).
        3. Zera o contador de iterações sem melhora.

    Esta combinação é o mecanismo principal de escape de ótimos locais.

    Args:
        reheat_iters: h, iterações sem melhora que disparam o reheat.
        psi: ψ, fração de piora aceita com prob. 50 % após o reheat.
        temperatura_alvo: T_end (limite inferior).
        ativo: se False, nunca dispara.
    """

    reheat_iters: int
    psi: float = 0.04
    temperatura_alvo: float = 0.02
    ativo: bool = True

    iters_sem_melhora_global: int = field(default=0, init=False)
    n_reheats_total: int = field(default=0, init=False)

    def registrar_iteracao(self, *, melhorou_global: bool) -> None:
        """Zera a estagnação após melhoria global ou avança seu contador."""
        if melhorou_global:
            self.iters_sem_melhora_global = 0
        else:
            self.iters_sem_melhora_global += 1

    def deve_reheat(self) -> bool:
        """Indica se o mecanismo está ativo e o limite de estagnação foi atingido."""
        return self.ativo and self.iters_sem_melhora_global >= self.reheat_iters

    def reheat(self, *, objetivo_incumbente: float) -> float:
        """
        Calcula e retorna a nova temperatura. Reseta contadores.
        Quem chama deve atribuir ``temperatura = reheater.reheat(...)``
        e chamar ``destroy_limit_iteracao_offset = iteracao_atual`` para
        restaurar o destroy limit ao valor inicial.
        """
        f = max(objetivo_incumbente, 1e-9)
        nova_T = -self.psi * f / math.log(0.5)
        nova_T = max(nova_T, self.temperatura_alvo)
        self.iters_sem_melhora_global = 0
        self.n_reheats_total += 1
        return nova_T


# =====================================================================
# 5. Helpers de parametrização
# =====================================================================


def estimar_p_max(
    *,
    pesos_soft: Dict[str, float],
    componentes_relevantes: Sequence[str] = (
        "estabilidade_sala",
        "estabilidade_horario",
        "compactacao_curriculo",
    ),
    fator_seguranca: float = 5.0,
) -> float:
    """
    Estimativa simplificada de p_max para a penalidade adaptativa
    (Seção 3.1.5). Soma os pesos soft relevantes vezes um fator de
    segurança para garantir que p nunca exceda a maior penalidade real
    que uma aula deslocada poderia ter.

    Args:
        pesos_soft: dicionário ``pesos_soft`` do Problema.
        componentes_relevantes: nomes dos componentes que contribuem
            mais para a penalidade por aula.
        fator_seguranca: multiplicador prudencial (default 5x).

    Returns:
        p_max ≥ 1.0.
    """
    soma = sum(float(pesos_soft[nome]) for nome in componentes_relevantes)
    return max(1.0, soma * fator_seguranca)


def calcular_n_max_inicial(
    *,
    total_aulas: int,
    pct_pequena: float = 0.30,
    pct_grande: float = 0.25,
    limiar_grande: int = 280,
) -> int:
    """
    Calcula n_0_max conforme regra do artigo (Seção 3.1.3):
        - instâncias < 280 aulas: 30 % das aulas
        - instâncias ≥ 280 aulas: 25 %

    Returns:
        n_0_max ≥ 1.
    """
    pct = pct_pequena if total_aulas < limiar_grande else pct_grande
    return max(1, int(round(pct * total_aulas)))
