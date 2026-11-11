"""VIX de 2025/1 a 2026/2: só a turma regular do semestre (versão de 11/11/2026)."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest

from timetable.problems.ufes.parsing.parser_ctt import load_ctt

ROOT = Path(__file__).resolve().parents[2]
LARGE_ROOMS = {"Sala104", "Sala108", "Sala201", "Sala204", "Sala207", "Sala208"}
# instância: (paridade dos períodos regulares, cursos)
VIX_NOVAS = {"VIX_20251": (1, 45), "VIX_20252": (0, 36), "VIX_20261": (1, 42), "VIX_20262": (0, 37)}


pytestmark = pytest.mark.rapido


def _load(name: str):
    return load_ctt(ROOT / "data" / "instances" / "ufes" / f"{name}.txt")


@pytest.mark.parametrize("nome", sorted(VIX_NOVAS))
def test_vix_nova_tem_so_a_turma_regular(nome):
    paridade, n_cursos = VIX_NOVAS[nome]
    problem = _load(nome)

    assert len(problem.cursos) == n_cursos
    assert all(problem.salas[name].capacidade == 55 for name in LARGE_ROOMS)
    for codigo, curriculo in problem.curriculos.items():
        periodo = re.fullmatch(r"(?:CC|EC)_(\d+)", codigo)
        assert periodo and int(periodo[1]) % 2 == paridade, codigo
        assert not curriculo.cursos_optativos, codigo
        cursos = [c for c in curriculo.cursos_obrigatorios if not c.endswith("_COMUM")]
        assert not any(re.search(r"_G[2-9]$", c) for c in cursos), codigo
        repetidas = [d for d, n in Counter(c.split("_T")[0] for c in cursos).items() if n > 1]
        assert not repetidas, (codigo, repetidas)


def test_vix_20251_preserva_imputacao_de_professor():
    problem = _load("VIX_20251")

    assert problem.cursos["ALEG2022H_T03"].professores == ["PROF_EPR_01"]
    assert "HST_T05" not in problem.cursos  # 8º período de EC, fora do 1º semestre


def test_vix_20262_usa_fisica_experimental_da_grade_do_di():
    problem = _load("VIX_20262")
    fixas = {(f.codigo_curso, f.dia, f.horario) for f in problem.aulas_fixas}

    assert ("FISEX_T051", 4, 0) in fixas  # sexta 7h-9h, aba 4P de EC
    assert "FISEX_T052" not in problem.cursos
    assert "AOC_T01_02" in problem.curriculos["EC_4"].cursos_obrigatorios
