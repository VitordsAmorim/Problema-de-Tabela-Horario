"""Decisões prospectivas do treino UFES pelas instâncias e sementes pareadas."""

from collections import defaultdict
from itertools import pairwise
from math import isfinite
from statistics import median

from .comparacao.analise import estatisticas


def avaliar_marcos(medicao: dict, marcos: list[int]) -> dict[int, float | None]:
    """Lê a melhor FO factível disponível até cada marco do relógio total."""
    eventos = medicao["eventos_melhoria"]
    for e in eventos:
        if any(not isfinite(e[k]) or e[k] < 0 for k in ("tempo_total_s", "fo")):
            raise ValueError("Evento com tempo ou FO inválidos")
    pontos = {
        t: min((e["fo"] for e in eventos if e["tempo_total_s"] <= t), default=None)
        for t in marcos
    }
    final = pontos[marcos[-1]]
    if final != medicao["fo"] or medicao["factivel"] != (final is not None):
        raise ValueError("FO ou cobertura no prazo divergente da trajetória")
    return pontos


def comparar_origens(medicoes: list[dict]) -> dict:
    """Maior cobertura; em empate, maioria das medianas pareadas por instância."""
    pares = defaultdict(dict)
    for m in medicoes:
        origem = m["braco"].split("_", 1)[1]
        chave = m["metodo"], m["instancia"], m["seed"]
        pares[chave][origem] = avaliar_marcos(m, [480])[480]
    coberturas = {m: {"vix": 0, "professor": 0} for m in ("alns", "brkga")}
    diferencas = defaultdict(list)
    amostras = defaultdict(list)
    for (metodo, nome, _), valores in pares.items():
        a, b = valores["vix"], valores["professor"]
        coberturas[metodo]["vix"] += int(a is not None)
        coberturas[metodo]["professor"] += int(b is not None)
        for origem, fo in valores.items():
            if fo is not None:
                amostras[metodo, nome, origem].append(fo)
        bloco = diferencas[metodo, nome]
        if a is not None and b is not None:
            bloco.append(b - a)
    blocos, recomendadas = [], {}
    for metodo, cobertura in coberturas.items():
        sinais = []
        for (m, nome), valores in diferencas.items():
            if m != metodo:
                continue
            delta = median(valores) if valores else None
            sinais.append(delta)
            por_origem = {o: estatisticas(amostras[m, nome, o]) for o in cobertura}
            blocos.append({"metodo": m, "instancia": nome, "fo_por_origem": por_origem,
                           "pares_factiveis": len(valores),
                           "mediana_fo_professor_menos_vix": delta})
        saldo = cobertura["professor"] - cobertura["vix"]
        if saldo == 0 and None not in sinais:
            saldo = sum((s < 0) - (s > 0) for s in sinais)
        recomendadas[metodo] = "professor" if saldo > 0 else "vix" if saldo < 0 else None
    acordo = recomendadas["alns"] is not None and recomendadas["alns"] == recomendadas["brkga"]
    return {"recomendadas": recomendadas, "escolhidas": recomendadas if acordo else None,
            "cobertura": coberturas, "por_instancia": blocos}


def decidir_prazo(medicoes: list[dict], politica: dict) -> dict:
    """Compara marcos sucessivos na mesma trajetória, com peso igual por instância."""
    marcos = politica["marcos_s"]
    blocos = defaultdict(list)
    for m in medicoes:
        blocos[m["metodo"], m["instancia"]].append(avaliar_marcos(m, marcos))
    escolhido = marcos[0]
    detalhes = []
    for inicio, fim in pairwise(marcos):
        favoraveis = defaultdict(int)
        for (metodo, nome), curvas in blocos.items():
            cobertura = [sum(c[t] is not None for c in curvas) for t in (inicio, fim)]
            ganhos = [100 * (c[inicio] - c[fim]) / c[inicio] for c in curvas
                      if c[inicio] is not None and c[inicio] > 0 and c[fim] is not None]
            ganho = median(ganhos) if len(ganhos) >= politica["minimo_pares"] else None
            favoravel = (cobertura[1] > cobertura[0]
                         or ganho is not None and ganho >= politica["ganho_minimo_pct"])
            favoraveis[metodo] += int(favoravel)
            detalhes.append({"metodo": metodo, "instancia": nome, "inicio_s": inicio,
                             "fim_s": fim, "cobertura": cobertura, "pares_percentuais": len(ganhos),
                             "mediana_ganho_pct": ganho, "ganho_relevante": favoravel})
        if any(n >= politica["minimo_instancias"] for n in favoraveis.values()):
            escolhido = fim
    return {"tempo_total_s": escolhido, "por_instancia_e_intervalo": detalhes}
