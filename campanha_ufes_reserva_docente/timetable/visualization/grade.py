from __future__ import annotations

import pandas as pd

from timetable.problems.ufes.solution.solucao import Solucao


def construir_grade_recurso(
    sol: Solucao, recurso_codigo: str, dias: int, periodos: int
) -> pd.DataFrame:
    """
    Constrói uma matriz (DataFrame) período × dia para um recurso (sala/lab).
    Cada célula contém o id da aula alocada (ou vazio).

    Layout final:
      - colunas: D0..D{dias-1} (dias no topo)
      - linhas:  P0..P{periodos-1} (períodos na vertical)
    """
    # matriz [horario][dia]
    grade = [[""] * dias for _ in range(periodos)]

    for aula_id, aloc in sol.alocacoes.items():  # ajuste se seu atributo tiver outro nome
        if aloc.recurso.codigo != recurso_codigo:
            continue

        d = aloc.periodo.dia
        p = aloc.periodo.horario

        grade[p][d] = aula_id  # <= note a inversão

    df = pd.DataFrame(
        grade,
        columns=[f"D{d}" for d in range(dias)],  # dias no topo
        index=[f"{p}" for p in range(periodos)],  # períodos na vertical
    )

    return df


def _colocar(grade, p: int, d: int, texto: str):
    """Se já tiver algo no periodo, concatena (evita perder aula em colisão)."""
    if grade[p][d]:
        grade[p][d] = f"{grade[p][d]}\n{texto}"
    else:
        grade[p][d] = texto


def construir_grade_curriculo(
    sol: Solucao,
    curriculo_codigo: str,
    dias: int,
    periodos: int,
    aula_por_id: dict,  # {id_aula: Aula}
) -> pd.DataFrame:
    """
    Grade período × dia para um currículo.
    Usa aula_por_id para descobrir a quais currículos cada aula pertence.
    """
    grade = [[""] * dias for _ in range(periodos)]

    for aula_id, aloc in sol.alocacoes.items():
        aula = aula_por_id.get(aula_id)
        if aula is None:
            continue

        # aula.curriculos pode ser lista/set/etc.
        if curriculo_codigo not in set(aula.curriculos):
            continue

        d = aloc.periodo.dia
        p = aloc.periodo.horario
        _colocar(grade, p, d, aula_id)

    return pd.DataFrame(
        grade,
        columns=[f"D{d}" for d in range(dias)],
        index=[f"{p}" for p in range(periodos)],
    )


def construir_grade_professor(
    sol: Solucao,
    professor: str,
    dias: int,
    periodos: int,
) -> pd.DataFrame:
    """
    Grade período × dia para um professor.
    Aqui uso aloc.professor (como você já usa no prof_por_aula).
    """
    grade = [[""] * dias for _ in range(periodos)]

    for aula_id, aloc in sol.alocacoes.items():
        if getattr(aloc, "professor", None) != professor:
            continue

        d = aloc.periodo.dia
        p = aloc.periodo.horario
        _colocar(grade, p, d, aula_id)

    return pd.DataFrame(
        grade,
        columns=[f"D{d}" for d in range(dias)],
        index=[f"{p}" for p in range(periodos)],
    )
