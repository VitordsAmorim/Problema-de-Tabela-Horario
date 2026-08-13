"""
Testes de regressão da função objetivo (oráculo com seed fixa).

Valores esperados gravados em 2026-07 sobre a instância toy_UFES com
variante de janelas v3. Se um destes testes quebrar após uma mudança,
ou a mudança introduziu regressão, ou ela alterou intencionalmente o
comportamento do solver — nesse caso, atualize os valores esperados e
registre a decisão no CHANGELOG.

Determinismo:
- O construtivo guloso MRV/LCV é determinístico dada a seed (independe de
  PYTHONHASHSEED) — o valor exato de FO é sempre verificado.
- O ALNS tem trajetória sensível à ordem de hashing; o valor bit-a-bit
  (FO best e nº de iterações) só é verificado sob PYTHONHASHSEED=0.
  Nos demais casos, verificam-se propriedades (viabilidade e não-piora).
"""
from __future__ import annotations

import copy
import os
import random

import pytest

# ---- Valores esperados (oráculo) -------------------------------------------
# Atualizado em 2026-08-12 (2ª rodada): alinhamento ao pseudocódigo em dois
# pontos — (a) SELEÇÃO REATIVA passou a ser o modo padrão, no lugar de
# `roleta_pesos`; (b) `destroy_limit_decrescente` desligado, de modo que
# k = max(minimo_destroy, round(|s| × fracao_destroy)), como no pseudocódigo.
# Além disso, `selecao_operador`, `selecao_reativa_b`, `selecao_reativa_delta` e
# `resfriamento_modo` entraram na lista de chaves abaixo — antes o oráculo
# rodava com os defaults da assinatura, medindo um regime diferente do de
# produção. FO best permanece 5.0; iterações 127 → 151.
#
# Atualizado em 2026-08-12 (1ª rodada): resfriamento do SA voltou ao GEOMÉTRICO
# (`resfriamento_modo="geometrico"`, fiel ao pseudocódigo aprovado com a
# orientação — ver CHANGELOG). A FO ótima da toy permanece 5.0; a convergência
# ficou mais lenta (109 → 127 iterações), esperado: o γ=0,97 esfria mais rápido
# que a cooling rate adaptativa, logo o SA passa mais tempo em regime frio.
#
# NOTA: antes desta data, o `tempo_max_s=None` abaixo NÃO garantia resfriamento
# geométrico, apesar do comentário que existia aqui. Com `iters=200` definido,
# `_cooling_rate_iteracao` entrava pelo ramo das iterações e devolvia ρ≈0,976 —
# nunca o fallback γ=0,97. O oráculo de 109 foi gerado nesse regime.
#
# Atualizado em 2026-07-15: ativação do estágio 2 dos reparos 2stage (troca de
# sala pós-inserção, antes inerte por bug) e remoção dos operadores 2stage_mean*
# (sem contraparte teórica na FO do COMP-UFES — ver CHANGELOG). A FO ótima da
# toy permanece 5.0; a convergência ficou mais rápida (143 → 109 iterações).
FO_CONSTRUTIVO_TOY_SEED7 = 26.0
FO_ALNS_BEST_TOY_SEED42_HASHSEED0 = 5.0
ITERS_ALNS_TOY_SEED42_HASHSEED0 = 151

# Parâmetros curtos para o ALNS de regressão (rápido e determinístico).
ALNS_ITERS = 200
ALNS_MAX_SEM_MELHORIA = 80

HASHSEED_FIXA = os.environ.get("PYTHONHASHSEED") == "0"


def _rodar_alns_regressao(ctx, sol_inicial, *, seed: int):
    """ALNS em modo regressão: sem cooling por tempo e sem normalização por tempo."""
    from timetable.solver.alns import alns_search
    from timetable.solver.config import PARAMETROS_ALNS

    p = PARAMETROS_ALNS
    # Todas as chaves vêm de PARAMETROS_ALNS de propósito: o oráculo deve
    # testar a CONFIGURAÇÃO DE PRODUÇÃO. Se um default do projeto mudar, este
    # teste tem de acusar. (Até 2026-08-12, `selecao_operador` e
    # `resfriamento_modo` ficavam de fora e o oráculo media um regime que a
    # produção não usava.)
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
        # Adicionados em 2026-08-12 (seleção reativa como padrão; resfriamento):
        "selecao_operador", "selecao_reativa_b", "selecao_reativa_delta",
        "resfriamento_modo",
    ]
    return alns_search(
        sol=copy.deepcopy(sol_inicial),
        problema=ctx["problema"],
        aulas=ctx["aulas"],
        doms=ctx["doms"],
        avaliador=ctx["avaliador"],
        cache=ctx["cache"],
        iters=ALNS_ITERS,
        max_iters_sem_melhoria=ALNS_MAX_SEM_MELHORIA,
        tempo_max_s=None,                 # modo regressão: parada só por iters
        normalizar_pesos_por_tempo=False,  # modo regressão: sem pesos por tempo
        debug=False,
        rng=random.Random(seed),
        **{k: p[k] for k in chaves},
    )


def test_construtivo_guloso_fo_exata(ctx_toy, solucao_construtivo_toy):
    resc = solucao_construtivo_toy
    res = ctx_toy["avaliador"].avaliar(resc.solucao)

    assert not resc.falhas, f"construtivo deixou aulas sem alocação: {resc.falhas}"
    assert res.hard_ok, f"violações hard: {res.violacoes_hard}"
    assert res.objetivo == pytest.approx(FO_CONSTRUTIVO_TOY_SEED7)


def test_construtivo_reprodutivel_na_mesma_execucao(ctx_toy):
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    fos = []
    for _ in range(2):
        resc = construir_solucao_guloso_restricao_mrv_lcv(
            problema=ctx_toy["problema"],
            aulas=ctx_toy["aulas"],
            doms=ctx_toy["doms"],
            cache=ctx_toy["cache"],
            avaliador=ctx_toy["avaliador"],
            rng=random.Random(7),
        )
        fos.append(ctx_toy["avaliador"].avaliar(resc.solucao).objetivo)
    assert fos[0] == fos[1], "mesma seed produziu soluções diferentes"


def test_alns_propriedades(ctx_toy, solucao_construtivo_toy):
    """Sempre verificado: ALNS não piora a FO e mantém viabilidade hard."""
    fo_inicial = ctx_toy["avaliador"].avaliar(solucao_construtivo_toy.solucao).objetivo
    res = _rodar_alns_regressao(ctx_toy, solucao_construtivo_toy.solucao, seed=42)

    fo_best = res.avaliacao_best_global.objetivo
    assert fo_best <= fo_inicial, "ALNS piorou a melhor solução global"
    assert res.avaliacao_best_global.hard_ok, (
        f"melhor solução do ALNS viola hard: {res.avaliacao_best_global.violacoes_hard}"
    )


@pytest.mark.skipif(
    not HASHSEED_FIXA,
    reason="regressão bit-a-bit exige PYTHONHASHSEED=0 (ex.: PYTHONHASHSEED=0 pytest)",
)
def test_alns_regressao_bit_a_bit(ctx_toy, solucao_construtivo_toy):
    res = _rodar_alns_regressao(ctx_toy, solucao_construtivo_toy.solucao, seed=42)

    assert res.avaliacao_best_global.objetivo == pytest.approx(
        FO_ALNS_BEST_TOY_SEED42_HASHSEED0
    )
    assert res.iteracoes == ITERS_ALNS_TOY_SEED42_HASHSEED0
