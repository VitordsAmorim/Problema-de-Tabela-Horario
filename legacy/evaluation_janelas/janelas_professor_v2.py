"""
timetable.evaluation.janelas_professor_v2
=========================================

Soft de janelas do professor - variante v2.

Em vez de medir o span (v1), penaliza aulas isoladas dentro do dia. Todos
os dias do professor sao considerados - inclusive aqueles com uma unica
aula, que e tratada como "isolada" e contribui para a penalidade.
Mantida para confronto experimental contra v1 e v3.
"""

from __future__ import annotations

from typing import Any, Dict, List

from timetable.models.aula import Aula
from timetable.solution.solucao import Solucao
from timetable.evaluation.components import SoftResult


def janelas_professor_v2(
    sol: Solucao,
    aula_por_id: Dict[str, Aula],
    dias: int,
) -> SoftResult:
    """
    Penaliza aulas isoladas do professor por dia (semana inteira).

    Variante V2 — aulas isoladas, todos os dias penalizados:
      Para cada professor e cada dia:
        - Uma aula no período p é isolada se NÃO existe aula em p-1 nem em p+1
          naquele mesmo dia.
        - Dias com 0 aulas são ignorados.
        - Dias com 1 aula: a aula é necessariamente isolada e É penalizada
          (diferente da v3, que isenta dias com aula única).
        - Penalidade por dia = número de aulas isoladas naquele dia.

    Penalidade total = soma de todas as aulas isoladas de todos os professores
    em todos os dias da semana.

    Lógica análoga à compactacao_curriculo, porém aplicada por professor
    em vez de por currículo.

    Notas sobre o breakdown:
      - O campo ``gaps`` é um alias de ``len(isoladas)`` mantido por
        compatibilidade com soft_details_export (que lê ``gaps``).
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
