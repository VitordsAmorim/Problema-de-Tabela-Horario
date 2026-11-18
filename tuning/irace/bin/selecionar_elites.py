"""Prepara e executa seleção conjunta das rodadas irace no treino, com solver histórico."""

import argparse
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))

from timetable.experiments import selecao_elites as selecao  # noqa: E402
from timetable.experiments.catalogo import caminho_output  # noqa: E402
from timetable.experiments.revisoes import raiz_dados, relancar  # noqa: E402


def main() -> int:
    """Prepara ou executa a seleção conjunta das rodadas usando a revisão histórica."""
    ap = argparse.ArgumentParser(description=__doc__)
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument("--conferir", type=Path, metavar="CAMPANHA")
    modo.add_argument("--preparar", type=Path, metavar="CAMPANHA")
    modo.add_argument("--executar", type=Path, metavar="PLANO")
    modo.add_argument("--resumir", type=Path, metavar="PLANO")
    modo.add_argument("--segundo-bloco", type=Path, metavar="PLANO_ANTERIOR")
    modo.add_argument("--congelar", type=Path, metavar="PLANO")
    ap.add_argument("--nome")
    ap.add_argument("--sementes", type=int, default=15)
    ap.add_argument("--semente-base", type=int, default=20261001)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--pergunta-estabilidade", default="")
    ap.add_argument("--excluir-sementes", action="append", type=Path, default=[])
    ap.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT", "Rscript"))
    ap.add_argument("--saida", type=Path)
    args = ap.parse_args()
    if args.congelar:
        if args.saida is None:
            ap.error("Congelar exige --saida")
        r = selecao.congelar(caminho_output(args.congelar, raiz=raiz_dados()), args.saida)
        print(f"Configuração congelada: {r['configuracao']}; posto médio={r['posto_medio']}")
        return 0
    if (args.preparar or args.segundo_bloco) and not args.nome:
        ap.error("Preparar exige --nome para uma nova campanha.")
    if args.segundo_bloco and len(args.pergunta_estabilidade.strip()) < 20:
        ap.error("Segundo bloco exige --pergunta-estabilidade concreta, declarada antes da execução.")
    if not args.conferir and not args.resumir:
        anterior = args.executar or args.segundo_bloco
        codigo = (selecao.ler_plano(caminho_output(anterior, raiz=raiz_dados()))[
            "codigo_executor"] if anterior else None)
        retorno = relancar(RAIZ, ["tuning/irace/bin/selecionar_elites.py", *sys.argv[1:]],
                           preservar=True, codigo=codigo)
        if retorno is not None:
            return retorno
    if args.conferir or args.preparar:
        plano = selecao.coletar(args.conferir or args.preparar, args.rscript,
                               semente_base=args.semente_base, sementes=args.sementes,
                               excluir=tuple(args.excluir_sementes))
        print(f"Solver histórico: {plano['codigo']['commit']}\n"
              f"Configurações: {len(plano['configuracoes'])}; "
              f"instâncias: {len(plano['instancias'])}; sementes: {len(plano['sementes_alns'])}\n"
              f"Avaliações por bloco: {len(selecao.tarefas(plano))}")
        if args.preparar:
            print(f"Plano preparado: {selecao.preparar(plano, args.nome, args.parallel)}")
        return 0
    if args.segundo_bloco:
        anterior = caminho_output(args.segundo_bloco, raiz=raiz_dados())
        novo = selecao.segundo_bloco(
            anterior, args.nome, pergunta_estabilidade=args.pergunta_estabilidade,
        )
        print(f"Segundo bloco preparado: {novo}")
        return 0
    destino = caminho_output(args.executar or args.resumir, raiz=raiz_dados())
    if args.executar:
        return selecao.executar(destino)
    resumo = selecao.resumir(destino)
    print(f"Válidas: {resumo['validas']}/{resumo['previstas']}; completo={resumo['completo']}")
    for r in resumo.get("acumulado", resumo)["ranking"]:
        print(f"{r['config']}: rank={r['rank_medio']:.4f}; "
              f"topo no bootstrap={r['frequencia_topo_bootstrap']:.1%}")
    print(f"Resumo: {destino / 'resumo.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
