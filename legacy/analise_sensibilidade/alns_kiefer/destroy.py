"""
timetable.solver.alns_kiefer.destroy
====================================

Operadores de destruição do ALNS de Kiefer et al. (2017), Seção 3.2.

Os 10 operadores do artigo são reproduzidos aqui, com as adaptações
documentadas necessárias para o domínio deste projeto (que não tem
RoomCapacity nem MinWorkingDays diretas, mas tem equivalentes: estabilidade_sala,
estabilidade_horario, compactacao_curriculo, janelas_professor,
optativas_turno, sobrecarga_professor).

Mapeamento de equivalência entre operadores do artigo e penalidades:

    Artigo (CB-CTT)        →  Projeto (este código)
    ─────────────────────────────────────────────────────────
    RoomCapacity           →  (sem equivalente direto — capacidade é HARD)
    RoomStability          →  estabilidade_sala
    MinWorkingDays         →  estabilidade_horario
    IsolatedLectures       →  compactacao_curriculo
    Curriculum Compactness →  compactacao_curriculo
    (novo)                 →  janelas_professor
    (novo)                 →  optativas_turno
    (novo)                 →  sobrecarga_professor

Cada operador retorna a lista de id_aula removidas e produz, como
efeito colateral, a remoção das aulas correspondentes da Solucao.
"""
from __future__ import annotations

import random
from typing import Dict, List, Optional, Sequence, Set, Tuple

from timetable.domain.dominio import OpcaoAlocacao
from timetable.evaluation.avaliador import Avaliador
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.operacoes import desalocar
from timetable.solution.solucao import Alocacao, Solucao


# ---------------------------------------------------------------------
# Utilitário comum: remover uma lista de ids da solução
# ---------------------------------------------------------------------

def _remover_ids(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    ids: Sequence[str],
) -> List[str]:
    removidas: List[str] = []
    for id_aula in ids:
        aula = aula_por_id.get(id_aula)
        if aula is None or not sol.esta_alocada(id_aula):
            continue
        desalocar(sol, problema, aula)
        removidas.append(id_aula)
    return removidas


def _sortear_por_kappa(
    *,
    rng: random.Random,
    n_candidatos: int,
    kappa: float,
) -> int:
    """
    Sorteia índice em [0, n_candidatos) com prob. controlada por κ:
    índice = ⌊|A| · υ^κ⌋, υ ∼ U(0, 1).

    κ grande → privilegia índices baixos (mais relacionados);
    κ = 1 → uniforme.
    """
    if n_candidatos <= 0:
        return 0
    if n_candidatos == 1:
        return 0
    upsilon = rng.random()
    idx = int(n_candidatos * (upsilon ** kappa))
    return min(max(idx, 0), n_candidatos - 1)


# =====================================================================
# 3.2.1 — Related removal (Shaw 1998)
# =====================================================================

def _calcular_relatedness_curso(
    a: Aula,
    b: Aula,
    *,
    beta: float,
    conflitos_por_par: Dict[Tuple[str, str], int],
) -> float:
    """
    R(i, j) = β · min(o_i, o_j) / max(o_i, o_j) + k_ij / (g_i + 1)

    onde:
        o_i: número de estudantes de a
        o_j: número de estudantes de b
        k_ij: conflitos (currículo + professor) entre os cursos
        g_i: número de currículos de a
    """
    oi = max(1, a.alunos)
    oj = max(1, b.alunos)
    termo_alunos = beta * min(oi, oj) / max(oi, oj)

    chave = tuple(sorted([a.codigo_curso, b.codigo_curso]))
    kij = conflitos_por_par.get(chave, 0)
    gi = max(1, len(a.curriculos))
    termo_conflito = kij / (gi + 1)

    return termo_alunos + termo_conflito


def _precomputar_conflitos_entre_cursos(
    aulas: Sequence[Aula],
) -> Dict[Tuple[str, str], int]:
    """
    Conta, para cada par de cursos distintos, quantos currículos e
    professores compartilhados (k_ij no artigo).
    """
    cursos: Dict[str, Aula] = {}
    for a in aulas:
        cursos.setdefault(a.codigo_curso, a)

    conflitos: Dict[Tuple[str, str], int] = {}
    lista = list(cursos.values())
    for i in range(len(lista)):
        for j in range(i + 1, len(lista)):
            a, b = lista[i], lista[j]
            chave = tuple(sorted([a.codigo_curso, b.codigo_curso]))
            comum_curr = len(set(a.curriculos) & set(b.curriculos))
            comum_prof = len(set(a.professores) & set(b.professores))
            conflitos[chave] = comum_curr + comum_prof
    return conflitos


def related_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    n: int,
    rng: random.Random,
    beta: float,
    kappa: float,
    conflitos_por_par: Dict[Tuple[str, str], int],
) -> List[str]:
    """
    Related removal (Shaw 1998, Algoritmo 2 do artigo).
    Remove aulas similares à primeira semente aleatória.
    """
    ids_alocados = list(sol.alocacoes.keys())
    if not ids_alocados:
        return []

    semente = rng.choice(ids_alocados)
    selecionados: List[str] = [semente]
    F: Set[str] = set(ids_alocados) - {semente}

    while len(selecionados) < n and F:
        b_aula = aula_por_id[selecionados[rng.randrange(len(selecionados))]]
        # candidatos: aulas em F, cujo curso ≠ curso de b
        candidatos = [
            id_a for id_a in F
            if aula_por_id[id_a].codigo_curso != b_aula.codigo_curso
        ]
        if not candidatos:
            candidatos = list(F)

        candidatos.sort(
            key=lambda id_a: -_calcular_relatedness_curso(
                aula_por_id[id_a],
                b_aula,
                beta=beta,
                conflitos_por_par=conflitos_por_par,
            )
        )
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(candidatos), kappa=kappa)
        escolhido = candidatos[idx]
        selecionados.append(escolhido)
        F.discard(escolhido)

    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids=selecionados)


# =====================================================================
# 3.2.2 — Random removal
# =====================================================================

def random_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    n: int,
    rng: random.Random,
) -> List[str]:
    """Remove n aulas aleatoriamente (Ropke & Pisinger 2006)."""
    ids = list(sol.alocacoes.keys())
    if not ids:
        return []
    escolhidos = rng.sample(ids, min(n, len(ids)))
    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids=escolhidos)


# =====================================================================
# 3.2.3 — Worst removal
# =====================================================================

def _coletar_escalar(valor) -> float:
    """Extrai um escalar numérico de estruturas potencialmente aninhadas."""
    if valor is None:
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, dict):
        total = 0.0
        for v in valor.values():
            total += _coletar_escalar(v)
        return total
    if isinstance(valor, (list, tuple)):
        return sum(_coletar_escalar(v) for v in valor)
    return 0.0


def _penalidades_por_curso(
    sol: Solucao,
    avaliador: Avaliador,
) -> Dict[str, float]:
    """
    Soma das penalidades soft atribuíveis a cada curso. Usa o
    detalhamento por aula/curso da avaliação.

    Implementação genérica: usa ``soft_detalhes`` se disponível; caso
    contrário, distribui uniformemente a FO entre cursos alocados.
    """
    aval = avaliador.avaliar(sol)
    por_curso: Dict[str, float] = {}

    detalhes = aval.soft_detalhes or {}
    # Tenta extrair "por_curso" de cada componente, se existir
    for nome_componente, info in detalhes.items():
        if not isinstance(info, dict):
            continue
        por_curso_comp = info.get("por_curso") or info.get("custo_por_curso")
        if isinstance(por_curso_comp, dict):
            for cur, val in por_curso_comp.items():
                por_curso[cur] = por_curso.get(cur, 0.0) + _coletar_escalar(val)

    # Fallback: se nenhum componente expôs decomposição por curso, usa a FO total
    if not por_curso and sol.total_alocadas() > 0:
        cursos = list({id_a.split("#")[0] for id_a in sol.alocacoes})
        if cursos:
            valor = aval.objetivo / len(cursos)
            por_curso = {c: valor for c in cursos}

    return por_curso


def worst_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    n: int,
    rng: random.Random,
    kappa: float,
) -> List[str]:
    """
    Worst removal (Algoritmo 3 do artigo).

    Opera no nível de **cursos**: ordena cursos por penalidade
    decrescente e remove probabilisticamente os mais penalizados,
    controlado por κ. Removem-se TODAS as aulas do curso escolhido.
    """
    if sol.total_alocadas() == 0:
        return []

    pen_curso = _penalidades_por_curso(sol, avaliador)
    cursos_alocados: List[str] = []
    aulas_por_curso: Dict[str, List[str]] = {}
    for id_a in sol.alocacoes:
        curso = aula_por_id[id_a].codigo_curso
        aulas_por_curso.setdefault(curso, []).append(id_a)
    cursos_alocados = list(aulas_por_curso.keys())

    cursos_alocados.sort(key=lambda c: (-pen_curso.get(c, 0.0), c))

    removidas: List[str] = []
    remaining = n
    while remaining > 0 and cursos_alocados:
        idx = _sortear_por_kappa(
            rng=rng, n_candidatos=len(cursos_alocados), kappa=kappa
        )
        curso = cursos_alocados.pop(idx)
        ids_curso = aulas_por_curso[curso]
        novos = _remover_ids(
            sol=sol, problema=problema, aula_por_id=aula_por_id, ids=ids_curso
        )
        removidas.extend(novos)
        remaining -= len(novos)

    return removidas


# =====================================================================
# 3.2.4 — Random penalty removal
# =====================================================================

def random_penalty_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    n: int,
    rng: random.Random,
) -> List[str]:
    """
    Remove aleatoriamente entre aulas de cursos que causam penalidades.
    Completa com remoções aleatórias se necessário.
    """
    pen_curso = _penalidades_por_curso(sol, avaliador)
    cursos_com_penalidade = {c for c, v in pen_curso.items() if v > 1e-12}

    ids_candidatos = [
        id_a for id_a in sol.alocacoes
        if aula_por_id[id_a].codigo_curso in cursos_com_penalidade
    ]

    if len(ids_candidatos) >= n:
        escolhidos = rng.sample(ids_candidatos, n)
    else:
        escolhidos = list(ids_candidatos)
        restantes = [id_a for id_a in sol.alocacoes if id_a not in ids_candidatos]
        rng.shuffle(restantes)
        escolhidos.extend(restantes[: n - len(escolhidos)])

    return _remover_ids(sol=sol, problema=problema, aula_por_id=aula_por_id, ids=escolhidos)


# =====================================================================
# 3.2.5 — Random period removal
# =====================================================================

def random_period_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    n: int,
    rng: random.Random,
) -> List[str]:
    """
    Sorteia pares (dia, periodo) aleatórios e remove tudo neles.
    Útil para realocação de salas sem afetar compactness/MinWorkingDays.
    """
    removidas: List[str] = []
    todos_pares = [
        (d, p)
        for d in range(problema.dias)
        for p in range(problema.periodos_por_dia)
    ]
    rng.shuffle(todos_pares)

    for dia, per in todos_pares:
        if len(removidas) >= n:
            break
        t = dia * problema.periodos_por_dia + per
        ids_no_par = [
            id_a for id_a, al in sol.alocacoes.items()
            if al.slot.dia == dia and al.slot.periodo == per
        ]
        novos = _remover_ids(
            sol=sol, problema=problema, aula_por_id=aula_por_id, ids=ids_no_par
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# 3.2.6 — Room day removal
# =====================================================================

def room_day_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    n: int,
    rng: random.Random,
) -> List[str]:
    """
    Repetidamente: escolhe (sala, dia) aleatórios e remove TODAS as
    aulas alocadas nesse par. Preserva penalidades de sala e foca
    em compactness/spread (texto da Seção 3.2.6).
    """
    removidas: List[str] = []
    recursos = list({al.recurso.codigo for al in sol.alocacoes.values()})
    dias = list(range(problema.dias))
    if not recursos or not dias:
        return removidas

    tentativas_max = max(50, n)
    tentativas = 0
    while len(removidas) < n and tentativas < tentativas_max:
        sala = rng.choice(recursos)
        dia = rng.choice(dias)
        ids = [
            id_a for id_a, al in sol.alocacoes.items()
            if al.recurso.codigo == sala and al.slot.dia == dia
        ]
        novos = _remover_ids(
            sol=sol, problema=problema, aula_por_id=aula_por_id, ids=ids
        )
        removidas.extend(novos)
        tentativas += 1
    return removidas


# =====================================================================
# 3.2.7 — Isolation and capacity removal
# =====================================================================

def isolation_capacity_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    n: int,
    rng: random.Random,
    kappa: float,
) -> List[str]:
    """
    Adaptação para o projeto:
        Artigo: prioriza aulas com penalidades de capacity + isolated lectures.
        Projeto: prioriza por **compactacao_curriculo** (equivalente
                 conceitual a isolated lectures + curriculum compactness).

    Diferentemente do worst_removal, opera no nível de aulas individuais.
    """
    if sol.total_alocadas() == 0:
        return []

    aval = avaliador.avaliar(sol)
    detalhes = aval.soft_detalhes or {}

    pen_por_aula: Dict[str, float] = {id_a: 0.0 for id_a in sol.alocacoes}

    # Extrai contribuições por_aula dos componentes "isolation/compactness"
    # Aqui usamos a heurística: aulas em períodos adjacentes vazios para
    # o currículo são "isoladas".
    for id_a, al in sol.alocacoes.items():
        aula = aula_por_id[id_a]
        per = al.slot.periodo
        dia = al.slot.dia
        for curr in aula.curriculos:
            anterior = sol.ocupado_curriculo.get(
                (dia * problema.periodos_por_dia + per - 1, curr)
            ) if per > 0 else None
            posterior = sol.ocupado_curriculo.get(
                (dia * problema.periodos_por_dia + per + 1, curr)
            ) if per < problema.periodos_por_dia - 1 else None
            if anterior is None and posterior is None:
                pen_por_aula[id_a] += 1.0

    candidatos = sorted(
        pen_por_aula.keys(),
        key=lambda id_a: (-pen_por_aula[id_a], id_a),
    )

    selecionados: List[str] = []
    while len(selecionados) < n and candidatos:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(candidatos), kappa=kappa)
        selecionados.append(candidatos.pop(idx))

    return _remover_ids(
        sol=sol, problema=problema, aula_por_id=aula_por_id, ids=selecionados
    )


# =====================================================================
# 3.2.8 — Spread and stability removal
# =====================================================================

def spread_stability_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    n: int,
    rng: random.Random,
    kappa: float,
) -> List[str]:
    """
    Adaptação:
        Artigo: ordena cursos por (MinWorkingDays + RoomStability).
        Projeto: usa **estabilidade_horario + estabilidade_sala**, que
                 são os equivalentes conceituais no nosso modelo.
    """
    aval = avaliador.avaliar(sol)
    custos = aval.soft_custos or {}

    # Componentes do projeto análogos a Min/RoomStability
    nomes_analogos = ("estabilidade_horario", "estabilidade_sala")
    detalhes = aval.soft_detalhes or {}

    pen_por_curso: Dict[str, float] = {}
    for nome in nomes_analogos:
        info = detalhes.get(nome)
        if isinstance(info, dict):
            por_curso = info.get("por_curso") or info.get("custo_por_curso") or {}
            for c, v in por_curso.items():
                pen_por_curso[c] = pen_por_curso.get(c, 0.0) + _coletar_escalar(v)

    aulas_por_curso: Dict[str, List[str]] = {}
    for id_a in sol.alocacoes:
        c = aula_por_id[id_a].codigo_curso
        aulas_por_curso.setdefault(c, []).append(id_a)

    cursos = list(aulas_por_curso.keys())
    cursos.sort(key=lambda c: (-pen_por_curso.get(c, 0.0), c))

    removidas: List[str] = []
    remaining = n
    while remaining > 0 and cursos:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(cursos), kappa=kappa)
        curso = cursos.pop(idx)
        novos = _remover_ids(
            sol=sol,
            problema=problema,
            aula_por_id=aula_por_id,
            ids=aulas_por_curso[curso],
        )
        removidas.extend(novos)
        remaining -= len(novos)

    return removidas


# =====================================================================
# 3.2.9 — Curriculum removal
# =====================================================================

def curriculum_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    n: int,
    rng: random.Random,
    kappa: float,
) -> List[str]:
    """
    Seleciona currículos por penalidade de compacidade decrescente e
    remove todas as aulas de currículos escolhidos.
    """
    aval = avaliador.avaliar(sol)
    detalhes = aval.soft_detalhes or {}

    pen_por_curriculo: Dict[str, float] = {}
    info = detalhes.get("compactacao_curriculo")
    if isinstance(info, dict):
        por_curr = info.get("por_curriculo") or info.get("custo_por_curriculo") or {}
        for c, v in por_curr.items():
            pen_por_curriculo[c] = _coletar_escalar(v)

    # Se nenhum currículo detalhado, assume penalidade igual para todos
    if not pen_por_curriculo:
        currs_alocados = {
            curr for id_a in sol.alocacoes
            for curr in aula_por_id[id_a].curriculos
        }
        pen_por_curriculo = {c: 1.0 for c in currs_alocados}

    currs = sorted(pen_por_curriculo.keys(), key=lambda c: (-pen_por_curriculo[c], c))

    removidas: List[str] = []
    ids_alocados = set(sol.alocacoes.keys())

    while len(removidas) < n and currs:
        idx = _sortear_por_kappa(rng=rng, n_candidatos=len(currs), kappa=kappa)
        curr = currs.pop(idx)
        ids_do_curr = [
            id_a for id_a in ids_alocados
            if curr in aula_por_id[id_a].curriculos
        ]
        novos = _remover_ids(
            sol=sol, problema=problema, aula_por_id=aula_por_id, ids=ids_do_curr
        )
        removidas.extend(novos)
        ids_alocados.difference_update(novos)

    return removidas


# =====================================================================
# 3.2.10 — Teacher removal
# =====================================================================

def teacher_removal(
    *,
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    n: int,
    rng: random.Random,
) -> List[str]:
    """
    Sorteia professor(es) aleatoriamente e remove TODAS as suas aulas.
    Útil para aliviar conflitos de professor.
    """
    professores_alocados = list({al.professor for al in sol.alocacoes.values()})
    if not professores_alocados:
        return []
    rng.shuffle(professores_alocados)

    removidas: List[str] = []
    for prof in professores_alocados:
        if len(removidas) >= n:
            break
        ids = [
            id_a for id_a, al in sol.alocacoes.items()
            if al.professor == prof
        ]
        novos = _remover_ids(
            sol=sol, problema=problema, aula_por_id=aula_por_id, ids=ids
        )
        removidas.extend(novos)
    return removidas


# =====================================================================
# Despachante (escolhe o operador correto pelo nome)
# =====================================================================

DESTROY_OPERADORES = (
    "random",
    "related",
    "worst",
    "random_penalty",
    "random_period",
    "room_day",
    "isolation_capacity",
    "spread_stability",
    "curriculum",
    "teacher",
)


def aplicar_destroy(
    nome: str,
    *,
    sol: Solucao,
    problema: Problema,
    aulas: Sequence[Aula],
    aula_por_id: Dict[str, Aula],
    avaliador: Avaliador,
    n: int,
    rng: random.Random,
    beta: float,
    kappa: float,
    conflitos_por_par: Dict[Tuple[str, str], int],
) -> List[str]:
    """Despacha para o operador escolhido pelo nome (Tabela 10 do artigo)."""
    if nome == "random":
        return random_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id, n=n, rng=rng
        )
    if nome == "related":
        return related_removal(
            sol=sol, problema=problema, aulas=aulas, aula_por_id=aula_por_id,
            n=n, rng=rng, beta=beta, kappa=kappa,
            conflitos_por_par=conflitos_por_par,
        )
    if nome == "worst":
        return worst_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id,
            avaliador=avaliador, n=n, rng=rng, kappa=kappa,
        )
    if nome == "random_penalty":
        return random_penalty_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id,
            avaliador=avaliador, n=n, rng=rng,
        )
    if nome == "random_period":
        return random_period_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id, n=n, rng=rng
        )
    if nome == "room_day":
        return room_day_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id, n=n, rng=rng
        )
    if nome == "isolation_capacity":
        return isolation_capacity_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id,
            avaliador=avaliador, n=n, rng=rng, kappa=kappa,
        )
    if nome == "spread_stability":
        return spread_stability_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id,
            avaliador=avaliador, n=n, rng=rng, kappa=kappa,
        )
    if nome == "curriculum":
        return curriculum_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id,
            avaliador=avaliador, n=n, rng=rng, kappa=kappa,
        )
    if nome == "teacher":
        return teacher_removal(
            sol=sol, problema=problema, aula_por_id=aula_por_id, n=n, rng=rng
        )

    raise ValueError(f"Operador de destruicao desconhecido: {nome!r}")
