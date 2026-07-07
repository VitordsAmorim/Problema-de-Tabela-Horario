from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional
from matplotlib.backends.backend_pdf import PdfPages

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from timetable.visualization.analise_fo_xlsx import escrever_aba_analise_fo
from timetable.visualization.export_pdf import salvar_grade_pdf
from timetable.visualization.grade import (
    construir_grade_curriculo,
    construir_grade_professor,
    construir_grade_recurso,
)
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema

# ---------------------------------------------------------------------------
# Paleta de cores (mesma do PDF) — mapeada para fills do openpyxl
# ---------------------------------------------------------------------------
_PALETA_HEX = [
    "FFDCEBFF",  # azul bem claro
    "FFE3F7E8",  # verde bem claro
    "FFFFF4D6",  # amarelo bem claro
    "FFFADDE1",  # rosa bem claro
    "FFEADCF8",  # roxo bem claro
    "FFD9F2F2",  # ciano bem claro
    "FFFFE3C7",  # laranja bem claro
    "FFE8E8E8",  # cinza bem claro
]
_COR_TITULO = "FF2F5496"  # azul escuro (header do PDF de análise)
_COR_CABECALHO = "FFD6E4F0"  # azul claro (cabeçalho de coluna/linha)
_BORDA = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def _fill(hex_argb: str) -> PatternFill:
    return PatternFill(fill_type="solid", fgColor=hex_argb)


def _extrair_disciplina(texto: str) -> str:
    """'ArcTec#3' → 'ArcTec'"""
    s = str(texto).strip()
    return s.split("#", 1)[0].strip() if "#" in s else s


def _escrever_grade_na_aba(
    ws,
    df,
    titulo: str,
    linha_inicio: int,
    prof_por_aula: dict[str, str],
    alunos_por_aula: dict[str, int],
    cor_por_disciplina: dict[str, str],
    idx_cor_ref: list[int],
    n_dias: int,
    recurso_por_aula: dict[str, str] | None = None,
) -> int:
    """
    Escreve um bloco de grade (título + cabeçalho + dados) na worksheet a
    partir de `linha_inicio`.  Retorna a próxima linha livre após o bloco.

    O DataFrame tem linhas=períodos, colunas=dias (D0, D1, …).
    """
    # --- linha de título ------------------------------------------------
    n_colunas = n_dias + 1  # coluna de período + dias
    ws.merge_cells(
        start_row=linha_inicio,
        start_column=1,
        end_row=linha_inicio,
        end_column=n_colunas,
    )
    cel_titulo = ws.cell(row=linha_inicio, column=1, value=titulo)
    cel_titulo.font = Font(bold=True, color="FFFFFFFF", size=11)
    cel_titulo.fill = _fill(_COR_TITULO)
    cel_titulo.alignment = Alignment(horizontal="center", vertical="center")
    cel_titulo.border = _BORDA

    # --- linha de cabeçalho (Período/Dia | D0 | D1 | …) ----------------
    linha_cabecalho = linha_inicio + 1
    ws.cell(row=linha_cabecalho, column=1, value="Per\\Dia").font = Font(bold=True)
    ws.cell(row=linha_cabecalho, column=1).fill = _fill(_COR_CABECALHO)
    ws.cell(row=linha_cabecalho, column=1).border = _BORDA
    ws.cell(row=linha_cabecalho, column=1).alignment = Alignment(horizontal="center")

    for j, col_nome in enumerate(df.columns, start=2):
        c = ws.cell(row=linha_cabecalho, column=j, value=col_nome)
        c.font = Font(bold=True)
        c.fill = _fill(_COR_CABECALHO)
        c.border = _BORDA
        c.alignment = Alignment(horizontal="center")

    # --- linhas de dados ------------------------------------------------
    linha_dados = linha_cabecalho + 1
    for i_per, (per_label, row) in enumerate(df.iterrows()):
        linha_atual = linha_dados + i_per

        # rótulo do período
        rp = ws.cell(row=linha_atual, column=1, value=str(per_label))
        rp.font = Font(bold=True)
        rp.fill = _fill(_COR_CABECALHO)
        rp.border = _BORDA
        rp.alignment = Alignment(horizontal="center", vertical="center")

        for j, aula_id in enumerate(row, start=2):
            texto = str(aula_id).strip() if aula_id else ""
            c = ws.cell(row=linha_atual, column=j)
            c.border = _BORDA
            c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")

            if not texto:
                c.fill = _fill("FFFFFFFF")
                continue

            # conteúdo: "ArcTec#3 (42) - sala\nProfessor"
            prof = prof_por_aula.get(texto, "")
            alunos = alunos_por_aula.get(texto, None)
            sala = recurso_por_aula.get(texto, "") if recurso_por_aula else ""
            linha1 = texto if alunos is None else f"{texto} ({alunos})"
            if sala:
                linha1 = f"{linha1} - {sala}"
            c.value = f"{linha1}\n{prof}" if prof else linha1

            # cor por disciplina
            disc = _extrair_disciplina(texto)
            if disc not in cor_por_disciplina:
                cor_por_disciplina[disc] = _PALETA_HEX[idx_cor_ref[0] % len(_PALETA_HEX)]
                idx_cor_ref[0] += 1
            c.fill = _fill(cor_por_disciplina[disc])

    proxima_livre = linha_dados + len(df) + 1  # +1 de separação
    return proxima_livre


def exportar_excel_horarios(
    problema: Problema,
    aulas: list[Aula],
    sol,
    dir_xlsx: Path,
    nome_arquivo: str = "horarios.xlsx",
    *,
    res: Any | None = None,
    pesos_soft: Optional[Dict[str, float]] = None,
    nome_construtivo: str = "",
    variante_janelas: str = "v1",
) -> str:
    """
    Gera um arquivo Excel com abas espelhando os PDFs:
      - Salas       → grade por sala/laboratório
      - Curriculos  → grade por currículo
      - Professores → grade por professor
      - Análise FO  → tabelas do `analise_fo.pdf` (resumo + detalhes),
                      apenas quando `res` e `pesos_soft` forem fornecidos.

    Cada aba empilha verticalmente todos os blocos (um por entidade),
    com título, cabeçalho de dias e linhas de períodos, com formatação
    e cores equivalentes ao PDF.

    Retorna o caminho do arquivo gerado (string).
    """
    dir_xlsx.mkdir(parents=True, exist_ok=True)
    caminho = dir_xlsx / nome_arquivo

    prof_por_aula = {
        id_a: al.professor for id_a, al in sol.alocacoes.items() if getattr(al, "professor", None)
    }
    alunos_por_aula = {a.id_aula: a.alunos for a in aulas}
    recurso_por_aula = {
        id_a: al.recurso.codigo
        for id_a, al in sol.alocacoes.items()
        if getattr(al, "recurso", None)
    }
    aula_por_id = {a.id_aula: a for a in aulas}

    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # remove a aba vazia padrão

    n_dias = problema.dias
    n_periodos = problema.horarios_por_dia

    # largura fixa das colunas: col 1 = rótulo período, restantes = dias
    def _ajustar_colunas(ws: openpyxl.worksheet.worksheet.Worksheet) -> None:
        ws.column_dimensions["A"].width = 10
        for j in range(2, n_dias + 2):
            ws.column_dimensions[get_column_letter(j)].width = 22
        # altura padrão das linhas de dados
        ws.sheet_format.defaultRowHeight = 36

    # ------------------------------------------------------------------ #
    # ABA 1 — Salas                                                       #
    # ------------------------------------------------------------------ #
    ws_salas = wb.create_sheet("Salas")
    _ajustar_colunas(ws_salas)
    cor_disc: dict[str, str] = {}
    idx_cor = [0]
    linha = 1

    for cod, sala in problema.salas.items():
        df = construir_grade_recurso(sol, cod, n_dias, n_periodos)
        titulo = f"Sala {cod}  (cap. {sala.capacidade})"
        linha = _escrever_grade_na_aba(
            ws_salas,
            df,
            titulo,
            linha,
            prof_por_aula,
            alunos_por_aula,
            cor_disc,
            idx_cor,
            n_dias,
        )

    for cod, lab in problema.laboratorios.items():
        df = construir_grade_recurso(sol, cod, n_dias, n_periodos)
        titulo = f"Laboratório {cod}  (cap. {lab.capacidade})"
        linha = _escrever_grade_na_aba(
            ws_salas,
            df,
            titulo,
            linha,
            prof_por_aula,
            alunos_por_aula,
            cor_disc,
            idx_cor,
            n_dias,
        )

    # ------------------------------------------------------------------ #
    # ABA 2 — Currículos                                                  #
    # ------------------------------------------------------------------ #
    ws_cur = wb.create_sheet("Curriculos")
    _ajustar_colunas(ws_cur)
    cor_disc = {}
    idx_cor = [0]
    linha = 1

    for cur in problema.curriculos:
        df = construir_grade_curriculo(
            sol,
            curriculo_codigo=cur,
            dias=n_dias,
            periodos=n_periodos,
            aula_por_id=aula_por_id,
        )
        linha = _escrever_grade_na_aba(
            ws_cur,
            df,
            f"Currículo {cur}",
            linha,
            prof_por_aula,
            alunos_por_aula,
            cor_disc,
            idx_cor,
            n_dias,
            recurso_por_aula=recurso_por_aula,
        )

    # ------------------------------------------------------------------ #
    # ABA 3 — Professores                                                 #
    # ------------------------------------------------------------------ #
    ws_prof = wb.create_sheet("Professores")
    _ajustar_colunas(ws_prof)
    cor_disc = {}
    idx_cor = [0]
    linha = 1

    professores = sorted(
        {al.professor for al in sol.alocacoes.values() if getattr(al, "professor", None)}
    )

    for prof in professores:
        df = construir_grade_professor(sol, professor=prof, dias=n_dias, periodos=n_periodos)
        # na aba de professores, a 2ª linha da célula mostra a sala
        linha = _escrever_grade_na_aba(
            ws_prof,
            df,
            f"Professor {prof}",
            linha,
            recurso_por_aula,
            alunos_por_aula,
            cor_disc,
            idx_cor,
            n_dias,
        )

    # ------------------------------------------------------------------ #
    # ABA 4 — Análise FO (opcional)                                      #
    # ------------------------------------------------------------------ #
    if res is not None and pesos_soft is not None:
        ws_fo = wb.create_sheet("Análise FO")
        escrever_aba_analise_fo(
            ws_fo,
            res=res,
            pesos_soft=pesos_soft,
            nome_construtivo=nome_construtivo,
            variante_janelas=variante_janelas,
        )

    for _ws in wb.worksheets:
        _ws.sheet_view.showGridLines = False

    wb.save(str(caminho))
    return str(caminho)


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
    arquivo_unico = dir_pdf / "04_horarios_por_sala.pdf"
    with PdfPages(str(arquivo_unico)) as pdf:
        for cod in problema.salas:
            df = construir_grade_recurso(sol, cod, problema.dias, problema.horarios_por_dia)
            cap = problema.salas[cod].capacidade
            salvar_grade_pdf(
                df,
                titulo=f"Grade Sala {cod} (cap. {cap})",
                pdf=pdf,
                professor_por_aula=prof_por_aula,
                alunos_por_aula=alunos_por_aula,
            )

        for cod in problema.laboratorios:
            df = construir_grade_recurso(sol, cod, problema.dias, problema.horarios_por_dia)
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
    arquivo_curriculos = dir_pdf / "05_grades_curriculos.pdf"
    with PdfPages(str(arquivo_curriculos)) as pdf:
        for cur in problema.curriculos:
            df = construir_grade_curriculo(
                sol,
                curriculo_codigo=cur,
                dias=problema.dias,
                periodos=problema.horarios_por_dia,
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
    arquivo_professores = dir_pdf / "06_grades_professores.pdf"
    with PdfPages(str(arquivo_professores)) as pdf:
        professores = sorted(
            {al.professor for al in sol.alocacoes.values() if getattr(al, "professor", None)}
        )
        recurso_por_aula = {id_aula: al.recurso.codigo for id_aula, al in sol.alocacoes.items()}

        for prof in professores:
            df = construir_grade_professor(
                sol, professor=prof, dias=problema.dias, periodos=problema.horarios_por_dia
            )
            salvar_grade_pdf(
                df,
                titulo=f"Grade Professor {prof}",
                pdf=pdf,
                professor_por_aula=recurso_por_aula,  # 2ª linha vira recurso
                alunos_por_aula=alunos_por_aula,
            )

    saidas["professores"] = str(arquivo_professores)

    return saidas
