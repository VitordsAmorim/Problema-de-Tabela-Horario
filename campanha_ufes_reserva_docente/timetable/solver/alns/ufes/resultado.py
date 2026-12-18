"""Tipos de saída do ALNS UFES, independentes da orquestração da busca."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, TypedDict

from timetable.problems.ufes.evaluation.avaliador import ResultadoAvaliacao

EtapaTentativa = Literal["geracao", "avaliacao", "copia_incumbente"]


class AlcancePiso(TypedDict):
    """Primeira temperatura igual ao piso, observada no relógio da busca."""

    iteracao: int
    tempo_s: float
    no_prazo: bool


class TentativaInterrompida(TypedDict):
    """Etapa após a qual o relógio acusou expiração; tempo relativo ao início do orçamento."""

    iteracao: int
    operador_destroy: str
    operador_repair: str
    etapa: EtapaTentativa
    tempo_s: float
    credito_registrado: bool


@dataclass(frozen=True)
class ALNSOperatorStat:
    tipo_operador: str
    nome_operador: str
    vezes_usado: int
    melhorias: int
    aceitos: int
    # Campo histórico R&P, mantido no envelope. Na produção com seleção reativa
    # permanece no valor inicial; use prob_selecao e ultima_atualizacao.
    peso_final: float
    # Soma das reduções de FO nas iterações em que este operador melhorou
    # a solução corrente (ganho acumulado). Default 0.0 para compatibilidade
    # com o ALNS-SBPO, que não preenche este campo.
    ganho_fo_total: float = 0.0
    # ── Seleção reativa (mecanismo padrão) ───────────────────────────────
    # P_i final: probabilidade de o operador ser sorteado ao fim da busca.
    # None quando a seleção reativa não estava ativa.
    prob_selecao: Optional[float] = None
    # Média da pontuação da execução inteira; não alimenta a probabilidade final.
    pontuacao_media_execucao: Optional[float] = None
    ultima_atualizacao: Optional[dict] = None
    n_usos_pendentes: int = 0

    @property
    def fo_media_selecao(self):
        """Compatibilidade de leitura dos exportadores históricos; não vai ao JSON."""
        return self.pontuacao_media_execucao


@dataclass
class TrajetoriaALNS:
    """
    Serie temporal coletada durante o laco do ALNS. Cada lista tem
    o mesmo comprimento (uma entrada por checkpoint).
    """

    iteracoes: List[int] = field(default_factory=list)
    fo_corrente: List[float] = field(default_factory=list)
    fo_best_global: List[float] = field(default_factory=list)
    best_hard_ok: List[bool] = field(default_factory=list)
    n_faltantes_best: List[int] = field(default_factory=list)
    temperatura: List[float] = field(default_factory=list)
    destroy_limit: List[int] = field(default_factory=list)
    penalidade_inviavel: List[float] = field(default_factory=list)
    n_aulas_inviaveis: List[int] = field(default_factory=list)
    aceito: List[bool] = field(default_factory=list)
    operador_destroy: List[str] = field(default_factory=list)
    operador_repair: List[str] = field(default_factory=list)
    n_removidas: List[int] = field(default_factory=list)
    n_inseridas: List[int] = field(default_factory=list)
    # Permite reconstruir todas as janelas sem gerar outro arquivo de histórico.
    pontuacao_candidata: List[float] = field(default_factory=list)


@dataclass
class ResultadoALNS:
    avaliacao_inicial: ResultadoAvaliacao
    avaliacao_final: ResultadoAvaliacao
    avaliacao_best_global: ResultadoAvaliacao
    iteracoes: int
    melhorias_best_global: int
    melhorias_corrente: int
    movimentos_aceitos: int
    estatisticas_operadores: List[ALNSOperatorStat]
    # Trajetoria e eventos das features Kiefer
    trajetoria: "TrajetoriaALNS" = field(default_factory=lambda: TrajetoriaALNS())
    # Inicial, melhorias factíveis e término; tempos observados não são determinísticos.
    historico_fo: List[Dict[str, Any]] = field(default_factory=list, compare=False)
    n_reheats: int = 0
    n_inviaveis_geradas: int = 0
    n_inviaveis_aceitas: int = 0
    eventos_reheat: List[Dict[str, Any]] = field(default_factory=list)
    cronograma_efetivo: Dict[str, Any] = field(default_factory=dict)
    interrompido: bool = False

    @property
    def tentativa_interrompida(self) -> TentativaInterrompida | None:
        return None


@dataclass
class ResultadoALNSTemporal(ResultadoALNS):
    """Telemetria do prazo. O resultado histórico por iterações conserva seu formato."""

    tentativa_interrompida: TentativaInterrompida | None = None
    primeiro_piso: AlcancePiso | None = field(default=None, compare=False)
