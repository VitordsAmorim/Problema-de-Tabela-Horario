"""
timetable.evaluation.janelas_professor_v3
=========================================

Soft de janelas do professor - variante v3.

Refinamento de v2: tambem penaliza aulas isoladas, mas isenta dias com
exatamente uma aula (nao ha "isolamento" se nao ha outra aula no mesmo
dia para ser referencia). Tende a ser a formulacao mais aderente a
intuicao de "buraco evitavel" e e candidata natural a baseline.
"""

from __future__ import annotations

from typing import Any, Dict, List

from timetable.models.aula import Aula
from timetable.solution.solucao import Solucao
from timetable.evaluation.components import SoftResult


def janelas_professor_v3(
    sol: Solucao,
    aula_por_id: Dict[str, Aula],
    dias: int,
) -> SoftResult:
    """
    Penaliza aulas isoladas do professor por dia, com isenção para dias de aula única.

    Variante V3 — aulas isoladas, dias com 1 aula NÃO penalizados:
      Para cada professor e cada dia:
        - Dias com 0 aulas: ignorados.
        - Dias com 1 aula: isento de penalidade (a aula está necessariamente
          isolada, mas a v3 não considera isso uma violação).
        - Dias com 2+ aulas: uma aula no período p é isolada se NÃO existe aula
          em p-1 nem em p+1. Cada aula isolada gera +1 de penalidade.
        - Penalidade por dia = número de aulas isoladas naquele dia.

    Penalidade total = soma de todas as aulas isoladas (excluindo dias únicos)
    de todos os professores em todos os dias da semana.

    Diferença em relação à v2:
      v2 penaliza o dia mesmo quando o professor tem exatamente 1 aula.
      v3 isenta esse caso, penalizando apenas quando há 2+ aulas e alguma
      delas fica sem vizinho adjacente.

    Notas sobre o breakdown:
      - O campo ``gaps`` é um alias de ``len(isoladas)`` mantido por
        compatibilidade com soft_details_export (que lê ``gaps``).
      - Dias únicos isentos aparecem no breakdown com ``observacao: "dia_unico_isento"``.
    """
    # professor -> dia -> lista de periodos
    periodos_por_prof_dia: Dict[str, Dict[int, List[int]]] = {}

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue
        prof = getattr(al, "professor", None)
        if not prof:
            continue
        dia = al.periodo.dia
        horario = al.periodo.horario
        periodos_por_prof_dia.setdefault(prof, {}).setdefault(dia, []).append(horario)

    penalidade_total = 0.0
    detalhe: Dict[str, Any] = {"por_professor": {}}

    for prof, por_dia in periodos_por_prof_dia.items():
        detalhe_prof: Dict[str, Any] = {"dias": {}, "penalidade": 0.0}
        pen_prof = 0

        for d in range(dias):
            ps = por_dia.get(d, [])

            if not ps:
                detalhe_prof["dias"][d] = {
                    "periodos": [],
                    "isoladas": [],
                    "gaps": 0,
                    "penalidade": 0.0,
                }
                continue

            # Isenção para dias com apenas 1 aula (v3: não penaliza)
            if len(ps) == 1:
                detalhe_prof["dias"][d] = {
                    "periodos": [ps[0]],
                    "isoladas": [],
                    "gaps": 0,
                    "penalidade": 0.0,
                    "observacao": "dia_unico_isento",
                }
                continue

            # 2+ aulas: verifica isolamento
            s = set(ps)
            ps_sorted = sorted(ps)
            isoladas = [p for p in ps_sorted if (p - 1) not in s and (p + 1) not in s]
            pen_dia = len(isoladas)
            pen_prof += pen_dia

            detalhe_prof["dias"][d] = {
                "periodos": ps_sorted,
                "isoladas": isoladas,
                "gaps": pen_dia,  # alias para compatibilidade com soft_details_export
                "penalidade": float(pen_dia),
            }

        detalhe_prof["penalidade"] = float(pen_prof)
        detalhe["por_professor"][prof] = detalhe_prof
        penalidade_total += float(pen_prof)

    return SoftResult(
        nome="janelas_professor",
        penalidade=float(penalidade_total),
        breakdown=detalhe,
    )
