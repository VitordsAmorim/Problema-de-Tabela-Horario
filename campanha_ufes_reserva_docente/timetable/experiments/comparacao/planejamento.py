"""Cria o plano temporal a partir do piloto e das decisões anteriores ao racing."""

import argparse
from pathlib import Path

from timetable.experiments.revisoes import raiz_dados

from .campanha import gravar, ler
from .dados import modelo
from .piloto import calibrar
from .protocolo import nome_seguro, validar_plano


def sementes_validas(sementes: list[int], minimo: int = 2) -> None:
    if (len(sementes) < minimo or len(set(sementes)) != len(sementes)
            or any(type(s) is not int or s < 1 for s in sementes)):
        raise ValueError(f"Declare pelo menos {minimo} sementes positivas distintas")


def conferir_sementes_planejadas(plano: dict, etapa: str, sementes: list[int]) -> None:
    """Planos novos congelam o tamanho da amostra antes de observar resultados."""
    decisoes = plano.get("decisoes_experimentais")
    if decisoes is None:
        return
    campo = {"selecao": "sementes_selecao", "avaliacao_final": "sementes_final"}[etapa]
    if sementes != decisoes[campo]:
        raise ValueError(
            f"Sementes divergem da decisão anterior ao racing ({campo}); "
            "não ampliar a amostra depois de observar os resultados"
        )


def montar_plano(
    *, problema: str, nome: str, resumo: dict, tempo_total_s: float, parallel: int,
    max_experiments: int, seeds_irace: list[int], sementes_selecao: list[int],
    sementes_final: list[int], decisao_treino: str, justificativa_orcamento: str,
    sementes_utilizadas: list[int] | None = None, dados_aprovados: bool = False,
    metodo: str = "alns",
) -> dict:
    nome_seguro(nome)
    sementes_validas(seeds_irace, minimo=1)
    for ss in (sementes_selecao, sementes_final):
        sementes_validas(ss)
    if any(s > 2147483647 for s in seeds_irace):
        raise ValueError("Sementes irace devem caber em um inteiro positivo do R")
    if len(decisao_treino.strip()) < 20 or len(justificativa_orcamento.strip()) < 20:
        raise ValueError("Documente a decisão do treino e a justificativa do orçamento")
    usadas = set(sementes_utilizadas or []) | set(resumo["sementes"]) | {1234567}
    sementes_validas(sorted(usadas), minimo=1)
    if (set(sementes_selecao) & (usadas | set(sementes_final))
            or set(sementes_final) & usadas):
        raise ValueError("Seleção e final exigem blocos inéditos e disjuntos do piloto/check")
    piloto_iccsa = resumo.get("plano", {}).get("protocolo_iccsa", False)
    plano = modelo(problema, metodo, iccsa=piloto_iccsa)
    if piloto_iccsa and metodo == "brkga":
        representacao = resumo["plano"]["perfil_brkga"]
        for campo in ("genes_por_aula", "motor_brkga", "decodificador_brkga"):
            plano[campo] = representacao[campo]
    plano.update(
        nome=nome, etapa="sintonia", tempo_total_s=tempo_total_s, parallel=parallel,
        max_experiments=max_experiments, seeds_irace=seeds_irace,
        sementes=list(resumo["sementes"]),
        sementes_utilizadas=sorted(usadas - set(resumo["sementes"])),
        dados_aprovados=plano["dados_aprovados"] or dados_aprovados,
        decisoes_experimentais={
            "criterio_selecao": "menor posto médio por instância/semente; 100% factível",
            "empate": "interromper; novo bloco exige pergunta prévia de estabilidade",
            "sementes_selecao": sementes_selecao,
            "sementes_final": sementes_final,
            "decisao_treino": decisao_treino.strip(),
            "justificativa_orcamento": justificativa_orcamento.strip(),
        },
    )
    plano = calibrar(plano, resumo)
    validar_plano(plano, raiz_dados(), preservado=True, conferir_iniciais=False)
    return plano


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--problema", choices=["ufes", "itc2007_cbctt"], required=True)
    ap.add_argument("--metodo", choices=["alns", "brkga"], default="alns")
    ap.add_argument("--nome", required=True)
    ap.add_argument("--piloto", type=Path, required=True, help="resumo.json do piloto medido")
    ap.add_argument("--tempo-total-s", type=float, required=True)
    ap.add_argument("--parallel", type=int, required=True)
    ap.add_argument("--max-experiments", type=int, required=True, help="Chamadas por rodada")
    ap.add_argument("--seeds-irace", type=int, nargs="+", required=True)
    ap.add_argument("--sementes-selecao", type=int, nargs="+", required=True)
    ap.add_argument("--sementes-final", type=int, nargs="+", required=True)
    ap.add_argument("--sementes-utilizadas", type=int, nargs="+", default=[])
    ap.add_argument("--decisao-treino", required=True)
    ap.add_argument("--justificativa-orcamento", required=True)
    ap.add_argument("--dados-aprovados", action="store_true")
    ap.add_argument("--saida", type=Path, required=True)
    args = ap.parse_args()
    if args.saida.exists():
        raise FileExistsError("O planejamento não sobrescreve decisões anteriores")
    valores = vars(args).copy()
    valores.pop("piloto")
    valores.pop("saida")
    plano = montar_plano(resumo=ler(args.piloto), **valores)
    gravar(args.saida, plano)
    print(f"Plano calibrado: {args.saida}")
    chamadas = len(plano["seeds_irace"]) * plano["max_experiments"]
    print(f"Racing: até {chamadas} chamadas em {len(plano['seeds_irace'])} rodadas.")
    n = len(plano["particoes"][plano["escopo_selecao"]]) * len(args.sementes_selecao)
    print(f"Seleção: {n} execuções por configuração deduplicada, incluindo a referência.")
    n = len(plano["particoes"]["avaliacao_final"]) * len(args.sementes_final)
    print(f"Final: {n} execuções da configuração congelada.")
    if args.metodo == "alns" or args.problema == "ufes":
        print("Próximo passo: criar iniciais explícitas com comparacao.cli iniciais.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
