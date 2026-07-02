"""
timetable.solver.alns_kiefer.estado
===================================

Dataclasses que representam o estado adaptativo do ALNS de Kiefer et al.
(2017): pesos, scores, tempos médios, contadores de uso por segmento,
temperatura e penalidade de inviabilidade.

A separação em dataclasses isoladas facilita rastreabilidade
experimental (instrumentação para a Tabela 10 do artigo) e
reprodutibilidade (todo o estado adaptativo pode ser serializado).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class OperadorState:
    """Estado adaptativo de um único operador (destroy ou repair)."""

    nome: str
    tipo: str  # "destroy" ou "repair"
    # Grupo do operador no esquema de Kiefer (Seção 4.4 / Tabela 7):
    #   - destroy           -> "destroy"
    #   - repair 2-stage    -> "2stage"
    #   - repair greedy     -> "greedy"
    #   - repair regret     -> "regret"
    # Para destroy operators o grupo coincide com o tipo; para repair
    # operators ele subdivide o grupo de heuristicas. Preenchido pelo
    # ``algoritmo.alns_kiefer_search`` via mapeamento de ``parametros``.
    grupo: str = ""
    # Peso atual (entra na roleta)
    peso: float = 1.0
    # Score acumulado dentro do segmento corrente (pi_j)
    score_segmento: float = 0.0
    # Numero de chamadas dentro do segmento corrente (phi_j)
    chamadas_segmento: int = 0
    # Tempo total dentro do segmento corrente (tau_j)
    tempo_segmento: float = 0.0
    # Tempo medio computacional do operador (t_j) - usado na normalizacao
    tempo_medio: float = 0.0
    # Estatisticas globais (para relatorio)
    total_chamadas: int = 0
    total_aceitos: int = 0
    total_melhorias_globais: int = 0
    total_melhorias_correntes: int = 0
    # Solucoes inviaveis (com aulas nao alocadas) geradas apos a aplicacao
    # deste operador. Conta-se na perspectiva do operador de **reparo**
    # - destroy operators sempre sao chamados antes do reparo, portanto a
    # inviabilidade resultante e atribuida ao repair operator usado. Para
    # destroy operators este campo permanece em zero.
    total_inviaveis_geradas: int = 0
    # Pesos por iteracao (trajetoria para graficos/depuracao)
    historico_pesos: List[float] = field(default_factory=list)

    def reiniciar_segmento(self) -> None:
        """Limpa contadores do segmento ao final do mesmo."""
        self.score_segmento = 0.0
        self.chamadas_segmento = 0
        self.tempo_segmento = 0.0


@dataclass
class EstadoSA:
    """
    Estado do Simulated Annealing usado no ALNS (Secao 3.1.2).

    Convencao do artigo:
        - Temperatura inicial T_0 definida implicitamente para que uma
          solucao psi% pior seja aceita com probabilidade 50 % no inicio.
          T_0 = -psi * f(s_0) / ln(0.5)
        - Cooling rate rho_i recalculado a cada iteracao:
            rho_i = (T_end / T_i)^(1/mu_i)
          onde mu_i e o numero esperado de iteracoes restantes.
        - T_{i+1} = T_i * rho_i.
    """

    temperatura_atual: float = 0.0
    temperatura_inicial: float = 0.0
    temperatura_alvo: float = 0.02
    # Numero esperado total de iteracoes antes do termino (nu do artigo)
    iters_esperadas_total: int = 0
    # Iteracoes sem novo best global (gatilho de reheat)
    iters_sem_melhora_global: int = 0


@dataclass
class EstadoInviabilidade:
    """
    Estado da penalidade adaptativa para solucoes inviaveis (Secao 3.1.5).

    Atualizacao (Gendreau et al. 1994):
        - Se solucao viavel e aceita: p = max(1, p_old / alpha)
        - Se solucao inviavel e aceita: p = min(p_old * alpha, p_max)
    """

    penalidade_atual: float = 1.0
    p_avg: float = 1.0  # penalidade media por aula na solucao inicial
    p_max: float = 1.0
    alpha: float = 1.001


@dataclass
class EstadoDestroyLimit:
    """
    Estado do limite de destruicao decrescente (Secao 3.1.3).
    """

    n_max_inicial: int = 0
    n_max_corrente: int = 0
    delta: int = 3
    # Cache do expoente para evitar recomputar
    _expoente: float = 0.0


@dataclass
class EstatisticasIteracao:
    """Estatisticas de uma iteracao - usadas para logs e Tabela 10."""

    iteracao: int
    n_removidas: int
    n_inseridas: int
    operador_destroy: str
    operador_repair: str
    objetivo_antes: float
    objetivo_depois: float
    aceito: bool
    melhorou_global: bool
    melhorou_corrente: bool
    motivo_aceitacao: str
    temperatura: float
    penalidade_inviavel: float
    duracao_destroy_s: float
    duracao_repair_s: float
    n_inviaveis_aceitas: int = 0


@dataclass
class TrajetoriaBusca:
    """
    Trajetoria da busca para graficos e auditoria experimental.
    """

    iteracoes: List[int] = field(default_factory=list)
    objetivos_correntes: List[float] = field(default_factory=list)
    objetivos_best_global: List[float] = field(default_factory=list)
    temperaturas: List[float] = field(default_factory=list)
    destroy_limit: List[int] = field(default_factory=list)
    penalidades_inviavel: List[float] = field(default_factory=list)
    n_aulas_inviaveis: List[int] = field(default_factory=list)
    pesos_destroy: List[Dict[str, float]] = field(default_factory=list)
    pesos_repair: List[Dict[str, float]] = field(default_factory=list)

    def registrar(
        self,
        *,
        iteracao: int,
        objetivo_corrente: float,
        objetivo_best: float,
        temperatura: float,
        destroy_n: int,
        penalidade: float,
        n_inviaveis: int,
        pesos_destroy: Dict[str, float],
        pesos_repair: Dict[str, float],
    ) -> None:
        self.iteracoes.append(iteracao)
        self.objetivos_correntes.append(objetivo_corrente)
        self.objetivos_best_global.append(objetivo_best)
        self.temperaturas.append(temperatura)
        self.destroy_limit.append(destroy_n)
        self.penalidades_inviavel.append(penalidade)
        self.n_aulas_inviaveis.append(n_inviaveis)
        self.pesos_destroy.append(dict(pesos_destroy))
        self.pesos_repair.append(dict(pesos_repair))
