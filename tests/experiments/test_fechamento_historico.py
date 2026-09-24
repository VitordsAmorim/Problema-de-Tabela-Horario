"""Arquivo histórico preserva divergências; integridade não certifica resultado científico."""

import json
import os
import platform
from zipfile import ZipFile

import pytest

from timetable.experiments import acervo, irace_campanha
from timetable.experiments.fechamento import conferir_pacote, fechar_campanha, inventario

pytestmark = pytest.mark.integracao


@pytest.fixture
def historica(tmp_path):
    pasta = tmp_path / "outputs/ufes/alns/parciais/sintonia/legado"
    (pasta / "fontes").mkdir(parents=True)
    (pasta / "fontes/entrada.txt").write_bytes(b"bytes preservados\r\n")
    (pasta / "manifesto.json").write_text(json.dumps({
        "hashes": {"entrada.txt": "0" * 64}, "tipo": "campanha_irace",
    }))
    # A divergência entre as duas cópias também não pode ser corrigida ao restaurar.
    with ZipFile(pasta / "fontes.zip", "w") as z:
        z.writestr("entrada.txt", b"outra versao")
    return tmp_path, pasta


def test_historico_preserva_bytes_divergentes_e_restaura_antes_de_mover(historica):
    raiz, pasta = historica
    antes = inventario(pasta)
    pacote, _ = fechar_campanha(pasta, raiz=raiz, historica="divergência preexistente",
                               processos_conferidos=True, mover_originais=True)
    meta = conferir_pacote(pacote)
    assert meta["estado"] == "preservada_sem_certificacao"
    assert meta["originais"] == antes
    assert meta["divergencias_fontes"] == [{
        "manifesto": "manifesto.json", "arquivo": "fontes/entrada.txt",
        "esperado": "0" * 64, "encontrado": antes["fontes/entrada.txt"],
    }]
    assert not pasta.exists()
    assert inventario(raiz / "to_delete/campanhas/legado") == antes
    destino = raiz / "restaurada"
    acervo.restaurar(pacote, destino)
    assert all(inventario(destino)[nome] == sha for nome, sha in antes.items())
    assert fechar_campanha(pasta, raiz=raiz, historica="divergência preexistente",
                          processos_conferidos=True, mover_originais=True)[0] == pacote


@pytest.mark.parametrize("motivo,conferidos", [("", True), ("legado", False)])
def test_historico_exige_motivo_e_conferencia(historica, motivo, conferidos):
    raiz, pasta = historica
    with pytest.raises(ValueError, match="motivo"):
        fechar_campanha(pasta, raiz=raiz, historica=motivo, processos_conferidos=conferidos)
    assert not (raiz / "outputs/arquivo").exists()


@pytest.mark.parametrize("caso", ["vivo", "remoto", "lock", "sem_pid"])
def test_historico_nao_contorna_atividade(historica, caso):
    raiz, pasta = historica
    estado = {"estado": "em_execucao", "host": platform.node(), "pid": os.getpid()}
    if caso == "remoto":
        estado["host"] = "outra_maquina"
    elif caso == "lock":
        (pasta / "em_uso.lock").write_text("conferir")
    elif caso == "sem_pid":
        del estado["pid"]
    (pasta / "execucao.json").write_text(json.dumps(estado))
    with pytest.raises(ValueError):
        fechar_campanha(pasta, raiz=raiz, historica="legado", processos_conferidos=True,
                       mover_originais=True)
    assert pasta.exists()
    assert not (raiz / "to_delete").exists()


def test_estado_orfao_e_preservado_sem_reescrever_original(historica, monkeypatch):
    raiz, pasta = historica
    estado = {"estado": "em_execucao", "host": platform.node(), "pid": 12345}
    dados = json.dumps(estado).encode()
    (pasta / "execucao.json").write_bytes(dados)
    monkeypatch.setattr(irace_campanha, "_processo_ativo", lambda pid: False)
    pacote, _ = fechar_campanha(pasta, raiz=raiz, historica="processo encerrado",
                               processos_conferidos=True)
    meta = conferir_pacote(pacote)
    assert meta["estados_orfaos_preservados"] == [{"arquivo": "execucao.json", "registro": estado}]
    assert (pasta / "execucao.json").read_bytes() == dados


def test_falha_na_restauracao_impede_movimentacao(historica, monkeypatch):
    raiz, pasta = historica
    antes = inventario(pasta)

    def falhar(*args):
        raise ValueError("restauração falhou")

    monkeypatch.setattr(acervo, "restaurar", falhar)
    with pytest.raises(ValueError, match="restauração falhou"):
        fechar_campanha(pasta, raiz=raiz, historica="legado", processos_conferidos=True,
                       mover_originais=True)
    assert inventario(pasta) == antes
    assert not (raiz / "to_delete").exists()


def test_pacote_existente_nao_autoriza_mover_campanha_reativada(historica):
    raiz, pasta = historica
    fechar_campanha(pasta, raiz=raiz, historica="legado", processos_conferidos=True)
    (pasta / "em_uso.lock").write_text("ativo")
    with pytest.raises(ValueError):
        fechar_campanha(pasta, raiz=raiz, historica="legado", processos_conferidos=True,
                       mover_originais=True)
    assert pasta.exists()


def test_nomes_reservados_nao_sao_substituidos(historica):
    raiz, pasta = historica
    (pasta / "fechamento.json").write_bytes(b"original")
    with pytest.raises(ValueError, match="reservados"):
        fechar_campanha(pasta, raiz=raiz, historica="legado", processos_conferidos=True)
