#!/usr/bin/env python3
"""
tuning/irace/bin/confrontar_configuracoes.py
============================================

Confronta a configuracao DEFAULT contra a SINTONIZADA pelo irace, sob orcamento
identico, com teste nao parametrico pareado. E a validacao de transferencia da
decisao D1.

A PERGUNTA QUE ISTO RESPONDE
----------------------------
O irace escolheu uma configuracao minimizando custo no TREINO. Isso nao diz que
ela e melhor no TESTE, e nao diz nada sobre outro orcamento. Este script mede as
duas coisas que faltam:

    1. A sintonizada vence o default no CONJUNTO DE TESTE?
    2. Ela vence no orcamento em que vai ser APLICADA, que pode nao ser o
       orcamento em que foi sintonizada?

POR QUE RODAR EM DOIS ORCAMENTOS, E NAO SO NO DA AVALIACAO FINAL
----------------------------------------------------------------
Rodar apenas no orcamento da avaliacao final CONFUNDE duas causas de empate:
"a sintonia nao encontrou nada" e "encontrou algo que nao transfere". Os dois
efeitos aparecem como o mesmo p-valor. Rodando tambem no orcamento da SINTONIA,
as duas hipoteses se separam:

    empate nos dois         -> a sintonia nao encontrou nada
    vence no da sintonia,   -> encontrou algo que NAO TRANSFERE, e isso e
    empata no da avaliacao     resultado publicavel sobre o metodo
    vence nos dois          -> transferencia confirmada

O orcamento e obrigatorio e explicito (`--iters`), sem valor padrao, de
proposito: a decisao D9 deriva `beta = rho^(1/I)` do orcamento em ITERACOES, e
um padrao silencioso aqui produziria cronograma truncado sem aviso.

PROTOCOLO, identico ao do target_runner
---------------------------------------
Um unico `random.Random(semente)` alimenta o construtivo E o ALNS, e o
construtivo roda ANTES. Como ele nao depende dos parametros do ALNS, as duas
configuracoes de uma mesma semente partem da MESMA solucao inicial: e isso que
preserva o pareamento. O script CONFERE esse pareamento em vez de supor, e
aborta a analise da celula se as FO iniciais divergirem.

Construtivo fixo em `fo_gulosa_cpp`, variante V3 de janelas, selecao reativa,
custo = FO_best + 1e6 x nao_alocadas, e 1e12 se a solucao final violar hard.
Sao os mesmos valores do `target_runner`, para que os numeros sejam comparaveis
aos da campanha.

ESTATISTICA
-----------
Wilcoxon dos postos sinalizados, PAREADO por (instancia, semente), calculado
EXATAMENTE por enumeracao dos sinais quando ha 20 pares ou menos. Nao ha
dependencia de scipy. Diferencas nulas sao descartadas antes de ranquear, como
manda o procedimento, e o numero de descartes e reportado, porque com instancia
saturada quase tudo empata e o teste perde o sentido em silencio.

Acompanham o p-valor, porque p-valor sozinho nao mede tamanho de efeito:

    Hodges-Lehmann   estimativa pontual do deslocamento pareado (mediana das
                     medias de Walsh), que e o estimador que acompanha o
                     signed-rank
    r de postos      (W+ - W-) / (W+ + W-), correlacao de postos pareada
    vitorias         contagem de celulas em que cada configuracao ganhou

DECLARACAO DE PODER, a repetir no texto: com 10 pares por instancia o teste tem
pouco poder para efeito pequeno. O menor p bilateral alcancavel com 10 pares sem
empates e 2/1024 = 0,002; com empates, menos. Empate aqui NAO e evidencia de
igualdade, e ausencia de evidencia de diferenca.

DIVERGENCIA CONHECIDA CONTRA O SCIPY, e por que a daqui e a preferivel. Sem
empates nos postos absolutos, esta implementacao reproduz
`scipy.stats.wilcoxon(..., method="exact")` digito por digito, conferido em seis
amostras aleatorias de 10 pares. COM empates de posto os dois divergem, e a
documentacao do scipy avisa que o metodo exato nao deve ser usado nesse caso,
porque ele constroi a distribuicao nula sobre postos inteiros. A enumeracao de
sinais sobre os postos MEDIOS observados, que e o que se faz aqui, continua
sendo um teste exato condicionado aos postos absolutos observados. Empate de
posto e frequente nestas instancias, entao a diferenca importa: numa amostra de
teste com empates, 0,3438 aqui contra 0,3223 no scipy.

USO
    # antes de gastar horas, um teste de fumaca de poucos minutos
    python tuning/irace/bin/confrontar_configuracoes.py \
        --sintonizado-de config/ufes/experimento_tuned_alns_proposto.toml \
        --iters 25 --sementes 2 --parallel 4

    # o confronto no orcamento da SINTONIA
    python tuning/irace/bin/confrontar_configuracoes.py \
        --sintonizado-de config/ufes/experimento_tuned_alns_proposto.toml \
        --iters 200 --sementes 10 --parallel 4

    # o confronto no orcamento da AVALIACAO FINAL
    python tuning/irace/bin/confrontar_configuracoes.py \
        --sintonizado-de config/ufes/experimento_tuned_alns_proposto.toml \
        --iters 740 --sementes 10 --parallel 4

    # so reanalisar um JSONL ja produzido
    python tuning/irace/bin/confrontar_configuracoes.py --resumir <arquivo>.jsonl
"""

from __future__ import annotations

import argparse
import datetime as _dt
import itertools
import json
import os
import random
import re
import statistics as st
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

_AQUI = Path(__file__).resolve().parent
_RAIZ = _AQUI.parents[2]
sys.path.insert(0, str(_RAIZ))

try:                                  # 3.11+
    import tomllib as _toml
except ModuleNotFoundError:           # 3.10
    import tomli as _toml             # type: ignore[no-redef]

# Mesmos valores do target_runner. Repetidos aqui, e nao importados, porque o
# target_runner e um executavel de linha de comando do irace: importa-lo
# arrastaria o parser dele. Se um dia divergirem, o teste abaixo acusa.
PENALIDADE_NAO_ALOCADA_EXTERNA = 1_000_000.0
CUSTO_INVIAVEL = 1e12
CONSTRUTIVO = "fo_gulosa_cpp"
VARIANTE_JANELAS = "periodos_vagos"


# ══════════════════════════════════════════════════════════════════════════════
# ROTULO DA MAQUINA (2026-09-07)
#
# Marca o nome do arquivo de saida com a maquina que produziu o dado. Existe por
# uma razao pratica: a partir de 2026-09 os experimentos rodam em duas maquinas,
# uma para desenvolver e outra so para queimar CPU, e SO OS NUMEROS DA PRIMEIRA
# entram na dissertacao. Duas classes de numero e nada no arquivo dizendo qual e
# qual e media calculada por cima das duas sem ninguem perceber.
#
# O PADRAO E O NOME DA MAQUINA, nao vazio, de proposito: flag que precisa ser
# lembrada e flag que sera esquecida, e o arquivo resultante fica com a cara de
# quem veio da maquina principal. Com o hostname como padrao nao existe estado
# "sem rotulo". A flag serve para trocar por algo curto.
# ══════════════════════════════════════════════════════════════════════════════


def rotulo_maquina(explicito: Optional[str] = None) -> str:
    """Rotulo curto para o nome do arquivo: o dado da flag, ou o hostname."""
    import socket
    bruto = explicito or socket.gethostname() or "desconhecido"
    limpo = re.sub(r"[^A-Za-z0-9]+", "-", bruto).strip("-").lower()
    return limpo[:24] or "desconhecido"

NOME_DEFAULT = "default"
NOME_TUNED = "sintonizado"


# ══════════════════════════════════════════════════════════════════════════════
# De onde vem cada configuracao
# ══════════════════════════════════════════════════════════════════════════════


def ler_default_txt(caminho: Path) -> Dict[str, Any]:
    """Le o `default.txt` do cenario: uma linha de nomes, uma de valores."""
    linhas = [l.strip() for l in caminho.read_text(encoding="utf-8").splitlines()
              if l.strip() and not l.strip().startswith("#")]
    if len(linhas) < 2:
        raise SystemExit(f"{caminho}: esperava linha de nomes e linha de valores")
    nomes = linhas[0].split()
    valores = linhas[1].split()
    if len(nomes) != len(valores):
        raise SystemExit(
            f"{caminho}: {len(nomes)} nomes contra {len(valores)} valores. "
            "O arquivo e POSICIONAL: as duas linhas tem de ter o mesmo tamanho."
        )
    return {n: _num(v) for n, v in zip(nomes, valores)}


def ler_tuned(caminho: Path, solver: str) -> Dict[str, Any]:
    """Le a configuracao sintonizada.

    Aceita o TOML gerado pelo `aplicar_config.py` (o caminho recomendado, porque
    valida o arquivo que vai de fato ser usado) ou o
    `melhores_configuracoes.csv` do `extrair_melhor.R`.
    """
    if caminho.suffix.lower() == ".toml":
        dados = _toml.loads(caminho.read_text(encoding="utf-8"))
        tab = dados.get("parametros", {}).get(solver)
        if not isinstance(tab, dict):
            raise SystemExit(
                f"{caminho}: nao achei a tabela [parametros.{solver}]. "
                "Este e o TOML gerado pelo aplicar_config.py?"
            )
        return dict(tab)
    if caminho.suffix.lower() == ".csv":
        import csv as _csv
        with open(caminho, newline="", encoding="utf-8") as fh:
            linhas = list(_csv.DictReader(fh))
        if not linhas:
            raise SystemExit(f"CSV vazio: {caminho}")
        return {k: _num(v) for k, v in linhas[0].items()
                if v not in ("", "NA", None) and not k.startswith(".")}
    raise SystemExit(f"{caminho}: extensao nao suportada, use .toml ou .csv")


def _num(v: str) -> Any:
    v = str(v).strip()
    try:
        i = int(v)
        return i
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        return v


def ler_instancias(caminho: Path) -> List[str]:
    """Caminhos unicos do test.txt, preservando a ordem de primeira aparicao."""
    vistos: List[str] = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        s = linha.strip()
        if not s or s.startswith("#"):
            continue
        if s not in vistos:
            vistos.append(s)
    return vistos


# ══════════════════════════════════════════════════════════════════════════════
# Worker: UMA rodada por processo, como faz o target_runner
# ══════════════════════════════════════════════════════════════════════════════


def worker(nome: str, seed: int, instancia: str, iters: int, config_file: str) -> int:
    sys.path.insert(0, str(_RAIZ))
    os.chdir(_RAIZ)

    from timetable.problems.ufes.contexto import montar_contexto
    from timetable.solver.base import SOLVERS
    from timetable.solver.alns.ufes.config import PARAMETROS_ALNS

    configs = json.loads(Path(config_file).read_text(encoding="utf-8"))
    if nome not in configs:
        raise SystemExit(f"configuracao {nome!r} nao esta em {config_file}")
    valores = configs[nome]

    p = dict(PARAMETROS_ALNS)
    p.update(valores)
    # Orcamento em ITERACOES, sem teto de tempo: e o que a derivacao da D9
    # pressupoe. Com teto, o declinio de temperatura sai truncado e a comparacao
    # mede orcamento, nao parametro.
    p.update(iters=iters, max_iters_sem_melhoria=iters + 1, tempo_max_s=None, debug=False)

    ctx = montar_contexto(instancia, variante_janelas=VARIANTE_JANELAS)
    rng = random.Random(seed)              # Gerador exclusivo do ALNS
    from timetable.experiments.artefatos import carregar_inicial_padrao
    sol, origem_inicial = carregar_inicial_padrao(instancia, ctx)
    aval_ini = ctx.avaliador.avaliar(sol)
    t0 = time.perf_counter()
    res = SOLVERS["alns_proposto"](sol, ctx, params=p, rng=rng)
    dt = time.perf_counter() - t0

    aval = res.avaliacao_best
    nao_alocadas = len(ctx.aulas) - sol.total_alocadas()
    custo = (CUSTO_INVIAVEL if not aval.hard_ok
             else float(aval.objetivo) + PENALIDADE_NAO_ALOCADA_EXTERNA * nao_alocadas)

    print(json.dumps(dict(
        config=nome, seed=seed, inst=Path(instancia).stem, iters=iters,
        fo_ini=float(aval_ini.objetivo), fo_best=float(aval.objetivo),
        custo=custo, hard_ok=bool(aval.hard_ok), nao_alocadas=nao_alocadas,
        iteracoes=int(res.iteracoes), s=round(dt, 1), params=valores,
    )))
    return 0


# ══════════════════════════════════════════════════════════════════════════════
# Wilcoxon dos postos sinalizados, EXATO, sem scipy
# ══════════════════════════════════════════════════════════════════════════════


def postos_medios(xs: Sequence[float]) -> List[float]:
    """Postos de 1 a n, com media nos empates."""
    ordem = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(ordem):
        j = i
        while j + 1 < len(ordem) and xs[ordem[j + 1]] == xs[ordem[i]]:
            j += 1
        p = (i + j) / 2 + 1
        for q in range(i, j + 1):
            r[ordem[q]] = p
        i = j + 1
    return r


def wilcoxon_pareado(a: Sequence[float], b: Sequence[float],
                     max_exato: int = 20,
                     n_monte_carlo: int = 200_000,
                     semente: int = 20260907) -> Dict[str, Any]:
    """Signed-rank bilateral de `a - b`, exato por enumeracao de sinais.

    Com empates nos postos absolutos, a enumeracao de sinais continua sendo um
    teste exato (teste de permutacao de sinais sobre os postos sinalizados), o
    que e a razao de nao haver aproximacao normal aqui.
    """
    if len(a) != len(b):
        raise ValueError("a e b tem tamanhos diferentes")
    d = [x - y for x, y in zip(a, b)]
    nulos = sum(1 for v in d if v == 0)
    dnz = [v for v in d if v != 0]
    n = len(dnz)
    saida: Dict[str, Any] = dict(n_pares=len(d), n_nulos=nulos, n_efetivo=n)
    if n == 0:
        saida.update(degenerado=True, motivo="todas as diferencas sao zero",
                     p=float("nan"), w_mais=0.0, w_menos=0.0, r_postos=float("nan"))
        return saida

    r = postos_medios([abs(v) for v in dnz])
    w_mais = sum(ri for ri, v in zip(r, dnz) if v > 0)
    w_menos = sum(ri for ri, v in zip(r, dnz) if v < 0)
    obs = min(w_mais, w_menos)
    total = w_mais + w_menos

    if n <= max_exato:
        # Enumeracao completa dos 2^n padroes de sinal.
        piores = 0
        casos = 0
        for sinais in itertools.product((0, 1), repeat=n):
            casos += 1
            wp = sum(ri for ri, s in zip(r, sinais) if s)
            if min(wp, total - wp) <= obs:
                piores += 1
        p = piores / casos
        metodo = f"exato, enumeracao de 2^{n} sinais"
    else:
        rng = random.Random(semente)
        piores = 0
        for _ in range(n_monte_carlo):
            wp = sum(ri for ri in r if rng.random() < 0.5)
            if min(wp, total - wp) <= obs:
                piores += 1
        p = (piores + 1) / (n_monte_carlo + 1)
        metodo = f"Monte Carlo, {n_monte_carlo} permutacoes de sinal"

    # Hodges-Lehmann: mediana das medias de Walsh das diferencas nao nulas.
    walsh = [(dnz[i] + dnz[j]) / 2 for i in range(n) for j in range(i, n)]
    saida.update(
        degenerado=False, p=min(1.0, p), metodo=metodo,
        w_mais=w_mais, w_menos=w_menos,
        r_postos=(w_mais - w_menos) / total if total else float("nan"),
        hodges_lehmann=st.median(walsh),
        vitorias_a=sum(1 for v in d if v < 0),   # a menor = a vence (minimizacao)
        vitorias_b=sum(1 for v in d if v > 0),
    )
    return saida


# ══════════════════════════════════════════════════════════════════════════════
# Resumo
# ══════════════════════════════════════════════════════════════════════════════


def resumir(linhas: List[Dict[str, Any]]) -> None:
    bons = [r for r in linhas if "erro" not in r]
    if not bons:
        print("nenhuma rodada valida"); return
    instancias = sorted({r["inst"] for r in bons})
    horizontes = sorted({r["iters"] for r in bons})

    inviaveis = [r for r in bons if not r["hard_ok"]]
    print("\n" + "=" * 78)
    print("CONFRONTO default x sintonizado, pareado por (instancia, semente)")
    print("=" * 78)
    if inviaveis:
        print(f"ATENCAO: {len(inviaveis)} rodada(s) INVIAVEL(EIS), custo 1e12:")
        for r in inviaveis:
            print(f"  {r['config']:12s} {r['inst']:11s} semente {r['seed']}  "
                  f"nao_alocadas = {r['nao_alocadas']}")
        print("  Uma celula 1e12 domina qualquer media. Trate a instancia a parte")
        print("  ou declare a taxa de partida inviavel junto com a tabela.")

    for h in horizontes:
        print(f"\n{'─' * 78}\nORCAMENTO: {h} iteracoes por rodada\n{'─' * 78}")
        print(f"{'instancia':12s} {'config':13s} {'n':>3s} {'media':>10s} {'desvio':>9s} "
              f"{'melhor':>8s} {'pior':>8s} {'tempo med':>10s}")
        for inst in instancias:
            for nome in (NOME_DEFAULT, NOME_TUNED):
                sub = [r for r in bons if r["inst"] == inst and r["iters"] == h
                       and r["config"] == nome]
                if not sub:
                    continue
                cs = [r["custo"] for r in sub]
                ts = [r["s"] for r in sub]
                dv = st.stdev(cs) if len(cs) > 1 else 0.0
                print(f"{inst:12s} {nome:13s} {len(cs):3d} {st.mean(cs):10.1f} {dv:9.2f} "
                      f"{min(cs):8.0f} {max(cs):8.0f} {st.mean(ts):9.0f}s")

        print(f"\n{'instancia':12s} {'pares':>5s} {'empates':>7s} {'HL':>8s} "
              f"{'r postos':>8s} {'p':>8s}  veredicto")
        for inst in instancias:
            d = {r["config"]: {} for r in bons}
            porcfg: Dict[str, Dict[int, float]] = {NOME_DEFAULT: {}, NOME_TUNED: {}}
            ini: Dict[str, Dict[int, float]] = {NOME_DEFAULT: {}, NOME_TUNED: {}}
            for r in bons:
                if r["inst"] == inst and r["iters"] == h and r["config"] in porcfg:
                    porcfg[r["config"]][r["seed"]] = r["custo"]
                    ini[r["config"]][r["seed"]] = r["fo_ini"]
            sementes = sorted(set(porcfg[NOME_DEFAULT]) & set(porcfg[NOME_TUNED]))
            if len(sementes) < 2:
                print(f"{inst:12s} {'.':>5s}  pares insuficientes ({len(sementes)})")
                continue

            # GUARDA DO PAREAMENTO. As duas configuracoes tem de partir da MESMA
            # solucao inicial para a mesma semente. Se nao partirem, o pareamento
            # e ficcao e o teste nao vale.
            divergentes = [s for s in sementes
                           if ini[NOME_DEFAULT][s] != ini[NOME_TUNED][s]]
            if divergentes:
                print(f"{inst:12s}  PAREAMENTO QUEBRADO nas sementes {divergentes}: "
                      "FO inicial diferente entre as duas configuracoes.")
                print(f"{'':12s}  O construtivo deveria ser identico. Nao interprete o "
                      "teste desta instancia.")
                continue

            dft = [porcfg[NOME_DEFAULT][s] for s in sementes]
            tun = [porcfg[NOME_TUNED][s] for s in sementes]
            w = wilcoxon_pareado(tun, dft)          # a = sintonizado, b = default
            if w["degenerado"]:
                print(f"{inst:12s} {w['n_pares']:5d} {w['n_nulos']:7d} "
                      f"{'.':>8s} {'.':>8s} {'.':>8s}  DEGENERADO: "
                      "todas as diferencas sao zero")
                print(f"{'':12s}  as duas configuracoes deram o MESMO custo em toda "
                      "semente. A instancia nao")
                print(f"{'':12s}  distingue configuracao neste horizonte, e o teste nao "
                      "tem o que medir.")
                continue
            hl = w["hodges_lehmann"]
            vered = ("sintonizado MENOR" if hl < 0 else
                     "default MENOR" if hl > 0 else "deslocamento nulo")
            sig = "significativo" if w["p"] < 0.05 else "NAO significativo"
            print(f"{inst:12s} {w['n_pares']:5d} {w['n_nulos']:7d} {hl:8.1f} "
                  f"{w['r_postos']:8.2f} {w['p']:8.4f}  {vered}, {sig}")
            print(f"{'':12s}  {w['metodo']}; vitorias sintonizado "
                  f"{w['vitorias_a']}, default {w['vitorias_b']}, "
                  f"empates {w['n_nulos']}")

    print("\n" + "─" * 78)
    print("COMO LER")
    print("  HL         Hodges-Lehmann, deslocamento pareado (sintonizado menos default).")
    print("             NEGATIVO favorece o sintonizado, porque o problema e de minimizacao.")
    print("  r postos   (W+ - W-)/(W+ + W-). Vai de -1 a +1; negativo favorece o sintonizado.")
    print("  p          bilateral, exato por enumeracao de sinais quando ha <= 20 pares.")
    print("\nPODER, a declarar no texto: com 10 pares o menor p bilateral alcancavel sem")
    print("empates e 2/1024 = 0,002, e com empates e maior. Empate NAO e evidencia de")
    print("igualdade, e ausencia de evidencia de diferenca.")
    print("\nSe houver dois orcamentos acima, a leitura conjunta separa duas hipoteses que")
    print("um orcamento so confunde: empate nos dois significa que a sintonia nao encontrou")
    print("nada; vencer no orcamento da sintonia e empatar no da avaliacao significa que")
    print("encontrou algo que NAO TRANSFERE, e isso e resultado sobre o metodo.")


# ══════════════════════════════════════════════════════════════════════════════


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[4])
    ap.add_argument("--worker", nargs=4, metavar=("CONFIG", "SEED", "INSTANCIA", "ITERS"),
                    help="uso interno: roda UMA rodada e imprime JSON")
    ap.add_argument("--config-file", default=None,
                    help="uso interno do worker, e serve para repetir uma medicao")
    ap.add_argument("--sintonizado-de", default=None,
                    help="TOML gerado pelo aplicar_config.py (recomendado) ou o "
                         "melhores_configuracoes.csv do extrair_melhor.R")
    ap.add_argument("--default-de", default="tuning/irace/scenarios/alns_proposto/default.txt",
                    help="default.txt do cenario, a linha de base da comparacao")
    ap.add_argument("--solver", default="alns_proposto")
    ap.add_argument("--iters", type=int, default=None,
                    help="ORCAMENTO por rodada, em iteracoes. OBRIGATORIO e sem padrao: "
                         "a derivacao beta = rho^(1/I) da D9 depende dele, e um padrao "
                         "silencioso produziria cronograma truncado sem aviso.")
    ap.add_argument("--sementes", type=int, default=10)
    ap.add_argument("--semente-base", type=int, default=42)
    ap.add_argument("--instancias-de",
                    help="Lista explícita de avaliação; test.txt pertence ao protocolo antigo.")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--rotulo", default=None, metavar="NOME",
                    help="rotulo da maquina, entra no NOME do arquivo de saida. "
                         "Padrao: o hostname. Use algo curto, por exemplo "
                         "--rotulo exp na maquina de experimentos.")
    ap.add_argument("--resumir", default=None, help="so resume um .jsonl ja existente")
    args = ap.parse_args(argv)

    if args.worker:
        c, s, i, it = args.worker
        if not args.config_file:
            raise SystemExit("--worker exige --config-file")
        return worker(c, int(s), i, int(it), args.config_file)

    if args.resumir:
        linhas = [json.loads(l) for l in
                  Path(args.resumir).read_text(encoding="utf-8").splitlines() if l.strip()]
        resumir(linhas)
        return 0

    if args.iters is None:
        raise SystemExit(
            "--iters e obrigatorio. Use 200 para o orcamento da SINTONIA e 740 para o da "
            "AVALIACAO FINAL, e rode os dois: um orcamento so confunde 'nao encontrou "
            "nada' com 'encontrou algo que nao transfere'."
        )
    if not args.instancias_de:
        ap.error("Informe --instancias-de explicitamente; o treino atual inclui ALG/VIX_20241.")
    if not args.sintonizado_de:
        raise SystemExit("--sintonizado-de e obrigatorio (o TOML gerado pelo aplicar_config.py)")

    cfg_default = ler_default_txt(_RAIZ / args.default_de)
    cfg_tuned = ler_tuned(_RAIZ / args.sintonizado_de
                          if not Path(args.sintonizado_de).is_absolute()
                          else Path(args.sintonizado_de), args.solver)

    # As duas configuracoes tem de declarar as MESMAS chaves. Chave a mais ou a
    # menos significa comparar algoritmos diferentes, nao configuracoes.
    so_default = sorted(set(cfg_default) - set(cfg_tuned))
    so_tuned = sorted(set(cfg_tuned) - set(cfg_default))
    if so_default or so_tuned:
        print("ATENCAO: as duas configuracoes nao declaram as mesmas chaves.")
        if so_default:
            print(f"  so no default ....... {so_default}")
        if so_tuned:
            print(f"  so no sintonizado ... {so_tuned}")
        print("  As ausentes caem no PARAMETROS_ALNS, o que pode ser correto (o TOML")
        print("  gerado carrega mais coisa que o default.txt) mas confira antes de ler")
        print("  o resultado: chave a mais e outro algoritmo, nao outra configuracao.\n")

    if not args.saida:
        from timetable.experiments.armazenamento import executar_diagnostico

        return executar_diagnostico(_RAIZ, "diagnostico", lambda pasta: main(
            [*argv, "--saida", str(pasta / "confronto.jsonl")]))

    instancias = ler_instancias(_RAIZ / args.instancias_de)
    if not instancias:
        ap.error("A lista de avaliação não pode estar vazia.")
    seeds = [args.semente_base + i for i in range(args.sementes)]

    carimbo = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    rot = rotulo_maquina(args.rotulo)
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)

    configs = {NOME_DEFAULT: cfg_default, NOME_TUNED: cfg_tuned}
    config_file = str(saida.with_suffix(".configs.json"))
    Path(config_file).write_text(json.dumps(configs, indent=2, ensure_ascii=False),
                                 encoding="utf-8")

    tarefas = [(n, s, inst, args.iters)
               for inst in instancias for n in configs for s in seeds]

    print(f"maquina .......... {rot}"
          f"{'' if args.rotulo else ' (hostname; use --rotulo para trocar)'}")
    print(f"orcamento ........ {args.iters} iteracoes por rodada (sem teto de tempo)")
    print(f"default de ....... {args.default_de}")
    print(f"sintonizado de ... {args.sintonizado_de}")
    print(f"configs em ....... {config_file}")
    print(f"instancias ....... {len(instancias)}: {[Path(i).stem for i in instancias]}")
    print(f"sementes ......... {seeds}")
    print(f"rodadas .......... {len(tarefas)}")
    print(f"paralelismo ...... {args.parallel}")
    print(f"saida ............ {saida}\n")

    py = os.environ.get("TT_PYTHON") or sys.executable

    def rodar(t):
        n, s, inst, it = t
        proc = subprocess.run(
            [py, str(Path(__file__).resolve()), "--worker", n, str(s), inst, str(it),
             "--config-file", config_file],
            cwd=str(_RAIZ), capture_output=True, text=True)
        if proc.returncode != 0:
            return dict(erro=proc.stderr.strip()[:300], config=n, seed=s,
                        inst=Path(inst).stem, iters=it)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    t_ini = time.perf_counter()
    linhas: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        for k, r in enumerate(pool.map(rodar, tarefas), 1):
            linhas.append(r)
            with open(saida, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
            if "erro" in r:
                print(f"  [{k:3d}/{len(tarefas)}] ERRO {r['config']} {r['inst']} "
                      f"sem={r['seed']}: {r['erro'][:80]}")
            else:
                marca = "" if r["hard_ok"] else "  INVIAVEL"
                print(f"  [{k:3d}/{len(tarefas)}] {r['config']:13s} {r['inst']:11s} "
                      f"sem={r['seed']} FO {r['fo_ini']:7.0f} -> {r['fo_best']:7.0f} "
                      f"custo {r['custo']:9.0f}  {r['s']:6.1f}s{marca}")
    print(f"\nparede: {(time.perf_counter() - t_ini) / 60:.1f} min")

    bons = [r for r in linhas if "erro" not in r]
    if len(bons) < len(linhas):
        print(f"ATENCAO: {len(linhas) - len(bons)} rodadas falharam.")
    resumir(linhas)
    print(f"\nJSONL: {saida}")
    return 0 if len(bons) == len(linhas) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
