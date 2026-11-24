"""Inicia a campanha de referências exatas das instâncias UFES."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from timetable.experiments.milp_campanha import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
