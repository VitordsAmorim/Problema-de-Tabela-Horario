"""Fixações docentes relativas à solução inicial da busca."""


def vincular_professores_fixos(sol, aulas):
    """Fixa o docente inicial sem sobrescrever uma referência já estabelecida.

    Uma fixa ausente só tem referência inequívoca se houver um único docente
    elegível. Nos demais casos, é necessário completar a construção primeiro.
    """
    referencias = dict(sol.professores_fixos)
    for aula in aulas:
        if not aula.eh_fixa:
            continue
        al = sol.alocacoes.get(aula.id_aula)
        professor = referencias.get(aula.id_aula)
        if professor is None:
            if al is not None:
                professor = al.professor
            elif len(aula.professores) == 1:
                professor = aula.professores[0]
            else:
                raise ValueError(
                    f"Fixa {aula.id_aula} sem docente inicial: complete a construção."
                )
        if professor not in aula.professores or (al and al.professor != professor):
            raise ValueError(f"Professor fixo divergente: {aula.id_aula}")
        referencias[aula.id_aula] = professor
    sol.professores_fixos = referencias


def violacoes_professor_fixo(sol, id_aula, professor):
    """Relata troca de docente em aula cuja referência já foi fixada."""
    esperado = sol.professores_fixos.get(id_aula)
    if esperado is not None and professor != esperado:
        return [f"RFt5: Professor fixo | {id_aula} deveria ser {esperado}"]
    return []
