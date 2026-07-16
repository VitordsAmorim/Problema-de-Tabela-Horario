"""
Testes da interface comum de solver (SOLVERS) e da montagem canonica
do pipeline (montar_contexto).

Verifica que:
  1. O registro SOLVERS expoe os tres adaptadores esperados.
  2. O adaptador "alns_proposto" reproduz o oraculo de regressao
     (FO best 5.0 na toy_UFES, seed 42, sob PYTHONHASHSEED=0) — ou seja,
     a camada de adaptacao nao altera a trajetoria do solver real.
  3. montar_contexto produz o mesmo pipeline que a fixture ctx_toy
     (mesmo numero de aulas e mesma FO do construtivo guloso seed 7).
"""
from __future__ import annotations

import copy
import os
import random
from pathlib import Path

import pytest

# ---- Oraculo (mesmos valores de tests/test_regressao_fo.py) ----------------
FO_CONSTRUTIVO_TOY_SEED7 = 26.0
FO_ALNS_BEST_TOY_SEED42_HASHSEED0 = 5.0
ITERS_ALNS_TOY_SEED42_HASHSEED0 = 109  # atualizado 2026-07-15 (estágio 2 ativo; ver CHANGELOG)

# Parametros curtos do ALNS de regressao (identicos aos de test_regressao_fo).
ALNS_ITERS = 200
ALNS_MAX_SEM_MELHORIA = 80

INSTANCIA_TOY = Path(__file__).resolve().parent.parent / "data" / "instances" / "toy_UFES.ctt"

HASHSEED_FIXA = os.environ.get("PYTHONHASHSEED") == "0"


def _params_alns_regressao() -> dict:
    """
    Dict de parametros do "modo regressao": mesmas chaves repassadas por
    tests/test_regressao_fo.py (subconjunto de PARAMETROS_ALNS) + overrides
    deterministicos (sem cooling por tempo, sem normalizacao por tempo).
    """
    from timetable.solver.config import PARAMETROS_ALNS

    chaves = [
        "fracao_destroy", "minimo_destroy", "temperatura_inicial",
        "taxa_resfriamento", "temperatura_minima", "penalidade_nao_alocada",
        "reaction_factor", "reward_best", "reward_improve", "reward_accept",
        "reward_reject", "peso_minimo", "worst_sample_size",
        "checar_regras_de_dominio", "destroy_limit_decrescente",
        "destroy_pct_inicial", "destroy_delta", "penalidade_adaptativa",
        "penalidade_alpha", "penalidade_p_max", "operador_referencia_tempo",
        "reheat_ativo", "reheat_iters", "reheat_psi", "usar_scores_kiefer",
        "sigma1", "sigma2", "sigma3", "repair_k_regret",
        "repair_noise_insercao", "repair_p_max_noise",
        "repair_noise_prioridade",
    ]
    params = {k: PARAMETROS_ALNS[k] for k in chaves}
    params.update(
        iters=ALNS_ITERS,
        max_iters_sem_melhoria=ALNS_MAX_SEM_MELHORIA,
        tempo_max_s=None,                  # modo regressao: cooling geometrico
        normalizar_pesos_por_tempo=False,  # modo regressao: sem pesos por tempo
        debug=False,
    )
    return params


def test_registro_solvers_contem_os_tres_adaptadores():
    from timetable.solver.base import SOLVERS

    assert {"alns_proposto", "alns_sbpo", "tabu"} <= set(SOLVERS), (
        f"registro SOLVERS incompleto; chaves presentes: {sorted(SOLVERS)}"
    )
    for nome, fn in SOLVERS.items():
        assert callable(fn), f"SOLVERS[{nome!r}] nao e chamavel"


def test_montar_contexto_bate_com_fixture(ctx_toy):
    """montar_contexto reproduz a montagem manual da fixture ctx_toy."""
    from timetable.experiments.pipeline import montar_contexto
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    ctx = montar_contexto(INSTANCIA_TOY, variante_janelas="v3")

    assert len(ctx.aulas) == len(ctx_toy["aulas"]), (
        "montar_contexto expandiu um numero de aulas diferente da fixture"
    )

    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=random.Random(7),
    )
    res = ctx.avaliador.avaliar(resc.solucao)
    assert res.objetivo == pytest.approx(FO_CONSTRUTIVO_TOY_SEED7)


@pytest.mark.skipif(
    not HASHSEED_FIXA,
    reason="regressao bit-a-bit exige PYTHONHASHSEED=0 (ex.: PYTHONHASHSEED=0 pytest)",
)
def test_adaptador_alns_proposto_reproduz_oraculo():
    """
    Rodar o ALNS proposto VIA ADAPTADOR (SOLVERS['alns_proposto']) com os
    parametros de regressao reproduz o oraculo bit-a-bit — a interface
    comum nao pode alterar a trajetoria do solver real.
    """
    from timetable.experiments.pipeline import montar_contexto
    from timetable.solver.base import SOLVERS
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    ctx = montar_contexto(INSTANCIA_TOY, variante_janelas="v3")
    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=ctx.problema,
        aulas=ctx.aulas,
        doms=ctx.doms,
        cache=ctx.cache,
        avaliador=ctx.avaliador,
        rng=random.Random(7),
    )

    resultado = SOLVERS["alns_proposto"](
        copy.deepcopy(resc.solucao),
        ctx,
        params=_params_alns_regressao(),
        rng=random.Random(42),
    )

    assert resultado.nome_solver == "alns_proposto"
    assert resultado.avaliacao_best.objetivo == pytest.approx(
        FO_ALNS_BEST_TOY_SEED42_HASHSEED0
    )
    assert resultado.iteracoes == ITERS_ALNS_TOY_SEED42_HASHSEED0
    # O resultado bruto (ResultadoALNS) segue disponivel para exportadores.
    assert resultado.resultado_bruto is not None
    assert resultado.resultado_bruto.avaliacao_best_global.objetivo == pytest.approx(
        FO_ALNS_BEST_TOY_SEED42_HASHSEED0
    )
