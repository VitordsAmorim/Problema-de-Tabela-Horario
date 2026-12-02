"""Variante inativa do MRV UD2 com chaves independentes para prioridade e inserção.

Esta variante acompanha o MRV por número de posições do decodificador vigente. O
decodificador histórico por folga de períodos está na revisão Git de sua coleta.
"""

from timetable.problems.itc2007.cb_ctt import Instancia

from .itc2007 import DecodificadorITC


class DecodificadorITCDuasChaves(DecodificadorITC):
    versao = 'itc_duas_chaves_mrv_posicoes_rcl_v2'

    def __init__(self, instancia: Instancia, *, rcl_tamanho: int = 3):
        super().__init__(instancia, rcl_tamanho=rcl_tamanho)
        self._inicio_chaves_rcl = len(self.aulas)
        self.tamanho = 2 * len(self.aulas)
