"""Acervo consultável sem escrita antiga e derivados com origem verificável."""

import json
import runpy
import subprocess

import pytest

from tests.apoio.caminhos import RAIZ
from tests.apoio.registros_v2 import _salvar_v2
from tests.apoio.registros_v2 import consolidar_registros as consolidar_fixture
from timetable.experiments.acervo import restaurar
from timetable.experiments.derivados import conferir_derivados
from timetable.experiments.irace_resultados import compactar_avaliacoes
from timetable.experiments.persistencia import serializar_json, sha256_bytes
from timetable.experiments.reexportacao import exportar
from timetable.experiments.registros import (
    consolidar_registros,
    ler_registro,
    listar_registros,
    salvar_registro,
)

pytestmark = pytest.mark.integracao


def test_caminho_de_diagnostico_antigo_ausente_nao_e_grupo(tmp_path):
    from timetable.experiments.catalogo import caminho_output

    path = tmp_path / "outputs/testes/diagnostico_cortes_irace/atual/diagnostico.json"
    assert caminho_output(path, raiz=tmp_path) == path


def test_legado_consulta_exporta_sem_reescrever(tmp_path):
    r = json.loads((RAIZ / "tests/fixtures/regressao_toy_740/referencia.json").read_bytes())
    campanha = tmp_path / "historica"
    path = campanha / "resultados/toy_UFES/controle.json"
    _salvar_v2(path, r)
    consolidar_fixture(path.parent.parent)
    (campanha / "manifesto.json").write_text('{"id":"campanha_original"}')
    antes = {p: p.read_bytes() for p in campanha.rglob("*") if p.is_file()}
    consolidar_registros(path.parent.parent)
    assert listar_registros(campanha) == [path]
    meta = exportar(path, tmp_path / "derivado", ["csv"])
    assert meta["campanha"]["id"] == "campanha_original"
    assert meta["fontes"]["registro"]["conteudo_sha256"] == sha256_bytes(
        serializar_json(ler_registro(path)))
    assert meta["parametros_exportacao"]["formatos"] == ["csv"]
    assert antes == {p: p.read_bytes() for p in campanha.rglob("*") if p.is_file()}
    conferir_derivados(tmp_path / "derivado")
    (tmp_path / "derivado/operadores.csv").write_bytes(b"alterado")
    with pytest.raises(ValueError, match="Derivado alterado"):
        conferir_derivados(tmp_path / "derivado")
    with pytest.raises(ValueError, match="Somente o formato corrente"):
        salvar_registro(tmp_path / "novo/a.json", r, formato=2)
    assert not (tmp_path / "novo").exists()


def test_irace_historico_nao_comprime_nem_apaga_intermediario(tmp_path):
    path = tmp_path / "resultados.jsonl"
    path.write_text(json.dumps({"elegivel": True, "instancia_sha256": "a" * 64,
                                "instancia": "toy"}) + "\n")
    antes = path.read_bytes()
    compactar_avaliacoes(tmp_path)
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == antes


def test_acervo_auxiliar_restauravel(tmp_path):
    indice = json.loads((RAIZ / "outputs/acervo/indice.json").read_bytes())
    item = next(p for p in indice["pacotes"] if p["pacote"].endswith("/apoio_tmp.zip"))
    pacote = RAIZ / item["pacote"]
    if not pacote.exists():
        # A cópia de trabalho dispensa este ZIP. Validar seus bytes na área temporária.
        origem = "148d4bf4047e22f24022f04e280add365a727c80:" + item["pacote"]
        arquivo = subprocess.run(["git", "show", origem], cwd=RAIZ, capture_output=True)
        if arquivo.returncode:
            raso = subprocess.check_output(
                ["git", "rev-parse", "--is-shallow-repository"], cwd=RAIZ)
            if raso.strip() == b"true":
                pytest.skip("Pacote auxiliar fora do checkout e do histórico raso")
            pytest.fail(arquivo.stderr.decode(errors="replace"))
        pacote = tmp_path / pacote.name
        pacote.write_bytes(arquivo.stdout)
    assert sha256_bytes(pacote.read_bytes()) == item["sha256"]
    meta = restaurar(pacote, tmp_path / "restaurado")
    assert meta["tipo"] == "historico"
    for nome, esperado in meta["originais"].items():
        assert sha256_bytes((tmp_path / "restaurado" / nome).read_bytes()) == esperado


def test_procedencia_funciona_fora_do_pacote_historico(tmp_path):
    modulo = runpy.run_path(str(RAIZ / "timetable/experiments/derivados.py"))
    path = tmp_path / "figura.txt"
    path.write_bytes(b"figura")
    modulo["gravar_origem"](tmp_path, campanha={"id": "antiga"}, fontes={},
                            parametros={}, arquivos=[path])
    assert conferir_derivados(tmp_path)["campanha"]["id"] == "antiga"
