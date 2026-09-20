"""Consulta registros ALNS/BRKGA/CPLEX e identificadores lógicos da coleção SQLite."""

import argparse
import json
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from timetable.experiments.catalogo import caminho_output
from timetable.experiments.registros import ler_registro, listar_registros


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registro", type=Path)
    parser.add_argument("--listar", action="store_true",
                        help="Lista os identificadores de uma pasta ou coleção SQLite.")
    parser.add_argument("--detalhar", action="store_true",
                        help="Reavalia detalhes ausentes; exige modelo e entrada compatíveis.")
    parser.add_argument("--exportar-itc", type=Path,
                        help="Escreve a grade final ITC no formato oficial, em arquivo novo.")
    args = parser.parse_args()
    if args.listar:
        base = caminho_output(args.registro)
        if base.name == "colecao.sqlite3":
            base = base.parent
        print(json.dumps([str(p) for p in listar_registros(base)], ensure_ascii=False, indent=2))
        return
    registro = ler_registro(caminho_output(args.registro), detalhar=args.detalhar)
    if args.exportar_itc:
        from timetable.experiments.itc import exportar_oficial
        exportar_oficial(registro, args.exportar_itc)
        print(f"Grade ITC: {args.exportar_itc}")
        return
    print(json.dumps(registro, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
