"""O lock opcional deve explicar CPLEX sem ocultar versões inesperadas."""

from types import SimpleNamespace

import pytest

from timetable.utils import config_snapshot

pytestmark = pytest.mark.rapido


def _distribuicao(nome: str, versao: str) -> SimpleNamespace:
    return SimpleNamespace(metadata={"Name": nome}, version=versao)


def _locks(raiz):
    (raiz / "requirements-lock.txt").write_text("six==1.17.0\n", encoding="utf-8")
    opcional = raiz / "config/ufes/requirements-cplex-lock.txt"
    opcional.parent.mkdir(parents=True)
    opcional.write_text(
        "# Extensão opcional\ncplex==22.1.2.1\ndocplex==2.32.264\nsix==1.17.0\n",
        encoding="utf-8",
    )


def test_cplex_compativel_nao_gera_aviso(tmp_path, monkeypatch, capsys):
    _locks(tmp_path)
    monkeypatch.setattr(config_snapshot, "distributions", lambda: [
        _distribuicao("timetable", "0.1"),
        _distribuicao("six", "1.17.0"),
        _distribuicao("cplex", "22.1.2.1"),
        _distribuicao("docplex", "2.32.264"),
    ])
    ambiente = config_snapshot._ambiente(tmp_path)
    assert ambiente["dependencias_fora_do_lock"] == ["cplex", "docplex"]
    assert ambiente["dependencias_nao_declaradas"] == []
    cobertura = ambiente["locks_opcionais"]["config/ufes/requirements-cplex-lock.txt"]
    assert cobertura["sha256"]
    assert cobertura["dependencias_instaladas_compativeis"] == {
        "cplex": "22.1.2.1", "docplex": "2.32.264", "six": "1.17.0",
    }
    config_snapshot._avisar_ambiente(ambiente)
    assert capsys.readouterr().err == ""


def test_versao_divergente_e_pacote_inesperado_ainda_avisam(tmp_path, monkeypatch, capsys):
    _locks(tmp_path)
    monkeypatch.setattr(config_snapshot, "distributions", lambda: [
        _distribuicao("timetable", "0.1"),
        _distribuicao("cplex", "22.1.2.1"),
        _distribuicao("docplex", "2.31.0"),
        _distribuicao("surpresa", "1.0"),
    ])
    ambiente = config_snapshot._ambiente(tmp_path)
    assert ambiente["dependencias_nao_declaradas"] == ["docplex", "surpresa"]
    config_snapshot._avisar_ambiente(ambiente)
    aviso = capsys.readouterr().err
    assert "docplex" in aviso and "surpresa" in aviso
    assert "registro: docplex, surpresa." in aviso
