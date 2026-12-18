"""Grades e FO oficiais do ITC-2007 CB-CTT, derivadas de uma solução final validada."""

from __future__ import annotations

from copy import deepcopy
from io import BytesIO
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from timetable.experiments.itc import envelope_avaliacao, solucao_da_grade
from timetable.problems.itc2007.cb_ctt import avaliar, ler_instancia
from timetable.problems.itc2007.cb_ctt.avaliacao import PESOS, Avaliacao
from timetable.problems.itc2007.cb_ctt.modelo import Alocacao, Instancia, Solucao

_AZUL = "2F5496"
_CABECALHO = "D6E4F0"
_PALETA = ("DCEBFF", "E3F7E8", "FFF4D6", "FADDE1", "EADCF8", "D9F2F2", "FFE3C7")
_BORDA = Border(*(Side(style="thin", color="CBD5E1") for _ in range(4)))
_SOFT = {
    "room_capacity": (
        "Capacidade da sala",
        "Soma dos alunos que excedem a capacidade da sala, em cada aula. É soft no ITC.",
    ),
    "minimum_working_days": (
        "Mínimo de dias de trabalho",
        "Soma dos dias que faltam para o mínimo de cada disciplina.",
    ),
    "curriculum_compactness": (
        "Compactação dos currículos",
        "Aulas sem outra aula do mesmo currículo no período anterior ou seguinte do dia; "
        "uma aula pode contribuir em mais de um currículo.",
    ),
    "room_stability": (
        "Estabilidade de sala",
        "Para cada disciplina, quantidade de salas distintas utilizadas além da primeira.",
    ),
}
_HARD = {
    "lectures": "Aulas faltantes ou excedentes",
    "conflicts": "Conflitos de professor ou currículo",
    "availability": "Indisponibilidades",
    "room_occupation": "Ocupação simultânea da mesma sala",
}


def _celula(ws: Worksheet, linha: int, coluna: int, valor: Any) -> None:
    celula = ws.cell(linha, coluna, valor)
    if isinstance(valor, str):
        celula.data_type = "s"
    celula.font = Font(name="Calibri", size=11, color="172554")
    celula.alignment = Alignment(vertical="center", wrap_text=True)


def _faixa(ws: Worksheet, linha: int, titulo: str, colunas: int) -> None:
    ws.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=colunas)
    _celula(ws, linha, 1, titulo)
    for coluna in range(1, colunas + 1):
        ws.cell(linha, coluna).fill = PatternFill("solid", fgColor=_AZUL)
    ws.cell(linha, 1).font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    ws.row_dimensions[linha].height = 26


def _cabecalho(ws: Worksheet, linha: int, valores: list[str]) -> None:
    for coluna, valor in enumerate(valores, 1):
        _celula(ws, linha, coluna, valor)
        celula = ws.cell(linha, coluna)
        celula.font = Font(name="Calibri", size=11, bold=True, color="172554")
        celula.fill = PatternFill("solid", fgColor=_CABECALHO)
        celula.border = _BORDA
    ws.row_dimensions[linha].height = 30


def _grade(
    ws: Worksheet, linha: int, titulo: str, alocacoes: list[Alocacao],
    inst: Instancia, cores: dict[str, str],
) -> int:
    _faixa(ws, linha, titulo, inst.dias + 1)
    _cabecalho(ws, linha + 1, ["Período / Dia", *[f"D{d}" for d in range(inst.dias)]])
    ocupadas = {(a.dia, a.periodo): a for a in alocacoes}
    if len(ocupadas) != len(alocacoes):
        raise ValueError("Grade ITC contém alocações simultâneas na mesma entidade")
    for periodo in range(inst.periodos_por_dia):
        atual = linha + periodo + 2
        _celula(ws, atual, 1, f"P{periodo}")
        ws.cell(atual, 1).fill = PatternFill("solid", fgColor=_CABECALHO)
        ws.row_dimensions[atual].height = 76
        for dia in range(inst.dias):
            alocacao = ocupadas.get((dia, periodo))
            texto = ""
            cor = "FFFFFF"
            if alocacao is not None:
                curso = inst.disciplinas[alocacao.disciplina]
                texto = (f"{curso.codigo} ({curso.alunos} alunos)\n"
                         f"Prof. {curso.professor}\nSala {alocacao.sala}")
                cor = cores[curso.codigo]
            _celula(ws, atual, dia + 2, texto)
            ws.cell(atual, dia + 2).fill = PatternFill("solid", fgColor=cor)
        for celula in ws[atual][:inst.dias + 1]:
            celula.border = _BORDA
            celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    return linha + inst.periodos_por_dia + 3


def _grades(wb: Workbook, inst: Instancia, sol: Solucao, rotulo: str) -> None:
    cores = {codigo: _PALETA[i % len(_PALETA)]
             for i, codigo in enumerate(sorted(inst.disciplinas))}
    grupos = {
        "Salas": [(f"Sala {codigo} (cap. {sala.capacidade})",
                   [a for a in sol.alocacoes if a.sala == codigo])
                  for codigo, sala in inst.salas.items()],
        "Curriculos": [(f"Currículo {codigo}",
                        [a for a in sol.alocacoes if a.disciplina in membros])
                       for codigo, membros in inst.curriculos.items()],
        "Professores": [(f"Professor {professor}",
                         [a for a in sol.alocacoes
                          if inst.disciplinas[a.disciplina].professor == professor])
                        for professor in sorted({d.professor for d in inst.disciplinas.values()})],
    }
    for nome, blocos in grupos.items():
        ws = wb.create_sheet(nome)
        ws.column_dimensions["A"].width = 16
        for coluna in range(2, inst.dias + 2):
            ws.column_dimensions[get_column_letter(coluna)].width = 28
        _faixa(ws, 1, f"{inst.nome} | ITC-2007 CB-CTT/UD2 | {rotulo}", inst.dias + 1)
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=inst.dias + 1)
        _celula(ws, 2, 1, "Dias D0… e períodos P0… são índices da instância. "
                "As cores identificam disciplinas em todas as abas.")
        ws.row_dimensions[2].height = 34
        linha = 4
        for titulo, alocacoes in blocos:
            linha = _grade(ws, linha, titulo, alocacoes, inst, cores)
        if not blocos:
            _celula(ws, linha, 1, "Nenhuma entidade deste tipo na instância.")
        ws.freeze_panes = "B6"
        ws.print_options.horizontalCentered = True
        ws.print_area = f"A1:{get_column_letter(inst.dias + 1)}{ws.max_row}"


def _analise_fo(
    wb: Workbook, inst: Instancia, av: Avaliacao, registro: dict, rotulo: str,
) -> None:
    ws = wb.create_sheet("Análise FO")
    for coluna, largura in zip("ABCDE", (34, 12, 18, 18, 64), strict=True):
        ws.column_dimensions[coluna].width = largura
    _faixa(ws, 1, f"ANÁLISE FO | ITC-2007 CB-CTT/UD2 | {rotulo.upper()}", 5)
    metadados = [
        ("Instância", inst.nome),
        ("Arquivo de entrada", registro["instancia"]),
        ("SHA-256 da entrada", registro["instancia_sha256"]),
        ("Execução", registro.get("run_id", "")),
        ("Semente da busca", registro.get("seed_brkga", registro.get("seed_alns", ""))),
        ("Estado da solução", f"Factível; {inst.total_aulas} aulas alocadas"),
    ]
    for linha, (chave, valor) in enumerate(metadados, 3):
        _celula(ws, linha, 1, chave)
        ws.merge_cells(start_row=linha, start_column=2, end_row=linha, end_column=5)
        _celula(ws, linha, 2, valor)
        ws.row_dimensions[linha].height = 30 if chave == "Arquivo de entrada" else 24
    _faixa(ws, 10, "Função objetivo oficial: soma dos quatro custos ponderados", 5)
    _cabecalho(ws, 11, ["Componente", "Peso", "Penalidade", "Custo", "O que é contado"])
    for linha, (chave, (nome, descricao)) in enumerate(_SOFT.items(), 12):
        valores = [nome, PESOS[chave], av.penalidades[chave], av.custos[chave], descricao]
        for coluna, valor in enumerate(valores, 1):
            _celula(ws, linha, coluna, valor)
            ws.cell(linha, coluna).border = _BORDA
            if coluna in (2, 3, 4):
                ws.cell(linha, coluna).number_format = "#,##0"
        ws.row_dimensions[linha].height = 62
    _celula(ws, 16, 1, "TOTAL")
    _celula(ws, 16, 4, av.objetivo)
    for celula in ws[16][:5]:
        celula.font = Font(name="Calibri", bold=True, size=11)
        celula.fill = PatternFill("solid", fgColor=_CABECALHO)
        celula.number_format = "#,##0"
    ws.row_dimensions[16].height = 26
    ws.merge_cells("A18:E18")
    _celula(ws, 18, 1, "FO = " + " + ".join(
        f"{PESOS[c]} × {av.penalidades[c]}" for c in _SOFT) + f" = {av.objetivo}")
    ws.row_dimensions[18].height = 26
    _faixa(ws, 20, "Restrições hard: todas devem ter zero violações", 5)
    _cabecalho(ws, 21, ["Restrição", "", "Violações", "", ""])
    for linha, (chave, descricao) in enumerate(_HARD.items(), 22):
        ws.merge_cells(start_row=linha, start_column=1, end_row=linha, end_column=2)
        _celula(ws, linha, 1, descricao)
        _celula(ws, linha, 3, av.violacoes_hard[chave])
        ws.row_dimensions[linha].height = 30
    ws.merge_cells("A27:E27")
    _celula(ws, 27, 1, "Valores recalculados pelo avaliador canônico a partir da grade final. "
            "Capacidade e mínimo de dias são soft; o professor é dado pela disciplina. "
            "A penalidade interna por aulas faltantes não integra a FO oficial.")
    ws.row_dimensions[27].height = 44
    ws.freeze_panes = "B12"
    ws.print_area = "A1:E27"


def exportar_resultado_itc_excel(resultado: dict, diretorio: Path) -> Path:
    """Exporta ALNS ou BRKGA ITC após conferir modelo, entrada, grade e avaliação."""
    if resultado.get("problema") != "itc2007_cbctt":
        raise ValueError("Excel ITC exige um resultado ITC-2007 CB-CTT")
    tipo = resultado.get("tipo")
    if tipo not in {"execucao_alns", "execucao_brkga"}:
        raise ValueError("Excel ITC exige registro canônico de ALNS ou BRKGA")
    if resultado.get("depois") is None:
        raise ValueError("Sem solução final factível para Excel")
    registro = deepcopy(resultado)
    if tipo == "execucao_brkga":
        from timetable.experiments.brkga import detalhar, instancia_salva
    else:
        from timetable.experiments.itc import detalhar
        from timetable.experiments.itc import instancia_do_registro as instancia_salva
    detalhar(registro)
    caminho_instancia = instancia_salva(registro)
    inst = ler_instancia(caminho_instancia)
    sol = solucao_da_grade(registro["depois"]["solucao"])
    av = avaliar(inst, sol)
    if not av.hard_ok:
        raise ValueError("Sem solução final factível para Excel")
    atual = envelope_avaliacao(av)
    campos = ("objetivo", "hard_ok", "soft_custos", "soft_penalidades", "violacoes_hard", "stats")
    if any(atual[c] != resultado["depois"]["avaliacao"][c] for c in campos):
        raise ValueError("Avaliação do Excel ITC diverge do registro final")
    metodo = "BRKGA" if tipo == "execucao_brkga" else "ALNS"
    destino = Path(diretorio) / f"{metodo}_{caminho_instancia.stem}.xlsx"
    if destino.exists():
        raise FileExistsError(f"Excel já existe; use outra pasta: {destino}")
    rotulo = (f"{metodo} final" if registro["execucao_status"] == "concluida"
              else f"{metodo} interrompido: melhor factível")
    wb = Workbook()
    wb.remove(wb.active)
    _grades(wb, inst, sol, rotulo)
    _analise_fo(wb, inst, av, registro, rotulo)
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
    dados = BytesIO()
    wb.save(dados)
    wb.close()
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("xb") as arquivo:
        arquivo.write(dados.getvalue())
    return destino
