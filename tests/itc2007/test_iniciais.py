"""Persistência sem cópias ou reconstrução implícita; CLI descartável e científica."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.apoio.itc import DADOS
from timetable.experiments import itc_iniciais as mod
from timetable.experiments.itc import ler_inicial_referenciada
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

pytestmark = pytest.mark.integracao


def test_pedido_existente_reutiliza_bytes_e_nao_chama_construtivo(tmp_path, monkeypatch):
    inst = DADOS / "comp01.ctt"
    args = dict(seed=42, parametros=ParametrosConstrucao(), codigo={"tipo": "teste"})
    ref, original = mod.preparar_inicial(inst, tmp_path, **args)

    def nao_construir(*a, **kw):
        raise AssertionError("Pedido salvo não deve reconstruir")

    monkeypatch.setattr(mod, "construir", nao_construir)
    outra_ref, lido = mod.preparar_inicial(inst, tmp_path, **args)
    assert ref == outra_ref and original == lido
    assert len(list((tmp_path / "objetos").glob("*.json"))) == 1
    path = tmp_path / "objetos" / f"{ref['sha256']}.json"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Hash da inicial"):
        mod.carregar_referencia(tmp_path, ref, inst)


def test_construcao_incompleta_nao_e_publicada(tmp_path):
    with pytest.raises(mod.ConstrucaoIncompleta):
        mod.preparar_inicial(DADOS / "comp01.ctt", tmp_path, seed=42,
                             parametros=ParametrosConstrucao(reinicios=0, max_passos=1),
                             codigo={"tipo": "teste"})
    assert not (tmp_path / "indice.json").exists()
    assert not list(tmp_path.rglob("*.json"))


def test_registro_itc_reencontra_inicial_do_slot_por_hash(tmp_path, monkeypatch):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(tmp_path))
    caminho = Path("solucoes_construtivas/testes/atual/deposito")
    deposito = tmp_path / "outputs/itc" / caminho
    ref, inicial = mod.preparar_inicial(DADOS / "toy.ctt", deposito, seed=42,
                                        parametros=ParametrosConstrucao(), codigo={"tipo": "teste"})
    arquivo = Path("objetos") / f"{ref['sha256']}.json"
    origem = (deposito / arquivo).relative_to(tmp_path)
    ref["origem"] = origem.as_posix()
    assert ler_inicial_referenciada(ref) == inicial

    arquivado = tmp_path / "outputs/acervo/itc/legacy" / caminho
    arquivado.parent.mkdir(parents=True)
    deposito.rename(arquivado)
    (deposito / "objetos").mkdir(parents=True)
    assert ler_inicial_referenciada(ref) == inicial
    alias = Path(".tmp/testes/itc/iniciais/sanidade/atual/deposito") / arquivo
    assert ler_inicial_referenciada({**ref, "origem": alias.as_posix()}) == inicial
    with pytest.raises(FileNotFoundError):
        ler_inicial_referenciada({**ref, "origem": f"outra_pasta/{arquivo.as_posix()}"})
    with pytest.raises(ValueError, match="fora do repositório"):
        ler_inicial_referenciada({**ref, "origem": f"../{origem.as_posix()}"})
    with pytest.raises(ValueError, match="Identificador"):
        ler_inicial_referenciada({**ref, "id": "0" * 64})

    (deposito / arquivo).write_bytes(b"objeto adulterado")
    with pytest.raises(ValueError, match="Hash da inicial"):
        ler_inicial_referenciada(ref)


@pytest.mark.parametrize("preservar", [False, True])
def test_cli_independente_e_deposito_resolvido_apos_encerrar(repositorio, preservar):
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"}
    env.pop("TIMETABLE_CODIGO_JSON", None)
    env.pop("TIMETABLE_REPOSITORIO", None)
    comando = [sys.executable, "-m", "timetable.problems.itc2007.cb_ctt", "construir",
               "data/instances/itc2007/cb_ctt/comp01.ctt", "--seed", "42"]
    if preservar:
        comando += ["--preservar", "itc_exemplo"]
    proc = subprocess.run(comando, cwd=repositorio, env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    base = repositorio / "outputs/itc/solucoes_construtivas"
    pasta = (base / "campanhas/itc_exemplo" if preservar
             else repositorio / "outputs/itc/solucoes_construtivas/testes/atual")
    m = json.loads((pasta / "manifesto.json").read_bytes())
    ref = m["iniciais"]["comp01"]
    deposito = (repositorio if preservar else pasta) / ref["deposito"]
    payload = mod.carregar_referencia(deposito, ref, repositorio /
                                     "data/instances/itc2007/cb_ctt/comp01.ctt")
    assert payload["identidade"]["seed_construcao"] == 42
    assert "seed_alns" not in payload["identidade"]
    assert not list(pasta.rglob("*.zip")) and not list(pasta.rglob("fontes"))
    if preservar:
        assert m["codigo"]["tipo"] == "revisao_git"
        assert not list(pasta.rglob("objetos"))


def test_cli_preservada_registra_limite_e_falha_sem_publicar_inicial(repositorio):
    env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONUTF8": "1"}
    env.pop("TIMETABLE_CODIGO_JSON", None)
    env.pop("TIMETABLE_REPOSITORIO", None)
    proc = subprocess.run(
        [sys.executable, "-m", "timetable.problems.itc2007.cb_ctt", "construir",
         "data/instances/itc2007/cb_ctt/comp01.ctt", "--seed", "42", "--max-passos", "1",
         "--reinicios", "0", "--preservar", "itc_incompleta"],
        cwd=repositorio, env=env, capture_output=True, text=True, encoding="utf-8", timeout=90,
    )
    assert proc.returncode != 0 and "Construção incompleta" in proc.stderr
    pasta = repositorio / "outputs/itc/solucoes_construtivas/campanhas/itc_incompleta"
    manifesto = json.loads((pasta / "manifesto.json").read_bytes())
    estado = json.loads((pasta / "estado.json").read_bytes())
    assert manifesto["parametros_construcao"]["max_passos"] == 1
    assert manifesto["iniciais"] == {}
    assert estado["tarefas"]["comp01"]["estado"] == "falhou"
    assert estado["tarefas"]["comp01"]["factivel"] is False
    falha = json.loads((pasta / "falha_construcao.json").read_bytes())
    assert falha["tentativas"][0]["passos"] == 1
    assert falha["avaliacao"]["aulas_faltantes"] > 0
    assert not list((repositorio / "outputs/itc/solucoes_construtivas/compartilhadas").rglob("*.json"))
