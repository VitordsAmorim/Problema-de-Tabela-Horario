#!/usr/bin/env python3
"""
tuning/irace/bin/piloto/runner_sintetico.py
===========================================

Target-runner SINTETICO: devolve um custo calculado por formula, sem rodar o
ALNS. Serve ao piloto de calibracao do racing (bin/piloto_mu.ps1).

POR QUE UM RUNNER SINTETICO
---------------------------
O piloto precisa responder duas perguntas, e so a segunda depende do solver:

  (a) Quantas configuracoes o irace DERIVA por iteracao para cada valor de
      `mu`, no orcamento real de 1200 experimentos? E contabilidade interna do
      irace: nao depende do custo devolvido, so do orcamento. Com o solver
      real, responder isso custaria horas; aqui custa segundos.

  (b) O racing consegue ELIMINAR configuracoes? Isso depende da razao entre o
      efeito dos parametros e o ruido entre execucoes. Com um runner
      sintetico essa razao e um BOTAO, entao da para descobrir de quanto ela
      precisa ser para o racing funcionar, e depois medir se o solver real
      alcanca esse valor. Com o solver real as duas coisas vem misturadas e
      nao se sabe qual das duas esta falhando.

MODELO DE CUSTO
---------------
    custo = base(instancia) * (1 + efeito * s(config) + bloco * Zb + ruido * Zi)

  base(instancia)  ordem de grandeza da FO observada na instancia. Os valores
                   default vem das medicoes de 02 e 03/09/2026: VIX_20232 na
                   casa de 12 e ALG_20232 na casa de 1400 pos-ALNS. Sao ORDEM
                   DE GRANDEZA, e e so isso que o piloto precisa: o Friedman
                   opera sobre POSTOS, entao a escala nao afeta a eliminacao.

  s(config)        sinal PADRONIZADO. Parte de g, a distancia normalizada a um
                   otimo fixo, e subtrai media e divide pelo desvio de g SOBRE
                   O ESPACO, de modo que s tenha media 0 e desvio 1. Com isso
                   `efeito` E o desvio-padrao do sinal, e a razao
                   `efeito/ruido` E a razao sinal/ruido, diretamente.

                   POR QUE PADRONIZAR, CORRECAO DE 2026-09-03. Sem isso, g e
                   uma media sobre 8 dimensoes e CONCENTRA: medido por Monte
                   Carlo com 200 mil amostras (semente 7), g tem media 0,5698 e
                   desvio de apenas 0,0937. O termo de sinal `efeito * g` com
                   efeito = 0,20 tinha desvio 0,0187, enquanto o ruido com o
                   menor valor da varredura, 0,05, tinha desvio 0,05. A
                   varredura de 02/09 23:56 inteira rodou com razao sinal/ruido
                   entre 0,37 e 0,03, ou seja SEMPRE dominada por ruido, e o
                   Kendall W ficou em 0,08 a 0,15 nas oito corridas, sem
                   distinguir nada. Padronizado, `efeito` e `ruido` sao
                   comparaveis e a varredura passa a cobrir o regime util.

  Zb               EFEITO DE BLOCO: normal padrao com semente = a semente que o
                   irace passa. E o mesmo para TODAS as configuracoes daquela
                   linha (instancia, semente): representa "esta linha e mais
                   dificil". Controlado por TT_PILOTO_BLOCO.

  Zi               RUIDO DE INTERACAO configuracao x bloco: normal padrao com
                   semente derivada de (semente, configuracao). E o que faz uma
                   configuracao ir bem num bloco e mal no seguinte. Controlado
                   por TT_PILOTO_RUIDO.

  efeito           magnitude do sinal dos parametros, TT_PILOTO_EFEITO.

CORRECAO DE 2026-09-03, E O DEFEITO ERA GRAVE. A primeira versao tinha SO o
efeito de bloco, com o argumento de "preservar o pareamento do Friedman". Isso
esta errado: o Friedman opera sobre POSTOS DENTRO DO BLOCO, entao um termo comum
a todas as configuracoes de um bloco e uma transformacao monotona que NAO altera
posto nenhum. Resultado medido no piloto de 02/09 22:42: as corridas com ruido
0,05 e 0,30 sairam IDENTICAS em todas as colunas, com Kendall W = 1,00 e
Spearman = +1,00 nas 16 corridas. O botao de ruido nao estava ligado em nada.
O que derruba o teste e a INTERACAO configuracao x bloco, que e justamente o que
uma metaheuristica estocastica produz: a mesma configuracao com sementes
diferentes da resultados diferentes, e as diferencas nao sao um deslocamento
comum.

CONTRATO
--------
    runner_sintetico.py <config_id> <instance_id> <seed> <instancia> [--sw v ...]
    stdout: "<custo> <tempo_s>"

Sem imports do projeto, de proposito: o processo precisa iniciar em
milissegundos, porque o piloto o invoca 1200 vezes por corrida.
"""

from __future__ import annotations

import hashlib
import math
import os
import random
import struct
import sys

# Dominios do espaco de busca. Espelham
# tuning/irace/scenarios/alns_proposto/parameters.txt (revisao de 2026-09-02).
# (lo, hi, log)
DOMINIOS = {
    "minimo_destroy": (1.0, 10.0, False),
    "fracao_destroy": (0.05, 0.40, False),
    "fracao_piora_inicial": (0.01, 0.30, False),
    "razao_declinio": (0.0001, 0.1, True),
    "penalidade_nao_alocada": (100.0, 10000.0, True),
    "repair_k_regret": (2.0, 8.0, False),
    "repair_noise_insercao": (0.0, 0.20, False),
    "repair_noise_prioridade": (1.0, 12.0, False),
}

# Otimo sintetico: posicao normalizada em [0,1] de cada parametro. Escolhido no
# meio do dominio para nao privilegiar bordas, que o irace amostra menos.
OTIMO = {nome: 0.5 for nome in DOMINIOS}

# Media e desvio de g SOBRE O ESPACO, com os 8 parametros uniformes em [0,1].
# Obtidos por Monte Carlo, 200 mil amostras, semente 7. Servem para padronizar o
# sinal: s = (g - G_MEDIA) / G_DESVIO tem media 0 e desvio 1, e assim `efeito`
# passa a SER o desvio-padrao do sinal. Recalcular se o numero de parametros
# mudar: g concentra mais quanto mais dimensoes.
G_MEDIA = 0.5698
G_DESVIO = 0.0937

BASE_INSTANCIA = {"VIX_20232": 12.0, "ALG_20232": 1400.0,
                  "VIX_20241": 12.0, "ALG_20241": 700.0, "toy_UFES": 6.0}
BASE_PADRAO = 100.0


def _normalizar(nome: str, valor: float) -> float:
    lo, hi, log = DOMINIOS[nome]
    if log:
        return (math.log(valor) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return (valor - lo) / (hi - lo)


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print("uso: runner_sintetico.py <config_id> <instance_id> <seed> <instancia> [...]",
              file=sys.stderr)
        return 1
    seed = int(argv[2])
    instancia = argv[3]

    # Switches --nome-do-parametro valor
    config: dict[str, float] = {}
    i = 4
    while i + 1 < len(argv) + 1 and i < len(argv):
        tok = argv[i]
        if tok.startswith("--") and i + 1 < len(argv):
            chave = tok[2:].replace("-", "_")
            if chave in DOMINIOS:
                try:
                    config[chave] = float(argv[i + 1])
                except ValueError:
                    pass
            i += 2
        else:
            i += 1

    efeito = float(os.environ.get("TT_PILOTO_EFEITO", "0.20"))
    ruido = float(os.environ.get("TT_PILOTO_RUIDO", "0.10"))
    bloco = float(os.environ.get("TT_PILOTO_BLOCO", "0.10"))

    # g(config): distancia euclidiana normalizada ao otimo, em [0, 1].
    if config:
        desvios = [(_normalizar(k, v) - OTIMO[k]) ** 2 for k, v in config.items()]
        g = min(1.0, math.sqrt(sum(desvios) / len(desvios)) / 0.5)
        sinal = (g - G_MEDIA) / G_DESVIO      # media 0, desvio 1 sobre o espaco
    else:
        sinal = 0.0

    # Zb: efeito de BLOCO. Mesmo valor para todas as configuracoes desta linha.
    # O Friedman o remove ao ranquear dentro do bloco, e e isso mesmo que se
    # quer: ele modela "esta linha e mais dificil", nao ruido de comparacao.
    zb = random.Random(seed).gauss(0.0, 1.0)

    # Zi: ruido de INTERACAO configuracao x bloco. E o unico que muda POSTO
    # dentro do bloco, portanto o unico que o Friedman enxerga como ruido.
    # A semente sai de um digest de (semente, configuracao): `hash()` de string
    # nao serve, porque PYTHONHASHSEED a randomiza entre processos e cada
    # avaliacao do irace e um processo novo.
    canonico = f"{seed}|" + "|".join(f"{k}={v!r}" for k, v in sorted(config.items()))
    digest = hashlib.sha256(canonico.encode("utf-8")).digest()
    zi = random.Random(struct.unpack("<Q", digest[:8])[0]).gauss(0.0, 1.0)

    nome = os.path.splitext(os.path.basename(instancia))[0]
    base = BASE_INSTANCIA.get(nome, BASE_PADRAO)
    custo = base * (1.0 + efeito * sinal + bloco * zb + ruido * zi)
    custo = max(custo, 1e-6)

    print(f"{custo:.6f} 0.001")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
