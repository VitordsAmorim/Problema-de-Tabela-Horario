from __future__ import annotations
from typing import Dict, List

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema


def expandir_aulas(problema: Problema) -> List[Aula]:
    """
    Expande cada curso do problema em aulas individuais.

    Exemplo:
        TecCos (aulas=3) →
            TecCos#1, TecCos#2, TecCos#3
    """
    aulas: List[Aula] = []

    # Pré-processa: curso -> currículos
    curso_para_curriculos: Dict[str, List[str]] = {
        codigo: [] for codigo in problema.cursos
    }

    for cod_curriculo, curriculo in problema.curriculos.items():
        for cod_curso in curriculo.codigos_cursos:
            curso_para_curriculos[cod_curso].append(cod_curriculo)

    # Expansão propriamente dita
    for cod_curso, curso in problema.cursos.items():
        for i in range(1, curso.aulas + 1):
            id_aula = f"{cod_curso}#{i}"

            aula = Aula(
                id_aula=id_aula,
                codigo_curso=cod_curso,
                indice=i,
                professores=curso.professores,
                tipo=curso.tipo,
                alunos=curso.alunos,
                curriculos=curso_para_curriculos.get(cod_curso, []),
            )

            aulas.append(aula)

    return aulas
