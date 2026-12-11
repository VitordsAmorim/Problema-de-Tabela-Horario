"""Compara o manifesto e os quatro resumos de treino dos pilotos ICCSA na VIX."""

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.diagnostico_pilotos_iccsa import DERIVADO, diagnosticar  # noqa: E402
from timetable.experiments.persistencia import escrever_atomico  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ,
                        help="Raiz do checkout com os outputs dos pilotos.")
    parser.add_argument("--certificados", action="store_true",
                        help="Conferir na VIX as tentativas originais sem grade.")
    parser.add_argument("--salvar", action="store_true",
                        help="Gerar diagnostico_pilotos.json ao lado do consolidado no acervo.")
    args = parser.parse_args()
    dados = diagnosticar(args.raiz, certificados=args.certificados)
    texto = json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.salvar:
        destino = args.raiz / DERIVADO / "diagnostico_pilotos.json"
        escrever_atomico(destino, texto.encode("utf-8"))
        print(destino)
    else:
        print(texto, end="")


if __name__ == "__main__":
    main()
