"""Caminhos estáveis, migração sem perda e isolamento dos testes de ferramentas."""

import hashlib
import json

import pytest

from timetable.experiments.armazenamento import area_teste, caminho_teste
from timetable.experiments.catalogo import (
    caminho_output,
    encerrar_campanha,
    iniciar_campanha,
    reabrir_campanha,
    registrar_tarefa,
)
from timetable.experiments.layout import executar, planejar

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("problema,algoritmo", [("ufes", "alns"), ("ufes", "brkga"),
                                              ("itc", "alns"), ("itc", "brkga")])
def test_irace_conserva_caminho_nos_estados(tmp_path, problema, algoritmo):
    pasta = iniciar_campanha(tmp_path, "corrida", problema=problema, algoritmo=algoritmo,
                             finalidade="sintonia", tarefas=[{"id": "1"}])
    assert pasta == tmp_path / "outputs" / problema / algoritmo / "irace/corrida"
    assert encerrar_campanha(tmp_path, pasta) == pasta
    assert json.loads((pasta / "estado.json").read_bytes())["estado"] == "parcial"
    assert reabrir_campanha(tmp_path, pasta) == pasta
    registrar_tarefa(pasta, "1", valido=True)
    assert encerrar_campanha(tmp_path, pasta) == pasta
    assert json.loads((pasta / "estado.json").read_bytes())["estado"] == "completa"


def test_ferramenta_nao_substitui_resultado_do_usuario(tmp_path):
    with area_teste(tmp_path, "alns") as pasta:
        (pasta / "cientifico").write_bytes(b"preservar")
    for categoria in ("pytest", "diagnostico", "irace_check"):
        with area_teste(tmp_path, categoria) as pasta:
            assert pasta.is_relative_to(tmp_path / ".tmp")
    with area_teste(tmp_path, "alns", interno=True) as pasta:
        assert pasta.is_relative_to(tmp_path / ".tmp")
    assert (caminho_teste(tmp_path, "alns") / "atual/cientifico").read_bytes() == b"preservar"


def test_migracao_preserva_todos_bytes_e_aliases(tmp_path):
    arquivos = {
        ".tmp/testes/ufes/alns/sanidade/atual/resultados/colecao.sqlite3": b"sqlite",
        "outputs/ufes/iniciais/producao/construtivos/manifesto.json": b'{"antigo":1}\r\n',
        "outputs/ufes/brkga/completas/pilotos/piloto/manifesto.json": b"congelado\r\n",
        "outputs/ufes/alns/parciais/sintonia/irace/manifesto.json": b"irace",
        "outputs/arquivo/pacote.zip": b"arquivo imutavel",
    }
    for nome, conteudo in arquivos.items():
        path = tmp_path / nome
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(conteudo)
    plano = planejar(tmp_path)
    executar(tmp_path, plano)
    assert planejar(tmp_path) == []
    for nome, conteudo in arquivos.items():
        assert not (tmp_path / nome).exists()
        assert caminho_output(nome, raiz=tmp_path).read_bytes() == conteudo


def test_colecao_no_slot_atual_tem_precedencia_sobre_alias_historico(tmp_path):
    atual = tmp_path / ".tmp/testes/ufes/alns/sanidade/atual/resultados"
    migrada = tmp_path / "outputs/ufes/alns/testes/atual/resultados"
    for base in (atual, migrada):
        base.mkdir(parents=True)
        (base / "colecao.sqlite3").write_bytes(b"colecao presente")
    logico = atual / "toy_UFES/seed42.json"
    assert not logico.exists()
    assert caminho_output(logico, raiz=tmp_path) == logico
    (atual / "colecao.sqlite3").unlink()
    assert caminho_output(logico, raiz=tmp_path) == migrada / "toy_UFES/seed42.json"


@pytest.mark.parametrize("estado", ["em_execucao", "atual", "falha"])
def test_inicial_virtual_local_prevalece_e_alias_migrado_continua_legivel(
    tmp_path, monkeypatch, estado,
):
    from timetable.experiments import catalogo, revisoes
    from timetable.experiments.iniciais import resolver_inicial

    monkeypatch.setattr(revisoes, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(catalogo, "caminho_output", lambda p: caminho_output(p, raiz=tmp_path))
    atual = tmp_path / f".tmp/testes/ufes/alns/sanidade/{estado}/construtivos"
    migrada = tmp_path / f"outputs/ufes/alns/testes/{estado}/construtivos"
    origens = []
    for indice, base in enumerate((atual, migrada)):
        origem = tmp_path / f"outputs/ufes/solucoes_construtivas/objetos/{indice}.json"
        origem.parent.mkdir(parents=True, exist_ok=True)
        origem.write_bytes(f'{{"origem": {indice}}}'.encode())
        base.mkdir(parents=True)
        (base / "manifesto.json").write_text(json.dumps({
            "tipo": "iniciais_citaveis", "versao": 2, "iniciais": {"toy_UFES": {
                "arquivo": "toy_UFES/melhor.json",
                "origem": origem.relative_to(tmp_path).as_posix(),
                "sha256": hashlib.sha256(origem.read_bytes()).hexdigest(),
            }},
        }), encoding="utf-8")
        origens.append(origem)
    virtual = atual / "toy_UFES/melhor.json"
    assert not virtual.exists()
    assert caminho_output(virtual, raiz=tmp_path) == virtual
    assert resolver_inicial(virtual) == origens[0]
    with pytest.raises(ValueError, match="Inicial não declarada"):
        resolver_inicial(atual / "nao_declarada/melhor.json")
    origens[0].write_bytes(b"alterada")
    with pytest.raises(ValueError, match="Hash da inicial compartilhada divergente"):
        resolver_inicial(virtual)
    (atual / "manifesto.json").unlink()
    assert caminho_output(virtual, raiz=tmp_path) == migrada / "toy_UFES/melhor.json"
    assert resolver_inicial(virtual) == origens[1]


@pytest.mark.parametrize("alteracao", ["conteudo", "destino", "lock", "estado", "plano"])
def test_migracao_recusa_perda_antes_de_mover(tmp_path, alteracao):
    origem = tmp_path / ".tmp/testes/ufes/alns/sanidade"
    origem.mkdir(parents=True)
    dado = origem / "resultado"
    dado.write_bytes(b"original")
    plano = planejar(tmp_path)
    if alteracao == "conteudo":
        dado.write_bytes(b"alterado")
    elif alteracao == "destino":
        (tmp_path / plano[0]["destino"]).mkdir(parents=True)
    elif alteracao == "lock":
        (origem / "em_uso.lock").touch()
    elif alteracao == "estado":
        (origem / "estado.json").write_text('{"estado":"em_andamento"}')
    else:
        plano[0]["destino"] = "../externo"
    with pytest.raises((ValueError, FileExistsError)):
        executar(tmp_path, plano)
    assert dado.exists()


def test_classificacao_do_piloto_historico_sobrevive_sem_reescrever_catalogo(tmp_path):
    import csv

    from timetable.experiments.catalogo import gerar_indice

    pasta = iniciar_campanha(tmp_path, "brkga_20260922_ALG_20232", algoritmo="brkga",
                             tarefas=[{"id": "1"}], finalidade="avaliacao_final")
    original = (pasta / "catalogo.json").read_bytes()
    registrar_tarefa(pasta, "1", valido=True)
    encerrar_campanha(tmp_path, pasta)
    with gerar_indice(tmp_path).open(encoding="utf-8", newline="") as arquivo:
        linha, = csv.DictReader(arquivo)
    assert linha["finalidade"] == "piloto"
    assert (pasta / "catalogo.json").read_bytes() == original


def test_acervo_itc_conserva_problema_ao_publicar_de_backup(tmp_path):
    from timetable.experiments.acervo import copiar, indexar, publicar
    from timetable.experiments.fechamento import fechar_campanha

    pasta = iniciar_campanha(tmp_path, "itc_historico", problema="itc", tarefas=[{"id": "1"}])
    registrar_tarefa(pasta, "1", valido=True)
    encerrar_campanha(tmp_path, pasta)
    pacote, _ = fechar_campanha(pasta, raiz=tmp_path, historica="Teste de preservação",
                                processos_conferidos=True)
    assert pacote.parent == tmp_path / "outputs/acervo/itc"
    backup = copiar(pacote, tmp_path / "backup")
    destino = publicar(backup, ["catalogo.json"], raiz=tmp_path)
    assert destino == tmp_path / "outputs/acervo/itc/derivados/itc_historico"
    indice = json.loads(indexar(raiz=tmp_path).read_bytes())
    assert indice["pacotes"][0]["pacote"] == "outputs/acervo/itc/itc_historico.zip"


def test_piloto_completo_recusado_pelo_estado_sem_depender_da_pasta(tmp_path, monkeypatch):
    from tuning.irace.bin import piloto_parametros as piloto

    pasta = iniciar_campanha(tmp_path, "piloto", tarefas=[{"id": "1"}], finalidade="piloto")
    registrar_tarefa(pasta, "1", valido=True)
    encerrar_campanha(tmp_path, pasta)
    monkeypatch.setattr(piloto, "validar_plano", lambda _: {})
    monkeypatch.setattr(piloto, "relancar", lambda *a, **kw: None)
    with pytest.raises(ValueError, match="Piloto completo"):
        piloto.executar(pasta)


@pytest.mark.parametrize("categoria", ["alns", "brkga", "cplex", "milp"])
def test_categoria_do_metodo_seleciona_seu_proprio_slot(tmp_path, categoria):
    assert caminho_teste(tmp_path, categoria) == tmp_path / "outputs/ufes" / categoria / "testes"


def test_layout_sem_finalidade_nao_confunde_resultados_com_campanha(tmp_path):
    original = tmp_path / "outputs/ufes/alns/completas/antiga/resultados/dado"
    original.parent.mkdir(parents=True)
    original.write_bytes(b"preservar")
    with pytest.raises(ValueError, match="migração histórica"):
        planejar(tmp_path)
    assert original.read_bytes() == b"preservar"
    assert not (tmp_path / "outputs/ufes/alns/campanhas/resultados").exists()
