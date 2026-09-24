"""Contratos novos: coleção transacional, referências e revisão realmente executada."""

import copy
import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import colecao, iniciais, revisoes
from timetable.experiments.artefatos import assinatura_modelo, carregar_inicial, sha256_arquivo
from timetable.experiments.registros import (
    consolidar_registros,
    ler_registro,
    listar_registros,
    salvar_registro,
)
from timetable.problems.ufes.contexto import montar_contexto

pytestmark = pytest.mark.integracao


def payload(nome="seed42"):
    r = json.loads((RAIZ / "tests/fixtures/regressao_toy_740/referencia.json").read_bytes())
    r["run_id"] = nome
    r["configuracao"]["run_id"] = nome
    r["instancia"] = str(RAIZ / "outputs/ufes/alns/completas/sintonia/irace_final_vix_01"
                        / "fontes/data/instances/toy_UFES.ctt")
    r["construcao"]["modelo_sha256"] = assinatura_modelo()
    return r


def test_colecao_constante_preserva_grades_detalhes_e_todas_sementes(tmp_path):
    def salvar(n):
        r = payload(f"seed{n:03}")
        r["seed_alns"] = n
        path = tmp_path / "toy_UFES" / f"{r['run_id']}.json"
        original = copy.deepcopy(r)
        salvar_registro(path, r)
        assert r == original
        return path, r

    with ThreadPoolExecutor(4) as pool:
        salvos = list(pool.map(salvar, range(20)))
    assert [p.name for p in tmp_path.iterdir()] == [colecao.NOME]
    assert len(listar_registros(tmp_path)) == 20
    assert consolidar_registros(tmp_path) == tmp_path / colecao.NOME
    for path, r in salvos:
        assert not path.exists()
        lido = ler_registro(path, detalhar=True)
        assert lido["depois"] == r["depois"]
        assert lido["orcamento"] == r["orcamento"]
        assert lido["alns"].get("historico_fo") == r["alns"].get("historico_fo")
        assert "trajetoria" not in lido["alns"]
    with colecao.conectar(tmp_path) as db:
        assert db.execute("SELECT COUNT(*) FROM solucoes").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM objetos").fetchone()[0] == 4
    with pytest.raises(FileExistsError):
        salvar_registro(*salvos[0])


def test_diagnostico_e_adulteracao_da_colecao(tmp_path):
    path = tmp_path / "toy_UFES/teste.json"
    r = payload()
    salvar_registro(path, r, perfil="diagnostico")
    assert ler_registro(path)["alns"]["trajetoria"] == r["alns"]["trajetoria"]
    with sqlite3.connect(tmp_path / colecao.NOME) as db:
        db.execute("UPDATE solucoes SET digest=?", ("0" * 64,))
    with pytest.raises(ValueError, match="Hash divergente"):
        ler_registro(path)


def test_transacao_falha_sem_registro_parcial(tmp_path, monkeypatch):
    guardar = colecao.gravar_item

    def falhar(db, tabela, *args, **kwargs):
        if tabela == "registros":
            raise RuntimeError("interrupção simulada")
        return guardar(db, tabela, *args, **kwargs)

    monkeypatch.setattr(colecao, "gravar_item", falhar)
    with pytest.raises(RuntimeError):
        salvar_registro(tmp_path / "toy_UFES/teste.json", payload())
    assert listar_registros(tmp_path) == []
    with colecao.conectar(tmp_path) as db:
        for tabela in ("registros", "objetos", "solucoes", "melhores"):
            assert db.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0] == 0
    monkeypatch.setattr(colecao, "gravar_item", guardar)
    salvar_registro(tmp_path / "toy_UFES/teste.json", payload())
    assert len(listar_registros(tmp_path)) == 1


def test_iniciais_reutilizadas_e_hash_verificado(tmp_path, monkeypatch):
    monkeypatch.setattr(revisoes, "raiz_dados", lambda: tmp_path)
    origem = (RAIZ / "outputs/ufes/iniciais/iniciais_producao_20260909"
              / "construtivos/toy_UFES/melhor.json")
    antes = origem.read_bytes()
    instancia = RAIZ / ("outputs/ufes/alns/completas/sintonia/irace_final_vix_01/"
                        "fontes/data/instances/toy_UFES.ctt")
    for nome in ("a", "b"):
        iniciais.congelar_iniciais({instancia: origem}, tmp_path / nome / "construtivos",
                                  seed_esperada=42)
    objetos = list((tmp_path / "outputs/ufes/iniciais/objetos").glob("*.json"))
    assert len(objetos) == 1
    virtual = tmp_path / "b/construtivos/toy_UFES/melhor.json"
    assert not virtual.exists()
    assert sha256_arquivo(virtual) == sha256_arquivo(origem)
    carregar_inicial(virtual, instancia, montar_contexto(instancia),
                     manifesto_obrigatorio=True)
    objetos[0].write_bytes(antes + b"\n")
    with pytest.raises(ValueError, match="Hash da inicial"):
        carregar_inicial(virtual, instancia, montar_contexto(instancia))
    assert origem.read_bytes() == antes




def test_revisao_isolada_reutiliza_cache_e_recusa_checkout_sujo(repositorio):
    codigo = revisoes.identificar(repositorio)
    cache = revisoes.materializar(repositorio, codigo)
    assert cache == revisoes.materializar(repositorio, codigo)
    arquivo = repositorio / "timetable/cli.py"
    antigo = (cache / "timetable/cli.py").read_bytes()
    arquivo.write_text("raise RuntimeError('checkout alterado')", encoding="utf-8")
    with pytest.raises(ValueError, match="commitados"):
        revisoes.identificar(repositorio)
    assert (revisoes.materializar(repositorio, codigo) / "timetable/cli.py").read_bytes() == antigo


def test_campanha_cli_real_executa_commit_sem_fontes_nem_copias(repositorio, monkeypatch):
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"}
    env.pop("TIMETABLE_CODIGO_JSON", None)
    env.pop("TIMETABLE_REPOSITORIO", None)
    proc = subprocess.run(
        [sys.executable, "-m", "timetable.cli", "data/instances/ufes/toy_UFES.ctt",
         "--etapa", "alns", "--seed", "42", "--iters", "3", "--preservar", "toy"],
        cwd=repositorio, env=env, capture_output=True, text=True, encoding="utf-8", timeout=90,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    campanha = repositorio / "outputs/ufes/alns/completas/avaliacao_final/toy"
    m = json.loads((campanha / "manifesto.json").read_bytes())
    assert m["codigo"]["commit"] == revisoes.identificar(repositorio)["commit"]
    assert not list(campanha.rglob("fontes*"))
    assert not list(campanha.rglob("melhor.json"))
    assert not list(campanha.rglob("*.zip"))
    path, = listar_registros(campanha / "resultados")
    monkeypatch.setattr(revisoes, "raiz_dados", lambda: repositorio)
    bruto = colecao.ler_item(path.parent.parent, "registros",
                            path.relative_to(path.parent.parent).as_posix())
    armazenamento = bruto["_armazenamento"]
    for nome, omitido in (("antes", "solucao"), ("construcao", "resultados_construtivos")):
        objeto = colecao.ler_item(path.parent.parent, "objetos",
                                 armazenamento["compartilhados"][nome])
        assert omitido not in objeto
    r = ler_registro(path)
    assert r["configuracao"]["git"]["commit"] == m["codigo"]["commit"]
    assert r["depois"]["avaliacao"]["hard_ok"]
    assert r["orcamento"]["iteracoes_executadas"] == 3
    ref = colecao.ler_item(path.parent.parent, "objetos", armazenamento["inicial"])
    fonte = repositorio / ref["origem"]
    fonte.write_bytes(fonte.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Hash da inicial"):
        ler_registro(path)
