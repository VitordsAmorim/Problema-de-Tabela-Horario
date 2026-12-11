"""Campanhas de sintonia e comparação. Use --help para os comandos."""

import argparse
import json
import os
from pathlib import Path

from timetable.experiments.revisoes import raiz_dados, relancar

from .campanha import executar_plano, gravar, ler, preparar, worker
from .protocolo import validar_plano


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    subs = ap.add_subparsers(dest="comando", required=True)
    for nome in ("conferir", "preparar", "executar", "status", "resumir", "irace", "worker"):
        s = subs.add_parser(nome)
        s.add_argument("arquivo", type=Path)
        if nome == "worker":
            s.add_argument("--tarefa", required=True)
        if nome == "irace":
            s.add_argument("--rscript", default=os.environ.get("TT_RSCRIPT", "Rscript"))
            s.add_argument("--rodada", type=int, help="Índice 1..n; omitir executa todas")
            s.add_argument("--check", action="store_true",
                           help="Testa o target real; sem --rodada, verifica a primeira")
    for nome in ("selecao", "final"):
        s = subs.add_parser(nome)
        s.add_argument("arquivo", type=Path)
        s.add_argument("--nome", required=True)
        s.add_argument("--sementes", type=int, nargs="+", required=True)
        s.add_argument("--saida", type=Path, required=True)
        if nome == "final":
            s.add_argument("--avaliacao-ufes", choices=["independente", "prospectiva"])
    s = subs.add_parser("final-ufes-iccsa")
    s.add_argument("--nome", required=True)
    s.add_argument("--metodo", choices=["alns", "brkga"], required=True)
    s.add_argument("--entradas", type=Path, required=True, help="Referências UFES medidas na VIX")
    s.add_argument("--decisao", type=Path, required=True, help="Decisão após o piloto na VIX")
    s.add_argument("--saida", type=Path, required=True)
    s = subs.add_parser("comparar")
    s.add_argument("pastas", type=Path, nargs="+")
    s.add_argument("--saida", type=Path, required=True)
    s = subs.add_parser("controle-referencia")
    s.add_argument("arquivo", type=Path, help="Plano final com configuração e sementes congeladas")
    s.add_argument("--nome", required=True)
    s.add_argument("--saida", type=Path, required=True)
    s = subs.add_parser("executar-comparacao")
    s.add_argument("pastas", type=Path, nargs="+")
    s = subs.add_parser("iniciais")
    s.add_argument("arquivo", type=Path)
    s.add_argument("--pasta", type=Path, required=True)
    s.add_argument("--saida", type=Path, required=True)
    s = subs.add_parser("referencias")
    s.add_argument("resumo", type=Path)
    s.add_argument("referencias", type=Path)
    s.add_argument("--saida", type=Path, required=True)
    s = subs.add_parser("auditar")
    s.add_argument("--problema", choices=["ufes", "itc2007_cbctt"], required=True)
    s = subs.add_parser("modelo")
    s.add_argument("--iccsa", action="store_true", help="ITC na VIX com treino e teste, a 78 s")
    s.add_argument("--problema", choices=["ufes", "itc2007_cbctt"], required=True)
    s.add_argument("--metodo", choices=["alns", "brkga"], required=True)
    s.add_argument("--espaco-parametros",
                   choices=["padrao", "alns_ufes_11", "alns_itc_absoluto"],
                   help="UFES ALNS usa alns_ufes_11 por padrão; padrao preserva o espaço histórico")
    s.add_argument("--saida", type=Path, required=True)
    args = ap.parse_args()
    gera_plano = {"modelo", "selecao", "final", "final-ufes-iccsa", "controle-referencia"}
    if args.comando in gera_plano and args.saida.exists():
        raise FileExistsError("Use outro caminho; planos gerados não são sobrescritos")
    raiz = raiz_dados()
    if args.comando in {"preparar", "iniciais", "executar", "irace", "worker", "executar-comparacao"}:
        import sys

        codigo = (
            None if args.comando in {"preparar", "iniciais"} else ler(
                (args.pastas[0] if args.comando == "executar-comparacao" else args.arquivo)
                / "manifesto.json"
            )["codigo"]
        )
        retorno = relancar(
            Path(__file__).resolve().parents[3],
            ["-m", "timetable.experiments.comparacao.cli", *sys.argv[1:]],
            preservar=True,
            codigo=codigo,
        )
        if retorno is not None:
            return retorno
    if args.comando in {"conferir", "preparar"}:
        p = ler(args.arquivo)
        if args.comando == "preparar":
            problema = "itc" if p["problema"] == "itc2007_cbctt" else "ufes"
            area = "irace" if p["etapa"] in {"sintonia", "selecao"} else "campanhas"
            pasta = raiz / "outputs" / problema / p["metodo"] / area / p["nome"]
            preparar(p, pasta)
            print(pasta)
        else:
            validar_plano(p, raiz, preservado=False)
            print("Plano válido. Nenhum algoritmo foi executado.")
    elif args.comando == "executar":
        print(json.dumps(executar_plano(args.arquivo), ensure_ascii=False, indent=2))
    elif args.comando == "executar-comparacao":
        from .execucao_pareada import executar_comparacao

        executar_comparacao(args.pastas)
    elif args.comando == "iniciais":
        from .iniciais import preparar_iniciais

        preparar_iniciais(ler(args.arquivo), args.pasta, args.saida)
        print(args.saida)
    elif args.comando == "controle-referencia":
        from .controle_referencia import plano_controle

        gravar(args.saida, plano_controle(ler(args.arquivo), args.nome))
    elif args.comando == "worker":
        worker(args.arquivo, args.tarefa)
    elif args.comando == "status":
        from timetable.experiments.catalogo import resumo_campanha

        print(json.dumps(resumo_campanha(args.arquivo), ensure_ascii=False, indent=2))
    elif args.comando == "resumir":
        from .analise import resumir

        print(json.dumps(resumir(args.arquivo), ensure_ascii=False, indent=2))
    elif args.comando == "irace":
        from .sintonia import rodar_irace

        rodar_irace(args.arquivo, args.rscript, numero_rodada=args.rodada, check=args.check)
    elif args.comando == "selecao":
        from .sintonia import plano_selecao

        gravar(args.saida, plano_selecao(args.arquivo, nome=args.nome, sementes=args.sementes))
    elif args.comando == "final":
        from .sintonia import plano_final

        p = plano_final(args.arquivo, nome=args.nome, sementes=args.sementes)
        if args.avaliacao_ufes:
            if p["problema"] != "ufes":
                ap.error("--avaliacao-ufes se aplica apenas à UFES")
            p["avaliacao_ufes"] = args.avaliacao_ufes
        gravar(args.saida, p)
    elif args.comando == "final-ufes-iccsa":
        from .avaliacao_ufes_iccsa import plano_final_ufes_iccsa

        gravar(args.saida, plano_final_ufes_iccsa(
            raiz, metodo=args.metodo, nome=args.nome, entradas=ler(args.entradas),
            decisao=args.decisao,
        ))
    elif args.comando == "comparar":
        from .analise import comparar

        comparar(args.pastas, args.saida)
        print(args.saida / "comparacao.json")
    elif args.comando == "referencias":
        from .analise import confrontar_referencias

        gravar(
            args.saida,
            confrontar_referencias(
                ler(args.resumo)["grupos"], ler(args.referencias)["referencias"]
            ),
        )
    elif args.comando == "auditar":
        from .dados import auditar

        print(json.dumps(auditar(raiz, args.problema), ensure_ascii=False, indent=2))
    elif args.comando == "modelo":
        from .dados import modelo

        if args.saida.exists():
            raise FileExistsError("O modelo não sobrescreve um plano existente")
        from .sintonia import arquivo_parametros

        p = modelo(args.problema, args.metodo, espaco_parametros=args.espaco_parametros,
                   iccsa=args.iccsa)
        arquivo_parametros(p)
        gravar(args.saida, p)
        print("Rascunho criado: preencher orçamento, iniciais e aprovação das partições.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
