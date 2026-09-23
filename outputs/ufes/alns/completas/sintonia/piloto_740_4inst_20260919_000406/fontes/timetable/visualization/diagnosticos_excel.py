"""Prévias tabulares de diagnóstico, sem Excel, Node ou serviços externos.

São recortes dos valores salvos, não uma renderização do layout pelo Excel:
gráficos e formatação condicional devem ser consultados no próprio XLSX.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from matplotlib.font_manager import FontProperties, findfont
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFont


def gerar_diagnosticos(planilha: Path, destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=False)
    wb = load_workbook(planilha, data_only=True)
    fonte = ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans")), 14)
    forte = ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans", weight="bold")), 14)
    medidor = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    inspecao = []

    def quebrar(texto, largura, font):
        linhas = []
        for paragrafo in texto.split("\n"):
            atual = ""
            for char in paragrafo:
                if atual and medidor.textlength(atual + char, font=font) > largura:
                    linhas.append(atual)
                    atual = ""
                atual += char
            linhas.append(atual)
        return linhas

    try:
        for sheet in wb:
            colunas = sheet.max_column
            limite = min(35, sheet.max_row)
            xs = [20]
            for c in range(1, colunas + 1):
                # O writer pode agrupar colunas adjacentes na mesma dimensão.
                dimensao = next(
                    (d for d in sheet.column_dimensions.values() if d.min <= c <= d.max), None
                )
                largura = dimensao.width if dimensao else 15
                xs.append(xs[-1] + min(650, max(90, int(largura * 7))))
            mesclas = {sheet.cell(m.min_row, m.min_col).coordinate: m for m in sheet.merged_cells}
            linhas_desenho = []
            ys = [70]
            for r in range(1, limite + 1):
                celulas = []
                for c in range(1, colunas + 1):
                    cell = sheet.cell(r, c)
                    if cell.value is None:
                        continue
                    mescla = mesclas.get(cell.coordinate)
                    fim = mescla.max_col if mescla else c
                    texto = str(cell.value)
                    if isinstance(cell.value, (int, float)):
                        texto = (
                            f"{cell.value:.1%}" if "%" in cell.number_format else f"{cell.value:g}"
                        )
                    font = forte if cell.font.bold else fonte
                    linhas = quebrar(texto, xs[fim] - xs[c - 1] - 16, font)
                    celulas.append((cell, c, fim, linhas, font))
                altura = max([26] + [18 * len(item[3]) + 12 for item in celulas])
                linhas_desenho.append(celulas)
                ys.append(ys[-1] + altura)
            imagem = Image.new("RGB", (xs[-1] + 20, ys[-1] + 30), "white")
            draw = ImageDraw.Draw(imagem)
            draw.text(
                (20, 12),
                f"{sheet.title} — prévia tabular, linhas 1–{limite}",
                fill="#17365D",
                font=forte,
            )
            draw.text(
                (20, 36),
                "Gráficos e formatação condicional disponíveis no XLSX.",
                fill="#555555",
                font=fonte,
            )
            for i, celulas in enumerate(linhas_desenho):
                for cell, c, fim, linhas, font in celulas:
                    cor = cell.fill.fgColor
                    fundo = (
                        f"#{cor.rgb[-6:]}"
                        if cor.type == "rgb" and cor.rgb != "00000000"
                        else "white"
                    )
                    draw.rectangle(
                        (xs[c - 1], ys[i], xs[fim], ys[i + 1]), fill=fundo, outline="#DDDDDD"
                    )
                    cor_fonte = cell.font.color
                    texto_cor = (
                        f"#{cor_fonte.rgb[-6:]}"
                        if cor_fonte and cor_fonte.type == "rgb"
                        else "#1F2937"
                    )
                    draw.multiline_text(
                        (xs[c - 1] + 8, ys[i] + 6),
                        "\n".join(linhas),
                        font=font,
                        fill=texto_cor,
                        spacing=3,
                    )
            nome = unicodedata.normalize("NFKD", sheet.title).encode("ascii", "ignore").decode()
            nome = re.sub(r"[^A-Za-z0-9_-]+", "_", nome).lower()
            imagem.save(destino / f"{nome}.png")
            inspecao.append(
                {
                    "aba": sheet.title,
                    "linhas": sheet.max_row,
                    "colunas": colunas,
                    "recorte": f"A1:{get_column_letter(colunas)}{limite}",
                }
            )
    finally:
        wb.close()
    (destino / "inspecao.json").write_text(
        json.dumps(inspecao, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
