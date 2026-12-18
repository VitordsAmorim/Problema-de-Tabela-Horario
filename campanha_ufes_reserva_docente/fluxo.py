"""Etapas científicas da coleta, em uma máquina e uma thread por busca."""
from __future__ import annotations

import statistics

from comum import METODOS, PLANO, REFERENCIAS, TOY, gravar, ler
from execucoes import busca, estudo, inicial, milp
from selecao import confirmar, sintonizar


def preparar_treino(base):
    for nome in PLANO["treino"]:
        inicial(base, nome, estudo(base, nome))


def calibrar(base):
    custos, saldos, passos = [], [], []
    for nome in PLANO["treino"]:
        for m in METODOS:
            p = REFERENCIAS[m]["parametros"].copy()
            if m == "brkga":
                p["populacao"] = 92
            r = busca(base, base / "piloto" / nome / m, m, nome, 1946280001, p,
                      PLANO["tempo_racing_s"], "piloto", "calibracao")
            if m == "alns":
                passos.append(r["passos"])
            else:
                custos.append(r["pior_avaliacao_s"])
                saldos.append(r["limite_busca_s"])
    if not all(c and c > 0 for c in custos + passos):
        raise ValueError("Piloto sem medição completa de iterações ou de decodificação.")
    # Cinco segmentos de reação e cinco gerações além da população inicial.
    tetos = {"alns": min(140, min(passos) // 5),
             "brkga": min(92, int(.9 * min(saldos) / (6 * max(custos))))}
    if tetos["alns"] <= 80 or tetos["brkga"] <= 20:
        raise ValueError(f"O piloto local não sustenta os domínios a 180 segundos: {tetos}")
    gravar(base / "calibracao.json", {"horizonte": int(statistics.median(passos)), "tetos": tetos,
                                     "passos_alns": passos, "custos_maximos_brkga_s": custos,
                                     "saldos_busca_brkga_s": saldos})


def avaliar(base):
    congelamento = ler(base / "congelamento.json")
    tabela = []
    for j, nome in enumerate(PLANO["reservadas"]):
        inicial(base, nome)
        for i, seed in enumerate(PLANO["seeds_finais"]):
            ordem = list(METODOS)
            if (i + j) % 2:
                ordem.reverse()
            for pos, m in enumerate(ordem, 1):
                v = congelamento["vencedores"][m]
                r = busca(base, base / "final" / nome / str(seed) / m, m, nome, seed,
                          v["parametros"], congelamento["tempo_s"], "final", v["id"])
                tabela.append({**r, "ordem_no_par": pos})
    gravar(base / "finais.json", tabela)


def referencias_exatas(base):
    inicial(base, TOY)
    nomes = [TOY, *PLANO["treino"], *PLANO["reservadas"]]
    resultados = [milp(base, n, s, PLANO["milp_s"]) for n in nomes for s in PLANO["solvers"]]
    # Prioridade fixa por lacuna de prova do HiGHS. Não alimenta seleção ou metaheurísticas.
    candidatos = [r for r in resultados if r["solver"] == "highs"
                  and r["motivo_parada"] == "tempo" and not r["otimo_comprovado"]]
    def prioridade(r):
        gap = r.get("gap_relativo")
        return (gap is not None, -(gap or 0), r["instancia"])
    for r in sorted(candidatos, key=prioridade)[:PLANO["max_complementares"]]:
        resultados.append(milp(base, r["instancia"], "highs", PLANO["milp_complementar_s"],
                               "complementar"))
    gravar(base / "milp.json", resultados)


def executar_etapa(base, etapa):
    if etapa == "iniciais":
        preparar_treino(base)
    elif etapa == "piloto":
        calibrar(base)
    elif etapa in METODOS:
        sintonizar(base, etapa)
    elif etapa == "confirmacao":
        confirmar(base)
    elif etapa == "finais":
        avaliar(base)
    elif etapa == "milp":
        referencias_exatas(base)
    elif etapa == "publicacao":
        from relatorio import publicacao
        return publicacao(base)
    else:
        raise ValueError(etapa)
