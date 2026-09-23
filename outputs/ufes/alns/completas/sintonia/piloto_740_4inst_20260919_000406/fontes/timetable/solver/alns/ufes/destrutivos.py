"""
timetable.solver.alns.ufes.destrutivos
=================================

Módulo único contendo TODOS os operadores de destruição do ALNS deste
projeto. Centraliza a manutenção e facilita auditoria experimental.

Convenções de cada operador
---------------------------
1. Toda função recebe ``k`` (número-alvo de aulas a remover) e devolve
   a lista de ``id_aula`` efetivamente removidas.
2. Fixas com sala explícita são protegidas integralmente. Sem sala explícita,
   podem ser removidas após vincular o docente inicial; o reparo mantém
   horário e professor e escolhe somente uma sala admissível.
3. O número de aulas removidas pode ser MENOR que ``k`` quando não
   houver candidatos suficientes (ex.: poucos isolados, currículos
   pequenos). Pode ser MAIOR quando o operador remove em "blocos"
   (ex.: curriculum_destroy remove todas as aulas de um currículo).
4. ``k`` é determinado pelo laço principal a partir de
   ``destroy_limit_decrescente`` ou ``fracao_destroy``: não é decidido
   pelo operador.
5. Onde o artigo usa o parâmetro κ (kappa), Algoritmo 3, Seção 3.2.3:
   replicamos a roleta indexada: idx = ⌊|A|·υ^κ⌋, com κ ≥ 1.

Catálogo de operadores
----------------------
**Do artigo (Kiefer et al. 2017, Seção 3.2):**

1.  ``random_destroy``:               3.2.2, exploração base.
2.  ``worst_destroy``:                3.2.3, aulas com maior impacto na FO (amostra).
3.  ``worst_curso_destroy``,          3.2.3, variante fiel: remove cursos por penalidade.
4.  ``related_destroy``:              3.2.1, relatedness Shaw (1998).
5.  ``random_penalty_destroy``:       3.2.4, entre cursos penalizados.
6.  ``random_period_destroy``:        3.2.5, todas de um (dia, período).
7.  ``room_day_destroy``:             3.2.6, todas de (sala, dia).
8.  ``isolation_capacity_destroy``:   3.2.7, aulas isoladas em currículos.
9.  ``spread_stability_destroy``:     3.2.8, penalidades de spread/sala por curso.
10. ``curriculum_destroy``:           3.2.9, currículos com mais compacidade ruim.
11. ``teacher_destroy``:              3.2.10, todas as aulas de um professor.

**Adaptações ao domínio do projeto (turnos + soft próprias):**

12. ``unassigned_focused_destroy``,   específico: remove bloqueadores de não-alocadas.
13. ``worst_turno_destroy``:          turno (matutino/vesp/noturno) com pior FO.
14. ``janelas_professor_destroy``:    aulas que causam janelas para um professor.
15. ``sobrecarga_professor_destroy``: aulas que contribuem para sobrecarga.
16. ``optativas_turno_destroy``:      optativas alocadas em turno errado.

**Família worst_<soft>_destroy (worst_destroy dirigido a uma soft por vez):**

18. ``worst_estabilidade_sala_destroy``:       worst por aula na soft estabilidade_sala.
19. ``worst_janelas_professor_destroy``:       worst por aula na soft janelas_professor.
20. ``worst_estabilidade_horario_destroy``:    worst por aula na soft estabilidade_horario.
21. ``worst_compactacao_curriculo_destroy``:   worst por aula na soft compactacao_curriculo.
22. ``worst_optativas_turno_destroy``:         worst por aula na soft optativas_turno.
23. ``worst_sobrecarga_professor_destroy``:    worst por aula na soft sobrecarga_professor.

(O `unassigned_focused_destroy` é pré-existente e foi mantido como item
independente porque é central para resolver instâncias com aulas não
alocadas pelo construtivo. Os itens 18-23 compartilham o núcleo
``_worst_por_soft_destroy``: mesma mecânica do `worst_destroy`, mas
ordenando pelo custo de uma única soft.)

Referências
-----------
Kiefer, A., Hartl, R. F., & Schnell, A. (2017). Adaptive large
neighborhood search for the curriculum-based course timetabling problem.
*Annals of Operations Research*, 252(2), 255-282.

Shaw, P. (1998). Using constraint programming and local search methods
to solve vehicle routing problems. *Principles and Practice of
Constraint Programming—CP98*, LNCS 1520, 417-431.
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Sequence, Set, Tuple

from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.evaluation.avaliador import Avaliador
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import desalocar
from timetable.problems.ufes.solution.solucao import Solucao

# =====================================================================
# Utilitários comuns
# =====================================================================


def _eh_removivel(aula: Optional[Aula], sol: Solucao) -> bool:
    """Libera fixas sem sala somente com referência docente preservada."""
    if aula is None:
        return False
    return not aula.eh_fixa or (
        aula.sala_fixa is None and aula.id_aula in sol.professores_fixos
    )


def _ids_alocados_removiveis(sol: Solucao, aula_por_id: Dict[str, Aula]) -> List[str]:
    """Lista ids alocados cuja remoção respeita a política de fixações."""
    return [id_a for id_a in sol.alocacoes if _eh_removivel(aula_por_id.get(id_a), sol)]


def _remover_ids(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    ids_remover: Sequence[str],
) -> List[str]:
    """
    Remove ids elegíveis, preservando fixas com sala explícita.
    Retorna a lista das ids efetivamente removidas.
    """
    removidas: List[str] = []
    for id_aula in ids_remover:
        aula = aula_por_id.get(id_aula)
        if not _eh_removivel(aula, sol):
            continue
        if not sol.esta_alocada(id_aula):
            continue
        desalocar(sol, problema, aula)
        removidas.append(id_aula)
    return removidas


def _sortear_por_kappa(*, rng: random.Random, n_candidatos: int, kappa: float) -> int:
    """
    Seleciona índice em [0, n_candidatos) com probabilidade controlada
    por κ (Seção 3.2.3 do artigo):

        idx = ⌊|A| · υ^κ⌋, υ ∼ U(0, 1)

    κ = 1   → uniforme.
    κ grande → concentra a escolha nos primeiros índices (mais "gulosos").
    """
    if n_candidatos <= 0:
        return 0
    if n_candidatos == 1:
        return 0
    upsilon = rng.random()
    idx = int(n_candidatos * (upsilon ** max(kappa, 1.0)))
    return min(max(idx, 0), n_candidatos - 1)


def _coletar_escalar(valor) -> float:
    """Lê somente o campo contratual penalidade; nunca soma metadados."""
    if isinstance(valor, dict):
        return float(valor.get("penalidade", 0.0))
    return float(valor) if isinstance(valor, (int, float)) else 0.0


def _identificar_turno(problema: Problema, horario: int) -> Optional[str]:
    """
    Identifica a qual turno (nome) um período pertence. Usa
    ``problema.turnos`` como fonte de verdade.
    """
    for nome, faixa in problema.turnos.items():
        if faixa.periodo_inicio <= horario <= faixa.periodo_fim:
            return nome
    return None


# =====================================================================
# 1. random_destroy (Seção 3.2.2)
# =====================================================================


def random_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Remove ``k`` aulas escolhidas uniformemente entre as alocadas
    removíveis (não-fixas). Baseline de exploração, referência do
    artigo: Ropke & Pisinger (2006).

    Regra de k:
        Remove EXATAMENTE ``min(k, n_disponiveis)``. Nunca exceto.

    Quando usar:
        Sempre presente como diversificador. Tende a manter pesos baixos
        em fases de intensificação tardias da busca.
    """
    candidatos = _ids_alocados_removiveis(sol, aula_por_id)
    if not candidatos:
        return []
    n_remover = min(k, len(candidatos))
    escolhidos = rng.sample(candidatos, n_remover)
    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=escolhidos,
    )


# =====================================================================
# 2. worst_destroy (Seção 3.2.3, variante por aula amostrada)
# =====================================================================


def worst_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """
    Variante por AULA do worst removal. Para uma amostra aleatória de
    tamanho ``sample_size``, avalia o delta da FO ao remover cada aula
    individualmente, ordena por melhor impacto e remove as ``k`` que
    causam maior melhoria.

    Diferença em relação ao artigo:
        O artigo opera por CURSO (ver `worst_curso_destroy` abaixo).
        Esta variante é pré-existente no projeto e mantida como
        baseline. É mais barata quando há muitos cursos.

    Regra de k:
        Remove EXATAMENTE ``min(k, len(amostra))``. Restrito a aulas
        não-fixas.
    """
    candidatos = _ids_alocados_removiveis(sol, aula_por_id)
    if not candidatos:
        return []

    amostra = candidatos if len(candidatos) <= sample_size else rng.sample(candidatos, sample_size)
    base_obj = avaliador.avaliar_soft(sol)[0]
    impactos: List[Tuple[float, str]] = []

    for id_aula in amostra:
        aula = aula_por_id[id_aula]
        al = sol.alocacoes.get(id_aula)
        if al is None:
            continue
        desalocar(sol, problema, aula)
        obj_sem = avaliador.avaliar_soft(sol)[0]
        # restaura
        from timetable.problems.ufes.solution.operacoes import alocar

        alocar(sol, problema, aula, al.periodo, al.recurso, al.professor)
        impactos.append((obj_sem - base_obj, id_aula))

    # menor delta (= mais melhoria ao remover) primeiro
    impactos.sort(key=lambda x: (x[0], x[1]))
    ids_escolhidos = [id_a for _, id_a in impactos[: min(k, len(impactos))]]
    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=ids_escolhidos,
    )


# =====================================================================
# 3. worst_curso_destroy (Seção 3.2.3, variante por CURSO, fiel ao artigo)
# =====================================================================


def _penalidades_soft_por_curso(sol: Solucao, avaliador: Avaliador) -> Dict[str, float]:
    """Atribuição das seis componentes ponderadas aos cursos participantes."""
    from timetable.problems.ufes.evaluation.atribuicao import custos_por_aula

    aval = avaliador.avaliar_componentes(sol)
    custos = custos_por_aula(sol, avaliador.aula_por_id, aval, avaliador.pesos_soft)
    por_curso = {}
    for id_aula, valor in custos.items():
        curso = avaliador.aula_por_id[id_aula].codigo_curso
        por_curso[curso] = por_curso.get(curso, 0.0) + valor
    return por_curso


def worst_curso_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Fiel ao Algoritmo 3 do artigo (Seção 3.2.3). Ordena cursos por soma
    de penalidades soft (decrescente), sorteia pelo índice via κ e
    remove TODAS as aulas (não-fixas) do curso escolhido. Repete até
    juntar ~k remoções.

    Regra de k:
        Pode REMOVER MAIS do que k, porque o operador opera em "blocos"
        de cursos inteiros. O laço principal sabe disso e a aceita.

    Quando usar:
        Quando há cursos especialmente problemáticos que valem ser
        reescalonados por completo (típico de violações estruturais).
    """
    pen_por_curso = _penalidades_soft_por_curso(sol, avaliador)
    aulas_por_curso: Dict[str, List[str]] = {}
    for id_a in _ids_alocados_removiveis(sol, aula_por_id):
        c = aula_por_id[id_a].codigo_curso
        aulas_por_curso.setdefault(c, []).append(id_a)
    if not aulas_por_curso:
        return []

    cursos = sorted(
        aulas_por_curso.keys(),
        key=lambda c: (-pen_por_curso.get(c, 0.0), c),
    )

    removidas: List[str] = []
    while len(removidas) < k and cursos:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(cursos), kappa=kappa)
        curso = cursos.pop(idx)
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids_remover=aulas_por_curso[curso],
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# 4. related_destroy (Seção 3.2.1, Shaw 1998)
# =====================================================================


def _precomputar_conflitos_entre_cursos(
    aulas: Sequence[Aula],
) -> Dict[Tuple[str, str], int]:
    """Conta currículos+professores compartilhados entre pares de cursos."""
    representante: Dict[str, Aula] = {}
    for a in aulas:
        representante.setdefault(a.codigo_curso, a)

    out: Dict[Tuple[str, str], int] = {}
    lista = list(representante.values())
    for i in range(len(lista)):
        for j in range(i + 1, len(lista)):
            a, b = lista[i], lista[j]
            chave = tuple(sorted([a.codigo_curso, b.codigo_curso]))
            n_curr = len(set(a.curriculos) & set(b.curriculos))
            n_prof = len(set(a.professores) & set(b.professores))
            out[chave] = n_curr + n_prof
    return out


def related_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    beta: float = 1.0,
    kappa: float = 5.0,
    conflitos_por_par: Optional[Dict[Tuple[str, str], int]] = None,
    **_,
) -> List[str]:
    """
    Related removal (Shaw 1998, Algoritmo 2 do artigo).

    Mede similaridade entre cursos:

        R(i, j) = β · min(o_i, o_j)/max(o_i, o_j) + k_ij/(g_i + 1)

    onde:
        o_i, o_j: número de estudantes
        k_ij: conflitos compartilhados (currículos + professores)
        g_i: número de currículos do curso i

    Sorteia uma semente, depois adiciona iterativamente as aulas mais
    "relacionadas" a uma das já selecionadas. κ controla a "ganância"
    da seleção (κ=5 = artigo).

    Regra de k:
        Remove EXATAMENTE k aulas (ou todas se faltar candidatos).

    Por que funciona:
        Aulas similares são fáceis de trocar entre si, o reparo tende
        a encontrar boa posição para todas reescalonando-as juntas.
    """
    candidatos = _ids_alocados_removiveis(sol, aula_por_id)
    if not candidatos:
        return []

    if conflitos_por_par is None:
        conflitos_por_par = _precomputar_conflitos_entre_cursos(aulas)

    semente = rng.choice(candidatos)
    selecionados: List[str] = [semente]
    pool: Set[str] = set(candidatos) - {semente}

    def relatedness(a: Aula, b: Aula) -> float:
        oi = max(1, a.alunos)
        oj = max(1, b.alunos)
        termo_alunos = beta * min(oi, oj) / max(oi, oj)
        chave = tuple(sorted([a.codigo_curso, b.codigo_curso]))
        kij = conflitos_por_par.get(chave, 0)
        gi = max(1, len(a.curriculos))
        return termo_alunos + kij / (gi + 1)

    while len(selecionados) < k and pool:
        ref_id = selecionados[rng.randrange(len(selecionados))]
        ref = aula_por_id[ref_id]
        candidatos_ordenados = sorted(
            pool,
            key=lambda x: (-relatedness(aula_por_id[x], ref), x),
        )
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(candidatos_ordenados), kappa=kappa)
        escolhido = candidatos_ordenados[idx]
        selecionados.append(escolhido)
        pool.discard(escolhido)

    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=selecionados,
    )


# =====================================================================
# 5. random_penalty_destroy (Seção 3.2.4)
# =====================================================================


def random_penalty_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Sorteia uniformemente entre aulas de cursos com soma de penalidades
    soft > 0. Se a amostra restrita não tiver k aulas, completa o
    restante com aulas aleatórias (não-penalizadas).

    Regra de k:
        Remove EXATAMENTE min(k, n_alocadas).
    """
    pen_por_curso = _penalidades_soft_por_curso(sol, avaliador)
    cursos_pen = {c for c, v in pen_por_curso.items() if v > 1e-12}
    todos = _ids_alocados_removiveis(sol, aula_por_id)
    com_pen = [id_a for id_a in todos if aula_por_id[id_a].codigo_curso in cursos_pen]
    sem_pen = [id_a for id_a in todos if id_a not in com_pen]

    rng.shuffle(com_pen)
    escolhidos = com_pen[:k]
    if len(escolhidos) < k:
        rng.shuffle(sem_pen)
        escolhidos.extend(sem_pen[: k - len(escolhidos)])

    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=escolhidos,
    )


# =====================================================================
# 6. random_period_destroy (Seção 3.2.5)
# =====================================================================


def random_period_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Sorteia pares (dia, período) aleatórios e remove TODAS as aulas
    (não-fixas) neles, até atingir ~k remoções.

    Regra de k:
        Pode REMOVER MENOS ou MAIS que k, pois remove em blocos.

    Por que funciona:
        Permite realocação de salas (aulas continuam disponíveis no
        mesmo dia/período em outras salas) e quebra compactness local
        do currículo sem afetar a estabilidade global.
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
            if al.periodo.dia == dia
            and al.periodo.horario == per
            and _eh_removivel(aula_por_id.get(id_a), sol)
        ]
        if not ids_no_par:
            continue
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids_remover=ids_no_par,
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# 7. room_day_destroy (Seção 3.2.6)
# =====================================================================


def room_day_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Sorteia (sala, dia) e remove TODAS as aulas (não-fixas) nesse par.
    Repete até juntar ~k.

    Regra de k:
        Pode REMOVER MENOS ou MAIS que k. Não há limite mínimo de
        produção: se a sala-dia escolhida estiver vazia, tenta outra.

    Por que funciona:
        Reorganiza inteiramente um dia em uma sala, preservando a
        atribuição de sala (cada aula continua na mesma sala mas em
        outro dia/período).
    """
    recursos = list({al.recurso.codigo for al in sol.alocacoes.values()})
    dias = list(range(problema.dias))
    if not recursos or not dias:
        return []

    removidas: List[str] = []
    pares = [(r, d) for r in recursos for d in dias]
    rng.shuffle(pares)

    for sala, dia in pares:
        if len(removidas) >= k:
            break
        ids = [
            id_a
            for id_a, al in sol.alocacoes.items()
            if al.recurso.codigo == sala
            and al.periodo.dia == dia
            and _eh_removivel(aula_por_id.get(id_a), sol)
        ]
        if not ids:
            continue
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids_remover=ids,
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# 8. isolation_capacity_destroy (Seção 3.2.7, adaptado: só isolamento)
# =====================================================================


def isolation_capacity_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Adaptação ao projeto: como RoomCapacity é HARD (RFt8), foca apenas
    em ISOLATED LECTURES, aulas cujo período não tem vizinho
    (anterior/posterior) do mesmo currículo.

    Ordena por contagem de currículos para os quais a aula está
    isolada e seleciona via roleta κ.

    Regra de k:
        Remove no máximo k. Se houver menos aulas isoladas que k,
        completa com aleatórias.
    """
    candidatos = _ids_alocados_removiveis(sol, aula_por_id)
    if not candidatos:
        return []

    score_isolamento: List[Tuple[int, str]] = []
    for id_a in candidatos:
        aula = aula_por_id[id_a]
        if not aula.curriculos:
            continue
        al = sol.alocacoes[id_a]
        t = al.periodo.dia * problema.horarios_por_dia + al.periodo.horario
        cont = 0
        for curr in aula.curriculos:
            anterior = sol.ocupado_curriculo.get((t - 1, curr)) if al.periodo.horario > 0 else None
            posterior = (
                sol.ocupado_curriculo.get((t + 1, curr))
                if al.periodo.horario < problema.horarios_por_dia - 1
                else None
            )
            if anterior is None and posterior is None:
                cont += 1
        if cont > 0:
            score_isolamento.append((cont, id_a))

    if not score_isolamento:
        # fallback aleatório
        return random_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            k=k,
            rng=rng,
        )

    score_isolamento.sort(key=lambda x: (-x[0], x[1]))
    ordenados = [id_a for _, id_a in score_isolamento]

    escolhidos: List[str] = []
    while len(escolhidos) < k and ordenados:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(ordenados), kappa=kappa)
        escolhidos.append(ordenados.pop(idx))

    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=escolhidos,
    )


# =====================================================================
# 9. spread_stability_destroy (Seção 3.2.8, adaptado)
# =====================================================================


def spread_stability_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Adaptação ao domínio do projeto:
        Artigo: ordena cursos por (MinWorkingDays + RoomStability).
        Projeto: ordena cursos por
            (estabilidade_horario + estabilidade_sala).

    Para cada curso escolhido (via κ), remove todas as suas aulas.

    Regra de k:
        Pode REMOVER MAIS que k (blocos de curso). Cursos sem
        penalidade ficam fora da fila.
    """
    aval = avaliador.avaliar_componentes(sol)
    detalhes = aval.soft_detalhes or {}
    pen_por_curso: Dict[str, float] = {}
    for nome in ("estabilidade_horario", "estabilidade_sala"):
        info = detalhes.get(nome)
        if isinstance(info, dict):
            bloco = info.get("por_curso") or info.get("custo_por_curso") or {}
            for c, v in bloco.items():
                pen_por_curso[c] = pen_por_curso.get(c, 0.0) + float(
                    avaliador.pesos_soft[nome]
                ) * _coletar_escalar(v)

    aulas_por_curso: Dict[str, List[str]] = {}
    for id_a in _ids_alocados_removiveis(sol, aula_por_id):
        c = aula_por_id[id_a].codigo_curso
        aulas_por_curso.setdefault(c, []).append(id_a)

    cursos = sorted(
        aulas_por_curso.keys(),
        key=lambda c: (-pen_por_curso.get(c, 0.0), c),
    )
    if not cursos:
        return []

    removidas: List[str] = []
    while len(removidas) < k and cursos:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(cursos), kappa=kappa)
        curso = cursos.pop(idx)
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids_remover=aulas_por_curso[curso],
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# 10. curriculum_destroy (Seção 3.2.9)
# =====================================================================


def curriculum_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Seleciona currículos por penalidade de ``compactacao_curriculo``
    (decrescente) via κ e remove TODAS as aulas (não-fixas) desses
    currículos.

    Regra de k:
        Pode REMOVER MAIS que k.

    Por que funciona:
        Permite reescalonar os currículos com pior compacidade sem
        afetar diretamente outros currículos.
    """
    aval = avaliador.avaliar_componentes(sol)
    detalhes = aval.soft_detalhes or {}
    pen_por_curriculo: Dict[str, float] = {}
    info = detalhes.get("compactacao_curriculo")
    if isinstance(info, dict):
        bloco = info.get("por_curriculo") or info.get("custo_por_curriculo") or {}
        for c, v in bloco.items():
            pen_por_curriculo[c] = _coletar_escalar(v)
    if not pen_por_curriculo:
        # fallback: todos os currículos presentes com peso igual
        presentes = {curr for id_a in sol.alocacoes for curr in aula_por_id[id_a].curriculos}
        pen_por_curriculo = {c: 1.0 for c in presentes}

    currs = sorted(
        pen_por_curriculo.keys(),
        key=lambda c: (-pen_por_curriculo[c], c),
    )
    if not currs:
        return []

    ids_disponiveis = set(_ids_alocados_removiveis(sol, aula_por_id))
    removidas: List[str] = []
    while len(removidas) < k and currs:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(currs), kappa=kappa)
        curr = currs.pop(idx)
        ids_curr = [id_a for id_a in ids_disponiveis if curr in aula_por_id[id_a].curriculos]
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids_remover=ids_curr,
        )
        removidas.extend(novos)
        ids_disponiveis.difference_update(novos)
    return removidas


# =====================================================================
# 11. teacher_destroy (Seção 3.2.10)
# =====================================================================


def teacher_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Sorteia um professor aleatoriamente e remove TODAS as suas aulas
    (não-fixas). Se necessário, sorteia outro professor para alcançar
    k. Útil para aliviar conflitos de professor.

    Regra de k:
        Pode REMOVER MAIS que k (todas as aulas de um professor por vez).
    """
    professores = list({al.professor for al in sol.alocacoes.values()})
    if not professores:
        return []
    rng.shuffle(professores)

    removidas: List[str] = []
    for prof in professores:
        if len(removidas) >= k:
            break
        ids = [
            id_a
            for id_a, al in sol.alocacoes.items()
            if al.professor == prof and _eh_removivel(aula_por_id.get(id_a), sol)
        ]
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids_remover=ids,
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# 12. unassigned_focused_destroy (já existente, mantido)
# =====================================================================


def unassigned_focused_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Específico do projeto. Identifica aulas atualmente NÃO alocadas e
    remove as alocadas que estão BLOQUEANDO posições no domínio delas
    (recurso, curso, professor, currículo). Abre espaço para que as
    aulas não alocadas consigam entrar no próximo reparo.

    Regra de k:
        Remove no máximo k. Se não houver aulas não-alocadas, faz
        fallback para random_destroy.
    """
    ids_nao_alocadas = [a.id_aula for a in aulas if not sol.esta_alocada(a.id_aula)]
    if not ids_nao_alocadas:
        return random_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            k=k,
            rng=rng,
        )

    contagem: Dict[str, int] = {}
    aulas_nao_alocadas = sorted(
        (aula_por_id[i] for i in ids_nao_alocadas if i in aula_por_id),
        key=lambda a: (len(doms.get(a.id_aula, [])), a.id_aula),
    )
    for aula in aulas_nao_alocadas:
        for op in doms.get(aula.id_aula, []):
            t = op.periodo.id_global(problema.horarios_por_dia)
            for chave_idx, chave_val in (
                (sol.ocupado_recurso, (t, op.recurso.codigo)),
                (sol.ocupado_curso, (t, aula.codigo_curso)),
            ):
                bloq = chave_idx.get(chave_val)
                if bloq is not None and _eh_removivel(aula_por_id.get(bloq), sol):
                    contagem[bloq] = contagem.get(bloq, 0) + 1
            for prof in aula.professores:
                bloq = sol.ocupado_professor.get((t, prof))
                if bloq is not None and _eh_removivel(aula_por_id.get(bloq), sol):
                    contagem[bloq] = contagem.get(bloq, 0) + 1
            for curr in aula.curriculos:
                bloq = sol.ocupado_curriculo.get((t, curr))
                if bloq is not None and _eh_removivel(aula_por_id.get(bloq), sol):
                    contagem[bloq] = contagem.get(bloq, 0) + 1

    if not contagem:
        return random_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            k=k,
            rng=rng,
        )

    ids_escolhidos = [
        id_a
        for id_a, _ in sorted(
            contagem.items(),
            key=lambda kv: (-kv[1], kv[0]),
        )[: min(k, len(contagem))]
    ]
    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=ids_escolhidos,
    )


# =====================================================================
# 13. worst_turno_destroy (variante específica do projeto)
# =====================================================================


def worst_turno_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Específico do projeto. Identifica o turno (matutino/vespertino/
    noturno) com maior soma de penalidades soft e remove aulas dele.

    Cálculo:
        Para cada turno, soma as penalidades por_curso de TODAS as
        soft (estabilidade_*, compactacao_curriculo, janelas_professor,
        sobrecarga_professor, optativas_turno), agregadas pelos cursos
        cujas aulas estão alocadas em períodos daquele turno.

    Regra de k:
        Remove até k aulas do turno escolhido via roleta κ.
    """
    aval = avaliador.avaliar_componentes(sol)
    from timetable.problems.ufes.evaluation.atribuicao import custos_por_aula

    pen_por_aula = custos_por_aula(sol, aula_por_id, aval, avaliador.pesos_soft)

    # Agrupa aulas alocadas (não-fixas) por turno
    aulas_por_turno: Dict[str, List[str]] = {}
    pen_por_turno: Dict[str, float] = {}
    for id_a in _ids_alocados_removiveis(sol, aula_por_id):
        al = sol.alocacoes[id_a]
        turno = _identificar_turno(problema, al.periodo.horario)
        if turno is None:
            continue
        aulas_por_turno.setdefault(turno, []).append(id_a)
        pen_por_turno[turno] = pen_por_turno.get(turno, 0.0) + pen_por_aula.get(id_a, 0.0)

    if not aulas_por_turno:
        return []

    # Ordena turnos por penalidade decrescente
    turnos_ordenados = sorted(
        aulas_por_turno.keys(),
        key=lambda t: (-pen_por_turno.get(t, 0.0), t),
    )

    # Sorteia turno via κ
    idx = _sortear_por_kappa(rng=rng, n_candidatos=len(turnos_ordenados), kappa=kappa)
    turno_escolhido = turnos_ordenados[idx]
    candidatos = aulas_por_turno[turno_escolhido]
    rng.shuffle(candidatos)
    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=candidatos[:k],
    )


# =====================================================================
# 14. janelas_professor_destroy (específico do projeto)
# =====================================================================


def janelas_professor_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Específico do projeto. Identifica professores com maior penalidade
    de ``janelas_professor`` e remove aulas extremas de dias com períodos vagos.
    Remover uma extremidade pode reduzir a amplitude da agenda; não se presume
    que cada remoção reduza imediatamente a penalidade.

    Regra de k:
        Remove até k aulas, priorizando professores com janelas piores.
    """
    aval = avaliador.avaliar_componentes(sol)
    detalhes = aval.soft_detalhes or {}
    pen_prof: Dict[str, float] = {}
    info = detalhes.get("janelas_professor")
    if isinstance(info, dict):
        bloco = info.get("por_professor") or {}
        for prof, dados in bloco.items():
            if dados.get("penalidade", 0) > 0:
                pen_prof[prof] = _coletar_escalar(dados)
    if not pen_prof:
        return random_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            k=k,
            rng=rng,
        )

    professores = sorted(pen_prof.keys(), key=lambda p: (-pen_prof[p], p))

    removidas: List[str] = []
    while len(removidas) < k and professores:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(professores), kappa=kappa)
        prof = professores.pop(idx)
        # Aulas do professor, agrupadas por dia
        aulas_prof: Dict[int, List[Tuple[int, str]]] = {}
        for id_a, al in sol.alocacoes.items():
            if al.professor != prof:
                continue
            aulas_prof.setdefault(al.periodo.dia, []).append((al.periodo.horario, id_a))
        # Para cada dia, identifica candidatas "extremas"
        candidatos: List[str] = []
        for dia, lista in aulas_prof.items():
            if len(lista) < 2 or info["por_professor"][prof]["dias"][dia]["penalidade"] <= 0:
                continue
            lista.sort()
            # primeira e última do dia: contribuem mais para o "span" → janelas
            candidatos.extend(
                aid for _, aid in (lista[0], lista[-1])
                if _eh_removivel(aula_por_id.get(aid), sol)
            )
        # Remove até completar
        for id_a in candidatos:
            if len(removidas) >= k:
                break
            novos = _remover_ids(
                sol=sol,
                problema=problema,
                aula_por_id=aula_por_id,
                ids_remover=[id_a],
            )
            removidas.extend(novos)
    return removidas


# =====================================================================
# 15. sobrecarga_professor_destroy (específico do projeto)
# =====================================================================


def sobrecarga_professor_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    kappa: float = 5.0,
    **_,
) -> List[str]:
    """
    Específico do projeto. Identifica professores com maior penalidade
    de ``sobrecarga_professor`` e remove aulas suas: preferencialmente
    aquelas em horários de sobrecarga (dupla jornada, noturno→matutino).

    Regra de k:
        Remove até k aulas, priorizando professores mais sobrecarregados.
    """
    aval = avaliador.avaliar_componentes(sol)
    detalhes = aval.soft_detalhes or {}
    pen_prof: Dict[str, float] = {}
    info = detalhes.get("sobrecarga_professor")
    if isinstance(info, dict):
        bloco = info.get("por_professor") or {}
        for prof, dados in bloco.items():
            pen_prof[prof] = _coletar_escalar(dados)
    if not pen_prof:
        return random_destroy(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            k=k,
            rng=rng,
        )

    professores = sorted(pen_prof.keys(), key=lambda p: (-pen_prof[p], p))

    removidas: List[str] = []
    while len(removidas) < k and professores:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(professores), kappa=kappa)
        prof = professores.pop(idx)
        ids = [
            id_a
            for id_a, al in sol.alocacoes.items()
            if al.professor == prof and _eh_removivel(aula_por_id.get(id_a), sol)
        ]
        rng.shuffle(ids)
        for id_a in ids:
            if len(removidas) >= k:
                break
            novos = _remover_ids(
                sol=sol,
                problema=problema,
                aula_por_id=aula_por_id,
                ids_remover=[id_a],
            )
            removidas.extend(novos)
    return removidas


# =====================================================================
# 16. optativas_turno_destroy (específico do projeto)
# =====================================================================


def optativas_turno_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    **_,
) -> List[str]:
    """
    Específico do projeto. Remove aulas que são OPTATIVAS e estão
    alocadas em turno diferente do esperado pelo currículo (violação
    soft contabilizada em ``optativas_turno``).

    Identificação:
        Usa diretamente as violações de optativas do avaliador, inclusive
        aulas sem vínculo obrigatório.

    Regra de k:
        Remove no máximo k. Se houver poucas violações, completa com
        random_destroy.
    """
    aval = avaliador.avaliar_componentes(sol)
    violacoes = aval.soft_detalhes.get("optativas_turno", {}).get("violacoes", [])
    removiveis = set(_ids_alocados_removiveis(sol, aula_por_id))
    candidatos_fora = sorted({v["id_aula"] for v in violacoes if v["id_aula"] in removiveis})
    rng.shuffle(candidatos_fora)
    removidas = _remover_ids(
        sol=sol, problema=problema, aula_por_id=aula_por_id, ids_remover=candidatos_fora[:k]
    )
    if len(removidas) < k:
        removidas += random_destroy(
            sol=sol, problema=problema, aula_por_id=aula_por_id, k=k - len(removidas), rng=rng
        )
    return removidas


# =====================================================================
# 18-23. Família worst_<soft>_destroy: uma versão por restrição soft
# =====================================================================
#
# Motivação
# ---------
# O ``worst_destroy`` (item 2) ordena as aulas pelo impacto na FUNÇÃO
# OBJETIVO inteira, ou seja, mistura a contribuição de todas as softs.
# Esta família replica EXATAMENTE a mesma mecânica de avaliação
# incremental por aula (remove → reavalia → restaura), mas usa como
# critério de ordenação o custo ponderado de UMA ÚNICA soft por vez.
# Assim, para cada restrição soft do projeto existe um operador
# "worst" cirúrgico, que remove justamente as aulas que mais pesam
# naquela restrição específica.

# Nomes canônicos das softs avaliadas (== ``SoftResult.nome`` de cada
# componente; ver timetable/evaluation/*.py).
SOFTS_ALVO_WORST: Tuple[str, ...] = (
    "estabilidade_sala",
    "janelas_professor",
    "estabilidade_horario",
    "compactacao_curriculo",
    "optativas_turno",
    "sobrecarga_professor",
)


def _worst_por_soft_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    nome_soft: str,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
) -> List[str]:
    """
    Núcleo compartilhado da família ``worst_<soft>_destroy``.

    Mesma mecânica do :func:`worst_destroy` (avaliação incremental por
    AULA: remove → reavalia → restaura), porém o critério de ordenação
    NÃO é a FO inteira, e sim o custo ponderado de UMA ÚNICA soft
    (``nome_soft``, lido de ``avaliador.avaliar_soft``). Cada operador
    desta família é, portanto, dirigido: ataca apenas as aulas que mais
    contribuem para aquela restrição.

    Para uma amostra de tamanho ``sample_size`` das aulas removíveis,
    mede o delta do custo daquela soft ao remover cada aula, ordena por
    maior redução (delta mais negativo primeiro) e remove as ``k``
    melhores. Restrito a aulas não-fixas.

    Regra de k:
        Remove EXATAMENTE ``min(k, len(amostra))``. Aulas fixas nunca
        entram na amostra (``_ids_alocados_removiveis``).
    """
    candidatos = _ids_alocados_removiveis(sol, aula_por_id)
    if not candidatos:
        return []

    amostra = candidatos if len(candidatos) <= sample_size else rng.sample(candidatos, sample_size)
    _, base_custos, _, _ = avaliador.avaliar_soft(sol)
    base = float(base_custos.get(nome_soft, 0.0))

    from timetable.problems.ufes.solution.operacoes import alocar

    impactos: List[Tuple[float, str]] = []
    for id_aula in amostra:
        aula = aula_por_id[id_aula]
        al = sol.alocacoes.get(id_aula)
        if al is None:
            continue
        desalocar(sol, problema, aula)
        _, custos_sem, _, _ = avaliador.avaliar_soft(sol)
        # restaura a alocação exatamente como estava
        alocar(sol, problema, aula, al.periodo, al.recurso, al.professor)
        delta = float(custos_sem.get(nome_soft, 0.0)) - base
        impactos.append((delta, id_aula))

    # menor delta (= mais redução da soft-alvo ao remover) primeiro
    impactos.sort(key=lambda x: (x[0], x[1]))
    ids_escolhidos = [id_a for _, id_a in impactos[: min(k, len(impactos))]]
    return _remover_ids(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        ids_remover=ids_escolhidos,
    )


def worst_estabilidade_sala_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """``worst_destroy`` dirigido à soft ``estabilidade_sala``."""
    return _worst_por_soft_destroy(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        nome_soft="estabilidade_sala",
        k=k,
        rng=rng,
        sample_size=sample_size,
    )


def worst_janelas_professor_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """``worst_destroy`` dirigido à soft ``janelas_professor`` (v1/v2/v3)."""
    return _worst_por_soft_destroy(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        nome_soft="janelas_professor",
        k=k,
        rng=rng,
        sample_size=sample_size,
    )


def worst_estabilidade_horario_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """``worst_destroy`` dirigido à soft ``estabilidade_horario``."""
    return _worst_por_soft_destroy(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        nome_soft="estabilidade_horario",
        k=k,
        rng=rng,
        sample_size=sample_size,
    )


def worst_compactacao_curriculo_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """``worst_destroy`` dirigido à soft ``compactacao_curriculo``."""
    return _worst_por_soft_destroy(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        nome_soft="compactacao_curriculo",
        k=k,
        rng=rng,
        sample_size=sample_size,
    )


def worst_optativas_turno_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """``worst_destroy`` dirigido à soft ``optativas_turno``."""
    return _worst_por_soft_destroy(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        nome_soft="optativas_turno",
        k=k,
        rng=rng,
        sample_size=sample_size,
    )


def worst_sobrecarga_professor_destroy(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    sample_size: int = 12,
    **_,
) -> List[str]:
    """``worst_destroy`` dirigido à soft ``sobrecarga_professor``."""
    return _worst_por_soft_destroy(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        avaliador=avaliador,
        nome_soft="sobrecarga_professor",
        k=k,
        rng=rng,
        sample_size=sample_size,
    )


# =====================================================================
# Despachante público
# =====================================================================

DESTROY_OPS_DISPONIVEIS = (
    "random_destroy",
    "worst_destroy",
    "worst_curso_destroy",
    "related_destroy",
    "random_penalty_destroy",
    "random_period_destroy",
    "room_day_destroy",
    "isolation_capacity_destroy",
    "spread_stability_destroy",
    "curriculum_destroy",
    "teacher_destroy",
    "unassigned_focused_destroy",
    "worst_turno_destroy",
    "janelas_professor_destroy",
    "sobrecarga_professor_destroy",
    "optativas_turno_destroy",
    # Família worst_<soft>_destroy: DESATIVADA (comentada) por decisão do projeto.
    # Motivo: redundância de propósito com operadores dedicados (cada soft já tem
    # operador próprio entre os 16). As funções seguem definidas abaixo e no
    # despachante; para reativar, basta descomentar as linhas a seguir.
    # "worst_estabilidade_sala_destroy",
    # "worst_janelas_professor_destroy",
    # "worst_estabilidade_horario_destroy",
    # "worst_compactacao_curriculo_destroy",
    # "worst_optativas_turno_destroy",
    # "worst_sobrecarga_professor_destroy",
)


# Descrição curta de cada operador (para registro em ``DESTROY_OPERATOR_STATES``).
DESCRICOES_DESTROY: Dict[str, str] = {
    "random_destroy": "Remove n aulas escolhidas uniformemente. Baseline de exploração.",
    "worst_destroy": "Amostra aulas, avalia delta da FO e remove as de maior impacto (variante por aula).",
    "worst_curso_destroy": "Ordena cursos por penalidade soft e remove o pior via roleta κ (fiel ao artigo).",
    "related_destroy": "Shaw 1998: remove aulas similares à semente (estudantes + conflitos compartilhados).",
    "random_penalty_destroy": "Sorteia entre aulas de cursos com soma de penalidades > 0.",
    "random_period_destroy": "Remove todas as aulas de (dia, período) sorteados aleatoriamente.",
    "room_day_destroy": "Remove todas as aulas de (sala, dia) sorteados aleatoriamente.",
    "isolation_capacity_destroy": "Foca em aulas isoladas no currículo (sem vizinho no período ±1).",
    "spread_stability_destroy": "Cursos com pior (estabilidade_horario + estabilidade_sala), adaptação.",
    "curriculum_destroy": "Currículos com pior compactacao_curriculo → remove todas as suas aulas.",
    "teacher_destroy": "Sorteia professor e remove todas as suas aulas.",
    "unassigned_focused_destroy": "Remove aulas que bloqueiam aulas atualmente não alocadas.",
    "worst_turno_destroy": "Turno (matutino/vespertino/noturno) com pior penalidade total, remove aulas dele.",
    "janelas_professor_destroy": "Professores com mais janelas, remove aulas extremas do dia (primeira/última).",
    "sobrecarga_professor_destroy": "Professores mais sobrecarregados, remove suas aulas (dupla jornada, etc.).",
    "optativas_turno_destroy": "Optativas alocadas em turno diferente do esperado pelo currículo.",
    # Família worst_<soft>_destroy, worst_destroy dirigido a uma soft.
    "worst_estabilidade_sala_destroy": "worst_destroy dirigido à soft estabilidade_sala (impacto por aula).",
    "worst_janelas_professor_destroy": "worst_destroy dirigido à soft janelas_professor (impacto por aula).",
    "worst_estabilidade_horario_destroy": "worst_destroy dirigido à soft estabilidade_horario (impacto por aula).",
    "worst_compactacao_curriculo_destroy": "worst_destroy dirigido à soft compactacao_curriculo (impacto por aula).",
    "worst_optativas_turno_destroy": "worst_destroy dirigido à soft optativas_turno (impacto por aula).",
    "worst_sobrecarga_professor_destroy": "worst_destroy dirigido à soft sobrecarga_professor (impacto por aula).",
}


def aplicar_destroy(
    nome: str,
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    doms: Dict[str, List[Timeslot]],
    avaliador: Avaliador,
    k: int,
    rng: random.Random,
    # Hiperparâmetros opcionais (defaults conforme artigo)
    kappa: float = 5.0,
    beta: float = 1.0,
    worst_sample_size: int = 12,
    conflitos_por_par: Optional[Dict[Tuple[str, str], int]] = None,
) -> List[str]:
    """
    Despachante público dos operadores de destruição (16 ativos). Recebe o nome e roteia para
    a função correspondente, repassando hiperparâmetros pertinentes.
    """
    kwargs_comuns = dict(
        sol=sol,
        problema=problema,
        aula_por_id=aula_por_id,
        k=k,
        rng=rng,
    )

    if nome == "random_destroy":
        return random_destroy(**kwargs_comuns)
    if nome == "worst_destroy":
        return worst_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )
    if nome == "worst_curso_destroy":
        return worst_curso_destroy(
            avaliador=avaliador,
            kappa=kappa,
            **kwargs_comuns,
        )
    if nome == "related_destroy":
        return related_destroy(
            aulas=aulas,
            beta=beta,
            kappa=kappa,
            conflitos_por_par=conflitos_por_par,
            **kwargs_comuns,
        )
    if nome == "random_penalty_destroy":
        return random_penalty_destroy(
            avaliador=avaliador,
            **kwargs_comuns,
        )
    if nome == "random_period_destroy":
        return random_period_destroy(**kwargs_comuns)
    if nome == "room_day_destroy":
        return room_day_destroy(**kwargs_comuns)
    if nome == "isolation_capacity_destroy":
        return isolation_capacity_destroy(kappa=kappa, **kwargs_comuns)
    if nome == "spread_stability_destroy":
        return spread_stability_destroy(
            avaliador=avaliador,
            kappa=kappa,
            **kwargs_comuns,
        )
    if nome == "curriculum_destroy":
        return curriculum_destroy(
            avaliador=avaliador,
            kappa=kappa,
            **kwargs_comuns,
        )
    if nome == "teacher_destroy":
        return teacher_destroy(**kwargs_comuns)
    if nome == "unassigned_focused_destroy":
        return unassigned_focused_destroy(
            aulas=aulas,
            doms=doms,
            **kwargs_comuns,
        )
    if nome == "worst_turno_destroy":
        return worst_turno_destroy(
            avaliador=avaliador,
            kappa=kappa,
            **kwargs_comuns,
        )
    if nome == "janelas_professor_destroy":
        return janelas_professor_destroy(
            avaliador=avaliador,
            kappa=kappa,
            **kwargs_comuns,
        )
    if nome == "sobrecarga_professor_destroy":
        return sobrecarga_professor_destroy(
            avaliador=avaliador,
            kappa=kappa,
            **kwargs_comuns,
        )
    if nome == "optativas_turno_destroy":
        return optativas_turno_destroy(
            avaliador=avaliador,
            **kwargs_comuns,
        )

    # ---- Família worst_<soft>_destroy (uma versão por soft) ----
    if nome == "worst_estabilidade_sala_destroy":
        return worst_estabilidade_sala_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )
    if nome == "worst_janelas_professor_destroy":
        return worst_janelas_professor_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )
    if nome == "worst_estabilidade_horario_destroy":
        return worst_estabilidade_horario_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )
    if nome == "worst_compactacao_curriculo_destroy":
        return worst_compactacao_curriculo_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )
    if nome == "worst_optativas_turno_destroy":
        return worst_optativas_turno_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )
    if nome == "worst_sobrecarga_professor_destroy":
        return worst_sobrecarga_professor_destroy(
            avaliador=avaliador,
            sample_size=worst_sample_size,
            **kwargs_comuns,
        )

    raise ValueError(f"Operador de destruição desconhecido: {nome!r}")
