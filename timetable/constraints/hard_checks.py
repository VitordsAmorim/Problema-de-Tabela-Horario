from __future__ import annotations

from typing import List, Optional, Tuple

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao
from timetable.domain.slots import Slot
from timetable.domain.recursos import Recurso
from timetable.constraints.hard_preprocess import HardCache


def violacoes_hard(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    slot: Slot,
    recurso: Recurso,
    professor: str,
    cache: HardCache,
    checar_regras_de_dominio: bool = True,
) -> List[str]:
    """
    Retorna violações HARD (lista de strings). Se lista vazia => permitido.

    checar_regras_de_dominio=True:
      revalida tipo/capacidade/turno/fixa/indisp mesmo que você já tenha filtrado no domínio.
      Útil para debug e para garantir consistência.
    """
    erros: List[str] = []
    t = slot.id_global(problema.periodos_por_dia)

    # RFt3: sala/lab não pode conflitar no mesmo slot
    if (t, recurso.codigo) in sol.ocupado_recurso:
        erros.append(f"RFt3 Recurso ocupado: {recurso.codigo} no slot ({slot.dia},{slot.periodo})")

    # RFt2: professor não pode conflitar
    if (t, professor) in sol.ocupado_professor:
        erros.append(f"RFt2 Professor ocupado: {professor} no slot ({slot.dia},{slot.periodo})")

    # RFt2: currículo não pode conflitar
    for cur in aula.curriculos:
        if (t, cur) in sol.ocupado_curriculo:
            erros.append(f"RFt2 Currículo ocupado: {cur} no slot ({slot.dia},{slot.periodo})")

    # RFt1: aulas do mesmo curso não podem ocorrer no mesmo slot
    # (opcional mas fortemente recomendado)
    if hasattr(sol, "ocupado_curso"):
        if (t, aula.codigo_curso) in sol.ocupado_curso:
            erros.append(f"RFt1 Curso conflitando: {aula.codigo_curso} no slot ({slot.dia},{slot.periodo})")

    # ---------------------------
    # Regras que normalmente já vêm do DOMÍNIO
    # ---------------------------
    if checar_regras_de_dominio:
        # RFt4: indisponibilidade
        if (aula.codigo_curso, slot.dia, slot.periodo) in cache.indisps:
            erros.append(f"RFt4 Indisponível: {aula.codigo_curso} em ({slot.dia},{slot.periodo})")

        # RFt5: fixa
        slot_fixo = cache.fixas_por_aula.get(aula.id_aula)
        if slot_fixo is not None and slot != slot_fixo:
            erros.append(f"RFt5 Aula fixa: {aula.id_aula} deve ser {slot_fixo}, tentou {slot}")

        # RFt6: tipo do ambiente
        if aula.tipo == "S" and recurso.tipo != "SALA":
            erros.append(f"RFt6 Tipo inválido: aula {aula.id_aula} é S, recurso é {recurso.tipo}")
        if aula.tipo == "L" and recurso.tipo != "LAB":
            erros.append(f"RFt6 Tipo inválido: aula {aula.id_aula} é L, recurso é {recurso.tipo}")

        # RFt8: capacidade
        if recurso.capacidade < aula.alunos:
            erros.append(
                f"RFt8 Capacidade insuficiente: {recurso.codigo} cap={recurso.capacidade} < alunos={aula.alunos}"
            )

        #TODO Vou remover das hard, e colocar como soft constrains. 


        # # RFt7: obrigatórias no turno do currículo
        # # Se a aula pertence a um currículo com turno X, o slot precisa cair no range daquele turno.
        # for cur in aula.curriculos:
        #     turno_cur = cache.curriculo_para_turno.get(cur)
        #     if turno_cur is None:
        #         continue
        #     turno = problema.turnos.get(turno_cur)
        #     if turno is None:
        #         erros.append(f"RFt7 Currículo {cur} referencia turno inexistente: {turno_cur}")
        #         continue
        #     if not (turno.periodo_inicio <= slot.periodo <= turno.periodo_fim):
        #         erros.append(
        #             f"RFt7 Fora do turno: curr={cur} turno={turno_cur} "
        #             f"exige [{turno.periodo_inicio},{turno.periodo_fim}] "
        #             f"mas slot.periodo={slot.periodo}"
        #         )

    return erros


def pode_alocar(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    slot: Slot,
    recurso: Recurso,
    professor: str,
    cache: HardCache,
    checar_regras_de_dominio: bool = True,
) -> bool:
    return len(
        violacoes_hard(sol, problema, aula, slot, recurso, professor, cache, checar_regras_de_dominio)
    ) == 0
