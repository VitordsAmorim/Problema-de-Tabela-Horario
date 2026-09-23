"""
timetable.problems.ufes.models.aula
=====================

Entidade Aula: ocorrencia atomica de um curso identificada por id_aula
(ex.: TecCos#1, TecCos#2).

Fica em models/ porque e uma estrutura de dados pura - sem logica de
solucao, dominio ou avaliacao. E consumida por praticamente todos os
modulos do pacote.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Aula:
    """
    Estrutura conceitual da entidade Aula:

        Aula {
            id_aula       : str
            codigo_curso  : str
            indice        : int
            professores   : List[str]
            tipo           str
            alunos        : int
            curriculos    : List[str]

            # turno HARD:
            # - se turnos_curriculos == [], não há restrição de turno
            # - caso contrário, a aula só pode ser alocada em períodos pertencentes a pelo menos um dos turnos listados
        }


    Entidade de domínio que representa uma aula individual do problema
    de tabela-horário.

    Uma aula corresponde a uma ocorrência específica de ensino que deve ser alocada exatamente uma vez em um par (periodo, recurso).

    No modelo adotado, a aula é a unidade atômica de decisão do problema, sendo derivada da expansão de um curso que possui múltiplas aulas.

    A nomenclatura e a granularidade seguem a convenção do problema ITC,
    no qual cada curso pode gerar diversas aulas independentes
    (lecture/event).

    Examples:
        Exemplos de identificadores válidos de aula::

            TecCos#1
            TecCos#2
            Prog#1
            Calc#3
    """

    id_aula: str
    """
    Identificador único da aula.

    É composto pelo código do curso seguido de um índice sequencial,
    separado pelo caractere '#'. Esse identificador é utilizado como chave principal em estruturas como domínios, alocações e caches.
    """

    codigo_curso: str  # TecCos
    """
    Código do curso ao qual a aula pertence.

    Esse atributo permite rastrear a origem da aula e associá-la a
    restrições e parâmetros definidos no nível do curso.
    """

    indice: int  # 1, 2, 3, ...
    """
    Índice sequencial da aula dentro do curso.

    Indica qual ocorrência da disciplina esta aula representa
    (1ª aula, 2ª aula, etc.).

    Esse atributo permite rastrear a origem da aula e associá-la a
    restrições e parâmetros definidos no nível do curso.
    """

    professores: List[str]
    """
    Lista de professores associados à aula.

    Em geral, contém apenas um professor, mas é mantida como lista para
    permitir extensões futuras ou instâncias com múltiplos docentes.
    """

    tipo: str  # 'S' (sala) ou 'L' (laboratório)

    alunos: int
    """
    Número de alunos matriculados na aula.

    Esse valor é utilizado principalmente para verificar compatibilidade com a capacidade dos recursos disponíveis.
    """

    curriculos: List[str]  # currículos aos quais a aula pertence
    """
    Lista de currículos aos quais a aula pertence.

    Esse atributo é relevante para restrições relacionadas a conflitos
    de currículo e para a geração de grades específicas por currículo.
    """

    # turno HARD (inclusive)
    periodo_inicio: int
    periodo_fim: int
    turnos_curriculos: List[str]

    # relação obrigatória/optativa (para debug/relatórios/heurísticas)
    curriculos_obrigatorios: List[str]
    curriculos_optativos: List[str]

    eh_fixa: bool
    sala_fixa: str | None = None
