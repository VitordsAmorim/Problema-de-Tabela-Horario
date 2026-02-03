from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema

from timetable.domain.slots import Slot, gerar_slots, chave_slot
from timetable.domain.recursos import Recurso, recursos_eligiveis


@dataclass(frozen=True)
class OpcaoAlocacao:
    """
    Uma opção possível para alocar uma aula: (slot, recurso).
    """
    slot: Slot
    recurso: Recurso


def _mapa_aulas_fixas(problema: Problema) -> Dict[str, Slot]:
    """
    Mapa: codigo_curso -> Slot fixo
    OBS: no seu toy, há mais de uma linha de aula fixa para o mesmo curso.
         Isso indica múltiplas aulas fixas. Como ainda estamos no nível "curso",
         a gente vai tratar isso no nível "Aula" mais adiante.

    Por enquanto: retorna mapa por (curso) apenas se houver 1 fixo.
    Se houver múltiplos fixos no mesmo curso, a gente NÃO força aqui.
    """
    por_curso: Dict[str, List[Slot]] = {}
    for af in problema.aulas_fixas:
        por_curso.setdefault(af.codigo_curso, []).append(Slot(af.dia, af.periodo))

    # Mantém somente cursos com exatamente 1 aula fixa.
    fixas_unicas: Dict[str, Slot] = {}
    for cod, slots in por_curso.items():
        if len(slots) == 1:
            fixas_unicas[cod] = slots[0]
    return fixas_unicas


def _set_indisponibilidades(problema: Problema) -> Set[Tuple[str, Tuple[int, int]]]:
    """
    Conjunto de (codigo_curso, (dia, periodo)) indisponíveis.
    """
    s: Set[Tuple[str, Tuple[int, int]]] = set()
    for ind in problema.indisponibilidades:
        s.add((ind.codigo_curso, (ind.dia, ind.periodo)))
    return s


def dominio_por_aula(problema: Problema, aula: Aula) -> List[OpcaoAlocacao]:
    """
    Calcula o domínio para UMA aula.

    Regras aplicadas:
    - tipo e capacidade do recurso (salas/labs)
    - indisponibilidades do curso
    - (opcional simples) se o curso tiver exatamente 1 aula fixa, força o slot

    Importante:
    - ainda NÃO checa conflitos com outras aulas (isso é no solver/solução).
    """
    indisp = _set_indisponibilidades(problema)
    fixas_unicas = _mapa_aulas_fixas(problema)

    recursos = recursos_eligiveis(problema, aula)
    if not recursos:
        return []

    # slots possíveis (todos, filtrando indisponibilidade)
    slots_possiveis = []
    for slot in gerar_slots(problema):
        if (aula.codigo_curso, chave_slot(slot)) in indisp:
            continue
        slots_possiveis.append(slot)

    # se houver 1 fixa única por curso, força o slot
    if aula.codigo_curso in fixas_unicas:
        slot_fixo = fixas_unicas[aula.codigo_curso]
        slots_possiveis = [slot_fixo] if slot_fixo in slots_possiveis else []

    opcoes: List[OpcaoAlocacao] = []
    for slot in slots_possiveis:
        for r in recursos:
            opcoes.append(OpcaoAlocacao(slot=slot, recurso=r))

    return opcoes


def dominios(problema: Problema, aulas: List[Aula]) -> Dict[str, List[OpcaoAlocacao]]:
    """
    Calcula o domínio para TODAS as aulas.
    Retorna um dict: id_aula -> lista de opções.
    """
    d: Dict[str, List[OpcaoAlocacao]] = {}
    for a in aulas:
        d[a.id_aula] = dominio_por_aula(problema, a)
    return d
