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
    r["instancia"] = str(RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt")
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
    origem = (RAIZ / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
              / "construtivos/toy_UFES/melhor.json")
    antes = origem.read_bytes()
    instancia = RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
    for nome in ("a", "b"):
        iniciais.congelar_iniciais({instancia: origem}, tmp_path / nome / "construtivos",
                                  seed_esperada=42)
    objetos = list((tmp_path / "outputs/ufes/solucoes_construtivas/objetos").glob("*.json"))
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




def test_revisao_usa_checkout_sem_cache_e_recusa_alteracao(repositorio):
    codigo = revisoes.identificar(repositorio)
    assert codigo["serializacao"] == "checkout_bytes_v1"
    assert revisoes.materializar(repositorio, codigo) == repositorio
    assert revisoes.materializar(repositorio, codigo) == repositorio
    arquivo = repositorio / "timetable/cli.py"
    arquivo.write_text("raise RuntimeError('checkout alterado')", encoding="utf-8")
    with pytest.raises(ValueError, match="commitados"):
        revisoes.identificar(repositorio)
    with pytest.raises(ValueError, match="commitados"):
        revisoes.materializar(repositorio, codigo)


def repositorio_minimo(tmp_path):
    repo = tmp_path / "codigo"
    (repo / "timetable").mkdir(parents=True)
    (repo / "timetable/__init__.py").write_bytes(b"VALOR = 1\n")
    (repo / "data/instances/ufes").mkdir(parents=True)
    (repo / "data/instances/ufes/entrada.ctt").write_bytes(b"dados preservados\r\n")
    (repo / ".gitattributes").write_text("*.py text eol=lf\n*.ctt -text\n", encoding="utf-8")
    for comando in (["init", "-q"], ["add", "."],
                    ["-c", "user.name=Teste", "-c", "user.email=teste@example.invalid",
                     "commit", "-qm", "revisão de teste"]):
        subprocess.run(["git", "-c", "core.autocrlf=false", *comando], cwd=repo,
                       check=True, capture_output=True)
    return repo


def test_revisao_preserva_escopo_de_manifesto_antigo(tmp_path):
    repo = repositorio_minimo(tmp_path)
    pasta = "data/instances_historicas"
    entrada = repo / pasta / "entrada.txt"
    entrada.parent.mkdir()
    entrada.write_bytes(b"dados antigos\n")
    for comando in (["add", "."],
                    ["-c", "user.name=Teste", "-c", "user.email=teste@example.invalid",
                     "commit", "-qm", "entrada de revisao antiga"]):
        subprocess.run(["git", *comando], cwd=repo, check=True, capture_output=True)
    codigo = revisoes.identificar(repo)
    assert pasta not in codigo["escopo"]
    legado = {**codigo, "escopo": [*codigo["escopo"], pasta],
              "serializacao": "git_archive_lf_v1"}
    assert revisoes.materializar(repo, legado) == repo
    with pytest.raises(ValueError, match="Escopo"):
        revisoes.materializar(repo, {**legado, "escopo": ["data/pasta_arbitraria"]})
    entrada.write_bytes(b"dados adulterados\n")
    with pytest.raises(ValueError, match="commitados"):
        revisoes.materializar(repo, legado)


def test_revisao_historica_exige_checkout_preparado_sem_criar_copia(tmp_path, monkeypatch):
    repo = repositorio_minimo(tmp_path)
    codigo = revisoes.identificar(repo)
    (repo / "timetable/__init__.py").write_bytes(b"VALOR = 2\n")
    for comando in (["add", "."],
                    ["-c", "user.name=Teste", "-c", "user.email=teste@example.invalid",
                     "commit", "-qm", "outra revisão"]):
        subprocess.run(["git", *comando], cwd=repo, check=True, capture_output=True)
    monkeypatch.delenv("TIMETABLE_CHECKOUT_REVISAO", raising=False)
    with pytest.raises(ValueError, match="checkout preparado"):
        revisoes.materializar(repo, codigo)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["codigo"]
    preparado = tmp_path / "preparado"
    subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "--shared", str(repo),
                    str(preparado)], check=True, capture_output=True)
    subprocess.run(["git", "-c", "core.autocrlf=false", "checkout", "--detach",
                    codigo["commit"]], cwd=preparado, check=True, capture_output=True)
    monkeypatch.setenv("TIMETABLE_CHECKOUT_REVISAO", str(preparado))
    assert revisoes.materializar(repo, codigo) == preparado
    assert sorted(p.name for p in tmp_path.iterdir()) == ["codigo", "preparado"]
    assert (preparado / "timetable/__init__.py").read_bytes() == b"VALOR = 1\n"
    assert (repo / "timetable/__init__.py").read_bytes() == b"VALOR = 2\n"


def test_revisao_recusa_alteracao_oculta_por_assume_unchanged(tmp_path):
    repo = repositorio_minimo(tmp_path)
    codigo = revisoes.identificar(repo)
    subprocess.run(["git", "update-index", "--assume-unchanged", "timetable/__init__.py"],
                   cwd=repo, check=True, capture_output=True)
    (repo / "timetable/__init__.py").write_bytes(b"VALOR = 7\n")
    assert not revisoes._git(repo, "status", "--porcelain").strip()
    with pytest.raises(ValueError, match="Bytes do checkout"):
        revisoes.materializar(repo, codigo)


def test_revisao_registra_bytes_e_mantem_entradas_crlf(tmp_path):
    repo = repositorio_minimo(tmp_path)
    codigo = revisoes.identificar(repo)
    legado = {**codigo, "serializacao": "git_archive_lf_v1"}
    assert revisoes.materializar(repo, legado) == repo
    entrada = repo / "data/instances/ufes/entrada.ctt"
    assert entrada.read_bytes() == b"dados preservados\r\n"
    subprocess.run(["git", "update-index", "--assume-unchanged", "timetable/__init__.py"],
                   cwd=repo, check=True, capture_output=True)
    (repo / "timetable/__init__.py").write_bytes(b"VALOR = 1\r\n")
    assert not revisoes._git(repo, "status", "--porcelain").strip()
    with pytest.raises(ValueError, match="Bytes efetivos"):
        revisoes.materializar(repo, codigo)
    with pytest.raises(ValueError, match="bytes Git originais"):
        revisoes.materializar(repo, legado)
    assert entrada.read_bytes() == b"dados preservados\r\n"


def test_campanha_cli_real_executa_commit_sem_fontes_nem_copias(repositorio, monkeypatch):
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"}
    env.pop("TIMETABLE_CODIGO_JSON", None)
    env.pop("TIMETABLE_REPOSITORIO", None)
    proc = subprocess.run(
        [sys.executable, "-m", "timetable.cli", "data/instances/ufes/toy_UFES.ctt",
         "--etapa", "alns", "--seed", "42", "--iters", "3", "--preservar", "toy",
         "--criterio-parada", "iteracoes"],
        cwd=repositorio, env=env, capture_output=True, text=True, encoding="utf-8", timeout=90,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    campanha = repositorio / "outputs/ufes/alns/campanhas/toy"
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
