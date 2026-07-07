"""
timetable.constraints.hard_checks
=================================

Verificacao das restricoes obrigatorias (hard) do problema de tabela-horario.

Para uma solucao (parcial ou completa) e uma alocacao candidata, expoe a
funcao violacoes_hard, que devolve a lista de RFt (RFt1..RFt8) violadas.
E consumida tanto pelo construtivo (durante a fase de insercao) quanto
pelas vizinhancas da busca local.

Restricoes cobertas:
    RFt1: aulas do mesmo curso no mesmo periodo
    RFt2: professor com duas aulas simultaneas
    RFt2 (curriculo): conflitos de horario entre disciplinas de um curriculo
    RFt3: recurso usado por mais de uma aula no mesmo periodo
    RFt4: indisponibilidades (curso/recurso/professor)
    RFt5: aulas fixas
    RFt6: compatibilidade tipo de aula x tipo de recurso
    RFt8: capacidade do recurso vs numero de alunos
"""

from __future__ import annotations

from typing import List

from timetable.models.aula import Aula
from timetable.parsing.parser_ctt import Problema
from timetable.solution.solucao import Solucao
from timetable.domain.slots import Periodo
from timetable.domain.recursos import Recurso
from timetable.constraints.hard_preprocess import HardCache


def violacoes_hard(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    periodo: Periodo,
    recurso: Recurso,
    professor: str,
    cache: HardCache,
    checar_regras_de_dominio: bool = True,
) -> List[str]:
    """
    Verificar violações de restrições HARD para uma tentativa de alocação.

    Uma restrição HARD é uma regra que não pode ser violada em uma solução
    considerada viável. Este método avalia se a tentativa de alocar uma aula
    em um par (periodo, recurso), com um professor associado, entra em conflito
    com a solução parcial atual ou com regras locais do problema.

    O retorno é uma lista de mensagens descrevendo as violações encontradas.
    Se a lista estiver vazia, a tentativa é admissível sob as regras avaliadas.

    Regras típicas avaliadas:
        - Conflito de recurso no mesmo periodo (uma sala/lab não pode ter duas aulas).
        - Conflito de professor no mesmo periodo.
        - Conflito de currículo no mesmo periodo.
        - Conflito de curso no mesmo periodo (quando a estrutura `sol.ocupado_curso`
          estiver disponível).
        - (Opcional) Revalidação de regras locais que usualmente já foram aplicadas
          na construção do domínio, como indisponibilidade, aula fixa, tipo e capacidade.

    Args:
        sol:
            Solução (possivelmente parcial) com as estruturas de ocupação já atualizadas
            para as alocações existentes.
        problema:
            Instância do problema, usada principalmente para obter parâmetros do horizonte
            temporal (por exemplo, `horarios_por_dia`) e, eventualmente, outros metadados.
        aula:
            Aula que se pretende alocar.
        periodo:
            Periodo de tempo candidato à alocação.
        recurso:
            Recurso físico candidato à alocação (sala/laboratório).
        professor:
            Identificador do professor associado à tentativa de alocação.
        cache:
            Estruturas pré-processadas para checagens rápidas (indisponibilidades,
            aulas fixas, turnos por currículo, etc.).
        checar_regras_de_dominio:
            Se True, revalida regras locais que normalmente já foram tratadas durante
            a construção do domínio. Esse modo é útil para depuração e para garantir
            consistência entre domínio e checagens HARD.

    Returns:
        Lista de strings com as violações HARD encontradas. Lista vazia indica que
        a tentativa de alocação é admissível.

    Notes:
        - As checagens de conflito utilizam um índice global `t`, obtido a partir do periodo,
          para indexar estruturas de ocupação (por exemplo, `sol.ocupado_recurso`).
        - A função não altera o estado de `sol`; apenas consulta estruturas já existentes.
        - A regra de turno (RFt7) encontra-se comentada no código e, no estado atual,
          não participa das restrições HARD.
    """
    erros: List[str] = []
    t = periodo.id_global(problema.horarios_por_dia)

    # RFt3: o recurso não pode ter duas aulas no mesmo periodo
    if (t, recurso.codigo) in sol.ocupado_recurso:
        erros.append(
            f"RFt3 Recurso ocupado: {recurso.codigo} no periodo ({periodo.dia},{periodo.horario})"
        )

    # RFt2: o professor não pode ter duas aulas no mesmo periodo
    if (t, professor) in sol.ocupado_professor:
        erros.append(
            f"RFt2 Professor ocupado: {professor} no periodo ({periodo.dia},{periodo.horario})"
        )

    # RFt2: um currículo não pode ter duas aulas no mesmo periodo
    for cur in aula.curriculos:
        if (t, cur) in sol.ocupado_curriculo:
            erros.append(
                f"RFt2 Currículo ocupado: {cur} no periodo ({periodo.dia},{periodo.horario})"
            )

    # RFt1: aulas do mesmo curso não podem ocorrer no mesmo periodo
    if hasattr(sol, "ocupado_curso"):
        if (t, aula.codigo_curso) in sol.ocupado_curso:
            erros.append(
                f"RFt1 Curso conflitando: {aula.codigo_curso} no periodo ({periodo.dia},{periodo.horario})"
            )

    # ------------------------------------------------------------------
    # Regras que normalmente já são tratadas pelo DOMÍNIO (revalidação opcional)
    # ------------------------------------------------------------------
    if checar_regras_de_dominio:
        # RFt4: indisponibilidade do curso no periodo
        if (aula.codigo_curso, periodo.dia, periodo.horario) in cache.indisps:
            erros.append(
                f"RFt4 Indisponível: {aula.codigo_curso} em ({periodo.dia},{periodo.horario})"
            )

        # RFt5: aula fixa deve respeitar o periodo definido
        slot_fixo = cache.fixas_por_aula.get(aula.id_aula)
        if slot_fixo is not None and periodo != slot_fixo:
            erros.append(f"RFt5 Aula fixa: {aula.id_aula} deve ser {slot_fixo}, tentou {periodo}")

        # RFt6: tipo do recurso deve ser compatível com o tipo da aula
        if aula.tipo == "S" and recurso.tipo != "SALA":
            erros.append(f"RFt6 Tipo inválido: aula {aula.id_aula} é S, recurso é {recurso.tipo}")
        if aula.tipo == "L" and recurso.tipo != "LAB":
            erros.append(f"RFt6 Tipo inválido: aula {aula.id_aula} é L, recurso é {recurso.tipo}")

        # RFt8: capacidade do recurso deve suportar a quantidade de alunos
        if recurso.capacidade < aula.alunos:
            erros.append(
                f"RFt8 Capacidade insuficiente: {recurso.codigo} "
                f"cap={recurso.capacidade} < alunos={aula.alunos}"
            )

        # RFt7 (turno por currículo) está planejada para virar soft constraint e, portanto, encontra-se desativada.

    return erros


def pode_alocar(
    sol: Solucao,
    problema: Problema,
    aula: Aula,
    periodo: Periodo,
    recurso: Recurso,
    professor: str,
    cache: HardCache,
    checar_regras_de_dominio: bool = True,
) -> bool:
    """
    Verificar se uma tentativa de alocação é admissível sob restrições HARD.

    Esta função é um atalho para `violacoes_hard`, retornando True quando não há
    violações e False caso contrário.

    Args:
        sol:
            Solução (possivelmente parcial) com estruturas de ocupação atualizadas.
        problema:
            Instância do problema, incluindo parâmetros do horizonte temporal.
        aula:
            Aula que se pretende alocar.
        periodo:
            Periodo candidato.
        recurso:
            Recurso candidato.
        professor:
            Professor associado à tentativa.
        cache:
            Cache pré-processado para checagens rápidas.
        checar_regras_de_dominio:
            Se True, revalida regras locais normalmente garantidas pelo domínio.

    Returns:
        True se não houver violações HARD; False caso contrário.
    """
    return (
        len(
            violacoes_hard(
                sol, problema, aula, periodo, recurso, professor, cache, checar_regras_de_dominio
            )
        )
        == 0
    )
