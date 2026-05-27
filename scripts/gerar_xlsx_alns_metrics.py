"""
scripts.gerar_xlsx_alns_metrics
===============================

Executa o ALNS em uma instância e gera/atualiza um XLSX com as quatro
abas detalhadas de métricas Kiefer:

    - alns_trajetoria
    - alns_destroy_ops
    - alns_repair_ops
    - alns_features_kiefer

Pode operar em dois modos:
    (a) standalone — gera um XLSX dedicado em outputs/alns_metrics/.
    (b) merge — anexa as abas a um XLSX de experimento existente
        (ex.: outputs/experimentos/*.xlsx).

Uso:
    python scripts/gerar_xlsx_alns_metrics.py
        [--instancia data/instances/toy_UFES.ctt]
        [--tempo-max-s 6]
        [--saida outputs/alns_metrics/alns_metricas.xlsx]
        [--anexar-em outputs/experimentos/algum_arquivo.xlsx]
"""
from __future__ import annotations

import argparse
import logging
import random
import sys
import time
from pathlib import Path

# Garante import do pacote timetable mesmo quando executado fora da raiz
_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from timetable.parsing.parser_ctt import load_ctt
from timetable.expansion.expandir_aulas import expandir_aulas
from timetable.domain.dominio import dominios as construir_dominios
from timetable.constraints.hard_preprocess import construir_cache_hard
from timetable.evaluation.avaliador import Avaliador
from timetable.solver.construtivo import (
    construir_solucao_guloso_restricao_mrv_lcv,
)
from timetable.solver.alns import alns_search
from timetable.solver.config import PARAMETROS_ALNS
from timetable.utils.alns_metrics_exporter import (
    construir_abas_alns,
    exportar_alns_xlsx_standalone,
    mesclar_abas_em_xlsx,
)


logger = logging.getLogger(__name__)


def executar_alns(instancia: Path, tempo_max_s: float, seed: int = 42):
    problema = load_ctt(str(instancia))
    aulas = expandir_aulas(problema)
    doms = construir_dominios(problema, aulas)
    cache = construir_cache_hard(problema)
    avaliador = Avaliador(
        problema, aulas, cache_hard=cache,
        pesos_soft=problema.pesos_soft, variante_janelas="v1",
    )
    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=problema, aulas=aulas, doms=doms, cache=cache,
        rng=random.Random(seed),
    )

    # Repasse de parâmetros do config (filtra só os aceitos por alns_search)
    aceitos = {
        "iters", "fracao_destroy", "minimo_destroy",
        "temperatura_inicial", "temperatura_inicial_modo",
        "fracao_piora_inicial", "taxa_resfriamento", "temperatura_minima",
        "penalidade_nao_alocada", "reaction_factor",
        "reward_best", "reward_improve", "reward_accept", "reward_reject",
        "peso_minimo", "worst_sample_size", "tamanho_segmento",
        "max_iters_sem_melhoria", "debug", "debug_intervalo",
        "checar_regras_de_dominio",
        # features Kiefer
        "destroy_limit_decrescente", "destroy_pct_inicial", "destroy_delta",
        "penalidade_adaptativa", "penalidade_alpha", "penalidade_p_max",
        "normalizar_pesos_por_tempo", "operador_referencia_tempo",
        "reheat_ativo", "reheat_iters", "reheat_psi",
        "usar_scores_kiefer", "sigma1", "sigma2", "sigma3",
        "repair_k_regret", "repair_noise_insercao", "repair_p_max_noise",
        "repair_eta", "repair_noise_prioridade",
    }
    kwargs = {k: v for k, v in PARAMETROS_ALNS.items() if k in aceitos}
    # Overrides
    kwargs["iters"] = 10_000
    kwargs["debug"] = False

    t0 = time.perf_counter()
    res = alns_search(
        sol=resc.solucao, problema=problema, aulas=aulas, doms=doms,
        avaliador=avaliador, cache=cache,
        rng=random.Random(seed),
        tempo_max_s=tempo_max_s,
        **kwargs,
    )
    dt = time.perf_counter() - t0
    return res, dt, len(aulas)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--instancia", type=Path,
                        default=Path("data/instances/toy_UFES.ctt"))
    parser.add_argument("--tempo-max-s", type=float, default=6.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--saida", type=Path,
        default=Path("outputs/alns_metrics/alns_metricas.xlsx"),
    )
    parser.add_argument(
        "--anexar-em", type=Path, default=None,
        help="XLSX existente onde as abas devem ser mescladas.",
    )
    parser.add_argument(
        "--trajetoria-head-limit", type=int, default=5000,
        help="Limita a aba alns_trajetoria a N linhas (None=todas).",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    logger.info(
        "Executando ALNS em %s (tempo máx %.1fs, seed %d)…",
        args.instancia, args.tempo_max_s, args.seed,
    )
    res, dt, n_aulas = executar_alns(args.instancia, args.tempo_max_s, args.seed)
    logger.info(
        "Concluído: FO %.3f → %.3f em %d iters / %.2fs, %d reheats, "
        "%d inviáveis aceitas, %d aulas",
        res.avaliacao_inicial.objetivo,
        res.avaliacao_best_global.objetivo,
        res.iteracoes, dt, res.n_reheats, res.n_inviaveis_aceitas, n_aulas,
    )

    # Constrói as abas
    abas = construir_abas_alns(
        res,
        parametros_alns=PARAMETROS_ALNS,
        trajetoria_head_limit=args.trajetoria_head_limit,
    )

    # Decide destino
    if args.anexar_em is not None:
        destino = args.anexar_em
        mesclar_abas_em_xlsx(destino, abas, substituir_existentes=True)
        logger.info("Abas mescladas em: %s", destino)
    else:
        destino = args.saida
        exportar_alns_xlsx_standalone(
            res, caminho_xlsx=destino,
            parametros_alns=PARAMETROS_ALNS,
            trajetoria_head_limit=args.trajetoria_head_limit,
        )
        logger.info("XLSX gerado em: %s", destino)


if __name__ == "__main__":
    main()
