"""Regras locais de uma alocação, independentes dos índices da solução."""

from timetable.problems.ufes.constraints.hard_preprocess import HardCache


def violacoes_alocacao(problema, aula, periodo, recurso, professor, cache: HardCache):
    """Verifica horizonte, identidades e RFt4--RFt8 usando a instância original."""
    erros = []
    dia, horario = periodo.dia, periodo.horario
    if (
        type(dia) is not int
        or type(horario) is not int
        or not 0 <= dia < problema.dias
        or not 0 <= horario < problema.horarios_por_dia
    ):
        erros.append(f"RF: Período fora do horizonte: {aula.id_aula} ({dia},{horario})")
    curso = problema.cursos.get(aula.codigo_curso)
    if curso is None:
        erros.append(f"RF: Disciplina desconhecida: {aula.codigo_curso}")
        return erros
    if not professor or professor not in curso.professores:
        erros.append(f"RFt2: Professor inelegível: {aula.id_aula} / {professor}")

    cadastro = (
        problema.salas
        if recurso.tipo == "SALA"
        else problema.laboratorios
        if recurso.tipo == "LAB"
        else {}
    )
    original = cadastro.get(recurso.codigo)
    if original is None:
        erros.append(f"RFt3: Recurso desconhecido: {recurso.tipo}/{recurso.codigo}")
    elif recurso.capacidade != original.capacidade:
        erros.append(f"RFt8: Capacidade adulterada: {recurso.codigo}")
    tipo_esperado = {"S": "SALA", "L": "LAB"}.get(curso.tipo)
    if recurso.tipo != tipo_esperado:
        erros.append(f"RFt6: Tipo inválido: {aula.id_aula} / {recurso.tipo}")
    if original is not None and original.capacidade < curso.alunos:
        erros.append(f"RFt8: Capacidade insuficiente: {recurso.codigo}")
    if (curso.codigo, dia, horario) in cache.indisps:
        erros.append(f"RFt4: Indisp | {curso.codigo} em ({dia},{horario})")
    fixa = cache.fixas_por_aula.get(aula.id_aula)
    if fixa is not None and periodo != fixa:
        erros.append(f"RFt5: Fixa | {aula.id_aula} deveria {fixa}")
    sala_fixa = cache.salas_fixas_por_aula.get(aula.id_aula)
    if sala_fixa is not None and recurso.codigo != sala_fixa:
        erros.append(f"RFt5: Sala fixa | {aula.id_aula} deveria ser {sala_fixa}")
    # União dos turnos dos vínculos obrigatórios (decisão de modelagem vigente).
    turnos = {
        t
        for c in problema.curriculos.values()
        if curso.codigo in c.cursos_obrigatorios
        for t in c.turnos
    }
    if turnos and not any(
        t in problema.turnos
        and problema.turnos[t].periodo_inicio <= horario <= problema.turnos[t].periodo_fim
        for t in turnos
    ):
        erros.append(f"RFt7: Turno | {aula.id_aula} fora {sorted(turnos)}")
    return erros
