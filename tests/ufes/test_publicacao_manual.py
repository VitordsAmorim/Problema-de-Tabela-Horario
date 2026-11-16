"""Barreiras para publicar a referência Manual com evidência íntegra."""

import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.rapido
RAIZ = Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "outputs/ufes/referencia_ufes/calcular_fo_ufes.py"


@pytest.fixture
def publicacao():
    spec = importlib.util.spec_from_file_location("calculo_manual", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_reavaliacao_recusa_fonte_alterada(publicacao, tmp_path, monkeypatch):
    fonte = tmp_path / "fonte.txt"
    fonte.write_text("fonte aprovada", encoding="utf-8")
    geracao = {"TESTE": {"entradas": {"fonte.txt": publicacao.sha256(fonte)}, "saidas": {}}}
    monkeypatch.setattr(publicacao, "ROOT", tmp_path)
    monkeypatch.setattr(publicacao, "INSTANCIAS", ("TESTE",))
    publicacao.conferir_geracao(geracao)
    fonte.write_text("fonte alterada", encoding="utf-8")
    with pytest.raises(ValueError, match="hash divergente"):
        publicacao.conferir_geracao(geracao)


def test_infactibilidade_nao_sobrescreve_valores_publicados(publicacao, tmp_path, monkeypatch):
    (tmp_path / "resultados").mkdir()
    destino = tmp_path / "resultados/valores_manual.tex"
    destino.write_text("publicação anterior", encoding="utf-8")
    monkeypatch.setattr(publicacao, "PASTA", tmp_path)
    linhas = [{"instancia": inst, "factivel": True, "violacoes_hard": 0}
              for inst in publicacao.INSTANCIAS]
    linhas[-1].update(factivel=False, violacoes_hard=1)
    with pytest.raises(ValueError, match="grades factíveis"):
        publicacao.escrever_valores_tex(linhas)
    assert destino.read_text(encoding="utf-8") == "publicação anterior"


@pytest.mark.parametrize("duplicar", [False, True])
def test_publicacao_exige_cobertura_exata(publicacao, duplicar):
    linhas = [{"instancia": inst} for inst in publicacao.INSTANCIAS]
    if duplicar:
        linhas.append(linhas[0].copy())
    else:
        linhas.pop()
    with pytest.raises(ValueError, match="Cobertura"):
        publicacao.escrever_valores_tex(linhas)
