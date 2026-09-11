"""
timetable.solver.alns
=====================

Implementação do ALNS (Adaptive Large Neighborhood Search) para timetabling.

Visão geral
-----------
O ALNS é uma metaheurística baseada em Busca em Vizinhança Grande Adaptativa.
A cada iteração, aplica um par de operadores (destroy + repair) para gerar uma
solução candidata e decide se a aceita usando um critério de Simulated Annealing.

Os pesos dos operadores são atualizados ao longo da busca com base no desempenho
de cada par, tornando o algoritmo adaptativo: operadores que produzem bons
resultados recebem mais peso e são escolhidos com mais frequência.

Fluxo de cada iteração
-----------------------
    1. **Seleção por roleta ponderada**: sorteia um operador destroy e um repair
       com probabilidade proporcional aos seus pesos atuais.
    2. **Destroy**: remove um subconjunto de aulas da solução corrente (em uma
       cópia). O tamanho do subconjunto é proporcional a ``fracao_destroy``.
    3. **Repair**: tenta reinserir as aulas removidas (e eventuais aulas já não
       alocadas) na solução destruída.
    4. **Critério de aceitação** (Simulated Annealing):
       - Aceita sempre se a solução candidata melhorar o score corrente.
       - Aceita com probabilidade ``exp(-Δ / T)`` se piorar, onde T decresce
         geometricamente a cada iteração (resfriamento).
    5. **Atualização de pesos**: recompensa/penaliza os operadores usados com
       base no resultado (melhorou best global, melhorou corrente, aceito, rejeitado).

Operadores de Destroy
---------------------
    - **random_destroy**: remove aulas aleatoriamente (exploração uniforme).
    - **worst_destroy**: remove aulas com maior impacto negativo na FO atual
      (intensificação: desfaz más alocações). Avalia uma amostra para limitar custo.
    - **unassigned_focused_destroy**: identifica aulas bloqueadoras de aulas não
      alocadas e as remove, abrindo espaço para que aulas fora da solução entrem.
      Útil quando há aulas que nunca conseguiram ser alocadas no construtivo.

Operadores de Repair
--------------------
    - **greedy_repair**: reinsere aulas por MRV, pegando o primeiro candidato
      viável (determinístico, rápido).
    - **best_insertion_repair**: reinsere escolhendo a posição de menor impacto
      na FO (mais custoso, mas semanticamente melhor).

Critério de aceitação (Simulated Annealing)
-------------------------------------------
O score de aceitação penaliza aulas não alocadas com ``penalidade_nao_alocada``,
garantindo que soluções com mais aulas fora da grade sejam penalizadas mesmo que
a FO soft seja melhor. Isso incentiva o ALNS a manter e recuperar completude.

Adaptatividade (atualização de pesos)
--------------------------------------
Após cada iteração, os pesos dos operadores usados são ajustados:
    - recompensa alta   → operador gerou best global
    - recompensa média  → operador melhorou o corrente
    - recompensa baixa  → operador foi aceito (sem melhoria)
    - penalidade        → operador foi rejeitado
A atualização é via média ponderada: peso_novo = (1-α)×peso_atual + α×recompensa,
onde α é o ``reaction_factor``. Isso suaviza oscilações e mantém os pesos estáveis.

Relação com a FO e com as restrições hard
-----------------------------------------
O ALNS respeita todas as restrições hard durante o repair (via ``violacoes_hard``).
A FO minimizada é a mesma soma ponderada de penalidades soft do restante do projeto.
O best global é restaurado ao final da busca (como na Busca Tabu).
"""

from __future__ import annotations

import logging

import copy
import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from timetable.constraints.hard_checks import violacoes_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import Timeslot
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.models.problema import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.candidatos import candidatos_ordenados
from timetable.utils.operator_metrics import OperatorMetricsCollector

logger = logging.getLogger(__name__)


# Identificadores de variante para rastreamento de métricas
DESTROY_VARIANTE = "destroy"
REPAIR_VARIANTE = "repair"


@dataclass(frozen=True)
class ALNSOperatorStat:
    tipo_operador: str
    nome_operador: str
    vezes_usado: int
    melhorias: int
    aceitos: int
    # Peso do esquema Ropke & Pisinger. SÓ é significativo quando
    # `selecao_operador="roleta_pesos"`: é o peso que alimenta a roleta.
    # Com a seleção reativa (padrão), a maquinaria de pesos não roda e este
    # campo fica no valor inicial; use `prob_selecao` / `fo_media_selecao`.
    peso_final: float
    # Soma das reduções de FO nas iterações em que este operador melhorou
    # a solução corrente (ganho acumulado). Default 0.0 para compatibilidade
    # com o ALNS-SBPO, que não preenche este campo.
    ganho_fo_total: float = 0.0
    # ── Seleção reativa (mecanismo padrão) ───────────────────────────────
    # P_i final: probabilidade de o operador ser sorteado ao fim da busca.
    # None quando a seleção reativa não estava ativa.
    prob_selecao: Optional[float] = None
    # M_i acumulado: FO média das candidatas produzidas com este operador.
    # MENOR = MELHOR (minimização). É a entrada da Eq. 1, q_i=(1/M_i)^δ.
    # None quando a seleção reativa não estava ativa ou o operador não foi usado.
    fo_media_selecao: Optional[float] = None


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
    n_reheats: int = 0
    n_inviaveis_geradas: int = 0
    n_inviaveis_aceitas: int = 0
    eventos_reheat: List[Dict[str, Any]] = field(default_factory=list)
    # Cronograma de resfriamento EFETIVAMENTE usado na execucao (decisao D9,
    # 2026-09-02). Quando `razao_declinio` esta ativa, `taxa_resfriamento` e
    # `temperatura_minima` sao DERIVADOS em tempo de execucao a partir da FO
    # inicial e do orcamento, logo os valores da config nao descrevem a rodada.
    # Chaves: razao_declinio, temperatura_inicial, taxa_resfriamento,
    # temperatura_minima, iters_orcamento, derivado (bool).
    cronograma_efetivo: Dict[str, Any] = field(default_factory=dict)
    interrompido: bool = False


@dataclass
class _OperatorState:
    tipo_operador: str
    nome_operador: str
    descricao_curta: str
    peso: float = 1.0
    vezes_usado: int = 0
    melhorias: int = 0
    aceitos: int = 0
    ganho_fo: float = 0.0


# ----------------------------------------------------------------------
# Registro de operadores destroy.
# A definicao das funcoes esta em ``alns_destroy_ops.py`` (modulo unico
# que centraliza os operadores de destruição: 16 ativos). Aqui apenas registramos os
# ``_OperatorState`` para o esquema adaptativo de pesos.
# ----------------------------------------------------------------------
from timetable.solver.alns_destroy_ops import (
    DESTROY_OPS_DISPONIVEIS as _ALNS_DESTROY_OPS,
    DESCRICOES_DESTROY as _ALNS_DESCRICOES_DESTROY,
    aplicar_destroy as _aplicar_destroy_ext,
    _precomputar_conflitos_entre_cursos as _alns_precomputar_conflitos_entre_cursos,
)

DESTROY_OPERATOR_STATES: Sequence[_OperatorState] = tuple(
    _OperatorState(
        tipo_operador="destroy",
        nome_operador=nome,
        descricao_curta=_ALNS_DESCRICOES_DESTROY.get(nome, nome),
    )
    for nome in _ALNS_DESTROY_OPS
)

REPAIR_OPERATOR_STATES: Sequence[_OperatorState] = (
    _OperatorState(
        tipo_operador="repair",
        nome_operador="greedy_repair",
        descricao_curta="Reinsere aulas com heuristica gulosa deterministica.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="best_insertion_repair",
        descricao_curta="Escolhe insercoes pelo menor impacto imediato na FO.",
    ),
    # ------------------------------------------------------------------
    # Adicionados de Kiefer et al. (2017): Algoritmos 4 e 5.
    # ------------------------------------------------------------------
    _OperatorState(
        tipo_operador="repair",
        nome_operador="regret_repair",
        descricao_curta="5-regret: prioriza aulas com pior custo de oportunidade.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="greedy_noise_repair",
        descricao_curta="Greedy com ruido uniforme no custo de insercao.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="regret_noise_repair",
        descricao_curta="5-regret com ruido uniforme no custo de insercao.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="2stage_best_repair",
        descricao_curta="2-stage: prioridade SD/LD/random + atribuicao melhor primeiro.",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="2stage_best_noise_repair",
        descricao_curta="2-stage best com ruido na prioridade (nu) e no custo (mu).",
    ),
    # ------------------------------------------------------------------
    # Reparos soft-especificos (timetable/solver/reparos/): reinserem na
    # posicao viavel de menor custo de UMA soft (desempate pela FO).
    # ------------------------------------------------------------------
    _OperatorState(
        tipo_operador="repair",
        nome_operador="sobrecarga_professor_repair",
        descricao_curta="Reinsere minimizando a soft sobrecarga_professor (dupla jornada, noturno->matutino).",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="compactacao_curriculo_repair",
        descricao_curta="Reinsere minimizando a soft compactacao_curriculo (aulas isoladas no dia do curriculo).",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="janelas_professor_repair",
        descricao_curta="Reinsere minimizando a soft janelas_professor (aula isolada do professor no dia, v3).",
    ),
    _OperatorState(
        tipo_operador="repair",
        nome_operador="optativas_turno_repair",
        descricao_curta="Reinsere minimizando a soft optativas_turno (optativa fora do turno do curriculo).",
    ),
)


def _clonar_operadores(definicoes: Sequence[_OperatorState]) -> List[_OperatorState]:
    return [
        _OperatorState(
            tipo_operador=op.tipo_operador,
            nome_operador=op.nome_operador,
            descricao_curta=op.descricao_curta,
        )
        for op in definicoes
    ]


def _registrar_operadores_no_collector(
    operator_metrics: Optional[OperatorMetricsCollector],
    operadores: Sequence[_OperatorState],
) -> None:
    if operator_metrics is None:
        return

    for operador in operadores:
        variante = DESTROY_VARIANTE if operador.tipo_operador == "destroy" else REPAIR_VARIANTE
        operator_metrics.registrar_operador(
            operador.nome_operador,
            variante,
            operador.descricao_curta,
        )


def _hash_solucao(sol: Solucao, horarios_por_dia: int) -> int:
    """
    Hash determinístico e leve da solução, usado para detectar soluções
    "inéditas" no esquema adaptativo (σ2/σ3 só são atribuídos quando a
    solução é nova, Sec. 3.1.1 do artigo de Kiefer).

    A representação canônica é uma tupla ordenada de
    ``(id_aula, slot_global, recurso, professor)``, garantindo igualdade
    estrutural independente da ordem de inserção das aulas no dicionário.

    Custo:
        O(n log n) na primeira chamada; o ``hash`` final é O(1) para
        comparações em ``set``.
    """
    chaves = sorted(
        (
            id_aula,
            al.periodo.id_global(horarios_por_dia),
            al.recurso.codigo,
            al.professor,
        )
        for id_aula, al in sol.alocacoes.items()
    )
    return hash(tuple(chaves))


def _cooling_rate_iteracao(
    *,
    temperatura_atual: float,
    temperatura_alvo: float,
    iteracao: int,
    iters_total_esperadas: Optional[int],
    tempo_consumido_s: float,
    tempo_max_s: Optional[float],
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


def _escolher_por_roleta(
    rng: random.Random, operadores: Sequence[_OperatorState]
) -> _OperatorState:
    total = sum(max(operador.peso, 0.0) for operador in operadores)
    if total <= 0.0:
        return rng.choice(list(operadores))

    alvo = rng.random() * total
    acumulado = 0.0
    for operador in operadores:
        acumulado += max(operador.peso, 0.0)
        if acumulado >= alvo:
            return operador
    return operadores[-1]


def _selecionar_operador(
    rng: random.Random,
    operadores: Sequence[_OperatorState],
    modo: str = "roleta_pesos",
) -> _OperatorState:
    """
    Escolhe um operador nos modos de COMPARAÇÃO (hoje adiados, ver
    docs/comparacao_modos_selecao.md). O modo padrão do projeto,
    "selecao_reativa", NÃO passa por aqui: é resolvido em `alns_search` pelas
    instâncias de `SelecaoReativa`.

      - "roleta_pesos": roleta proporcional ao peso adaptativo (Ropke & Pisinger, 2006).
      - "uniforme"  : todos os operadores com a MESMA probabilidade (rng.choice).

    Em ambos os modos os pesos continuam sendo atualizados; muda apenas o
    critério de ESCOLHA, permitindo comparar os dois esquemas com a mesma
    mecânica de destroy/repair.
    """
    if str(modo).lower().strip() == "uniforme":
        return rng.choice(list(operadores))
    return _escolher_por_roleta(rng, operadores)


def _atualizar_peso(
    operador: _OperatorState,
    *,
    recompensa: float,
    reaction_factor: float,
    peso_minimo: float,
) -> None:
    operador.peso = max(
        peso_minimo,
        (1.0 - reaction_factor) * operador.peso + reaction_factor * recompensa,
    )


def _ids_nao_alocados(aulas: Sequence[Aula], sol: Solucao) -> List[str]:
    return [aula.id_aula for aula in aulas if not sol.esta_alocada(aula.id_aula)]


def _pontuacao_aceitacao(
    *,
    avaliacao: ResultadoAvaliacao,
    sol: Solucao,
    total_aulas: int,
    penalidade_nao_alocada: float,
) -> float:
    nao_alocadas = max(0, total_aulas - sol.total_alocadas())
    score = float(avaliacao.objetivo + penalidade_nao_alocada * nao_alocadas)
    if any(not v.startswith("RF1: Aula não alocada:") for v in avaliacao.violacoes_hard):
        return max(1e12, abs(score) + 1e12)
    return score


def _listar_candidatos_viaveis(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    doms: Dict[str, List[Timeslot]],
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[Tuple[Timeslot, str]]:
    candidatos_viaveis: List[Tuple[Timeslot, str]] = []

    for op, professor in candidatos_ordenados(problema, aula, doms.get(aula.id_aula, [])):
        erros = violacoes_hard(
            sol=sol,
            problema=problema,
            aula=aula,
            periodo=op.periodo,
            recurso=op.recurso,
            professor=professor,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not erros:
            candidatos_viaveis.append((op, professor))

    return candidatos_viaveis


def _ordenar_aulas_para_reparo(
    ids_aulas: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
) -> List[Aula]:
    ids_unicos = sorted(set(ids_aulas))
    aulas = [aula_por_id[id_aula] for id_aula in ids_unicos if id_aula in aula_por_id]
    return sorted(
        aulas,
        key=lambda aula: (
            len(doms.get(aula.id_aula, [])),
            -len(aula.curriculos),
            -aula.alunos,
            aula.id_aula,
        ),
    )


def _repair_greedy(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[str]:
    inseridas: List[str] = []

    for aula in _ordenar_aulas_para_reparo(ids_aulas_a_reinserir, aula_por_id, doms):
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        op, professor = candidatos[0]
        alocar(sol, problema, aula, op.periodo, op.recurso, professor)
        inseridas.append(aula.id_aula)

    return inseridas


def _repair_best_insertion(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[str]:
    inseridas: List[str] = []

    for aula in _ordenar_aulas_para_reparo(ids_aulas_a_reinserir, aula_por_id, doms):
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        melhor_op: Optional[Timeslot] = None
        melhor_professor: Optional[str] = None
        melhor_objetivo = float("inf")

        for op, professor in candidatos:
            objetivo_candidato = _custo_insercao_alns(
                sol=sol, problema=problema, aula=aula, op=op, professor=professor,
                avaliador=avaliador, objetivo_base=0.0,
            )

            chave = (op.periodo.horario, op.periodo.dia, op.recurso.codigo, professor)
            chave_melhor = (
                (
                    melhor_op.periodo.horario,
                    melhor_op.periodo.dia,
                    melhor_op.recurso.codigo,
                    melhor_professor,
                )
                if melhor_op is not None and melhor_professor is not None
                else None
            )

            if objetivo_candidato < melhor_objetivo or (
                math.isclose(objetivo_candidato, melhor_objetivo)
                and (chave_melhor is None or chave < chave_melhor)
            ):
                melhor_objetivo = objetivo_candidato
                melhor_op = op
                melhor_professor = professor

        if melhor_op is None or melhor_professor is None:
            continue

        alocar(sol, problema, aula, melhor_op.periodo, melhor_op.recurso, melhor_professor)
        inseridas.append(aula.id_aula)

    return inseridas


# =====================================================================
# Operadores de reparo adicionados de Kiefer et al. (2017)
# =====================================================================


def _custo_insercao_alns(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    op: Timeslot,
    professor: str,
    avaliador: Avaliador,
    objetivo_base: float,
) -> float:
    """Delta da FO ao inserir (aula, op, professor), desfaz após medir."""
    incremental = getattr(avaliador, "insercao_incremental", None)
    if incremental is not None:
        return incremental.objetivo_insercao(
            sol, aula, op.periodo, op.recurso, professor
        ) - objetivo_base
    alocar(sol, problema, aula, op.periodo, op.recurso, professor)
    try:
        novo = avaliador.avaliar(sol).objetivo
    finally:
        desalocar(sol, problema, aula)
    return novo - objetivo_base


def _repair_greedy_noise(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
    rng: random.Random,
    mu_noise: float,
    p_max_noise: float,
) -> List[str]:
    """
    Greedy com ruido, para cada aula a reinserir, escolhe a posicao que
    minimiza custo_real + ruido_uniforme(-mu*p_max, +mu*p_max).
    """
    inseridas: List[str] = []
    for aula in _ordenar_aulas_para_reparo(ids_aulas_a_reinserir, aula_por_id, doms):
        if sol.esta_alocada(aula.id_aula):
            continue
        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        base = avaliador.avaliar(sol).objetivo
        melhor_op: Optional[Timeslot] = None
        melhor_prof: Optional[str] = None
        melhor_custo = float("inf")
        amplitude = max(mu_noise * p_max_noise, 0.0)

        for op, prof in candidatos:
            custo = _custo_insercao_alns(
                sol=sol,
                problema=problema,
                aula=aula,
                op=op,
                professor=prof,
                avaliador=avaliador,
                objetivo_base=base,
            )
            if amplitude > 0:
                custo += rng.uniform(-amplitude, +amplitude)
            if custo < melhor_custo:
                melhor_custo = custo
                melhor_op, melhor_prof = op, prof

        if melhor_op is None or melhor_prof is None:
            continue
        alocar(sol, problema, aula, melhor_op.periodo, melhor_op.recurso, melhor_prof)
        inseridas.append(aula.id_aula)

    return inseridas


def _repair_regret(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
    k_regret: int = 5,
    rng: Optional[random.Random] = None,
    mu_noise: float = 0.0,
    p_max_noise: float = 1.0,
) -> List[str]:
    """
    k-regret repair (k=5 no artigo). A cada passo, escolhe a aula que
    tem o maior "custo de oportunidade" se nao for inserida agora.

    regret(a) = sum_{i=2..k} (custo_i - custo_1)

    Aulas com regret alto sao colocadas primeiro (perderiam mais ao adiar).
    """
    rng = rng or random.Random()
    a_reinserir: Dict[str, Aula] = {
        id_a: aula_por_id[id_a]
        for id_a in ids_aulas_a_reinserir
        if id_a in aula_por_id and not sol.esta_alocada(id_a)
    }
    inseridas: List[str] = []
    amplitude = max(mu_noise * p_max_noise, 0.0)

    while a_reinserir:
        base = avaliador.avaliar(sol).objetivo

        melhor_id: Optional[str] = None
        melhor_op: Optional[Timeslot] = None
        melhor_prof: Optional[str] = None
        maior_regret = -float("inf")

        for id_a, aula in a_reinserir.items():
            candidatos = _listar_candidatos_viaveis(
                sol=sol,
                problema=problema,
                aula=aula,
                doms=doms,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if not candidatos:
                continue

            avals: List[Tuple[float, Timeslot, str]] = []
            for op, prof in candidatos:
                custo = _custo_insercao_alns(
                    sol=sol,
                    problema=problema,
                    aula=aula,
                    op=op,
                    professor=prof,
                    avaliador=avaliador,
                    objetivo_base=base,
                )
                if amplitude > 0:
                    custo += rng.uniform(-amplitude, +amplitude)
                avals.append((custo, op, prof))
            avals.sort(key=lambda x: x[0])

            n_disponiveis = len(avals)
            # Se faltam alternativas, completa com penalidade alta
            regret = 0.0
            for i in range(1, k_regret):
                if i < n_disponiveis:
                    regret += avals[i][0] - avals[0][0]
                else:
                    regret += p_max_noise  # penaliza falta de alternativas

            if regret > maior_regret:
                maior_regret = regret
                melhor_id = id_a
                melhor_op = avals[0][1]
                melhor_prof = avals[0][2]

        if melhor_id is None or melhor_op is None or melhor_prof is None:
            break

        aula = a_reinserir.pop(melhor_id)
        alocar(sol, problema, aula, melhor_op.periodo, melhor_op.recurso, melhor_prof)
        inseridas.append(melhor_id)

    return inseridas


def _prioridade_saturation_degree(
    *,
    aula: Aula,
    sol: Solucao,
    problema: Problema,
    doms: Dict[str, List[Timeslot]],
) -> int:
    """SD (Brelaz 1979): -(periodos livres), quanto menos opcoes, maior prioridade."""
    livres = set()
    for op in doms.get(aula.id_aula, []):
        t = op.periodo.id_global(problema.horarios_por_dia)
        if (t, op.recurso.codigo) not in sol.ocupado_recurso:
            livres.add(t)
    return -len(livres)


def _prioridade_largest_degree(aula: Aula) -> int:
    """LD (Broder 1964): mais conflitos potenciais (curriculos + professores)."""
    return len(aula.curriculos) + len(aula.professores)


def _repair_2stage(
    *,
    sol: Solucao,
    problema: Problema,
    ids_aulas_a_reinserir: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
    rng: random.Random,
    noise_prioridade: int = 0,
    # (Kiefer Sec. 3.3.1) Ruido no custo de insercao, ativado nas
    # variante "noise" (2stage_best_noise).
    noise_insercao: float = 0.0,
    p_max_noise: float = 1.0,
) -> List[str]:
    """
    Adaptacao 2-stage do Algoritmo 4 do artigo (Secao 3.3.1).

    Estagio 1: escolhe regra de prioridade (SD, LD ou random) por sorteio
    uniforme e ordena as aulas a reinserir. Para cada aula na ordem,
    avalia as posicoes viaveis e escolhe a melhor.

    Estagio 2: ao final, troca a sala de cada aula alocada pela melhor
    sala alternativa livre do mesmo (dia, horario), quando isso reduz a FO
    (analogo, nesta formulacao, ao segundo estagio de atribuicao de salas
    do artigo, aqui periodo+sala sao atribuidos juntos no estagio 1 por
    causa das hard de capacidade/sala, entao o estagio 2 e um refinamento).

    Nota metodologica (2026-07-15): as variantes "mean" do artigo foram
    REMOVIDAS deste projeto. No CB-CTT de Kiefer et al. (2017) a diferenca
    best/mean esta na estimativa da penalidade de capacidade de sala, que
    la e restricao soft; no COMP-UFES capacidade e restricao HARD, logo o
    operador mean nao tem contraparte teorica nesta FO. Ver CHANGELOG.
    """
    # Estagio 1: ordenacao por regra de prioridade
    regra = rng.choice(("SD", "LD", "random"))
    aulas_a_reinserir = [
        aula_por_id[i]
        for i in ids_aulas_a_reinserir
        if i in aula_por_id and not sol.esta_alocada(i)
    ]

    def prioridade(a: Aula) -> int:
        if regra == "SD":
            base = _prioridade_saturation_degree(
                aula=a,
                sol=sol,
                problema=problema,
                doms=doms,
            )
        elif regra == "LD":
            base = _prioridade_largest_degree(a)
        else:
            base = 0
        if noise_prioridade > 0:
            base += rng.randint(-noise_prioridade, +noise_prioridade)
        return base

    if regra == "random":
        rng.shuffle(aulas_a_reinserir)
    aulas_a_reinserir.sort(key=prioridade, reverse=True)

    inseridas: List[str] = []
    for aula in aulas_a_reinserir:
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = _listar_candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        base = avaliador.avaliar(sol).objetivo
        melhor_op: Optional[Timeslot] = None
        melhor_prof: Optional[str] = None
        melhor_custo = float("inf")

        for op, prof in candidatos:
            custo = _custo_insercao_alns(
                sol=sol,
                problema=problema,
                aula=aula,
                op=op,
                professor=prof,
                avaliador=avaliador,
                objetivo_base=base,
            )
            # Ruido no custo de insercao para variantes "noise"
            if noise_insercao > 0:
                amplitude = noise_insercao * p_max_noise
                custo += rng.uniform(-amplitude, +amplitude)
            if custo < melhor_custo:
                melhor_custo = custo
                melhor_op, melhor_prof = op, prof

        if melhor_op is None or melhor_prof is None:
            continue
        alocar(sol, problema, aula, melhor_op.periodo, melhor_op.recurso, melhor_prof)
        inseridas.append(aula.id_aula)

    # Estagio 2, refinamento de sala dentro do mesmo horario
    for id_a in list(sol.alocacoes.keys()):
        aula = aula_por_id.get(id_a)
        if aula is None:
            continue
        al = sol.alocacoes[id_a]
        candidatos_outra_sala = [
            op
            for op in doms.get(id_a, [])
            if op.periodo.dia == al.periodo.dia
            and op.periodo.horario == al.periodo.horario
            and op.recurso.codigo != al.recurso.codigo
        ]
        if not candidatos_outra_sala:
            continue

        fo_atual = avaliador.avaliar(sol).objetivo
        melhor_alt: Optional[Timeslot] = None
        melhor_alt_custo = fo_atual

        # Desaloca a aula ANTES da checagem hard das alternativas: com a
        # propria aula ainda alocada, o professor/curriculo dela ocupam o
        # (dia, horario) e toda alternativa seria descartada por
        # autoconflito (bug historico que anulava o estagio 2).
        desalocar(sol, problema, aula)
        for op in candidatos_outra_sala:
            erros = violacoes_hard(
                sol=sol,
                problema=problema,
                aula=aula,
                periodo=op.periodo,
                recurso=op.recurso,
                professor=al.professor,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if erros:
                continue
            alocar(sol, problema, aula, op.periodo, op.recurso, al.professor)
            f_alt = avaliador.avaliar(sol).objetivo
            desalocar(sol, problema, aula)
            if f_alt + 1e-9 < melhor_alt_custo:
                melhor_alt_custo = f_alt
                melhor_alt = op

        # Aplica a melhor troca encontrada; sem melhora, restaura a original.
        destino = melhor_alt if melhor_alt is not None else al
        alocar(sol, problema, aula, destino.periodo, destino.recurso, al.professor)

    return inseridas


def _remover_ids(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    ids_remover: Sequence[str],
) -> List[str]:
    removidas: List[str] = []

    for id_aula in ids_remover:
        aula = aula_por_id.get(id_aula)
        if aula is None or not sol.esta_alocada(id_aula):
            continue
        desalocar(sol, problema, aula)
        removidas.append(id_aula)

    return removidas


def _random_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
) -> List[str]:
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    ids_escolhidos = rng.sample(ids_alocados, min(k, len(ids_alocados)))
    return _remover_ids(
        sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_escolhidos
    )


def _worst_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int,
) -> List[str]:
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    base_objetivo = avaliador.avaliar(sol).objetivo
    amostra = (
        ids_alocados if len(ids_alocados) <= sample_size else rng.sample(ids_alocados, sample_size)
    )
    impactos: List[Tuple[float, str]] = []

    for id_aula in amostra:
        aula = aula_por_id[id_aula]
        alocacao_original = sol.obter(id_aula)
        if alocacao_original is None:
            continue

        desalocar(sol, problema, aula)
        objetivo_sem_aula = avaliador.avaliar(sol).objetivo
        alocar(
            sol,
            problema,
            aula,
            alocacao_original.periodo,
            alocacao_original.recurso,
            alocacao_original.professor,
        )
        impactos.append((objetivo_sem_aula - base_objetivo, id_aula))

    impactos.sort(key=lambda item: (item[0], item[1]))
    ids_escolhidos = [id_aula for _, id_aula in impactos[: min(k, len(impactos))]]
    return _remover_ids(
        sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_escolhidos
    )


def _unassigned_focused_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    k: int,
    rng: random.Random,
) -> List[str]:
    ids_nao_alocados = _ids_nao_alocados(aulas, sol)
    if not ids_nao_alocados:
        return _random_destroy(sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng)

    contagem_bloqueadores: Dict[str, int] = {}
    aulas_nao_alocadas = _ordenar_aulas_para_reparo(ids_nao_alocados, aula_por_id, doms)

    for aula in aulas_nao_alocadas:
        for op in doms.get(aula.id_aula, []):
            tempo = op.periodo.id_global(problema.horarios_por_dia)

            bloqueador_recurso = sol.ocupado_recurso.get((tempo, op.recurso.codigo))
            if bloqueador_recurso is not None:
                contagem_bloqueadores[bloqueador_recurso] = (
                    contagem_bloqueadores.get(bloqueador_recurso, 0) + 1
                )

            bloqueador_curso = sol.ocupado_curso.get((tempo, aula.codigo_curso))
            if bloqueador_curso is not None:
                contagem_bloqueadores[bloqueador_curso] = (
                    contagem_bloqueadores.get(bloqueador_curso, 0) + 1
                )

            for professor in aula.professores:
                bloqueador_prof = sol.ocupado_professor.get((tempo, professor))
                if bloqueador_prof is not None:
                    contagem_bloqueadores[bloqueador_prof] = (
                        contagem_bloqueadores.get(bloqueador_prof, 0) + 1
                    )

            for curriculo in aula.curriculos:
                bloqueador_curriculo = sol.ocupado_curriculo.get((tempo, curriculo))
                if bloqueador_curriculo is not None:
                    contagem_bloqueadores[bloqueador_curriculo] = (
                        contagem_bloqueadores.get(bloqueador_curriculo, 0) + 1
                    )

    if not contagem_bloqueadores:
        return _random_destroy(sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng)

    ids_escolhidos = [
        id_aula
        for id_aula, _ in sorted(
            contagem_bloqueadores.items(),
            key=lambda item: (-item[1], item[0]),
        )[: min(k, len(contagem_bloqueadores))]
    ]
    return _remover_ids(
        sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_escolhidos
    )


# =====================================================================
# Operadores adicionados a partir de Kiefer et al. (2017), Secao 3.2.
# =====================================================================


def _isolation_capacity_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
) -> List[str]:
    """
    Adaptacao do "isolation and capacity removal" do artigo (Secao 3.2.7).

    No CB-CTT, este operador remove aulas com penalidades de capacidade
    e isolamento no curriculo. Como nosso modelo trata capacidade como
    HARD, focamos em isolamento: prioriza aulas cujo horario NAO tem
    outra aula do mesmo curriculo no horario imediatamente anterior nem
    posterior (proxy direto de "isolated lectures").

    O parametro kappa controla a probabilidade de selecao dentro da
    lista ordenada por penalidade (Algoritmo 3 do artigo):
        idx = floor(|A| * uniform(0,1) ** kappa)
    kappa grande -> intensifica nas aulas mais isoladas;
    kappa = 1     -> uniforme.
    """
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    isolamento_por_aula: List[Tuple[int, str]] = []
    for id_aula in ids_alocados:
        aula = aula_por_id.get(id_aula)
        if aula is None or not aula.curriculos:
            continue
        al = sol.alocacoes[id_aula]
        per = al.periodo.horario
        dia = al.periodo.dia
        # Conta currículos para os quais a aula está isolada (sem vizinho
        # no período anterior nem posterior).
        contador_isolada = 0
        for curr in aula.curriculos:
            t = dia * problema.horarios_por_dia + per
            vizinho_anterior = sol.ocupado_curriculo.get((t - 1, curr)) if per > 0 else None
            vizinho_posterior = (
                sol.ocupado_curriculo.get((t + 1, curr))
                if per < problema.horarios_por_dia - 1
                else None
            )
            if vizinho_anterior is None and vizinho_posterior is None:
                contador_isolada += 1
        if contador_isolada > 0:
            isolamento_por_aula.append((contador_isolada, id_aula))

    if not isolamento_por_aula:
        # Fallback: nenhuma aula isolada, remove aleatoriamente
        return _random_destroy(sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng)

    # Ordena por isolamento decrescente
    isolamento_por_aula.sort(key=lambda item: (-item[0], item[1]))
    candidatos_ordenados = [id_a for _, id_a in isolamento_por_aula]

    escolhidos: List[str] = []
    while len(escolhidos) < k and candidatos_ordenados:
        n_cand = len(candidatos_ordenados)
        idx = int(n_cand * (rng.random() ** max(kappa, 1.0)))
        idx = min(max(idx, 0), n_cand - 1)
        escolhidos.append(candidatos_ordenados.pop(idx))

    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=escolhidos)


def _random_period_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
) -> List[str]:
    """
    "Random period removal" (Secao 3.2.5 do artigo).

    Sorteia pares (dia, horario) aleatorios e remove todas as aulas
    alocadas em cada par ate atingir aproximadamente k remocoes. Util
    para realocacao de salas e variacoes de compactacao sem afetar a
    estabilidade global da solucao.
    """
    removidas: List[str] = []
    todos_pares = [(d, p) for d in range(problema.dias) for p in range(problema.horarios_por_dia)]
    rng.shuffle(todos_pares)

    for dia, per in todos_pares:
        if len(removidas) >= k:
            break
        ids_no_par = [
            id_a
            for id_a, al in sol.alocacoes.items()
            if al.periodo.dia == dia and al.periodo.horario == per
        ]
        if not ids_no_par:
            continue
        novos = _remover_ids(
            sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=ids_no_par
        )
        removidas.extend(novos)

    return removidas


def _aplicar_destroy(
    *,
    operador: _OperatorState,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    worst_sample_size: int,
    kappa: float = 5.0,
    beta: float = 1.0,
    conflitos_por_par: Optional[Dict[Tuple[str, str], int]] = None,
) -> List[str]:
    """
    Despachante interno: delega ao modulo ``alns_destroy_ops`` que
    contem todos os operadores de destruicao (16 ativos). O proprio modulo trata kwargs
    extras via **_.
    """
    return _aplicar_destroy_ext(
        operador.nome_operador,
        sol=sol,
        problema=problema,
        aulas=aulas,
        aula_por_id=aula_por_id,
        doms=doms,
        avaliador=avaliador,
        k=k,
        rng=rng,
        kappa=kappa,
        beta=beta,
        worst_sample_size=worst_sample_size,
        conflitos_por_par=conflitos_por_par,
    )


def _aplicar_repair(
    *,
    operador: _OperatorState,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    ids_removidas: Sequence[str],
    checar_regras_de_dominio: bool,
    # Parametros para os novos operadores (Kiefer)
    rng: Optional[random.Random] = None,
    repair_k_regret: int = 5,
    repair_noise_insercao: float = 0.04,
    repair_p_max_noise: float = 1.0,
    repair_noise_prioridade: int = 0,
) -> Tuple[List[str], int]:
    # Conjunto que o reparo recebe, conforme o pseudocódigo (Alg. 1):
    #     s' <- r(s', A ∪ 𝒰)
    # onde A = aulas removidas pelo destrutivo nesta iteração e
    #      𝒰 = aulas que já estavam não alocadas na solução.
    # NÃO confundir com 𝒰 sozinho: para esse, use _ids_nao_alocados().
    ids_aulas_a_reinserir = sorted(set(list(ids_removidas) + _ids_nao_alocados(aulas, sol)))
    rng = rng or random.Random()

    if operador.nome_operador == "greedy_repair":
        inseridas = _repair_greedy(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    elif operador.nome_operador == "best_insertion_repair":
        inseridas = _repair_best_insertion(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    elif operador.nome_operador == "regret_repair":
        inseridas = _repair_regret(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            k_regret=repair_k_regret,
            rng=rng,
            mu_noise=0.0,
            p_max_noise=repair_p_max_noise,
        )
    elif operador.nome_operador == "greedy_noise_repair":
        inseridas = _repair_greedy_noise(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            rng=rng,
            mu_noise=repair_noise_insercao,
            p_max_noise=repair_p_max_noise,
        )
    elif operador.nome_operador == "regret_noise_repair":
        inseridas = _repair_regret(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            k_regret=repair_k_regret,
            rng=rng,
            mu_noise=repair_noise_insercao,
            p_max_noise=repair_p_max_noise,
        )
    elif operador.nome_operador == "2stage_best_repair":
        # Versao PURA (sem ruido), fiel ao artigo (Sec. 3.3.1).
        inseridas = _repair_2stage(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            rng=rng,
            noise_prioridade=0,
            noise_insercao=0.0,
            p_max_noise=repair_p_max_noise,
        )
    elif operador.nome_operador == "2stage_best_noise_repair":
        # Variante com ruido duplo: nu na prioridade + mu no custo (Sec. 3.3.1).
        inseridas = _repair_2stage(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            rng=rng,
            noise_prioridade=repair_noise_prioridade,
            noise_insercao=repair_noise_insercao,
            p_max_noise=repair_p_max_noise,
        )
    elif operador.nome_operador == "sobrecarga_professor_repair":
        # Reparo soft-específico (timetable/solver/reparos/): injeta os utilitários
        # de candidatura/ordenação para evitar dependência circular.
        from timetable.solver.reparos import repair_sobrecarga_professor

        inseridas = repair_sobrecarga_professor(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            listar_candidatos=_listar_candidatos_viaveis,
            ordenar_aulas=_ordenar_aulas_para_reparo,
        )
    elif operador.nome_operador == "compactacao_curriculo_repair":
        from timetable.solver.reparos import repair_compactacao_curriculo

        inseridas = repair_compactacao_curriculo(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            listar_candidatos=_listar_candidatos_viaveis,
            ordenar_aulas=_ordenar_aulas_para_reparo,
        )
    elif operador.nome_operador == "janelas_professor_repair":
        from timetable.solver.reparos import repair_janelas_professor

        inseridas = repair_janelas_professor(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            listar_candidatos=_listar_candidatos_viaveis,
            ordenar_aulas=_ordenar_aulas_para_reparo,
        )
    elif operador.nome_operador == "optativas_turno_repair":
        from timetable.solver.reparos import repair_optativas_turno

        inseridas = repair_optativas_turno(
            sol=sol,
            problema=problema,
            ids_aulas_a_reinserir=ids_aulas_a_reinserir,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            listar_candidatos=_listar_candidatos_viaveis,
            ordenar_aulas=_ordenar_aulas_para_reparo,
        )
    else:
        raise ValueError(f"Operador repair desconhecido: {operador.nome_operador}")

    return inseridas, len(ids_aulas_a_reinserir)


def _estatisticas_operadores(
    operadores_destroy: Sequence[_OperatorState],
    operadores_repair: Sequence[_OperatorState],
    *,
    sel_reativa_d: Any = None,
    sel_reativa_r: Any = None,
) -> List[ALNSOperatorStat]:
    """
    Monta as estatísticas por operador para exportação.

    Quando a seleção reativa está ativa (mecanismo padrão), inclui `P_i` e
    `M_i`: as grandezas que de fato governam a escolha dos operadores. O
    `peso_final` do esquema Ropke & Pisinger só é significativo no modo
    `roleta_pesos`; ver docs/divergencias_codigo_vs_pseudocodigo.md, item 6.
    """
    stats_d = sel_reativa_d.snapshot_estatisticas() if sel_reativa_d is not None else {}
    stats_r = sel_reativa_r.snapshot_estatisticas() if sel_reativa_r is not None else {}

    linhas: List[ALNSOperatorStat] = []
    for operador in list(operadores_destroy) + list(operadores_repair):
        origem = stats_d if operador.tipo_operador == DESTROY_VARIANTE else stats_r
        info = origem.get(operador.nome_operador)
        prob = round(info["prob"], 6) if info else None
        fo_media = round(info["fo_media"], 4) if info and info["fo_media"] is not None else None
        linhas.append(
            ALNSOperatorStat(
                tipo_operador=operador.tipo_operador,
                nome_operador=operador.nome_operador,
                vezes_usado=operador.vezes_usado,
                melhorias=operador.melhorias,
                aceitos=operador.aceitos,
                peso_final=round(operador.peso, 6),
                ganho_fo_total=round(operador.ganho_fo, 6),
                prob_selecao=prob,
                fo_media_selecao=fo_media,
            )
        )
    return linhas


def alns_search(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    iters: int = 200,
    fracao_destroy: float = 0.18,
    minimo_destroy: int = 3,
    # Subconjunto de destrutivos ativos (None = todos). Ver config.DESTROY_OPS_ATIVOS.
    destroy_ops_ativos: Optional[Sequence[str]] = None,
    # Subconjunto de reparos ativos (None = todos). Simetrico a
    # ``destroy_ops_ativos``; existe para a ANALISE DE SENSIBILIDADE por remocao
    # um-a-um (leave-one-out) dos operadores, em scripts/sensibilidade_operadores.py.
    # None preserva o comportamento historico: todos os reparos de
    # REPAIR_OPERATOR_STATES entram na busca.
    repair_ops_ativos: Optional[Sequence[str]] = None,
    # Modo de seleção de operadores. PADRÃO desde 2026-08-12: "selecao_reativa"
    # (seleção reativa do pseudocódigo aprovado). Alternativas para
    # comparação: "roleta_pesos" (Ropke & Pisinger 2006) | "uniforme".
    selecao_operador: str = "selecao_reativa",
    # Parâmetros da seleção reativa: B (iterações entre atualizações das
    # probabilidades) e δ (expoente de intensificação).
    selecao_reativa_b: int = 100,
    selecao_reativa_delta: float = 2.0,
    temperatura_inicial: float = 5.0,
    temperatura_inicial_modo: str = "fixo",
    fracao_piora_inicial: float = 0.05,
    taxa_resfriamento: float = 0.97,
    temperatura_minima: float = 0.05,
    # ── Cronograma parametrizado pelo ORCAMENTO (decisao D9, 2026-09-02) ──
    # Razao de declinio da temperatura, rho = T_final / T_0. Quando informada,
    # `taxa_resfriamento` e `temperatura_minima` NAO sao lidos da config: os
    # dois passam a ser DERIVADOS de rho e do orcamento em iteracoes I:
    #
    #       T_min = rho * T_0            beta = rho^(1/I)
    #
    # MOTIVO. T_0 passou a ser derivada da FO inicial em 2026-09-01
    # (`temperatura_inicial_modo="auto"`), enquanto beta e T_min seguiam
    # absolutos. Um cronograma com ponto de partida relativo e parametros de
    # trajetoria absolutos nao fecha: com as duas instancias de treino
    # separadas por duas ordens de grandeza em FO (T_0 de 1,08 em VIX_20232 e
    # de 101 em ALG_20232, calculado), 44,5% do dominio de beta declarado ao
    # irace, (0,900 a 0,999), nao completava o declinio em 100 iteracoes, e
    # T_min = 1,0 valia 93% de T_0 em VIX contra 1% em ALG. Derivando os dois
    # de rho, o declinio termina exatamente no fim do orcamento em qualquer
    # instancia e em qualquer escala de FO, e o parametro sintonizado passa a
    # ser invariante ao horizonte.
    #
    # A LINHA DO PSEUDOCODIGO NAO MUDA: o resfriamento segue
    # `T <- max(T_min, beta*T)`, geometrico. Muda apenas COMO beta e T_min sao
    # obtidos, o que e uma derivacao de calibracao, nao um esquema novo. Nao
    # confundir com `resfriamento_modo="adaptativo"`, que recalcula rho_i a
    # cada iteracao (Kiefer 2017, Sec. 3.1.2) e segue fora da versao-base.
    #
    # None preserva o comportamento anterior: beta e T_min lidos da config.
    razao_declinio: Optional[float] = None,
    # Esquema de resfriamento do SA:
    #   "geometrico" → T <- max(T_min, gamma*T)  [PADRÃO, = pseudocódigo aprovado]
    #   "adaptativo" → rho_i de Kiefer/Lewis-Thompson  [melhoria futura]
    resfriamento_modo: str = "geometrico",
    penalidade_nao_alocada: float = 1000.0,
    reaction_factor: float = 0.20,
    reward_best: float = 8.0,
    reward_improve: float = 4.0,
    reward_accept: float = 1.5,
    reward_reject: float = 0.5,
    peso_minimo: float = 0.2,
    worst_sample_size: int = 12,
    tamanho_segmento: int = 0,
    max_iters_sem_melhoria: Optional[int] = None,
    tempo_max_s: Optional[float] = None,
    debug: bool = False,
    debug_intervalo: int = 10,
    progresso=None,
    avaliacao_incremental: bool = True,
    checar_regras_de_dominio: bool = True,
    rng: Optional[random.Random] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
    # =================================================================
    # Features adaptativas, Kiefer et al. (2017)
    # =================================================================
    # (1) Destroy limit decrescente (Sec. 3.1.3)
    destroy_limit_decrescente: bool = False,
    destroy_pct_inicial: Optional[float] = None,  # default: usa fracao_destroy
    destroy_delta: int = 3,  # δ, n_max final ≈ inicial/δ
    # (2) Penalidade adaptativa para inviabilidade (Sec. 3.1.5)
    penalidade_adaptativa: bool = False,
    penalidade_alpha: float = 1.001,
    penalidade_p_max: Optional[float] = None,  # default: estimar
    # (3) Normalização de pesos pelo tempo médio (Sec. 3.1.1)
    normalizar_pesos_por_tempo: bool = False,
    operador_referencia_tempo: str = "best_insertion_repair",
    # (4) Reheats (Sec. 3.1.4)
    reheat_ativo: bool = False,
    reheat_iters: int = 5_000,
    reheat_psi: float = 0.04,
    # (5) Scores estilo Kiefer (σ1, σ2, σ3), opcional
    usar_scores_kiefer: bool = False,
    sigma1: float = 30.0,
    sigma2: float = 15.0,
    sigma3: float = 18.0,
    # (6) Parâmetros dos novos operadores de reparo Kiefer (Algoritmo 4 e 5)
    repair_k_regret: int = 5,
    repair_noise_insercao: float = 0.04,
    repair_p_max_noise: Optional[float] = None,  # default: estimar
    repair_noise_prioridade: int = 0,
    # (7) Hiperparametros dos operadores destroy adicionados
    destroy_kappa: float = 5.0,  # roleta interna dos operadores (Sec. 3.2.3)
    destroy_beta: float = 1.0,  # peso do relatedness (Sec. 3.2.1)
) -> ResultadoALNS:
    """
    ALNS (Adaptive Large Neighborhood Search) para timetabling.

    A cada iteração, destrói parcialmente a solução corrente e a repara, aceitando
    ou rejeitando o resultado conforme um critério de Simulated Annealing. Os
    operadores de destroy e repair são selecionados por roleta ponderada, e seus
    pesos são atualizados adaptativamente com base no desempenho.

    Parâmetros principais
    ---------------------
    iters : int
        Número total de iterações (pares destroy+repair).
    fracao_destroy : float
        Fração das aulas alocadas a remover em cada iteração. O número real é
        ``max(minimo_destroy, round(alocadas × fracao_destroy))``.
    minimo_destroy : int
        Número mínimo de aulas removidas por iteração.
    temperatura_inicial / taxa_resfriamento / temperatura_minima : float
        Parâmetros do Simulated Annealing. No esquema padrão a temperatura
        decresce geometricamente:
        ``T_novo = max(T_min, T × taxa_resfriamento)`` após cada iteração.
        Temperatura alta → aceita mais pioras (diversificação).
        Temperatura baixa → aceita poucas pioras (intensificação).
    resfriamento_modo : str
        Esquema de resfriamento do SA. Decisão de 2026-08-12 (ver CHANGELOG):

        ``"geometrico"`` (PADRÃO): ``T ← max(T_min, γ·T)`` com
        ``γ = taxa_resfriamento``. É a **versão-base da dissertação**,
        idêntica à linha correspondente do pseudocódigo aprovado com a
        orientação (``Artigo_Dissertacao/pseudocodigos/``).

        ``"adaptativo"``: cooling rate ``ρ_i = (T_end/T_i)^(1/μ_i)`` com
        ``μ_i = ν·(1 − t/t_end)`` (Kiefer 2017, Sec. 3.1.2; Lewis &
        Thompson 2015), implementada em :func:`_cooling_rate_iteracao`.
        Faz T atingir T_min exatamente quando o orçamento (tempo ou
        iterações) se esgota, dispensando a calibração manual de γ.
        **Reservada para a etapa de melhorias:** não usar na versão-base,
        sob pena de o texto e o código divergirem.
    temperatura_inicial_modo : str
        ``"fixo"`` usa o valor ``temperatura_inicial`` literalmente.
        ``"auto"`` calcula T₀ a partir da FO inicial pela fórmula de
        Kirkpatrick generalizada: ``T₀ = -fracao_piora_inicial · f(s₀) / ln(0.5)``,
        garantindo que uma piora de ``fracao_piora_inicial × f(s₀)`` seja
        aceita com probabilidade 0.5 no início da busca. Recomendado pela
        literatura (Ropke & Pisinger 2006).
    fracao_piora_inicial : float
        Fração X usada apenas quando ``temperatura_inicial_modo="auto"``.
        Valores típicos: 0.03-0.10 (i.e., aceitar piora de 3-10 % com p ≈ 0.5).
    razao_declinio : float | None
        Razão de declínio da temperatura, ``ρ = T_final / T₀``, em (0, 1).
        Quando informada, ``taxa_resfriamento`` e ``temperatura_minima``
        **deixam de ser lidos** e passam a ser derivados dela e do orçamento
        em iterações ``I``:

        .. math:: T_{min} = \rho \cdot T_0, \qquad
                  \beta = \rho^{1/I}

        Com isso o declínio termina exatamente no fim do orçamento em
        qualquer instância, independentemente da escala da FO, e o parâmetro
        sintonizado passa a ser invariante ao horizonte. Decisão D9
        (2026-09-02, ver CHANGELOG); é o parâmetro do cronograma entregue ao
        irace na campanha da dissertação. O esquema segue **geométrico**: o
        que muda é como ``β`` e ``T_min`` são obtidos, não a recorrência.
        ``None`` preserva o comportamento anterior.
    tamanho_segmento : int
        Comprimento (em iterações) dos segmentos do esquema adaptativo
        clássico (Ropke & Pisinger 2006, §5.5). Quando > 0, scores e
        contadores acumulam *dentro* do segmento e os pesos só são
        atualizados ao final dele, via
        ``w_novo = (1-r) w_atual + r · (score / max(usos, 1))``.
        Quando = 0 (default), mantém o esquema EMA por iteração (legado).
    max_iters_sem_melhoria : int | None
        Critério de parada por estagnação. Se passados N iterações sem que
        o *best global* melhore, a busca encerra. ``None`` desativa.
    tempo_max_s : float | None
        Critério de parada por orçamento de tempo (segundos). ``None``
        desativa. Quando combinado com ``iters`` e
        ``max_iters_sem_melhoria``, a busca para no primeiro critério
        atingido (OR lógico).
    penalidade_nao_alocada : float
        Penalidade adicionada ao score por cada aula fora da solução. Garante
        que soluções incompletas sejam penalizadas independentemente da FO soft.
    reaction_factor : float
        Velocidade de atualização dos pesos dos operadores (α na média ponderada).
        Valores altos → adaptação rápida; valores baixos → adaptação conservadora.
    reward_best / reward_improve / reward_accept / reward_reject : float
        Recompensas/penalidades aplicadas aos operadores conforme o resultado da
        iteração: melhorou best global, melhorou corrente, aceito sem melhoria,
        rejeitado.
    peso_minimo : float
        Peso mínimo garantido para qualquer operador (evita que um operador seja
        completamente descartado após sequências ruins).
    worst_sample_size : int
        Tamanho da amostra aleatória usada pelo ``worst_destroy`` para estimar
        impactos sem avaliar todas as aulas alocadas.

    Relação com a Busca Tabu
    ------------------------
    O ALNS e a Busca Tabu partem da mesma solução construtiva e usam a mesma FO,
    permitindo comparação direta. Enquanto a Tabu Search faz movimentos incrementais
    (relocate/swap) e usa memória explícita (lista tabu) para evitar ciclos, o ALNS
    opera em vizinhanças maiores (destroy de múltiplas aulas) e usa temperatura para
    controlar a aceitação de soluções piores.

    Args:
        sol: Solução inicial (modificada in-place; ao final contém o best global).
        problema: Instância do problema de timetabling.
        aulas: Lista expandida de aulas.
        doms: Domínios estáticos por ``id_aula``.
        avaliador: Avaliador da FO com pesos soft configurados.
        cache: Cache de restrições hard pré-computadas.
        rng: Gerador de números aleatórios com seed controlada.
        operator_metrics: Coletor de métricas de operadores (opcional).
        (demais parâmetros: ver descrição acima.)

    Returns:
        ``ResultadoALNS`` com avaliações inicial/final/best, contadores de
        melhorias e estatísticas dos operadores.
    """
    rng = rng or random.Random()

    aula_por_id = {aula.id_aula: aula for aula in aulas}

    # Pre-computacao usada pelo related_destroy (Sec. 3.2.1).
    conflitos_por_par_cache = _alns_precomputar_conflitos_entre_cursos(aulas)
    total_aulas = len(aulas)

    # Trajetoria e eventos das features Kiefer
    trajetoria_alns = TrajetoriaALNS()
    eventos_reheat_local: List[Dict[str, Any]] = []
    n_inviaveis_geradas_local = 0
    n_inviaveis_aceitas_local = 0

    # Clona os estados de operadores para que esta execução não interfira em outras.
    # Se ``destroy_ops_ativos`` for fornecido, usa apenas os operadores listados
    # (preservando a ordem canônica de DESTROY_OPERATOR_STATES).
    _definicoes_destroy: Sequence[_OperatorState] = DESTROY_OPERATOR_STATES
    if destroy_ops_ativos is not None:
        _ativos = set(destroy_ops_ativos)
        _validos = {op.nome_operador for op in DESTROY_OPERATOR_STATES}
        _invalidos = sorted(_ativos - _validos)
        if _invalidos:
            raise ValueError(
                "destroy_ops_ativos contém nomes desconhecidos: "
                f"{_invalidos}. Válidos: {sorted(_validos)}"
            )
        _definicoes_destroy = [op for op in DESTROY_OPERATOR_STATES if op.nome_operador in _ativos]
        if not _definicoes_destroy:
            raise ValueError("destroy_ops_ativos não selecionou nenhum operador válido.")
    operadores_destroy = _clonar_operadores(_definicoes_destroy)

    # Mesma mecanica para os reparos (ver ``repair_ops_ativos``).
    _definicoes_repair: Sequence[_OperatorState] = REPAIR_OPERATOR_STATES
    if repair_ops_ativos is not None:
        _ativos_r = set(repair_ops_ativos)
        _validos_r = {op.nome_operador for op in REPAIR_OPERATOR_STATES}
        _invalidos_r = sorted(_ativos_r - _validos_r)
        if _invalidos_r:
            raise ValueError(
                "repair_ops_ativos contém nomes desconhecidos: "
                f"{_invalidos_r}. Válidos: {sorted(_validos_r)}"
            )
        _definicoes_repair = [op for op in REPAIR_OPERATOR_STATES if op.nome_operador in _ativos_r]
        if not _definicoes_repair:
            raise ValueError("repair_ops_ativos não selecionou nenhum operador válido.")
    operadores_repair = _clonar_operadores(_definicoes_repair)
    _registrar_operadores_no_collector(operator_metrics, operadores_destroy)
    _registrar_operadores_no_collector(operator_metrics, operadores_repair)

    # Seleção reativa (opcional): distribuições próprias de probabilidade
    # para destruição e reparo, recalculadas a cada `selecao_reativa_b` iterações
    # (ver timetable/solver/selecao/selecao_reativa.py). None nos demais modos.
    sel_reativa_d = None
    sel_reativa_r = None
    mapa_destroy: Dict[str, _OperatorState] = {}
    mapa_repair: Dict[str, _OperatorState] = {}
    if str(selecao_operador).lower().strip() == "selecao_reativa":
        from timetable.solver.selecao import SelecaoReativa

        mapa_destroy = {op.nome_operador: op for op in operadores_destroy}
        mapa_repair = {op.nome_operador: op for op in operadores_repair}
        sel_reativa_d = SelecaoReativa(
            list(mapa_destroy),
            B=selecao_reativa_b,
            delta=selecao_reativa_delta,
            rng=rng,
        )
        sel_reativa_r = SelecaoReativa(
            list(mapa_repair),
            B=selecao_reativa_b,
            delta=selecao_reativa_delta,
            rng=rng,
        )

    if str(selecao_operador).lower().strip() != "selecao_reativa":
        raise ValueError("Produção utiliza somente selecao_reativa.")
    # Avaliação inicial: score considera FO + penalidade por aulas não alocadas
    from timetable.evaluation.incremental import InsercaoIncremental

    avaliador.insercao_incremental = InsercaoIncremental(avaliador) if avaliacao_incremental else None
    aval_atual = avaliador.avaliar(sol)
    if any(not v.startswith("RF1: Aula não alocada:") for v in aval_atual.violacoes_hard):
        raise ValueError(
            "Solução inicial contém violações duras: " + "; ".join(aval_atual.violacoes_hard)
        )
    score_atual = _pontuacao_aceitacao(
        avaliacao=aval_atual,
        sol=sol,
        total_aulas=total_aulas,
        penalidade_nao_alocada=penalidade_nao_alocada,
    )

    # ------------------------------------------------------------------
    # T₀ inicial: modo "fixo" usa o valor literal; modo "auto" deriva-o
    # da FO inicial via Kirkpatrick generalizado (R&P 2006).
    # T₀_auto = -X · f(s₀) / ln(0.5), com X = fracao_piora_inicial.
    # ------------------------------------------------------------------
    modo_norm = (temperatura_inicial_modo or "fixo").lower().strip()
    if modo_norm not in ("fixo", "auto"):
        raise ValueError(
            f"temperatura_inicial_modo deve ser 'fixo' ou 'auto'; recebido: "
            f"{temperatura_inicial_modo!r}"
        )
    if modo_norm == "auto":
        # Usa score_atual (FO + penalidades por não alocadas) como referência
        # de magnitude, fallback para temperatura_inicial se score for zero.
        f0 = max(score_atual, 1e-9)
        t0_base = -fracao_piora_inicial * f0 / math.log(0.5)
    else:
        t0_base = temperatura_inicial

    # ------------------------------------------------------------------
    # DERIVAÇÃO DO CRONOGRAMA A PARTIR DO ORÇAMENTO (decisão D9, 2026-09-02)
    #   T_min = ρ · T₀        β = ρ^(1/I)
    # Justificativa completa no comentário de `razao_declinio`, na assinatura.
    # ------------------------------------------------------------------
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
    cronograma_efetivo_local: Dict[str, Any] = {
        "derivado": razao_declinio is not None,
        "razao_declinio": (float(razao_declinio) if razao_declinio is not None else None),
        "iters_orcamento": int(iters) if iters else None,
        "temperatura_inicial": float(temperatura_inicial_efetiva),
        "taxa_resfriamento": float(taxa_resfriamento),
        "temperatura_minima": float(temperatura_minima),
    }

    # ------------------------------------------------------------------
    # Acumuladores para esquema adaptativo POR SEGMENTOS (R&P 2006, §5.5).
    # Quando tamanho_segmento > 0, scores (pi) e contadores (theta) são
    # acumulados dentro do segmento e usados para atualizar os pesos só
    # ao final dele. Quando tamanho_segmento == 0, mantém o esquema EMA
    # por iteração (legado).
    # ------------------------------------------------------------------
    usar_segmentos = tamanho_segmento and tamanho_segmento > 0

    # ══════════════════════════════════════════════════════════════════════
    # PESOS ADAPTATIVOS Ropke & Pisinger: ativos SÓ no modo "roleta_pesos"
    # ══════════════════════════════════════════════════════════════════════
    # Decisão de 2026-08-12 (item 6 da auditoria; ver CHANGELOG).
    #
    # A maquinaria de pesos (recompensas σ/reward, hash de ineditismo,
    # segmentos e normalização por tempo) existe para alimentar a ROLETA POR
    # PESOS. Com a seleção reativa (mecanismo padrão da versão-base) a
    # escolha do operador vem de `sel_reativa_*` e os pesos NUNCA são
    # consultados.
    #
    # Antes desta data o bloco rodava em todos os modos, sob a justificativa
    # de "manter a mesma mecânica para comparar esquemas". Medido: custo
    # desprezível (6,770 s x 6,807 s por 300 iterações, dentro do ruído) e
    # trajetória idêntica. Era inofensivo para a BUSCA, mas exportava
    # `peso_final` nos CSVs de análise: um número que já não influenciava
    # nada e podia ser lido como se influenciasse.
    #
    # Agora só roda quando de fato governa a busca; em seu lugar, as métricas
    # da seleção reativa (P_i e M_i) passaram a ser exportadas: ver
    # `_estatisticas_operadores`.
    #
    # Para religar em todos os modos (instrumentação comparativa entre
    # esquemas), basta forçar `pesos_rp_ativos = True`.
    # ══════════════════════════════════════════════════════════════════════
    pesos_rp_ativos = sel_reativa_d is None

    seg_pi_destroy: Dict[str, float] = {op.nome_operador: 0.0 for op in operadores_destroy}
    seg_pi_repair: Dict[str, float] = {op.nome_operador: 0.0 for op in operadores_repair}
    seg_theta_destroy: Dict[str, int] = {op.nome_operador: 0 for op in operadores_destroy}
    seg_theta_repair: Dict[str, int] = {op.nome_operador: 0 for op in operadores_repair}

    aval_inicial = aval_atual
    best_global = aval_atual
    # Melhor admissível sempre domina qualquer solução parcial.
    best_chave = (not aval_atual.hard_ok, total_aulas - sol.total_alocadas(), aval_atual.objetivo)
    best_sol = copy.deepcopy(sol)  # snapshot do best global

    # Conjunto de hashes das solucoes ja aceitas (Sec. 3.1.1 do artigo).
    # Necessario para distinguir "inedita" no esquema sigma1/sigma2/sigma3.
    # Soluções aceitas são adicionadas dentro do laço; a inicial conta como
    # vista (o algoritmo nao deve recompensa-la com sigma).
    solucoes_aceitas_hashes: set = {_hash_solucao(sol, problema.horarios_por_dia)}

    melhorias_best_global = 0
    melhorias_corrente = 0
    movimentos_aceitos = 0
    iteracoes_executadas = 0
    iters_sem_melhora_best = 0
    t_inicio = time.perf_counter()

    # ==================================================================
    # Inicialização das features Kiefer (opt-in)
    # ==================================================================
    from timetable.solver.alns_features import (
        DestroyLimitDecrescente,
        PenalidadeInviabAdaptativa,
        Reheater,
        TempoOperadorTracker,
        estimar_p_max,
        calcular_n_max_inicial,
    )

    # (1) Destroy limit decrescente
    if destroy_limit_decrescente:
        pct_inicial = destroy_pct_inicial if destroy_pct_inicial is not None else fracao_destroy
        n0_max_kiefer = max(minimo_destroy, int(round(pct_inicial * total_aulas)))
        destroy_limit = DestroyLimitDecrescente(
            n_max_inicial=n0_max_kiefer,
            delta=destroy_delta,
            iters_esperadas=max(iters, 1),
            ativo=True,
        )
    else:
        destroy_limit = None

    # (2) Penalidade adaptativa para inviabilidade
    if penalidade_adaptativa:
        if penalidade_p_max is None:
            p_max_estimado = estimar_p_max(pesos_soft=problema.pesos_soft or {})
        else:
            p_max_estimado = penalidade_p_max
        p_inicial_adapt = max(1.0, aval_atual.objetivo / max(total_aulas, 1))
        penalidade_inv = PenalidadeInviabAdaptativa(
            p_inicial=p_inicial_adapt,
            p_max=p_max_estimado,
            alpha=penalidade_alpha,
            ativo=True,
        )
    else:
        penalidade_inv = None

    # (3) Normalização de pesos pelo tempo médio
    # Só faz sentido com os pesos R&P ativos: normaliza o peso do repair
    # pelo tempo médio dos operadores. Sem a roleta por pesos, não há peso
    # a normalizar (ver bloco "PESOS ADAPTATIVOS" acima).
    if normalizar_pesos_por_tempo and pesos_rp_ativos:
        tempo_tracker = TempoOperadorTracker()
    else:
        tempo_tracker = None

    # (4) Reheats
    if reheat_ativo:
        reheater = Reheater(
            reheat_iters=reheat_iters,
            psi=reheat_psi,
            temperatura_alvo=temperatura_minima,
            ativo=True,
        )
        # iteração-offset usada para "restaurar" o destroy_limit no reheat
        destroy_limit_offset = 0
    else:
        reheater = None
        destroy_limit_offset = 0

    # (6) p_max para os operadores de reparo com ruído (estimado se None)
    if repair_p_max_noise is None:
        repair_p_max_noise = estimar_p_max(pesos_soft=problema.pesos_soft or {})

    # ==================================================================
    # Laço principal do ALNS
    # ==================================================================
    interrompido = False
    try:
        for iteracao in range(1, iters + 1):
            # ------------------------------------------------------------------
            # Critério híbrido de parada (avaliado no início da iteração):
            # qualquer um dos três limites encerra o laço.
            # ------------------------------------------------------------------
            if max_iters_sem_melhoria is not None and iters_sem_melhora_best >= max_iters_sem_melhoria:
                if debug:
                    logger.info(
                        f"[ALNS] parada: estagnacao "
                        f"({iters_sem_melhora_best} iters sem melhora do best)."
                    )
                break
            if tempo_max_s is not None and (time.perf_counter() - t_inicio) >= tempo_max_s:
                if debug:
                    logger.info(f"[ALNS] parada: orcamento de tempo esgotado ({tempo_max_s}s).")
                break

            objetivo_antes_iter = aval_atual.objetivo

            # ------------------------------------------------------------------
            # SELEÇÃO DE OPERADORES
            # PADRÃO ("selecao_reativa", método da dissertação): a escolha vem das
            # distribuições reativas P_i, recalculadas a cada B iterações a partir
            # da FO média de cada operador no segmento.
            # Modos de comparação (adiados): roleta ponderada pelo peso adaptativo
            # ("roleta_pesos") ou sorteio uniforme ("uniforme").
            # ------------------------------------------------------------------
            if sel_reativa_d is not None:
                operador_destroy = mapa_destroy[sel_reativa_d.escolher()]
                operador_repair = mapa_repair[sel_reativa_r.escolher()]
            else:
                operador_destroy = _selecionar_operador(rng, operadores_destroy, selecao_operador)
                operador_repair = _selecionar_operador(rng, operadores_repair, selecao_operador)
            operador_destroy.vezes_usado += 1
            operador_repair.vezes_usado += 1

            # Opera sobre uma cópia: a solução corrente só é atualizada se aceita
            sol_candidata = copy.deepcopy(sol)

            qtd_alocadas = sol_candidata.total_alocadas()

            # ------------------------------------------------------------------
            # Número de aulas a remover (k)
            # ------------------------------------------------------------------
            # PADRÃO (destroy_limit_decrescente=False), conforme o pseudocódigo
            # aprovado, fração das aulas ALOCADAS, arredondada ao inteiro mais
            # próximo, com piso `minimo_destroy`:
            #
            #     k = min(|s|, max(minimo_destroy, round(|s| × fracao_destroy)))
            #
            # O arredondamento é necessário porque não se remove fração de aula:
            # com |s|=9 e fracao_destroy=0.18 → round(1.62) = 2.
            # (Nota: `round` do Python usa arredondamento bancário, então um
            # produto exatamente .5 vai para o par mais próximo, round(2.5)=2.
            # Irrelevante na prática, mas registrado para fidelidade ao texto.)
            #
            # MELHORIA FUTURA (destroy_limit_decrescente=True, Kiefer Sec. 3.1.3):
            # sorteia k ∈ [minimo_destroy, n_max(i)] com n_max(i) decrescente ao
            # longo da busca. Nesse modo `fracao_destroy` deixa de ser usado.
            # Ver docs/divergencias_codigo_vs_pseudocodigo.md, item 3.
            # ------------------------------------------------------------------
            if destroy_limit is not None:
                iter_efetiva = iteracao - destroy_limit_offset  # zerada após reheat
                n_max_iter = destroy_limit.n_max(max(iter_efetiva, 1))
                n_max_iter = min(n_max_iter, qtd_alocadas)
                k = rng.randint(minimo_destroy, max(minimo_destroy, n_max_iter))
            else:
                k = max(minimo_destroy, int(round(qtd_alocadas * fracao_destroy)))
            k = min(k, qtd_alocadas)

            inicio_destroy = time.perf_counter()
            ids_removidas = _aplicar_destroy(
                operador=operador_destroy,
                sol=sol_candidata,
                problema=problema,
                aulas=aulas,
                aula_por_id=aula_por_id,
                doms=doms,
                avaliador=avaliador,
                k=k,
                rng=rng,
                worst_sample_size=worst_sample_size,
                kappa=destroy_kappa,
                beta=destroy_beta,
                conflitos_por_par=conflitos_por_par_cache,
            )
            duracao_destroy = time.perf_counter() - inicio_destroy

            inicio_repair = time.perf_counter()
            ids_inseridas, total_aulas_a_reinserir = _aplicar_repair(
                operador=operador_repair,
                sol=sol_candidata,
                problema=problema,
                aulas=aulas,
                aula_por_id=aula_por_id,
                doms=doms,
                avaliador=avaliador,
                cache=cache,
                ids_removidas=ids_removidas,
                checar_regras_de_dominio=checar_regras_de_dominio,
                rng=rng,
                repair_k_regret=repair_k_regret,
                repair_noise_insercao=repair_noise_insercao,
                repair_p_max_noise=repair_p_max_noise,
                repair_noise_prioridade=repair_noise_prioridade,
            )
            duracao_repair = time.perf_counter() - inicio_repair

            # (Feature Kiefer 3) Registra tempos para normalização posterior
            if tempo_tracker is not None:
                tempo_tracker.registrar(operador_destroy.nome_operador, duracao_destroy)
                tempo_tracker.registrar(operador_repair.nome_operador, duracao_repair)

            # (Feature Kiefer 2) Penalidade adaptativa para inviabilidade
            penalidade_efetiva = (
                penalidade_inv.valor() if penalidade_inv is not None else penalidade_nao_alocada
            )

            # Compare a candidata e a corrente sob o mesmo lambda efetivo.
            score_atual = _pontuacao_aceitacao(
                avaliacao=aval_atual,
                sol=sol,
                total_aulas=total_aulas,
                penalidade_nao_alocada=penalidade_efetiva,
            )
            aval_candidata = avaliador.avaliar(sol_candidata)

            # f(s') do pseudocódigo = "softs + penalidade não alocada".
            # Calculado ANTES do bloco de registro de propósito: a seleção reativa
            # credita aos operadores exatamente a mesma f que o SA usa para aceitar
            # ou rejeitar (ver nota abaixo).
            score_candidata = _pontuacao_aceitacao(
                avaliacao=aval_candidata,
                sol=sol_candidata,
                total_aulas=total_aulas,
                penalidade_nao_alocada=penalidade_efetiva,
            )

            # ------------------------------------------------------------------
            # Seleção reativa: Registrar(d, f(s')) e Registrar(r, f(s'))
            # ------------------------------------------------------------------
            # Credita `score_candidata` (= f(s') = softs + penalidade), NÃO a FO
            # soft pura. Alinhado ao Alg. 1 do pseudocódigo, cuja nota de
            # parâmetros define f como "softs + penalidade não alocada".
            #
            # POR QUE IMPORTA (decisão de 2026-08-12, ver CHANGELOG):
            # registrar só a FO soft premiava o operador que FALHAVA, uma solução
            # com aulas fora tem menos violações soft e, portanto, FO soft menor.
            # O reparo malsucedido "parecia" melhor e ganhava probabilidade. Como
            # essa distribuição é o mecanismo de seleção da versão-base, o viés
            # atingia o coração do método.
            #
            # A cada `selecao_reativa_b` iterações, recalcula as probabilidades
            # (Eqs. 1/2 do pseudocódigo).
            # ------------------------------------------------------------------
            if sel_reativa_d is not None:
                sel_reativa_d.registrar(operador_destroy.nome_operador, score_candidata)
                sel_reativa_r.registrar(operador_repair.nome_operador, score_candidata)
                if iteracao % selecao_reativa_b == 0:
                    sel_reativa_d.atualizar()
                    sel_reativa_r.atualizar()

            viavel_destroy = bool(ids_removidas)
            viavel_repair = len(ids_inseridas) > 0 or total_aulas_a_reinserir == 0

            if operator_metrics is not None:
                operator_metrics.registrar_tentativa(
                    nome_operador=operador_destroy.nome_operador,
                    variante=DESTROY_VARIANTE,
                    descricao_curta=operador_destroy.descricao_curta,
                    viavel=viavel_destroy,
                    duracao_s=duracao_destroy,
                    objetivo_antes=objetivo_antes_iter,
                    objetivo_depois=aval_candidata.objetivo,
                    observacoes=f"removidas={len(ids_removidas)}",
                )
                operator_metrics.registrar_tentativa(
                    nome_operador=operador_repair.nome_operador,
                    variante=REPAIR_VARIANTE,
                    descricao_curta=operador_repair.descricao_curta,
                    viavel=viavel_repair,
                    duracao_s=duracao_repair,
                    objetivo_antes=objetivo_antes_iter,
                    objetivo_depois=aval_candidata.objetivo,
                    observacoes=(
                        f"a_reinserir={total_aulas_a_reinserir}; inseridas={len(ids_inseridas)}"
                    ),
                )

            melhorou_corrente = score_candidata < score_atual - 1e-9
            candidata_consistente = not any(
                not v.startswith("RF1: Aula não alocada:") for v in aval_candidata.violacoes_hard
            )
            chave_candidata = (
                not aval_candidata.hard_ok,
                total_aulas - sol_candidata.total_alocadas(),
                aval_candidata.objetivo,
            )
            melhorou_global = candidata_consistente and chave_candidata < best_chave

            aceito = False
            motivo_aceite = "rejeitado"

            # ------------------------------------------------------------------
            # CRITÉRIO DE ACEITAÇÃO (Simulated Annealing)
            # ------------------------------------------------------------------
            if not candidata_consistente:
                motivo_aceite = "violacao_hard"
            elif melhorou_global or melhorou_corrente:
                aceito = True
                motivo_aceite = "melhora_fo"
            else:
                delta = score_candidata - score_atual
                temperatura_base = max(temperatura, temperatura_minima)
                prob_aceite = math.exp(-delta / temperatura_base) if delta > 0.0 else 1.0
                if rng.random() < prob_aceite:
                    aceito = True
                    motivo_aceite = "aceito_sa"

            if aceito:
                sol.alocacoes = sol_candidata.alocacoes
                sol.ocupado_recurso = sol_candidata.ocupado_recurso
                sol.ocupado_professor = sol_candidata.ocupado_professor
                sol.ocupado_curriculo = sol_candidata.ocupado_curriculo
                sol.ocupado_curso = sol_candidata.ocupado_curso

                aval_atual = aval_candidata
                score_atual = score_candidata
                movimentos_aceitos += 1
                operador_destroy.aceitos += 1
                operador_repair.aceitos += 1

                # (Feature Kiefer 2) Atualiza penalidade adaptativa
                if penalidade_inv is not None:
                    n_inviaveis = total_aulas - sol_candidata.total_alocadas()
                    penalidade_inv.registrar_aceite(eh_inviavel=n_inviaveis > 0)

                if melhorou_corrente:
                    melhorias_corrente += 1
                    operador_destroy.melhorias += 1
                    operador_repair.melhorias += 1
                    # Ganho de FO desta iteração (redução da FO bruta), atribuído
                    # ao par (destroy, repair) usado. Métrica de impacto por operador.
                    ganho_fo_iter = max(0.0, objetivo_antes_iter - aval_candidata.objetivo)
                    operador_destroy.ganho_fo += ganho_fo_iter
                    operador_repair.ganho_fo += ganho_fo_iter

                if melhorou_global:
                    best_global = aval_candidata
                    best_chave = chave_candidata
                    best_sol = copy.deepcopy(sol_candidata)
                    melhorias_best_global += 1
                    iters_sem_melhora_best = 0
                else:
                    iters_sem_melhora_best += 1
            else:
                iters_sem_melhora_best += 1

            # ══════════════════════════════════════════════════════════════════
            # PESOS ADAPTATIVOS Ropke & Pisinger: só no modo "roleta_pesos"
            # ══════════════════════════════════════════════════════════════════
            # Decisão de 2026-08-12 (item 6 da auditoria; ver CHANGELOG).
            #
            # Este bloco (recompensas σ/reward, hash de ineditismo, segmentos e
            # normalização por tempo) existe para alimentar a ROLETA POR PESOS.
            # Com a seleção reativa (mecanismo padrão da versão-base) a escolha
            # do operador vem de `sel_reativa_*`, e os pesos calculados aqui
            # NUNCA são consultados.
            #
            # Antes desta data o bloco rodava em todos os modos, sob a
            # justificativa de "manter a mesma mecânica para comparar esquemas".
            # Medido: custo desprezível (6,770 s x 6,807 s por 300 iterações,
            # dentro do ruído) e trajetória idêntica, ou seja, era inofensivo,
            # porém exportava `peso_final` nos CSVs de análise, um número que já
            # não influenciava nada e podia ser lido como se influenciasse.
            #
            # Agora o bloco só roda quando de fato governa a busca. As métricas
            # da seleção reativa (P_i e M_i) passaram a ser exportadas em seu
            # lugar: ver `_estatisticas_operadores`.
            #
            # Para religar em todos os modos (instrumentação comparativa entre
            # esquemas de seleção), troque a condição abaixo por `True`.
            # ══════════════════════════════════════════════════════════════════
            # ------------------------------------------------------------------
            # Score da iteração (legado ou Kiefer)
            #
            # No esquema Kiefer (Sec. 3.1.1), σ2 e σ3 são atribuídos APENAS
            # quando a solução resultante é "inédita": i.e., não está no
            # conjunto de hashes de soluções já aceitas. σ1 é dado quando
            # melhora o best global independentemente disso.
            # ------------------------------------------------------------------
            if pesos_rp_ativos and aceito and usar_scores_kiefer:
                hash_aceita = _hash_solucao(sol, problema.horarios_por_dia)
                eh_inedita = hash_aceita not in solucoes_aceitas_hashes
                if eh_inedita:
                    solucoes_aceitas_hashes.add(hash_aceita)
            else:
                eh_inedita = False

            if usar_scores_kiefer:
                if melhorou_global:
                    recompensa = sigma1
                elif melhorou_corrente and aceito and eh_inedita:
                    recompensa = sigma2
                elif aceito and eh_inedita:
                    recompensa = sigma3
                else:
                    recompensa = 0.0
            else:
                if melhorou_global:
                    recompensa = reward_best
                elif melhorou_corrente and aceito:
                    recompensa = reward_improve
                elif aceito:
                    recompensa = reward_accept
                else:
                    recompensa = reward_reject

            if not pesos_rp_ativos:
                pass  # seleção reativa no comando: pesos R&P não são atualizados
            elif usar_segmentos:
                seg_pi_destroy[operador_destroy.nome_operador] += recompensa
                seg_pi_repair[operador_repair.nome_operador] += recompensa
                seg_theta_destroy[operador_destroy.nome_operador] += 1
                seg_theta_repair[operador_repair.nome_operador] += 1

                if iteracao % tamanho_segmento == 0:
                    if tempo_tracker is not None:
                        tempo_tracker.finalizar_segmento(reaction_factor)
                        tempo_ref = tempo_tracker.tempo_referencia(operador_referencia_tempo)
                    else:
                        tempo_ref = None

                    for op in operadores_destroy:
                        score_medio = seg_pi_destroy[op.nome_operador] / max(
                            seg_theta_destroy[op.nome_operador], 1
                        )
                        _atualizar_peso(
                            op,
                            recompensa=score_medio,
                            reaction_factor=reaction_factor,
                            peso_minimo=peso_minimo,
                        )
                        seg_pi_destroy[op.nome_operador] = 0.0
                        seg_theta_destroy[op.nome_operador] = 0
                    for op in operadores_repair:
                        score_medio = seg_pi_repair[op.nome_operador] / max(
                            seg_theta_repair[op.nome_operador], 1
                        )
                        fator_tempo = 1.0
                        if tempo_tracker is not None and tempo_ref is not None:
                            fator_tempo = tempo_tracker.fator_normalizacao(
                                op.nome_operador, operador_referencia_tempo
                            )
                        _atualizar_peso(
                            op,
                            recompensa=score_medio * fator_tempo,
                            reaction_factor=reaction_factor,
                            peso_minimo=peso_minimo,
                        )
                        seg_pi_repair[op.nome_operador] = 0.0
                        seg_theta_repair[op.nome_operador] = 0
            else:
                _atualizar_peso(
                    operador_destroy,
                    recompensa=recompensa,
                    reaction_factor=reaction_factor,
                    peso_minimo=peso_minimo,
                )
                _atualizar_peso(
                    operador_repair,
                    recompensa=recompensa,
                    reaction_factor=reaction_factor,
                    peso_minimo=peso_minimo,
                )

            # (Feature Kiefer 4) Reheat
            if reheater is not None:
                reheater.registrar_iteracao(melhorou_global=melhorou_global)
                if reheater.deve_reheat():
                    temperatura = reheater.reheat(objetivo_incumbente=aval_atual.objetivo)
                    destroy_limit_offset = iteracao
                    eventos_reheat_local.append(
                        {
                            "iteracao": iteracao,
                            "objetivo_incumbente": aval_atual.objetivo,
                            "objetivo_best_global": best_global.objetivo,
                            "temperatura_nova": temperatura,
                            "n_reheats_acumulados": reheater.n_reheats_total,
                        }
                    )
                    if debug:
                        logger.info(f"[ALNS] REHEAT @ it={iteracao}: T={temperatura:.4f}")

            # ------------------------------------------------------------------
            # RESFRIAMENTO, dois esquemas selecionáveis por `resfriamento_modo`
            # ------------------------------------------------------------------
            # "geometrico" (PADRÃO, versão-base da dissertação):
            #     T <- max(T_min, gamma * T), com gamma = `taxa_resfriamento`.
            #     Corresponde EXATAMENTE à linha do pseudocódigo aprovado
            #     (Artigo_Dissertacao/pseudocodigos/, jul/2026).
            #
            # "adaptativo" (MELHORIA FUTURA, não usar na versão-base):
            #     rho_i = (T_end / T_i)^(1/mu_i), com mu_i = nu*(1 - t/t_end)
            #     (Kiefer 2017, Sec. 3.1.2; Lewis & Thompson 2015). Faz T chegar
            #     em T_min exatamente quando o orçamento (tempo ou iterações) se
            #     esgota, em vez de depender do acerto manual de gamma.
            #
            # Ver a decisão registrada em CHANGELOG.md (2026-08-12).
            # ------------------------------------------------------------------
            if str(resfriamento_modo).lower().strip() == "adaptativo":
                rho_i = _cooling_rate_iteracao(
                    temperatura_atual=temperatura,
                    temperatura_alvo=temperatura_minima,
                    iteracao=iteracao,
                    iters_total_esperadas=iters,
                    tempo_consumido_s=(time.perf_counter() - t_inicio),
                    tempo_max_s=tempo_max_s,
                    taxa_resfriamento_fallback=taxa_resfriamento,
                )
            else:
                rho_i = taxa_resfriamento
            temperatura = max(temperatura_minima, temperatura * rho_i)

            # ------------------------------------------------------------------
            # Trajetoria por iteracao
            # ------------------------------------------------------------------
            nao_alocadas_iter = total_aulas - sol.total_alocadas()
            nao_alocadas_candidata = total_aulas - sol_candidata.total_alocadas()

            # Contadores de inviabilidade (Kiefer 2017, Sec. 3.1.3):
            # "gerada" = candidata desta iteracao contem aulas nao alocadas;
            # "aceita" = candidata inviavel foi efetivamente aceita pelo SA.
            if nao_alocadas_candidata > 0:
                n_inviaveis_geradas_local += 1
                if aceito:
                    n_inviaveis_aceitas_local += 1

            # Serie temporal por iteracao (uma entrada por iteracao do laco).
            trajetoria_alns.iteracoes.append(iteracao)
            trajetoria_alns.fo_corrente.append(aval_atual.objetivo)
            trajetoria_alns.fo_best_global.append(best_global.objetivo)
            trajetoria_alns.best_hard_ok.append(best_global.hard_ok)
            trajetoria_alns.n_faltantes_best.append(best_chave[1])
            trajetoria_alns.temperatura.append(temperatura)
            trajetoria_alns.destroy_limit.append(int(k))
            trajetoria_alns.penalidade_inviavel.append(float(penalidade_efetiva))
            trajetoria_alns.n_aulas_inviaveis.append(nao_alocadas_iter)
            trajetoria_alns.aceito.append(bool(aceito))
            trajetoria_alns.operador_destroy.append(operador_destroy.nome_operador)
            trajetoria_alns.operador_repair.append(operador_repair.nome_operador)
            trajetoria_alns.n_removidas.append(len(ids_removidas))
            trajetoria_alns.n_inseridas.append(len(ids_inseridas))

            # Log periodico de debug (intervalo, primeira / ultima iteracao ou melhora global)
            if debug and (
                iteracao == 1 or iteracao % debug_intervalo == 0 or iteracao == iters or melhorou_global
            ):
                logger.info(
                    f"[ALNS] it={iteracao:03d} "
                    f"obj={aval_atual.objetivo:.4f} "
                    f"best={best_global.objetivo:.4f} "
                    f"T={temperatura:.4f} "
                    f"nao_alocadas={nao_alocadas_iter} "
                    f"aceito={aceito}"
                )

            iteracoes_executadas = iteracao
            if progresso is not None:
                progresso({"iteracao": iteracao, "total": iters,
                           "fo_best": best_global.objetivo, "hard_ok": best_global.hard_ok,
                           "tempo_s": time.perf_counter() - t_inicio})

    except KeyboardInterrupt:
        # A candidata pode estar parcial; a incumbente é uma cópia independente.
        interrompido = True
        # Interrupção durante o preenchimento da trajetória não cria iteração completa.
        for serie in vars(trajetoria_alns).values():
            del serie[iteracoes_executadas:]

    # ----------------------------------------------------------------------
    # Restauracao da melhor solucao global (analogamente a Busca Tabu).
    # ----------------------------------------------------------------------
    sol.alocacoes = best_sol.alocacoes
    sol.ocupado_recurso = best_sol.ocupado_recurso
    sol.ocupado_professor = best_sol.ocupado_professor
    sol.ocupado_curriculo = best_sol.ocupado_curriculo
    sol.ocupado_curso = best_sol.ocupado_curso

    aval_final = avaliador.avaliar(sol)

    return ResultadoALNS(
        avaliacao_inicial=aval_inicial,
        avaliacao_final=aval_final,
        avaliacao_best_global=best_global,
        iteracoes=iteracoes_executadas,
        melhorias_best_global=melhorias_best_global,
        melhorias_corrente=melhorias_corrente,
        movimentos_aceitos=movimentos_aceitos,
        estatisticas_operadores=_estatisticas_operadores(
            operadores_destroy=operadores_destroy,
            operadores_repair=operadores_repair,
            sel_reativa_d=sel_reativa_d,
            sel_reativa_r=sel_reativa_r,
        ),
        trajetoria=trajetoria_alns,
        n_reheats=(reheater.n_reheats_total if reheater is not None else 0),
        n_inviaveis_geradas=n_inviaveis_geradas_local,
        n_inviaveis_aceitas=n_inviaveis_aceitas_local,
        eventos_reheat=eventos_reheat_local,
        cronograma_efetivo=cronograma_efetivo_local,
        interrompido=interrompido,
    )
