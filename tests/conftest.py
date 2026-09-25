"""Fixtures compartilhadas e classificação explícita da suíte; ver tests/README.md."""
from __future__ import annotations

import argparse
import hashlib
import random
import shutil
import subprocess

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY, RAIZ
from timetable.experiments import iniciais, revisoes
from timetable.experiments.construcao import CONSTRUTIVOS
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.problems.ufes.contexto import montar_contexto


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    """Nenhum teste pode ficar fora da matriz da CI ou executar em dois grupos."""
    grupos = {"rapido", "integracao", "regressao"}
    for item in items:
        encontrados = {marca.name for marca in item.iter_markers()} & grupos
        if len(encontrados) != 1:
            raise pytest.UsageError(
                f"{item.nodeid}: informe exatamente um marcador de grupo "
                f"(rapido, integracao ou regressao); encontrados: {sorted(encontrados)}"
            )


@pytest.fixture(scope="session")
def ctx_toy():
    """Pipeline montado sobre a toy_UFES: problema, aulas, domínios, cache, avaliador."""
    from timetable.problems.ufes.contexto import montar_contexto
    ctx = montar_contexto(INSTANCIA_TOY)
    return {"problema": ctx.problema, "aulas": ctx.aulas, "doms": ctx.doms,
            "cache": ctx.cache, "avaliador": ctx.avaliador}



@pytest.fixture()
def solucao_construtivo_toy(ctx_toy):
    """Solução do construtivo guloso MRV/LCV com seed fixa (7)."""
    from timetable.solver.construtivos.ufes.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )

    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=ctx_toy["problema"],
        aulas=ctx_toy["aulas"],
        doms=ctx_toy["doms"],
        cache=ctx_toy["cache"],
        avaliador=ctx_toy["avaliador"],
        rng=random.Random(7),
    )
    return resc


@pytest.fixture
def repositorio(tmp_path):
    repo = tmp_path / "repositorio"
    repo.mkdir()
    for nome in (*revisoes.CAMINHOS, ".gitattributes", ".gitignore"):
        fonte = RAIZ / nome
        alvo = repo / nome
        if fonte.is_dir():
            shutil.copytree(fonte, alvo, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            alvo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fonte, alvo)
    for comando in (["init", "-q"], ["add", "."],
                    ["-c", "user.name=Teste", "-c", "user.email=teste@example.invalid",
                     "commit", "-qm", "revisão de teste"]):
        subprocess.run(["git", "-c", "core.autocrlf=false", *comando], cwd=repo,
                       check=True, capture_output=True)
    origem = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
    shutil.copytree(RAIZ / origem, repo / origem)
    # Inicial exclusiva deste teste, compatível com a entrada corrente.
    from timetable.experiments.construcao import preparar_construtivos
    instancia = repo / "data/instances/ufes/toy_UFES.ctt"
    diretorio = repo / origem / "construtivos"
    preparar_construtivos(montar_contexto(instancia), instancia,
                          diretorio / "toy_UFES/melhor.json", seed=42)
    (diretorio / "manifesto.json").unlink()
    iniciais.registrar_manifesto(diretorio)
    return repo


@pytest.fixture
def preparada(tmp_path):
    args = argparse.Namespace(elite=0.5)
    base = dict(
        caminho_instancia=INSTANCIA_TOY,
        run_id="teste",
        args=args,
        raiz=tmp_path,
        seed_utilizada=42,
        construtivos_a_executar=list(CONSTRUTIVOS),
    )
    inicial = run_instance(**base, config=ExperimentConfig(etapa="construir"))
    return tmp_path, base, inicial


@pytest.fixture(scope="session")
def oficial(tmp_path_factory):
    compiler = shutil.which("g++")
    if compiler is None:
        pytest.fail("Comparação oficial exige g++ disponível no PATH")
    fonte = RAIZ / "tests/fixtures/itc2007/validator.cc"
    assert hashlib.sha256(fonte.read_bytes()).hexdigest() == (
        "994234100519ace008926c55e08ede9c638dbb5fb054b7b2cda02de468cd345a")
    exe = tmp_path_factory.mktemp("itc_oraculo") / "validator.exe"
    subprocess.run([compiler, "-include", "cstdlib", "-O2", str(fonte), "-o", str(exe)],
                   check=True, capture_output=True, timeout=60)
    return exe
