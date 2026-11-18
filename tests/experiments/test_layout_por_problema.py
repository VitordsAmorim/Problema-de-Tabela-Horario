"""Verifica migração e aliases dos resultados sem perda ou sobrescrita de evidências."""
import pytest

from timetable.experiments.armazenamento import area_teste, caminho_teste
from timetable.experiments.catalogo import (
    caminho_output,
    encerrar_campanha,
    iniciar_campanha,
    registrar_tarefa,
)
from timetable.experiments.legado.migracao_outputs import executar, planejar

pytestmark = pytest.mark.rapido


def test_migracao_sem_origens_nao_recria_inventario(tmp_path):
    with pytest.raises(ValueError, match="Nenhuma campanha"):
        executar(tmp_path)
    assert not (tmp_path / "outputs/migracao_layout_20260918.json").exists()


@pytest.mark.parametrize("problema,metodo,pasta", [
    ("ufes", "alns", "ufes/alns"), ("ufes", "brkga", "ufes/brkga"),
    ("ufes", "cplex", "ufes/cplex"), ("ufes", "milp", "ufes/milp"),
    ("itc", "alns", "itc/alns"),
    ("itc2007_cbctt", "brkga", "itc/brkga"),
    ("ufes", "construtivo", "ufes/solucoes_construtivas"),
])
def test_layout_e_alias_apos_promocao(tmp_path, problema, metodo, pasta):
    campanha = iniciar_campanha(tmp_path, "controle", problema=problema, algoritmo=metodo,
                                tarefas=[{"id": "a"}])
    assert campanha == tmp_path / "outputs" / pasta / "campanhas/controle"
    (campanha / "evidencia").write_bytes(b"original\r\n")
    registrar_tarefa(campanha, "a", valido=True)
    final = encerrar_campanha(tmp_path, campanha)
    assert caminho_output(campanha / "evidencia", raiz=tmp_path) == final / "evidencia"
    antigo = f"outputs/completas/{problema}/{metodo}/controle/evidencia"
    assert caminho_output(antigo, raiz=tmp_path) == final / "evidencia"
    with area_teste(tmp_path, problema=problema, algoritmo=metodo) as teste:
        assert teste == tmp_path / "outputs" / pasta / "testes/em_execucao"
    assert caminho_teste(tmp_path, problema=problema, algoritmo=metodo).is_dir()


def test_migracao_integral_preserva_manifesto_e_alias(tmp_path):
    caminhos = [
        "outputs/completas/ufes/alns/campanha",
        "outputs/parciais/itc2007_cbctt/brkga/campanha",
        "outputs/iniciais/ufes/producao",
        "outputs/testes/ufes/construtivo/sanidade",
    ]
    for caminho in caminhos:
        origem = tmp_path / caminho
        origem.mkdir(parents=True)
        (origem / "manifesto.json").write_bytes(b'{"caminho":"historico"}\r\n')
    plano = planejar(tmp_path)
    assert len(plano["movimentos"]) == 4
    executar(tmp_path, plano)
    executar(tmp_path)
    for item in plano["movimentos"]:
        assert not (tmp_path / item["origem"]).exists()
        destino = tmp_path / item["destino"] / "manifesto.json"
        assert caminho_output(item["origem"] + "/manifesto.json", raiz=tmp_path) == destino
        assert destino.read_bytes() == b'{"caminho":"historico"}\r\n'


def test_recusa_alteracao_e_destino_ocupado(tmp_path):
    origem = tmp_path / "outputs/completas/ufes/alns/campanha"
    origem.mkdir(parents=True)
    (origem / "dado").write_text("antes")
    plano = planejar(tmp_path)
    (origem / "dado").write_text("depois")
    with pytest.raises(ValueError, match="diverge"):
        executar(tmp_path, plano)
    destino = tmp_path / "outputs/ufes/alns/completas/campanha"
    destino.mkdir(parents=True)
    with pytest.raises(FileExistsError):
        planejar(tmp_path)
    assert (origem / "dado").read_text() == "depois"


def test_recusa_plano_fora_da_raiz_e_slot_ativo(tmp_path):
    origem = tmp_path / "outputs/testes/ufes/alns/sanidade"
    origem.mkdir(parents=True)
    (origem / "em_uso.lock").write_text("123")
    with pytest.raises(ValueError, match="lock"):
        planejar(tmp_path)
    (origem / "em_uso.lock").unlink()
    plano = planejar(tmp_path)
    plano["movimentos"][0]["destino"] = "../fora"
    with pytest.raises(ValueError):
        executar(tmp_path, plano)
    assert origem.exists()


def test_diagnostico_preserva_conclusao_quando_retorna_erro(tmp_path):
    from timetable.experiments.armazenamento import executar_diagnostico

    def sucesso(pasta):
        (pasta / "resultado").write_text("bom")
        return 0

    assert executar_diagnostico(tmp_path, "diagnostico", sucesso) == 0
    assert executar_diagnostico(tmp_path, "diagnostico", lambda pasta: 2) == 2
    base = caminho_teste(tmp_path, "diagnostico")
    assert (base / "atual/resultado").read_text() == "bom"
    assert (base / "falha/estado.json").is_file()
