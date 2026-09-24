"""Configuração imutável do ALNS UFES e adaptação dos registros planos.

Os defaults preservam a antiga chamada direta de alns_search. A execução de produção
usa de_mapeamento(PARAMETROS_ALNS), cujos valores continuam definidos em config.py.
Nomes e valores dos TOMLs, do irace e dos registros científicos são preservados.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from typing import Any, Optional, Sequence, get_type_hints


@dataclass(frozen=True)
class ParametrosOrcamento:
    iters: int = 200
    max_iters_sem_melhoria: Optional[int] = None
    tempo_max_s: Optional[float] = None


@dataclass(frozen=True)
class ParametrosDestruicao:
    fracao_destroy: float = 0.18
    minimo_destroy: int = 3
    destroy_ops_ativos: Optional[Sequence[str]] = None
    worst_sample_size: int = 12
    destroy_limit_decrescente: bool = False
    destroy_pct_inicial: Optional[float] = None
    destroy_delta: int = 3
    destroy_kappa: float = 5.0
    destroy_beta: float = 1.0

    def __post_init__(self) -> None:
        # Uma lista recebida do TOML não pode alterar uma configuração já criada.
        if self.destroy_ops_ativos is not None:
            object.__setattr__(self, "destroy_ops_ativos", tuple(self.destroy_ops_ativos))


@dataclass(frozen=True)
class ParametrosReparo:
    repair_ops_ativos: Optional[Sequence[str]] = None
    repair_k_regret: int = 5
    repair_noise_insercao: float = 0.04
    repair_p_max_noise: Optional[float] = None
    repair_noise_prioridade: int = 0
    checar_regras_de_dominio: bool = True

    def __post_init__(self) -> None:
        # Uma lista recebida do TOML não pode alterar uma configuração já criada.
        if self.repair_ops_ativos is not None:
            object.__setattr__(self, "repair_ops_ativos", tuple(self.repair_ops_ativos))


@dataclass(frozen=True)
class ParametrosSelecao:
    selecao_operador: str = "selecao_reativa"
    selecao_reativa_b: int = 100
    selecao_reativa_delta: float = 2.0


@dataclass(frozen=True)
class ParametrosTemperatura:
    temperatura_inicial: float = 5.0
    temperatura_inicial_modo: str = "fixo"
    fracao_piora_inicial: float = 0.05
    taxa_resfriamento: float = 0.97
    temperatura_minima: float = 0.05
    razao_declinio: Optional[float] = None
    resfriamento_modo: str = "geometrico"


@dataclass(frozen=True)
class ParametrosPenalidade:
    penalidade_nao_alocada: float = 1000.0
    penalidade_adaptativa: bool = False
    penalidade_alpha: float = 1.001
    penalidade_p_max: Optional[float] = None


@dataclass(frozen=True)
class ParametrosReaquecimento:
    reheat_ativo: bool = False
    reheat_iters: int = 5000
    reheat_psi: float = 0.04


@dataclass(frozen=True)
class ParametrosAvaliacao:
    debug: bool = False
    debug_intervalo: int = 10
    avaliacao_incremental: bool = True


@dataclass(frozen=True)
class ParametrosHistoricos:
    """Campos históricos de R&P: registrados, sem efeito na seleção reativa."""

    reaction_factor: float = 0.2
    reward_best: float = 8.0
    reward_improve: float = 4.0
    reward_accept: float = 1.5
    reward_reject: float = 0.5
    peso_minimo: float = 0.2
    tamanho_segmento: int = 0
    normalizar_pesos_por_tempo: bool = False
    operador_referencia_tempo: str = "best_insertion_repair"
    usar_scores_kiefer: bool = False
    sigma1: float = 30.0
    sigma2: float = 15.0
    sigma3: float = 18.0


@dataclass(frozen=True)
class ParametrosALNS:
    """Parâmetros agrupados por responsabilidade; não contém estado da execução."""

    orcamento: ParametrosOrcamento = field(default_factory=ParametrosOrcamento)
    destruicao: ParametrosDestruicao = field(default_factory=ParametrosDestruicao)
    reparo: ParametrosReparo = field(default_factory=ParametrosReparo)
    selecao: ParametrosSelecao = field(default_factory=ParametrosSelecao)
    temperatura: ParametrosTemperatura = field(default_factory=ParametrosTemperatura)
    penalidade: ParametrosPenalidade = field(default_factory=ParametrosPenalidade)
    reaquecimento: ParametrosReaquecimento = field(default_factory=ParametrosReaquecimento)
    avaliacao: ParametrosAvaliacao = field(default_factory=ParametrosAvaliacao)
    compatibilidade: ParametrosHistoricos = field(default_factory=ParametrosHistoricos)

    @classmethod
    def nomes(cls) -> frozenset[str]:
        tipos = get_type_hints(cls)
        return frozenset(campo.name for grupo in fields(cls) for campo in fields(tipos[grupo.name]))

    @classmethod
    def de_mapeamento(cls, valores: Mapping[str, Any]) -> ParametrosALNS:
        desconhecidos = set(valores) - cls.nomes()
        if desconhecidos:
            raise ValueError(f"Parâmetros desconhecidos: {sorted(desconhecidos)}")
        grupos = {}
        tipos = get_type_hints(cls)
        for grupo in fields(cls):
            tipo = tipos[grupo.name]
            grupos[grupo.name] = tipo(
                **{
                    campo.name: valores[campo.name]
                    for campo in fields(tipo)
                    if campo.name in valores
                }
            )
        return cls(**grupos)

    def para_mapeamento(self) -> dict[str, Any]:
        valores = {nome: valor for grupo in asdict(self).values() for nome, valor in grupo.items()}
        for nome in ("destroy_ops_ativos", "repair_ops_ativos"):
            if valores[nome] is not None:
                valores[nome] = list(valores[nome])
        return valores
