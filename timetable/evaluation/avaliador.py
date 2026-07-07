"""
timetable.evaluation.avaliador
==============================

Orquestrador da funcao objetivo (soft constraints).

Recebe uma solucao e devolve a soma ponderada das penalidades soft, junto
com o detalhamento por componente (SoftResult). Cada componente mora em
um modulo proprio neste pacote (compactacao_curriculo, janelas_*,
estabilidade_*, optativas_turno, sobrecarga_professor, ...), que o
avaliador combina via combinar_softs.

O parametro variante_janelas ("v1" | "v2" | "v3") seleciona qual das
tres formulacoes da restricao de janelas do professor sera usada - util
para experimentos comparativos.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from timetable.constraints.hard_preprocess import HardCache
from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema

from timetable.evaluation.components import SoftResult
from timetable.evaluation.estabilidade_sala import estabilidade_sala
from timetable.evaluation.f_objetivo import combinar_softs

from timetable.evaluation.janelas_professor import janelas_professor
from timetable.evaluation.janelas_professor_v2 import janelas_professor_v2
from timetable.evaluation.janelas_professor_v3 import janelas_professor_v3
from timetable.evaluation.estabilidade_horario import estabilidade_horario

_VARIANTES_JANELAS = {
    "v1": janelas_professor,
    "v2": janelas_professor_v2,
    "v3": janelas_professor_v3,
}

from timetable.evaluation.compactacao_curriculo import compactacao_curriculo

from timetable.evaluation.optativas_turno import optativas_no_turno
from timetable.evaluation.sobrecarga_professor import sobrecarga_professor


@dataclass(frozen=True)
class ResultadoAvaliacao:
    # HARD
    hard_ok: bool
    violacoes_hard: List[str]

    # SOFT (função objetivo)
    objetivo: float  # soma ponderada (o que você vai minimizar)
    soft_custos: Dict[str, float]  # custo ponderado por componente
    soft_penalidades: Dict[str, float]  # penalidade "crua" por componente
    soft_detalhes: Dict[str, Any]  # breakdown detalhado por componente

    # stats gerais
    stats: Dict[str, Any]


class Avaliador:
    def __init__(
        self,
        problema: Problema,
        aulas: List[Aula],
        cache_hard: Optional[HardCache] = None,
        pesos_soft: Optional[Dict[str, float]] = None,
        variante_janelas: str = "v1",
    ) -> None:
        if variante_janelas not in _VARIANTES_JANELAS:
            raise ValueError(
                f"Variante de janelas_professor desconhecida: '{variante_janelas}'. "
                f"Use uma de: {sorted(_VARIANTES_JANELAS)}."
            )
        self.problema = problema
        self.aulas = aulas
        self.aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}
        self.cache = cache_hard
        self.pesos_soft = pesos_soft or {}
        self.variante_janelas = variante_janelas
        self._fn_janelas = _VARIANTES_JANELAS[variante_janelas]

    # -------------------- HARD --------------------

    def checar_hard(self, sol) -> Tuple[bool, List[str]]:
        viol: List[str] = []

        # conflitos no mesmo (dia,horario)
        ocupado_recurso: set[Tuple[str, int, int]] = set()
        ocupado_prof: set[Tuple[str, int, int]] = set()
        ocupado_curr: set[Tuple[str, int, int]] = set()
        ocupado_curso: set[Tuple[str, int, int]] = set()

        indisps = self.cache.indisps if self.cache else None
        fixas_por_aula = self.cache.fixas_por_aula if self.cache else None
        salas_fixas_por_aula = self.cache.salas_fixas_por_aula if self.cache else None

        # RF1: todas as aulas devem estar alocadas
        for aula in self.aulas:
            if not sol.esta_alocada(aula.id_aula):
                viol.append(f"RF1: Aula não alocada: {aula.id_aula}")

        for id_aula, al in sol.alocacoes.items():

            aula = self.aula_por_id.get(id_aula)
            if aula is None:
                viol.append(f"RF: Aula desconhecida na solução: {id_aula}")
                continue

            dia = al.periodo.dia
            horario = al.periodo.horario
            rec = al.recurso.codigo
            prof = getattr(al, "professor", None)

            # RFt3: recurso não pode repetir no mesmo horario
            krec = (rec, dia, horario)
            if krec in ocupado_recurso:
                viol.append(f"RFt3: Recurso duplo | {rec} em ({dia},{horario})")
            else:
                ocupado_recurso.add(krec)

            # RFt2: professor não pode repetir no mesmo horario
            if prof:
                kprof = (prof, dia, horario)
                if kprof in ocupado_prof:
                    viol.append(f"RFt2: Professor duplo | {prof} em ({dia},{horario})")
                else:
                    ocupado_prof.add(kprof)

            # RFt2: currículo não pode ter duas aulas no mesmo horario
            for cur in getattr(aula, "curriculos", []):
                kcur = (cur, dia, horario)
                if kcur in ocupado_curr:
                    viol.append(f"RFt2: Currículo duplo | {cur} em ({dia},{horario})")
                else:
                    ocupado_curr.add(kcur)

            # RFt1: curso não pode ter duas aulas no mesmo horario
            kcurso = (aula.codigo_curso, dia, horario)
            if kcurso in ocupado_curso:
                viol.append(f"RFt1: Curso duplo | {aula.codigo_curso} em ({dia},{horario})")
            else:
                ocupado_curso.add(kcurso)

            # RFt4: indisponibilidade do curso
            if indisps is not None:
                if (aula.codigo_curso, dia, horario) in indisps:
                    viol.append(f"RFt4: Indisp | {aula.codigo_curso} em ({dia},{horario})")

            # RFt5: aula fixa
            if fixas_por_aula is not None:
                slot_fixo = fixas_por_aula.get(id_aula)
                if slot_fixo is not None:
                    if slot_fixo.dia != dia or slot_fixo.horario != horario:
                        viol.append(
                            f"RFt5: Fixa | {id_aula} deveria ({slot_fixo.dia},{slot_fixo.horario})"
                        )
            if salas_fixas_por_aula is not None:
                sala_fixa = salas_fixas_por_aula.get(id_aula)
                if sala_fixa is not None and rec != sala_fixa:
                    viol.append(f"RFt5: Sala fixa | {id_aula} deveria ser {sala_fixa}, foi {rec}")

            # RFt7: turno HARD (hoje você está usando como hard; ok manter por enquanto)
            turnos = getattr(aula, "turnos_curriculos", [])
            if turnos:
                ok = False
                for t in turnos:
                    intervalo = self.problema.turnos[t]
                    if intervalo.periodo_inicio <= horario <= intervalo.periodo_fim:
                        ok = True
                        break
                if not ok:
                    viol.append(f"RFt7: Turno | {id_aula} horario={horario} fora {turnos}")

        return (len(viol) == 0), viol

    # -------------------- SOFT --------------------

    def avaliar_soft(self, sol) -> Tuple[float, Dict[str, float], Dict[str, float], Dict[str, Any]]:
        """
        Avalia soft via componentes + função objetivo.
        Retorna:
            objetivo_total, custos_ponderados, penalidades_puras, detalhes
        """
        resultados: List[SoftResult] = []

        # 1) estabilidade de sala
        resultados.append(estabilidade_sala(sol, self.aula_por_id))

        # 2) janelas por professor (variante configurada: v1=gaps, v2=isolada, v3=isolada_sem_dia_unico)
        resultados.append(self._fn_janelas(sol, self.aula_por_id, dias=self.problema.dias))

        # 3) estabilidade de horário de uma mesma disciplina
        resultados.append(estabilidade_horario(sol, self.aula_por_id))

        # 4) compactacao do curriculo
        resultados.append(
            compactacao_curriculo(
                sol,
                self.aula_por_id,
                dias=self.problema.dias,
                horarios_por_dia=self.problema.horarios_por_dia,
            )
        )

        # 5) optativas no turno do currículo
        resultados.append(
            optativas_no_turno(
                sol,
                self.problema,
                self.aula_por_id,
                penalidade_por_aula=1.0,
            )
        )

        # 6) sobrecarga de professor (noturno→matutino consecutivo e dupla jornada)
        resultados.append(
            sobrecarga_professor(
                sol,
                self.aula_por_id,
                horarios_por_dia=self.problema.horarios_por_dia,
                dias=self.problema.dias,
                problema=self.problema,
            )
        )

        return combinar_softs(resultados, pesos_soft=self.pesos_soft)

    # -------------------- FULL --------------------

    def avaliar(self, sol) -> ResultadoAvaliacao:
        hard_ok, viol = self.checar_hard(sol)
        objetivo, soft_custos, soft_penalidades, soft_detalhes = self.avaliar_soft(sol)

        stats = {
            "total_aulas": len(self.aulas),
            "alocadas": (
                sol.total_alocadas() if hasattr(sol, "total_alocadas") else len(sol.alocacoes)
            ),
        }

        return ResultadoAvaliacao(
            hard_ok=hard_ok,
            violacoes_hard=viol,
            objetivo=float(objetivo),
            soft_custos=soft_custos,
            soft_penalidades=soft_penalidades,
            soft_detalhes=soft_detalhes,
            stats=stats,
        )
