"""Proteção contra caminhos de CI obsoletos após mover scripts ou instâncias."""

from pathlib import Path

import pytest

from scripts.manutencao.verificar_workflow import WORKFLOW, verificar
from tests.apoio.caminhos import RAIZ

pytestmark = pytest.mark.rapido


def test_workflow_aponta_para_entradas_existentes():
    assert verificar() == []


@pytest.mark.parametrize("atual,antigo", [
    ("scripts/analises/gerar_planilha_parametros.py", "scripts/gerar_planilha_parametros.py"),
    ("data/instances/ufes/toy_UFES.ctt", "data/instances/toy_UFES.ctt"),
])
def test_detecta_regressao_nos_caminhos_do_workflow(tmp_path, atual, antigo):
    texto = (RAIZ / WORKFLOW).read_text(encoding="utf-8")
    assert atual in texto
    arquivo = tmp_path / "windows.yml"
    arquivo.write_text(texto.replace(atual, antigo), encoding="utf-8")
    falhas = verificar(RAIZ, arquivo)
    assert falhas and all(antigo in falha for falha in falhas)


def test_workflow_sem_entradas_nao_passa_vazio(tmp_path):
    arquivo = tmp_path / "windows.yml"
    arquivo.write_text("name: vazio\n", encoding="utf-8")
    assert verificar(tmp_path, Path("windows.yml"))
