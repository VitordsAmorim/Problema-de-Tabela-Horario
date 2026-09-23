#!/usr/bin/env python3
"""
tuning/irace/bin/medir_snr.py
=============================

Mede a RAZAO SINAL/RUIDO do ALNS, em dois horizontes, sem usar o irace.

A PERGUNTA QUE ISTO RESPONDE
----------------------------
O piloto sintetico de 03/09 (bin/piloto_racing.ps1) localizou o penhasco do
racing entre SNR 0,5 e 0,25, e a campanha real de 01/09 caiu no ponto de
colapso: 12 blocos e 2 eliminacoes, que no sintetico corresponde a SNR 0,25.

Em 03/09 o orcamento por avaliacao subiu de 100 para 200 iteracoes com a
HIPOTESE de que horizonte maior faz o efeito dos parametros acumular enquanto o
ruido nao cresce na mesma proporcao. Ninguem mediu isso. Se o SNR NAO crescer
com o horizonte, as ~39 h da campanha respondem a pergunta errada, e o caminho
passa a ser o profiling do solver.

O QUE E MEDIDO
--------------
Para cada instancia e cada horizonte, roda-se k configuracoes contrastantes em
m sementes cada, e decompoe-se a FO como no modelo do runner sintetico:

    y_ij = media + efeito_configuracao_i + efeito_semente_j + residuo_ij

  sigma_config   desvio dos efeitos de configuracao. E o SINAL.
  sigma_semente  desvio dos efeitos de semente. E o efeito de BLOCO, que o
                 Friedman remove ao ranquear dentro do bloco: nao atrapalha.
  sigma_residuo  desvio do residuo, ou seja a INTERACAO configuracao x semente.
                 E o unico ruido que muda POSTO dentro do bloco, portanto o
                 unico que derruba o teste.

    SNR = sigma_config / sigma_residuo

Essa e exatamente a razao `efeito/ruido` do piloto sintetico, entao o numero
medido aqui e comparavel a curva de lá.

DOIS MODOS DE ESCOLHER AS CONFIGURACOES
---------------------------------------
MODO CONTRASTANTE (`--configs 0`, o padrao historico). As tres configuracoes de
`CONFIGS` sao os dois cantos extremos mais o default, escolhidas em 02/09 por
darem FO 11, 13 e 14 em VIX_20232. **Nao sao uma amostra do espaco**, e isso tem
duas consequencias, as duas medidas:

  1. `sigma_config` mede algo mais parecido com a AMPLITUDE do espaco que com o
     desvio tipico, e portanto SUPERESTIMA o sinal. O SNR real sobre o espaco
     tende a ser MENOR que o medido assim, e o nivel fica incomparavel com o da
     campanha real.
  2. `sigma_config` tem **2 graus de liberdade** com 3 configuracoes, e por isso
     salta entre execucoes com as mesmas sementes: 66,29 para 48,21 a 50
     iteracoes, 45,46 para 82,99 a 100. Dobrar sementes NAO resolve, porque
     melhora o `sigma_residuo`, que ja tem 18 graus de liberdade. O gargalo e o
     numero de CONFIGURACOES.

  Ha ainda um terceiro defeito, de manutencao: as tres configuracoes fixas tem
  8 chaves e o espaco de busca tem 9 desde 04/09, quando `selecao_reativa_delta`
  entrou. Elas nao variam o delta, entao neste modo o instrumento e CEGO ao
  parametro do mecanismo que e a contribuicao central do trabalho.

MODO AMOSTRADO (`--configs N`, acrescentado em 2026-09-06). Sorteia N
configuracoes do proprio `parameters.txt`, uniforme no dominio declarado,
log-uniforme onde o tipo e `r,log`, descartando as que violam `[forbidden]`. E
exatamente a distribuicao da PRIMEIRA ITERACAO do irace, e o mesmo amostrador de
`medir_custo_avaliacao.py`, reaproveitado de `smoke_test.sortear_config`. Com 10
a 12 configuracoes o `sigma_config` passa a ter 9 a 11 graus de liberdade e o
NIVEL fica comparavel ao da campanha, que e o que permite ler o resultado contra
a curva do piloto sintetico.

  VIES DESTE MODO, tambem a declarar: amostra uniforme descreve a iteracao 1. O
  irace CONCENTRA nas elites nas iteracoes seguintes, e a dispersao entre
  configuracoes cai ao longo da corrida. O SNR medido aqui e, portanto, o do
  inicio do racing, nao a media da corrida.

As configuracoes sorteadas sao gravadas em `<saida>.configs.json` e cada linha
do JSONL carrega os proprios parametros, para que a medicao seja auditavel e o
`--resumir` funcione sem depender do que esta no codigo hoje.

PROTOCOLO, identico ao do target_runner
---------------------------------------
Um unico `random.Random(semente)` alimenta o construtivo E o ALNS, e o
construtivo roda ANTES. Como ele nao depende dos parametros do ALNS, todas as
configuracoes de uma mesma semente partem da MESMA solucao inicial, que e o que
preserva o pareamento. Construtivo fixo em fo_gulosa_cpp, variante V3 de
janelas, selecao_reativa.

USO
    python tuning/irace/bin/medir_snr.py --parallel 6
    python tuning/irace/bin/medir_snr.py --horizontes 100,200,400 --sementes 5
    python tuning/irace/bin/medir_snr.py --configs 12 --sementes 5 --parallel 6
    python tuning/irace/bin/medir_snr.py --resumir outputs/tuning/snr/<arquivo>.jsonl
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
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

# Configuracoes contrastantes medidas em 2026-09-02 em VIX_20232 (semente
# 1234567, 100 iteracoes): FO 11, 13 e 14 respectivamente.
CONFIGS: Dict[str, Dict[str, Any]] = {
    "default": dict(minimo_destroy=3, fracao_destroy=0.18, fracao_piora_inicial=0.05,
                    razao_declinio=0.0476, penalidade_nao_alocada=1000.0,
                    repair_k_regret=5, repair_noise_insercao=0.04,
                    repair_noise_prioridade=6),
    "frio_destroymin": dict(minimo_destroy=1, fracao_destroy=0.05, fracao_piora_inicial=0.01,
                            razao_declinio=0.0001, penalidade_nao_alocada=100.0,
                            repair_k_regret=2, repair_noise_insercao=0.0,
                            repair_noise_prioridade=1),
    "quente_destroymax": dict(minimo_destroy=10, fracao_destroy=0.40, fracao_piora_inicial=0.30,
                              razao_declinio=0.1, penalidade_nao_alocada=10000.0,
                              repair_k_regret=8, repair_noise_insercao=0.20,
                              repair_noise_prioridade=12),
}

VARIANTE_JANELAS = "periodos_vagos"
CONSTRUTIVO = "fo_gulosa_cpp"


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


# ══════════════════════════════════════════════════════════════════════════════
# Amostragem de configuracoes do espaco de busca (2026-09-06)
#
# Reaproveita o amostrador de `smoke_test.sortear_config`, o mesmo que o
# `medir_custo_avaliacao.py` usa, e o leitor de `[forbidden]` daquele script. Nao
# ha amostrador novo aqui de proposito: dois sorteadores do mesmo espaco e uma
# divergencia esperando para acontecer.
# ══════════════════════════════════════════════════════════════════════════════


def _tipar(valor: str, tipo: str) -> Any:
    """Converte o valor textual do sorteio para o tipo que o solver espera.

    `sortear_config` devolve tudo como string, porque e o que o irace passa na
    linha de comando. O `PARAMETROS_ALNS` e tipado, e passar "5" onde se espera 5
    muda comparacao e aritmetica em silencio.
    """
    if tipo == "i":
        return int(round(float(valor)))
    if tipo == "r":
        return float(valor)
    return valor


def sortear_configs(n: int, semente: int, cenario: str) -> Dict[str, Dict[str, Any]]:
    """Sorteia `n` configuracoes validas do `parameters.txt` do cenario."""
    sys.path.insert(0, str(_AQUI))
    import random

    from medir_custo_avaliacao import e_proibida, ler_proibidas
    from smoke_test import ler_parametros, sortear_config

    p_params = _RAIZ / "tuning" / "irace" / "scenarios" / cenario / "parameters.txt"
    params = ler_parametros(p_params)
    proibidas = ler_proibidas(p_params)
    tipos = {d["nome"]: d["tipo"] for d in params}

    rng = random.Random(semente)
    escolhidas: Dict[str, Dict[str, Any]] = {}
    tentativas = 0
    limite = max(100, n * 100)
    while len(escolhidas) < n and tentativas < limite:
        tentativas += 1
        c = sortear_config(params, rng)
        if e_proibida(c, proibidas):
            continue
        nome = f"s{len(escolhidas) + 1:02d}"
        escolhidas[nome] = {k: _tipar(v, tipos.get(k, "r")) for k, v in c.items()}
    if len(escolhidas) < n:
        raise SystemExit(
            f"so consegui {len(escolhidas)} de {n} configuracoes validas em "
            f"{tentativas} tentativas: a secao [forbidden] esta rejeitando quase tudo?"
        )
    return escolhidas


def carregar_configs(caminho: Optional[str]) -> Dict[str, Dict[str, Any]]:
    """Configuracoes em uso: as do arquivo, se houver, senao as fixas de CONFIGS."""
    if not caminho:
        return CONFIGS
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


# ══════════════════════════════════════════════════════════════════════════════
# Worker: UMA avaliacao por processo, como faz o target_runner
# ══════════════════════════════════════════════════════════════════════════════


def worker(config: str, seed: int, instancia: str, iters: int,
           config_file: Optional[str] = None) -> int:
    sys.path.insert(0, str(_RAIZ))
    os.chdir(_RAIZ)
    import random

    from timetable.problems.ufes.contexto import montar_contexto
    from timetable.solver.base import SOLVERS
    from timetable.solver.alns.ufes.config import PARAMETROS_ALNS

    # As configuracoes vem do arquivo quando o modo e amostrado. O worker roda em
    # OUTRO PROCESSO, entao ele nao enxerga o sorteio feito no pai: passar o
    # arquivo e o que garante que os N processos rodem as MESMAS N configuracoes.
    configs = carregar_configs(config_file)
    if config not in configs:
        raise SystemExit(f"configuracao {config!r} nao esta em "
                         f"{config_file or 'CONFIGS (modo contrastante)'}")
    valores = configs[config]

    p = dict(PARAMETROS_ALNS)
    p.update(valores)
    p.update(iters=iters, max_iters_sem_melhoria=iters + 1, tempo_max_s=None, debug=False)

    ctx = montar_contexto(f"data/instances/ufes/{instancia}", variante_janelas=VARIANTE_JANELAS)
    rng = random.Random(seed)              # Gerador exclusivo do ALNS
    from timetable.experiments.artefatos import carregar_inicial_padrao
    sol, origem_inicial = carregar_inicial_padrao(f"data/instances/ufes/{instancia}", ctx)
    fo_ini = float(ctx.avaliador.avaliar(sol).objetivo)
    t0 = time.perf_counter()
    res = SOLVERS["alns_proposto"](sol, ctx, params=p, rng=rng)
    dt = time.perf_counter() - t0
    b = res.resultado_bruto
    print(json.dumps(dict(
        config=config, seed=seed, inst=Path(instancia).stem, iters=iters,
        fo_ini=fo_ini, fo_best=float(res.avaliacao_best.objetivo),
        hard_ok=bool(res.avaliacao_best.hard_ok),
        iteracoes=int(res.iteracoes), melhorias=int(b.melhorias_best_global),
        s=round(dt, 1), beta=b.cronograma_efetivo.get("taxa_resfriamento"),
        # Os parametros vao na propria linha: assim o JSONL e auditavel sozinho e
        # o `--resumir` de um arquivo antigo nao depende do que esta no codigo hoje.
        params=valores,
    )))
    return 0


# ══════════════════════════════════════════════════════════════════════════════
# Estatistica: decomposicao de dois fatores, sem dependencia externa
# ══════════════════════════════════════════════════════════════════════════════


def decompor(y: Dict[tuple, float], configs: Sequence[str],
             seeds: Sequence[int]) -> Dict[str, float]:
    """
    y[(config, seed)] -> FO. Devolve sigma_config, sigma_semente, sigma_residuo
    e SNR. Modelo aditivo y_ij = m + a_i + b_j + r_ij.
    """
    vals = [y[(c, s)] for c in configs for s in seeds]
    m = st.mean(vals)
    a = {c: st.mean([y[(c, s)] for s in seeds]) - m for c in configs}
    b = {s: st.mean([y[(c, s)] for c in configs]) - m for s in seeds}
    r = [y[(c, s)] - m - a[c] - b[s] for c in configs for s in seeds]

    k, n = len(configs), len(seeds)
    gl_res = (k - 1) * (n - 1)
    sig_c = math.sqrt(sum(v * v for v in a.values()) / (k - 1)) if k > 1 else 0.0
    sig_s = math.sqrt(sum(v * v for v in b.values()) / (n - 1)) if n > 1 else 0.0
    sig_r = math.sqrt(sum(v * v for v in r) / gl_res) if gl_res > 0 else float("nan")
    # SNR QUANDO O DENOMINADOR E ZERO (corrigido em 2026-09-07, defeito encontrado
    # na varredura de 06/09). Havia aqui `float("inf")` para sig_r == 0, e na
    # VIX_20232 com I = 400 as 60 celulas deram FO 11,0: sig_c e sig_r zeraram
    # juntos, o quociente e 0/0, e a tabela imprimiu SNR = inf. Lido rapido, "inf"
    # sugere sinal infinito; o que houve foi o contrario, SINAL NENHUM sobre RUIDO
    # NENHUM, ou seja instancia degenerada no horizonte. Agora devolve NaN, e quem
    # imprime rotula como DEGENERADO.
    if sig_r == 0.0:
        snr_val = float("nan")           # 0/0 e indefinido, com ou sem sinal
    else:
        snr_val = sig_c / sig_r
    return dict(media=m, sigma_config=sig_c, sigma_semente=sig_s,
                sigma_residuo=sig_r, snr=snr_val,
                degenerado=bool(sig_c == 0.0 and sig_r == 0.0))


def kendall_w(y: Dict[tuple, float], configs: Sequence[str],
              seeds: Sequence[int]) -> float:
    """W de Kendall sobre a tabela configuracao x semente (postos por semente)."""
    k, n = len(configs), len(seeds)
    if k < 2 or n < 2:
        return float("nan")
    somas = {c: 0.0 for c in configs}
    for s in seeds:
        ordem = sorted(configs, key=lambda c: y[(c, s)])
        i = 0
        while i < len(ordem):
            j = i
            while j + 1 < len(ordem) and y[(ordem[j + 1], s)] == y[(ordem[i], s)]:
                j += 1
            posto = (i + j) / 2 + 1
            for q in range(i, j + 1):
                somas[ordem[q]] += posto
            i = j + 1
    media = n * (k + 1) / 2
    ss = sum((v - media) ** 2 for v in somas.values())
    return 12 * ss / (n * n * (k ** 3 - k))


# ══════════════════════════════════════════════════════════════════════════════


def resumir(linhas: List[Dict[str, Any]]) -> None:
    horizontes = sorted({r["iters"] for r in linhas})
    instancias = sorted({r["inst"] for r in linhas})
    # Os nomes saem DO DADO, nao do dicionario CONFIGS: no modo amostrado eles
    # sao s01..sNN e nao existem no codigo. As fixas, quando presentes, vem
    # primeiro e na ordem em que estao declaradas, para a tabela nao mudar de
    # ordem entre execucoes.
    presentes = {r["config"] for r in linhas}
    configs = [c for c in CONFIGS if c in presentes]
    configs += sorted(presentes - set(configs))
    amostrado = any(c not in CONFIGS for c in configs)

    print("\n" + "=" * 78)
    print("SNR DO ALNS: sinal dos parametros contra ruido de interacao")
    print("=" * 78)
    print(f"{'instancia':12s} {'iters':>5s} {'sig_conf':>9s} {'sig_sem':>8s} "
          f"{'sig_res':>8s} {'SNR':>6s} {'W':>5s} {'n':>3s}")
    print("-" * 78)
    tabela = {}
    for inst in instancias:
        for h in horizontes:
            sub = [r for r in linhas if r["inst"] == inst and r["iters"] == h]
            seeds = sorted({r["seed"] for r in sub})
            y = {(r["config"], r["seed"]): r["fo_best"] for r in sub}
            if len(y) != len(configs) * len(seeds):
                print(f"{inst:12s} {h:5d}   INCOMPLETO ({len(y)} de "
                      f"{len(configs)*len(seeds)} avaliacoes)")
                continue
            d = decompor(y, configs, seeds)
            w = kendall_w(y, configs, seeds)  # noqa: F841 - impresso abaixo
            tabela[(inst, h)] = d
            if d.get("degenerado"):
                # Todas as celulas identicas: nao ha o que ranquear, e o Friedman
                # do racing nao teria nem como formar postos neste bloco.
                snr_txt = " DEGEN"
            elif d["snr"] != d["snr"]:
                snr_txt = "   NaN"
            else:
                snr_txt = f"{d['snr']:6.2f}"
            print(f"{inst:12s} {h:5d} {d['sigma_config']:9.2f} {d['sigma_semente']:8.2f} "
                  f"{d['sigma_residuo']:8.2f} {snr_txt} {w:5.2f} {len(seeds):3d}")

    # ══════════════════════════════════════════════════════════════════════
    # CURVA DO SNR CONTRA O HORIZONTE, SEM VEREDICTO (2026-09-06)
    #
    # Aqui havia um bloco "O SNR CRESCE COM O HORIZONTE?" que decidia por
    # `vals[-1] > vals[0]`: comparava o PRIMEIRO com o ULTIMO ponto e descartava
    # os do meio. Na varredura de cinco horizontes ele imprimiu "CRESCE, fator
    # 1,11" para a ALG_20232, cuja sequencia e 0,60 / 0,74 / 0,49 / 0,50 / 0,67.
    # Nao ha tendencia ali, e o veredicto vinha em letras maiusculas.
    #
    # O veredicto foi REMOVIDO em vez de melhorado, de proposito. Com uma
    # observacao por celula e poucos horizontes, nenhuma estatistica de tendencia
    # calculada aqui teria poder para sustentar afirmacao, e um numero com
    # intervalo largo apresentado como veredicto e pior que numero nenhum. O que
    # fica e descricao: a curva, a amplitude e a razao entre o maior e o menor.
    # Para AFIRMAR tendencia seria preciso intervalo por reamostragem das
    # sementes, que este script nao produz.
    # ══════════════════════════════════════════════════════════════════════
    print("\nCURVA DO SNR CONTRA O HORIZONTE (descricao, nao veredicto)")
    for inst in instancias:
        todos = [(h, tabela[(inst, h)]) for h in horizontes if (inst, h) in tabela]
        if len(todos) < 2:
            continue
        # Horizontes DEGENERADOS saem da curva e sao listados a parte. Manter um
        # NaN no meio da sequencia produzia "maximo inf", que e leitura invertida
        # do que aconteceu.
        degen = [h for h, d in todos if d.get("degenerado")]
        vals = [(h, d["snr"]) for h, d in todos
                if not d.get("degenerado") and d["snr"] == d["snr"]]
        seq = "  ->  ".join(f"I={h}: {s:.2f}" for h, s in vals)
        if degen:
            seq += "".join(f"  ->  I={h}: DEGENERADO" for h in degen)
        print(f"  {inst:12s} {seq}")
        if degen:
            print(f"  {'':12s}   em I={', '.join(str(h) for h in degen)} TODAS as celulas deram")
            print(f"  {'':12s}   o mesmo valor: sinal zero sobre ruido zero. A instancia nao")
            print(f"  {'':12s}   discrimina nesse horizonte, e nao contribui ao racing.")
        if len(vals) >= 2:
            snrs = [s for _, s in vals]
            lo, hi = min(snrs), max(snrs)
            h_lo = next(h for h, s in vals if s == lo)
            h_hi = next(h for h, s in vals if s == hi)
            razao = (hi / lo) if lo else float("nan")
            rz = f"{razao:.2f}" if razao == razao else "indefinida"
            print(f"  {'':12s}   minimo {lo:.2f} em I={h_lo}; maximo {hi:.2f} em I={h_hi}; "
                  f"razao max/min {rz}")
    print("  SEM VEREDICTO DE TENDENCIA, de proposito: com uma observacao por celula")
    print("  nenhum teste calculado aqui tem poder para afirmar que o SNR cresce ou cai")
    print("  com o horizonte. Afirmar exige intervalo por reamostragem das sementes.")

    print("\nCOMO LER, CONTRA A CURVA DO PILOTO SINTETICO DE 03/09")
    print("  SNR >= 0,5  o racing elimina (9 a 17 eventos por corrida)")
    print("  SNR = 0,25  o racing colapsa (2 a 5 eventos) <- onde a campanha de 01/09 caiu")

    # ══════════════════════════════════════════════════════════════════════
    # GRAUS DE LIBERDADE, e por que eles vem antes do vies
    #
    # O SNR e uma razao entre dois desvios estimados. Com k configuracoes o
    # numerador tem k-1 graus de liberdade, e com 3 configuracoes sao 2: o
    # numero salta entre execucoes com as MESMAS sementes. Sem esta linha, quem
    # le a tabela nao tem como saber que a terceira casa decimal e ficcao.
    # ══════════════════════════════════════════════════════════════════════
    k, n = len(configs), max(len({r["seed"] for r in linhas}), 1)
    print(f"\nGRAUS DE LIBERDADE  sigma_config: {k - 1} (k = {k} configuracoes); "
          f"sigma_residuo: {(k - 1) * (n - 1)} (k-1 x n-1, n = {n} sementes)")
    if k - 1 < 9:
        gl = "grau" if k - 1 == 1 else "graus"
        print(f"  ATENCAO: {k - 1} {gl} de liberdade no NUMERADOR do SNR. Acrescentar")
        print("  sementes NAO resolve, melhora so o denominador. O gargalo e o numero de")
        print("  CONFIGURACOES: use --configs 10 ou mais.")

    if amostrado:
        print("\nVIES DECLARADO, modo AMOSTRADO: as configuracoes sao sorteio uniforme do")
        print("dominio declarado (log-uniforme onde o tipo e r,log), que e a distribuicao da")
        print("PRIMEIRA ITERACAO do irace. O irace CONCENTRA nas elites nas iteracoes")
        print("seguintes, e a dispersao entre configuracoes cai ao longo da corrida: o SNR")
        print("acima e o do INICIO do racing, nao a media da corrida.")
    else:
        print("\nVIES DECLARADO, modo CONTRASTANTE: as 3 configuracoes sao os dois cantos")
        print("extremos mais o default, nao uma amostra do espaco. Isso SUPERESTIMA o sinal,")
        print("entao o SNR real sobre o espaco tende a ser MENOR que o medido acima, e o")
        print("NIVEL nao e comparavel ao da campanha. Elas tambem nao variam")
        print("selecao_reativa_delta, que esta no espaco desde 04/09: neste modo o")
        print("instrumento e cego a ele. SNR baixo aqui e conclusao segura; SNR alto exige")
        print("confirmar com --configs N.")


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[4])
    ap.add_argument("--worker", nargs=4, metavar=("CONFIG", "SEED", "INSTANCIA", "ITERS"),
                    help="uso interno: roda UMA avaliacao e imprime JSON")
    ap.add_argument("--configs", type=int, default=0, metavar="N",
                    help="sorteia N configuracoes do parameters.txt em vez de usar as 3 "
                         "contrastantes fixas. 0 (padrao) mantem o modo historico. "
                         "Use 10 ou mais: com 3 o sigma_config tem 2 graus de liberdade.")
    ap.add_argument("--semente-configs", type=int, default=42, metavar="S",
                    help="semente do SORTEIO das configuracoes. Eixo independente das "
                         "sementes de execucao (--semente-base): trocar esta muda QUAIS "
                         "configuracoes sao medidas, nao como cada uma roda.")
    ap.add_argument("--cenario", default="alns_proposto",
                    help="cenario do irace de onde sai o parameters.txt para o sorteio")
    ap.add_argument("--config-file", default=None,
                    help="uso interno do worker, e tambem serve para repetir uma medicao: "
                         "JSON de configuracoes gravado por uma execucao anterior")
    ap.add_argument("--horizontes", default="100,400",
                    help="orcamentos em iteracoes, separados por virgula (default 100,400)")
    ap.add_argument("--sementes", type=int, default=5)
    ap.add_argument("--semente-base", type=int, default=42)
    ap.add_argument("--instancias", default="ALG_20232.txt,VIX_20232.txt")
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--rotulo", default=None, metavar="NOME",
                    help="rotulo da maquina, entra no NOME do arquivo de saida. "
                         "Padrao: o hostname. Use algo curto, por exemplo "
                         "--rotulo exp na maquina de experimentos.")
    ap.add_argument("--resumir", default=None, help="so resume um .jsonl ja existente")
    args = ap.parse_args(argv)

    if args.worker:
        c, s, i, it = args.worker
        return worker(c, int(s), i, int(it), args.config_file)

    if args.resumir:
        linhas = [json.loads(l) for l in Path(args.resumir).read_text(encoding="utf-8").splitlines() if l.strip()]
        resumir(linhas)
        return 0

    if not args.saida:
        from timetable.experiments.armazenamento import executar_diagnostico

        return executar_diagnostico(_RAIZ, "diagnostico", lambda pasta: main(
            [*argv, "--saida", str(pasta / "snr.jsonl")]))

    horizontes = [int(x) for x in args.horizontes.split(",")]
    instancias = args.instancias.split(",")
    seeds = [args.semente_base + i for i in range(args.sementes)]

    carimbo = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    rot = rotulo_maquina(args.rotulo)
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)

    # ══════════════════════════════════════════════════════════════════════
    # Que configuracoes serao medidas
    #
    # O arquivo e obrigatorio no modo amostrado, e nao e detalhe de
    # implementacao: os workers rodam em processos separados e nao herdam o
    # sorteio. Ele tambem e o registro do que foi medido, que o protocolo do
    # projeto exige junto de semente, versao e ambiente.
    # ══════════════════════════════════════════════════════════════════════
    config_file = args.config_file
    if args.configs > 0:
        if config_file:
            raise SystemExit("--configs e --config-file sao excludentes: ou sorteia, ou reusa")
        configs_usadas = sortear_configs(args.configs, args.semente_configs, args.cenario)
        config_file = str(saida.with_suffix(".configs.json"))
        Path(config_file).write_text(
            json.dumps(configs_usadas, indent=2, ensure_ascii=False), encoding="utf-8")
        modo = (f"AMOSTRADO, {args.configs} sorteadas do {args.cenario}/parameters.txt "
                f"(semente {args.semente_configs})")
    else:
        configs_usadas = carregar_configs(config_file)
        modo = ("reuso de " + config_file) if config_file else \
               "CONTRASTANTE (3 fixas: 2 cantos + default; sigma_config com 2 g.l.)"

    tarefas = [(c, s, inst, h) for h in horizontes for inst in instancias
               for c in configs_usadas for s in seeds]

    print(f"maquina .......... {rot}"
          f"{'' if args.rotulo else ' (hostname; use --rotulo para trocar)'}")
    print(f"modo ............. {modo}")
    if config_file:
        print(f"configs em ....... {config_file}")
    print(f"configuracoes .... {len(configs_usadas)}: {', '.join(configs_usadas)}")
    print(f"sementes ......... {seeds}")
    print(f"instancias ....... {instancias}")
    print(f"horizontes ....... {horizontes} iteracoes")
    print(f"avaliacoes ....... {len(tarefas)}")
    print(f"paralelismo ...... {args.parallel}")
    print(f"saida ............ {saida}\n")

    py = os.environ.get("TT_PYTHON") or sys.executable

    def rodar(t):
        c, s, inst, h = t
        argv_w = [py, str(Path(__file__).resolve()), "--worker", c, str(s), inst, str(h)]
        if config_file:
            argv_w += ["--config-file", config_file]
        proc = subprocess.run(argv_w, cwd=str(_RAIZ), capture_output=True, text=True)
        if proc.returncode != 0:
            return dict(erro=proc.stderr.strip()[:300], config=c, seed=s,
                        inst=Path(inst).stem, iters=h)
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
                      f"I={r['iters']}: {r['erro'][:80]}")
            else:
                print(f"  [{k:3d}/{len(tarefas)}] {r['config']:18s} {r['inst']:11s} "
                      f"I={r['iters']:4d} sem={r['seed']} FO {r['fo_ini']:7.0f} -> "
                      f"{r['fo_best']:7.0f}  {r['s']:6.1f}s")
    print(f"\nparede: {(time.perf_counter()-t_ini)/60:.1f} min")

    bons = [r for r in linhas if "erro" not in r]
    if len(bons) < len(linhas):
        print(f"ATENCAO: {len(linhas)-len(bons)} avaliacoes falharam.")
    if bons:
        resumir(bons)
    print(f"\nJSONL: {saida}")
    return 0 if len(bons) == len(linhas) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
