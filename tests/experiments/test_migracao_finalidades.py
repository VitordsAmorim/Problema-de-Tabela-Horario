"""Migração de finalidade preserva evidências e mantém os caminhos anteriores legíveis."""

import csv

import pytest

from timetable.experiments.catalogo import (
    caminho_output,
    gerar_indice,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
)
from timetable.experiments.legado import migracao_finalidades
from timetable.experiments.legado.migracao_finalidades import executar, planejar

pytestmark = pytest.mark.rapido


def test_migracao_sem_origens_nao_recria_inventario(tmp_path):
    with pytest.raises(ValueError, match="Nenhuma campanha"):
        executar(tmp_path)
    assert not (tmp_path / "outputs/migracao_finalidades_20260922.json").exists()


def _campanha(raiz, problema, metodo, classe, nome, finalidade):
    pasta = raiz / "outputs" / problema / metodo / classe / nome
    registrar_campanha(pasta, problema=problema,
                       algoritmo="construtivo" if metodo == "iniciais" else metodo,
                       finalidade=finalidade, tarefas=[{"id": "execucao"}])
    registrar_tarefa(pasta, "execucao", valido=True, factivel=True, fo=10)
    (pasta / "evidencia.bin").write_bytes(b"original\r\n")
    return pasta


def test_migra_todos_metodos_e_classifica_brkga_como_piloto(tmp_path):
    fontes = [
        _campanha(tmp_path, "ufes", "alns", "completas", "irace_1", "sintonia"),
        _campanha(tmp_path, "ufes", "brkga", "completas",
                  "brkga_20260922_ALG_20232", "avaliacao_final"),
        _campanha(tmp_path, "ufes", "cplex", "parciais", "mip_1", "avaliacao_final"),
        _campanha(tmp_path, "itc", "iniciais", "completas", "iniciais_1", "construcao"),
    ]
    plano = planejar(tmp_path)
    assert len(plano["movimentos"]) == len(fontes)
    executar(tmp_path, plano)
    assert executar(tmp_path)["concluido_em"] == plano["concluido_em"]
    destinos = {item["destino"] for item in plano["movimentos"]}
    assert "outputs/ufes/brkga/completas/pilotos/brkga_20260922_ALG_20232" in destinos
    for fonte, _item in zip(fontes, plano["movimentos"], strict=False):
        # A ordem do plano é por grupo, portanto associar pelo caminho registrado.
        esperado = next(i for i in plano["movimentos"]
                        if i["origem"] == fonte.relative_to(tmp_path).as_posix())
        destino = tmp_path / esperado["destino"]
        assert destino.joinpath("evidencia.bin").read_bytes() == b"original\r\n"
        assert caminho_output(fonte / "evidencia.bin", raiz=tmp_path) == destino / "evidencia.bin"
        metodo = "construtivo" if fonte.parents[1].name == "iniciais" else fonte.parents[1].name
        assert resolver_campanha(tmp_path, fonte.name, problema=fonte.parents[2].name,
                                 algoritmo=metodo) == destino
    assert not (tmp_path / "outputs/indice.csv").exists()
    with gerar_indice(tmp_path).open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert len(linhas) == 4
    piloto = next(linha for linha in linhas if linha["algoritmo"] == "brkga")
    assert piloto["finalidade"] == "piloto"


def test_recusa_mutacao_e_campanha_ativa_antes_de_mover(tmp_path):
    fonte = _campanha(tmp_path, "ufes", "alns", "completas", "piloto_1", "piloto")
    plano = planejar(tmp_path)
    (fonte / "evidencia.bin").write_bytes(b"alterado")
    with pytest.raises(ValueError, match="Inventário diverge"):
        executar(tmp_path, plano)
    assert fonte.is_dir()
    (fonte / "evidencia.bin").write_bytes(b"original\r\n")
    (fonte / "em_uso.lock").write_text("ativo")
    with pytest.raises(ValueError, match="execução ativa"):
        planejar(tmp_path)


def test_bloqueio_isolado_permite_retomada(tmp_path, monkeypatch):
    _campanha(tmp_path, "ufes", "alns", "completas", "primeira", "sintonia")
    _campanha(tmp_path, "ufes", "brkga", "completas", "segunda", "piloto")
    mover = migracao_finalidades._mover

    def bloqueio(origem, destino):
        if origem.name == "primeira":
            raise PermissionError("pasta em uso")
        mover(origem, destino)

    monkeypatch.setattr(migracao_finalidades, "_mover", bloqueio)
    with pytest.raises(PermissionError, match="primeira"):
        executar(tmp_path)
    plano = planejar(tmp_path)
    assert [item["estado"] for item in plano["movimentos"]] == ["bloqueado", "verificado"]
    assert "concluido_em" not in plano
    monkeypatch.setattr(migracao_finalidades, "_mover", mover)
    assert all(item["estado"] == "verificado" for item in executar(tmp_path)["movimentos"])
