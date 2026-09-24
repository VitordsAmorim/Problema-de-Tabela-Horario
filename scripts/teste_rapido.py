"""Compatibilidade com comandos anteriores; executor em scripts/manutencao/."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parent / "manutencao/teste_rapido.py"),
                   run_name="__main__")
