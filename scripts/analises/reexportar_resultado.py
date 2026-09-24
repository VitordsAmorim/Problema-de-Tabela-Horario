"""Entrada para exportação de registros salvos, sem executar ALNS."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from timetable.experiments.reexportacao import main

if __name__ == "__main__":
    raise SystemExit(main())
