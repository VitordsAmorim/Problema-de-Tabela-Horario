"""Compila os desenhos TikZ em PDFs vetoriais para o artigo e a dissertação."""

import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


PASTA = Path(__file__).resolve().parent
DIAGRAMAS = (
    "fluxos_metodos", "alns_ufes", "movimento_alns",
    "genes_brkga", "irace_ufes", "orcamento_temporal",
)


def gerar(nomes: list[str], exportar_svg: bool) -> None:
    ambiente = os.environ.copy()
    # O diretório corrente contém os dados temporários. O elemento vazio ao
    # final mantém os caminhos padrão do TeX para classes, fontes e pacotes.
    caminhos = [".", str(PASTA), ambiente.get("TEXINPUTS", ""), ""]
    ambiente["TEXINPUTS"] = os.pathsep.join(caminhos)
    with TemporaryDirectory(dir=PASTA) as temporario:
        trabalho = Path(temporario)
        for nome in nomes:
            if nome == "movimento_alns":
                from dados_movimento import preparar_dados_movimento

                preparar_dados_movimento(trabalho)
            comando = [
                "pdflatex", "-no-shell-escape", "-halt-on-error", "-file-line-error",
                "-interaction=nonstopmode", f"-jobname={nome}", str(PASTA / "figura.tex"),
            ]
            compilacao = subprocess.run(
                comando, cwd=trabalho, env=ambiente, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, errors="replace",
            )
            if compilacao.returncode:
                raise SystemExit(f"Falha ao compilar {nome}:\n{compilacao.stdout[-5500:]}")
            if exportar_svg:
                subprocess.run(
                    ["pdftocairo", "-svg", f"{nome}.pdf", f"{nome}.svg"],
                    cwd=trabalho, check=True,
                )
        extensoes = ("pdf", "svg") if exportar_svg else ("pdf",)
        for nome in nomes:
            for extensao in extensoes:
                imagem = PASTA / f"{nome}.{extensao}"
                (trabalho / imagem.name).replace(imagem)
                print(imagem)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", action="store_true", help="exportar também SVG com pdftocairo")
    parser.add_argument("nomes", nargs="*", metavar="FIGURA", help=", ".join(DIAGRAMAS))
    argumentos = parser.parse_args()
    nomes = argumentos.nomes or list(DIAGRAMAS)
    for nome in nomes:
        if nome not in DIAGRAMAS:
            parser.error(f"figura desconhecida: {nome}")
    gerar(list(dict.fromkeys(nomes)), argumentos.svg)
