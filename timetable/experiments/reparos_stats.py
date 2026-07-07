"""
timetable.experiments.reparos_stats
====================================

Exportação das estatísticas por operador de **reparo** (repair) do ALNS
"proposto" (``alns_search``) para um CSV por instância.

Espelho de ``timetable.experiments.destrutivos_stats`` (mesmas colunas e
mesma mecânica), voltado aos operadores de reconstrução. Objetivo: avaliar
empiricamente QUAL reparo foi mais eficiente em cada instância e, em
particular, comparar os 9 reparos genéricos (por-FO) contra os 4
soft-específicos (dirigidos a uma única soft) do subpacote
``timetable/solver/reparos/``.

Métricas exportadas (por reparo):
    - chamadas          : nº de vezes que o operador foi selecionado.
    - aceitos           : nº de iterações aceitas (SA) usando o operador.
    - melhorias         : nº de iterações em que melhorou a solução corrente.
    - taxa_melhora_pct  : 100 * melhorias / chamadas (eficiência relativa).
    - ganho_fo_total    : soma das reduções de FO nas iterações de melhora.
    - ganho_fo_medio    : ganho_fo_total / melhorias (impacto médio por melhora).
    - peso_final        : peso do operador no esquema adaptativo ao fim da busca
                          (quanto maior, mais o ALNS "aprendeu" a confiar nele).

O CSV é salvo em ``<dir_saida>/<nome_instancia>__reparos.csv``.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, List

COLUNAS: List[str] = [
    "instancia",
    "operador",
    "chamadas",
    "aceitos",
    "melhorias",
    "taxa_melhora_pct",
    "ganho_fo_total",
    "ganho_fo_medio",
    "peso_final",
]


def exportar_reparos_csv(
    *,
    resultado_alns: Any,
    nome_instancia: str,
    dir_saida: Path,
) -> Path:
    """
    Escreve um CSV com as estatísticas por reparo do ``resultado_alns``.

    ``resultado_alns`` é um ``ResultadoALNS`` (de timetable.solver.alns), do
    qual usamos ``estatisticas_operadores`` filtrando ``tipo_operador ==
    'repair'``.
    """
    dir_saida = Path(dir_saida)
    dir_saida.mkdir(parents=True, exist_ok=True)

    estatisticas = getattr(resultado_alns, "estatisticas_operadores", []) or []
    reparos = [s for s in estatisticas if getattr(s, "tipo_operador", "") == "repair"]

    # Ordena por ganho_fo_total decrescente (mais eficiente primeiro);
    # desempate por melhorias e por nome.
    reparos.sort(
        key=lambda s: (
            -float(getattr(s, "ganho_fo_total", 0.0)),
            -int(getattr(s, "melhorias", 0)),
            getattr(s, "nome_operador", ""),
        )
    )

    caminho = dir_saida / f"{nome_instancia}__reparos.csv"
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUNAS)
        for s in reparos:
            chamadas = int(getattr(s, "vezes_usado", 0))
            melhorias = int(getattr(s, "melhorias", 0))
            ganho_total = float(getattr(s, "ganho_fo_total", 0.0))
            taxa = (100.0 * melhorias / chamadas) if chamadas else 0.0
            ganho_medio = (ganho_total / melhorias) if melhorias else 0.0
            writer.writerow(
                [
                    nome_instancia,
                    getattr(s, "nome_operador", ""),
                    chamadas,
                    int(getattr(s, "aceitos", 0)),
                    melhorias,
                    round(taxa, 2),
                    round(ganho_total, 4),
                    round(ganho_medio, 4),
                    round(float(getattr(s, "peso_final", 0.0)), 6),
                ]
            )

    return caminho
