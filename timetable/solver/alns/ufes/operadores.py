"""Despachante destrutivo e auxiliares preservados do ALNS UFES."""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Sequence, Tuple

from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Solucao

from .catalogo import _OperatorState
from .destrutivos import aplicar_destroy as _aplicar_destroy_ext
from .reparacao import _ids_nao_alocados, _ordenar_aulas_para_reparo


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


def _escolher_por_roleta(
    rng: random.Random, operadores: Sequence[_OperatorState]
) -> _OperatorState:
    """Sorteia proporcionalmente aos pesos não negativos; sem peso, usa escolha uniforme."""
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
    """Combina peso anterior e recompensa pela taxa de reação, preservando o piso."""
    operador.peso = max(
        peso_minimo,
        (1.0 - reaction_factor) * operador.peso + reaction_factor * recompensa,
    )


def _remover_ids(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    ids_remover: Sequence[str],
) -> List[str]:
    """Desaloca as aulas encontradas e devolve somente os identificadores efetivamente removidos."""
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
    """Remove uma amostra sem reposição de até k aulas alocadas."""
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
    """Amostra aulas e remove as que mais reduzem a FO quando retiradas temporariamente."""
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    base_objetivo = avaliador.avaliar_soft(sol)[0]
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
        objetivo_sem_aula = avaliador.avaliar_soft(sol)[0]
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
    """Prioriza aulas que bloqueiam opções dos faltantes; sem faltantes, usa remoção aleatória."""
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
