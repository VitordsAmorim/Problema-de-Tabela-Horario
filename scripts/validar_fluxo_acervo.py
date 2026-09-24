"""Preserva o comando citado na referência Toy congelada."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parent / "manutencao/validar_fluxo_acervo.py"),
                   run_name="__main__")
