from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from timetable.evaluation.components import SoftResult
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao


def _periodo_no_intervalo(periodo: int, ini: int, fim: int) -> bool:
    return ini <= periodo <= fim


def optativas_no_turno(
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    *,
    penalidade_por_aula: float = 1.0,
) -> SoftResult:
    """
    RFc3 - Optativas no turno do currículo (soft):

    Para cada aula alocada e para cada currículo associado à aula:
      - se o curso da aula for OPTATIVO naquele currículo,
        então deve ocorrer preferencialmente em um dos turnos preferidos do currículo.
      - se ficar fora, penaliza.

    Penalidade é por (aula, currículo) violado.
    """
    curriculos = getattr(problema, "curriculos", {})  # Dict[str, Curriculo]
    turnos = getattr(problema, "turnos", {})          # Dict[str, Turno]

    penal_total = 0.0
    detalhes: Dict[str, Any] = {
        "por_curriculo": {},
        "violacoes": [],
    }

    for id_aula, al in sol.alocacoes.items():
        if al is None:
            continue

        aula = aula_por_id.get(id_aula)
        if aula is None:
            continue

        codigo_curso = getattr(aula, "codigo_curso", None)
        if not codigo_curso:
            continue

        dia = al.slot.dia
        periodo = al.slot.periodo

        currs: List[str] = list(getattr(aula, "curriculos", []) or [])
        if not currs:
            continue

        for cur_cod in currs:
            cur = curriculos.get(cur_cod)
            if cur is None:
                continue

            # RFc3 só se aplica se o curso é OPTATIVO naquele currículo
            if codigo_curso not in getattr(cur, "cursos_optativos", []):
                continue

            turnos_pref: List[str] = list(getattr(cur, "turnos", []) or [])
            if not turnos_pref:
                continue

            # verifica se o período está em QUALQUER turno preferido do currículo
            ok = False
            for tnome in turnos_pref:
                t = turnos.get(tnome)
                if t is None:
                    continue
                if _periodo_no_intervalo(periodo, t.periodo_inicio, t.periodo_fim):
                    ok = True
                    break

            if ok:
                continue

            pen = float(penalidade_por_aula)
            penal_total += pen

            det_cur = detalhes["por_curriculo"].setdefault(
                cur_cod,
                {
                    "turnos_preferidos": list(turnos_pref),
                    "penalidade": 0.0,
                    "itens": [],
                },
            )
            det_cur["penalidade"] += pen

            info = {
                "id_aula": id_aula,
                "curso": codigo_curso,
                "dia": dia,
                "periodo": periodo,
                "turnos_preferidos": list(turnos_pref),
                "penalidade": pen,
            }
            det_cur["itens"].append(info)
            detalhes["violacoes"].append({"curriculo": cur_cod, **info})

    return SoftResult(
        nome="optativas_turno",
        penalidade=float(penal_total),
        breakdown=detalhes,
    )