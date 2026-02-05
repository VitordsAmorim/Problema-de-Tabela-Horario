from __future__ import annotations

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.domain.slots import Slot
from timetable.domain.recursos import Recurso
from timetable.solution.solucao import Solucao, Alocacao


def pode_alocar(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    slot: Slot,
    recurso: Recurso,
    professor: str,
) -> bool:
    """
    Checa restrições HARD básicas usando os índices da solução.

    HARD (neste nível):
    - recurso não pode estar ocupado no slot
    - professor não pode estar ocupado no slot
    - currículos da aula não podem estar ocupados no slot
    """
    t = slot.id_global(problema.periodos_por_dia)

    # 1) recurso ocupado
    if (t, recurso.codigo) in sol.ocupado_recurso:
        return False

    # 2) professor ocupado
    if (t, professor) in sol.ocupado_professor:
        return False

    # 3) currículos ocupados
    for cur in aula.curriculos:
        if (t, cur) in sol.ocupado_curriculo:
            return False

    return True


def alocar(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    slot: Slot,
    recurso: Recurso,
    professor: str,
) -> None:
    """
    Registra a alocação e atualiza os índices.
    Assuma que pode_alocar(...) foi checado antes.
    """
    t = slot.id_global(problema.periodos_por_dia)

    sol.alocacoes[aula.id_aula] = Alocacao(slot=slot, recurso=recurso, professor=professor)

    sol.ocupado_recurso[(t, recurso.codigo)] = aula.id_aula
    sol.ocupado_professor[(t, professor)] = aula.id_aula
    sol.ocupado_curso[(t, aula.codigo_curso)] = aula.id_aula

    for cur in aula.curriculos:
        sol.ocupado_curriculo[(t, cur)] = aula.id_aula


def desalocar(sol: Solucao, problema: Problema, aula: Aula) -> None:
    """
    Remove uma alocação existente e limpa os índices.
    """
    al = sol.alocacoes.pop(aula.id_aula, None)
    if al is None:
        return

    t = al.slot.id_global(problema.periodos_por_dia)

    sol.ocupado_recurso.pop((t, al.recurso.codigo), None)
    sol.ocupado_professor.pop((t, al.professor), None)
    sol.ocupado_curso.pop((t, aula.codigo_curso), None)


    for cur in aula.curriculos:
        sol.ocupado_curriculo.pop((t, cur), None)
