"""
timetable.problems.ufes.evaluation.avaliador
==============================

Orquestrador da funcao objetivo (soft constraints).

Recebe uma solucao e devolve a soma ponderada das penalidades soft, junto
com o detalhamento por componente (SoftResult). Cada componente mora em
um modulo proprio neste pacote (compactacao_curriculo, janelas_*,
estabilidade_*, optativas_turno, sobrecarga_professor, ...), que o
avaliador combina via combinar_softs.

A única variante de janelas exposta em produção é periodos_vagos. As anteriores
permanecem arquivadas e não participam das execuções correntes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from timetable.problems.ufes.constraints.hard_preprocess import HardCache, construir_cache_hard
from timetable.problems.ufes.constraints.alocacao import violacoes_alocacao
from timetable.problems.ufes.solution.fixacoes import violacoes_professor_fixo
from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema

from timetable.problems.ufes.evaluation.components import SoftResult
from timetable.problems.ufes.evaluation.estabilidade_sala import estabilidade_sala
from timetable.problems.ufes.evaluation.f_objetivo import combinar_softs

from timetable.problems.ufes.evaluation.periodos_vagos_professor import periodos_vagos_professor
from timetable.problems.ufes.evaluation.estabilidade_horario import estabilidade_horario

# As versões numeradas permanecem em legacy/evaluation_janelas/.
_VARIANTES_JANELAS = {
    "periodos_vagos": periodos_vagos_professor,
}

from timetable.problems.ufes.evaluation.compactacao_curriculo import compactacao_curriculo

from timetable.problems.ufes.evaluation.optativas_turno import optativas_no_turno
from timetable.problems.ufes.evaluation.sobrecarga_professor import sobrecarga_professor


@dataclass(frozen=True)
class ResultadoAvaliacao:
    # HARD
    """Separa factibilidade, FO ponderada, penalidades brutas e detalhes da grade avaliada."""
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
    """Confere a grade UFES e reúne as seis penalidades com os pesos institucionais explícitos."""
    def __init__(
        self,
        problema: Problema,
        aulas: List[Aula],
        cache_hard: Optional[HardCache] = None,
        pesos_soft: Optional[Dict[str, float]] = None,
        variante_janelas: str = "periodos_vagos",
    ) -> None:
        """Vincula instância, aulas, índices hard e pesos validados à avaliação canônica."""
        if variante_janelas not in _VARIANTES_JANELAS:
            raise ValueError(
                f"Variante de janelas_professor desconhecida: '{variante_janelas}'. "
                f"Use uma de: {sorted(_VARIANTES_JANELAS)}."
            )
        self.problema = problema
        self.aulas = aulas
        self.aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}
        self.cache = cache_hard if cache_hard is not None else construir_cache_hard(problema)
        from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos, validar_pesos
        self.pesos_soft = validar_pesos(
            carregar_perfil_pesos()["pesos_soft"] if pesos_soft is None else pesos_soft
        )
        self.variante_janelas = variante_janelas
        self._fn_janelas = _VARIANTES_JANELAS[variante_janelas]

    # -------------------- HARD --------------------

    def checar_hard(self, sol) -> Tuple[bool, List[str]]:
        """Reconfere alocações e conflitos a partir da grade, sem confiar nos índices
        incrementais.
        """
        viol: List[str] = []

        # conflitos no mesmo (dia,horario)
        ocupado_recurso: set[Tuple[str, int, int]] = set()
        ocupado_prof: set[Tuple[str, int, int]] = set()
        ocupado_curr: set[Tuple[str, int, int]] = set()
        ocupado_curso: set[Tuple[str, int, int]] = set()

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
            viol.extend(violacoes_professor_fixo(sol, id_aula, prof))

            viol.extend(
                violacoes_alocacao(self.problema, aula, al.periodo, al.recurso, prof, self.cache)
            )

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

        # 2) janelas por professor: isolamento, com isenção de dia com aula única.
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

    def avaliar_componentes(self, sol):
        """Resultado somente suave, sem afirmar factibilidade da solução."""
        from types import SimpleNamespace
        objetivo, custos, penalidades, detalhes = self.avaliar_soft(sol)
        return SimpleNamespace(objetivo=objetivo, soft_custos=custos,
                               soft_penalidades=penalidades, soft_detalhes=detalhes)

    def avaliar(self, sol) -> ResultadoAvaliacao:
        """Reúne a validação hard e as seis parcelas soft sem modificar a solução."""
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
