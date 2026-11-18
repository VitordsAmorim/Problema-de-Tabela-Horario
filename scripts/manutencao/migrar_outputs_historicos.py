"""Planeja a migração nominal dos outputs e reconstrói seu índice de campanhas."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

# Imports após selecionar a raiz usada pela execução direta do script.
from timetable.experiments.catalogo import (  # noqa: E402
    encerrar_campanha,
    gerar_indice,
    resolver_campanha,
)
from timetable.experiments.legado.migracao_nominal import (  # noqa: E402
    cadastrar_legado,
    executar_migracao,
    planejar_migracao,
)


def main(argv: list[str] | None = None) -> None:
    """Coordena a migração nominal e a reconstrução do índice de resultados históricos."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", action="store_true",
                        help="Move as árvores e verifica hashes; padrão somente planeja.")
    parser.add_argument("--processos-conferidos", action="store_true",
                        help="Confirma que nenhuma campanha a mover tem processos ativos.")
    parser.add_argument("--indice", action="store_true", help="Somente reconstrói indice.csv.")
    parser.add_argument("--por-problema", action="store_true",
                        help="Migração histórica para problema/método/estado.")
    parser.add_argument("--por-finalidade", action="store_true",
                        help="Organiza campanhas em problema/método/estado/finalidade.")
    parser.add_argument("--legado-20260917", action="store_true",
                        help="Migração histórica, apenas para cópias anteriores a 18/09.")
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
    if args.por_finalidade:
        if args.por_problema or args.legado_20260917:
            parser.error("Escolha somente uma geração da migração.")
        from timetable.experiments.legado.migracao_finalidades import executar, planejar

        plano = planejar(RAIZ)
        for item in plano["movimentos"]:
            print(f"{item['origem']} -> {item['destino']} ({len(item['arquivos'])} arquivos)")
        if args.executar:
            if not args.processos_conferidos:
                parser.error("Confira os processos antes de usar --processos-conferidos.")
            if not plano["movimentos"]:
                parser.error("Nenhuma campanha antiga a migrar; inventário não será recriado.")
            executar(RAIZ, plano)
        return
    if args.por_problema and args.legado_20260917:
        parser.error("Escolha somente uma geração da migração.")
    if not args.legado_20260917:
        from timetable.experiments.legado.migracao_outputs import executar, planejar

        plano = planejar(RAIZ)
        for item in plano["movimentos"]:
            print(f"{item['origem']} -> {item['destino']} ({len(item['arquivos'])} arquivos)")
        if args.executar:
            if not args.processos_conferidos:
                parser.error("Confira os processos antes de usar --processos-conferidos.")
            if not plano["movimentos"]:
                parser.error("Nenhuma campanha antiga a migrar; inventário não será recriado.")
            executar(RAIZ, plano)
        return
    if args.executar and any((RAIZ / "outputs" / p).is_dir() for p in ("ufes", "itc")):
        parser.error("Layout atual já migrado; não reaplicar a classificação histórica.")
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


if __name__ == "__main__":
    main()
