"""Estudo UFES: mesmas 100 sementes nos quatro construtivos e quatro instâncias de treino.

Executar da raiz do repositório, com PYTHONHASHSEED=0 e a revisão Git limpa:
    .venv/Scripts/python.exe scripts/experimentos/estudo_construtivos_ufes.py --conferir
    .venv/Scripts/python.exe scripts/experimentos/estudo_construtivos_ufes.py --executar NOME
    .venv/Scripts/python.exe scripts/experimentos/estudo_construtivos_ufes.py --resumir NOME
O mesmo --executar retoma uma execução interrompida. Detalhes em
timetable/experiments/estudo_construtivos.py.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from timetable.experiments.estudo_construtivos import main  # noqa: E402

if __name__ == "__main__":
    main()
