"""Rótulos por extenso dos currículos nas planilhas."""

import pytest

from timetable.visualization.nomes_curriculos import nome_curriculo

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("codigo, esperado", [
    ("CC_2", "Ciência da Computação, 2º período"),
    ("EC_10", "Engenharia de Computação, 10º período"),
    ("SI_9", "Sistemas de Informação, 9º período"),
    ("CC_3A", "Ciência da Computação, 3º período, perfil A"),
    ("EC_OPT", "Engenharia de Computação, optativas"),
    ("EC_OPTB", "Engenharia de Computação, optativas, perfil B"),
    ("OC_D", "Outros cursos, diurno"),
    ("OC_N", "Outros cursos, noturno"),
    ("OC_1", "Outros cursos"),
    ("q000", "Currículo q000"),
    ("XX_1", "Currículo XX_1"),
])
def test_nome_curriculo(codigo, esperado):
    assert nome_curriculo(codigo) == esperado
