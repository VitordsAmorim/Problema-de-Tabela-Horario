"""
timetable.solver.alns_sbpo
==========================

ALNS fiel ao artigo SBPO 2024 — Inácio et al., *"Adaptive Large
Neighborhood Search aplicado ao Problema de Roteamento no Planejamento do
Inventário Florestal"* (LVI SBPO, 2024) — adaptado ao problema de
tabela-horário (CB-CTT) deste projeto.

Por que um SEGUNDO ALNS?
------------------------
O projeto já possui um ALNS rico em ``timetable.solver.alns`` (com várias
features do Kiefer et al. 2017). Este módulo implementa uma VARIANTE
independente, fiel à descrição do artigo de inventário florestal, para
permitir comparação metodológica direta entre as duas abordagens. As duas
partem da MESMA solução construtiva, usam a MESMA função objetivo (FO) e o
MESMO critério de aceitação base (Simulated Annealing), diferindo apenas no
desenho dos operadores e no esquema adaptativo.

Estrutura do algoritmo (Algoritmo 1 do artigo, com as 2 modificações)
---------------------------------------------------------------------
    T ← T_i ;  S* ← S ;  S_atual ← S
    enquanto ω_exec < ω_MAX:                         # parada por TEMPO
        j ← 0
        para i ← 1 até η:                            # η iters por ciclo
            seleciona H⁻ (destroy) e H⁺ (repair) por roleta de pesos
            S' ← H⁺(H⁻(S_atual))
            se f(S') < f(S_atual):
                S_atual ← S'
                se f(S') < f(S*):  S* ← S';  score(H⁻,H⁺) += σ₁
                senão:                          score(H⁻,H⁺) += σ₂
            senão:
                ρ ~ U[0,1]
                se ρ < exp(-Δf/T):  S_atual ← S';  score(H⁻,H⁺) += σ₃
            j ← j + 1
            se j == φ:  j ← 0 ;  atualiza pesos de todo H⁻,H⁺
        T ← T·β
        se T < T_f:  T ← T_i                         # (2) restart de T

    (1ª modificação do artigo) critério de parada é o tempo (ω_MAX), não T<T_f.
    (2ª modificação do artigo) ao atingir T_f, a temperatura é REINICIADA em T_i.

Heurísticas de destruição (removem λ aulas) — Seção 4.2 do artigo
-----------------------------------------------------------------
    1. Remoção Aleatória            — remove λ aulas ao acaso (diversificação).
    2. Remoção do Pior              — remove as λ aulas de maior "custo" (maior
                                      contribuição à FO).
    3. Shaw por Custo               — remove aulas similares em CUSTO. No
                                      artigo a similaridade entre talhões é a
                                      diferença absoluta de custo; aqui o
                                      "custo do talhão" → contribuição da aula
                                      na FO. Mais similar = |Δcusto| menor.
    4. Shaw por Distância           — remove aulas similares em DISTÂNCIA. No
                                      artigo é a distância de roteamento d_ij;
                                      aqui adaptada para proximidade temporal
                                      no horário (|slot_global_i − slot_global_j|),
                                      com bônus de relatedness quando as aulas
                                      compartilham currículo/professor.

Heurísticas de reconstrução (reinserem λ aulas de L) — Seção 4.3 do artigo
--------------------------------------------------------------------------
    1. Inserção Gulosa              — a cada passo, dentre todas as aulas
                                      pendentes escolhe a (aula, posição) de
                                      MENOR incremento em f; repete até L vazia.
    2. Inserção do Arrependimento   — k-regret (k=2 no artigo, Potvin &
                                      Rousseau 1993): insere primeiro a aula
                                      cujo (2ª melhor − melhor) posição é maior.
    3. Inserção do Mais Custoso 1º  — ordena L (uma única vez) por custo de
                                      reinserção na melhor posição (decrescente)
                                      e insere os mais caros primeiro.

Todas as inserções respeitam as restrições HARD via ``violacoes_hard``,
exatamente como o ALNS atual e o construtivo.

Compatibilidade
---------------
``alns_sbpo_search`` tem assinatura posicional idêntica a
``timetable.solver.alns.alns_search`` (sol, problema, aulas, doms, avaliador,
cache) e devolve um ``ResultadoALNS`` — o MESMO dataclass — de modo que o
runner e os exportadores funcionam sem alteração. Os parâmetros específicos do
artigo vivem em ``PARAMETROS_ALNS_SBPO`` (ver ``timetable.solver.config``).
"""

from __future__ import annotations

import copy
import logging
import math
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import Timeslot
from timetable.evaluation.avaliador import Avaliador, ResultadoAvaliacao
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.utils.operator_metrics import OperatorMetricsCollector

# Reaproveita helpers genéricos do ALNS atual (DRY). São de baixo nível e
# independentes do esquema adaptativo, então podem ser compartilhados sem
# acoplar as duas metaheurísticas.
from timetable.solver.alns import (
    ResultadoALNS,
    ALNSOperatorStat,
    TrajetoriaALNS,
    _custo_insercao_alns,
    _ids_nao_alocados,
    _listar_candidatos_viaveis,
    _pontuacao_aceitacao,
)

logger = logging.getLogger(__name__)

DESTROY_VARIANTE = "destroy"
REPAIR_VARIANTE = "repair"

# Nomes canônicos dos operadores do artigo.
DESTROY_OPS_SBPO: Tuple[str, ...] = (
    "remocao_aleatoria",
    "remocao_pior",
    "shaw_custo",
    "shaw_distancia",
)
REPAIR_OPS_SBPO: Tuple[str, ...] = (
    "insercao_gulosa",
    "insercao_arrependimento",
    "insercao_mais_custoso",
)

DESCRICOES_DESTROY_SBPO: Dict[str, str] = {
    "remocao_aleatoria": "Remove lambda aulas totalmente ao acaso (diversificacao).",
    "remocao_pior": "Remove as lambda aulas de maior contribuicao na FO.",
    "shaw_custo": "Shaw: remove aulas similares em custo (|delta_FO| menor).",
    "shaw_distancia": "Shaw: remove aulas proximas no horario (|slot_i-slot_j| menor).",
}
DESCRICOES_REPAIR_SBPO: Dict[str, str] = {
    "insercao_gulosa": "Insere a cada passo a (aula,posicao) de menor incremento na FO.",
    "insercao_arrependimento": "k-regret: insere primeiro a aula de maior arrependimento.",
    "insercao_mais_custoso": "Ordena L por custo de reinsercao (desc) e insere os mais caros 1o.",
}


@dataclass
class _Operador:
    """Estado adaptativo de um operador (peso + acumuladores do segmento)."""

    tipo: str
    nome: str
    descricao: str
    peso: float = 1.0
    pi_segmento: float = 0.0  # score acumulado no segmento corrente
    theta_segmento: int = 0  # vezes usado no segmento corrente
    vezes_usado: int = 0
    melhorias: int = 0
    aceitos: int = 0


# ======================================================================
# Seleção por roleta e atualização de pesos (Ropke & Pisinger 2006)
# ======================================================================


def _roleta(rng: random.Random, operadores: Sequence[_Operador]) -> _Operador:
    total = sum(max(op.peso, 0.0) for op in operadores)
    if total <= 0.0:
        return rng.choice(list(operadores))
    alvo = rng.random() * total
    acumulado = 0.0
    for op in operadores:
        acumulado += max(op.peso, 0.0)
        if acumulado >= alvo:
            return op
    return operadores[-1]


def _atualizar_pesos_segmento(
    operadores: Sequence[_Operador],
    *,
    reaction_factor: float,
    peso_minimo: float,
) -> None:
    """
    Atualização clássica por segmento (R&P 2006, §5.5):

        w_novo = (1 − r)·w_atual + r·(π / max(θ, 1))

    onde π é o score acumulado e θ o nº de usos no segmento. Após atualizar,
    zera os acumuladores para o próximo segmento de φ iterações.
    """
    for op in operadores:
        score_medio = op.pi_segmento / max(op.theta_segmento, 1)
        op.peso = max(
            peso_minimo, (1.0 - reaction_factor) * op.peso + reaction_factor * score_medio
        )
        op.pi_segmento = 0.0
        op.theta_segmento = 0


# ======================================================================
# Custo (contribuição na FO) de cada aula alocada — usado por
# remocao_pior e shaw_custo. "Custo do talhão" do artigo → marginal da FO.
# ======================================================================


def _custos_por_aula(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    ids: Sequence[str],
) -> Dict[str, float]:
    """
    contribuição(a) = f(S) − f(S \\ {a}).  Mede quanto a aula adiciona à FO.
    Calcula um snapshot único (desaloca/avalia/realoca) para os ids dados.
    """
    base = avaliador.avaliar(sol).objetivo
    custo: Dict[str, float] = {}
    for id_a in ids:
        aula = aula_por_id.get(id_a)
        al = sol.obter(id_a)
        if aula is None or al is None:
            custo[id_a] = 0.0
            continue
        desalocar(sol, problema, aula)
        f_sem = avaliador.avaliar(sol).objetivo
        alocar(sol, problema, aula, al.periodo, al.recurso, al.professor)
        custo[id_a] = base - f_sem
    return custo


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


# ======================================================================
# Heurísticas de destruição (Seção 4.2 do artigo)
# ======================================================================


def _destroy_aleatoria(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
) -> List[str]:
    """4.2.1 — Remoção Aleatória."""
    ids = list(sol.alocacoes.keys())
    if not ids:
        return []
    escolhidos = rng.sample(ids, min(k, len(ids)))
    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=escolhidos)


def _destroy_pior(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int,
) -> List[str]:
    """
    4.2.2 — Remoção do Pior: remove as λ aulas de maior contribuição na FO.

    O artigo recalcula a cada remoção; aqui usamos um ranking de passo único
    sobre uma amostra (``sample_size``) para limitar o custo de avaliação da
    FO em instâncias grandes. Documentado como simplificação de desempenho.
    """
    ids = list(sol.alocacoes.keys())
    if not ids:
        return []
    amostra = ids if len(ids) <= sample_size else rng.sample(ids, sample_size)
    custo = _custos_por_aula(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        ids=amostra,
    )
    # maior contribuição primeiro (desempate determinístico pelo id)
    ordenados = sorted(amostra, key=lambda x: (-custo[x], x))
    escolhidos = ordenados[: min(k, len(ordenados))]
    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=escolhidos)


def _destroy_shaw_custo(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
) -> List[str]:
    """
    4.2.3 — Shaw baseada no custo do talhão.

    Escolhe uma aula τ ao acaso, remove-a e a insere em L. Repete λ−1 vezes:
    sorteia τ' ∈ L e remove a aula τ'' (ainda em S) MAIS SIMILAR a τ' — aqui,
    a de menor |custo(τ'') − custo(τ')|. Similaridade = diferença de custo
    (contribuição na FO), análoga à do artigo.
    """
    ids = list(sol.alocacoes.keys())
    if not ids:
        return []
    custo = _custos_por_aula(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        ids=ids,
    )
    return _shaw_loop(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids=ids,
        k=k,
        rng=rng,
        similaridade=lambda a, b: abs(custo[a] - custo[b]),
    )


def _destroy_shaw_distancia(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    peso_relatedness: float = 5.0,
) -> List[str]:
    """
    4.2.4 — Shaw baseada na distância para o próximo talhão.

    No artigo a similaridade é a distância de roteamento. Adaptamos para
    proximidade no horário: distância entre duas aulas = |slot_global_i −
    slot_global_j|, subtraindo um bônus de relatedness quando compartilham
    currículo ou professor (aulas relacionadas ficam "mais próximas"). Mais
    similar = menor distância adaptada.
    """
    ids = list(sol.alocacoes.keys())
    if not ids:
        return []
    ppd = problema.horarios_por_dia

    def _slot_global(id_a: str) -> int:
        al = sol.obter(id_a)
        return al.periodo.id_global(ppd) if al is not None else 0

    slot_g = {id_a: _slot_global(id_a) for id_a in ids}

    def similaridade(a: str, b: str) -> float:
        dist = abs(slot_g[a] - slot_g[b])
        aula_a = aula_por_id.get(a)
        aula_b = aula_por_id.get(b)
        if aula_a is not None and aula_b is not None:
            curr_comum = set(aula_a.curriculos) & set(aula_b.curriculos)
            prof_comum = set(aula_a.professores) & set(aula_b.professores)
            if curr_comum or prof_comum:
                dist -= peso_relatedness  # mais relacionadas = mais "próximas"
        return float(dist)

    return _shaw_loop(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids=ids,
        k=k,
        rng=rng,
        similaridade=similaridade,
    )


def _shaw_loop(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    ids: Sequence[str],
    k: int,
    rng: random.Random,
    similaridade,
) -> List[str]:
    """Laço comum das duas heurísticas de Shaw (custo e distância)."""
    restantes = set(ids)
    L: List[str] = []

    tau = rng.choice(list(restantes))
    restantes.discard(tau)
    L.append(tau)

    while len(L) < k and restantes:
        tau_linha = rng.choice(L)
        tau2 = min(restantes, key=lambda x: (similaridade(tau_linha, x), x))
        restantes.discard(tau2)
        L.append(tau2)

    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=L)


def _aplicar_destroy(
    *,
    operador: _Operador,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    worst_sample_size: int,
) -> List[str]:
    nome = operador.nome
    if nome == "remocao_aleatoria":
        return _destroy_aleatoria(sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng)
    if nome == "remocao_pior":
        return _destroy_pior(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            avaliador=avaliador,
            k=k,
            rng=rng,
            sample_size=worst_sample_size,
        )
    if nome == "shaw_custo":
        return _destroy_shaw_custo(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            avaliador=avaliador,
            k=k,
            rng=rng,
        )
    if nome == "shaw_distancia":
        return _destroy_shaw_distancia(
            sol=sol, problema=problema, aula_por_id=aula_por_id, k=k, rng=rng
        )
    raise ValueError(f"Operador destroy SBPO desconhecido: {nome}")


# ======================================================================
# Heurísticas de reconstrução (Seção 4.3 do artigo)
# ======================================================================


def _melhor_insercao(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
    objetivo_base: float,
) -> Optional[Tuple[float, Timeslot, str]]:
    """
    Avalia todas as posições viáveis da aula e devolve a de MENOR incremento
    em f: (custo, opcao, professor). None se não houver posição viável.
    """
    candidatos = _listar_candidatos_viaveis(
        sol=sol,
        problema=problema,
        aula=aula,
        doms=doms,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
    )
    if not candidatos:
        return None
    melhor: Optional[Tuple[float, Timeslot, str]] = None
    for op, prof in candidatos:
        custo = _custo_insercao_alns(
            sol=sol,
            problema=problema,
            aula=aula,
            op=op,
            professor=prof,
            avaliador=avaliador,
            objetivo_base=objetivo_base,
        )
        if melhor is None or custo < melhor[0]:
            melhor = (custo, op, prof)
    return melhor


def _repair_gulosa(
    *,
    sol: Solucao,
    problema: Problema,
    ids_pendentes: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[str]:
    """
    4.3.1 — Inserção Gulosa (global). A cada passo, dentre TODAS as aulas
    pendentes, insere a (aula, posição) de menor incremento na FO. Repete até
    a lista esvaziar (ou nenhuma aula ser inserível).
    """
    pendentes = {i for i in ids_pendentes if not sol.esta_alocada(i) and i in aula_por_id}
    inseridas: List[str] = []

    while pendentes:
        base = avaliador.avaliar(sol).objetivo
        melhor_global: Optional[Tuple[float, str, Timeslot, str]] = None
        for id_a in pendentes:
            aula = aula_por_id[id_a]
            res = _melhor_insercao(
                sol=sol,
                problema=problema,
                aula=aula,
                doms=doms,
                avaliador=avaliador,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
                objetivo_base=base,
            )
            if res is None:
                continue
            custo, op, prof = res
            if melhor_global is None or custo < melhor_global[0]:
                melhor_global = (custo, id_a, op, prof)
        if melhor_global is None:
            break  # nenhuma pendente é inserível
        _, id_sel, op_sel, prof_sel = melhor_global
        alocar(sol, problema, aula_por_id[id_sel], op_sel.periodo, op_sel.recurso, prof_sel)
        inseridas.append(id_sel)
        pendentes.discard(id_sel)

    return inseridas


def _repair_arrependimento(
    *,
    sol: Solucao,
    problema: Problema,
    ids_pendentes: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
    k_regret: int = 2,
) -> List[str]:
    """
    4.3.2 — Inserção do Arrependimento (Potvin & Rousseau 1993).

    arrependimento(a) = custo(2ª melhor posição) − custo(melhor posição).
    A cada passo insere a aula de MAIOR arrependimento na sua melhor posição.
    Generalizado para k-regret (k=2 no artigo): soma das diferenças das k−1
    melhores posições em relação à melhor.
    """
    pendentes = {i for i in ids_pendentes if not sol.esta_alocada(i) and i in aula_por_id}
    inseridas: List[str] = []

    while pendentes:
        base = avaliador.avaliar(sol).objetivo
        melhor_id: Optional[str] = None
        melhor_op: Optional[Timeslot] = None
        melhor_prof: Optional[str] = None
        maior_regret = -math.inf

        for id_a in pendentes:
            aula = aula_por_id[id_a]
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
            custos: List[Tuple[float, Timeslot, str]] = []
            for op, prof in candidatos:
                c = _custo_insercao_alns(
                    sol=sol,
                    problema=problema,
                    aula=aula,
                    op=op,
                    professor=prof,
                    avaliador=avaliador,
                    objetivo_base=base,
                )
                custos.append((c, op, prof))
            custos.sort(key=lambda x: x[0])

            regret = 0.0
            for i in range(1, k_regret):
                if i < len(custos):
                    regret += custos[i][0] - custos[0][0]
            # Aulas com poucas posições viáveis são priorizadas em empate:
            # quanto menos alternativas, mais urgente inseri-la agora.
            chave_regret = (regret, -len(custos))
            if melhor_id is None or chave_regret > (maior_regret, 0):
                maior_regret = regret
                melhor_id = id_a
                melhor_op = custos[0][1]
                melhor_prof = custos[0][2]

        if melhor_id is None or melhor_op is None or melhor_prof is None:
            break
        alocar(
            sol, problema, aula_por_id[melhor_id], melhor_op.periodo, melhor_op.recurso, melhor_prof
        )
        inseridas.append(melhor_id)
        pendentes.discard(melhor_id)

    return inseridas


def _repair_mais_custoso(
    *,
    sol: Solucao,
    problema: Problema,
    ids_pendentes: Sequence[str],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[str]:
    """
    4.3.3 — Inserção do Mais Custoso Primeiro.

    Ordena L UMA ÚNICA VEZ por custo de reinserção na melhor posição
    (decrescente) e insere os mais caros primeiro. A ordenação não é refeita
    após cada inserção (fiel ao artigo).
    """
    base = avaliador.avaliar(sol).objetivo
    custo_reinsercao: Dict[str, float] = {}
    pendentes = [i for i in ids_pendentes if not sol.esta_alocada(i) and i in aula_por_id]

    for id_a in pendentes:
        res = _melhor_insercao(
            sol=sol,
            problema=problema,
            aula=aula_por_id[id_a],
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            objetivo_base=base,
        )
        # Aulas sem posição viável recebem custo -inf para irem ao fim da fila.
        custo_reinsercao[id_a] = res[0] if res is not None else -math.inf

    ordem = sorted(pendentes, key=lambda x: (-custo_reinsercao[x], x))

    inseridas: List[str] = []
    for id_a in ordem:
        if sol.esta_alocada(id_a):
            continue
        base_atual = avaliador.avaliar(sol).objetivo
        res = _melhor_insercao(
            sol=sol,
            problema=problema,
            aula=aula_por_id[id_a],
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            objetivo_base=base_atual,
        )
        if res is None:
            continue
        _, op, prof = res
        alocar(sol, problema, aula_por_id[id_a], op.periodo, op.recurso, prof)
        inseridas.append(id_a)

    return inseridas


def _aplicar_repair(
    *,
    operador: _Operador,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    ids_removidas: Sequence[str],
    checar_regras_de_dominio: bool,
    k_regret: int,
) -> Tuple[List[str], int]:
    # Pendentes = aulas removidas pela destruição + aulas que já estavam fora.
    ids_pendentes = sorted(set(list(ids_removidas) + _ids_nao_alocados(aulas, sol)))
    nome = operador.nome
    if nome == "insercao_gulosa":
        inseridas = _repair_gulosa(
            sol=sol,
            problema=problema,
            ids_pendentes=ids_pendentes,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    elif nome == "insercao_arrependimento":
        inseridas = _repair_arrependimento(
            sol=sol,
            problema=problema,
            ids_pendentes=ids_pendentes,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
            k_regret=k_regret,
        )
    elif nome == "insercao_mais_custoso":
        inseridas = _repair_mais_custoso(
            sol=sol,
            problema=problema,
            ids_pendentes=ids_pendentes,
            aula_por_id=aula_por_id,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    else:
        raise ValueError(f"Operador repair SBPO desconhecido: {nome}")
    return inseridas, len(ids_pendentes)


# ======================================================================
# Utilidades de estado da solução
# ======================================================================


def _copiar_estado_para(destino: Solucao, origem: Solucao) -> None:
    destino.alocacoes = origem.alocacoes
    destino.ocupado_recurso = origem.ocupado_recurso
    destino.ocupado_professor = origem.ocupado_professor
    destino.ocupado_curriculo = origem.ocupado_curriculo
    destino.ocupado_curso = origem.ocupado_curso


def _registrar_ops_no_collector(
    operator_metrics: Optional[OperatorMetricsCollector],
    operadores: Sequence[_Operador],
) -> None:
    if operator_metrics is None:
        return
    for op in operadores:
        variante = DESTROY_VARIANTE if op.tipo == "destroy" else REPAIR_VARIANTE
        operator_metrics.registrar_operador(op.nome, variante, op.descricao)


def _estatisticas(operadores_destroy, operadores_repair) -> List[ALNSOperatorStat]:
    linhas: List[ALNSOperatorStat] = []
    for op in list(operadores_destroy) + list(operadores_repair):
        linhas.append(
            ALNSOperatorStat(
                tipo_operador=op.tipo,
                nome_operador=op.nome,
                vezes_usado=op.vezes_usado,
                melhorias=op.melhorias,
                aceitos=op.aceitos,
                peso_final=round(op.peso, 6),
            )
        )
    return linhas


# ======================================================================
# Laço principal — ALNS do artigo SBPO 2024
# ======================================================================


def alns_sbpo_search(
    sol: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    cache: HardCache,
    *,
    # ── Simulated Annealing (artigo, Tabela 2) ───────────────────────────
    temperatura_inicial: float = 300.0,  # T_i
    temperatura_final: float = 0.0015,  # T_f
    taxa_resfriamento: float = 0.985,  # beta
    iters_por_ciclo: int = 500,  # eta — iters por nível de temperatura
    # ── Pontuação adaptativa (artigo) ────────────────────────────────────
    sigma1: float = 50.0,  # melhorou o best global
    sigma2: float = 10.0,  # melhorou a corrente (mas não o best)
    sigma3: float = 7.0,  # piorou mas foi aceita pelo SA
    tamanho_segmento: int = 50,  # phi — periodicidade da atualização de pesos
    reaction_factor: float = 0.10,  # r da média ponderada
    peso_minimo: float = 0.0,
    # ── Destruição/Reconstrução ──────────────────────────────────────────
    fracao_destroy: float = 0.20,  # lambda (artigo usa 0.40; ver config)
    minimo_destroy: int = 2,
    worst_sample_size: int = 20,
    k_regret: int = 2,
    # ── Aceitação / penalidade ───────────────────────────────────────────
    penalidade_nao_alocada: float = 1000.0,
    # ── Parada (1ª modificação do artigo: por TEMPO) ─────────────────────
    tempo_max_s: Optional[float] = 60.0,  # omega_MAX
    iters: Optional[int] = None,  # limite-teto opcional de iterações
    max_iters_sem_melhoria: Optional[int] = None,
    # ── Runtime ──────────────────────────────────────────────────────────
    checar_regras_de_dominio: bool = True,
    debug: bool = False,
    debug_intervalo: int = 50,
    rng: Optional[random.Random] = None,
    operator_metrics: Optional[OperatorMetricsCollector] = None,
) -> ResultadoALNS:
    """
    ALNS fiel ao artigo SBPO 2024 (Inácio et al.) adaptado ao timetabling.

    Assinatura posicional idêntica a ``alns_search`` e retorno
    ``ResultadoALNS`` — drop-in para o runner. Ver docstring do módulo para
    a descrição completa do algoritmo e das adaptações.

    A solução ``sol`` é modificada in-place: ao final contém o best global
    (S*), restaurado como na Busca Tabu e no ALNS atual.
    """
    rng = rng or random.Random()
    aula_por_id = {a.id_aula: a for a in aulas}
    total_aulas = len(aulas)
    ppd = problema.horarios_por_dia  # noqa: F841 (mantido p/ legibilidade/depuração)

    operadores_destroy = [
        _Operador(tipo="destroy", nome=n, descricao=DESCRICOES_DESTROY_SBPO[n])
        for n in DESTROY_OPS_SBPO
    ]
    operadores_repair = [
        _Operador(tipo="repair", nome=n, descricao=DESCRICOES_REPAIR_SBPO[n])
        for n in REPAIR_OPS_SBPO
    ]
    _registrar_ops_no_collector(operator_metrics, operadores_destroy)
    _registrar_ops_no_collector(operator_metrics, operadores_repair)

    def _score(s: Solucao, aval: ResultadoAvaliacao) -> float:
        return _pontuacao_aceitacao(
            avaliacao=aval,
            sol=s,
            total_aulas=total_aulas,
            penalidade_nao_alocada=penalidade_nao_alocada,
        )

    aval_atual = avaliador.avaliar(sol)
    score_atual = _score(sol, aval_atual)

    aval_inicial = aval_atual
    best_global = aval_atual
    best_score = score_atual
    best_sol = copy.deepcopy(sol)

    trajetoria = TrajetoriaALNS()
    melhorias_best_global = 0
    melhorias_corrente = 0
    movimentos_aceitos = 0
    iteracoes_executadas = 0
    iters_sem_melhora_best = 0
    n_reheats = 0
    n_inviaveis_geradas = 0
    n_inviaveis_aceitas = 0

    temperatura = max(temperatura_inicial, temperatura_final)
    j_segmento = 0
    t_inicio = time.perf_counter()

    def _orcamento_esgotado() -> bool:
        if tempo_max_s is not None and (time.perf_counter() - t_inicio) >= tempo_max_s:
            return True
        if iters is not None and iteracoes_executadas >= iters:
            return True
        if max_iters_sem_melhoria is not None and iters_sem_melhora_best >= max_iters_sem_melhoria:
            return True
        return False

    # ── Laço externo: resfriamento + restart de temperatura ──────────────
    while not _orcamento_esgotado():
        for _ in range(iters_por_ciclo):
            if _orcamento_esgotado():
                break

            iteracoes_executadas += 1
            objetivo_antes = aval_atual.objetivo

            op_destroy = _roleta(rng, operadores_destroy)
            op_repair = _roleta(rng, operadores_repair)
            op_destroy.vezes_usado += 1
            op_repair.vezes_usado += 1

            # Opera sobre uma cópia: S_atual só muda se a candidata for aceita.
            sol_cand = copy.deepcopy(sol)
            qtd_alocadas = sol_cand.total_alocadas()
            if qtd_alocadas == 0:
                break

            k = max(minimo_destroy, int(round(qtd_alocadas * fracao_destroy)))
            k = min(k, qtd_alocadas)

            t0_d = time.perf_counter()
            ids_removidas = _aplicar_destroy(
                operador=op_destroy,
                sol=sol_cand,
                problema=problema,
                aula_por_id=aula_por_id,
                avaliador=avaliador,
                k=k,
                rng=rng,
                worst_sample_size=worst_sample_size,
            )
            dur_d = time.perf_counter() - t0_d

            t0_r = time.perf_counter()
            ids_inseridas, total_pendentes = _aplicar_repair(
                operador=op_repair,
                sol=sol_cand,
                problema=problema,
                aulas=aulas,
                aula_por_id=aula_por_id,
                doms=doms,
                avaliador=avaliador,
                cache=cache,
                ids_removidas=ids_removidas,
                checar_regras_de_dominio=checar_regras_de_dominio,
                k_regret=k_regret,
            )
            dur_r = time.perf_counter() - t0_r

            aval_cand = avaliador.avaliar(sol_cand)
            score_cand = _score(sol_cand, aval_cand)

            if operator_metrics is not None:
                operator_metrics.registrar_tentativa(
                    nome_operador=op_destroy.nome,
                    variante=DESTROY_VARIANTE,
                    descricao_curta=op_destroy.descricao,
                    viavel=bool(ids_removidas),
                    duracao_s=dur_d,
                    objetivo_antes=objetivo_antes,
                    objetivo_depois=aval_cand.objetivo,
                    observacoes=f"removidas={len(ids_removidas)}",
                )
                operator_metrics.registrar_tentativa(
                    nome_operador=op_repair.nome,
                    variante=REPAIR_VARIANTE,
                    descricao_curta=op_repair.descricao,
                    viavel=(len(ids_inseridas) > 0 or total_pendentes == 0),
                    duracao_s=dur_r,
                    objetivo_antes=objetivo_antes,
                    objetivo_depois=aval_cand.objetivo,
                    observacoes=f"pendentes={total_pendentes}; inseridas={len(ids_inseridas)}",
                )

            # ── Critério de aceitação e pontuação (Algoritmo 1) ──────────
            recompensa = 0.0
            aceito = False
            melhorou_global = False

            if score_cand < score_atual - 1e-9:  # f(S') < f(S_atual)
                aceito = True
                if score_cand < best_score - 1e-9:  # f(S') < f(S*)
                    recompensa = sigma1
                    melhorou_global = True
                else:
                    recompensa = sigma2
                melhorias_corrente += 1
                op_destroy.melhorias += 1
                op_repair.melhorias += 1
            else:
                delta = score_cand - score_atual
                t_base = max(temperatura, temperatura_final)
                prob = math.exp(-delta / t_base) if delta > 0.0 and t_base > 0.0 else 1.0
                if rng.random() < prob:  # aceita piora pelo SA
                    aceito = True
                    recompensa = sigma3

            if aceito:
                _copiar_estado_para(sol, sol_cand)
                aval_atual = aval_cand
                score_atual = score_cand
                movimentos_aceitos += 1
                op_destroy.aceitos += 1
                op_repair.aceitos += 1
                if melhorou_global:
                    best_global = aval_cand
                    best_score = score_cand
                    best_sol = copy.deepcopy(sol_cand)
                    melhorias_best_global += 1
                    iters_sem_melhora_best = 0
                else:
                    iters_sem_melhora_best += 1
            else:
                iters_sem_melhora_best += 1

            # Contadores de inviabilidade (aulas não alocadas na candidata)
            nao_alocadas_cand = total_aulas - sol_cand.total_alocadas()
            if nao_alocadas_cand > 0:
                n_inviaveis_geradas += 1
                if aceito:
                    n_inviaveis_aceitas += 1

            # ── Acúmulo do score e atualização de pesos a cada φ ─────────
            op_destroy.pi_segmento += recompensa
            op_repair.pi_segmento += recompensa
            op_destroy.theta_segmento += 1
            op_repair.theta_segmento += 1
            j_segmento += 1
            if j_segmento >= tamanho_segmento:
                j_segmento = 0
                _atualizar_pesos_segmento(
                    operadores_destroy,
                    reaction_factor=reaction_factor,
                    peso_minimo=peso_minimo,
                )
                _atualizar_pesos_segmento(
                    operadores_repair,
                    reaction_factor=reaction_factor,
                    peso_minimo=peso_minimo,
                )

            # ── Trajetória ───────────────────────────────────────────────
            nao_alocadas_corrente = total_aulas - sol.total_alocadas()
            trajetoria.iteracoes.append(iteracoes_executadas)
            trajetoria.fo_corrente.append(aval_atual.objetivo)
            trajetoria.fo_best_global.append(best_global.objetivo)
            trajetoria.temperatura.append(temperatura)
            trajetoria.destroy_limit.append(int(k))
            trajetoria.penalidade_inviavel.append(float(penalidade_nao_alocada))
            trajetoria.n_aulas_inviaveis.append(nao_alocadas_corrente)
            trajetoria.aceito.append(bool(aceito))
            trajetoria.operador_destroy.append(op_destroy.nome)
            trajetoria.operador_repair.append(op_repair.nome)
            trajetoria.n_removidas.append(len(ids_removidas))
            trajetoria.n_inseridas.append(len(ids_inseridas))

            if debug and (
                iteracoes_executadas == 1
                or iteracoes_executadas % debug_intervalo == 0
                or melhorou_global
            ):
                logger.info(
                    f"[ALNS-SBPO] it={iteracoes_executadas} "
                    f"obj={aval_atual.objetivo:.4f} best={best_global.objetivo:.4f} "
                    f"T={temperatura:.4f} nao_alocadas={nao_alocadas_corrente} aceito={aceito}"
                )

        # Fim do ciclo de η iterações: resfria e, se atingir T_f, reinicia em T_i.
        temperatura = temperatura * taxa_resfriamento
        if temperatura < temperatura_final:
            temperatura = temperatura_inicial
            n_reheats += 1
            if debug:
                logger.info(f"[ALNS-SBPO] RESTART de temperatura -> T_i={temperatura_inicial}")

    # ── Restauração do best global (como na Tabu e no ALNS atual) ────────
    _copiar_estado_para(sol, best_sol)
    aval_final = avaliador.avaliar(sol)

    if debug:
        logger.info(
            f"[ALNS-SBPO] fim: iters={iteracoes_executadas} "
            f"FO_inicial={aval_inicial.objetivo:.4f} FO_final={aval_final.objetivo:.4f} "
            f"aceitos={movimentos_aceitos} melhorias_best={melhorias_best_global} reheats={n_reheats}"
        )

    return ResultadoALNS(
        avaliacao_inicial=aval_inicial,
        avaliacao_final=aval_final,
        avaliacao_best_global=best_global,
        iteracoes=iteracoes_executadas,
        melhorias_best_global=melhorias_best_global,
        melhorias_corrente=melhorias_corrente,
        movimentos_aceitos=movimentos_aceitos,
        estatisticas_operadores=_estatisticas(operadores_destroy, operadores_repair),
        trajetoria=trajetoria,
        n_reheats=n_reheats,
        n_inviaveis_geradas=n_inviaveis_geradas,
        n_inviaveis_aceitas=n_inviaveis_aceitas,
        eventos_reheat=[],
    )
