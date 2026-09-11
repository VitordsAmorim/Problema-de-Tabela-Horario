from __future__ import annotations

from timetable.models.aula import Aula
from timetable.models.problema import Problema
from timetable.domain.slots import Periodo
from timetable.domain.recursos import Recurso
from timetable.solution.solucao import Solucao, Alocacao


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

    # 1) conflito de recurso
    if (t, recurso.codigo) in sol.ocupado_recurso:
        return False

    # 2) conflito de professor
    if (t, professor) in sol.ocupado_professor:
        return False

    # 3) conflito de currículos
    for cur in aula.curriculos:
        if (t, cur) in sol.ocupado_curriculo:
            return False

    return True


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
        - A função não realiza nenhuma verificação de consistência.
        - A atualização é feita de forma incremental, assumindo que a
          solução está em um estado válido antes da chamada.
    """
    t = periodo.id_global(problema.horarios_por_dia)

    if aula.id_aula in sol.alocacoes:
        raise ValueError(f"Aula já alocada: {aula.id_aula}; remova antes de realocar.")
    sol.alocacoes[aula.id_aula] = Alocacao(
        periodo=periodo,
        recurso=recurso,
        professor=professor,
    )

    sol.ocupado_recurso[(t, recurso.codigo)] = aula.id_aula
    sol.ocupado_professor[(t, professor)] = aula.id_aula
    if hasattr(sol, "ocupado_curso"):
        sol.ocupado_curso[(t, aula.codigo_curso)] = aula.id_aula

    for cur in aula.curriculos:
        sol.ocupado_curriculo[(t, cur)] = aula.id_aula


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
        - A limpeza dos índices é feita de forma segura, utilizando
          `pop(..., None)` para evitar exceções.
    """
    al = sol.alocacoes.pop(aula.id_aula, None)
    if al is None:
        return

    t = al.periodo.id_global(problema.horarios_por_dia)

    sol.ocupado_recurso.pop((t, al.recurso.codigo), None)
    sol.ocupado_professor.pop((t, al.professor), None)
    if hasattr(sol, "ocupado_curso"):
        sol.ocupado_curso.pop((t, aula.codigo_curso), None)

    for cur in aula.curriculos:
        sol.ocupado_curriculo.pop((t, cur), None)
