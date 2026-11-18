"""Estatísticas pareadas da seleção, com peso igual por instância e sem escolha automática."""

from __future__ import annotations

import random
import statistics as st
from collections import defaultdict


def estatisticas(valores: list[float]) -> dict:
    """Calcula estatísticas descritivas, mantendo None para medidas sem amostra suficiente."""
    return {
        "n": len(valores), "media": st.mean(valores) if valores else None,
        "desvio": st.stdev(valores) if len(valores) > 1 else None,
        "mediana": st.median(valores) if valores else None,
        "melhor": min(valores) if valores else None, "pior": max(valores) if valores else None,
    }


def ranks(valores: dict[str, float]) -> dict[str, float]:
    """Ordena configurações pelo menor valor e atribui o posto médio nos empates."""
    grupos: dict[float, list[str]] = defaultdict(list)
    for nome, valor in valores.items():
        grupos[valor].append(nome)
    resultado = {}
    posicao = 1
    for valor in sorted(grupos):
        nomes = grupos[valor]
        resultado.update(dict.fromkeys(nomes, posicao + (len(nomes) - 1) / 2))
        posicao += len(nomes)
    return resultado


def resumir_linhas(linhas: list[dict], configs: list[str], instancias: list[str],
                   sementes: list[int]) -> dict:
    """Não ranqueia uma matriz parcial; falhas não melhoram a média por exclusão."""
    chaves = [(r["config"], r["instancia"], r["seed"]) for r in linhas]
    if len(chaves) != len(set(chaves)):
        raise ValueError("Observações pareadas duplicadas.")
    esperadas = {(c, i, s) for c in configs for i in instancias for s in sementes}
    if not set(chaves) <= esperadas:
        raise ValueError("Observação fora da matriz de seleção.")
    validos = {k: r for k, r in zip(chaves, linhas, strict=True) if r["valido"]}
    grupos, comparacoes = [], []
    for config in configs:
        for instancia in instancias:
            rs = [validos[(config, instancia, s)] for s in sementes
                  if (config, instancia, s) in validos]
            grupos.append({"config": config, "instancia": instancia,
                           "fo": estatisticas([r["fo"] for r in rs]),
                           "tempo_s": estatisticas([r["tempo_s"] for r in rs]),
                           "componentes_media": {
                               k: st.mean(r["componentes"][k] for r in rs)
                               for k in rs[0]["componentes"]} if rs else {}})
            if config == "referencia":
                continue
            pares = [(validos[(config, instancia, s)], validos[("referencia", instancia, s)])
                     for s in sementes if (config, instancia, s) in validos
                     and ("referencia", instancia, s) in validos]
            difs = [a["fo"] - b["fo"] for a, b in pares]
            comparacoes.append({"config": config, "instancia": instancia,
                                "diferenca_fo": estatisticas(difs),
                                "vitorias": sum(d < 0 for d in difs),
                                "empates": sum(d == 0 for d in difs),
                                "derrotas": sum(d > 0 for d in difs)})
    completo = set(validos) == esperadas
    resumo = {"previstas": len(esperadas), "registradas": len(linhas),
              "validas": len(validos), "completo": completo, "grupos": grupos,
              "comparacoes_pareadas": comparacoes, "ranking": [], "execucoes": linhas,
              "escopo": "Seleção no treino; não comprova generalização nem ótimo."}
    if not completo:
        return resumo
    por_par = {(i, s): ranks({c: validos[(c, i, s)]["fo"] for c in configs})
               for i in instancias for s in sementes}
    por_instancia = {c: {i: st.mean(por_par[(i, s)][c] for s in sementes)
                        for i in instancias} for c in configs}
    # Reamostra o bloco de semente inteiro: mantém a dependência entre instâncias.
    rng = random.Random(20260925)
    topos = dict.fromkeys(configs, 0.0)
    for _ in range(1000):
        amostra = rng.choices(sementes, k=len(sementes))
        medias = {c: st.mean(st.mean(por_par[(i, s)][c] for s in amostra)
                            for i in instancias) for c in configs}
        vencedores = [c for c in configs if medias[c] == min(medias.values())]
        for c in vencedores:
            topos[c] += 1 / len(vencedores)
    resumo["ranking"] = sorted([
        {"config": c, "rank_medio": st.mean(por_instancia[c].values()),
         "rank_por_instancia": por_instancia[c], "frequencia_topo_bootstrap": topos[c] / 1000}
        for c in configs], key=lambda r: (r["rank_medio"], r["config"]))
    resumo["bootstrap"] = {
        "replicas": 1000, "seed": 20260925, "unidade": "bloco de semente nas quatro instâncias",
        "interpretacao": "Estabilidade descritiva condicional ao treino; não é probabilidade "
                         "de ser a melhor configuração, nem p-valor. Empates dividem o crédito.",
    }
    return resumo
