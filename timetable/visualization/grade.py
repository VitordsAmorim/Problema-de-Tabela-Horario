from __future__ import annotations
from timetable.solution.solucao import Solucao

import pandas as pd



def construir_grade_recurso(sol: Solucao, recurso_codigo: str, dias: int, periodos: int) -> pd.DataFrame:
    """
    Constrói uma matriz (DataFrame) período × dia para um recurso (sala/lab).
    Cada célula contém o id da aula alocada (ou vazio).

    Layout final:
      - colunas: D0..D{dias-1} (dias no topo)
      - linhas:  P0..P{periodos-1} (períodos na vertical)
    """
    # matriz [periodo][dia]
    grade = [[""] * dias for _ in range(periodos)]

    for aula_id, aloc in sol.alocacoes.items():  # ajuste se seu atributo tiver outro nome
        if aloc.recurso.codigo != recurso_codigo:
            continue

        d = aloc.slot.dia
        p = aloc.slot.periodo

        grade[p][d] = aula_id  # <= note a inversão

    df = pd.DataFrame(
        grade,
        columns=[f"D{d}" for d in range(dias)],         # dias no topo
        index=[f"{p}" for p in range(periodos)],        # períodos na vertical
    )

    return df
