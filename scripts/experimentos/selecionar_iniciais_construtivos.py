"""Seleciona iniciais ALNS de um estudo completo; não executa novas construções."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from timetable.experiments.selecao_iniciais import main  # noqa: E402

if __name__ == "__main__":
    main()
