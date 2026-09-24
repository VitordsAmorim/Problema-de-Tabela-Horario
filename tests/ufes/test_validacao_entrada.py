"""Entradas inválidas falham na leitura, sem corrigir dados silenciosamente."""

from pathlib import Path

import pytest

from tests.apoio.ufes import ENTRADA_MINIMA
from timetable.problems.ufes.parsing.parser_ctt import load_ctt

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize(
    "velho,novo,mensagem",
    [
        ("Dias: 1", "Dias: 0", "positivos"),
        ("Horarios_por_dia: 4", "Horarios_por_dia: -1", "positivos"),
        ("r 20", "r 0", "capacidade"),
        ("A 1 PA 1 1 10 S", "A 1 PA 0 1 10 S", "aulas"),
        ("A 1 PA 1 1 10 S", "A 1 PA 1 1 -1 S", "alunos"),
        ("A 1 PA 1 1 10 S", "A 2 PA PA 1 1 10 S", "professor repetido"),
        ("U 0 3", "U 3 0", "intervalo"),
        ("U 0 3", "U 0 4", "horizonte"),
        ("CURSOS:", "CURSOZ:", "Seção desconhecida"),
        ("FIM.", "PESOS_SOFT:\nestabilidade_sala nan\nFIM.", "finito"),
        ("FIM.", "PESOS_SOFT:\nestabilidade_sala -1\nFIM.", "não negativo"),
        ("FIM.", "PESOS_SOFT:\nerro 1\nFIM.", "desconhecida"),
        ("FIM.", "AULAS_FIXAS:\nA 0 0 desconhecida\nFIM.", "recurso"),
        ("FIM.", "AULAS_FIXAS:\nA 0 0\nA 0 1\nFIM.", "mais aulas fixas"),
    ],
)
def test_rejeita_entrada_invalida(monkeypatch, velho, novo, mensagem):
    monkeypatch.setattr(Path, "read_text", lambda *a, **kw: ENTRADA_MINIMA.replace(velho, novo))
    with pytest.raises(ValueError, match=mensagem):
        load_ctt("memoria.ctt")
