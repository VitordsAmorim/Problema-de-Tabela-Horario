"""Executa o lote UFES: 20 sementes por instância, 1480 passos e resfriamento de 740."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from timetable.experiments.lote_ufes import main  # noqa: E402

if __name__ == "__main__":
    main()
