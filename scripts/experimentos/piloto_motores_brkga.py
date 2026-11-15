"""Prepara, executa ou analisa o piloto UFES dos motores Python e API C++."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from timetable.experiments.motores_brkga import main  # noqa: E402

if __name__ == "__main__":
    main()
