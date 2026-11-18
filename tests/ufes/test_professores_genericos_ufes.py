"""Verifica identificação de professores genéricos a partir das ofertas institucionais."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/dados"))

import gerar_instancia_cc_20262 as gerador  # noqa: E402

pytestmark = pytest.mark.rapido


def _registro(disciplina: str, turma: str, professor: str, slot: tuple[int, int]):
    return {
        "disciplina": disciplina,
        "turma": turma,
        "professor": professor,
        "slots": {slot},
    }


def test_professores_genericos_sao_sequenciais_por_departamento_e_oferta():
    records = [
        _registro("MAT15925", "11", "PROFESSOR NÃO DEFINIDO", (0, 0)),
        _registro("MAT15925", "11", "PROFESSOR NÃO DEFINIDO", (0, 0)),
        _registro("MAT15925", "05", "PROFESSOR NÃO DEFINIDO", (0, 3)),
        _registro("FIS13735", "05", "PROFESSOR NÃO DEFINIDO", (1, 0)),
        _registro("INF15927", "01", "DOCENTE CONHECIDO", (2, 1)),
    ]

    updated, notes = gerador.atribuir_professores_genericos(records)

    assert [record["professor"] for record in updated] == [
        "PROF_MAT_02",
        "PROF_MAT_02",
        "PROF_MAT_01",
        "PROF_FIS_01",
        "DOCENTE CONHECIDO",
    ]
    assert len(notes) == 3
    assert gerador.professor_token("PROF_MAT_01") == "PROF_MAT_01"


def test_leitor_reconhece_turma_no_singular_e_no_plural():
    assert gerador.CLASS_RE.search("Turma 02").group(1) == "02"
    assert gerador.CLASS_RE.search("Turmas 05.1-2N").group(1) == "05.1-2N"
    assert gerador.CLASS_RE.search("T.03").group(1) == "03"


def test_professor_nao_definido_aceita_extracao_sem_acento():
    assert gerador.professor_nao_definido("PROFESSOR NAO DEFINIDO")
    assert gerador.professor_nao_definido("PROFESSOR N�O DEFINIDO")
