"""Reparos UFES: inserção, ruído e prioridades, sem controle do laço ALNS."""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

from timetable.problems.ufes.constraints.hard_checks import violacoes_hard
from timetable.problems.ufes.constraints.hard_preprocess import HardCache
from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.solver.construtivos.ufes.candidatos import candidatos_ordenados

from .catalogo import _OperatorState


def _ids_nao_alocados(aulas: Sequence[Aula], sol: Solucao) -> List[str]:
    return [aula.id_aula for aula in aulas if not sol.esta_alocada(aula.id_aula)]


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
                sol=sol,
                problema=problema,
                aula=aula,
                op=op,
                professor=professor,
                avaliador=avaliador,
                objetivo_base=0.0,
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
    """Delta de inserção; o modo incremental não modifica a solução."""
    incremental = getattr(avaliador, "insercao_incremental", None)
    if incremental is not None:
        # Calculo a FO que a grade teria após esta inserção, atualizando apenas as
        # contagens afetadas. Subtraio a FO de partida para saber quanto muda a soma.
        return (
            incremental.objetivo_insercao(sol, aula, op.periodo, op.recurso, professor)
            - objetivo_base
        )
    # Sem o cálculo incremental, experimento a alocação e desfaço-a após medir a FO.
    alocar(sol, problema, aula, op.periodo, op.recurso, professor)
    try:
        novo = avaliador.avaliar_soft(sol)[0]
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

        base = avaliador.avaliar_soft(sol)[0]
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
        base = avaliador.avaliar_soft(sol)[0]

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

        base = avaliador.avaliar_soft(sol)[0]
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
        aula_alocada = aula_por_id.get(id_a)
        if aula_alocada is None:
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

        fo_atual = avaliador.avaliar_soft(sol)[0]
        melhor_alt: Optional[Timeslot] = None
        melhor_alt_custo = fo_atual

        # Desaloca a aula ANTES da checagem hard das alternativas: com a
        # propria aula ainda alocada, o professor/curriculo dela ocupam o
        # (dia, horario) e toda alternativa seria descartada por
        # autoconflito (bug historico que anulava o estagio 2).
        desalocar(sol, problema, aula_alocada)
        for op in candidatos_outra_sala:
            erros = violacoes_hard(
                sol=sol,
                problema=problema,
                aula=aula_alocada,
                periodo=op.periodo,
                recurso=op.recurso,
                professor=al.professor,
                cache=cache,
                checar_regras_de_dominio=checar_regras_de_dominio,
            )
            if erros:
                continue
            f_alt = _custo_insercao_alns(
                sol=sol,
                problema=problema,
                aula=aula_alocada,
                op=op,
                professor=al.professor,
                avaliador=avaliador,
                objetivo_base=0.0,
            )
            if f_alt + 1e-9 < melhor_alt_custo:
                melhor_alt_custo = f_alt
                melhor_alt = op

        # Aplica a melhor troca encontrada; sem melhora, restaura a original.
        destino = melhor_alt if melhor_alt is not None else al
        alocar(sol, problema, aula_alocada, destino.periodo, destino.recurso, al.professor)

    return inseridas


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
        from timetable.solver.alns.ufes.reparos import repair_sobrecarga_professor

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
        from timetable.solver.alns.ufes.reparos import repair_compactacao_curriculo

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
        from timetable.solver.alns.ufes.reparos import repair_janelas_professor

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
        from timetable.solver.alns.ufes.reparos import repair_optativas_turno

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
