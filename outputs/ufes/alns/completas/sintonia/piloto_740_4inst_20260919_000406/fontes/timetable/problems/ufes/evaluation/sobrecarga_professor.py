"""
timetable.problems.ufes.evaluation.sobrecarga_professor
=========================================

Penaliza manhã e noite no mesmo dia e noite seguida de manhã no dia seguinte.
Não impõe máximo de aulas diário/semanal. Vespertino não equivale a noturno.
"""

from __future__ import annotations

from typing import Any, Dict, FrozenSet, List, Optional, Tuple
import unicodedata

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.solution.solucao import Solucao
from timetable.problems.ufes.evaluation.components import SoftResult


def _identificar_turnos(problema: Any) -> Tuple[Optional[FrozenSet[int]], Optional[FrozenSet[int]]]:
    """
    Identifica turnos pelo nome, sem inferir sua natureza pela posição no dia.

    Nomes aceitos, sem distinção de caixa/acentos: M, Mat, Matutino, Manhã;
    N, Not, Noturno, Noite. Outros nomes não representam manhã/noite.
    Sem ambos os turnos, as duas regras de sobrecarga não se aplicam.
    """
    if problema is None:
        raise ValueError("Sobrecarga exige o problema com os nomes dos turnos.")
    turnos = getattr(problema, "turnos", {}) or {}
    mat, noturno = set(), set()
    for turno in turnos.values():
        nome = "".join(
            c for c in unicodedata.normalize("NFD", turno.nome.strip().casefold())
            if not unicodedata.combining(c)
        )
        periodos = range(turno.periodo_inicio, turno.periodo_fim + 1)
        if nome in {"m", "mat", "matutino", "manha"}:
            mat.update(periodos)
        elif nome in {"n", "not", "noturno", "noite"}:
            noturno.update(periodos)
    if mat & noturno:
        raise ValueError("Turnos matutino e noturno sobrepostos.")
    if not mat or not noturno:
        return None, None
    return frozenset(mat), frozenset(noturno)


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
        penaliza a presença de qualquer aula no turno matutino do dia D+1.
        Cada violação gera penalidade += 1.

    Regra 2, Dupla jornada no mesmo dia:
        Se um professor ministra aulas no turno matutino E no turno noturno
        do mesmo dia (independentemente do vespertino), penalidade += 1.

    Identificação de turnos:
        Usa os nomes definidos em _identificar_turnos. Sem manhã ou sem noite,
        a restrição retorna 0, inclusive em uma oferta apenas Mat/Vesp.

    Parâmetros
    ----------
    problema : objeto Problema com atributo ``turnos: Dict[str, Turno]``.
               Cada Turno tem ``periodo_inicio: int`` e ``periodo_fim: int``.
               Obrigatório: None gera erro, sem inferir turnos pelo horizonte.
    """
    periodos_mat, periodos_not = _identificar_turnos(problema)
    if periodos_mat is None or periodos_not is None:
        return SoftResult(
            nome="sobrecarga_professor", penalidade=0.0, breakdown={"por_professor": {}}
        )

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
