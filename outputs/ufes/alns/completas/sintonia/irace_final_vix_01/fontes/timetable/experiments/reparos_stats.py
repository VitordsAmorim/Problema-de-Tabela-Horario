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
    - prob_selecao      : P_i final da SELEÇÃO REATIVA, probabilidade de o
                          operador ser sorteado ao fim da busca.
                          Não representa contribuição individual.
    - fo_media_selecao  : M_i acumulado, FO média das candidatas produzidas
                          com este operador. **MENOR = MELHOR** (minimização);
                          não é a entrada da probabilidade do último segmento.
    - peso_final        : peso no esquema Ropke & Pisinger. SÓ é significativo
                          quando selecao_operador="roleta_pesos". Com a seleção
                          reativa (padrão) a maquinaria de pesos não roda e o
                          valor fica no inicial: ver decisão de 2026-08-12 em
                          docs/divergencias_codigo_vs_pseudocodigo.md (item 6).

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
    "prob_selecao",
    "fo_media_selecao",
    "peso_final",
]


def _num(valor: Any, casas: int) -> Any:
    """Arredonda quando ha valor; devolve "" quando None (celula vazia no CSV)."""
    return "" if valor is None else round(float(valor), casas)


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
                    _num(getattr(s, "prob_selecao", None), 6),
                    _num(getattr(s, "fo_media_selecao", None), 4),
                    round(float(getattr(s, "peso_final", 0.0)), 6),
                ]
            )

    return caminho
