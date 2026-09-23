"""Planilha da comparação UFES/ALNS, sem dependências de runtimes externos.

O avaliador produz o relatório; este módulo apenas confere e apresenta seus valores.
As fórmulas têm caches explícitos para leitores que não recalculam arquivos XLSX.
"""

from __future__ import annotations

import io
import math
from pathlib import Path
from typing import Any

import xlsxwriter
from openpyxl import load_workbook

from timetable.problems.ufes.referencia_institucional import COMPONENTES

AZUL = "#17365D"
CLARO = "#D9EAF7"
VERDE = "#E2F0D9"
CINZA = "#E7E6E6"


def _conferir_valores(relatorio: dict[str, Any]) -> None:
    componentes = relatorio["componentes"]
    if len(componentes) != len(COMPONENTES) or {item["componente"] for item in componentes} != set(
        COMPONENTES
    ):
        raise ValueError("Esperados os seis componentes distintos da FO.")

    def conferir(a: float, b: float) -> None:
        if not (math.isfinite(a) and math.isfinite(b)) or not math.isclose(
            a, b, rel_tol=1e-12, abs_tol=1e-9
        ):
            raise ValueError("A decomposição da FO não fecha com os totais do avaliador.")

    resumo = relatorio["resumo"]
    for origem in ("ufes", "alns"):
        for item in componentes:
            conferir(item["peso"] * item[f"penalidade_{origem}"], item[f"custo_{origem}"])
        conferir(sum(item[f"custo_{origem}"] for item in componentes), resumo[f"fo_{origem}"])
    conferir(resumo["reducao"], resumo["fo_ufes"] - resumo["fo_alns"])
    if resumo["fo_ufes"]:
        conferir(resumo["reducao_percentual"], 100 * resumo["reducao"] / resumo["fo_ufes"])
    elif resumo["reducao_percentual"] is not None:
        raise ValueError("Redução percentual deve ser indefinida quando a FO UFES é zero.")


def _montar_planilha(wb: xlsxwriter.Workbook, relatorio: dict[str, Any]) -> None:
    def formato(**opcoes):
        return wb.add_format({"font_name": "Arial", "font_size": 10, "valign": "vcenter", **opcoes})

    corpo = formato(text_wrap=True)
    numero = formato(num_format="0.##")
    percentual = formato(num_format="0.0%")
    titulo = formato(bold=True, font_size=14, font_color=AZUL)
    cabecalho = formato(bold=True, font_color="white", bg_color=AZUL, text_wrap=True)
    total = formato(bold=True, bg_color=CINZA, num_format="0.##")

    def aba(nome, descricao, larguras):
        sheet = wb.add_worksheet(nome)
        sheet.hide_gridlines(2)
        sheet.set_default_row(30)
        sheet.set_row(0, 8)
        sheet.merge_range(1, 0, 1, max(1, len(larguras) - 1), descricao, titulo)
        sheet.freeze_panes(5, 0)
        for coluna, largura in enumerate(larguras):
            sheet.set_column(coluna, coluna, largura, corpo)
        return sheet

    def tabela(sheet, headers, rows, nome):
        sheet.set_row(4, 32)
        sheet.write_row(4, 0, headers, cabecalho)
        if rows:
            sheet.add_table(
                4,
                0,
                4 + len(rows),
                len(headers) - 1,
                {
                    "name": nome,
                    "style": "Table Style Medium 2",
                    "data": rows,
                    "columns": [{"header": h, "header_format": cabecalho} for h in headers],
                },
            )
            for i, row in enumerate(rows, 5):
                # Dimensiona textos longos; não depende do autoajuste do aplicativo leitor.
                linhas = max(
                    sum(max(1, math.ceil(len(trecho) / 50)) for trecho in str(v).split("\n"))
                    for v in row
                )
                sheet.set_row(i, max(30, 15 * linhas + 8))

    resumo = relatorio["resumo"]
    sheet = aba("Resumo", "Comparação da grade UFES com a solução ALNS", [80, 22])
    sheet.write_row("A5", ["Indicador", "Valor"], cabecalho)
    sheet.write_column(
        "A6",
        [
            "FO UFES projetada",
            "FO ALNS",
            "Redução absoluta",
            "Redução percentual",
            "UFES factível",
            "ALNS factível",
            "Aulas UFES / total",
            "Aulas ALNS / total",
        ],
    )
    for cell, formula, value in (
        ("B6", "='Componentes FO'!D11", resumo["fo_ufes"]),
        ("B7", "='Componentes FO'!F11", resumo["fo_alns"]),
        ("B8", "=B6-B7", resumo["reducao"]),
    ):
        sheet.write_formula(cell, formula, numero, value)
    sheet.write_formula(
        "B9",
        '=IF(B6=0,"",B8/B6)',
        percentual,
        resumo["reducao"] / resumo["fo_ufes"] if resumo["fo_ufes"] else "",
    )
    sheet.write_column(
        "B10",
        [
            "SIM" if resumo["hard_ufes"] else "NÃO",
            "SIM" if resumo["hard_alns"] else "NÃO",
            f"{resumo['aulas_ufes']} / {relatorio['avaliacao_ufes']['stats']['total_aulas']}",
            f"{resumo['aulas_alns']} / {relatorio['avaliacao_alns']['stats']['total_aulas']}",
        ],
    )
    sheet.merge_range("A15:B15", "Leitura principal", formato(bold=True, bg_color=CLARO))
    sheet.merge_range(
        "A16:B18",
        (
            "A FO menor é melhor. A comparação usa os mesmos seis componentes, pesos e validador. "
            "A referência UFES é projetada na malha de 2 horas. Como suas salas reais não estão "
            "no CSV, foi construída uma atribuição factível com estabilidade de sala igual a "
            "zero; isso favorece a referência. Os detalhes são um retrato da avaliação no JSON."
        ),
        corpo,
    )

    itens = relatorio["componentes"]
    sheet = aba(
        "Componentes FO", "Decomposição da função objetivo", [30, 12, 18, 18, 18, 18, 22, 12]
    )
    sheet.freeze_panes(4, 0)
    sheet.set_row(3, 36)
    sheet.write_row(
        "A4",
        [
            "Componente",
            "Peso",
            "Penalidade UFES",
            "Custo UFES",
            "Penalidade ALNS",
            "Custo ALNS",
            "Δ custo (ALNS−UFES)",
            "Melhor",
        ],
        cabecalho,
    )
    for row, item in enumerate(itens, 5):
        u, a = item["custo_ufes"], item["custo_alns"]
        sheet.write_string(row - 1, 0, item["nome"])
        for col, key in ((1, "peso"), (2, "penalidade_ufes"), (4, "penalidade_alns")):
            sheet.write_number(row - 1, col, item[key], numero)
        for col, formula, value in (
            ("D", f"=B{row}*C{row}", u),
            ("F", f"=B{row}*E{row}", a),
            ("G", f"=F{row}-D{row}", a - u),
            (
                "H",
                f'=IF(D{row}=F{row},"Empate",IF(D{row}<F{row},"UFES","ALNS"))',
                "Empate" if u == a else "UFES" if u < a else "ALNS",
            ),
        ):
            sheet.write_formula(f"{col}{row}", formula, numero, value)
    sheet.write_row("A11", ["TOTAL"] + [None] * 7, total)
    for cell, formula, value in (
        ("D11", "=SUM(D5:D10)", resumo["fo_ufes"]),
        ("F11", "=SUM(F5:F10)", resumo["fo_alns"]),
        ("G11", "=F11-D11", -resumo["reducao"]),
    ):
        sheet.write_formula(cell, formula, total, value)
    for operador, cor in (("<", VERDE), (">", "#FCE4D6")):
        sheet.conditional_format(
            "G5:G10",
            {
                "type": "cell",
                "criteria": operador,
                "value": 0,
                "format": formato(bg_color=cor),
            },
        )
    chart = wb.add_chart({"type": "bar"})
    for origem, coluna, cor in (("ufes", "D", "#5B9BD5"), ("alns", "F", "#70AD47")):
        chart.add_series(
            {
                "name": f"='Componentes FO'!${coluna}$4",
                "categories": "='Componentes FO'!$A$5:$A$10",
                "values": f"='Componentes FO'!${coluna}$5:${coluna}$10",
                "categories_data": [item["nome"] for item in itens],
                "values_data": [item[f"custo_{origem}"] for item in itens],
                "fill": {"color": cor},
                "border": {"none": True},
            }
        )
    chart.set_title({"name": "Custo ponderado por componente"})
    chart.set_legend({"position": "top"})
    chart.set_size({"width": 720, "height": 420})
    sheet.insert_chart("J4", chart)

    for origem in ("ufes", "alns"):
        sheet = aba(
            f"Penalidades {origem.upper()}",
            f"Ocorrências da FO — {origem.upper()}",
            [29, 28, 14, 14, 12, 12, 12, 58, 58],
        )
        campos = (
            "componente_nome",
            "entidade",
            "dia",
            "horario",
            "penalidade",
            "peso",
            "custo",
            "motivo",
            "contexto",
        )
        tabela(
            sheet,
            [
                "Componente",
                "Entidade",
                "Dia",
                "Horário",
                "Penalidade",
                "Peso",
                "Custo",
                "Por quê",
                "Contexto",
            ],
            [[evento[k] for k in campos] for evento in relatorio[f"penalidades_{origem}"]],
            f"Penalidades{origem.title()}Table",
        )

    sheet = aba(
        "Comparação por curso",
        "Mudanças de horário e recurso por curso",
        [25, 34, 12, 32, 32, 15, 20, 20, 15, 24],
    )
    campos = (
        "curso",
        "disciplina",
        "turma",
        "horarios_ufes",
        "horarios_alns",
        "mudou_horario",
        "recursos_ufes",
        "recursos_alns",
        "mudou_recurso",
        "professores_alns",
    )

    def linha(item, chaves):
        return [
            ("SIM" if item[k] else "NÃO") if isinstance(item[k], bool) else item[k] for k in chaves
        ]

    cursos = relatorio["comparacao_cursos"]
    tabela(
        sheet,
        [
            "Curso",
            "Disciplina",
            "Turma",
            "Horários UFES",
            "Horários ALNS",
            "Mudou horário",
            "Recurso UFES*",
            "Recurso ALNS",
            "Mudou recurso",
            "Professor",
        ],
        [linha(item, campos) for item in cursos],
        "ComparacaoCursosTable",
    )
    if cursos:
        sheet.conditional_format(
            f"F6:F{5 + len(cursos)}",
            {
                "type": "text",
                "criteria": "containing",
                "value": "SIM",
                "format": formato(bg_color="#FFF2CC", bold=True),
            },
        )

    sheet = aba(
        "Alocações",
        "Alocações atômicas reavaliadas",
        [27, 24, 24, 34, 12, 24, 10, 28, 13, 13, 13, 13, 13],
    )
    campos = (
        "origem",
        "id_aula",
        "curso",
        "disciplina",
        "turma",
        "professor",
        "alunos",
        "curriculos",
        "tipo",
        "fixa",
        "dia",
        "horario",
        "recurso",
    )
    tabela(
        sheet,
        [
            "Origem",
            "ID aula",
            "Curso",
            "Disciplina",
            "Turma",
            "Professor",
            "Alunos",
            "Currículos",
            "Tipo",
            "Fixa",
            "Dia",
            "Horário",
            "Recurso",
        ],
        [linha(item, campos) for item in relatorio["alocacoes"]],
        "AlocacoesTable",
    )

    for origem, cor in (("ufes", CLARO), ("alns", VERDE)):
        sheet = aba(
            f"Grade {origem.upper()}",
            f"Representação visual — {origem.upper()}",
            [14, 33, 33, 33, 33, 33],
        )
        sheet.freeze_panes(4, 0)
        faixa = formato(bold=True, bg_color=cor)
        horario = formato(bg_color=CINZA)
        aula = formato(bg_color="#F8FBFE", text_wrap=True)
        row = 4
        for grade in relatorio[f"grades_{origem}"]:
            sheet.merge_range(row, 0, row, 5, grade["curriculo"], faixa)
            sheet.write_row(
                row + 1, 0, ["Horário", "Segunda", "Terça", "Quarta", "Quinta", "Sexta"], cabecalho
            )
            for i, valores in enumerate(grade["matriz"], row + 2):
                sheet.write(i, 0, valores[0], horario)
                sheet.write_row(i, 1, valores[1:], aula)
                linhas = max(
                    sum(max(1, math.ceil(len(t) / 30)) for t in str(v).split("\n"))
                    for v in valores[1:]
                )
                sheet.set_row(i, max(52, 15 * linhas + 8))
            row += len(grade["matriz"]) + 3

    sheet = aba("Metodologia", "Metodologia, premissas e rastreabilidade", [28, 110])
    meta = relatorio["metadados"]
    campos = [
        ("Instância", "instancia"),
        ("SHA-256 da instância", "instancia_sha256"),
        ("Referência UFES", "referencia"),
        ("SHA-256 da referência", "referencia_sha256"),
        ("Execução ALNS", "resultado_alns"),
        ("SHA-256 da execução", "resultado_alns_sha256"),
        ("Run ID ALNS", "run_id_alns"),
        ("Seed ALNS", "seed_alns"),
        ("Variante de janelas", "variante_janelas"),
        ("Salas da referência", "observacao_salas"),
        ("Projeção temporal", "observacao_projecao"),
    ]
    rows = [[nome, meta[chave]] for nome, chave in campos]
    hashseed = meta.get("pythonhashseed")
    rows.insert(8, ["PYTHONHASHSEED", hashseed if hashseed is not None else "não registrado"])
    rows += [
        ["Interpretação do Δ", "Δ custo = ALNS − UFES; valor negativo favorece o ALNS."],
        [
            "Critério de comparação",
            "Ambas as soluções são reavaliadas pelo avaliador canônico atual; FO menor é melhor.",
        ],
    ]
    tabela(sheet, ["Item", "Valor"], rows, "MetodologiaTable")


def gerar_comparacao_excel(
    relatorio: dict[str, Any], saida: Path, previews: Path | None = None
) -> None:
    """Exporta nove abas e, opcionalmente, diagnósticos tabulares; recusa sobrescrita."""
    saida = Path(saida)
    if saida.exists():
        raise FileExistsError(f"Comparação já existe: {saida}")
    if previews is not None and Path(previews).exists():
        raise FileExistsError(f"Diagnósticos já existem: {previews}")
    _conferir_valores(relatorio)
    buffer = io.BytesIO()
    with xlsxwriter.Workbook(
        buffer,
        {
            "in_memory": True,
            "strings_to_formulas": False,
            "strings_to_urls": False,
        },
    ) as wb:
        _montar_planilha(wb, relatorio)
    buffer.seek(0)
    leitura = load_workbook(buffer, read_only=True, data_only=True)
    try:
        if len(leitura.sheetnames) != 9:
            raise ValueError("Planilha incompleta.")
        if any(cell.data_type == "e" for sheet in leitura for row in sheet for cell in row):
            raise ValueError("Erro na planilha exportada.")
        for cell, chave in (("B6", "fo_ufes"), ("B7", "fo_alns"), ("B8", "reducao")):
            if not math.isclose(
                leitura["Resumo"][cell].value,
                relatorio["resumo"][chave],
                rel_tol=1e-12,
                abs_tol=1e-9,
            ):
                raise ValueError("Cache da planilha diverge do relatório.")
    finally:
        leitura.close()
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("xb") as arquivo:
        arquivo.write(buffer.getvalue())
    if previews is not None:
        from timetable.visualization.diagnosticos_excel import gerar_diagnosticos

        gerar_diagnosticos(saida, Path(previews))
