"""Atomicidade, integridade, identidade de tentativas e leitura do legado irace."""

import gzip
import json
import os
import shutil
import subprocess
import sys

import pytest

from timetable.experiments import irace_colecao as banco
from timetable.experiments import irace_resultados as resultados
from timetable.experiments.campanha import execucao_campanha
from timetable.experiments.fechamento import ler
from timetable.experiments.fechamento_historico import conferir_inatividade
from timetable.experiments.persistencia import serializar_json, sha256_bytes

pytestmark = pytest.mark.integracao


def registrar(pasta, seed=42, fo=35):
    return resultados.registrar_avaliacao(pasta, {
        "instancia": "toy.ctt", "instancia_sha256": "a" * 64, "seed_alns": seed,
        "config_id": "1", "instance_id": "1", "fo": fo, "factivel": True,
        "orcamento_completo": True, "elegivel": True,
    }, {"iters": 10}, {"nao_alocadas": 0, "alocacoes": [[seed]]},
        {"hard_ok": True, "objetivo": fo})


def test_transacao_reverte_grade_configuracao_e_avaliacao(tmp_path, monkeypatch):
    registrar(tmp_path)
    antes = resultados.resumir_avaliacoes(tmp_path)
    gravar = banco.gravar

    def falhar(db, tipo, chave, valor, **kwargs):
        if tipo == "avaliacoes":
            raise RuntimeError("worker interrompido")
        return gravar(db, tipo, chave, valor, **kwargs)

    monkeypatch.setattr(banco, "gravar", falhar)
    with pytest.raises(RuntimeError, match="interrompido"):
        registrar(tmp_path, seed=1, fo=0)
    assert resultados.resumir_avaliacoes(tmp_path) == antes
    assert banco.carregar_melhor(tmp_path, "a" * 64)["solucao"]["alocacoes"] == [[42]]


def test_morte_de_worker_libera_transacao_sem_perder_dados(tmp_path):
    registrar(tmp_path)
    script = (
        "import os,sys; from pathlib import Path; "
        "from timetable.experiments.irace_colecao import transacao,gravar; "
        "ctx=transacao(Path(sys.argv[1]),escrita=True); db=ctx.__enter__(); "
        "gravar(db,'avaliacoes','interrompida',{}); os._exit(7)"
    )
    proc = subprocess.run([sys.executable, "-c", script, str(tmp_path)], timeout=30)
    assert proc.returncode == 7
    registrar(tmp_path, seed=43)
    assert len(resultados.listar_avaliacoes(tmp_path)) == 2


def test_hash_de_item_adulterado_e_recusado(tmp_path):
    registrar(tmp_path)
    with banco.transacao(tmp_path, escrita=True) as db:
        db.execute("UPDATE irace_itens SET dados=? WHERE tipo='melhores'",
                   (gzip.compress(b'{}'),))
    with pytest.raises(ValueError, match="Hash divergente"):
        banco.carregar_melhor(tmp_path, "a" * 64)


def test_configuracao_compartilhada_com_sequencia_json(tmp_path):
    r = {"instancia": "toy.ctt", "instancia_sha256": "a" * 64, "seed_alns": 42,
         "config_id": "1", "instance_id": "1", "fo": 35, "factivel": True,
         "orcamento_completo": True, "elegivel": True}
    for _ in range(2):
        resultados.registrar_avaliacao(tmp_path, r, {"operadores": ("a", "b")},
                                      {"nao_alocadas": 0}, {"hard_ok": True, "objetivo": 35})
    assert resultados.resumir_avaliacoes(tmp_path)["avaliacoes"] == 2


def test_identificador_do_teste_de_elites_nao_contamina_campeao_do_treino(tmp_path):
    registrar(tmp_path)
    r = {"instancia": "toy.ctt", "instancia_sha256": "a" * 64, "seed_alns": 42,
         "config_id": "1", "instance_id": "1t", "fo": 0, "factivel": True,
         "orcamento_completo": True, "elegivel": True}
    resultados.registrar_avaliacao(tmp_path, r, {"iters": 10}, {"nao_alocadas": 0},
                                  {"hard_ok": True, "objetivo": 0})
    resumo = resultados.resumir_rodada(tmp_path)
    assert resumo["avaliacoes"] == resumo["avaliacoes_teste"] == 1
    assert resumo["melhores"]["a" * 64]["fo"] == 35
    assert resultados.listar_avaliacoes(tmp_path)[1]["instance_id"] == "1t"
    with banco.transacao(tmp_path) as db:
        assert banco.ler_item(db, "melhores_teste", "a" * 64)["registro"]["fo"] == 0


def test_metadados_avisos_resumos_e_tentativas_ficam_no_banco(tmp_path):
    for tentativa in (1, 2):
        pasta = tmp_path if tentativa == 1 else tmp_path / "tentativa_02"
        banco.gravar_metadado(pasta / "rodada.json", {"rodada": 3, "tentativa": tentativa},
                             exclusivo=True)
        with execucao_campanha(pasta, irace=True):
            with pytest.raises(ValueError, match="ativo"):
                conferir_inatividade(pasta)
            registrar(pasta)
            banco.registrar_aviso(pasta, "aviso.log", "diagnóstico\n")
            banco.registrar_aviso(pasta, "aviso.log", "não duplicar\n")
            resultados.compactar_avaliacoes(pasta)
            banco.gravar_metadado(pasta / "resultado_irace.json", {"avaliacoes": 1})
        assert ler(pasta / "execucao.json")["estado"] == "concluida"
        assert banco.contar_avisos(pasta, "aviso.log") == 1
        assert resultados.listar_avaliacoes(pasta)[0]["tentativa"] == tentativa
        assert resultados.listar_avaliacoes(pasta)[0]["rodada"] == 3
        assert sorted(p.name for p in pasta.iterdir() if p.is_file()) == ["colecao.sqlite3"]
    assert resultados.resumir_rodada(tmp_path)["avaliacoes"] == 2


def test_leitura_legada_nao_converte_nem_reescreve(tmp_path):
    params = {"iters": 10}
    sha = sha256_bytes(serializar_json(params))
    (tmp_path / "configuracoes.jsonl.gz").write_bytes(gzip.compress(serializar_json({
        "sha256": sha, "parametros": params,
    }) + b"\n"))
    (tmp_path / "resultados.jsonl.gz").write_bytes(gzip.compress(serializar_json({
        "instancia": "toy.ctt", "instancia_sha256": "a" * 64, "elegivel": False,
    }) + b"\n"))
    (tmp_path / "execucao.json").write_text(json.dumps({"estado": "falhou"}))
    antes = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert resultados.resumir_avaliacoes(tmp_path)["inelegiveis"] == 1
    assert resultados.carregar_parametros(tmp_path, sha) == params
    assert ler(tmp_path / "execucao.json")["estado"] == "falhou"
    with pytest.raises(ValueError, match="legada"):
        registrar(tmp_path)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == antes


def test_racing_real_grava_tres_arquivos_e_resumos_verificaveis(repositorio):
    rscript = shutil.which("Rscript")
    if rscript is None:
        pytest.skip("Integração exige Rscript com irace")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("TT_", "TIMETABLE_"))}
    env.update(PYTHONHASHSEED="0", PYTHONUTF8="1")
    # As 300 chamadas incluem a abertura de processos Python/R no Windows.
    # Este prazo protege o teste; o orçamento do racing continua em 300 chamadas.
    proc = subprocess.run([
        sys.executable, "-m", "timetable.experiments.irace_campanha", "--teste",
        "--cenario", "smoke_toy", "--iters", "2", "--tempo", "60",
        "--max-experiments", "300", "--parallel", "4", "--seed", "2001",
        "--rscript", rscript,
    ], cwd=repositorio, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    falha = repositorio / ".tmp/testes/ufes/alns/diagnostico/falha/campanha/rodada_01/irace.stdout.log"
    detalhe = falha.read_text(encoding="utf-8")[-8000:] if falha.exists() else ""
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr + detalhe
    pasta = repositorio / ".tmp/testes/ufes/alns/diagnostico/atual/campanha/rodada_01"
    assert sorted(p.name for p in pasta.iterdir()) == [
        "colecao.sqlite3", "irace.Rdata", "irace.stdout.log",
    ]
    meta = ler(pasta / "rodada.json")
    assert meta["rodada"] == meta["tentativa"] == 1
    resumo = ler(pasta / "resultado_irace.json")
    assert resumo["elegivel"] and resumo["avisos_orcamento"] == 0
    assert resumo["captura"] == resultados.resumir_rodada(pasta)
    assert resumo["captura"]["avaliacoes"] >= int(resumo["avaliacoes"]) >= 1
    assert ler(pasta / "execucao.json")["estado"] == "concluida"
    assert {r["tentativa"] for r in resultados.listar_avaliacoes(pasta)} == {1}
