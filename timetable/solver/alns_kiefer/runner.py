"""
timetable.solver.alns_kiefer.runner
===================================

Orquestrador experimental do ALNS de Kiefer et al. (2017): executa
N runs com seeds distintas, agrega métricas e exporta resultados em
XLSX no estilo das Tabelas 4 e 10 do artigo.

Uso típico:

    from timetable.solver.alns_kiefer.runner import rodar_experimento_alns_kiefer

    resultados = rodar_experimento_alns_kiefer(
        sol_inicial=sol,
        problema=problema,
        aulas=aulas,
        doms=doms,
        avaliador=avaliador,
        cache=cache_hard,
        instancia="toy_UFES",
        n_runs=10,
        tempo_max_s=480.0,
        seeds=None,  # autogera
        dir_saida=Path("outputs/alns_kiefer"),
    )

Equivalente ao protocolo do artigo (Seção 4.3): 10 runs por instância,
tempo limite de 480 s (ITC-2007).
"""
from __future__ import annotations

import copy
import logging
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from timetable.constraints.hard_preprocess import HardCache
from timetable.domain.dominio import OpcaoAlocacao
from timetable.evaluation.avaliador import Avaliador
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao

from timetable.solver.alns_kiefer.algoritmo import (
    ResultadoALNSKiefer,
    alns_kiefer_search,
)
from timetable.solver.alns_kiefer.exportador import exportar_alns_kiefer_xlsx
from timetable.solver.alns_kiefer.parametros import PARAMETROS_ALNS_KIEFER


logger = logging.getLogger(__name__)


def rodar_experimento_alns_kiefer(
    *,
    sol_inicial: Solucao,
    problema: Problema,
    aulas: List[Aula],
    doms: Dict[str, List[OpcaoAlocacao]],
    avaliador: Avaliador,
    cache: HardCache,
    instancia: str,
    n_runs: int = 10,
    tempo_max_s: float = 480.0,
    seeds: Optional[Sequence[int]] = None,
    dir_saida: Optional[Path] = None,
    parametros: Optional[dict] = None,
    nome_arquivo: Optional[str] = None,
    limite_iteracoes_log: Optional[int] = 5000,
) -> List[ResultadoALNSKiefer]:
    """
    Executa N runs do ALNS Kiefer com seeds distintas e (opcionalmente)
    exporta os resultados em um XLSX multi-aba.

    Args:
        sol_inicial: solução inicial (será CLONADA antes de cada run).
        problema: instância.
        aulas: lista expandida de aulas.
        doms: domínios.
        avaliador: avaliador da FO.
        cache: cache hard.
        instancia: nome lógico da instância (usado nas planilhas).
        n_runs: número de execuções (padrão = 10, como no artigo).
        tempo_max_s: tempo limite por run (padrão = 480 s, ITC-2007).
        seeds: seeds explícitas; se None, usa [1, 2, ..., n_runs].
        dir_saida: pasta de saída para o XLSX. Se None, não exporta.
        parametros: dicionário no estilo da Tabela 3.
        nome_arquivo: nome do XLSX (padrão = ``alns_kiefer_{instancia}.xlsx``).
        limite_iteracoes_log: corte na aba "Iteracoes" para evitar XLSX
            gigantes.

    Returns:
        Lista de ResultadoALNSKiefer (um por run).
    """
    parametros = dict(parametros or PARAMETROS_ALNS_KIEFER)
    if seeds is None:
        seeds = list(range(1, n_runs + 1))
    else:
        seeds = list(seeds)
        if len(seeds) != n_runs:
            raise ValueError(
                f"len(seeds)={len(seeds)} ≠ n_runs={n_runs}. "
                f"Passe seeds explícitas correspondentes ao número de runs."
            )

    resultados: List[ResultadoALNSKiefer] = []
    for i, seed in enumerate(seeds, start=1):
        logger.info(
            "[ALNS-Kiefer] Iniciando run %d/%d na instância %s (seed=%d)",
            i, n_runs, instancia, seed,
        )
        sol_run = copy.deepcopy(sol_inicial)
        r = alns_kiefer_search(
            sol=sol_run,
            problema=problema,
            aulas=aulas,
            doms=doms,
            avaliador=avaliador,
            cache=cache,
            parametros=parametros,
            tempo_max_s=tempo_max_s,
            seed=seed,
        )
        resultados.append(r)
        logger.info(
            "[ALNS-Kiefer] Run %d concluído: best=%.4f iters=%d t=%.1fs reheats=%d",
            i, r.avaliacao_best_global.objetivo,
            r.iteracoes_executadas, r.tempo_total_s, r.n_reheats,
        )

    # Exportação opcional
    if dir_saida is not None:
        dir_saida = Path(dir_saida)
        if nome_arquivo is None:
            nome_arquivo = f"alns_kiefer_{instancia}.xlsx"
        caminho = dir_saida / nome_arquivo
        exportar_alns_kiefer_xlsx(
            resultados,
            caminho_saida=caminho,
            instancia=instancia,
            limite_iteracoes_log=limite_iteracoes_log,
        )
        logger.info("[ALNS-Kiefer] Resultados exportados para %s", caminho)

    return resultados


def resumir_resultados(resultados: Sequence[ResultadoALNSKiefer]) -> dict:
    """Sumário simples (média/mín/máx da FO) — útil para comparação rápida."""
    if not resultados:
        return {}
    fos = [r.avaliacao_best_global.objetivo for r in resultados]
    iters = [r.iteracoes_executadas for r in resultados]
    return {
        "n_runs": len(resultados),
        "fo_media": sum(fos) / len(fos),
        "fo_min": min(fos),
        "fo_max": max(fos),
        "iters_media": sum(iters) / len(iters),
        "tempo_total_s_medio": sum(r.tempo_total_s for r in resultados) / len(resultados),
    }
