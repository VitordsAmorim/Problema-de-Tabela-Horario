"""Roda a sintonia do ALNS e do BRKGA de uma chave no Ubuntu."""

import argparse
import os
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("etapa", nargs="?", default="executar",
                        choices=["executar", "conferir", "status", "empacotar"],
                        help="Sem argumentos, inicia ou retoma a campanha.")
    etapa = parser.parse_args().etapa
    lancador = Path(__file__).resolve().with_name("irace_professor_ufes.sh")
    os.execv("/bin/bash", ["bash", str(lancador), etapa, "--terminal"])


if __name__ == "__main__":
    main()
