"""
scripts/baseline_pre_unificacao.py
==================================

Fase 0 do plano de unificação ALNS.

Grava em ``outputs/baseline_pre_unificacao.json`` a assinatura
determinística de ``alns_search`` (PARAMETROS_ALNS), para servir
de oráculo da Fase 7 (verificação de regressão pós-refatoração).

Modo regressão (determinístico bit-a-bit)
-----------------------------------------
O ALNS de A tem três fontes de não-determinismo entre execuções:

    1. ``PYTHONHASHSEED`` randomizado (default do Python 3.10+).
    2. Cooling adaptativo de Kiefer/Lewis-Thompson em
       ``_cooling_rate_iteracao``, que usa ``time.perf_counter()``.
    3. Normalização dos pesos dos operadores de reparo pelo tempo
       médio observado (Pisinger & Ropke 2007, Sec. 3.1.1).

Para reprodutibilidade bit-a-bit este script:

    - Executa com ``PYTHONHASHSEED=0`` (force no shell).
    - Passa ``tempo_max_s=None`` (cooling cai no fallback geométrico).
    - Passa ``normalizar_pesos_por_tempo=False``.

O critério de parada efetivo passa a ser ``max_iters_sem_melhoria=500``
(default já em ``PARAMETROS_ALNS``).

Uso
---
    PYTHONHASHSEED=0 python -m scripts.baseline_pre_unificacao \
        --instancia data/instances/toy_UFES.ctt \
        --seed 42
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import logging
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict

from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.domain.dominio import dominios as construir_dominios
from timetable.evaluation.avaliador import Avaliador
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.parsing.parser_ctt import load_ctt
from timetable.solver.alns import alns_search
from timetable.solver.config import PARAMETROS_ALNS
from timetable.solver.construtivo import (
    construir_solucao_guloso_restricao_mrv_lcv,
)


logger = logging.getLogger(__name__)


def _carregar_contexto(caminho: Path, *, seed_construtivo: int = 7) -> dict:
    problema = load_ctt(str(caminho))
    aulas = expandir_aulas(problema)
    doms = construir_dominios(problema, aulas)
    cache = construir_cache_hard(problema)
    pesos_soft = problema.pesos_soft or {
        "estabilidade_sala":     2.0,
        "janelas_professor":     1.0,
        "estabilidade_horario":  3.0,
        "compactacao_curriculo": 1.0,
        "optativas_turno":       1.0,
    }
    avaliador = Avaliador(
        problema, aulas, cache_hard=cache,
        pesos_soft=pesos_soft, variante_janelas="v1",
    )
    rng_c = random.Random(seed_construtivo)
    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=problema, aulas=aulas, doms=doms,
        cache=cache, avaliador=avaliador, rng=rng_c,
    )
    fo_inicial = float(avaliador.avaliar(resc.solucao).objetivo)
    return {
        "problema":  problema,
        "aulas":     aulas,
        "doms":      doms,
        "cache":     cache,
        "avaliador": avaliador,
        "sol_inicial": resc.solucao,
        "fo_inicial":  fo_inicial,
    }


def _hash_trajetoria(trajetoria) -> str:
    h = hashlib.sha1()
    for nome in sorted(vars(trajetoria).keys()):
        valor = getattr(trajetoria, nome)
        h.update(nome.encode("utf-8"))
        h.update(b"|")
        if valor and isinstance(valor[0], float):
            payload = ",".join(f"{v:.6f}" for v in valor)
        else:
            payload = ",".join(str(v) for v in valor)
        h.update(payload.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def rodar_alns_modo_regressao(ctx: dict, *, seed: int) -> Dict[str, Any]:
    """
    Executa alns_search com PARAMETROS_ALNS, mas forçando o "modo
    regressão" determinístico (sem cooling-por-tempo e sem normalização
    de pesos por tempo).
    """
    sol = copy.deepcopy(ctx["sol_inicial"])
    rng = random.Random(seed)
    p = PARAMETROS_ALNS

    t0 = time.perf_counter()
    res = alns_search(
        sol=sol,
        problema=ctx["problema"],
        aulas=ctx["aulas"],
        doms=ctx["doms"],
        avaliador=ctx["avaliador"],
        cache=ctx["cache"],
        iters=p["iters"],
        fracao_destroy=p["fracao_destroy"],
        minimo_destroy=p["minimo_destroy"],
        temperatura_inicial=p["temperatura_inicial"],
        temperatura_inicial_modo=p.get("temperatura_inicial_modo", "fixo"),
        fracao_piora_inicial=p.get("fracao_piora_inicial", 0.05),
        taxa_resfriamento=p["taxa_resfriamento"],
        temperatura_minima=p["temperatura_minima"],
        penalidade_nao_alocada=p["penalidade_nao_alocada"],
        reaction_factor=p["reaction_factor"],
        reward_best=p["reward_best"],
        reward_improve=p["reward_improve"],
        reward_accept=p["reward_accept"],
        reward_reject=p["reward_reject"],
        peso_minimo=p["peso_minimo"],
        worst_sample_size=p["worst_sample_size"],
        tamanho_segmento=p.get("tamanho_segmento", 0),
        max_iters_sem_melhoria=p.get("max_iters_sem_melhoria"),
        # Modo regressao: sem cooling-por-tempo e sem normalizacao por tempo.
        tempo_max_s=None,
        debug=False,
        debug_intervalo=p.get("debug_intervalo", 10),
        checar_regras_de_dominio=p["checar_regras_de_dominio"],
        rng=rng,
        destroy_limit_decrescente=p["destroy_limit_decrescente"],
        destroy_pct_inicial=p["destroy_pct_inicial"],
        destroy_delta=p["destroy_delta"],
        penalidade_adaptativa=p["penalidade_adaptativa"],
        penalidade_alpha=p["penalidade_alpha"],
        penalidade_p_max=p["penalidade_p_max"],
        normalizar_pesos_por_tempo=False,  # <<< modo regressao
        operador_referencia_tempo=p["operador_referencia_tempo"],
        reheat_ativo=p["reheat_ativo"],
        reheat_iters=p["reheat_iters"],
        reheat_psi=p["reheat_psi"],
        usar_scores_kiefer=p["usar_scores_kiefer"],
        sigma1=p["sigma1"],
        sigma2=p["sigma2"],
        sigma3=p["sigma3"],
        repair_k_regret=p["repair_k_regret"],
        repair_noise_insercao=p["repair_noise_insercao"],
        repair_p_max_noise=p["repair_p_max_noise"],
        repair_eta=p["repair_eta"],
        repair_noise_prioridade=p["repair_noise_prioridade"],
    )
    dt = time.perf_counter() - t0

    selecao_destroy = Counter(res.trajetoria.operador_destroy)
    selecao_repair  = Counter(res.trajetoria.operador_repair)

    estatisticas_ops = [
        {
            "tipo":         op.tipo_operador,
            "nome":         op.nome_operador,
            "vezes_usado":  op.vezes_usado,
            "aceitos":      op.aceitos,
            "melhorias":    op.melhorias,
            "peso_final":   op.peso_final,
        }
        for op in res.estatisticas_operadores
    ]

    return {
        "seed":                  seed,
        "modo":                  "regressao_deterministica",
        "pythonhashseed":        os.environ.get("PYTHONHASHSEED", "<random>"),
        "tempo_real_s":          round(dt, 4),
        "fo_inicial":            float(res.avaliacao_inicial.objetivo),
        "fo_final":              float(res.avaliacao_final.objetivo),
        "fo_best_global":        float(res.avaliacao_best_global.objetivo),
        "iteracoes_executadas":  int(res.iteracoes),
        "melhorias_best_global": int(res.melhorias_best_global),
        "melhorias_corrente":    int(res.melhorias_corrente),
        "movimentos_aceitos":    int(res.movimentos_aceitos),
        "n_reheats":             int(res.n_reheats),
        "n_inviaveis_geradas":   int(res.n_inviaveis_geradas),
        "n_inviaveis_aceitas":   int(res.n_inviaveis_aceitas),
        "selecao_destroy":       dict(selecao_destroy),
        "selecao_repair":        dict(selecao_repair),
        "estatisticas_operadores": estatisticas_ops,
        "hash_trajetoria":       _hash_trajetoria(res.trajetoria),
    }


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--instancia", type=Path,
                   default=Path("data/instances/toy_UFES.ctt"))
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--saida", type=Path,
                   default=Path("outputs/baseline_pre_unificacao.json"))
    p.add_argument("--log-level", default="INFO",
                   choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    return p.parse_args()


def main() -> int:
    args = _parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    if os.environ.get("PYTHONHASHSEED") != "0":
        logger.warning(
            "PYTHONHASHSEED nao esta '0'. Para reprodutibilidade bit-a-bit, "
            "reexecute com:  PYTHONHASHSEED=0 python -m scripts.baseline_pre_unificacao ..."
        )

    if not args.instancia.exists():
        raise SystemExit(f"Instancia nao encontrada: {args.instancia}")

    logger.info("Carregando instancia %s ...", args.instancia)
    ctx = _carregar_contexto(args.instancia)
    logger.info("Contexto: %d aulas | FO inicial=%.4f",
                len(ctx["aulas"]), ctx["fo_inicial"])

    logger.info("Rodando alns_search em modo regressao (seed=%d) ...", args.seed)
    bsl = rodar_alns_modo_regressao(ctx, seed=args.seed)
    logger.info(
        "FO_best=%.4f | iters=%d | t=%.1fs | aceitos=%d | melh_c=%d | hash=%s",
        bsl["fo_best_global"], bsl["iteracoes_executadas"], bsl["tempo_real_s"],
        bsl["movimentos_aceitos"], bsl["melhorias_corrente"], bsl["hash_trajetoria"][:12],
    )

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "instancia":   str(args.instancia),
        "fo_inicial":  ctx["fo_inicial"],
        "seed":        args.seed,
        "modo":        "regressao_deterministica",
        "comentario":  (
            "Baseline canonica para Fase 7 da unificacao ALNS. "
            "Reprodutivel bit-a-bit com PYTHONHASHSEED=0."
        ),
        "baseline_alns_search": bsl,
    }
    with args.saida.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False, sort_keys=True)
    logger.info("Baseline salva em %s", args.saida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
