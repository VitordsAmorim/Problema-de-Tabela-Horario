"""
timetable.solver.alns_kiefer.repair
===================================

Operadores de reparo do ALNS de Kiefer et al. (2017), Seção 3.3.

Implementa:
    - 2-stage operators (Algoritmo 4 do artigo):
        * 2stage_best, 2stage_mean
        * 2stage_best_noise, 2stage_mean_noise
      Atribui aulas a períodos primeiro e a salas em segundo estágio.
    - 1-stage operators (Algoritmo 5):
        * greedy, regret (5-regret)
        * greedy_noise, regret_noise
      Atribui período e sala simultaneamente.

Regras de prioridade no 2-stage:
    - SD (saturation degree) — Brélaz (1979)
    - LD (largest degree) — Broder (1964)
    - random — Carter et al. (1996)

Atribuição de salas no 2-stage:
    - greatest — sala maior primeiro
    - match — sala menor primeiro

Adaptação ao projeto:
    O artigo usa custo de inserção baseado em RoomCapacity, RoomStability,
    MinWorkingDays e IsolatedLectures. Aqui usamos delta da FO completa
    do projeto (Avaliador.avaliar(sol).objetivo), o que é mais geral
    porém computacionalmente mais caro. O efeito é equivalente: cada
    operador busca minimizar a contribuição soft incremental.
"""
from __future__ import annotations

import random
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

from timetable.constraints.hard_checks import violacoes_hard
from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao
from timetable.evaluation.avaliador import Avaliador
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import alocar, desalocar
from timetable.solution.solucao import Solucao
from timetable.solver.candidatos import candidatos_ordenados


# ---------------------------------------------------------------------
# Filtragem de candidatos viáveis (hard)
# ---------------------------------------------------------------------

def _candidatos_viaveis(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    checar_regras_de_dominio: bool,
) -> List[Tuple[OpcaoAlocacao, str]]:
    out: List[Tuple[OpcaoAlocacao, str]] = []
    for op, prof in candidatos_ordenados(problema, aula, doms.get(aula.id_aula, [])):
        erros = violacoes_hard(
            sol=sol,
            problema=problema,
            aula=aula,
            slot=op.slot,
            recurso=op.recurso,
            professor=prof,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not erros:
            out.append((op, prof))
    return out


def _custo_insercao(
    *,
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    op: OpcaoAlocacao,
    prof: str,
    avaliador: Avaliador,
    objetivo_atual: float,
) -> float:
    """
    Custo incremental de inserir (aula, op, prof). Implementação
    genérica que mede delta da FO completa.
    """
    alocar(sol, problema, aula, op.slot, op.recurso, prof)
    novo = avaliador.avaliar(sol).objetivo
    desalocar(sol, problema, aula)
    return novo - objetivo_atual


# =====================================================================
# Regras de prioridade (Brélaz 1979, Broder 1964, Carter et al. 1996)
# =====================================================================

def _prioridade_SD(
    aula: Aula,
    sol: Solucao,
    problema: Problema,
    doms: Dict[str, List[OpcaoAlocacao]],
) -> int:
    """Saturation degree: −(número de períodos disponíveis livres)."""
    opcoes = doms.get(aula.id_aula, [])
    if not opcoes:
        return 0
    pers_livres = set()
    for op in opcoes:
        t = op.slot.id_global(problema.periodos_por_dia)
        if (t, op.recurso.codigo) in sol.ocupado_recurso:
            continue
        pers_livres.add(t)
    return -len(pers_livres)


def _prioridade_LD(aula: Aula) -> int:
    """Largest degree: número de conflitos potenciais (currículos + professores)."""
    return len(aula.curriculos) + len(aula.professores)


def _prioridade(
    *,
    regra: str,
    aula: Aula,
    sol: Solucao,
    problema: Problema,
    doms: Dict[str, List[OpcaoAlocacao]],
    rng: random.Random,
    noise: int,
) -> float:
    """Calcula prioridade conforme a regra, com ruído ν."""
    if regra == "SD":
        base = _prioridade_SD(aula, sol, problema, doms)
    elif regra == "LD":
        base = _prioridade_LD(aula)
    elif regra == "random":
        base = 0
    else:
        raise ValueError(f"Regra de prioridade desconhecida: {regra!r}")

    if noise > 0:
        base += rng.randint(-noise, noise)
    return base


# =====================================================================
# 2-stage operators — Algoritmo 4 do artigo
# =====================================================================

def _atribuir_periodo(
    *,
    aulas_a_inserir: Sequence[Aula],
    sol: Solucao,
    problema: Problema,
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    rng: random.Random,
    regra_prioridade: str,
    modo_avaliacao: str,    # "best" ou "mean"
    eta: float,
    noise_prioridade: int,
    noise_insercao: float,
    p_max: float,
    checar_regras_de_dominio: bool,
) -> Tuple[List[str], List[str]]:
    """
    Primeira fase do 2-stage: atribui aulas a períodos (sem fixar a sala).
    Retorna (ids_inseridas, ids_pendentes).
    """
    pendentes = list(aulas_a_inserir)
    pendentes.sort(
        key=lambda a: _prioridade(
            regra=regra_prioridade,
            aula=a,
            sol=sol,
            problema=problema,
            doms=doms,
            rng=rng,
            noise=noise_prioridade,
        ),
        reverse=True,
    )

    inseridas: List[str] = []
    base_obj = avaliador.avaliar(sol).objetivo

    for aula in pendentes:
        if sol.esta_alocada(aula.id_aula):
            continue

        candidatos = _candidatos_viaveis(
            sol=sol,
            problema=problema,
            aula=aula,
            doms=doms,
            cache=cache,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
        if not candidatos:
            continue

        melhor: Optional[Tuple[OpcaoAlocacao, str]] = None
        melhor_custo = float("inf")

        for op, prof in candidatos:
            custo = _custo_insercao(
                sol=sol,
                problema=problema,
                aula=aula,
                op=op,
                prof=prof,
                avaliador=avaliador,
                objetivo_atual=base_obj,
            )

            # 2-stage mean: limita penalidade a partir da utilização média
            if modo_avaliacao == "mean":
                custo = custo / eta  # suaviza penalidades altas

            # Ruído μ · p_max
            if noise_insercao > 0:
                ruido = rng.uniform(
                    -noise_insercao * p_max, noise_insercao * p_max
                )
                custo += ruido

            if custo < melhor_custo:
                melhor_custo = custo
                melhor = (op, prof)

        if melhor is None:
            continue
        op, prof = melhor
        alocar(sol, problema, aula, op.slot, op.recurso, prof)
        inseridas.append(aula.id_aula)
        base_obj = avaliador.avaliar(sol).objetivo

    pendentes_ids = [a.id_aula for a in aulas_a_inserir if not sol.esta_alocada(a.id_aula)]
    return inseridas, pendentes_ids


def _atribuir_sala(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    regra_sala: str,
    checar_regras_de_dominio: bool,
) -> None:
    """
    Segundo estágio: para cada aula já alocada, tenta MELHORAR a
    atribuição de sala (mantendo o período). Adaptação ao projeto.

    No artigo, o segundo estágio "termina" a alocação (na primeira fase,
    só o período foi escolhido). No nosso modelo, a função `alocar` já
    exige sala, então o segundo estágio aqui é um **refinamento de sala**
    com mesma semântica conceitual.

    Regras:
        - greatest: prefere salas maiores (mantém salas pequenas para cursos pequenos)
        - match: prefere salas menores (alocação justa).
    """
    # Itera por período (em ordem aleatória para "match")
    for id_aula, al in list(sol.alocacoes.items()):
        aula = aula_por_id[id_aula]
        slot = al.slot
        prof = al.professor

        # Candidatos de sala no mesmo período
        candidatos = [
            op for op in doms.get(id_aula, [])
            if op.slot.dia == slot.dia and op.slot.periodo == slot.periodo
            and op.recurso.codigo != al.recurso.codigo
        ]

        if not candidatos:
            continue

        # Avaliar swap: desaloca, testa cada sala, mantém a melhor
        desalocar(sol, problema, aula)
        candidatos_validos: List[Tuple[OpcaoAlocacao, float]] = []
        for op in candidatos:
            erros = violacoes_hard(
                sol=sol, problema=problema, aula=aula,
                slot=op.slot, recurso=op.recurso, professor=prof,
                cache=cache, checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if erros:
                continue
            alocar(sol, problema, aula, op.slot, op.recurso, prof)
            custo = avaliador.avaliar(sol).objetivo
            desalocar(sol, problema, aula)
            candidatos_validos.append((op, custo))

        if not candidatos_validos:
            # Restaura alocação original
            alocar(sol, problema, aula, al.slot, al.recurso, al.professor)
            continue

        # Empate: aplica regra de tamanho
        candidatos_validos.sort(
            key=lambda x: (
                x[1],
                -x[0].recurso.capacidade if regra_sala == "greatest" else x[0].recurso.capacidade,
            )
        )

        # Inclui também a original como candidata para não piorar
        alocar(sol, problema, aula, al.slot, al.recurso, al.professor)
        custo_original = avaliador.avaliar(sol).objetivo
        desalocar(sol, problema, aula)

        melhor_op, melhor_custo = candidatos_validos[0]
        if melhor_custo + 1e-9 < custo_original:
            alocar(sol, problema, aula, melhor_op.slot, melhor_op.recurso, prof)
        else:
            alocar(sol, problema, aula, al.slot, al.recurso, al.professor)


def repair_2stage(
    *,
    sol: Solucao,
    problema: Problema,
    aulas_a_inserir: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    rng: random.Random,
    regras_prioridade: Sequence[str],
    regras_sala: Sequence[str],
    modo_avaliacao: str,
    com_ruido: bool,
    eta: float,
    noise_prioridade: int,
    noise_insercao: float,
    p_max: float,
    checar_regras_de_dominio: bool,
) -> List[str]:
    """
    Algoritmo 4: 2-stage repair.
    Sorteia regra de prioridade e regra de sala por roleta uniforme.
    """
    regra_prio = rng.choice(list(regras_prioridade))
    regra_sala = rng.choice(list(regras_sala))

    inseridas, _ = _atribuir_periodo(
        aulas_a_inserir=aulas_a_inserir,
        sol=sol,
        problema=problema,
        doms=doms,
        cache=cache,
        avaliador=avaliador,
        rng=rng,
        regra_prioridade=regra_prio,
        modo_avaliacao=modo_avaliacao,
        eta=eta,
        noise_prioridade=noise_prioridade if com_ruido else 0,
        noise_insercao=noise_insercao if com_ruido else 0.0,
        p_max=p_max,
        checar_regras_de_dominio=checar_regras_de_dominio,
    )

    _atribuir_sala(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        doms=doms,
        cache=cache,
        avaliador=avaliador,
        regra_sala=regra_sala,
        checar_regras_de_dominio=checar_regras_de_dominio,
    )

    return inseridas


# =====================================================================
# 1-stage operators — Algoritmo 5
# =====================================================================

def repair_greedy(
    *,
    sol: Solucao,
    problema: Problema,
    aulas_a_inserir: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    rng: random.Random,
    com_ruido: bool,
    noise_insercao: float,
    p_max: float,
    checar_regras_de_dominio: bool,
) -> List[str]:
    """
    Greedy 1-stage: a cada passo, escolhe o (aula, op, prof) de menor
    custo de inserção sobre todos os candidatos pendentes.
    """
    pendentes = {a.id_aula: a for a in aulas_a_inserir if not sol.esta_alocada(a.id_aula)}
    inseridas: List[str] = []
    base_obj = avaliador.avaliar(sol).objetivo

    while pendentes:
        melhor_id: Optional[str] = None
        melhor_op: Optional[OpcaoAlocacao] = None
        melhor_prof: Optional[str] = None
        melhor_custo = float("inf")

        for id_a, aula in pendentes.items():
            candidatos = _candidatos_viaveis(
                sol=sol, problema=problema, aula=aula, doms=doms,
                cache=cache, checar_regras_de_dominio=checar_regras_de_dominio,
            )
            for op, prof in candidatos:
                custo = _custo_insercao(
                    sol=sol, problema=problema, aula=aula, op=op, prof=prof,
                    avaliador=avaliador, objetivo_atual=base_obj,
                )
                if com_ruido and noise_insercao > 0:
                    custo += rng.uniform(-noise_insercao * p_max, noise_insercao * p_max)
                if custo < melhor_custo:
                    melhor_custo = custo
                    melhor_id = id_a
                    melhor_op = op
                    melhor_prof = prof

        if melhor_id is None or melhor_op is None or melhor_prof is None:
            break

        aula = pendentes.pop(melhor_id)
        alocar(sol, problema, aula, melhor_op.slot, melhor_op.recurso, melhor_prof)
        inseridas.append(melhor_id)
        base_obj = avaliador.avaliar(sol).objetivo

    return inseridas


def repair_regret(
    *,
    sol: Solucao,
    problema: Problema,
    aulas_a_inserir: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    rng: random.Random,
    k_regret: int,
    com_ruido: bool,
    noise_insercao: float,
    p_max: float,
    checar_regras_de_dominio: bool,
) -> List[str]:
    """
    k-regret repair (k = 5 por padrão, como no artigo).

    Regret(a) = Σ_{i=2..k} (custo_i - custo_1).
    A cada passo escolhe a aula de MAIOR regret e a insere em sua melhor posição.
    """
    pendentes = {a.id_aula: a for a in aulas_a_inserir if not sol.esta_alocada(a.id_aula)}
    inseridas: List[str] = []

    while pendentes:
        base_obj = avaliador.avaliar(sol).objetivo
        melhor_id: Optional[str] = None
        melhor_op: Optional[OpcaoAlocacao] = None
        melhor_prof: Optional[str] = None
        maior_regret = -float("inf")

        for id_a, aula in pendentes.items():
            candidatos = _candidatos_viaveis(
                sol=sol, problema=problema, aula=aula, doms=doms,
                cache=cache, checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if not candidatos:
                continue

            custos: List[Tuple[float, OpcaoAlocacao, str]] = []
            for op, prof in candidatos:
                custo = _custo_insercao(
                    sol=sol, problema=problema, aula=aula, op=op, prof=prof,
                    avaliador=avaliador, objetivo_atual=base_obj,
                )
                if com_ruido and noise_insercao > 0:
                    custo += rng.uniform(-noise_insercao * p_max, noise_insercao * p_max)
                custos.append((custo, op, prof))

            custos.sort(key=lambda x: x[0])
            n_disponiveis = len(custos)

            # Se há menos de k alternativas: penaliza com p_max para cada faltante
            regret = 0.0
            for i in range(1, k_regret):
                if i < n_disponiveis:
                    regret += custos[i][0] - custos[0][0]
                else:
                    regret += p_max

            if regret > maior_regret:
                maior_regret = regret
                melhor_id = id_a
                melhor_op = custos[0][1]
                melhor_prof = custos[0][2]

        if melhor_id is None or melhor_op is None or melhor_prof is None:
            break

        aula = pendentes.pop(melhor_id)
        alocar(sol, problema, aula, melhor_op.slot, melhor_op.recurso, melhor_prof)
        inseridas.append(melhor_id)

    return inseridas


# =====================================================================
# Despachante
# =====================================================================

REPAIR_OPERADORES = (
    "2stage_best",
    "2stage_mean",
    "2stage_best_noise",
    "2stage_mean_noise",
    "greedy",
    "regret",
    "greedy_noise",
    "regret_noise",
)


def aplicar_repair(
    nome: str,
    *,
    sol: Solucao,
    problema: Problema,
    aulas_a_inserir: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    avaliador: Avaliador,
    rng: random.Random,
    regras_prioridade: Sequence[str],
    regras_sala: Sequence[str],
    eta: float,
    noise_prioridade: int,
    noise_insercao: float,
    p_max: float,
    k_regret: int,
    checar_regras_de_dominio: bool,
) -> List[str]:
    """Despachante de operadores de reparo (Algoritmo 4 e 5)."""
    if nome == "2stage_best":
        return repair_2stage(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, regras_prioridade=regras_prioridade, regras_sala=regras_sala,
            modo_avaliacao="best", com_ruido=False,
            eta=eta, noise_prioridade=noise_prioridade,
            noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "2stage_mean":
        return repair_2stage(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, regras_prioridade=regras_prioridade, regras_sala=regras_sala,
            modo_avaliacao="mean", com_ruido=False,
            eta=eta, noise_prioridade=noise_prioridade,
            noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "2stage_best_noise":
        return repair_2stage(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, regras_prioridade=regras_prioridade, regras_sala=regras_sala,
            modo_avaliacao="best", com_ruido=True,
            eta=eta, noise_prioridade=noise_prioridade,
            noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "2stage_mean_noise":
        return repair_2stage(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, regras_prioridade=regras_prioridade, regras_sala=regras_sala,
            modo_avaliacao="mean", com_ruido=True,
            eta=eta, noise_prioridade=noise_prioridade,
            noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "greedy":
        return repair_greedy(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, com_ruido=False, noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "greedy_noise":
        return repair_greedy(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, com_ruido=True, noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "regret":
        return repair_regret(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, k_regret=k_regret, com_ruido=False,
            noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )
    if nome == "regret_noise":
        return repair_regret(
            sol=sol, problema=problema, aulas_a_inserir=aulas_a_inserir,
            aula_por_id=aula_por_id, doms=doms, cache=cache, avaliador=avaliador,
            rng=rng, k_regret=k_regret, com_ruido=True,
            noise_insercao=noise_insercao, p_max=p_max,
            checar_regras_de_dominio=checar_regras_de_dominio,
        )

    raise ValueError(f"Operador de reparo desconhecido: {nome!r}")
