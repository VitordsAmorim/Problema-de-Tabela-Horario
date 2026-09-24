"""Esta referência foi capturada ANTES da extração dos mecanismos compartilhados."""

import json

import pytest

from tests.solver.controle_ufes import RAIZ, executar_controle

pytestmark = pytest.mark.regressao


def test_toy_740_preserva_solucao_trajetoria_componentes_e_sorteios():
    esperado = json.loads((RAIZ / "tests/fixtures/regressao_toy_740"
                           / "protecao_rng_20260919.json").read_bytes())
    assert executar_controle() == esperado
