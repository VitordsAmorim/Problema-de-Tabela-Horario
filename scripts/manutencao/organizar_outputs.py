"""Consulta campanhas e gera o índice sob demanda, sem migrar árvores."""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from timetable.experiments.catalogo import gerar_indice, resolver_campanha  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    """Consulta o estado das campanhas ou atualiza seu índice sem migrar pastas."""
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--indice", action="store_true")
    grupo.add_argument("--localizar", metavar="NOME")
    parser.add_argument("--problema", default="ufes")
    parser.add_argument("--algoritmo", default="alns")
    args = parser.parse_args(argv)
    if args.indice:
        print(gerar_indice(RAIZ))
    else:
        print(resolver_campanha(RAIZ, args.localizar, problema=args.problema,
                               algoritmo=args.algoritmo))


if __name__ == "__main__":
    main()
