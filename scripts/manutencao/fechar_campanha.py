"""Valida e fecha estudos/ablações; não executa algoritmos nem apaga dados."""
import argparse
from pathlib import Path
import sys
from zipfile import BadZipFile

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from timetable.experiments.fechamento import fechar_campanha, conferir_pacote


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("campanha", type=Path, help="Diretório de campanha ou ZIP para conferência")
    p.add_argument("--mover-originais", action="store_true",
                   help="Após validar o ZIP, move originais para to_delete/campanhas.")
    p.add_argument("--conferir", action="store_true", help="Somente verifica integridade do ZIP")
    p.add_argument("--interrompida", metavar="MOTIVO",
                   help="Arquiva piloto/irace interrompido sem declarar conclusão.")
    p.add_argument("--rscript", default="Rscript", help="Interpretador R para conferir irace.")
    args = p.parse_args(argv)
    try:
        if args.conferir:
            if args.mover_originais:
                p.error("--conferir não move arquivos.")
            meta = conferir_pacote(args.campanha)
            print(f"Pacote íntegro: {meta['rodadas']} rodadas.")
        else:
            pacote, resumo = fechar_campanha(args.campanha,
                                             mover_originais=args.mover_originais,
                                             interrompida=args.interrompida, rscript=args.rscript)
            print(f"Pacote: {pacote}\nResumo publicado: {resumo}")
    except (OSError, ValueError, KeyError, BadZipFile) as exc:
        p.exit(2, f"Fechamento recusado: {exc}\n")


if __name__ == "__main__":
    main()
