"""Verifica estados, retomada, integridade e organização das campanhas no catálogo."""
import csv
import hashlib
import json

import pytest

from timetable.experiments.armazenamento import area_teste, caminho_teste
from timetable.experiments.catalogo import (
    caminho_output,
    encerrar_campanha,
    gerar_indice,
    iniciar_campanha,
    reabrir_campanha,
    registrar_campanha,
    registrar_tarefa,
    resolver_campanha,
    resumo_campanha,
)
from timetable.experiments.legado.migracao_nominal import (
    cadastrar_legado,
    executar_migracao,
    planejar_migracao,
)

pytestmark = pytest.mark.rapido


def test_matriz_persiste_falhas_retomada_e_factibilidade_independente(tmp_path):
    pasta = iniciar_campanha(tmp_path, "dez_rodadas", tarefas=[
        {"id": str(i), "instancia": "toy", "seed": i} for i in range(1, 11)
    ])
    registrar_tarefa(pasta, "1", valido=True, factivel=False, fo=0)
    registrar_tarefa(pasta, "2", estado="falhou", valido=False, motivo="corte")
    parcial = encerrar_campanha(tmp_path, pasta, motivo="interrupção planejada")
    assert parcial.relative_to(tmp_path).as_posix().startswith("outputs/ufes/alns/campanhas/")
    assert resumo_campanha(parcial)["concluidas"] == 1
    assert resumo_campanha(parcial)["melhor_fo"] == {}
    pasta = reabrir_campanha(tmp_path, parcial)
    for i in range(2, 11):
        registrar_tarefa(pasta, str(i), valido=True, factivel=True, fo=i)
    completa = encerrar_campanha(tmp_path, pasta)
    assert completa.relative_to(tmp_path).as_posix().startswith("outputs/ufes/alns/campanhas/")
    assert resumo_campanha(completa)["melhor_fo"] == {"toy/padrao": 2}
    with pytest.raises(ValueError, match="completa"):
        reabrir_campanha(tmp_path, completa)


def test_orcamento_cortado_impede_promocao_sem_descartar_resultado(tmp_path):
    pasta = iniciar_campanha(tmp_path, "orcamento", tarefas=[{"id": "1"}])
    registrar_tarefa(pasta, "1", valido=False, factivel=True, fo=10,
                     motivo="Orçamento não concluído")
    destino = encerrar_campanha(tmp_path, pasta)
    assert resumo_campanha(destino)["concluidas"] == 1
    assert resumo_campanha(destino)["validas"] == 0
    assert json.loads((destino / "estado.json").read_text())["tarefas"]["1"]["fo"] == 10


def test_plano_nao_muda_e_campanha_nao_duplica(tmp_path):
    pasta = iniciar_campanha(tmp_path, "campanha", tarefas=[{"id": "1"}])
    with pytest.raises(ValueError, match="congelado"):
        registrar_campanha(pasta, tarefas=[{"id": "2"}])
    registrar_tarefa(pasta, "1", valido=True, factivel=True, fo=5)
    encerrar_campanha(tmp_path, pasta)
    with pytest.raises(FileExistsError):
        iniciar_campanha(tmp_path, "campanha", tarefas=[{"id": "1"}])


def test_tarefa_ativa_nao_pode_ser_movida(tmp_path):
    pasta = iniciar_campanha(tmp_path, "ativa", tarefas=[{"id": "1"}])
    registrar_tarefa(pasta, "1", estado="em_execucao", valido=False)
    with pytest.raises(ValueError, match="execução"):
        encerrar_campanha(tmp_path, pasta)
    with pytest.raises(ValueError, match="execução"):
        reabrir_campanha(tmp_path, pasta)


def test_promocao_repete_bloqueio_transitorio_windows(tmp_path, monkeypatch):
    from pathlib import Path

    from timetable.experiments import catalogo

    pasta = iniciar_campanha(tmp_path, "transitorio", tarefas=[{"id": "1"}])
    registrar_tarefa(pasta, "1", valido=True)
    original = Path.rename
    chamadas = []

    def ocupado(self, destino):
        chamadas.append(self)
        if len(chamadas) == 1:
            erro = PermissionError("indexador ocupou a pasta")
            erro.winerror = 5
            raise erro
        return original(self, destino)

    monkeypatch.setattr(Path, "rename", ocupado)
    monkeypatch.setattr(catalogo.time, "sleep", lambda _: None)
    final = encerrar_campanha(tmp_path, pasta)
    assert final == pasta and not chamadas


@pytest.mark.parametrize("problema,algoritmo", [
    ("ufes", "alns"), ("ufes", "brkga"), ("ufes", "cplex"), ("ufes", "milp"),
    ("itc2007_cbctt", "alns"), ("itc2007_cbctt", "brkga"),
])
def test_catalogo_independe_do_solver_implementado(tmp_path, problema, algoritmo):
    pasta = iniciar_campanha(tmp_path, "futuro", problema=problema, algoritmo=algoritmo,
                             tarefas=[{"id": "a"}])
    assert pasta.parent.name == "campanhas"
    assert pasta.parents[1].name == ("solucoes_construtivas" if algoritmo == "construtivo" else algoritmo)
    assert pasta.parents[2].name == ("itc" if problema == "itc2007_cbctt" else problema)


def test_nao_inventa_cplex_itc(tmp_path):
    with pytest.raises(ValueError, match="não previsto"):
        iniciar_campanha(tmp_path, "futuro", problema="itc2007_cbctt", algoritmo="cplex",
                         tarefas=[{"id": "a"}])


def test_indice_agrupa_fo_por_instancia_e_grupo(tmp_path):
    pasta = iniciar_campanha(tmp_path, "comparacao", tarefas=[
        {"id": "a", "instancia": "A", "grupo": "x"},
        {"id": "b", "instancia": "B", "grupo": "x"},
        {"id": "c", "instancia": "A", "grupo": "y"},
    ])
    for id_tarefa, fo in (("a", 10), ("b", 5), ("c", 20)):
        registrar_tarefa(pasta, id_tarefa, valido=True, factivel=True, fo=fo)
    encerrar_campanha(tmp_path, pasta)
    with gerar_indice(tmp_path).open(encoding="utf-8", newline="") as arquivo:
        linha, = csv.DictReader(arquivo)
    assert json.loads(linha["melhor_fo_por_instancia_grupo"]) == {
        "A/x": 10, "A/y": 20, "B/x": 5,
    }


def test_temporario_orfao_nao_bloqueia_estado_e_indice(tmp_path):
    pasta = iniciar_campanha(tmp_path, "orfao", tarefas=[{"id": "1"}])
    (pasta / "estado.json.tmp").write_text("gravação interrompida")
    (tmp_path / "outputs/indice.csv.tmp").write_text("gravação interrompida")
    registrar_tarefa(pasta, "1", valido=True)
    final = encerrar_campanha(tmp_path, pasta)
    assert resumo_campanha(final)["completa"]
    assert gerar_indice(tmp_path).is_file()


def test_indice_duas_campanhas_concorrentes(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    pastas = [iniciar_campanha(tmp_path, nome, tarefas=[{"id": "1"}])
              for nome in ("primeira", "segunda")]
    for pasta in pastas:
        registrar_tarefa(pasta, "1", valido=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        finais = list(pool.map(lambda pasta: encerrar_campanha(tmp_path, pasta), pastas))
    assert all(p.is_dir() for p in finais)
    assert not (tmp_path / "outputs/indice.csv").exists()
    assert not (tmp_path / "outputs/.indice.lock").exists()
    gerar_indice(tmp_path)
    with (tmp_path / "outputs/indice.csv").open(encoding="utf-8", newline="") as arquivo:
        assert {r["campanha"] for r in csv.DictReader(arquivo)} == {"primeira", "segunda"}


def test_teste_reutiliza_categoria_e_mantem_ultima_falha(tmp_path):
    for categoria in ("experimento_1", "curiosidade_2", "irace_3"):
        with area_teste(tmp_path, categoria) as pasta:
            (pasta / "dado.txt").write_text(categoria)
    base = caminho_teste(tmp_path, "diagnostico")
    assert (base / "atual/dado.txt").read_text() == "irace_3"
    with pytest.raises(ValueError):
        with area_teste(tmp_path, "diagnostico"):
            raise ValueError("última falha")
    with area_teste(tmp_path, "diagnostico") as pasta:
        (pasta / "novo").touch()
    assert (base / "falha/estado.json").is_file()
    assert sorted(p.name for p in base.iterdir()) == ["atual", "falha", "politica.json"]


def test_migracao_preserva_bytes_e_idempotente(tmp_path):
    origem = tmp_path / "outputs/campanhas/irace_final_vix_01"
    origem.mkdir(parents=True)
    bytes_originais = b'{"foo": 1}\r\n'
    (origem / "manifesto.json").write_bytes(bytes_originais)
    plano = planejar_migracao(tmp_path)
    executar_migracao(tmp_path, plano)
    destino = resolver_campanha(tmp_path, "irace_final_vix_01")
    assert (destino / "manifesto.json").read_bytes() == bytes_originais
    assert caminho_output(origem / "manifesto.json", raiz=tmp_path) == destino / "manifesto.json"
    (destino / "catalogo.json").write_text("{}")
    executar_migracao(tmp_path)
    assert (destino / "manifesto.json").read_bytes() == bytes_originais


def test_alias_legado_acompanha_campanha_reaberta(tmp_path):
    pasta = iniciar_campanha(tmp_path, "irace_oficial_2400", tarefas=[{"id": "1"}])
    arquivo = pasta / "evidencia.json"
    arquivo.write_text("preservar")
    antigo = "outputs/campanhas/irace_oficial_2400/evidencia.json"
    assert caminho_output(antigo, raiz=tmp_path) == arquivo
    final = encerrar_campanha(tmp_path, pasta)
    assert caminho_output(antigo, raiz=tmp_path) == final / "evidencia.json"


def test_migracao_recusa_origem_modificada_sem_mover(tmp_path):
    origem = tmp_path / "outputs/campanhas/irace_final_vix_01"
    origem.mkdir(parents=True)
    (origem / "manifesto.json").write_text("antes")
    plano = planejar_migracao(tmp_path)
    (origem / "manifesto.json").write_text("depois")
    with pytest.raises(ValueError, match="mudou"):
        executar_migracao(tmp_path, plano)
    assert origem.exists()


def test_migracao_recusa_sobrescrita(tmp_path):
    origem = tmp_path / "outputs/campanhas/irace_final_vix_01"
    origem.mkdir(parents=True)
    destino = tmp_path / "outputs/completas/ufes/alns/irace_final_vix_01"
    destino.mkdir(parents=True)
    (destino / "original").write_text("não apagar")
    with pytest.raises(FileExistsError):
        planejar_migracao(tmp_path)
    assert (destino / "original").read_text() == "não apagar"


def test_legado_preserva_manifesto_e_registra_interrupcao_e_avisos(tmp_path):
    pasta = tmp_path / "outputs/ufes/alns/campanhas/legado"
    rodada = pasta / "rodada_01"
    rodada.mkdir(parents=True)
    original = b'{"protocolo": {"rodadas": 2}}\r\n'
    (pasta / "manifesto.json").write_bytes(original)
    (rodada / "execucao.json").write_text('{"estado":"concluida"}')
    (rodada / "irace.Rdata").write_bytes(b"rdata")
    (rodada / "resultado_irace.json").write_text(json.dumps({
        "rdata_sha256": hashlib.sha256(b"rdata").hexdigest(), "avisos_orcamento": 6,
    }))
    outra = pasta / "rodada_02"
    outra.mkdir()
    (outra / "execucao.json").write_text('{"estado":"em_execucao"}')
    cadastrar_legado(pasta, motivo="processos conferidos")
    assert (pasta / "manifesto.json").read_bytes() == original
    estado = json.loads((pasta / "estado.json").read_text())
    assert estado["tarefas"]["rodada_01"]["avisos_orcamento"] == 6
    assert estado["tarefas"]["rodada_02"]["estado"] == "interrompida"
    assert estado["tarefas"]["rodada_02"]["estado_historico"] == "em_execucao"
