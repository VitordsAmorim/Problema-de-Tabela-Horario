"""Seleção pré-especificada. Nenhuma decisão recebe instâncias reservadas."""
from __future__ import annotations

import csv
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

from comum import METODOS, PLANO, RAIZ, REFERENCIAS, digest, gravar, ler
from execucoes import busca


def espaco(metodo):
    arq = RAIZ / "r" / f"{metodo}_parameters.txt"
    return {n: (t, float(a), float(b)) for n, t, a, b in re.findall(
        r'^(\w+)\s+""\s+([ri])\s+\(([\d.]+),\s*([\d.]+)\)', arq.read_text(), re.M)}


def parametros(metodo, campos):
    dominio = espaco(metodo)
    if campos.keys() != dominio.keys():
        raise ValueError(f"Parâmetros divergentes em {metodo}: {campos.keys() ^ dominio.keys()}")
    p = dict(REFERENCIAS[metodo]["parametros"])
    for nome, valor in campos.items():
        tipo, a, b = dominio[nome]
        x = float(valor)
        if not a <= x <= b or (tipo == "i" and not x.is_integer()):
            raise ValueError(f"Fora do domínio: {nome}={valor}")
        p[nome] = int(x) if tipo == "i" else x
    return p


def cenario(base, metodo, rodada):
    pasta = base / "racing" / metodo
    destino = pasta / f"r{rodada + 1:02}"
    destino.mkdir(parents=True, exist_ok=True)
    nomes = list(espaco(metodo))
    if not nomes:
        raise ValueError(f"Espaço de busca vazio: {metodo}")
    ref = REFERENCIAS[metodo]
    definicao = (RAIZ / "r" / f"{metodo}_parameters.txt").read_text(encoding="utf-8")
    padrao = dict(ref["parametros"])
    calibracao = base / "calibracao.json"
    if calibracao.is_file():
        chave, teto = ("selecao_reativa_b" if metodo == "alns" else "populacao",
                       ler(calibracao)["tetos"][metodo])
        piso = int(espaco(metodo)[chave][1])
        definicao = re.sub(r"^(" + chave + r'\s+""\s+i\s+)\([^)]+\)',
                           lambda m: m[1] + f"({piso}, {teto})", definicao, flags=re.M)
        padrao[chave] = min(teto, padrao[chave])
    arquivos = {"parameters.txt": definicao.encode(),
                "treino.txt": ("\n".join(PLANO["treino"]) + "\n").encode(),
                "default.txt": (" ".join(nomes) + "\n" +
                                " ".join(str(padrao[n]) for n in nomes) + "\n").encode()}
    for nome, conteudo in arquivos.items():
        arq = destino / nome
        if arq.exists() and arq.read_bytes() != conteudo:
            raise ValueError(f"Cenário anterior divergente: {arq}")
        if not arq.exists():
            arq.write_bytes(conteudo)
    c = ref["racing"]
    return [shutil.which("Rscript") or "Rscript", "--vanilla", str(RAIZ / "r/executar.R"),
            str(pasta), str(destino), sys.executable, str(RAIZ),
            str(PLANO["avaliacoes_por_rodada"]), str(PLANO["seeds_irace"][metodo][rodada]), "1",
            *[str(c[k]) for k in ("firstTest", "blockSize", "eachTest", "mu", "confidence")],
            str(int(c["elitist"])), str(int(c["postselection"])), c["testType"],
            str(c["nbIterations"]), str(c["minNbSurvival"])]


def rodadas(base, metodo):
    candidatas = {digest(REFERENCIAS[metodo]["parametros"]):
                  ("referencia", REFERENCIAS[metodo]["parametros"])}
    for i in range(len(PLANO["seeds_irace"][metodo])):
        cmd = cenario(base, metodo, i)
        subprocess.run([*cmd, "--conferir-orcamento"], check=True)
        subprocess.run(cmd, check=True)
        rodada = Path(cmd[4])
        with (rodada / "elites.csv").open(encoding="utf-8-sig", newline="") as arq:
            elites = list(csv.DictReader(arq))
        if not elites or ler(rodada / "orcamento_irace.json")["realizadas"] <= 0:
            raise ValueError(f"Rodada sem evidência: {rodada}")
        for ordem, e in enumerate(elites, 1):
            p = parametros(metodo, {n: e[n] for n in espaco(metodo)})
            candidatas.setdefault(digest(p), (f"{rodada.name}_elite{ordem:03}", p))
    return dict(candidatas.values())


def experimento(base, metodo, candidatas, etapa, seeds, limite):
    resultados = []
    for nome in PLANO["treino"]:
        for i, seed in enumerate(seeds):
            ids = sorted(candidatas)
            for id_ in ids[i % len(ids):] + ids[:i % len(ids)]:
                r = busca(base, base / etapa / metodo / nome / str(seed) / id_, metodo, nome,
                          seed, candidatas[id_], limite, etapa, id_)
                resultados.append(r)
    return resultados


def fo_no_marco(r, marco):
    return min((fo for t, fo, _ in r["eventos"] if 0 <= t <= marco), default=None)


def postos(resultados, ids, seeds, marco):
    grupos = {}
    for r in resultados:
        chave = (r["instancia"], r["seed"], r["id"])
        if chave in grupos:
            raise ValueError(f"Observação duplicada: {chave}")
        grupos[chave] = fo_no_marco(r, marco)
    esperadas = {(inst, s, i) for inst in PLANO["treino"] for s in seeds for i in ids}
    if grupos.keys() != esperadas:
        raise ValueError("Bloco de treino incompleto ou com observações de fora.")
    pontos = {i: [] for i in ids}
    cobertura = dict.fromkeys(ids, 0)
    for n in PLANO["treino"]:
        for s in seeds:
            vals = {i: grupos[n, s, i] for i in ids}
            numeros = [v if v is not None else float("inf") for v in vals.values()]
            for i, v in vals.items():
                cobertura[i] += int(v is not None)
                x = float("inf") if v is None else v
                pontos[i].append(1 + sum(y < x for y in numeros) + (numeros.count(x) - 1) / 2)
    return sorted(({"id": i, "n": cobertura[i], "posto": statistics.mean(pontos[i])}
                   for i in ids), key=lambda r: (-r["n"], r["posto"], r["id"]))


def escolher(ranking, quantidade, n_pares):
    validos = [r for r in ranking if r["n"] == n_pares]
    if len(validos) < quantidade or (len(validos) > quantidade and
            validos[quantidade - 1]["posto"] == validos[quantidade]["posto"]):
        raise ValueError("Cobertura insuficiente ou empate no corte; seleção inconclusiva.")
    return [r["id"] for r in validos[:quantidade]]


def sintonizar(base, metodo):
    candidatos = rodadas(base, metodo)
    seeds, limite = PLANO["seeds_selecao"], PLANO["tempo_racing_s"]
    linhas = experimento(base, metodo, candidatos, "selecao", seeds, limite)
    ranking = postos(linhas, candidatos, seeds, limite)
    gravar(base / "selecao" / metodo / "ranking.json", ranking)
    ids = escolher(ranking, 2, len(PLANO["treino"]) * len(seeds))
    gravar(base / "selecao" / metodo / "finalistas.json", {i: candidatos[i] for i in ids})


def decidir_tempo(blocos, candidatos):
    seeds, marcos = PLANO["seeds_confirmacao"], PLANO["marcos_s"]
    total = len(PLANO["treino"]) * len(seeds)
    evidencias = {}
    for metodo in METODOS:
        linhas = blocos[metodo]
        ranks = {t: postos(linhas, candidatos[metodo], seeds, t) for t in marcos}
        melhor, = escolher(ranks[marcos[-1]], 1, total)
        pares = [r for r in linhas if r["id"] == melhor]
        evidencias[metodo] = {}
        for t in marcos:
            medianas = {}
            for inst in PLANO["treino"]:
                ganhos = []
                for r in pares:
                    if r["instancia"] != inst:
                        continue
                    curto, longo = fo_no_marco(r, t), fo_no_marco(r, marcos[-1])
                    if curto is not None:
                        ganhos.append(100 * (curto - longo) / curto if curto else 0.0)
                medianas[inst] = statistics.median(ganhos) if len(ganhos) == len(seeds) else None
            atende = (None not in medianas.values() and
                      sum(v >= PLANO["ganho_percentual"] for v in medianas.values())
                      < PLANO["min_instancias_ganho"])
            evidencias[metodo][t] = {"ranking": ranks[t], "medianas_ganho_pct": medianas,
                                     "melhor_no_maior_tempo": melhor, "atende": atende}
    tempo = next(t for t in marcos if all(evidencias[m][t]["atende"] for m in METODOS))
    vencedores = {}
    for m in METODOS:
        id_, = escolher(evidencias[m][tempo]["ranking"], 1, total)
        vencedores[m] = {"id": id_, "parametros": candidatos[m][id_]}
    return {"tempo_s": tempo, "vencedores": vencedores, "evidencias": evidencias}


def confirmar(base):
    cand = {m: ler(base / "selecao" / m / "finalistas.json") for m in METODOS}
    blocos = {m: experimento(base, m, cand[m], "confirmacao", PLANO["seeds_confirmacao"],
                             max(PLANO["marcos_s"])) for m in METODOS}
    resultado = decidir_tempo(blocos, cand)
    gravar(base / "congelamento.json", resultado)
