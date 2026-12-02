"""Integridade e recuperação do ZIP com registros sintéticos, sem executar buscas."""

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from zipfile import ZipFile

import pytest

from timetable.experiments import entrega_irace_ufes as entrega
from timetable.experiments import execucao_dedicada
from timetable.experiments.comparacao import sintonia
from timetable.experiments.comparacao.prazo import janela
from timetable.experiments.comparacao.sintonia import ARQUIVOS_RODADA
from timetable.experiments.persistencia import serializar_json, sha256_bytes

pytestmark = pytest.mark.rapido


def gravar(path, conteudo):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(conteudo if isinstance(conteudo, bytes) else serializar_json(conteudo))


@pytest.fixture
def fluxo(tmp_path, monkeypatch):
    controle = tmp_path / "outputs/controle"
    pastas = {m: tmp_path / "outputs" / m for m in ("alns", "brkga")}
    nome = "timetable/exemplo.py"
    gravar(tmp_path / nome, b"import sys\r\n")
    monkeypatch.setattr(entrega, "_fontes", lambda *_: {nome: tmp_path / nome})
    digest = hashlib.sha256((tmp_path / nome).read_bytes()).digest()
    codigo = {"commit": "1" * 40, "checkout_sha256": sha256_bytes(nome.encode() + b"\0" + digest)}
    compilacao = {"binario": "brkga_api.dll", "sha256": sha256_bytes(b"DLL"),
                  "patch_sha256": sha256_bytes(b"patch")}
    nativo = tmp_path / ".tmp/brkga_api"
    gravar(nativo / "brkga_api.dll", b"DLL")
    gravar(nativo / "adaptacoes.patch", b"patch")
    gravar(nativo / "compilacao.json", compilacao)
    gravar(controle / "fluxo.json", {"codigo": codigo, "compilacao_api": compilacao, "fontes": {}})
    return tmp_path, controle, pastas, tmp_path / "outputs/entrega.zip"


def registro_exemplo():
    return {"tipo": "execucao_brkga", "versao": 1, "orcamento": {"orcamento_completo": True},
            "tempos_s": {"total_contabilizado": 181.0},
            "contabilidade": {"limite_s": 180.0, "deslocamento_curva_s": 0.0},
            "depois": {"avaliacao": {"hard_ok": True, "objetivo": 12}, "solucao": {}},
            "brkga": {"eventos_melhoria": [
                {"tempo_s": 1, "objetivo": 14, "geracao": 3},
                {"tempo_s": 181, "objetivo": 12, "geracao": 5}]}}


def avaliacao(pasta, numero=1, identificador="c1"):
    manifesto = {"plano": {"seeds_irace": [10, 11]}, "entradas_sha256": {}}
    manifesto["sha256"] = entrega.identidade(manifesto)
    gravar(pasta / "sintonia/manifesto.json", manifesto)
    registro = registro_exemplo()
    base = pasta / f"sintonia/rodadas/r{numero:02d}/avaliacoes" / identificador
    arq = "tentativas/0001/registro.json"
    gravar(base / arq, registro)
    gravar(base / "conclusao.json", {
        "registro": arq, "registro_sha256": entrega.identidade(registro),
        "pedido": {"manifesto_sha256": manifesto["sha256"],
                   "tarefa": {"id": identificador, "instancia": "ALG", "seed": 13,
                              "rodada_irace": numero, "seed_irace": 9 + numero},
                   "configuracao": {"id": identificador, "parametros": {"p": 42}}}})
    return base, registro


def test_entrega_parcial_preserva_entradas_resultados_e_tempos(fluxo):
    raiz, controle, pastas, _ = fluxo
    base, _ = avaliacao(pastas["brkga"])
    extra = raiz / "dados/inicial.json"
    gravar(extra, b"original")
    gravar(base / ".registros.lock", b"0")
    pacote = entrega.empacotar(*fluxo, extras=(extra,))
    manifesto = entrega.verificar(pacote)
    assert manifesto["estado"] == "parcial"
    assert manifesto["metodos"]["brkga"]["execucoes_com_recibo"]["sintonia"] == 1
    with ZipFile(pacote) as zipado:
        assert zipado.read("dados/inicial.json") == extra.read_bytes()
        assert zipado.read(".tmp/brkga_api/brkga_api.dll") == b"DLL"
        assert zipado.read("timetable/exemplo.py") == b"import sys\r\n"
        assert not any(n.endswith(".lock") for n in zipado.namelist())
        linhas = list(csv.DictReader(io.StringIO(zipado.read(entrega.TABELA).decode("utf-8-sig"))))
        assert len(linhas) == 1
        assert (linhas[0]["rodada"], linhas[0]["fo_no_prazo"],
                linhas[0]["tempo_contabilizado_s"]) == ("r01", "14", "181.0")
    # A entrega verificada se mantém após uma falha no empacotamento seguinte.
    anterior = pacote.read_bytes()
    gravar(raiz / ".tmp/brkga_api/brkga_api.dll", b"outra DLL")
    with pytest.raises(ValueError, match="brkga_api.dll"):
        entrega.empacotar(*fluxo, extras=(extra,))
    assert pacote.read_bytes() == anterior
    assert json.loads((controle / "fluxo.json").read_bytes())["codigo"]["commit"] == "1" * 40


@pytest.fixture
def completa(fluxo):
    _, controle, pastas, _ = fluxo
    for pasta in pastas.values():
        _, registro = avaliacao(pasta)
        for nome in ["concluido.json", "selecao/resumo.json"]:
            gravar(pasta / nome, {})
        tarefa = {"id": "alg_c1", "configuracao": "c1", "instancia": "ALG", "seed": 15}
        selecao = {"entradas_sha256": {}, "tarefas": [tarefa]}
        selecao["sha256"] = entrega.identidade(selecao)
        gravar(pasta / "selecao/manifesto.json", selecao)
        tentativa = pasta / "selecao/tentativas/alg_c1/0001"
        gravar(tentativa / "resultados/registro.json", registro)
        gravar(tentativa / "conclusao.json", {
            "tarefa": tarefa, "manifesto_sha256": selecao["sha256"],
            "registro_sha256": entrega.identidade(registro)})
        sintonia = json.loads((pasta / "sintonia/manifesto.json").read_bytes())
        for i, seed in enumerate(sintonia["plano"]["seeds_irace"], 1):
            avaliacao(pasta, i)
            avaliacao(pasta, i, "c2")
            rodada = pasta / f"sintonia/rodadas/r{i:02d}"
            hashes = dict.fromkeys(ARQUIVOS_RODADA, sha256_bytes(b"simulado"))
            for nome in ARQUIVOS_RODADA:
                gravar(rodada / nome, b"simulado")
            orcamento = serializar_json({"solicitadas": 3, "realizadas": 2, "blockSize": 1})
            gravar(rodada / "orcamento_irace.json", orcamento)
            hashes["orcamento_irace.json"] = sha256_bytes(orcamento)
            gravar(rodada / "concluida.json", {
                "seed_irace": seed, "manifesto_sha256": sintonia["sha256"], "sha256": hashes})
    gravar(controle / "concluido.json", {})
    return fluxo


def test_entrega_completa_exige_recibos_e_rodadas(completa):
    _, controle, pastas, pacote = completa
    gravar(pastas["alns"] / "sintonia/verificacao_irace/r01/avaliacoes/c0/conclusao.json", {})
    entrega.empacotar(*completa)
    meta = entrega.verificar(pacote)
    assert meta["estado"] == "completa"
    assert meta["metodos"]["alns"]["execucoes_com_recibo"]["sintonia"] == 4
    (controle / "concluido.json").unlink()
    with pytest.raises(ValueError, match="entrega completa"):
        entrega.empacotar(*completa)


@pytest.mark.parametrize("falha", ["faltante", "outro_manifesto", "orcamento_ausente"])
def test_rodada_incompleta_conserva_resultados_validos_no_zip(completa, falha):
    _, _, pastas, pacote = completa
    rodada = pastas["alns"] / "sintonia/rodadas/r02"
    recibo = rodada / "avaliacoes/c1/conclusao.json"
    if falha == "faltante":
        recibo.unlink()
        avaliacao(pastas["alns"], 1, "extra_na_primeira")
    elif falha == "outro_manifesto":
        dados = json.loads(recibo.read_bytes())
        dados["pedido"]["manifesto_sha256"] = "f" * 64
        gravar(recibo, dados)
    else:
        (rodada / "orcamento_irace.json").unlink()
    entrega.empacotar(*completa)
    meta = entrega.verificar(pacote)
    assert meta["estado"] == "parcial" and meta["metodos"]["brkga"]["concluida"]
    alns = meta["metodos"]["alns"]
    assert alns["pendencias"] and not alns["rodadas"]["r02"]["conciliada"]
    assert alns["rodadas"]["r02"]["recibos_validos"] == (2 if falha == "orcamento_ausente" else 1)
    realizadas = None if falha == "orcamento_ausente" else 2
    assert alns["rodadas"]["r02"]["realizadas_irace"] == realizadas
    with ZipFile(pacote) as zipado:
        assert any(nome.endswith("r02/avaliacoes/c1/tentativas/0001/registro.json")
                   for nome in zipado.namelist())


def test_zip_reconhece_recibo_do_produtor_brkga_com_solver_simulado(fluxo, monkeypatch):
    raiz, _, pastas, pacote = fluxo
    corrida = pastas["brkga"] / "sintonia"
    plano = {"metodo": "brkga", "etapa": "sintonia", "seeds_irace": [10, 11],
             "espaco_parametros": "brkga_api_ufes_uma_chave", "instancias": ["ALG"],
             "particoes": {"treino": ["ALG"]}, "configuracoes": [{"parametros": {}}],
             "perfil_direto": {"dominio": [20, 92], "janela": janela(datetime.now(timezone.utc))}}
    manifesto = {"plano": plano, "entradas_sha256": {}, "codigo": {}}
    manifesto["sha256"] = entrega.identidade(manifesto)
    gravar(corrida / "manifesto.json", manifesto)
    parametros = raiz / "parametros.txt"
    gravar(parametros, b'populacao "" i (20, 100)\n')
    monkeypatch.setattr(sintonia, "arquivo_parametros", lambda _: parametros)
    monkeypatch.setattr(sintonia, "conferir", lambda _: manifesto)
    monkeypatch.setattr(execucao_dedicada, "vincular_worker", lambda: None)

    def solver_simulado(*args, codigo, destino):
        registro = registro_exemplo()
        gravar(destino / "registro.json", registro)
        return registro

    monkeypatch.setattr(sintonia, "executar", solver_simulado)
    sintonia.target([str(corrida), str(corrida / "rodadas/r02"), "1_1_13", "ALG", "13",
                     "populacao", "46"])
    entrega.empacotar(*fluxo)
    brkga = entrega.verificar(pacote)["metodos"]["brkga"]
    assert brkga["rodadas"]["r02"]["recibos_validos"] == 1 and not brkga["pendencias"]


def test_zip_alterado_com_crc_recalculado_e_recusado(fluxo):
    raiz, _, _, pacote = fluxo
    entrega.empacotar(*fluxo)
    alterado = raiz / "alterado.zip"
    with ZipFile(pacote) as entrada, ZipFile(alterado, "w") as saida:
        for nome in entrada.namelist():
            saida.writestr(nome, b"trocado" if nome == entrega.TABELA else entrada.read(nome))
    with pytest.raises(ValueError, match="SHA-256"):
        entrega.verificar(alterado)
