"""
timetable.problems.ufes.expansion.expandir_aulas
==================================

Expande cada curso (que possui numero de aulas semanais > 1) em Aula
individuais identificadas como Curso#1, Curso#2, etc. A aula passa a
ser a unidade atomica de decisao usada por todo o restante do pipeline
(dominio, construtivo, busca local, avaliador).
"""

from __future__ import annotations
from typing import Dict, List, Set

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema


def expandir_aulas(problema: Problema) -> List[Aula]:
    """
    Expande cada curso do problema em aulas individuais (modelo "curso único", estilo ITC).

    Regra de turno HARD:
      - Um curso deve ser alocado SOMENTE em turnos onde ele é OBRIGATÓRIO.
      - Currículos onde é OPTATIVO não impõem turno.
      - Se não for obrigatório em nenhum currículo: libera qualquer turno (turnos_curriculos = []).
    """

    aulas: List[Aula] = []

    # ------------------------------------------------------------
    # (A) Mapas de currículo x curso (todos / obrig / opt)
    # ------------------------------------------------------------
    curso_para_curriculos: Dict[str, List[str]] = {codigo: [] for codigo in problema.cursos}
    curso_para_curriculos_obrig: Dict[str, List[str]] = {codigo: [] for codigo in problema.cursos}
    curso_para_curriculos_opt: Dict[str, List[str]] = {codigo: [] for codigo in problema.cursos}

    # curso -> turnos permitidos (somente de currículos onde é obrigatório)
    curso_para_turnos_obrig: Dict[str, Set[str]] = {codigo: set() for codigo in problema.cursos}

    for cod_curriculo, curriculo in problema.curriculos.items():
        # todos os currículos em que o curso aparece
        for cod_curso in curriculo.codigos_cursos:
            curso_para_curriculos[cod_curso].append(cod_curriculo)

        # currículos onde o curso é obrigatório
        for cod_curso in curriculo.cursos_obrigatorios:
            curso_para_curriculos_obrig[cod_curso].append(cod_curriculo)

            # turnos permitidos vêm só daqui
            for t in curriculo.turnos:
                if t not in problema.turnos:
                    raise ValueError(
                        f"CURRICULA {cod_curriculo}: turno {t!r} não existe em TURNOS."
                    )
                curso_para_turnos_obrig[cod_curso].add(t)

        # currículos onde o curso é optativo
        for cod_curso in curriculo.cursos_optativos:
            curso_para_curriculos_opt[cod_curso].append(cod_curriculo)

    # ------------------------------------------------------------
    # (B) Aulas fixas no nível id_aula (Curso#1, Curso#2, ...)
    #     Regra: ordem de leitura das fixas por curso
    # ------------------------------------------------------------
    por_curso_fixas: Dict[str, int] = {}  # contador por curso
    aulas_fixas_set: Set[str] = set()
    salas_fixas = {}

    for af in problema.aulas_fixas:
        cod = af.codigo_curso
        por_curso_fixas[cod] = por_curso_fixas.get(cod, 0) + 1
        idx = por_curso_fixas[cod]
        aulas_fixas_set.add(f"{cod}#{idx}")
        salas_fixas[f"{cod}#{idx}"] = af.sala

    # ------------------------------------------------------------
    # (C) Expansão por curso
    # ------------------------------------------------------------
    for cod_curso, curso in problema.cursos.items():
        turnos_permitidos = sorted(curso_para_turnos_obrig.get(cod_curso, set()))

        # Opção A: se não é obrigatório em nenhum currículo => qualquer turno
        if not turnos_permitidos:
            periodo_inicio = 0
            periodo_fim = problema.horarios_por_dia - 1
            turnos_curriculos: List[str] = []
        else:
            # min/max para debug/heurística (a regra hard real é turnos_curriculos)
            inis: List[int] = []
            fins: List[int] = []
            for t in turnos_permitidos:
                obj = problema.turnos[t]
                inis.append(obj.periodo_inicio)
                fins.append(obj.periodo_fim)

            periodo_inicio = min(inis)
            periodo_fim = max(fins)
            turnos_curriculos = turnos_permitidos

        currs_all = curso_para_curriculos.get(cod_curso, [])
        currs_obrig = curso_para_curriculos_obrig.get(cod_curso, [])
        currs_opt = curso_para_curriculos_opt.get(cod_curso, [])

        for i in range(1, curso.aulas + 1):
            id_aula = f"{cod_curso}#{i}"

            aula = Aula(
                id_aula=id_aula,
                codigo_curso=cod_curso,
                indice=i,
                professores=curso.professores,
                tipo=curso.tipo,
                alunos=curso.alunos,
                curriculos=currs_all,
                # turno HARD
                periodo_inicio=periodo_inicio,
                periodo_fim=periodo_fim,
                turnos_curriculos=turnos_curriculos,
                # obrigatória/optativa por currículo (debug/heurística/relatórios)
                curriculos_obrigatorios=currs_obrig,
                curriculos_optativos=currs_opt,
                # fixa?
                eh_fixa=(id_aula in aulas_fixas_set),
                sala_fixa=salas_fixas.get(id_aula),
            )

            aulas.append(aula)

    return aulas
