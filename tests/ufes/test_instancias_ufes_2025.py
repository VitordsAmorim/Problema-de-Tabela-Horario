from __future__ import annotations

from pathlib import Path

import pytest

from timetable.problems.ufes.parsing.parser_ctt import load_ctt

ROOT = Path(__file__).resolve().parents[2]
LARGE_ROOMS = {"Sala104", "Sala108", "Sala201", "Sala204", "Sala207", "Sala208"}


pytestmark = pytest.mark.rapido


def _load(name: str):
    return load_ctt(ROOT / "data" / "instances" / "ufes" / f"{name}.txt")


def test_vix_20251_preserva_decisoes_e_imputacoes():
    problem = _load("VIX_20251")

    assert all(problem.salas[name].capacidade == 55 for name in LARGE_ROOMS)
    assert problem.cursos["HST_T05"].alunos == 45
    assert problem.cursos["FEA_HID_T05"].alunos == 50
    assert problem.cursos["SISTDIG_T061"].alunos == 20
    assert problem.cursos["ALEG2022H_T03"].professores == ["PROF_EPR_01"]
    assert "SISTDIG_T05" not in problem.cursos


def test_vix_20252_preserva_decisoes_sem_imputacao():
    problem = _load("VIX_20252")

    assert all(problem.salas[name].capacidade == 55 for name in LARGE_ROOMS)
    assert problem.cursos["LOGII_T01_02"].alunos == 20
    assert problem.cursos["CALC1_T11"].professores == ["PROF_MAT_01"]
