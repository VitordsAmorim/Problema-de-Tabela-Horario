"""Consulta metadados ou avaliações de uma tentativa irace, SQLite ou legada."""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.catalogo import caminho_output  # noqa: E402
from timetable.experiments.fechamento import ler  # noqa: E402
from timetable.experiments.irace_resultados import listar_avaliacoes  # noqa: E402


def main() -> None:
    """Consulta metadados ou avaliações de uma tentativa, incluindo coleções SQLite."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pasta", type=Path)
    p.add_argument("--metadado", choices=["rodada", "execucao", "resultado_irace"],
                   default="resultado_irace")
    p.add_argument("--avaliacoes", action="store_true")
    args = p.parse_args()
    pasta = caminho_output(args.pasta)
    dados = listar_avaliacoes(pasta) if args.avaliacoes else ler(pasta / (args.metadado + ".json"))
    print(json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
