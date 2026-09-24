"""Persistência concorrente e seleção das grades originais do racing."""
import gzip
import json
import multiprocessing
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from timetable.experiments.irace_resultados import (
    compactar_avaliacoes,
    registrar_avaliacao,
    resumir_avaliacoes,
    resumir_rodada,
)

pytestmark = pytest.mark.integracao


def _registrar(args):
    pasta, seed, fo, factivel, completo = args
    registro = {
        "instancia": "toy.ctt", "instancia_sha256": "a" * 64,
        "seed_alns": seed, "config_id": "1", "instance_id": "1", "fo": fo,
        "factivel": factivel, "orcamento_completo": completo, "elegivel": True,
    }
    return registrar_avaliacao(Path(pasta), registro, {"iters": 10},
                              {"nao_alocadas": 0, "alocacoes": [[seed]]},
                              {"hard_ok": factivel, "objetivo": fo})


def _melhor(pasta):
    return next(iter(json.loads((pasta / "solucoes.json").read_bytes()).values()))


def test_melhor_exige_factivel_e_orcamento_completo(tmp_path):
    assert _registrar((tmp_path, 42, 35, True, True))
    assert not _registrar((tmp_path, 1, 0, False, True))
    assert not _registrar((tmp_path, 2, 0, True, False))
    assert _melhor(tmp_path)["registro"]["fo"] == 35
    resumo = resumir_avaliacoes(tmp_path)
    assert resumo["avaliacoes"] == 3
    assert resumo["elegiveis"] == 1
    assert resumo["inelegiveis"] == 2
    assert len((tmp_path / "configuracoes.jsonl").read_text().splitlines()) == 1


def test_processos_concorrentes_preservam_tabela_e_desempate(tmp_path):
    args = [(str(tmp_path), seed, 35, True, True) for seed in range(12, 0, -1)]
    with multiprocessing.get_context("spawn").Pool(4) as pool:
        pool.map(_registrar, args)
    linhas = [json.loads(s) for s in (tmp_path / "resultados.jsonl").read_text().splitlines()]
    assert sorted(r["seed_alns"] for r in linhas) == list(range(1, 13))
    assert _melhor(tmp_path)["solucao"]["alocacoes"] == [[1]]
    assert len([p for p in tmp_path.rglob("*") if p.is_file()]) == 4


def test_retomada_consulta_melhores_e_contagens_de_todas_tentativas(tmp_path):
    _registrar((tmp_path, 42, 20, True, True))
    tentativa = tmp_path / "tentativa_02"
    _registrar((tentativa, 43, 35, True, True))
    resumo = resumir_rodada(tmp_path)
    assert resumo["avaliacoes"] == 2
    assert resumo["por_instancia"]["a" * 64]["avaliacoes"] == 2
    assert resumo["melhores"]["a" * 64]["fo"] == 20
    assert resumo["melhores"]["a" * 64]["arquivo"] == "solucoes.json"


def test_comprimir_confere_bytes_e_nao_muda_resultados(tmp_path):
    for seed in range(12):
        _registrar((tmp_path, seed, seed + 35, True, True))
    resumo = resumir_avaliacoes(tmp_path)
    original = (tmp_path / "resultados.jsonl").read_bytes()
    compactar_avaliacoes(tmp_path)
    assert not (tmp_path / "resultados.jsonl").exists()
    assert gzip.decompress((tmp_path / "resultados.jsonl.gz").read_bytes()) == original
    assert (tmp_path / "resultados.jsonl.gz").stat().st_size < len(original)
    assert resumir_avaliacoes(tmp_path) == resumo
    compactar_avaliacoes(tmp_path)
    with pytest.raises(ValueError, match="encerrada"):
        _registrar((tmp_path, 20, 0, True, True))


def test_target_captura_nao_altera_custo_e_revalida_grade(tmp_path, monkeypatch, capsys):
    from timetable.experiments.artefatos import restaurar_solucao
    from timetable.experiments.construcao import preparar_construtivos
    from timetable.problems.ufes.contexto import montar_contexto
    from tuning.irace import target_runner

    raiz = Path(__file__).resolve().parents[2]
    instancia = raiz / "data/instances/ufes/toy_UFES.ctt"
    ctx = montar_contexto(instancia)
    iniciais = tmp_path / "iniciais"
    preparar_construtivos(ctx, instancia, iniciais / "toy_UFES/melhor.json",
                         seed=42, construtivos=("guloso_restricao_mrv_lcv",))
    for chave in list(target_runner.os.environ):
        if chave.startswith("TT_"):
            monkeypatch.delenv(chave)
    monkeypatch.setattr(target_runner, "_registrar_aviso", lambda *a, **k: None)
    argumentos = ["1", "1", "42", str(instancia), "--iters", "5",
                  "--tempo-max-s", "120", "--dir-construtivos", str(iniciais)]
    assert target_runner.main(argumentos) == 0
    anterior = capsys.readouterr()
    rodada = tmp_path / "rodada"
    monkeypatch.setenv("TT_IRACE_CAPTURAR_RESULTADOS", "1")
    monkeypatch.setenv("TT_IRACE_EXECDIR", str(rodada))
    assert target_runner.main(argumentos) == 0
    atual = capsys.readouterr()
    assert not anterior.err and not atual.err
    assert len(atual.out.split()) == 2
    assert float(anterior.out.split()[0]) == float(atual.out.split()[0])
    melhor = _melhor(rodada)
    solucao = restaurar_solucao(melhor["solucao"], ctx)
    aval = ctx.avaliador.avaliar(solucao)
    assert aval.hard_ok and solucao.total_alocadas() == len(ctx.aulas)
    assert aval.objetivo == melhor["registro"]["fo"]
    assert aval.soft_custos == melhor["avaliacao"]["soft_custos"]
    assert melhor["registro"]["seed_construcao"] == 42
    historico = melhor["registro"]["historico_fo"]
    assert historico[0]["tipo"] == "inicial"
    assert historico[0]["iteracao"] == historico[0]["tempo_s"] == 0
    assert historico[-1]["tipo"] == "final"
    assert historico[-1]["iteracao"] == 5
    assert historico[-1]["objetivo"] == aval.objetivo
    assert historico[-1]["tempo_s"] <= melhor["registro"]["tempo_s"]
    compactar_avaliacoes(rodada)
    with gzip.open(rodada / "resultados.jsonl.gz", "rt", encoding="utf-8") as arquivo:
        assert json.loads(arquivo.readline())["historico_fo"] == historico

    # A exportação original deve funcionar mesmo se toda chamada de busca falhar.
    from timetable.experiments.artefatos import sha256_arquivo
    from timetable.experiments.iniciais import registrar_manifesto

    campanha = tmp_path / "campanha"
    fontes = campanha / "fontes"
    shutil.copytree(raiz / "timetable", fontes / "timetable",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (fontes / "timetable/solver/base.py").write_text(
        "def proibido(*a, **k):\n    raise AssertionError('Busca não autorizada')\n"
        "SOLVERS = {'alns_proposto': proibido}\n", encoding="utf-8",
    )
    for nome in ("config/ufes/pesos_soft.toml", "data/instances/ufes/toy_UFES.ctt"):
        path = fontes / nome
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(raiz / nome, path)
    shutil.copytree(iniciais, campanha / "construtivos")
    registrar_manifesto(campanha / "construtivos")
    shutil.copytree(rodada, campanha / "rodada_01")
    (campanha / "manifesto.json").write_text(json.dumps({
        "ambiente": {"python": "3.11.9", "pythonhashseed": "0"},
    }), encoding="utf-8")
    path_original = campanha / "rodada_01/solucoes.json"
    with gzip.open(rodada / "configuracoes.jsonl.gz", "rt", encoding="utf-8") as arquivo:
        config = json.loads(arquivo.readline())
    tarefa = {
        "campanha": str(campanha),
        "selecao": {"rodada": 1, "configuration": 1, "instance": 1,
                    "seed": 42, "instancia": instancia.name, "cost": aval.objetivo,
                    "parametros": {}},
        "original": {"arquivo": str(path_original), "sha256": sha256_arquivo(path_original),
                     "chave": sha256_arquivo(instancia),
                     "parametros": config["parametros"]},
        "instancia": "data/instances/ufes/toy_UFES.ctt",
        "pesos": "config/ufes/pesos_soft.toml", "cache": str(tmp_path / "cache.json"),
    }
    proc = subprocess.run(
        [sys.executable, "-s", "-B", "-X", "utf8",
         str(raiz / "scripts/analises/reproduzir_horario_irace.py")],
        input=json.dumps(tarefa), capture_output=True, text=True, encoding="utf-8",
        env=dict(os.environ, PYTHONHASHSEED="0"), timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    exportado = json.loads(proc.stdout)
    assert exportado["modo_exportacao"] == "revalidacao_da_grade_original"
    assert exportado["depois"]["solucao"] == melhor["solucao"]
    assert exportado["depois"]["avaliacao"]["objetivo"] == aval.objetivo
    assert not (tmp_path / "cache.json").exists()


def test_ciclo_irace_completa_so_apos_todas_rodadas(tmp_path, monkeypatch):
    from timetable.experiments import irace_campanha as modulo
    from timetable.experiments.artefatos import escrever_json
    from timetable.experiments.campanha import execucao_campanha
    from timetable.experiments.catalogo import registrar_campanha, resolver_campanha

    monkeypatch.setattr(modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(modulo, "raiz_dados", lambda: tmp_path)
    monkeypatch.setattr(modulo, "raiz_dados", lambda: tmp_path)
    destino = resolver_campanha(tmp_path, "teste")
    registrar_campanha(destino, finalidade="sintonia",
                       tarefas=[{"id": "rodada_01"}, {"id": "rodada_02"}])
    escrever_json(destino / "manifesto.json", {"protocolo": {"rodadas": 2}})
    for n in (1, 2):
        rodada = destino / f"rodada_{n:02d}"
        rodada.mkdir()
        with modulo._acompanhar_rodada(destino, rodada, n, True), execucao_campanha(rodada):
            escrever_json(rodada / "resultado_irace.json", {
                "elegivel": True, "avisos_orcamento": 0, "avaliacoes": "3", "captura": {},
            })
        if n == 1:
            assert destino.exists()
    novo = resolver_campanha(tmp_path, "teste")
    assert "completas" in novo.parts
    assert not destino.exists()
    assert not (novo / "em_uso.lock").exists()


def test_interrupcao_morta_reconhecida_sem_apagar_resultados(tmp_path, monkeypatch):
    from timetable.experiments import irace_campanha as modulo
    from timetable.experiments.artefatos import escrever_json
    from timetable.experiments.catalogo import registrar_campanha, registrar_tarefa

    registrar_campanha(tmp_path, tarefas=[{"id": "rodada_01"}])
    registrar_tarefa(tmp_path, "rodada_01", estado="em_execucao", valido=False)
    rodada = tmp_path / "rodada_01"
    escrever_json(rodada / "execucao.json",
                  {"estado": "em_execucao", "host": modulo.platform.node(), "pid": 123})
    (rodada / "irace.Rdata").write_bytes(b"dados preservados")
    (tmp_path / "em_uso.lock").write_text(f"{modulo.platform.node()}:123")
    monkeypatch.setattr(modulo, "_processo_ativo", lambda pid: True)
    with pytest.raises(ValueError, match="ativa"):
        modulo.reconhecer_interrupcao(tmp_path, "morte observada")
    assert (tmp_path / "em_uso.lock").exists()
    monkeypatch.setattr(modulo, "_processo_ativo", lambda pid: False)
    modulo.reconhecer_interrupcao(tmp_path, "morte observada")
    assert not (tmp_path / "em_uso.lock").exists()
    assert (rodada / "irace.Rdata").read_bytes() == b"dados preservados"
    assert json.loads((rodada / "execucao.json").read_text())["estado"] == "falhou"


def test_consulta_pid_atual_nao_interrompe_processo():
    from timetable.experiments.irace_campanha import _processo_ativo

    assert _processo_ativo(os.getpid())


@pytest.mark.parametrize("elegivel,avisos", [(False, 0), (True, 1)])
def test_irace_teste_inelegivel_preserva_ultima_conclusao(
    tmp_path, monkeypatch, elegivel, avisos,
):
    from timetable.experiments import irace_campanha as modulo
    from timetable.experiments.armazenamento import caminho_teste
    from timetable.experiments.artefatos import escrever_json

    monkeypatch.setattr(modulo, "RAIZ", tmp_path)
    monkeypatch.setattr(modulo, "raiz_dados", lambda: tmp_path)
    # O teste isola o armazenamento em raiz vazia, sem protocolos de cenário.
    monkeypatch.setattr(sys, "argv", ["irace_campanha", "--teste", "--iters", "740"])
    execucoes = 0

    def executar(args, destino):
        nonlocal execucoes
        execucoes += 1
        resultado = {"elegivel": True, "avisos_orcamento": 0} if execucoes == 1 else {
            "elegivel": elegivel, "avisos_orcamento": avisos,
        }
        escrever_json(destino / "rodada_01/resultado_irace.json", resultado)
        (destino / "rodada_01/irace.Rdata").write_bytes(f"execucao {execucoes}".encode())
        return 0

    monkeypatch.setattr(modulo, "executar", executar)
    assert modulo.main() == 0
    slot = caminho_teste(tmp_path, "irace_campanha", algoritmo="alns", finalidade="diagnostico")
    atual = slot / "atual/campanha/rodada_01/irace.Rdata"
    for n in (2, 3):
        with pytest.raises(SystemExit) as exc:
            modulo.main()
        assert exc.value.code == 2
        assert atual.read_bytes() == b"execucao 1"
        falha = slot / "falha/campanha/rodada_01/irace.Rdata"
        assert falha.read_bytes() == f"execucao {n}".encode()
    assert len(list(slot.rglob("irace.Rdata"))) == 2
