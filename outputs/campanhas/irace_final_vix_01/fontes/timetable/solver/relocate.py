from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from timetable.models.aula import Aula
from timetable.models.problema import Problema
from timetable.solution.solucao import Solucao
from timetable.domain.slots import Periodo
from timetable.domain.recursos import Recurso
from timetable.constraints.hard_preprocess import HardCache
from timetable.constraints.hard_checks import pode_alocar as pode_alocar_hard
from timetable.solution.operacoes import alocar, desalocar
from timetable.solver.types import RelocateResult


def tentar_relocate(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    novo_slot: Periodo,
    novo_recurso: Recurso,
    cache: HardCache,
    *,
    checar_regras_de_dominio: bool = True,
) -> RelocateResult:
    """
    Move uma aula já alocada para (novo_slot, novo_recurso) preservando professor.
    Faz rollback se HARD falhar.
    """
    al_ant = sol.alocacoes.get(aula.id_aula)
    if al_ant is None:
        return RelocateResult(False, f"{aula.id_aula} não está alocada")

    slot_ant, recurso_ant, prof = al_ant.periodo, al_ant.recurso, al_ant.professor

    # Se não muda nada, evita trabalho
    if slot_ant == novo_slot and recurso_ant.codigo == novo_recurso.codigo:
        return RelocateResult(False, "Relocate não muda nada")

    # remove
    desalocar(sol, problema, aula)

    # tenta alocar na nova posição
    if not pode_alocar_hard(
        sol, problema, aula, novo_slot, novo_recurso, prof, cache, checar_regras_de_dominio
    ):
        # rollback
        alocar(sol, problema, aula, slot_ant, recurso_ant, prof)
        return RelocateResult(False, "HARD falhou no relocate")

    # confirma
    alocar(sol, problema, aula, novo_slot, novo_recurso, prof)
    return RelocateResult(True, None)
