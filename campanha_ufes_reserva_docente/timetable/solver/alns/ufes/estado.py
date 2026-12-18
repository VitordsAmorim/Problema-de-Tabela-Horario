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
from .resultado import AlcancePiso, TentativaInterrompida, TrajetoriaALNS


class ContextoALNS(Protocol):
    """Visão do contexto do problema necessária à busca (sem dependência do runner)."""

    @property
    def problema(self) -> Problema: ...

    @property
    def aulas(self) -> Sequence[Aula]: ...

    @property
    def doms(self) -> dict[str, list[Timeslot]]: ...

    @property
    def avaliador(self) -> Avaliador: ...

    @property
    def cache(self) -> HardCache: ...


@dataclass
class EstadoBusca:
    avaliacao: ResultadoAvaliacao
    pontuacao: float
    best_global: ResultadoAvaliacao
    best_chave: tuple[bool, int, float]
    best_sol: Solucao
    sem_melhoria: int = 0


@dataclass
class PortfolioALNS:
    destroy: list[_OperatorState]
    repair: list[_OperatorState]
    mapa_destroy: dict[str, _OperatorState]
    mapa_repair: dict[str, _OperatorState]
    seletor_destroy: SelecaoReativa
    seletor_repair: SelecaoReativa


def medir_piso(orcamento: Orcamento, iteracao: int) -> AlcancePiso:
    """Data o primeiro alcance na mesma origem monotônica dos eventos de FO."""
    instante = orcamento.relogio()
    return {"iteracao": iteracao, "tempo_s": instante - orcamento.inicio,
            "no_prazo": not orcamento.expirou(instante)}


@dataclass
class ControleExecucao:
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
    primeiro_piso: AlcancePiso | None = None

    def atualizar_temperatura(self, temperatura: float, iteracao: int) -> None:
        self.temperatura = temperatura
        if (self.primeiro_piso is None and temperatura == self.temperatura_minima
                and self.orcamento.limite_iteracoes is None):
            self.primeiro_piso = medir_piso(self.orcamento, iteracao)


@dataclass
class AcompanhamentoALNS:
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
    tentativa_interrompida: TentativaInterrompida | None = None


@dataclass
class BuscaPreparada:
    aula_por_id: dict[str, Aula]
    conflitos_por_par: dict[tuple[str, str], int]
    total_aulas: int
    portfolio: PortfolioALNS
    estado: EstadoBusca
    controle: ControleExecucao
    acompanhamento: AcompanhamentoALNS


@dataclass
class CandidataALNS:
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
    # Uso esta conta para decidir se aceito um passo da busca. Se faltarem duas aulas,
    # acrescento duas vezes a penalidade atual; numa grade factível, sobra a própria FO.
    nao_alocadas = max(0, total_aulas - sol.total_alocadas())
    pontuacao = float(avaliacao.objetivo + penalidade_nao_alocada * nao_alocadas)
    if any(not v.startswith("RF1: Aula não alocada:") for v in avaliacao.violacoes_hard):
        # Atribuo um valor alto para registrar uma violação de outra regra obrigatória.
        # Em _avaliar_e_aceitar também verifico a consistência antes de aceitar a grade.
        return max(1e12, abs(pontuacao) + 1e12)
    return pontuacao
