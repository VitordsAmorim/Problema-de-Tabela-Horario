"""Planeja a migração nominal dos outputs e reconstrói seu índice de campanhas."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.catalogo import (
    cadastrar_legado,
    encerrar_campanha,
    executar_migracao,
    gerar_indice,
    planejar_migracao,
    resolver_campanha,
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", action="store_true",
                        help="Move as árvores e verifica hashes; padrão somente planeja.")
    parser.add_argument("--processos-conferidos", action="store_true",
                        help="Confirma que nenhuma campanha a mover tem processos ativos.")
    parser.add_argument("--indice", action="store_true", help="Somente reconstrói indice.csv.")
    parser.add_argument("--localizar", metavar="NOME", help="Imprime o caminho atual da campanha.")
    parser.add_argument("--problema", default="ufes")
    parser.add_argument("--algoritmo", default="alns")
    args = parser.parse_args(argv)
    if args.localizar:
        print(resolver_campanha(RAIZ, args.localizar, problema=args.problema,
                               algoritmo=args.algoritmo))
        return
    if args.indice:
        print(gerar_indice(RAIZ))
        return
    plano = planejar_migracao(RAIZ)
    for item in plano["movimentos"]:
        arquivos = item["arquivos"]
        total = sum(a["bytes"] for a in arquivos.values())
        print(f"{item['origem']} -> {item['destino']} ({len(arquivos)} arquivos, {total} bytes)")
    if not args.executar:
        return
    if not args.processos_conferidos:
        parser.error("Confira os processos das campanhas antes de usar --processos-conferidos.")
    executar_migracao(RAIZ, plano)
    for nome in ("irace_final_vix_01", "irace_oficial_2400"):
        pasta = resolver_campanha(RAIZ, nome)
        if not pasta.exists():
            continue
        motivo = ("Encerramento administrativo após conferir ausência de processos; "
                  "registro histórico da rodada 02 não possui encerramento.")
        cadastrar_legado(pasta, motivo=motivo)
        encerrar_campanha(RAIZ, pasta, motivo=motivo if nome == "irace_oficial_2400" else None)
    print(gerar_indice(RAIZ))


if __name__ == "__main__":
    main()
