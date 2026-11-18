"""Estado explícito de uma busca UFES; configuração e estado não se confundem."""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from timetable.problems.ufes.constraints.hard_preprocess import HardCache
from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.alns.mecanismos import Orcamento
from timetable.solver.alns.selecao import SelecaoReativa
from timetable.utils.operator_metrics import OperatorMetricsCollector

from .catalogo import _OperatorState
from .features import DestroyLimitDecrescente, PenalidadeInviabAdaptativa, Reheater
from .parametros import ParametrosALNS
from .resultado import TrajetoriaALNS


class ContextoALNS(Protocol):
    """Visão do contexto do problema necessária à busca (sem dependência do runner)."""

    @property
    def problema(self) -> Problema:
        """Instância UFES cujas regras delimitam os movimentos da busca."""
        ...

    @property
    def aulas(self) -> Sequence[Aula]:
        """Aulas expandidas que devem ser alocadas exatamente uma vez."""
        ...

    @property
    def doms(self) -> dict[str, list[Timeslot]]:
        """Opções estáticas de período e recurso por identificador de aula."""
        ...

    @property
    def avaliador(self) -> Avaliador:
        """Avaliador canônico das restrições e da função objetivo UFES."""
        ...

    @property
    def cache(self) -> HardCache:
        """Índices pré-calculados para conferir as restrições duras."""
        ...


@dataclass
class EstadoBusca:
    """Separa a avaliação corrente da melhor grade preservada e conta a estagnação."""
    avaliacao: ResultadoAvaliacao
    pontuacao: float
    best_global: ResultadoAvaliacao
    best_chave: tuple[bool, int, float]
    best_sol: Solucao
    sem_melhoria: int = 0


@dataclass
class PortfolioALNS:
    """Reúne operadores ativos, seus contadores e os dois seletores independentes."""
    destroy: list[_OperatorState]
    repair: list[_OperatorState]
    mapa_destroy: dict[str, _OperatorState]
    mapa_repair: dict[str, _OperatorState]
    seletor_destroy: SelecaoReativa
    seletor_repair: SelecaoReativa


@dataclass
class ControleExecucao:
    """Guarda o orçamento, a temperatura corrente e os mecanismos opcionais da busca."""
    orcamento: Orcamento
    temperatura: float
    temperatura_minima: float
    taxa_resfriamento: float
    cronograma_efetivo: dict[str, Any]
    destroy_limit: DestroyLimitDecrescente | None
    penalidade: PenalidadeInviabAdaptativa | None
    reheater: Reheater | None
    repair_p_max_noise: float
    destroy_limit_offset: int = 0


@dataclass
class AcompanhamentoALNS:
    """Acumula eventos, contadores e trajetória sem orientar as decisões dos operadores."""
    avaliacao_inicial: ResultadoAvaliacao
    historico_fo: list[dict[str, Any]]
    trajetoria: TrajetoriaALNS = field(default_factory=TrajetoriaALNS)
    eventos_reheat: list[dict[str, Any]] = field(default_factory=list)
    melhorias_best_global: int = 0
    melhorias_corrente: int = 0
    movimentos_aceitos: int = 0
    iteracoes_executadas: int = 0
    n_inviaveis_geradas: int = 0
    n_inviaveis_aceitas: int = 0
    interrompido: bool = False


@dataclass
class BuscaPreparada:
    """Agrupa índices, estado e controles necessários para executar o laço ALNS."""
    aula_por_id: dict[str, Aula]
    conflitos_por_par: dict[tuple[str, str], int]
    total_aulas: int
    portfolio: PortfolioALNS
    estado: EstadoBusca
    controle: ControleExecucao
    acompanhamento: AcompanhamentoALNS


@dataclass
class CandidataALNS:
    """Registra a grade proposta e os operadores, alterações e tempos que a produziram."""
    solucao: Solucao
    destroy: _OperatorState
    repair: _OperatorState
    k: int
    removidas: list[str]
    inseridas: list[str]
    total_a_reinserir: int
    duracao_destroy: float
    duracao_repair: float


@dataclass(frozen=True)
class AvaliacaoPasso:
    """Resume a pontuação, a penalidade e a decisão de aceitação de uma candidata."""
    pontuacao: float
    penalidade: float
    aceito: bool
    melhorou_global: bool


@dataclass(frozen=True)
class ExecucaoALNS:
    """Dependências da execução reunidas com seu estado de busca, sem estado global."""

    solucao: Solucao
    contexto: ContextoALNS
    parametros: ParametrosALNS
    rng: random.Random
    busca: BuscaPreparada
    progresso: Callable[[dict[str, Any]], None] | None
    operator_metrics: OperatorMetricsCollector | None


def pontuacao_aceitacao(
    avaliacao: ResultadoAvaliacao,
    sol: Solucao,
    total_aulas: int,
    penalidade_nao_alocada: float,
) -> float:
    """Soma FO e penalidade por faltantes; outras violações duras recebem uma salvaguarda alta."""
    nao_alocadas = max(0, total_aulas - sol.total_alocadas())
    pontuacao = float(avaliacao.objetivo + penalidade_nao_alocada * nao_alocadas)
    if any(not v.startswith("RF1: Aula não alocada:") for v in avaliacao.violacoes_hard):
        return max(1e12, abs(pontuacao) + 1e12)
    return pontuacao
