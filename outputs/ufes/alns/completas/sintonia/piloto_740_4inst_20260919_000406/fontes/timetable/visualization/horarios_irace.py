"""Grades de uma campanha no layout tradicional do exportador UFES."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from timetable.visualization.analise_fo_xlsx import escrever_aba_analise_fo
from timetable.visualization.export_pipeline import _PALETA_HEX, _escrever_grade_na_aba


def prefixos(registros: list[dict]) -> list[str]:
    nomes = [Path(r["selecao"]["instancia"]).stem for r in registros]
    campus = [n.split("_")[0] for n in nomes]
    return campus if len(set(campus)) == len(campus) else nomes


def linhas_alocacoes(registros: list[dict]) -> list[list]:
    linhas = []
    for r in registros:
        aulas = {a["id_aula"]: a for a in r["aulas"]}
        for a in r["depois"]["solucao"]["alocacoes"]:
            aula = aulas[a["id_aula"]]
            linhas.append([
                r["problema"]["nome"], a["id_aula"], a["curso"], a["professor"],
                a["dia"], a["horario"], a["tipo_recurso"], a["recurso"],
                ", ".join(aula["curriculos"]), aula["eh_fixa"],
            ])
    return linhas


def conferir_base(wb: openpyxl.Workbook, registros: list[dict]) -> None:
    """O modo de atualização só altera o visual das mesmas alocações."""
    if "Alocacoes" not in wb or "FO soft" not in wb:
        raise ValueError("Planilha existente sem dados conferíveis; use outro arquivo de saída.")
    atuais = [tuple(row[:10]) for row in wb["Alocacoes"].iter_rows(min_row=6, values_only=True)
              if row[0] is not None]
    if Counter(atuais) != Counter(map(tuple, linhas_alocacoes(registros))):
        raise ValueError("A seleção mudou; gere outro Excel para não misturar avaliações.")
    esperado = []
    for r in registros:
        for k in r["depois"]["avaliacao"]["soft_custos"]:
            esperado.append((r["problema"]["nome"], k, r["pesos_soft"][k],
                             r["antes"]["avaliacao"]["soft_penalidades"][k],
                             r["depois"]["avaliacao"]["soft_penalidades"][k]))
    valores = list(wb["FO soft"].iter_rows(min_row=6, values_only=True))
    encontrados = [tuple(row[:5]) for row in valores if len(row) > 1
                   and row[1] in registros[0]["pesos_soft"]]
    if Counter(esperado) != Counter(encontrados):
        raise ValueError("Componentes da FO da planilha existente divergem da reavaliação.")


def escrever_grades(ws, registro: dict, modo: str) -> None:
    """Usa o mesmo escritor de células do Excel emitido pela CLI."""
    problema = registro["problema"]
    aulas = {a["id_aula"]: a for a in registro["aulas"]}
    alocacoes = registro["depois"]["solucao"]["alocacoes"]
    profs = {a["id_aula"]: a["professor"] for a in alocacoes}
    salas = {a["id_aula"]: a["recurso"] for a in alocacoes}
    alunos = {a: obj["alunos"] for a, obj in aulas.items()}
    disciplinas = sorted({a["codigo_curso"] for a in aulas.values()})
    cores = {d: _PALETA_HEX[i % len(_PALETA_HEX)] for i, d in enumerate(disciplinas)}
    dias, periodos = problema["dias"], problema["horarios_por_dia"]
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    ws.column_dimensions["A"].width = 10
    for i in range(2, dias + 2):
        ws.column_dimensions[get_column_letter(i)].width = 23
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.tabColor = "2F5496"
    entidades = []
    if modo == "Salas":
        for tipo, chave, rotulo in (("SALA", "salas", "Sala"),
                                    ("LAB", "laboratorios", "Laboratório")):
            for nome, recurso in problema[chave].items():
                entidades.append((f"{rotulo} {nome}  (cap. {recurso['capacidade']})",
                                  [a for a in alocacoes if a["recurso"] == nome
                                   and a["tipo_recurso"] == tipo]))
    elif modo == "Professores":
        for nome in sorted(set(profs.values())):
            entidades.append((f"Professor {nome}",
                              [a for a in alocacoes if a["professor"] == nome]))
    else:
        for nome in problema["curriculos"]:
            entidades.append((f"Currículo {nome}",
                              [a for a in alocacoes if nome in aulas[a["id_aula"]]["curriculos"]]))
    linha = 1
    for titulo, selecionadas in entidades:
        grade = [[""] * dias for _ in range(periodos)]
        for a in selecionadas:
            p, d = a["horario"], a["dia"]
            if grade[p][d]:
                raise ValueError(f"Colisão na grade {titulo}: D{d}, P{p}.")
            grade[p][d] = a["id_aula"]
        df = pd.DataFrame(grade, columns=[f"D{d}" for d in range(dias)])
        inicio = linha
        linha = _escrever_grade_na_aba(
            ws, df, titulo, inicio, salas if modo == "Professores" else profs,
            alunos, cores, [len(cores)], dias,
            recurso_por_aula=salas if modo == "Cursos" else None,
        )
        ws.row_dimensions[inicio].height = 28
        ws.row_dimensions[inicio + 1].height = 26
        for i in range(inicio + 2, inicio + 2 + periodos):
            # Mais espaço nos currículos, cuja primeira linha inclui a sala.
            ws.row_dimensions[i].height = 48 if modo == "Cursos" else 38
            for cell in ws[i][:dias + 1]:
                cell.font = Font(name="Arial", size=10, bold=cell.column == 1)
        for a in selecionadas:
            if aulas[a["id_aula"]]["eh_fixa"]:
                celula = ws.cell(inicio + 2 + a["horario"], 2 + a["dia"])
                celula.value = f"{celula.value}\n[fixa]"
                ws.row_dimensions[celula.row].height = 60 if modo == "Cursos" else 48
        ws.row_dimensions[linha - 1].height = 18
    ws.print_options.horizontalCentered = True
    ws.print_area = f"A1:{get_column_letter(dias + 1)}{linha - 2}"
    origem = ("Grade original revalidada" if registro.get("modo_exportacao") ==
              "revalidacao_da_grade_original" else "Grade reproduzida")
    ws.oddFooter.center.text = f"{origem}; D e período são índices da instância."


def tabela(ws, cabecalho: list[str], linhas: list[list], titulo: str) -> None:
    ws.cell(2, 1, titulo).font = Font(name="Arial", bold=True, size=14, color="2F5496")
    ws.sheet_view.showGridLines = False
    for i, linha in enumerate([cabecalho, *linhas], 5):
        for j, valor in enumerate(linha, 1):
            c = ws.cell(i, j, valor)
            c.font = Font(name="Arial", size=10, bold=i == 5,
                          color="FFFFFF" if i == 5 else "202C3A")
            c.alignment = Alignment(vertical="center", wrap_text=True)
            if i == 5:
                c.fill = PatternFill("solid", fgColor="2F5496")
        ws.row_dimensions[i].height = 32 if i == 5 else 28
    for j in range(1, len(cabecalho) + 1):
        ws.column_dimensions[get_column_letter(j)].width = 23 if j != 2 else 30
    ws.freeze_panes = "C6"


def criar_base(registros: list[dict]) -> openpyxl.Workbook:
    """Relatório novo, com avaliações canônicas estáticas (sem nova análise da FO)."""
    from types import SimpleNamespace

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    fo = wb.create_sheet("FO soft")
    linhas = []
    for r in registros:
        antes, depois = (r[lado]["avaliacao"] for lado in ("antes", "depois"))
        for k, custo in depois["soft_custos"].items():
            linhas.append([r["problema"]["nome"], k, r["pesos_soft"][k],
                           antes["soft_penalidades"][k], depois["soft_penalidades"][k],
                           antes["soft_custos"][k], custo, antes["soft_custos"][k] - custo,
                           custo / depois["objetivo"] if depois["objetivo"] else 0])
        linhas.append([r["problema"]["nome"], "TOTAL", None, None, None,
                       antes["objetivo"], depois["objetivo"],
                       antes["objetivo"] - depois["objetivo"], None])
    tabela(fo, ["Instância", "Restrição soft", "Peso", "Penalidade inicial (após construtivo)",
                "Penalidade final (após ALNS)",
                "Custo inicial", "Custo final", "Redução de custo", "Participação na FO"],
           linhas, "Custos soft das execuções revalidadas")
    fo.row_dimensions[5].height = 60
    originais = [r.get("modo_exportacao") == "revalidacao_da_grade_original" for r in registros]
    if all(originais):
        origem = "Grades originais capturadas no racing e revalidadas com fontes congeladas."
    elif any(originais):
        origem = "Grades originais e reproduzidas; consulte o modo de cada exportação."
    else:
        origem = "Custos históricos reproduzidos; as grades originais não foram armazenadas."
    fo.cell(3, 1, origem)
    for row in fo.iter_rows(min_row=6, min_col=9, max_col=9):
        row[0].number_format = "0.0%"
    for r, prefixo in zip(registros, prefixos(registros), strict=True):
        origem = ("Original" if r.get("modo_exportacao") ==
                  "revalidacao_da_grade_original" else "Reprodução")
        escrever_aba_analise_fo(
            wb.create_sheet(f"{prefixo} Análise FO"),
            res=SimpleNamespace(**r["depois"]["avaliacao"]), pesos_soft=r["pesos_soft"],
            nome_construtivo=f"{origem} R{r['selecao']['rodada']} C{r['selecao']['configuration']}",
            variante_janelas="periodos_vagos",
        )
    tabela(wb.create_sheet("Alocacoes"),
           ["Instância", "Aula", "Disciplina", "Professor", "Dia", "Período", "Tipo",
            "Recurso", "Currículos", "Aula fixa"], linhas_alocacoes(registros), "Alocações finais")
    return wb


def atualizar_rotulos_fo(conteudo: bytes) -> bytes:
    """Atualiza dois cabeçalhos sem perder fórmulas nem seus valores em cache."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    raiz = ET.fromstring(conteudo)
    rotulos = {
        "D5": ("Penalidade inicial", "Penalidade inicial (após construtivo)"),
        "E5": ("Penalidade final", "Penalidade final (após ALNS)"),
    }
    alterou = False
    for celula in raiz.iter(f"{ns}c"):
        if celula.get("r") in rotulos:
            antigo, novo = rotulos[celula.get("r")]
            for texto in celula.iter():
                if texto.tag in (f"{ns}v", f"{ns}t") and texto.text == antigo:
                    texto.text = novo
                    alterou = True
    if not alterou:
        return conteudo
    for linha in raiz.iter(f"{ns}row"):
        if linha.get("r") == "5":
            linha.set("ht", str(max(60, float(linha.get("ht", "0")))))
            linha.set("customHeight", "1")
    return ET.tostring(raiz, encoding="utf-8", xml_declaration=True)


def exportar_horarios_irace(registros: list[dict], destino: Path, *, base: Path | None = None) -> None:
    """Preserva abas não visuais ao atualizar; novos arquivos usam os mesmos escritores UFES."""
    wb = openpyxl.load_workbook(base) if base else criar_base(registros)
    if base:
        conferir_base(wb, registros)
    modificadas = set()
    for r, prefixo in zip(registros, prefixos(registros), strict=True):
        for modo in ("Salas", "Professores", "Cursos"):
            nome = f"{prefixo} {modo}"
            if len(nome) > 31:
                raise ValueError("Nome de instância excede o limite das abas Excel.")
            if base and nome not in wb:
                raise ValueError(f"Aba {nome} ausente na base; gerar outro arquivo de saída.")
            indice = wb.sheetnames.index(nome) if nome in wb else len(wb.worksheets)
            if nome in wb:
                del wb[nome]
            ws = wb.create_sheet(nome, indice)
            escrever_grades(ws, r, modo)
            modificadas.add(nome)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="grades_irace_", dir=destino.parent) as tmp:
        temporario = Path(tmp) / "novo.xlsx"
        wb.save(temporario)
        if base:
            # Atualiza somente as grades e a tabela de estilos. Preservar todo o resto
            # também mantém relações de tabelas, shared strings e caches de fórmulas.
            # Neste relatório os nomes/ordem das abas permanecem iguais aos da base.
            alteradas = {f"xl/worksheets/sheet{i}.xml"
                         for i, nome in enumerate(wb.sheetnames, 1) if nome in modificadas}
            alteradas.add("xl/styles.xml")
            aba_fo = f"xl/worksheets/sheet{wb.sheetnames.index('FO soft') + 1}.xml"
            combinado = Path(tmp) / "preservado.xlsx"
            with ZipFile(base) as original, ZipFile(temporario) as novo, ZipFile(combinado, "w") as z:
                for item in original.infolist():
                    conteudo = (novo.read(item.filename) if item.filename in alteradas
                                else original.read(item.filename))
                    if item.filename == aba_fo:
                        conteudo = atualizar_rotulos_fo(conteudo)
                    z.writestr(item, conteudo)
            temporario = combinado
        # Recusa publicar um pacote com relações inválidas, sem tocar no destino.
        conferir = openpyxl.load_workbook(temporario)
        conferir.close()
        temporario.replace(destino)
    wb.close()
