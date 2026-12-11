"""Verificação dos bytes comuns e da procedência antes de reutilizar o piloto."""

import hashlib

import pytest

from timetable.experiments import compatibilidade_pilotos_iccsa as transicao
from timetable.experiments.comparacao.campanha import gravar

pytestmark = pytest.mark.rapido


def test_transicao_recusa_mudanca_de_bytes_comuns_e_de_coordenador(tmp_path, monkeypatch):
    raiz = tmp_path
    solver = raiz / "solver.py"
    solver.write_bytes(b"solver\n")
    anterior = hashlib.sha256(b"coordenador\r\n").digest()
    caminhos = b"coordenador.py\0solver.py\0"
    hash_arquivo = hashlib.sha256(solver.read_bytes()).digest()
    digest = hashlib.sha256(b"coordenador.py\0" + anterior + b"solver.py\0" + hash_arquivo)
    gravar(raiz / transicao.TRANSICAO, {"blobs_git": {"coordenador.py": "novo"}})
    recibo = raiz / "outputs/ufes/alns/campanhas/horizontes_iccsa_vix/transicao_piloto.json"
    gravar(recibo, {"arquivos": {"coordenador.py": anterior.hex()}})

    def git(comando, **kwargs):
        if comando[1] == "rev-parse":
            return b"atual" if comando[-1] == "HEAD" else b"novo"
        if comando[1] == "diff":
            return b"coordenador.py\0" + transicao.TRANSICAO.encode() + b"\0"
        assert comando[1] == "ls-tree"
        return caminhos

    monkeypatch.setattr(transicao.subprocess, "check_output", git)
    conferir = transicao._conferir_transicao.__wrapped__
    conferir(raiz, "atual", digest.hexdigest())
    solver.write_bytes(b"solver\r\n")
    with pytest.raises(ValueError, match="Bytes"):
        conferir(raiz, "atual", digest.hexdigest())
    gravar(raiz / transicao.TRANSICAO, {"blobs_git": {"coordenador.py": "desconhecido"}})
    with pytest.raises(ValueError, match="Arquivo diverge"):
        conferir(raiz, "atual", digest.hexdigest())
