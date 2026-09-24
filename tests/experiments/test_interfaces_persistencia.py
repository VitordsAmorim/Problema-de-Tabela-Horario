"""Compatibilidade dos bytes canônicos e independência das interfaces públicas."""

import ast
import copy
import gzip
import hashlib
import json
import sqlite3
from contextlib import closing

import pytest

from tests.apoio.caminhos import RAIZ
from tests.apoio.registros_v2 import _salvar_v2
from timetable.experiments import persistencia
from timetable.experiments.registros import ler_registro, salvar_registro

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize("formato", [2, 3])
@pytest.mark.parametrize("perfil", ["compacto", "diagnostico"])
def test_conteudo_identico_ao_gravador_anterior(tmp_path, formato, perfil):
    """Referência capturada antes da extração; não regenerar para aceitar diferenças."""
    referencia = json.loads((RAIZ / "tests/fixtures/persistencia_v2_v3.json").read_bytes())
    payload = json.loads((RAIZ / "tests/fixtures/regressao_toy_740/referencia.json").read_bytes())
    payload["construcao"]["arquivo"] = "iniciais/controle/melhor.json"
    original = copy.deepcopy(payload)
    path = tmp_path / "toy_UFES/controle.json"
    if formato == 2:
        _salvar_v2(path, payload, perfil=perfil)
    else:
        salvar_registro(path, payload, formato=formato, perfil=perfil)
    assert payload == original
    hashes = {}
    if formato == 3:
        with closing(sqlite3.connect(tmp_path / "colecao.sqlite3")) as db:
            for tabela, chave in (
                ("registros", "chave"),
                ("objetos", "sha256"),
                ("solucoes", "sha256"),
                ("melhores", "grupo"),
            ):
                for k, digest, dados in db.execute(f"SELECT {chave},digest,dados FROM {tabela}"):
                    hashes[f"{tabela}/{k}"] = hashlib.sha256(gzip.decompress(dados)).hexdigest()
                    assert hashes[f"{tabela}/{k}"] == digest
    else:
        for arquivo in tmp_path.rglob("*"):
            if not arquivo.is_file() or arquivo.name.startswith("."):
                continue
            dados = arquivo.read_bytes()
            if arquivo.suffix == ".gz":
                dados = gzip.decompress(dados)
            hashes[arquivo.relative_to(tmp_path).as_posix()] = hashlib.sha256(dados).hexdigest()
    # Serialização independente da nova interface, para proteger também o leitor.
    lido = json.dumps(
        ler_registro(path),
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()
    hashes["leitura"] = hashlib.sha256(lido).hexdigest()
    assert hashes == referencia[f"{formato}_{perfil}"]


def test_falha_na_publicacao_atomica_preserva_anterior(tmp_path, monkeypatch):
    path = tmp_path / "registro.json"
    path.write_bytes(b"anterior")

    def falhar(*args):
        raise OSError("publicação interrompida")

    monkeypatch.setattr(persistencia.os, "replace", falhar)
    with pytest.raises(OSError, match="interrompida"):
        persistencia.escrever_atomico(path, b"novo")
    assert path.read_bytes() == b"anterior"
    assert sorted(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("valor", [float("nan"), float("inf"), -float("inf")])
def test_json_canonico_recusa_nao_finitos(valor):
    with pytest.raises(ValueError):
        persistencia.serializar_json({"fo": valor})
    with pytest.raises(ValueError):
        persistencia.desserializar_json(json.dumps({"fo": valor}).encode())


def test_camadas_de_persistencia_nao_importam_a_fachada():
    permitidos = {
        "persistencia.py": set(),
        "colecao.py": {"persistencia"},
        "formato_registro.py": {"persistencia", "contratos"},
        "contratos.py": set(),
    }
    for nome, dependencias in permitidos.items():
        path = RAIZ / "timetable/experiments" / nome
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom):
                continue
            if node.level or (node.module or "").startswith("timetable."):
                assert (node.module or "").rsplit(".", 1)[-1] in dependencias, (nome, node.module)


def test_consumidores_usam_operacoes_publicas():
    for pasta in ("timetable", "scripts", "tuning/irace"):
        for path in (RAIZ / pasta).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
                if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[-1] in {
                    "registros",
                    "colecao",
                    "persistencia",
                    "formato_registro",
                }:
                    assert not any(n.name.startswith("_") for n in node.names), path
