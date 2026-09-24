"""Preservação de caminhos opt-in, com referências capturadas antes da extração."""

import json
import os
import platform

import pytest

from tests.apoio.controle_variantes_alns import CENARIOS, executar_variante
from tests.solver.controle_ufes import RAIZ

pytestmark = pytest.mark.regressao


@pytest.mark.parametrize("cenario", CENARIOS)
def test_preserva_variantes_instrumentacao_e_sorteios(cenario):
    referencia = json.loads(
        (RAIZ / "tests/fixtures/regressao_toy_740" / "refatoracao_alns_20260923.json").read_bytes()
    )
    assert platform.python_version() == referencia["python"]
    assert os.environ.get("PYTHONHASHSEED") == referencia["pythonhashseed"]
    assert (
        executar_variante(cenario, referencia["parametros_padrao"])
        == referencia["cenarios"][cenario]
    )
