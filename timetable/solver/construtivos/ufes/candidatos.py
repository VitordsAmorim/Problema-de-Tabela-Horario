"""Filtra e ordena candidatos admissíveis para inserir aulas na construção UFES."""
from __future__ import annotations

from typing import List, Sequence, Tuple

from timetable.problems.ufes.domain.dominio import Timeslot
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema


def slot_respeita_turnos(problema: Problema, aula: Aula, horario: int) -> bool:
    """
    Retorna True se o período respeita os turnos dos currículos da aula.

    Centralizado aqui para evitar duplicação entre construtivo.py e alns.py.
    """
    if not aula.turnos_curriculos:
        return True
    for nome_turno in aula.turnos_curriculos:
        t = problema.turnos.get(nome_turno)
        if t is None:
            continue
        if t.periodo_inicio <= horario <= t.periodo_fim:
            return True
    return False


def candidatos_ordenados(
    problema: Problema,
    aula: Aula,
    opcoes: Sequence[Timeslot],
    *,
    priorizar_turnos: bool = True,
) -> List[Tuple[Timeslot, str]]:
    """
    Expande pares (opção, professor) e ordena deterministicamente.

    Args:
        priorizar_turnos: Se True (padrão), coloca slots dentro do turno preferido
            da aula antes dos demais. Se False, ordena só por período/dia/recurso/prof
:             usado pelo ruin_recriate onde a prioridade de turno não se aplica.
    """
    candidatos: List[Tuple[Timeslot, str]] = []
    for op in opcoes:
        for prof in aula.professores:
            candidatos.append((op, prof))

    if priorizar_turnos:
        candidatos.sort(
            key=lambda c: (
                0 if slot_respeita_turnos(problema, aula, c[0].periodo.horario) else 1,
                c[0].periodo.horario,
                c[0].periodo.dia,
                c[0].recurso.codigo,
                c[1],
            )
        )
    else:
        candidatos.sort(
            key=lambda c: (c[0].periodo.horario, c[0].periodo.dia, c[0].recurso.codigo, c[1])
        )

    return candidatos
