"""Planeja ou aplica a migração verificável para o layout de outputs vigente."""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.catalogo import _gravar  # noqa: E402
from timetable.experiments.layout import executar, planejar  # noqa: E402


def main() -> None:
    """Planeja ou aplica a reorganização dos resultados com verificação de integridade."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true")
    args = parser.parse_args()
    plano = planejar(RAIZ)
    print(json.dumps([{k: v for k, v in i.items() if k != "arquivos"} for i in plano],
                     ensure_ascii=False, indent=2))
    if args.aplicar and plano:
        _gravar(RAIZ / ".tmp/migracao_outputs.json", plano)
        executar(RAIZ, plano)
        print("Movimentos concluídos; todos os hashes conferidos.")


if __name__ == "__main__":
    main()
