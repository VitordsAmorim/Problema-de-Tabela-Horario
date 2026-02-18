from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao, Alocacao
from timetable.domain.slots import Slot
from timetable.domain.recursos import Recurso
from timetable.constraints.hard_preprocess import HardCache
from timetable.constraints.hard_checks import violacoes_hard
from timetable.solution.operacoes import alocar, desalocar
from timetable.domain.dominio import OpcaoAlocacao


@dataclass(frozen=True)
class SwapResult:
    ok: bool
    motivo: str = ""


def _opcao_no_dominio(
    doms: Dict[str, List[OpcaoAlocacao]],
    id_aula: str,
    slot: Slot,
    recurso: Recurso,
) -> bool:
    """
    True se (slot, recurso) pertence ao domínio daquela aula.
    """
    opcoes = doms.get(id_aula)
    if not opcoes:
        return False
    for op in opcoes:
        if op.slot == slot and op.recurso.codigo == recurso.codigo:
            return True
    return False


def swap_alocacoes(
    problema: Problema,
    sol: Solucao,
    aula_a: Aula,
    aula_b: Aula,
    doms: Dict[str, List[OpcaoAlocacao]],
    cache: HardCache,
    checar_regras_de_dominio: bool = True,
) -> SwapResult:
    """
    Swap completo (slot,recurso) entre duas aulas já alocadas.

    Regras:
      - Só tenta se as duas aulas estiverem alocadas.
      - Só aceita se os novos pares (slot,recurso) estiverem no DOMÍNIO de cada aula.
      - Só aceita se NÃO violar HARD (incluindo conflitos de recurso/prof/currículo/curso
        e as regras locais: fixa/indisp/tipo/capacidade etc).
      - Professores permanecem os mesmos (professor escolhido para cada aula).

    Estratégia:
      - Desaloca temporariamente as duas (pra não acusar conflito entre elas mesmas).
      - Checa HARD para as duas propostas.
      - Se ok, aplica; se não, reverte.
    """
    id_a = aula_a.id_aula
    id_b = aula_b.id_aula

    al_a = sol.obter(id_a)
    al_b = sol.obter(id_b)

    if al_a is None or al_b is None:
        return SwapResult(False, "swap exige as duas aulas alocadas")

    # Propostas (swap completo)
    novo_a_slot, novo_a_recurso, novo_a_prof = al_b.slot, al_b.recurso, al_a.professor
    novo_b_slot, novo_b_recurso, novo_b_prof = al_a.slot, al_a.recurso, al_b.professor

    # 1) domínios
    if not _opcao_no_dominio(doms, id_a, novo_a_slot, novo_a_recurso):
        return SwapResult(False, f"novo par de A fora do domínio: {id_a} -> ({novo_a_slot},{novo_a_recurso.codigo})")
    if not _opcao_no_dominio(doms, id_b, novo_b_slot, novo_b_recurso):
        return SwapResult(False, f"novo par de B fora do domínio: {id_b} -> ({novo_b_slot},{novo_b_recurso.codigo})")

    # 2) tira as duas do estado atual
    desalocar(sol, problema, aula_a)
    desalocar(sol, problema, aula_b)

    # 3) checa HARD simultâneo no estado "sem elas"
    erros_a = violacoes_hard(
        sol=sol,
        problema=problema,
        aula=aula_a,
        slot=novo_a_slot,
        recurso=novo_a_recurso,
        professor=novo_a_prof,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
    )
    if erros_a:
        # rollback
        alocar(sol, problema, aula_a, al_a.slot, al_a.recurso, al_a.professor)
        alocar(sol, problema, aula_b, al_b.slot, al_b.recurso, al_b.professor)
        return SwapResult(False, f"HARD falhou para A: {erros_a[0]}")

    erros_b = violacoes_hard(
        sol=sol,
        problema=problema,
        aula=aula_b,
        slot=novo_b_slot,
        recurso=novo_b_recurso,
        professor=novo_b_prof,
        cache=cache,
        checar_regras_de_dominio=checar_regras_de_dominio,
    )
    if erros_b:
        # rollback
        alocar(sol, problema, aula_a, al_a.slot, al_a.recurso, al_a.professor)
        alocar(sol, problema, aula_b, al_b.slot, al_b.recurso, al_b.professor)
        return SwapResult(False, f"HARD falhou para B: {erros_b[0]}")

    # 4) aplica swap
    alocar(sol, problema, aula_a, novo_a_slot, novo_a_recurso, novo_a_prof)
    alocar(sol, problema, aula_b, novo_b_slot, novo_b_recurso, novo_b_prof)

    return SwapResult(True, "ok")
