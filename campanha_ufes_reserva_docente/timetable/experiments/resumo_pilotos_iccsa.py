"""Leitura pareada das trajetórias UFES e da vazão medida por representação ITC."""

from collections import defaultdict
from pathlib import Path
from statistics import median

from timetable.experiments.comparacao.analise import grafico_svg, salvar_csv
from timetable.experiments.comparacao.piloto import recomendacoes

MARCOS = (180, 360, 480)


def trajetoria(medicao: dict) -> list[float | None]:
    """Melhor FO disponível a cada segundo inteiro do relógio total."""
    eventos = sorted((e["tempo_total_s"], e["fo"]) for e in medicao["eventos_melhoria"])
    melhor = None
    indice = 0
    pontos = []
    for segundo in range(MARCOS[-1] + 1):
        while indice < len(eventos) and eventos[indice][0] <= segundo:
            fo = eventos[indice][1]
            melhor = fo if melhor is None else min(melhor, fo)
            indice += 1
        pontos.append(melhor)
    return pontos


def _marco_piso(medicao: dict) -> dict:
    evento = medicao.get("primeiro_piso")
    if medicao["braco"] != "alns":
        situacao = "nao_se_aplica"
    elif "primeiro_piso" not in medicao:
        situacao = "sem_medicao"
    elif evento is None:
        situacao = "nao_atingido"
    else:
        situacao = "atingido_no_prazo" if evento["no_prazo"] else "atingido_fora_do_prazo"
    return {"situacao_piso": situacao,
            "iteracao_piso": evento["iteracao"] if evento else None,
            "tempo_total_piso_s": evento["tempo_total_s"] if evento else None}


def resumir(medicoes: list[dict], pasta: Path | None = None) -> dict:
    """Consolida buscas concluídas. Tempos de preparação já integram os eventos."""
    ufes = defaultdict(list)
    itc = defaultdict(list)
    vistos = set()
    for m in medicoes:
        chave = (m["problema"], m["braco"], m["instancia"], m["configuracao"], m["seed"])
        if chave in vistos:
            raise ValueError(f"Medição de piloto repetida: {chave}")
        vistos.add(chave)
        if m["problema"] == "ufes":
            ufes[m["instancia"], m["braco"]].append(m)
        elif m["problema"] == "itc2007_cbctt":
            itc[m["braco"]].append(m)
        else:
            raise ValueError(f"Problema desconhecido: {m['problema']}")

    marcos, ganhos = [], []
    curvas = defaultdict(dict)
    for (instancia, braco), linhas in sorted(ufes.items()):
        valores = []
        for m in linhas:
            serie = trajetoria(m)
            valores.append(serie)
            marcos.append({"instancia": instancia, "braco": braco, "seed": m["seed"],
                           **{f"fo_{t}s": serie[t] for t in MARCOS}, **_marco_piso(m)})
        for a, b in ((180, 360), (360, 480), (180, 480)):
            pares = [(s[a], s[b]) for s in valores if s[a] is not None and s[b] is not None]
            absolutos = [antes - depois for antes, depois in pares]
            percentuais = [100 * (antes - depois) / antes for antes, depois in pares if antes > 0]
            ganhos.append({
                "instancia": instancia, "braco": braco, "de_s": a, "ate_s": b,
                "sementes": len(linhas), "pares_com_fo": len(pares),
                "novas_factiveis": sum(s[a] is None and s[b] is not None for s in valores),
                "mediana_ganho_fo": median(absolutos) if absolutos else None,
                "pares_com_percentual": len(percentuais),
                "mediana_ganho_pct": median(percentuais) if percentuais else None,
            })
        if pasta is not None:
            # A média só se torna comparável quando todas as sementes têm incumbente.
            curvas[instancia][braco] = [
                {"tempo_s": t, "media_todas_factiveis": sum(v) / len(v) if None not in v else None}
                for t, v in enumerate(zip(*valores, strict=True))
            ]

    sinais = defaultdict(list)
    for g in ganhos:
        if g["de_s"] == 360 and (
            g["novas_factiveis"] or
            (g["pares_com_percentual"] >= 2 and g["mediana_ganho_pct"] >= 5)
        ):
            sinais[g["braco"]].append(g["instancia"])

    dominios = []
    for braco, linhas in sorted(itc.items()):
        metodo = linhas[0]["metodo"]
        plano = {"problema": "itc2007_cbctt", "limites_tempo_s": [78], "niveis_parallel": [1],
                 "configuracoes_piloto": {metodo: []}}
        rec, = recomendacoes(plano, linhas)
        dominios.append({"braco": braco, "buscas": len(linhas),
                         "factiveis": sum(m["factivel"] for m in linhas), **rec})
    if pasta is not None:
        salvar_csv(pasta / "marcos_ufes.csv", marcos)
        salvar_csv(pasta / "ganhos_ufes.csv", ganhos)
        for instancia, series in curvas.items():
            grafico_svg(pasta / f"curva_{instancia}.svg", series, instancia)
    return {"buscas": len(medicoes), "marcos_ufes": marcos, "ganhos_ufes": ganhos,
            "instancias_com_ganho_360_480": dict(sinais),
            "bracos_com_ganho_em_duas_instancias": sorted(k for k, v in sinais.items()
                                                         if len(v) >= 2),
            "recomendacoes_itc": dominios}
