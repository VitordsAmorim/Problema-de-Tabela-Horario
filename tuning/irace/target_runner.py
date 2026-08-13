#!/usr/bin/env python3
"""
tuning/irace/target_runner.py
=============================

Avalia UMA configuracao de parametros em UMA instancia com UMA seed, e
imprime em stdout o custo (minimizado) que o irace vai usar no racing.

Este script e o unico ponto de acoplamento entre o irace e o codigo do
solver. Ele NAO modifica nada do pacote ``timetable``: apenas reusa as
portas publicas ja existentes:

    timetable.experiments.pipeline.montar_contexto   (parsing -> avaliador)
    timetable.solver.construtivo.construir_solucao   (solucao inicial)
    timetable.solver.base.SOLVERS                    (adaptador uniforme)

Contrato do irace (targetRunner)
--------------------------------
Invocacao::

    target_runner.py <config_id> <instance_id> <seed> <instance> [--param valor ...]

Saida esperada em stdout (uma linha)::

    <custo> <tempo_s>

Qualquer erro deve ir para stderr e retornar exit code != 0 — o irace
aborta e mostra a mensagem, o que e o comportamento desejado (falha
silenciosa mascarada como custo alto corromperia o racing).

Traducao dos parametros
-----------------------
Cada switch ``--nome-do-parametro`` e convertido para a chave
``nome_do_parametro`` do dict ``PARAMETROS_ALNS`` / ``PARAMETROS_ALNS_SBPO``
de ``timetable/solver/config.py``. Chaves desconhecidas geram erro (mesma
filosofia anti-typo do ``config/experimento.toml``).

Funcao de custo
---------------
    custo = FO_best + PENALIDADE_NAO_ALOCADA_EXTERNA * nao_alocadas

A penalidade externa e MAIOR que a usada internamente pelo SA para
garantir ordenacao lexicografica de fato: qualquer solucao com aula nao
alocada perde para qualquer solucao completa. Solucao com hard violado
recebe custo INVIAVEL (constante grande) — nao deve acontecer, mas se
acontecer o irace elimina a configuracao no racing em vez de quebrar.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict

# ── Raiz do projeto no sys.path (permite rodar sem instalar o pacote) ────────
_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from timetable.experiments.pipeline import montar_contexto  # noqa: E402
from timetable.solver.base import SOLVERS  # noqa: E402
from timetable.solver.config import (  # noqa: E402
    PARAMETROS_ALNS,
    PARAMETROS_ALNS_SBPO,
    PARAMETROS_EXPLOSAO,
)
from timetable.solver.construtivo import construir_solucao  # noqa: E402

# ══════════════════════════════════════════════════════════════════════════════
# Constantes do protocolo de avaliacao (FIXAS durante toda a campanha irace)
# ══════════════════════════════════════════════════════════════════════════════

# Peso externo de cada aula nao alocada no custo reportado ao irace.
# Deve dominar a FO soft de qualquer instancia do conjunto.
PENALIDADE_NAO_ALOCADA_EXTERNA = 1_000_000.0

# Custo atribuido quando a solucao final viola restricao hard.
CUSTO_INVIAVEL = 1e12

# Construtivo usado para gerar a solucao inicial de TODA rodada do tuning.
# Mantido fixo: o objeto do tuning e o ALNS, nao o construtivo.
CONSTRUTIVO_PADRAO = "fo_gulosa_cpp"

# Variante da soft janelas_professor (decisao de projeto: somente v3).
VARIANTE_JANELAS = "v3"

# Chaves cujo valor vem do irace como "0"/"1" e deve virar bool.
CHAVES_BOOL = {
    "destroy_limit_decrescente",
    "penalidade_adaptativa",
    "normalizar_pesos_por_tempo",
    "reheat_ativo",
    "usar_scores_kiefer",
    "debug",
    "checar_regras_de_dominio",
}

# Chaves que devem permanecer string (categoricas).
CHAVES_STR = {
    "selecao_operador",
    "temperatura_inicial_modo",
    "operador_referencia_tempo",
}

# Chaves inteiras.
CHAVES_INT = {
    "iters",
    "minimo_destroy",
    "tamanho_segmento",
    "selecao_reativa_b",
    "max_iters_sem_melhoria",
    "worst_sample_size",
    "reheat_iters",
    "repair_k_regret",
    "repair_noise_prioridade",
    "iters_por_ciclo",
    "k_regret",
}


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════


def _coagir(chave: str, valor: str) -> Any:
    """Converte o valor textual vindo do irace para o tipo esperado pelo solver."""
    if chave in CHAVES_STR:
        return valor
    if chave in CHAVES_BOOL:
        return valor.strip().lower() in {"1", "true", "sim", "yes"}
    if chave in CHAVES_INT:
        return int(round(float(valor)))
    return float(valor)


def _parse_overrides(extras: list[str], validos: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converte ``["--fracao-destroy", "0.22", ...]`` em ``{"fracao_destroy": 0.22}``.

    Levanta ``SystemExit`` com mensagem clara se aparecer uma chave que nao
    existe no dict de parametros do solver (protecao contra typo no
    parameters.txt).
    """
    overrides: Dict[str, Any] = {}
    i = 0
    while i < len(extras):
        token = extras[i]
        if not token.startswith("--"):
            raise SystemExit(f"[target_runner] token inesperado (esperava --switch): {token!r}")
        chave = token[2:].replace("-", "_")
        if i + 1 >= len(extras):
            raise SystemExit(f"[target_runner] switch sem valor: {token!r}")
        if chave not in validos:
            raise SystemExit(
                f"[target_runner] parametro desconhecido: {chave!r}. "
                f"Chaves validas: {sorted(validos)}"
            )
        overrides[chave] = _coagir(chave, extras[i + 1])
        i += 2
    return overrides


def _custo(avaliacao: Any, nao_alocadas: int) -> float:
    if not avaliacao.hard_ok:
        return CUSTO_INVIAVEL
    return float(avaliacao.objetivo) + PENALIDADE_NAO_ALOCADA_EXTERNA * nao_alocadas


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("config_id")
    parser.add_argument("instance_id")
    parser.add_argument("seed", type=int)
    parser.add_argument("instance")
    parser.add_argument(
        "--solver",
        default="alns_proposto",
        choices=["alns_proposto", "alns_sbpo"],
        help="Qual solver esta sendo sintonizado. Define o dict base de parametros.",
    )
    parser.add_argument(
        "--construtivo",
        default=CONSTRUTIVO_PADRAO,
        help="Construtivo da solucao inicial (fixo durante a campanha).",
    )
    parser.add_argument(
        "--tempo-max-s",
        type=float,
        default=None,
        help="Orcamento de tempo POR RODADA (segundos). Sobrepoe o default do solver.",
    )
    parser.add_argument(
        "--selecao-operador",
        default=None,
        choices=["selecao_reativa", "roleta_pesos", "uniforme"],
        help=(
            "Mecanismo de selecao de operadores. FIXADO pelo target-runner, fora "
            "do espaco de busca do irace: o irace sintoniza os PARAMETROS do "
            "metodo, nao ESCOLHE o metodo. Ver o cabecalho de parameters.txt."
        ),
    )
    args, extras = parser.parse_known_args(argv)

    base = PARAMETROS_ALNS if args.solver == "alns_proposto" else PARAMETROS_ALNS_SBPO
    overrides = _parse_overrides(extras, base)

    params: Dict[str, Any] = dict(base)
    params.update(overrides)
    params["debug"] = False
    if args.tempo_max_s is not None:
        params["tempo_max_s"] = args.tempo_max_s
    if args.selecao_operador is not None and "selecao_operador" in base:
        params["selecao_operador"] = args.selecao_operador

    # O irace executa o targetRunner com cwd = execDir. As instancias do
    # train.txt/test.txt sao relativas a RAIZ do projeto, entao resolvemos
    # aqui em vez de depender do cwd.
    caminho = Path(args.instance)
    if not caminho.is_absolute() and not caminho.exists():
        caminho = _RAIZ / caminho
    if not caminho.exists():
        raise SystemExit(f"[target_runner] instancia nao encontrada: {args.instance!r}")

    t0 = time.perf_counter()

    rng = random.Random(args.seed)
    ctx = montar_contexto(caminho, variante_janelas=VARIANTE_JANELAS)

    resc = construir_solucao(
        args.construtivo,
        ctx.problema,
        ctx.aulas,
        ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=rng,
        explosao_config=PARAMETROS_EXPLOSAO,
    )

    res = SOLVERS[args.solver](resc.solucao, ctx, params=params, rng=rng)

    nao_alocadas = len(ctx.aulas) - res.solucao_best.total_alocadas()
    custo = _custo(res.avaliacao_best, nao_alocadas)
    tempo = time.perf_counter() - t0

    # Linha unica consumida pelo irace: "<custo> <tempo>"
    print(f"{custo:.6f} {tempo:.3f}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 — falha deve ser visivel ao irace
        print(f"[target_runner] ERRO: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
