from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

from timetable.problems.ufes.domain.slots import Periodo
from timetable.problems.ufes.domain.recursos import Recurso


@dataclass(frozen=True)
class Alocacao:
    """
    Representar uma decisão completa de alocação para uma aula.

    Estrutura conceitual (equivalente a uma `struct` em C):

        Alocacao {
            periodo      : Periodo
            recurso   : Recurso
            professor : str
        }

    Uma alocação associa uma aula (identificada externamente por `id_aula`) a:
        - um periodo de tempo (dia, período);
        - um recurso físico (sala ou laboratório);
        - um professor escolhido dentre os professores aptos da aula.

    No modelo adotado, `Alocacao` representa o conteúdo principal armazenado
    no estado da solução.

    Attributes:
        periodo:
            Periodo de tempo no qual a aula foi alocada.
        recurso:
            Recurso físico utilizado na alocação.
        professor:
            Professor associado à alocação.
    """

    periodo: Periodo  # período (dia, horário) da alocação; antes: slot
    recurso: Recurso
    professor: str


@dataclass
class Solucao:
    """
    Representar uma solução (parcial ou completa) do problema de tabela-horário.

    Estrutura conceitual (equivalente a uma `struct` em C):

        Solucao {
            alocacoes         : Dict[str, Alocacao]
            ocupado_recurso   : Dict[(int, str), str]
            ocupado_professor : Dict[(int, str), str]
            ocupado_curriculo : Dict[(int, str), str]
            ocupado_curso     : Dict[(int, str), str]
        }

    A solução é representada por:
        1) Um mapeamento principal `alocacoes`, que associa cada `id_aula` à sua
           `Alocacao` (periodo, recurso, professor).
        2) Índices auxiliares `ocupado_*`, que permitem checar restrições HARD
           de forma eficiente, em tempo O(1), durante tentativas incrementais
           de alocação.

    No modelo adotado, esses índices são atualizados por operações incrementais
    (por exemplo, em `operacoes.py`) e são consultados por checagens HARD
    (por exemplo, em `hard_checks.py`).

    Attributes:
        alocacoes:
            Mapeamento principal `{id_aula: Alocacao}`.
        ocupado_recurso:
            Índice de ocupação de recurso no nível de periodo global:
            `(t, codigo_recurso) -> id_aula`.
        ocupado_professor:
            Índice de ocupação de professor no nível de periodo global:
            `(t, professor) -> id_aula`.
        ocupado_curriculo:
            Índice de ocupação de currículo no nível de periodo global:
            `(t, codigo_curriculo) -> id_aula`.
        ocupado_curso:
            Índice de ocupação de curso no nível de periodo global:
            `(t, codigo_curso) -> id_aula`.

    Notes:
        - O índice `t` é um identificador global do periodo, tipicamente calculado
          como `t = dia * horarios_por_dia + horario`.
        - A consistência entre `alocacoes` e os índices `ocupado_*` é uma
          invariável lógica do sistema e deve ser preservada pelas funções
          que modificam a solução (alocar/desalocar).
    """

    alocacoes: Dict[str, Alocacao] = field(default_factory=dict)

    ocupado_recurso: Dict[Tuple[int, str], str] = field(default_factory=dict)
    ocupado_professor: Dict[Tuple[int, str], str] = field(default_factory=dict)
    ocupado_curriculo: Dict[Tuple[int, str], str] = field(default_factory=dict)
    ocupado_curso: Dict[Tuple[int, str], str] = field(default_factory=dict)
    # Referência docente da solução inicial, preservada mesmo após remoções.
    professores_fixos: Dict[str, str] = field(default_factory=dict)

    def esta_alocada(self, id_aula: str) -> bool:
        """
        Verificar se uma aula já está alocada na solução.

        Args:
            id_aula:
                Identificador da aula.

        Returns:
            True se `id_aula` estiver presente em `alocacoes`; False caso contrário.
        """
        return id_aula in self.alocacoes

    def obter(self, id_aula: str) -> Optional[Alocacao]:
        """
        Obter a alocação associada a uma aula.

        Args:
            id_aula:
                Identificador da aula.

        Returns:
            Instância de `Alocacao` se a aula estiver alocada; caso contrário, None.
        """
        return self.alocacoes.get(id_aula)

    def total_alocadas(self) -> int:
        """
        Retornar a quantidade de aulas atualmente alocadas na solução.

        Returns:
            Número de entradas em `alocacoes`.
        """
        return len(self.alocacoes)
