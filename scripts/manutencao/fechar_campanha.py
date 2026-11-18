"""Valida e fecha estudos/ablações; não executa algoritmos nem apaga dados."""
import argparse
import sys
from pathlib import Path
from zipfile import BadZipFile

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.fechamento import conferir_pacote, fechar_campanha  # noqa: E402


def main(argv=None):
    """Valida e encerra o estudo indicado sem executar algoritmos ou apagar evidências."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("campanha", type=Path, help="Diretório de campanha ou ZIP para conferência")
    p.add_argument("--mover-originais", action="store_true",
                   help="Após validar o ZIP, move originais para to_delete/campanhas.")
    p.add_argument("--conferir", action="store_true", help="Somente verifica integridade do ZIP")
    p.add_argument("--interrompida", metavar="MOTIVO",
                   help="Arquiva piloto/irace interrompido sem declarar conclusão.")
    p.add_argument("--historica", metavar="MOTIVO",
                   help="Preserva bytes do legado com ressalvas, sem certificação científica.")
    p.add_argument("--processos-conferidos", action="store_true",
                   help="Confirma inspeção dos processos; estados ativos ainda exigem PID local morto.")
    p.add_argument("--rscript", default="Rscript", help="Interpretador R para conferir irace.")
    args = p.parse_args(argv)
    try:
        if args.conferir:
            if args.mover_originais:
                p.error("--conferir não move arquivos.")
            meta = conferir_pacote(args.campanha)
            print(f"Pacote íntegro: estado={meta.get('estado', 'concluida')}; "
                  f"{len(meta['originais'])} arquivos originais.")
        else:
            pacote, _ = fechar_campanha(args.campanha,
                                        mover_originais=args.mover_originais,
                                        interrompida=args.interrompida, rscript=args.rscript,
                                        historica=args.historica,
                                        processos_conferidos=args.processos_conferidos)
            print(f"Pacote: {pacote}\nResumo: _acervo/resumo.csv dentro do ZIP")
    except (OSError, ValueError, KeyError, BadZipFile) as exc:
        p.exit(2, f"Fechamento recusado: {exc}\n")


if __name__ == "__main__":
    main()
