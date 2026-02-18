"""
metrics.py
===========

Módulo simples de métricas e medição de tempo.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Timer:
    """
    Cronômetro simples para medir tempo de execução.
    """
    tempos: Dict[str, float] = field(default_factory=dict)
    _inicio: Dict[str, float] = field(default_factory=dict)

    def start(self, nome: str) -> None:
        self._inicio[nome] = time.perf_counter()

    def stop(self, nome: str) -> None:
        if nome not in self._inicio:
            return
        duracao = time.perf_counter() - self._inicio[nome]
        self.tempos[nome] = duracao

    def resumo(self) -> None:
        print("\n--- MÉTRICAS DE TEMPO ---")
        for nome, tempo in self.tempos.items():
            print(f"{nome:<30} {tempo:>8.4f} s")

    def as_dict(self) -> Dict[str, float]:
        return dict(self.tempos)
