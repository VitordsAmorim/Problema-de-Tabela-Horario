"""
timetable.problems.ufes.constraints.hard_preprocess
=====================================

Pre-processamento das estruturas usadas pelas verificacoes hard.

Constroi uma unica vez (a partir do Problema) os indices que tornam
hard_checks.violacoes_hard O(1) na maioria das checagens: conjuntos
de slots indisponiveis por entidade, mapas curso->aulas, e tabelas
de aulas fixas.

A estrutura resultante e encapsulada em HardCache, passada adiante
pelo construtivo e pelas vizinhancas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from timetable.problems.ufes.models.problema import Problema
from timetable.problems.ufes.domain.slots import Periodo


@dataclass(frozen=True)
class HardCache:
    """
    Estruturas auxiliares pré-computadas para checagem rápida de restrições HARD.

    Estrutura conceitual do cache HARD (equivalente a uma `struct` em C):

        HardCache {
            indisps              : Set[(str, int, int)]
            fixas_por_aula       : Dict[str, Periodo]
            curriculo_para_turno : Dict[str, str]
        }

    O objetivo deste cache é evitar recomputações repetidas durante o processo
    de verificação de restrições HARD, principalmente em algoritmos construtivos
    ou de busca local, nos quais milhares de tentativas de alocação podem ser
    avaliadas.

    No modelo adotado, o `HardCache` concentra informações derivadas diretamente
    da instância do problema que:
        - não se alteram durante a execução do solver;
        - são consultadas com alta frequência;
        - podem ser representadas em estruturas de acesso O(1).

    Attributes:
        indisps:
            Conjunto de indisponibilidades no nível de curso e periodo.
            Cada elemento possui o formato `(codigo_curso, dia, horario)` e
            indica que aulas daquele curso não podem ser alocadas no periodo
            correspondente.
        fixas_por_aula:
            Mapeamento `{id_aula: Periodo}` contendo as fixações de horário no
            nível de aula expandida (Curso#1, Curso#2, ...).
        curriculo_para_turno:
            Mapeamento `{codigo_curriculo: codigo_turno}` que associa cada
            currículo ao turno ao qual pertence (por exemplo, Matutino,
            Vespertino, Noturno).
    """

    indisps: Set[Tuple[str, int, int]]
    fixas_por_aula: Dict[str, Periodo]
    salas_fixas_por_aula: Dict[str, str]
    curriculo_para_turnos: Dict[str, List[str]]


def construir_cache_hard(problema: Problema) -> HardCache:
    """
    Construir o cache de estruturas auxiliares para checagens HARD.

    Esta função percorre a instância do problema e extrai informações que
    são invariantes ao longo da execução do solver, organizando-as em
    estruturas eficientes para consulta.

    As informações pré-processadas incluem:
        - indisponibilidades por curso e periodo;
        - aulas fixas convertidas para o nível de aula expandida;
        - associação entre currículos e turnos.

    Args:
        problema:
            Instância do problema já parseada a partir do arquivo `.ctt`.

    Returns:
        Instância de `HardCache` contendo todas as estruturas necessárias
        para checagens HARD rápidas durante o processo de alocação.

    Raises:
        ValueError:
            Se uma aula fixa referenciar um curso inexistente ou se a quantidade
            de aulas fixas de um curso exceder o número total de aulas declaradas
            para esse curso (instância inconsistente).

    Notes:
        - Este cache deve ser construído uma única vez e reutilizado ao longo
          de todo o processo de construção ou busca da solução.
        - O uso deste cache reduz significativamente o custo computacional das
          checagens HARD, evitando reconstrução de conjuntos e dicionários
          dentro de laços internos do algoritmo.
    """
    # --------------------------------------------------------------
    # Indisponibilidades: (codigo_curso, dia, horario)
    # --------------------------------------------------------------
    indisps: Set[Tuple[str, int, int]] = set(
        (ind.codigo_curso, ind.dia, ind.horario) for ind in problema.indisponibilidades
    )

    # --------------------------------------------------------------
    # Aulas fixas no nível de aula expandida (Curso#1, Curso#2, ...)
    # --------------------------------------------------------------
    por_curso: Dict[str, List[Tuple[Periodo, str | None]]] = {}
    for af in problema.aulas_fixas:
        por_curso.setdefault(af.codigo_curso, []).append((Periodo(af.dia, af.horario), af.sala))

    fixas_por_aula: Dict[str, Periodo] = {}
    salas_fixas_por_aula: Dict[str, str] = {}
    for cod_curso, entradas in por_curso.items():
        if cod_curso not in problema.cursos:
            raise ValueError(f"AULAS_FIXAS referencia curso inexistente: {cod_curso!r}")

        total = problema.cursos[cod_curso].aulas
        if len(entradas) > total:
            raise ValueError(f"Curso {cod_curso!r} tem {total} aulas, mas {len(entradas)} fixas.")

        for idx, (periodo, sala) in enumerate(entradas, start=1):
            id_aula = f"{cod_curso}#{idx}"
            fixas_por_aula[id_aula] = periodo
            if sala is not None:
                salas_fixas_por_aula[id_aula] = sala

    # --------------------------------------------------------------
    # Currículo -> turno
    # --------------------------------------------------------------
    curriculo_para_turnos = {c.codigo: c.turnos for c in problema.curriculos.values()}

    return HardCache(
        indisps=indisps,
        fixas_por_aula=fixas_por_aula,
        salas_fixas_por_aula=salas_fixas_por_aula,
        curriculo_para_turnos=curriculo_para_turnos,
    )
