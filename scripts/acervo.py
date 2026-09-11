"""Gerencia os pacotes e resultados selecionados do projeto."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from timetable.experiments.acervo import main

if __name__ == "__main__":
    raise SystemExit(main())
