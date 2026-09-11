"""
timetable.evaluation.sobrecarga_professor
=========================================

Penaliza dupla jornada nos turnos extremos e transição do último turno
para o primeiro do dia seguinte. Não impõe máximo de aulas diário/semanal.
"""

from __future__ import annotations

from typing import Any, Dict, FrozenSet, List, Optional, Set, Tuple

from timetable.models.aula import Aula
from timetable.solution.solucao import Solucao
from timetable.evaluation.components import SoftResult


def _identificar_turnos(problema: Any) -> Tuple[Optional[FrozenSet[int]], Optional[FrozenSet[int]]]:
    """
    Identifica os conjuntos de períodos do turno matutino e do turno noturno
    a partir dos turnos definidos no problema.

    Estratégia: ordena todos os turnos pelo período de início.
      - matutino = turno com menor período de início (o mais cedo do dia).
      - noturno  = turno com maior período de início (o mais tarde do dia).

    Se existir apenas um turno, retorna (None, None): a restrição não se aplica.
    Se existirem exatamente dois turnos, o primeiro é matutino e o segundo é
    considerado noturno para efeito da restrição.
    """
    turnos = getattr(problema, "turnos", {}) or {}
    if len(turnos) < 2:
        return None, None

    ordenados = sorted(turnos.values(), key=lambda t: t.periodo_inicio)
    turno_mat = ordenados[0]
    turno_not = ordenados[-1]

    periodos_mat = frozenset(range(turno_mat.periodo_inicio, turno_mat.periodo_fim + 1))
    periodos_not = frozenset(range(turno_not.periodo_inicio, turno_not.periodo_fim + 1))
    return periodos_mat, periodos_not


def sobrecarga_professor(
    sol: Solucao,
    aula_por_id: Dict[str, Aula],
    horarios_por_dia: int,
    dias: int,
    problema: Any = None,
) -> SoftResult:
    """
    Penaliza dois padrões de sobrecarga de professor baseados nos turnos do problema.

    Regra 1, Transição noturno → matutino (dias consecutivos):
        Se um professor ministra qualquer aula no turno noturno do dia D,
        ele não pode ter qualquer aula no turno matutino do dia D+1.
        Cada violação gera penalidade += 1.

    Regra 2, Dupla jornada no mesmo dia:
        Se um professor ministra aulas no turno matutino E no turno noturno
        do mesmo dia (independentemente do vespertino), penalidade += 1.

    Identificação de turnos:
        O turno matutino é o de menor período de início; o noturno, o de maior.
        Se o problema tiver apenas um turno definido, a restrição retorna 0.

    Parâmetros
    ----------
    problema : objeto Problema com atributo ``turnos: Dict[str, Turno]``.
               Cada Turno tem ``periodo_inicio: int`` e ``periodo_fim: int``.
               Se None, o comportamento legado (último → primeiro período) é mantido.
    """
    # --- identificação dos períodos de cada turno extremo -------------------
    periodos_mat: Optional[FrozenSet[int]] = None
    periodos_not: Optional[FrozenSet[int]] = None

    if problema is not None:
        periodos_mat, periodos_not = _identificar_turnos(problema)
        if periodos_mat is None or periodos_not is None:
            return SoftResult(
                nome="sobrecarga_professor", penalidade=0.0, breakdown={"por_professor": {}}
            )

    # fallback legado: usa primeiro e último período absoluto
    if periodos_mat is None or periodos_not is None:
        periodos_mat = frozenset({0})
        periodos_not = frozenset({horarios_por_dia - 1})

    # --- coleta períodos alocados por professor e dia -----------------------
    periodos_por_prof_dia: Dict[str, Dict[int, List[int]]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue
        prof = getattr(al, "professor", None)
        if not prof:
            continue
        dia = al.periodo.dia
        horario = al.periodo.horario
        periodos_por_prof_dia.setdefault(prof, {}).setdefault(dia, []).append(horario)

    # --- avaliação por professor --------------------------------------------
    penalidade_total = 0.0
    detalhe: Dict[str, Any] = {"por_professor": {}}

    for prof, por_dia in periodos_por_prof_dia.items():
        ocorrencias_transicao: List[Dict[str, Any]] = []
        ocorrencias_dupla: List[Dict[str, Any]] = []

        # Regra 2, dupla jornada no mesmo dia
        for d in range(dias):
            ps = set(por_dia.get(d, []))
            tem_mat = bool(ps & periodos_mat)
            tem_not = bool(ps & periodos_not)
            if tem_mat and tem_not:
                ocorrencias_dupla.append(
                    {
                        "dia": d,
                        "periodos_mat": sorted(ps & periodos_mat),
                        "periodos_not": sorted(ps & periodos_not),
                    }
                )

        # Regra 1, transição noturno (dia D) → matutino (dia D+1)
        for d in range(dias - 1):
            ps_d = set(por_dia.get(d, []))
            ps_d1 = set(por_dia.get(d + 1, []))

            tem_not_d = bool(ps_d & periodos_not)
            tem_mat_d1 = bool(ps_d1 & periodos_mat)

            if tem_not_d and tem_mat_d1:
                ocorrencias_transicao.append(
                    {
                        "dia_noturno": d,
                        "dia_matutino": d + 1,
                        "periodos_not": sorted(ps_d & periodos_not),
                        "periodos_mat": sorted(ps_d1 & periodos_mat),
                    }
                )

        pen_prof = float(len(ocorrencias_transicao) + len(ocorrencias_dupla))
        penalidade_total += pen_prof

        detalhe["por_professor"][prof] = {
            "penalidade": pen_prof,
            "transicao_noturno_matutino": ocorrencias_transicao,
            "dupla_jornada": ocorrencias_dupla,
        }

    return SoftResult(
        nome="sobrecarga_professor",
        penalidade=float(penalidade_total),
        breakdown=detalhe,
    )
