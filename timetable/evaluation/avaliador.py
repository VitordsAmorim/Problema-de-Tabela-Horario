from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from timetable.constraints.hard_preprocess import HardCache
from timetable.parsing.parser_ctt import Problema
from timetable.models.aula import Aula


@dataclass(frozen=True)
class ResultadoAvaliacao:
    hard_ok: bool
    violacoes_hard: List[str]
    soft_total: float
    soft_breakdown: Dict[str, float]
    stats: Dict[str, Any]


class Avaliador:
    def __init__(
        self,
        problema: Problema,
        aulas: List[Aula],
        cache_hard: Optional[HardCache] = None,
        pesos_soft: Optional[Dict[str, float]] = None,
    ) -> None:
        self.problema = problema
        self.aulas = aulas
        self.aula_por_id: Dict[str, Aula] = {a.id_aula: a for a in aulas}
        self.cache = cache_hard
        self.pesos = pesos_soft or {}

    # -------------------- HARD --------------------

    def checar_hard(self, sol) -> Tuple[bool, List[str]]:
        viol: List[str] = []

        # recurso/professor não podem repetir no mesmo (dia,periodo)
        ocupado_recurso: set[Tuple[str, int, int]] = set()
        ocupado_prof: set[Tuple[str, int, int]] = set()

        indisps = self.cache.indisps if self.cache else None
        fixas_por_aula = self.cache.fixas_por_aula if self.cache else None

        for id_aula, al in sol.alocacoes.items():
            if al is None:
                continue

            aula = self.aula_por_id.get(id_aula)
            if aula is None:
                viol.append(f"RF: Aula desconhecida no solucao: {id_aula}")
                continue

            dia = al.slot.dia
            periodo = al.slot.periodo
            rec = al.recurso.codigo

            # recurso
            krec = (rec, dia, periodo)
            if krec in ocupado_recurso:
                viol.append(f"RF: Recurso duplo | {rec} em ({dia},{periodo})")
            else:
                ocupado_recurso.add(krec)

            # professor
            prof = getattr(al, "professor", None)
            if prof:
                kprof = (prof, dia, periodo)
                if kprof in ocupado_prof:
                    viol.append(f"RF: Professor duplo | {prof} em ({dia},{periodo})")
                else:
                    ocupado_prof.add(kprof)

            # indisponibilidade curso
            if indisps is not None:
                if (aula.codigo_curso, dia, periodo) in indisps:
                    viol.append(f"RF: Indisp | {aula.codigo_curso} em ({dia},{periodo})")

            # aula fixa
            if fixas_por_aula is not None and id_aula in fixas_por_aula:
                slot_fixo = fixas_por_aula[id_aula]
                if slot_fixo.dia != dia or slot_fixo.periodo != periodo:
                    viol.append(
                        f"RF: Fixa | {id_aula} deveria ({slot_fixo.dia},{slot_fixo.periodo})"
                    )

            # turno hard (se aula.turnos_curriculos não vazio)
            turnos = getattr(aula, "turnos_curriculos", [])
            if turnos:
                ok = False
                for t in turnos:
                    intervalo = self.problema.turnos[t]
                    if intervalo.periodo_inicio <= periodo <= intervalo.periodo_fim:
                        ok = True
                        break
                if not ok:
                    viol.append(f"RF: Turno | {id_aula} periodo={periodo} fora {turnos}")

        return (len(viol) == 0), viol

    # -------------------- SOFT (vai abaixo) --------------------

    def custo_soft(self, sol) -> Tuple[float, Dict[str, float]]:
        # placeholder: vamos implementar já a primeira soft abaixo
        return 0.0, {}

    # -------------------- FULL --------------------

    def avaliar(self, sol) -> ResultadoAvaliacao:
        hard_ok, viol = self.checar_hard(sol)
        soft_total, breakdown = self.custo_soft(sol)

        stats = {
            "total_aulas": len(self.aulas),
            "alocadas": sol.total_alocadas() if hasattr(sol, "total_alocadas") else len(sol.alocacoes),
        }

        return ResultadoAvaliacao(
            hard_ok=hard_ok,
            violacoes_hard=viol,
            soft_total=soft_total,
            soft_breakdown=breakdown,
            stats=stats,
        )
