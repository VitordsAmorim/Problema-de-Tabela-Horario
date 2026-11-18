#!/usr/bin/env python3
"""Runner sintético determinístico por configuração, instância e seed para estudar racing."""

from __future__ import annotations

import hashlib
import math
import os
import random
import struct
import sys

# Domínios sintéticos (lo, hi, log); não avaliam o ALNS real.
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
    """Devolve custo sintético reproduzível para estudar o racing sem executar ALNS."""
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
