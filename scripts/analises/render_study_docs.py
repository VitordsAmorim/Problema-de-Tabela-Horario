from __future__ import annotations

import html
import re
from pathlib import Path

from markdown import Markdown
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, StyleSheet1, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "gerados"
MD_PATH = OUT_DIR / "documentacao_projeto_timetable.md"
HTML_PATH = OUT_DIR / "documentacao_projeto_timetable.html"
PDF_PATH = OUT_DIR / "documentacao_projeto_timetable.pdf"
TITLE = "Documentacao Didatica do Projeto de Tabela-Horario"


def _registrar_fontes() -> tuple[str, str]:
    candidatos = [
        ("Arial", Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        ("SegoeUI", Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/segoeuib.ttf")),
        ("Verdana", Path("C:/Windows/Fonts/verdana.ttf"), Path("C:/Windows/Fonts/verdanab.ttf")),
    ]
    for nome, normal, bold in candidatos:
        if normal.exists() and bold.exists():
            if nome not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(nome, str(normal)))
            nome_bold = f"{nome}-Bold"
            if nome_bold not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(nome_bold, str(bold)))
            return nome, nome_bold
    return "Helvetica", "Helvetica-Bold"


FONT_NAME, FONT_BOLD = _registrar_fontes()


def _render_html(markdown_text: str) -> str:
    md = Markdown(extensions=["fenced_code", "toc", "tables"])
    body_html = md.convert(markdown_text)
    toc_html = md.toc
    css = """
:root {
  --bg: #f5f2ea;
  --paper: #fffdf8;
  --ink: #1c1a17;
  --muted: #6c655b;
  --line: #d7cfbf;
  --accent: #9f4d1c;
  --accent-soft: #f2e5d8;
  --shadow: 0 16px 40px rgba(51, 40, 24, 0.10);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: Georgia, "Times New Roman", serif;
  background:
    radial-gradient(circle at top left, rgba(159, 77, 28, 0.08), transparent 26%),
    linear-gradient(180deg, #f8f5ee 0%, #f1ece2 100%);
  color: var(--ink);
}
.layout {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  min-height: 100vh;
}
aside {
  position: sticky;
  top: 0;
  align-self: start;
  height: 100vh;
  overflow-y: auto;
  padding: 28px 22px;
  border-right: 1px solid var(--line);
  background: rgba(255, 253, 248, 0.88);
  backdrop-filter: blur(10px);
}
.brand {
  margin-bottom: 22px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--line);
}
.brand h1 {
  margin: 0 0 8px;
  font-size: 1.3rem;
  line-height: 1.2;
}
.brand p {
  margin: 0;
  color: var(--muted);
  font-size: 0.95rem;
  line-height: 1.5;
}
.toc ul {
  list-style: none;
  padding-left: 0;
  margin: 0;
}
.toc a {
  display: block;
  padding: 7px 10px;
  margin: 2px 0;
  color: var(--ink);
  text-decoration: none;
  border-radius: 10px;
  line-height: 1.35;
}
.toc a:hover {
  background: var(--accent-soft);
  color: var(--accent);
}
.toc ul ul {
  padding-left: 12px;
  border-left: 1px solid var(--line);
  margin-left: 8px;
}
main { padding: 44px 40px 80px; }
article {
  max-width: 980px;
  margin: 0 auto;
  background: var(--paper);
  border: 1px solid rgba(215, 207, 191, 0.9);
  border-radius: 28px;
  padding: 48px 54px;
  box-shadow: var(--shadow);
}
h1, h2, h3, h4 {
  font-family: "Palatino Linotype", "Book Antiqua", Georgia, serif;
}
h1 {
  font-size: 2.3rem;
  margin-top: 0;
  line-height: 1.15;
}
h2 {
  margin-top: 2.8rem;
  font-size: 1.65rem;
  padding-top: 0.4rem;
  border-top: 1px solid var(--line);
}
h3 {
  margin-top: 2rem;
  font-size: 1.18rem;
  color: var(--accent);
}
p, li {
  font-size: 1.03rem;
  line-height: 1.75;
}
p code, li code {
  background: #f1ebe1;
  border: 1px solid #e4d9c7;
  border-radius: 6px;
  padding: 0.08rem 0.32rem;
  font-size: 0.93em;
}
pre {
  overflow-x: auto;
  padding: 16px 18px;
  background: #241f1a;
  color: #f6efe7;
  border-radius: 14px;
  font-size: 0.92rem;
  line-height: 1.55;
}
@media (max-width: 1080px) {
  .layout { grid-template-columns: 1fr; }
  aside {
    position: static;
    height: auto;
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }
  main { padding: 22px 16px 36px; }
  article { padding: 28px 20px; border-radius: 18px; }
}
"""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(TITLE)}</title>
  <style>{css}</style>
</head>
<body>
  <div class="layout">
    <aside>
      <div class="brand">
        <h1>{html.escape(TITLE)}</h1>
        <p>Guia de estudo, entendimento do codigo e apoio a escrita academica.</p>
      </div>
      <nav class="toc">{toc_html}</nav>
    </aside>
    <main>
      <article>{body_html}</article>
    </main>
  </div>
</body>
</html>
"""


def _styles() -> StyleSheet1:
    styles = getSampleStyleSheet()
    styles["Normal"].fontName = FONT_NAME
    styles["Normal"].fontSize = 10.8
    styles["Normal"].leading = 16
    styles["BodyText"].fontName = FONT_NAME
    styles["BodyText"].fontSize = 10.8
    styles["BodyText"].leading = 16
    styles.add(ParagraphStyle(name="DocTitle", parent=styles["Title"], fontName=FONT_BOLD, fontSize=22, leading=28, alignment=TA_CENTER, textColor=colors.HexColor("#3F2416"), spaceAfter=16))
    styles.add(ParagraphStyle(name="DocHeading1", parent=styles["Heading1"], fontName=FONT_BOLD, fontSize=16, leading=22, textColor=colors.HexColor("#6B3415"), spaceBefore=16, spaceAfter=8))
    styles.add(ParagraphStyle(name="DocHeading2", parent=styles["Heading2"], fontName=FONT_BOLD, fontSize=13, leading=18, textColor=colors.HexColor("#8D4A1F"), spaceBefore=12, spaceAfter=6))
    styles.add(ParagraphStyle(name="DocBullet", parent=styles["Normal"], fontName=FONT_NAME, fontSize=10.8, leading=16, leftIndent=12, spaceAfter=3))
    styles.add(ParagraphStyle(name="DocCode", parent=styles["Code"], fontName="Courier", fontSize=8.8, leading=11.5, backColor=colors.HexColor("#F4EFE7"), borderPadding=8, borderColor=colors.HexColor("#D9CEBD"), borderWidth=0.5, borderRadius=5, spaceBefore=4, spaceAfter=8))
    return styles


def _inline_to_para(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r'<font face="Courier">\1</font>', text)
    return text


def _story_from_markdown(markdown_text: str):
    styles = _styles()
    story = []
    in_code = False
    code_lines: list[str] = []
    paragraph_lines: list[str] = []
    bullets: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph_lines
        if paragraph_lines:
            texto = " ".join(linha.strip() for linha in paragraph_lines).strip()
            if texto:
                story.append(Paragraph(_inline_to_para(texto), styles["Normal"]))
            paragraph_lines = []

    def flush_bullets() -> None:
        nonlocal bullets
        if bullets:
            for item in bullets:
                story.append(Paragraph(f"• {_inline_to_para(item)}", styles["DocBullet"]))
            bullets = []
            story.append(Spacer(1, 4))

    def flush_code() -> None:
        nonlocal code_lines
        if code_lines:
            story.append(Preformatted("\n".join(code_lines), styles["DocCode"]))
            code_lines = []

    for linha in markdown_text.splitlines():
        if linha.startswith("```"):
            flush_paragraph()
            flush_bullets()
            if in_code:
                flush_code()
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(linha)
            continue
        if not linha.strip():
            flush_paragraph()
            flush_bullets()
            continue
        if linha.startswith("# "):
            flush_paragraph()
            flush_bullets()
            story.append(Paragraph(_inline_to_para(linha[2:].strip()), styles["DocTitle"]))
            story.append(Spacer(1, 8))
            continue
        if linha.startswith("## "):
            flush_paragraph()
            flush_bullets()
            story.append(Spacer(1, 8))
            story.append(Paragraph(_inline_to_para(linha[3:].strip()), styles["DocHeading1"]))
            continue
        if linha.startswith("### "):
            flush_paragraph()
            flush_bullets()
            story.append(Paragraph(_inline_to_para(linha[4:].strip()), styles["DocHeading2"]))
            continue
        if re.match(r"^\d+\.\s+", linha):
            flush_paragraph()
            bullets.append(re.sub(r"^\d+\.\s+", "", linha).strip())
            continue
        if linha.startswith("- "):
            flush_paragraph()
            bullets.append(linha[2:].strip())
            continue
        paragraph_lines.append(linha)

    flush_paragraph()
    flush_bullets()
    flush_code()
    story.append(PageBreak())
    story.append(Paragraph("Fim da documentacao.", styles["DocHeading2"]))
    return story


def _header_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont(FONT_NAME, 9)
    canvas.setFillColor(colors.HexColor("#6A5C4D"))
    canvas.drawString(doc.leftMargin, A4[1] - 1.2 * cm, TITLE)
    canvas.drawRightString(A4[0] - doc.rightMargin, 1.2 * cm, f"Pagina {canvas.getPageNumber()}")
    canvas.restoreState()


def _render_pdf(markdown_text: str) -> None:
    doc = SimpleDocTemplate(str(PDF_PATH), pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2.3 * cm, bottomMargin=2.0 * cm, title=TITLE, author="Codex")
    doc.build(_story_from_markdown(markdown_text), onFirstPage=_header_footer, onLaterPages=_header_footer)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Aceita a entrada anterior sem voltar a gerar documentação em outputs/.
    entrada = MD_PATH if MD_PATH.exists() else (
        ROOT / "outputs/documentacao" / MD_PATH.name)
    markdown_text = entrada.read_text(encoding="utf-8")
    HTML_PATH.write_text(_render_html(markdown_text), encoding="utf-8")
    _render_pdf(markdown_text)
    print(f"Markdown: {entrada}")
    print(f"HTML: {HTML_PATH}")
    print(f"PDF: {PDF_PATH}")


if __name__ == "__main__":
    main()
