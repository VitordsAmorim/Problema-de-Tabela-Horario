"""Estatística pareada com instâncias como blocos e correção de Holm."""

import itertools
import random
import statistics


def postos(valores: list[float]) -> list[float]:
    """Atribui postos crescentes, usando a média das posições nos empates."""
    ordenados = sorted(enumerate(valores), key=lambda x: x[1])
    saida = [0.0] * len(valores)
    i = 0
    while i < len(valores):
        j = i + 1
        while j < len(valores) and ordenados[j][1] == ordenados[i][1]:
            j += 1
        posto = (i + 1 + j) / 2
        for indice, _ in ordenados[i:j]:
            saida[indice] = posto
        i = j
    return saida


def wilcoxon(diferencas: list[float], *, seed: int = 1942, amostras: int = 20000) -> dict:
    """Testa diferenças pareadas por troca de sinais; exclui zeros e usa Monte Carlo acima de 20."""
    ds = [d for d in diferencas if d != 0]
    if not ds:
        return {"p": 1.0, "n_sem_zeros": 0, "W_mais": 0.0, "metodo": "exato"}
    ranks = postos([abs(d) for d in ds])
    observado = sum(r for d, r in zip(ds, ranks, strict=True) if d > 0)
    centro = sum(ranks) / 2
    extremo = abs(observado - centro)
    if len(ds) <= 20:
        totais = [0.0]
        for r in ranks:
            totais += [v + r for v in totais]
        p = sum(abs(v - centro) >= extremo for v in totais) / len(totais)
        metodo = "exato_por_troca_de_sinais"
    else:
        rng = random.Random(seed)
        contagem = sum(
            abs(sum(r for r in ranks if rng.randrange(2)) - centro) >= extremo
            for _ in range(amostras)
        )
        p = (contagem + 1) / (amostras + 1)
        metodo = f"Monte_Carlo_{amostras}_seed_{seed}"
    return {"p": p, "n_sem_zeros": len(ds), "W_mais": observado, "metodo": metodo}


def holm(pvalores: list[float]) -> list[float]:
    """Corrige valores-p de comparações múltiplas mantendo a ordem original dos testes."""
    saida = [1.0] * len(pvalores)
    anterior = 0.0
    for pos, indice in enumerate(sorted(range(len(pvalores)), key=pvalores.__getitem__)):
        anterior = max(anterior, min(1.0, (len(pvalores) - pos) * pvalores[indice]))
        saida[indice] = anterior
    return saida


def comparar_blocos(matriz: dict[str, list[float]]) -> dict:
    """Cada coluna é um método e cada linha, média de sementes de uma instância."""
    nomes = list(matriz)
    n = len(matriz[nomes[0]])
    if len(nomes) < 2 or n < 2 or any(len(v) != n for v in matriz.values()):
        raise ValueError("Inferência exige pelo menos dois métodos e duas instâncias completas")
    pares = []
    for a, b in itertools.combinations(nomes, 2):
        ds = [x - y for x, y in zip(matriz[a], matriz[b], strict=True)]
        pares.append(
            {
                "a": a,
                "b": b,
                **wilcoxon(ds),
                "mediana_diferenca": statistics.median(ds),
                "vitorias_a": sum(d < 0 for d in ds),
                "empates": ds.count(0),
                "derrotas_a": sum(d > 0 for d in ds),
            }
        )
    for par, p in zip(pares, holm([v["p"] for v in pares]), strict=True):
        par["p_holm"] = p
    saida = {
        "unidade": "instancia",
        "agregacao_sementes": "media",
        "n_instancias": n,
        "wilcoxon_pares": pares,
        "suposicao": "diferenças simétricas sob a hipótese nula",
    }
    if len(nomes) > 2:
        k = len(nomes)
        ranks = [postos([matriz[nome][i] for nome in nomes]) for i in range(n)]

        def estatistica(linhas: list[list[float]]) -> float:
            """Mede o afastamento dos totais de postos em relação à hipótese de igualdade."""
            somas = [sum(row[j] for row in linhas) for j in range(k)]
            return sum((s - n * (k + 1) / 2) ** 2 for s in somas)

        observado = estatistica(ranks)
        rng = random.Random(1942)
        extremos = 0
        for _ in range(20000):
            permutados = [rng.sample(row, len(row)) for row in ranks]
            extremos += estatistica(permutados) >= observado - 1e-12
        saida["friedman"] = {
            "soma_quadrados_postos_centrados": observado,
            "p_permutacao": (extremos + 1) / 20001,
            "amostras": 20000,
            "seed": 1942,
            "metodo": "permutação de métodos dentro de cada instância",
        }
    return saida


def intervalo_media(valores: list[float], *, seed: int = 1942) -> list[float]:
    """Estima o intervalo percentil da média por 2.000 reamostragens com semente fixa."""
    if len(valores) < 2:
        return [valores[0], valores[0]]
    rng = random.Random(seed)
    medias = sorted(statistics.mean(rng.choices(valores, k=len(valores))) for _ in range(2000))
    return [medias[49], medias[1949]]
