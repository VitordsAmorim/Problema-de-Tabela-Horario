"""Contrato da nova campanha: valores sorteados são os efetivamente executados."""

import importlib.util
import os
from pathlib import Path
import subprocess
import sys

import pytest

from timetable.experiments.protocolo_irace import carregar_protocolo, parametros_protocolo

ROOT = Path(__file__).resolve().parents[1]
CENARIO = ROOT / "tuning/irace/scenarios/alns_reativo_740"


def carregar_piloto():
    spec = importlib.util.spec_from_file_location(
        "piloto_parametros", ROOT / "tuning/irace/bin/piloto_parametros.py"
    )
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_plano_amostra_onze_e_inclui_referencia():
    piloto = carregar_piloto()
    configs = piloto.configuracoes(12, 20260910, "alns_reativo_740")
    assert len(configs) == 12
    assert list(configs)[0] == "referencia"
    assert configs == piloto.configuracoes(12, 20260910, "alns_reativo_740")
    assert all(len(c) == 10 and "minimo_destroy" not in c for c in configs.values())
    assert len({c["selecao_reativa_b"] for c in configs.values()}) > 1
    assert len({c["destroy_kappa"] for c in configs.values()}) > 1


@pytest.mark.parametrize("b,kappa", [(80, 1.0), (140, 10.0)])
def test_protocolo_preserva_variaveis_e_fixa_metodo(b, kappa):
    protocolo = carregar_protocolo(CENARIO / "protocolo.toml")
    params = parametros_protocolo(protocolo, {"selecao_reativa_b": b, "destroy_kappa": kappa})
    assert params["selecao_reativa_b"] == b
    assert params["destroy_kappa"] == kappa
    assert params["minimo_destroy"] == 3
    assert params["iters"] == 740 and params["max_iters_sem_melhoria"] == 741
    assert not params["reheat_ativo"] and not params["penalidade_adaptativa"]
    with pytest.raises(ValueError, match="fixado"):
        parametros_protocolo(protocolo, {"minimo_destroy": 9})


@pytest.mark.skipif(sys.platform != "win32", reason="Wrapper Windows")
def test_wrapper_nao_sobrepoe_b_sorteado(tmp_path):
    fake = tmp_path / "python.cmd"
    fake.write_bytes(b"@echo off\r\necho %*\r\n")
    env = dict(os.environ, TT_PYTHON=str(fake), TT_IRACE_SELECAO_REATIVA_B="777")
    res = subprocess.run(
        [str(ROOT / "tuning/irace/target-runner.bat"), "1", "1", "42", "toy.ctt",
         "--selecao-reativa-b", "80", "--destroy-kappa", "1"],
        env=env, cwd=tmp_path, capture_output=True, text=True, timeout=30,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    assert res.stdout.count("--selecao-reativa-b") == 1
    assert "--selecao-reativa-b 80" in res.stdout
    assert "777" not in res.stdout


def test_teste_temporal_nao_entra_no_piloto():
    piloto = carregar_piloto()
    assert set(piloto.TREINO) == {"ALG_20232.txt", "VIX_20232.txt"}
    cenario = (CENARIO / "scenario.txt").read_text()
    assert 'testNbElites = 0' in cenario
    assert 'testInstancesFile' not in cenario
