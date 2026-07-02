"""
timetable.solver.alns_kiefer
============================

Replicação do ALNS (Adaptive Large Neighborhood Search) proposto por
Kiefer, Hartl e Schnell (2017) para o Curriculum-Based Course Timetabling
Problem (CB-CTT), formulação ITC-2007.

Referência
----------
Kiefer, A., Hartl, R. F., & Schnell, A. (2017). Adaptive large
neighborhood search for the curriculum-based course timetabling problem.
*Annals of Operations Research*, 252(2), 255–282.
https://doi.org/10.1007/s10479-016-2151-2

Visão geral
-----------
Este subpacote implementa **fielmente** o esqueleto do Algoritmo 1
do artigo, incluindo:

- 10 operadores de destruição (Seção 3.2): random, related, worst,
  random_penalty, random_period, room_day, isolation_capacity,
  spread_stability, curriculum, teacher.
- 6 operadores de reparo (Seção 3.3): 2-stage best, 2-stage mean,
  greedy, regret (5-regret), e respectivas variantes com ruído.
- Seleção por roleta com pesos atualizados por segmento e
  normalizados pelo tempo computacional (Pisinger & Ropke 2007).
- Aceitação por Simulated Annealing com cooling rate calculado por
  iteração (Lewis & Thompson 2015).
- Destroy limit decrescente ao longo da busca — característica
  distintiva do artigo.
- Reheats de temperatura após h iterações sem melhora.
- Penalidade adaptativa para soluções inviáveis (Gendreau et al. 1994).
- Parâmetros conforme Tabela 3 do artigo.
- Exportação XLSX com múltiplas abas no estilo das Tabelas 4, 10 e 11.

Adaptação para o projeto
------------------------
O domínio do projeto difere do CB-CTT do ITC-2007 em alguns pontos:
não há restrições suaves diretas de **RoomCapacity** nem
**MinWorkingDays**, mas existem componentes análogos como
``estabilidade_sala``, ``estabilidade_horario``, ``compactacao_curriculo``,
``janelas_professor`` e ``sobrecarga_professor``. O mapeamento é
explicitado em ``destroy.py`` e ``repair.py`` e documentado nas
docstrings de cada operador.

Módulos
-------
- ``parametros``: PARAMETROS_ALNS_KIEFER (Tabela 3 do artigo).
- ``estado``: dataclasses de estado adaptativo (segmentos, scores,
  tempos, pesos, temperatura).
- ``selecao``: roleta ponderada, atualização de pesos por segmento.
- ``destroy``: operadores de destruição.
- ``repair``: operadores de reparo 2-stage e 1-stage.
- ``aceitacao``: SA com cooling rate dinâmico e reheats.
- ``algoritmo``: laço principal (Algorithm 1).
- ``exportador``: exportação XLSX multi-aba.

Uso típico
----------
.. code-block:: python

    from timetable.solver.alns_kiefer import alns_kiefer_search
    from timetable.solver.alns_kiefer.parametros import PARAMETROS_ALNS_KIEFER

    resultado = alns_kiefer_search(
        sol=sol_inicial,
        problema=problema,
        aulas=aulas,
        doms=doms,
        avaliador=avaliador,
        cache=cache_hard,
        parametros=PARAMETROS_ALNS_KIEFER,
        tempo_max_s=480.0,  # tempo limite do ITC-2007
        seed=42,
    )
"""
from __future__ import annotations

from timetable.solver.alns_kiefer.algoritmo import (
    ResultadoALNSKiefer,
    alns_kiefer_search,
)
from timetable.solver.alns_kiefer.exportador import (
    construir_tabela_sensibilidade,
    exportar_alns_kiefer_xlsx,
)
from timetable.solver.alns_kiefer.parametros import (
    PARAMETROS_ALNS_KIEFER,
    destroy_pct_inicial,
)
from timetable.solver.alns_kiefer.runner import (
    resumir_resultados,
    rodar_experimento_alns_kiefer,
)

__all__ = [
    "alns_kiefer_search",
    "ResultadoALNSKiefer",
    "PARAMETROS_ALNS_KIEFER",
    "destroy_pct_inicial",
    "rodar_experimento_alns_kiefer",
    "resumir_resultados",
    "exportar_alns_kiefer_xlsx",
    "construir_tabela_sensibilidade",
]
