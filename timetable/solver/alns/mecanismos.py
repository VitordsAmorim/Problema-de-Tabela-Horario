"""Mecanismos de busca sem regras, soluções ou avaliações específicas de um problema.

O adaptador mantém domínio, movimentos, validação e restauração da solução. A ordem
das chamadas ao RNG, inclusive a aceitação de empates, é parte do contrato UFES.
"""

import math
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from itertools import count
from typing import TypeVar

from timetable.solver.alns.selecao import SelecaoReativa
from timetable.solver.alns.selecao.selecao_uniforme import SelecaoUniforme

S = TypeVar("S")
A = TypeVar("A")


def criar_seletores(destrutivos: Sequence[str], reparos: Sequence[str], *,
                    B: int, delta: float, rng: random.Random, modo: str = "selecao_reativa"
                    ) -> tuple[SelecaoReativa, SelecaoReativa]:
    """Cria seletores separados para destruição e reparo, compartilhando o RNG da busca."""
    classes = {"selecao_reativa": SelecaoReativa, "uniforme": SelecaoUniforme}
    if modo not in classes:
        raise ValueError("Seleção deve ser selecao_reativa ou uniforme")
    classe = classes[modo]
    return (classe(list(destrutivos), B=B, delta=delta, rng=rng),
            classe(list(reparos), B=B, delta=delta, rng=rng))


def chave_incumbente(factivel: bool, faltantes: int, objetivo: float) -> tuple:
    """Ordena soluções por factibilidade, faltantes e FO; a menor tupla é preferível."""
    return not factivel, faltantes, objetivo


def capturar_incumbente(solucao: S, avaliacao: A, chave: tuple,
                        copiar: Callable[[S], S]) -> tuple[A, tuple, S]:
    """Publicação atômica: se a cópia for interrompida, a incumbente anterior persiste."""
    copia = copiar(solucao)
    return avaliacao, chave, copia


def aceitar_candidata(*, consistente: bool, melhorou_global: bool, melhorou_corrente: bool,
                      score_candidata: float, score_atual: float, temperatura: float,
                      temperatura_minima: float, rng: random.Random) -> tuple[bool, str]:
    """Aceita melhorias consistentes e sorteia as demais pela regra de simulated annealing.

    Returns:
        Par (aceita, motivo), sem modificar a solução corrente.
    """
    if not consistente:
        return False, "violacao_hard"
    if melhorou_global or melhorou_corrente:
        return True, "melhora_fo"
    delta = score_candidata - score_atual
    temperatura_base = max(temperatura, temperatura_minima)
    prob_aceite = math.exp(-delta / temperatura_base) if delta > 0.0 else 1.0
    # Mesmo empates consomem um sorteio: mudar isso altera toda a trajetória.
    if rng.random() < prob_aceite:
        return True, "aceito_sa"
    return False, "rejeitado"


def resfriar(temperatura: float, minima: float, taxa: float) -> float:
    """Multiplica a temperatura pela taxa geométrica sem ultrapassar o piso inferior."""
    return max(minima, temperatura * taxa)


@dataclass(frozen=True)
class Orcamento:
    """Centraliza os limites de iterações, tempo e estagnação sem consultar regras do modelo."""
    limite_iteracoes: int | None
    teto_tempo_s: float | None
    limite_sem_melhoria: int | None
    inicio: float
    relogio: Callable[[], float]

    def iteracoes(self) -> Iterable[int]:
        """Produz os índices da busca; uma sequência sem fim exige limite temporal válido."""
        if self.limite_iteracoes is None:
            if (self.teto_tempo_s is None or not math.isfinite(self.teto_tempo_s)
                    or self.teto_tempo_s <= 0):
                raise ValueError('Busca sem limite de iterações exige tempo positivo e finito')
            return count(1)
        return range(1, self.limite_iteracoes + 1)

    def motivo_parada(self, sem_melhoria: int) -> str | None:
        """Informa estagnação ou tempo esgotado; None permite continuar a busca."""
        if self.limite_sem_melhoria is not None and sem_melhoria >= self.limite_sem_melhoria:
            return "estagnacao"
        if self.teto_tempo_s is not None and self.relogio() - self.inicio >= self.teto_tempo_s:
            return "tempo"
        return None


def cooling_rate_iteracao(
    *,
    temperatura_atual: float,
    temperatura_alvo: float,
    iteracao: int,
    iters_total_esperadas: int | None,
    tempo_consumido_s: float,
    tempo_max_s: float | None,
    taxa_resfriamento_fallback: float,
) -> float:
    """
    Calcula a cooling rate ρ_i para a iteração corrente, conforme
    Kiefer (2017, Sec. 3.1.2): esquema baseado em Lewis & Thompson
    (2015).

    .. note::
       **MELHORIA FUTURA: desativada por padrão desde 2026-08-12.**
       Esta função só é chamada quando ``resfriamento_modo="adaptativo"``.
       A versão-base da dissertação usa resfriamento geométrico
       (``T ← max(T_min, γ·T)``), fiel ao pseudocódigo aprovado com a
       orientação. O código abaixo permanece intacto e testado para ser
       ativado na etapa de propostas de melhoria. Ver CHANGELOG.md.

    A fórmula garante que T → T_end exatamente quando o
    orçamento (tempo ou iterações) se esgota:

        μ_i = ν · (1 − t_i / t_end)
        ρ_i = (T_end / T_i)^(1/μ_i)

    Estratégia de fallback (ordem de preferência):
        1. ``tempo_max_s`` definido: usa tempo consumido vs total.
        2. ``iters_total_esperadas`` definido: usa iter atual vs total.
        3. Nenhum dos dois: retorna ``taxa_resfriamento_fallback``
           (cooling geométrico fixo, comportamento legado).

    Returns:
        ρ_i ∈ (0, 1]. Quando T_i já atingiu T_end, retorna 1.0 (sem
        mais resfriamento). Quando μ_i é muito pequeno (busca quase
        terminando), também retorna 1.0 para evitar divisão instável.
    """
    if temperatura_atual <= temperatura_alvo:
        return 1.0

    # Determina a fração de orçamento restante
    if tempo_max_s is not None and tempo_max_s > 0:
        fracao_resta = max(0.0, 1.0 - tempo_consumido_s / tempo_max_s)
        nu = max(1, iters_total_esperadas or iteracao * 2)
    elif iters_total_esperadas and iters_total_esperadas > 0:
        fracao_resta = max(0.0, 1.0 - iteracao / iters_total_esperadas)
        nu = iters_total_esperadas
    else:
        # Sem orçamento definido → cooling geométrico fixo (legado)
        return taxa_resfriamento_fallback

    mu_i = nu * fracao_resta
    if mu_i <= 1.0:
        return 1.0

    razao = temperatura_alvo / temperatura_atual
    if razao <= 0.0 or razao >= 1.0:
        return 1.0
    return razao ** (1.0 / mu_i)


def preparar_cronograma(*, score_atual: float, temperatura_inicial_modo: str,
                         temperatura_inicial: float, fracao_piora_inicial: float,
                         temperatura_minima: float, taxa_resfriamento: float,
                         razao_declinio: float | None, iters: int) -> tuple:
    """Resolve a parametrização térmica legada e registra os valores efetivamente usados.

    Returns:
        Temperatura inicial, piso, taxa e metadados do cronograma derivado.
    """
    modo_norm = (temperatura_inicial_modo or "fixo").lower().strip()
    if modo_norm not in ("fixo", "auto"):
        raise ValueError(
            f"temperatura_inicial_modo deve ser 'fixo' ou 'auto'; recebido: "
            f"{temperatura_inicial_modo!r}"
        )
    if modo_norm == "auto":
        # Usa score_atual (FO + penalidades por não alocadas) como referência
        # de magnitude, mantendo o piso numérico de 1e-9 do controle UFES.
        f0 = max(score_atual, 1e-9)
        t0_base = -fracao_piora_inicial * f0 / math.log(0.5)
    else:
        t0_base = temperatura_inicial

    # Cronograma por orçamento: T_min = rho * T0; beta = rho ** (1 / I).
    if razao_declinio is not None:
        if not (0.0 < float(razao_declinio) < 1.0):
            raise ValueError(
                "razao_declinio deve estar em (0, 1): é ρ = T_final/T₀, uma "
                f"fração da temperatura inicial. Recebido: {razao_declinio!r}"
            )
        if not iters or int(iters) <= 0:
            raise ValueError(
                "razao_declinio exige orçamento em iterações (iters > 0), pois "
                f"β = ρ^(1/iters). Recebido iters={iters!r}"
            )
        # Ordem importa: T_min sai de t0_base ANTES do piso ser aplicado.
        temperatura_minima = float(razao_declinio) * t0_base
        taxa_resfriamento = float(razao_declinio) ** (1.0 / int(iters))

    temperatura = max(t0_base, temperatura_minima)
    temperatura_inicial_efetiva = temperatura  # registrada em cronograma_efetivo

    # O cronograma efetivo vai no resultado: com `razao_declinio` ativa, os
    # valores de `taxa_resfriamento`/`temperatura_minima` da config NÃO
    # descrevem a rodada, e sem isto não há como reconstruir a execução a
    # partir do registro (regra de reprodutibilidade do projeto).
    cronograma_efetivo_local: dict = {
        "derivado": razao_declinio is not None,
        "razao_declinio": (float(razao_declinio) if razao_declinio is not None else None),
        "iters_orcamento": int(iters) if iters else None,
        "temperatura_inicial": float(temperatura_inicial_efetiva),
        "taxa_resfriamento": float(taxa_resfriamento),
        "temperatura_minima": float(temperatura_minima),
    }

    return temperatura, temperatura_minima, taxa_resfriamento, cronograma_efetivo_local


def preparar_cronograma_absoluto(
    *, temperatura_inicial: float, temperatura_minima: float, iters: int,
) -> tuple[float, float, float, dict]:
    """Deriva o resfriamento geométrico dos extremos e do horizonte em iterações.

    No regime por tempo, ``iters`` continua sendo o horizonte térmico fixado no
    protocolo. A temperatura permanece no piso caso a execução ultrapasse-o.
    Não há dependência da pontuação inicial nem consulta ao relógio ou ao RNG.
    """
    if (isinstance(temperatura_inicial, bool) or isinstance(temperatura_minima, bool)
            or not math.isfinite(temperatura_inicial)
            or not math.isfinite(temperatura_minima)
            or not 0 < temperatura_minima < temperatura_inicial):
        raise ValueError("Temperaturas devem ser finitas e satisfazer 0 < Tmin < T0")
    if isinstance(iters, bool) or not isinstance(iters, int) or iters <= 0:
        raise ValueError("Cronograma absoluto exige horizonte inteiro positivo (iters > 0)")
    t0, minima = float(temperatura_inicial), float(temperatura_minima)
    razao = minima / t0
    taxa = razao ** (1.0 / iters)
    if not 0 < taxa < 1:
        raise ValueError("Extremos e horizonte não produzem taxa geométrica representável")
    cronograma = {
        "parametrizacao": "absoluta",
        "resfriamento_modo": "geometrico",
        "derivado": True,
        "razao_declinio": razao,
        "iters_orcamento": iters,
        "horizonte_iteracoes": iters,
        "temperatura_inicial": t0,
        "taxa_resfriamento": taxa,
        "temperatura_minima": minima,
    }
    return t0, minima, taxa, cronograma
