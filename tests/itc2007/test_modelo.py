"""Modelo UD2 contra contas manuais e o programa oficial, sem ALNS ou modelo UFES."""

import hashlib
from pathlib import Path
import random
import re
import shutil
import subprocess

import pytest

from timetable.problems.itc2007.cb_ctt import (
    Alocacao, Solucao, avaliar, escrever_solucao, ler_instancia, ler_solucao,
)

RAIZ = Path(__file__).resolve().parents[2]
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


@pytest.fixture(scope="session")
def oficial(tmp_path_factory):
    compiler = shutil.which("g++")
    if compiler is None:
        pytest.fail("Comparação oficial exige g++ disponível no PATH")
    fonte = RAIZ / "tests/fixtures/itc2007/validator.cc"
    assert hashlib.sha256(fonte.read_bytes()).hexdigest() == (
        "994234100519ace008926c55e08ede9c638dbb5fb054b7b2cda02de468cd345a")
    exe = tmp_path_factory.mktemp("itc_oraculo") / "validator.exe"
    subprocess.run([compiler, "-include", "cstdlib", "-O2", str(fonte), "-o", str(exe)],
                   check=True, capture_output=True, timeout=60)
    return exe


def conferir_oficial(exe, entrada, saida, resultado):
    proc = subprocess.run([str(exe), str(entrada), str(saida)], check=True,
                          capture_output=True, text=True, timeout=20)
    assert not proc.stderr and "warnings!" not in proc.stdout, proc.stdout + proc.stderr
    valores = [int(n) for n in re.findall(r"(?:hard|soft)\)\s*:\s*(\d+)", proc.stdout)]
    assert valores == [*resultado.violacoes_hard.values(), *resultado.custos.values()]


def test_as_21_instancias_preservam_hashes_do_manifesto():
    manifesto = (DADOS / "MANIFESTO.md").read_text(encoding="utf-8")
    hashes = re.findall(r"\| (comp\d+\.ctt) \|[^\n]*`([a-f0-9]{64})`", manifesto)
    assert len(hashes) == 21
    for nome, sha in hashes:
        path = DADOS / nome
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha
        inst = ler_instancia(path)
        assert inst.total_aulas > 0
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha


@pytest.mark.parametrize("numero", range(1, 22))
def test_grades_parciais_e_conflitantes_nas_21_instancias(numero, oficial, tmp_path):
    path = DADOS / f"comp{numero:02}.ctt"
    inst = ler_instancia(path)
    rng = random.Random(numero)
    alocacoes = []
    for c in inst.disciplinas.values():
        periodos = rng.sample(range(inst.dias * inst.periodos_por_dia), c.aulas)
        for p in periodos:
            if rng.random() < 0.1:
                continue
            alocacoes.append(Alocacao(c.codigo, rng.choice(list(inst.salas)),
                                      p // inst.periodos_por_dia, p % inst.periodos_por_dia))
    sol = Solucao(tuple(alocacoes))
    saida = tmp_path / "grade.out"
    escrever_solucao(saida, inst, sol)
    assert set(ler_solucao(saida, inst).alocacoes) == set(sol.alocacoes)
    conferir_oficial(oficial, path, saida, avaliar(inst, sol))


@pytest.mark.parametrize("linhas,custos,hard", [
    ("A R2 0 0\nA R2 1 0\nB R1 0 1\nC R1 1 1\n", [0, 0, 4, 0], [0, 0, 0, 0]),
    ("A R1 0 0\nA R2 1 0\nB R1 0 1\nC R1 1 1\n", [10, 0, 4, 1], [0, 0, 0, 0]),
    ("A R2 0 0\nA R2 0 1\nB R1 0 2\nC R1 0 2\n", [0, 5, 0, 0], [0, 0, 0, 1]),
    ("A R2 0 0\nA R2 1 2\nB R2 0 0\nC R2 0 0\n", [0, 0, 12, 0], [0, 2, 1, 2]),
    ("", [0, 20, 0, 0], [4, 0, 0, 0]),
])
def test_componentes_manuais_e_oficiais(linhas, custos, hard, oficial, tmp_path):
    path, saida = tmp_path / "toy.ctt", tmp_path / "grade.out"
    path.write_text(TOY, encoding="utf-8")
    saida.write_text(linhas, encoding="utf-8")
    inst = ler_instancia(path)
    av = avaliar(inst, ler_solucao(saida, inst))
    assert list(av.custos.values()) == custos
    assert list(av.violacoes_hard.values()) == hard
    conferir_oficial(oficial, path, saida, av)


@pytest.mark.parametrize("componente,curso,salas,linhas,custo", [
    ("room_capacity", "A t1 2 1 30", "R1 20\nR2 40",
     "A R1 0 0\nA R1 0 1", 20),
    ("minimum_working_days", "A t1 2 2 10", "R1 40\nR2 40",
     "A R1 0 0\nA R1 0 1", 5),
    ("curriculum_compactness", "A t1 2 1 10", "R1 40\nR2 40",
     "A R1 0 2\nA R1 1 0", 4),
    ("room_stability", "A t1 2 1 10", "R1 40\nR2 40",
     "A R1 0 0\nA R2 0 1", 1),
])
def test_cada_soft_isolada_em_grade_factivel(
    componente, curso, salas, linhas, custo, oficial, tmp_path,
):
    texto = ("Name: isolada\nCourses: 1\nRooms: 2\nDays: 2\nPeriods_per_day: 3\n"
             "Curricula: 1\nConstraints: 0\nCOURSES:\n" + curso + "\nROOMS:\n" + salas
             + "\nCURRICULA:\nK 1 A\nUNAVAILABILITY_CONSTRAINTS:\nEND.\n")
    path, saida = tmp_path / "isolada.ctt", tmp_path / "isolada.out"
    path.write_text(texto, encoding="utf-8")
    saida.write_text(linhas, encoding="utf-8")
    inst = ler_instancia(path)
    av = avaliar(inst, ler_solucao(saida, inst))
    assert av.hard_ok
    assert av.objetivo == av.custos[componente] == custo
    conferir_oficial(oficial, path, saida, av)


@pytest.mark.parametrize("alteracao", [
    ("A t1 2 2 30", "B t1 2 2 30"), ("K1 2 A B", "K1 3 A B"),
    ("K1 2 A B", "K1 2 A Z"), ("A 1 2", "A 2 2"),
    ("END.", "END.\nlixo"), ("Rooms: 2", "Rooms: 3"),
])
def test_parser_recusa_estrutura_invalida(alteracao, tmp_path):
    path = tmp_path / "invalida.ctt"
    path.write_text(TOY.replace(*alteracao), encoding="utf-8")
    with pytest.raises(ValueError):
        ler_instancia(path)


@pytest.mark.parametrize("linha", ["A R1 0 0\nA R2 0 0", "X R1 0 0", "A X 0 0",
                                  "A R1 -1 0", "A R1 0 3", "A R1 0"])
def test_leitor_nao_descarta_linhas_invalidas(linha, tmp_path):
    path, saida = tmp_path / "toy.ctt", tmp_path / "grade.out"
    path.write_text(TOY, encoding="utf-8")
    saida.write_text(linha, encoding="utf-8")
    with pytest.raises(ValueError):
        ler_solucao(saida, ler_instancia(path))
