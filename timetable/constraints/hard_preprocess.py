from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from timetable.parsing.parser_ctt import Problema
from timetable.domain.slots import Slot


@dataclass(frozen=True)
class HardCache:
    """
    Estruturas pré-computadas para checagem HARD rápida.
    """
    # indisponibilidade: (curso, dia, periodo)
    indisps: Set[Tuple[str, int, int]]

    # fixas: id_aula -> Slot
    fixas_por_aula: Dict[str, Slot]

    # currículo -> turno (Mat/Vesp/...)
    curriculo_para_turno: Dict[str, str]


def construir_cache_hard(problema: Problema) -> HardCache:
    indisps: Set[Tuple[str, int, int]] = set(
        (ind.codigo_curso, ind.dia, ind.periodo) for ind in problema.indisponibilidades
    )

    # fixas por aula (Curso#1, Curso#2, ...)
    por_curso: Dict[str, List[Slot]] = {}
    for af in problema.aulas_fixas:
        por_curso.setdefault(af.codigo_curso, []).append(Slot(af.dia, af.periodo))

    fixas_por_aula: Dict[str, Slot] = {}
    for cod_curso, slots in por_curso.items():
        if cod_curso not in problema.cursos:
            raise ValueError(f"AULAS_FIXAS referencia curso inexistente: {cod_curso!r}")

        total = problema.cursos[cod_curso].aulas
        if len(slots) > total:
            raise ValueError(f"Curso {cod_curso!r} tem {total} aulas, mas {len(slots)} fixas.")

        for idx, slot in enumerate(slots, start=1):
            fixas_por_aula[f"{cod_curso}#{idx}"] = slot

    curriculo_para_turno = {c.codigo: c.turno for c in problema.curriculos.values()}

    return HardCache(
        indisps=indisps,
        fixas_por_aula=fixas_por_aula,
        curriculo_para_turno=curriculo_para_turno,
    )
