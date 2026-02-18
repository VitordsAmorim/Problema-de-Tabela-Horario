from __future__ import annotations

from pathlib import Path
from matplotlib.backends.backend_pdf import PdfPages

from timetable.visualization.export_pdf import salvar_grade_pdf
from timetable.visualization.grade import (
    construir_grade_curriculo,
    construir_grade_professor,
    construir_grade_recurso,
)
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema


def exportar_pdfs(
    problema: Problema,
    aulas: list[Aula],
    sol,
    dir_pdf: Path,
) -> dict[str, str]:
    """
    Gera os 3 PDFs:
      - horários_por_sala.pdf
      - grades_curriculos.pdf
      - grades_professores.pdf

    Retorna um dict com os caminhos gerados (strings) para log.
    """
    dir_pdf.mkdir(parents=True, exist_ok=True)

    prof_por_aula = {id_aula: al.professor for id_aula, al in sol.alocacoes.items()}
    alunos_por_aula = {a.id_aula: a.alunos for a in aulas}
    aula_por_id = {a.id_aula: a for a in aulas}

    saidas: dict[str, str] = {}

    # 1) PDF único por recurso
    arquivo_unico = dir_pdf / "horarios_por_sala.pdf"
    with PdfPages(str(arquivo_unico)) as pdf:
        for cod in problema.salas:
            df = construir_grade_recurso(sol, cod, problema.dias, problema.periodos_por_dia)
            cap = problema.salas[cod].capacidade
            salvar_grade_pdf(
                df,
                titulo=f"Grade Sala {cod} (cap. {cap})",
                pdf=pdf,
                professor_por_aula=prof_por_aula,
                alunos_por_aula=alunos_por_aula,
            )

        for cod in problema.laboratorios:
            df = construir_grade_recurso(sol, cod, problema.dias, problema.periodos_por_dia)
            cap = problema.laboratorios[cod].capacidade
            salvar_grade_pdf(
                df,
                titulo=f"Grade Lab {cod} (cap. {cap})",
                pdf=pdf,
                professor_por_aula=prof_por_aula,
                alunos_por_aula=alunos_por_aula,
            )

    saidas["por_sala"] = str(arquivo_unico)

    # 2) PDF por currículo
    arquivo_curriculos = dir_pdf / "grades_curriculos.pdf"
    with PdfPages(str(arquivo_curriculos)) as pdf:
        for cur in problema.curriculos:
            df = construir_grade_curriculo(
                sol,
                curriculo_codigo=cur,
                dias=problema.dias,
                periodos=problema.periodos_por_dia,
                aula_por_id=aula_por_id,
            )
            salvar_grade_pdf(
                df,
                titulo=f"Grade Currículo {cur}",
                pdf=pdf,
                professor_por_aula=prof_por_aula,
                alunos_por_aula=alunos_por_aula,
            )

    saidas["curriculos"] = str(arquivo_curriculos)

    # 3) PDF por professor
    arquivo_professores = dir_pdf / "grades_professores.pdf"
    with PdfPages(str(arquivo_professores)) as pdf:
        professores = sorted({al.professor for al in sol.alocacoes.values() if getattr(al, "professor", None)})
        recurso_por_aula = {id_aula: al.recurso.codigo for id_aula, al in sol.alocacoes.items()}

        for prof in professores:
            df = construir_grade_professor(sol, professor=prof, dias=problema.dias, periodos=problema.periodos_por_dia)
            salvar_grade_pdf(
                df,
                titulo=f"Grade Professor {prof}",
                pdf=pdf,
                professor_por_aula=recurso_por_aula,  # 2ª linha vira recurso
                alunos_por_aula=alunos_por_aula,
            )

    saidas["professores"] = str(arquivo_professores)

    return saidas
