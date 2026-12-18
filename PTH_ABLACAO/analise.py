"""A instância é o bloco. Nunca usa sementes como replicações independentes."""
import csv
import io
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev

from estrategias import VARIANTES
from timetable.experiments.comparacao.estatistica import comparar_blocos, holm, wilcoxon
from timetable.experiments.persistencia import escrever_atomico

FAMILIAS = {
    "principais": (("R", "U"), ("R", "K"), ("R+", "R")),
    "complementares": (("U+", "U"), ("K+", "K"), ("R+", "K+")),
    "interacoes": (("R", "U"), ("R", "K"), ("K", "U")),
}


def percentual(a: float, b: float) -> float | None:
    return 100 * (b - a) / b if b else None


def descrever(v: list) -> dict:
    return dict(n=len(v), media=mean(v), mediana=median(v), desvio=stdev(v) if len(v) > 1 else None,
                melhor=min(v), pior=max(v)) if v else {"n": 0}


def analisar(linhas: list[dict], nomes: list[str], sementes: list[int]) -> dict:
    esperadas = {(n, s, v) for n in nomes for s in sementes for v in VARIANTES}
    vistas = set()
    valores = defaultdict(list)
    for r in linhas:
        chave = r["instancia"], r["seed"], r["variante"]
        if chave not in esperadas or chave in vistas:
            raise ValueError(f"Busca inesperada ou duplicada {chave}")
        vistas.add(chave)
        if r["factivel"]:
            valores[chave[0], chave[2]].append(r["fo"])
    n = len(sementes)
    resumo = {nome: {v: descrever(valores[nome, v]) for v in VARIANTES} for nome in nomes}
    saida = dict(descritivas=resumo, previstas=len(esperadas), recebidas=len(vistas),
                 factiveis=sum(map(len, valores.values())), ausentes=sorted(esperadas - vistas))
    if saida["factiveis"] != len(esperadas):
        saida["aviso"] = "Cobertura incompleta. Apenas estatísticas condicionais à factibilidade."
        return saida
    # Multiplicar as médias por n mantém os postos e os empates exatos.
    custos = {v: [sum(valores[nome, v]) for nome in nomes] for v in VARIANTES}
    ganhos = {v: [b - a for a, b in zip(custos[v + "+"], custos[v], strict=True)]
              for v in ("R", "K", "U")}
    saida["friedman"] = comparar_blocos(custos)["friedman"]
    saida["unidade"] = "média por instância"
    saida["familias"] = {}
    for familia, pares in FAMILIAS.items():
        interacao = familia == "interacoes"
        matriz = ganhos if interacao else custos
        resultados = []
        for a, b in pares:
            xs, ys = matriz[a], matriz[b]
            ds = [(x - y if interacao else y - x) for x, y in zip(xs, ys, strict=True)]
            pct = [None if interacao else percentual(x, y) for x, y in zip(xs, ys, strict=True)]
            definidos = [p for p in pct if p is not None]
            resultados.append(dict(
                contraste=f"{a} × {b}", **wilcoxon(ds),
                media_pontos=mean(ds) / n, mediana_pontos=median(ds) / n,
                mediana_pct=median(definidos) if definidos else None,
                vitorias=sum(d > 0 for d in ds), empates=ds.count(0),
                derrotas=sum(d < 0 for d in ds),
                efeitos={nome: dict(pontos=d / n, pct=p)
                         for nome, d, p in zip(nomes, ds, pct, strict=True)}))
        for r, p in zip(resultados, holm([v["p"] for v in resultados]), strict=True):
            r["p_holm"] = p
        saida["familias"][familia] = resultados
    return saida


def relatorio(pasta: Path, linhas: list[dict], nomes: list[str], sementes: list[int]) -> None:
    a = analisar(linhas, nomes, sementes)
    pasta.mkdir(parents=True, exist_ok=True)
    escrever_atomico(pasta / "analise.json", json.dumps(
        a, ensure_ascii=False, allow_nan=False, indent=2).encode())
    campos = ["problema", "instancia", "variante", "seed", "factivel", "fo_inicial", "fo",
              "ganho", "ganho_pct", "alvo", "otimo", "distancia", "gap_pct", "tempo_melhor_s",
              "limite_s", "custo_inicial_s", "duracao_s", "iteracoes", "iteracoes_s"]
    csv_io = io.StringIO()
    gravar = csv.DictWriter(csv_io, fieldnames=campos, extrasaction="ignore")
    gravar.writeheader()
    gravar.writerows(linhas)
    escrever_atomico(pasta / "buscas.csv", csv_io.getvalue().encode("utf-8-sig"))
    texto = ["# Ablação no treino", "",
             f"Grades factíveis em {a['factiveis']} de {a['previstas']} buscas previstas.",
             "As configurações foram selecionadas para R, o que pode favorecer esse controle.",
             "", "|Instância|Variante|n|Média|Mediana|Desvio|Melhor|Pior|",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for nome, grupos in a["descritivas"].items():
        for v, dados in grupos.items():
            celulas = [dados.get(k) for k in ("n", "media", "mediana", "desvio", "melhor", "pior")]
            texto.append(f"|{nome}|{v}|" + "|".join(
                "—" if x is None else str(round(x, 3)) for x in celulas) + "|")
    if "aviso" in a:
        texto.extend(["", a["aviso"]])
    else:
        texto += ["", f"Friedman por permutação, p = {a['friedman']['p_permutacao']:.5f}.",
                  "Ganhos positivos favorecem a primeira variante. Nas interações, representam",
                  "quanto mais o primeiro seletor ganhou com o reaquecimento em pontos de FO.",
                  "Wilcoxon bilateral por instância, com ajuste de Holm em cada família.",
                  "O percentual usa a segunda variante como base, omitindo bases nulas."]
        if len(nomes) == 6:
            texto += ["", "Com seis instâncias, o menor p bilateral exato possível é 0,03125.",
                      "Nenhum dos três contrastes por família pode passar Holm a 5% neste desenho.",
                      "Interpretar principalmente a magnitude, a direção e a consistência dos efeitos."]
        for familia, pares in a["familias"].items():
            texto += ["", f"## {familia.capitalize()}", "",
                      "|Comparação|Mediana em pontos|Mediana (%)|Vitórias/empates/derrotas|p|p Holm|",
                      "|---|---:|---:|---:|---:|---:|"]
            for r in pares:
                pct = "—" if r["mediana_pct"] is None else f"{r['mediana_pct']:.2f}"
                texto.append(f"|{r['contraste']}|{r['mediana_pontos']:.2f}|{pct}|"
                             f"{r['vitorias']}/{r['empates']}/{r['derrotas']}|"
                             f"{r['p']:.5f}|{r['p_holm']:.5f}|")
    escrever_atomico(pasta / "relatorio.md", ("\n".join(texto) + "\n").encode())
