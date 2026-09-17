"""Preserva o comando citado na referência Toy congelada."""

from pathlib import Path
import runpy


if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parent / "manutencao/validar_fluxo_acervo.py"),
                   run_name="__main__")
