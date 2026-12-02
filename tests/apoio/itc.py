"""Entrada sintética e comparação com o validador oficial ITC-2007."""
import re
import subprocess
from types import SimpleNamespace

from tests.apoio.caminhos import RAIZ

DADOS = RAIZ / "data/instances/itc2007/cb_ctt"


TOY = """Name: teste
Courses: 3
Rooms: 2
Days: 2
Periods_per_day: 3
Curricula: 2
Constraints: 1
COURSES:
A t1 2 2 30
B t1 1 1 10
C t2 1 1 10
ROOMS:
R1 20
R2 40
CURRICULA:
K1 2 A B
K2 2 A C
UNAVAILABILITY_CONSTRAINTS:
A 1 2
END.
"""


def conferir_oficial(exe, entrada, saida, resultado):
    proc = subprocess.run([str(exe), str(entrada), str(saida)], check=True,
                          capture_output=True, text=True, timeout=20)
    assert not proc.stderr and "warnings!" not in proc.stdout, proc.stdout + proc.stderr
    valores = [int(n) for n in re.findall(r"(?:hard|soft)\)\s*:\s*(\d+)", proc.stdout)]
    assert valores == [*resultado.violacoes_hard.values(), *resultado.custos.values()]


def simular_segundo_por_iteracao(monkeypatch) -> None:
    """Relógio controlado para reproduzir prefixos temporais da busca nos testes."""
    from timetable.experiments import itc
    from timetable.solver.alns.itc2007 import algoritmo

    agora = 0
    resfriar = algoritmo.resfriar

    def concluir_iteracao(*args):
        nonlocal agora
        agora += 1
        return resfriar(*args)

    relogio = SimpleNamespace(perf_counter=lambda: agora)
    monkeypatch.setattr(algoritmo, "time", relogio)
    monkeypatch.setattr(itc, "time", relogio)
    monkeypatch.setattr(algoritmo, "resfriar", concluir_iteracao)
