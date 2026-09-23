"""
timetable.solver.construtivos.ufes.explosao
=========================

Reparo por cadeia de ejeção (ejection chain / explosion repair).

Quando o construtivo não consegue alocar uma aula (nenhum periodo viável),
este módulo tenta resolver o conflito deslocando em cascata as aulas que
bloqueiam a posição desejada, até encontrar um periodo livre para a última
aula ejetada da cadeia.

Parâmetros configuráveis (via PARAMETROS_EXPLOSAO em solver/config.py):

    ativada           : bool,           ativa/desativa o reparo (padrão True).
    max_profundidade  : None | int | "auto"
        None  → ilimitado (a cadeia roda até esgotar opções ou ter sucesso).
        int   → limite fixo de passos.
        "auto"→ limite dinâmico = int(total_aulas × fator_limite).
    fator_limite      : float,          usado com max_profundidade="auto".

Estratégia implementada:
    - Profundidade  : ilimitada por padrão (ver acima).
    - Escolha       : aleatória entre as opções com exatamente 1 bloqueador.
    - Ciclos        : controlados por conjunto de slots já tentados como alvo.
    - Aceitação     : imediata (qualquer cadeia que deixe zero falhas é aceita).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import alocar, desalocar
from timetable.problems.ufes.solution.solucao import Alocacao, Solucao

# ---------------------------------------------------------------------------
# Tipos internos
# ---------------------------------------------------------------------------


@dataclass
class _Passo:
    """Registra um passo da cadeia para permitir rollback completo."""

    colocada: Aula  # aula alocada neste passo
    op_nova: Timeslot  # opção escolhida (periodo + recurso)
    prof_novo: str  # professor escolhido
    deslocada: Aula  # aula removida para abrir o periodo
    al_deslocada: Alocacao  # alocação original da aula removida


# ---------------------------------------------------------------------------
# Funções auxiliares internas
# ---------------------------------------------------------------------------


def _rollback(passos: List[_Passo], sol: Solucao, problema: Problema) -> None:
    """
    Desfaz todos os passos da cadeia em ordem reversa, restaurando sol ao
    estado anterior à tentativa de explosão.
    """
    for passo in reversed(passos):
        desalocar(sol, problema, passo.colocada)
        alocar(
            sol,
            problema,
            passo.deslocada,
            passo.al_deslocada.periodo,
            passo.al_deslocada.recurso,
            passo.al_deslocada.professor,
        )


def _bloqueadores(
    sol: Solucao,
    aula: Aula,
    op: Timeslot,
    professor: str,
    horarios_por_dia: int,
) -> Set[str]:
    """
    Retorna o conjunto de id_aula que bloqueiam a alocação de `aula` em
    (op.periodo, op.recurso, professor).  Considera conflitos de recurso,
    professor e currículo.
    """
    t = op.periodo.id_global(horarios_por_dia)
    bloqs: Set[str] = set()

    b = sol.ocupado_curso.get((t, aula.codigo_curso))
    if b:
        bloqs.add(b)

    b = sol.ocupado_recurso.get((t, op.recurso.codigo))
    if b:
        bloqs.add(b)

    b = sol.ocupado_professor.get((t, professor))
    if b:
        bloqs.add(b)

    for cur in aula.curriculos:
        b = sol.ocupado_curriculo.get((t, cur))
        if b:
            bloqs.add(b)

    return bloqs


def _candidatos_ejecao(
    aula: Aula,
    sol: Solucao,
    doms: Dict[str, List[Timeslot]],
    slots_visitados: Set[Tuple[int, str]],
    horarios_por_dia: int,
) -> List[Tuple[Timeslot, str, str]]:
    """
    Percorre o domínio de `aula` e retorna triplas (opcao, professor, id_blocker)
    onde a opção tem exatamente 1 bloqueador e o periodo ainda não foi visitado.

    Opções com 0 bloqueadores são ignoradas (o construtivo já as teria usado).
    Opções com 2+ bloqueadores são ignoradas (mover múltiplos conflitos
    simultaneamente está fora do escopo desta implementação).
    """
    candidatos: List[Tuple[Timeslot, str, str]] = []

    for op in doms.get(aula.id_aula, []):
        t = op.periodo.id_global(horarios_por_dia)
        sk = (t, op.recurso.codigo)
        if sk in slots_visitados:
            continue
        for prof in aula.professores:
            bloqs = _bloqueadores(sol, aula, op, prof, horarios_por_dia)
            if len(bloqs) == 1:
                candidatos.append((op, prof, next(iter(bloqs))))

    return candidatos


def _slot_livre(
    aula: Aula,
    sol: Solucao,
    doms: Dict[str, List[Timeslot]],
    slots_visitados: Set[Tuple[int, str]],
    horarios_por_dia: int,
) -> Optional[Tuple[Timeslot, str]]:
    """
    Procura o primeiro par (opcao, professor) completamente livre para `aula`,
    excluindo slots já visitados pela cadeia.

    Retorna (opcao, professor) ou None se não encontrar.
    """
    for op in doms.get(aula.id_aula, []):
        t = op.periodo.id_global(horarios_por_dia)
        sk = (t, op.recurso.codigo)
        if sk in slots_visitados:
            continue
        for prof in aula.professores:
            if not _bloqueadores(sol, aula, op, prof, horarios_por_dia):
                return op, prof
    return None


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------


def calcular_max_profundidade(
    config: Dict[str, Any],
    total_aulas: int,
) -> Optional[int]:
    """
    Determina o limite de profundidade da cadeia a partir da configuração.

    Modos:
        config["max_profundidade"] = None    → ilimitado (retorna None).
        config["max_profundidade"] = N (int) → limite fixo N.
        config["max_profundidade"] = "auto"  → int(total_aulas × fator_limite),
                                               mínimo 1.
    """
    mp = config.get("max_profundidade")
    if mp is None:
        return None
    if mp == "auto":
        fator = float(config.get("fator_limite", 0.5))
        return max(1, int(total_aulas * fator))
    return int(mp)


def tentar_explosao(
    aula_falha: Aula,
    aula_por_id: Dict[str, Aula],
    sol: Solucao,
    doms: Dict[str, List[Timeslot]],
    problema: Problema,
    rng: random.Random,
    max_profundidade: Optional[int] = None,
) -> bool:
    """
    Tenta alocar `aula_falha` via cadeia de ejeção.

    Algoritmo
    ---------
    1. Para a aula atual (começa com `aula_falha`), busca opções com
       exatamente 1 bloqueador nos slots ainda não visitados.
    2. Escolhe aleatoriamente uma dessas opções.
    3. Remove o bloqueador do periodo escolhido e aloca a aula atual ali.
    4. Verifica se o bloqueador agora tem algum periodo completamente livre:
       - Sim → aloca-o no periodo livre → SUCESSO.
       - Não → o bloqueador vira a nova aula atual e repete o ciclo.
    5. Se não há candidatos de ejeção ou o limite de profundidade é atingido,
       desfaz toda a cadeia (rollback) e retorna False.

    Parâmetros
    ----------
    aula_falha      : aula que não pôde ser alocada pelo construtivo.
    aula_por_id     : mapa id_aula → Aula da instância completa.
    sol             : solução atual (modificada in-place em caso de sucesso).
    doms            : domínios estáticos por id_aula.
    problema        : instância do problema (usado para id_global e horarios_por_dia).
    rng             : gerador de números aleatórios com seed controlada.
    max_profundidade: limite de passos da cadeia (None = ilimitado).

    Retorna
    -------
    True se a aula foi alocada com sucesso; False caso contrário.
    A solução é restaurada ao estado original em caso de falha.
    """
    ppd = problema.horarios_por_dia
    passos: List[_Passo] = []
    slots_visitados: Set[Tuple[int, str]] = set()
    aula_atual = aula_falha

    while True:
        # --- Verificar limite de profundidade --------------------------------
        if max_profundidade is not None and len(passos) >= max_profundidade:
            _rollback(passos, sol, problema)
            return False

        # --- Encontrar candidatos de ejeção para aula_atual -----------------
        candidatos = _candidatos_ejecao(aula_atual, sol, doms, slots_visitados, ppd)

        if not candidatos:
            _rollback(passos, sol, problema)
            return False

        # --- Escolher aleatoriamente -----------------------------------------
        op_esc, prof_esc, id_blocker = rng.choice(candidatos)
        t_esc = op_esc.periodo.id_global(ppd)
        slots_visitados.add((t_esc, op_esc.recurso.codigo))

        # --- Executar passo: remove bloqueador, aloca aula_atual -------------
        blocker = aula_por_id[id_blocker]
        al_blocker = sol.alocacoes[id_blocker]  # salva posição original

        desalocar(sol, problema, blocker)
        alocar(sol, problema, aula_atual, op_esc.periodo, op_esc.recurso, prof_esc)

        passos.append(
            _Passo(
                colocada=aula_atual,
                op_nova=op_esc,
                prof_novo=prof_esc,
                deslocada=blocker,
                al_deslocada=al_blocker,
            )
        )

        # --- Verificar se bloqueador encontra periodo livre ---------------------
        resultado = _slot_livre(blocker, sol, doms, slots_visitados, ppd)
        if resultado is not None:
            op_livre, prof_livre = resultado
            alocar(sol, problema, blocker, op_livre.periodo, op_livre.recurso, prof_livre)
            return True  # SUCESSO

        # --- Continuar cadeia com bloqueador como próximo alvo ---------------
        aula_atual = blocker
