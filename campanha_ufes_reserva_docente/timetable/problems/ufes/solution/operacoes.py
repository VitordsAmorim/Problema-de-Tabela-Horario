from __future__ import annotations

from timetable.problems.ufes.models.aula import Aula
from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.domain.recursos import Recurso
from timetable.problems.ufes.solution.solucao import Solucao, Alocacao


def _chaves_ocupacao(aula: Aula, t: int, recurso: Recurso, professor: str):
    """Chaves afetadas pela operação, incluindo cada currículo uma única vez."""
    return [
        ("ocupado_recurso", (t, recurso.codigo)),
        *(("ocupado_professor", (t, nome)) for nome in aula.docentes_ocupados),
        ("ocupado_curso", (t, aula.codigo_curso)),
        *(("ocupado_curriculo", (t, cur)) for cur in dict.fromkeys(aula.curriculos)),
    ]


def pode_alocar(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    periodo: Periodo,
    recurso: Recurso,
    professor: str,
) -> bool:
    """
    Verificar restrições HARD básicas para uma tentativa de alocação.

    Esta função avalia apenas restrições HARD diretamente relacionadas à
    ocupação simultânea de recursos no mesmo periodo de tempo, utilizando
    exclusivamente os índices mantidos pela solução.

    As verificações realizadas neste nível são:
        - O recurso não pode estar ocupado no mesmo periodo;
        - O professor não pode estar ocupado no mesmo periodo;
        - A disciplina não pode estar ocupada no mesmo periodo;
        - Nenhum currículo da aula pode estar ocupado no mesmo periodo.

    Não são verificadas aqui:
        - indisponibilidades;
        - aulas fixas;
        - compatibilidade de tipo ou capacidade;
        - turnos.

    Essas regras são tratadas em níveis superiores (domínio e/ou
    `hard_checks.py`).

    Args:
        sol:
            Solução (possivelmente parcial) contendo os índices de ocupação
            já atualizados.
        problema:
            Instância do problema, utilizada para converter o periodo em um
            índice global.
        aula:
            Aula que se pretende alocar.
        periodo:
            Periodo de tempo candidato à alocação.
        recurso:
            Recurso físico candidato à alocação.
        professor:
            Professor associado à tentativa de alocação.

    Returns:
        True se a tentativa não viola nenhuma das restrições HARD básicas;
        False caso contrário.

    Notes:
        - Esta função assume que as estruturas `sol.ocupado_*` estão
          consistentes.
        - O método é propositalmente simples e rápido, sendo adequado
          para uso em laços internos de algoritmos de busca.
    """
    t = periodo.id_global(problema.horarios_por_dia)

    if professor != aula.professores[0]:
        return False
    return aula.id_aula not in sol.alocacoes and all(
        chave not in getattr(sol, campo)
        for campo, chave in _chaves_ocupacao(aula, t, recurso, professor)
    )


def alocar(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    periodo: Periodo,
    recurso: Recurso,
    professor: str,
) -> None:
    """
    Registrar uma alocação na solução e atualizar os índices de ocupação.

    Esta função insere a alocação da aula na solução e atualiza todas as
    estruturas auxiliares de ocupação utilizadas para checagens HARD.

    Pré-condição:
        - Assume-se que a admissibilidade da alocação já foi verificada
          (por exemplo, via `pode_alocar` ou `violacoes_hard`).

    Args:
        sol:
            Solução a ser atualizada.
        problema:
            Instância do problema, utilizada para converter o periodo em um
            índice global.
        aula:
            Aula a ser alocada.
        periodo:
            Periodo de tempo da alocação.
        recurso:
            Recurso físico utilizado na alocação.
        professor:
            Professor associado à alocação.

    Returns:
        None.

    Notes:
        - Verifica todas as ocupações antes de escrever: conflitos geram
          ValueError sem alterações parciais. As demais regras locais continuam
          sendo responsabilidade da checagem HARD anterior à chamada.
    """
    t = periodo.id_global(problema.horarios_por_dia)

    if professor != aula.professores[0]:
        raise ValueError(f"{aula.id_aula}: titular esperado {aula.professores[0]}, recebido {professor}")
    if aula.id_aula in sol.alocacoes:
        raise ValueError(f"Aula já alocada: {aula.id_aula}; remova antes de realocar.")
    chaves = _chaves_ocupacao(aula, t, recurso, professor)
    for campo, chave in chaves:
        indice = getattr(sol, campo)
        if chave in indice:
            raise ValueError(
                f"Conflito em {campo}{chave}: pertence a {indice[chave]}, "
                f"não pode receber {aula.id_aula}."
            )
    sol.alocacoes[aula.id_aula] = Alocacao(
        periodo=periodo,
        recurso=recurso,
        professor=professor,
    )

    for campo, chave in chaves:
        getattr(sol, campo)[chave] = aula.id_aula


def desalocar(sol: Solucao, problema: Problema, aula: Aula) -> None:
    """
    Remover uma alocação existente da solução e limpar os índices associados.

    Caso a aula não esteja alocada, a função retorna silenciosamente.

    Args:
        sol:
            Solução da qual a alocação será removida.
        problema:
            Instância do problema, utilizada para converter o periodo em um
            índice global.
        aula:
            Aula cuja alocação deve ser removida.

    Returns:
        None.

    Notes:
        - Esta função é essencial para algoritmos com backtracking,
          busca local ou metaheurísticas.
        - Verifica a propriedade de todas as chaves antes de remover qualquer
          dado. Índice ausente ou pertencente a outra aula gera ValueError,
          preservando o estado para diagnóstico.
    """
    al = sol.alocacoes.get(aula.id_aula)
    if al is None:
        return

    t = al.periodo.id_global(problema.horarios_por_dia)

    chaves = _chaves_ocupacao(aula, t, al.recurso, al.professor)
    for campo, chave in chaves:
        dono = getattr(sol, campo).get(chave)
        if dono != aula.id_aula:
            raise ValueError(
                f"Índice inconsistente em {campo}{chave}: esperado {aula.id_aula}, "
                f"encontrado {dono!r}."
            )
    del sol.alocacoes[aula.id_aula]
    for campo, chave in chaves:
        del getattr(sol, campo)[chave]
