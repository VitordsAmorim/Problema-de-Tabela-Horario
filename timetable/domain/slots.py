"""
timetable.domain.slots
======================

Definicao da unidade temporal Slot (par dia x periodo) e geracao do
conjunto completo de slots de uma instancia.

Slots sao imutaveis e hashable - usados como chave em virtualmente todos
os indices de conflito (cache hard, vizinhancas, exportacoes).
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator, Tuple

from timetable.parsing.parser_ctt import Problema


@dataclass(frozen=True, order=True)
class Slot:
    """
    Representar um slot de tempo do problema de tabela-horário.

    Estrutura conceitual da entidade Slot (equivalente a uma `struct` em C):

        Slot {
            dia     : int
            periodo : int
        }

    Um slot corresponde a uma combinação específica de (dia, período),
    representando um intervalo de tempo no qual uma aula pode ser
    potencialmente alocada.

    No modelo adotado, o slot define exclusivamente o aspecto temporal
    da alocação, sendo combinado com uma aula e um recurso para formar
    uma decisão completa de horário.

    Attributes:
        dia:
            Índice do dia no horizonte de planejamento. Os dias são
            indexados de forma sequencial, variando de 0 até (dias - 1),
            conforme definido na instância do problema.
        periodo:
            Índice do período dentro de um dia. Os períodos são
            indexados de forma sequencial, variando de 0 até
            (periodos_por_dia - 1), conforme definido na instância
            do problema.
    """

    dia: int
    periodo: int

    def id_global(self, periodos_por_dia: int) -> int:
        """
        Converter o slot (dia, período) em um índice global linear.

        Essa representação permite tratar o slot como um único inteiro,
        o que pode ser útil em estruturas auxiliares, pré-processamento
        ou vetorização de restrições.

        Args:
            periodos_por_dia:
                Número total de períodos existentes em cada dia.

        Returns:
            Índice global inteiro correspondente ao slot, calculado como:

                id = dia * periodos_por_dia + periodo
        """
        return self.dia * periodos_por_dia + self.periodo

    @staticmethod
    def de_id_global(t: int, periodos_por_dia: int) -> "Slot":
        """
        Converter um índice global linear em um slot (dia, período).

        Este método é o inverso lógico de `id_global`, permitindo
        recuperar a representação bidimensional do tempo a partir
        de um índice inteiro.

        Args:
            t:
                Índice global do slot.
            periodos_por_dia:
                Número total de períodos existentes em cada dia.

        Returns:
            Instância de `Slot` correspondente ao índice global informado.
        """
        dia = t // periodos_por_dia
        periodo = t % periodos_por_dia
        return Slot(dia, periodo)


def gerar_slots(problema: Problema) -> Iterator[Slot]:
    """
    Gerar todos os slots de tempo possíveis do problema.

    A função percorre todo o horizonte temporal definido na instância,
    produzindo todas as combinações válidas de (dia, período).

    Os slots gerados representam o conjunto completo de posições
    temporais nas quais aulas podem ser alocadas, antes da aplicação
    de quaisquer restrições adicionais.

    Args:
        problema:
            Instância do problema contendo as definições de quantidade
            de dias e períodos por dia.

    Retorno:
        Instâncias de `Slot`, uma para cada combinação válida de
        (dia, período).
    """
    for d in range(problema.dias):
        for p in range(problema.periodos_por_dia):
            yield Slot(d, p)


def chave_slot(slot: Slot) -> Tuple[int, int]:
    """
    Obter uma representação simples do slot como tupla.

    Esta função auxiliar retorna o par `(dia, período)` associado
    ao slot, sendo útil como chave em dicionários ou conjuntos
    quando não é necessário utilizar diretamente o objeto `Slot`.

    Args:
        slot:
            Instância de `Slot`.

    Retorno:
        Tupla `(dia, período)` correspondente ao slot.
    """
    return (slot.dia, slot.periodo)