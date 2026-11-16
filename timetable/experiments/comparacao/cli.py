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
    s = subs.add_parser("comparar")
    s.add_argument("pastas", type=Path, nargs="+")
    s.add_argument("--saida", type=Path, required=True)
    s = subs.add_parser("ablacao")
    s.add_argument("arquivo", type=Path)
    s.add_argument("--nome", required=True)
    s.add_argument("--sementes", type=int, nargs="+", required=True)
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
    s.add_argument("--problema", choices=["ufes", "itc2007_cbctt"], required=True)
    s.add_argument("--metodo", choices=["alns", "brkga"], required=True)
    s.add_argument("--espaco-parametros",
                   choices=["padrao", "alns_ufes_11", "alns_ufes_selecao"],
                   help="UFES ALNS usa alns_ufes_11 por padrão; padrao preserva o espaço histórico")
    s.add_argument("--saida", type=Path, required=True)
    args = ap.parse_args()
    gera_plano = {"modelo", "selecao", "final", "ablacao", "controle-referencia"}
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
        validar_plano(p, raiz, preservado=args.comando == "preparar")
        if args.comando == "preparar":
            problema = "itc" if p["problema"] == "itc2007_cbctt" else "ufes"
            area = "irace" if p["etapa"] in {"sintonia", "selecao"} else "campanhas"
            pasta = raiz / "outputs" / problema / p["metodo"] / area / p["nome"]
            preparar(p, pasta)
            print(pasta)
        else:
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
    elif args.comando == "ablacao":
        from .ablacao import plano_ablacao

        gravar(args.saida, plano_ablacao(ler(args.arquivo), args.nome, args.sementes))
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
        from .analise import resumir
        from .planejamento import conferir_sementes_planejadas
        from .protocolo import identidade

        m = ler(args.arquivo / "manifesto.json")
        r = resumir(args.arquivo)
        if m["plano"]["etapa"] != "selecao" or r["vencedor_sem_empate"] is None:
            raise ValueError(
                "É necessária seleção concluída, factível e sem empate no primeiro posto"
            )
        p = m["plano"]
        conferir_sementes_planejadas(p, "avaliacao_final", args.sementes)
        p.update(
            nome=args.nome,
            etapa="avaliacao_final",
            parallel=1,
            configuracoes=[c for c in p["configuracoes"] if c["id"] == r["vencedor_sem_empate"]],
            sementes_utilizadas=sorted(set(p.get("sementes_utilizadas", []) + p["sementes"])),
            sementes=args.sementes,
            instancias=p["particoes"]["avaliacao_final"],
            selecao_origem={
                "pasta": str(args.arquivo),
                "manifesto_sha256": m["sha256"],
                "resumo_sha256": identidade(r),
            },
        )
        gravar(args.saida, p)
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

        p = modelo(args.problema, args.metodo, espaco_parametros=args.espaco_parametros)
        arquivo_parametros(p)
        gravar(args.saida, p)
        print("Rascunho criado: preencher orçamento, iniciais e aprovação das partições.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
