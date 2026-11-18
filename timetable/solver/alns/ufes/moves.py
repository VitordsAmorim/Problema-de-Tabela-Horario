"""Troca completa de duas aulas UFES com validação e restauração em caso de falha."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

# from timetable.problems.ufes.constraints.hard_checks import pode_alocar  #  hard_checks.py
from timetable.problems.ufes.constraints.hard_checks import pode_alocar as pode_alocar_hard
from timetable.problems.ufes.constraints.hard_preprocess import HardCache
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.operacoes import alocar, desalocar  # operações na solução
from timetable.problems.ufes.solution.solucao import Solucao


@dataclass(frozen=True)
class SwapResult:
    """Informa se a troca ocorreu e, em caso negativo, o motivo da recusa."""
    ok: bool
    motivo: Optional[str] = None


def tentar_swap_completo(
    sol: Solucao,
    problema: Problema,
    aula_a: Aula,
    aula_b: Aula,
    cache: HardCache,
    checar_regras_de_dominio: bool = True,
) -> SwapResult:
    """
    Swap completo (periodo+recurso) entre duas aulas já alocadas.

    Regras:
      - Só tenta swap se ambas estiverem alocadas.
      - Remove as duas alocações.
      - Tenta realocar A no (periodo,recurso) de B e B no (periodo,recurso) de A
        mantendo o professor original de cada aula.
      - Só confirma se ambos os lados respeitarem HARD (pode_alocar).
      - Se falhar, faz rollback exatamente para o estado original.

    Observação:
      - "swap completo" permite recursos diferentes.
      - Preserva HARD sempre (não faz "quebra e repara").
    """
    if aula_a.id_aula == aula_b.id_aula:
        return SwapResult(False, "Mesma aula (id igual)")

    al_a = sol.alocacoes.get(aula_a.id_aula)
    al_b = sol.alocacoes.get(aula_b.id_aula)

    if al_a is None:
        return SwapResult(False, f"{aula_a.id_aula} não está alocada")
    if al_b is None:
        return SwapResult(False, f"{aula_b.id_aula} não está alocada")

    slot_a, recurso_a, prof_a = al_a.periodo, al_a.recurso, al_a.professor
    slot_b, recurso_b, prof_b = al_b.periodo, al_b.recurso, al_b.professor

    # Se for exatamente o mesmo par (periodo,recurso), o swap não muda nada
    if slot_a == slot_b and recurso_a.codigo == recurso_b.codigo:
        return SwapResult(False, "As duas aulas já estão no mesmo (periodo,recurso)")

    # 1) remove as duas
    desalocar(sol, problema, aula_a)
    desalocar(sol, problema, aula_b)

    # 2) tenta A -> posição de B
    if not pode_alocar_hard(
        sol, problema, aula_a, slot_b, recurso_b, prof_a, cache, checar_regras_de_dominio
    ):
        # rollback
        alocar(sol, problema, aula_a, slot_a, recurso_a, prof_a)
        alocar(sol, problema, aula_b, slot_b, recurso_b, prof_b)
        return SwapResult(
            False, f"HARD falhou: {aula_a.id_aula} não pode ir para posição de {aula_b.id_aula}"
        )

    alocar(sol, problema, aula_a, slot_b, recurso_b, prof_a)

    # 3) tenta B -> posição de A (agora com A já realocada)
    if not pode_alocar_hard(
        sol, problema, aula_b, slot_a, recurso_a, prof_b, cache, checar_regras_de_dominio
    ):
        # rollback completo
        desalocar(sol, problema, aula_a)
        alocar(sol, problema, aula_a, slot_a, recurso_a, prof_a)
        alocar(sol, problema, aula_b, slot_b, recurso_b, prof_b)
        return SwapResult(
            False, f"HARD falhou: {aula_b.id_aula} não pode ir para posição de {aula_a.id_aula}"
        )

    alocar(sol, problema, aula_b, slot_a, recurso_a, prof_b)
    return SwapResult(True, None)
