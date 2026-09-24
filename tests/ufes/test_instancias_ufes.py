"""Sanidade de cadastro das instâncias UFES: min_dias_trabalho <= aulas.

Um caso por instância em ``data/instances/ufes/``.

``min_dias_trabalho`` é hoje metadado e não participa de restrição nem da FO,
mas um valor maior que o número de aulas é infactível por definição e passaria
a quebrar a instância se a restrição de dias mínimos do ITC-2007 for ativada.

A coerência dos pesos soft NÃO é verificada aqui. A política adotada é a
obrigatória: toda instância deve registrar o bloco ``PESOS_SOFT`` com os
valores aprovados, e isso já é imposto por
``tests/ufes/test_pesos_unificados.py::test_todas_instancias_registram_e_executam_pesos_aprovados``,
que também confere o perfil efetivo em tempo de execução e o sha256 de
``config/ufes/pesos_soft.toml``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from timetable.problems.ufes.parsing.parser_ctt import load_ctt

RAIZ = Path(__file__).resolve().parents[2]
DIR_INSTANCIAS = RAIZ / "data" / "instances" / "ufes"

INSTANCIAS = sorted(
    p for p in DIR_INSTANCIAS.iterdir() if p.suffix in (".txt", ".ctt")
)


pytestmark = pytest.mark.rapido


def test_ha_instancias_para_verificar():
    """Falha se o glob parar de encontrar instâncias, evitando suíte vazia e verde."""
    assert INSTANCIAS, f"Nenhuma instância .txt/.ctt em {DIR_INSTANCIAS}"


@pytest.mark.parametrize("caminho", INSTANCIAS, ids=lambda p: p.name)
def test_min_dias_nao_excede_aulas(caminho):
    problema = load_ctt(caminho)
    violacoes = {
        c.codigo: (c.min_dias_trabalho, c.aulas)
        for c in problema.cursos.values()
        if c.min_dias_trabalho > c.aulas
    }
    assert not violacoes, (
        f"{caminho.name}: min_dias_trabalho maior que aulas em "
        f"{ {k: f'min_dias={v[0]} > aulas={v[1]}' for k, v in sorted(violacoes.items())} }"
    )
