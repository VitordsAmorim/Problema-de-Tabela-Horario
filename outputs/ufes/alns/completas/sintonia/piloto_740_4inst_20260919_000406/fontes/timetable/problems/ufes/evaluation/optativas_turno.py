"""
timetable.problems.ufes.evaluation.optativas_turno
====================================

Soft que penaliza disciplinas optativas alocadas em turnos diferentes
do turno principal do curriculo. Por exemplo, curriculo majoritariamente
diurno tendo optativa atribuida ao noturno.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from timetable.problems.ufes.evaluation.components import SoftResult
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.solution.solucao import Solucao


def _periodo_no_intervalo(horario: int, ini: int, fim: int) -> bool:
    return ini <= horario <= fim


def optativas_no_turno(
    sol: Solucao,
    problema: Problema,
    aula_por_id: Dict[str, Aula],
    *,
    penalidade_por_aula: float = 1.0,
) -> SoftResult:
    """
    RFc3 - Optativas no turno do currículo (soft):

    Aplica-se APENAS a cursos que são optativos em algum currículo e NÃO são
    obrigatórios em nenhum currículo.

    Regra (conforme professor):
      - Se o curso é obrigatório em algum currículo → a restrição HARD de turno
        já foi aplicada (período restringido ao turno do currículo obrigatório).
        Nenhuma penalização soft adicional por currículos optativos.
      - Se o curso é APENAS optativo (não é obrigatório em nenhum currículo) →
        deve preferencialmente ser alocado no turno do currículo optativo.
        Se ficar fora, penaliza.

    Penalidade é por (aula, currículo optativo) violado.
    """
    curriculos = getattr(problema, "curriculos", {})  # Dict[str, Curriculo]
    turnos = getattr(problema, "turnos", {})  # Dict[str, Turno]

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

        # RFc3 só se aplica a cursos que NÃO são obrigatórios em nenhum currículo.
        # Se o curso é obrigatório em algum currículo, a restrição hard de turno
        # já foi aplicada: não penalizamos adicionalmente pelas relações optativas.
        if getattr(aula, "curriculos_obrigatorios", []):
            continue

        dia = al.periodo.dia
        horario = al.periodo.horario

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
                if _periodo_no_intervalo(horario, t.periodo_inicio, t.periodo_fim):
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
                "horario": horario,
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
