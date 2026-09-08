from pathlib import Path
import hashlib
import json
import math
import subprocess
from pypdf import PdfReader
from PIL import Image, ImageDraw

raiz = Path.cwd()
destino = raiz / "outputs/pdfqa_20260908/final_poppler"
destino.mkdir(parents=True, exist_ok=True)
fontes = {
    "artigo": raiz / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/build/tabela_horario.pdf",
    "dissertacao": raiz / "Artigo_Dissertacao/dissertacao_mestrado/build/dissertacao-vitor_amorim.pdf",
}
resumo = {}
for nome, fonte in fontes.items():
    leitor = PdfReader(fonte)
    if nome == "artigo":
        assert len(leitor.pages) <= 14, "Artigo excede 14 páginas"
    textos = [pagina.extract_text() or "" for pagina in leitor.pages]
    assert not any("Rascunho: estudo em execução" in t for t in textos)
    assert not any("??" in t for t in textos), "Referência não resolvida"
    subprocess.run(["pdftoppm", "-r", "90", "-png", str(fonte), str(destino / nome)], check=True)
    imagens = sorted(destino.glob(f"{nome}-*.png"))
    assert len(imagens) == len(leitor.pages)
    cols = 4 if nome == "artigo" else 5
    largura, altura = (280, 415) if nome == "artigo" else (220, 330)
    contato = Image.new("RGB", (cols * largura, math.ceil(len(imagens)/cols)*altura), "#dddddd")
    d = ImageDraw.Draw(contato)
    for i, path in enumerate(imagens):
        im = Image.open(path)
        im.thumbnail((largura-12, altura-25))
        x, y = (i % cols)*largura, (i // cols)*altura
        contato.paste(im, (x+6,y+20))
        d.text((x+7,y+4), f"{nome} - {i+1}", fill="black")
    contato.save(destino / f"{nome}_contato.jpg", quality=90)
    resumo[nome] = {"arquivo": str(fonte), "paginas": len(leitor.pages),
        "sha256": hashlib.sha256(fonte.read_bytes()).hexdigest(),
        "paginas_conferir": {termo: [i+1 for i,t in enumerate(textos) if termo in t]
            for termo in ["Abstract", "Ficha provisória", "Elite histórica menos", "Convergência em 1500", "Custos ponderados antes"]}}
(destino / "verificacao.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(resumo, ensure_ascii=False, indent=2))
