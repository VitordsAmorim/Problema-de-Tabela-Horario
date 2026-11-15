"""Contrato da nova campanha: valores sorteados são os efetivamente executados."""

import importlib.util
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from timetable.experiments.protocolo_irace import (
    carregar_protocolo,
    instancias_treino,
    parametros_protocolo,
)

ROOT = Path(__file__).resolve().parents[2]
CENARIO = ROOT / "tuning/irace/scenarios/alns_reativo_740"


pytestmark = pytest.mark.integracao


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
    assert set(piloto.TREINO) == {
        "ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt"}
    assert piloto.CENARIO == "alns_reativo_740_4inst"
    cenario = (CENARIO / "scenario.txt").read_text()
    assert 'testNbElites = 0' in cenario
    assert 'testInstancesFile' not in cenario


def test_treino_1480_tem_seis_blocos_completos_sem_mudar_740():
    pasta = ROOT / "tuning/irace/scenarios/alns_reativo_1480"
    treino = instancias_treino(pasta / "scenario.txt", ROOT)
    assert [p.name for p in treino] == [
        "ALG_20232.txt", "ALG_20241.txt", "VIX_20232.txt", "VIX_20241.txt"]
    linhas = (ROOT / "tuning/irace/instances/train_1480.txt").read_text().splitlines()
    linhas = [linha for linha in linhas if linha and not linha.startswith("#")]
    assert len(linhas) == 24
    for inicio in range(0, len(linhas), 4):
        assert [ROOT / p for p in linhas[inicio:inicio + 4]] == treino
    antigo = instancias_treino(CENARIO / "scenario.txt", ROOT)
    assert [p.name for p in antigo] == ["ALG_20232.txt", "VIX_20232.txt"]


def test_tres_rodadas_e_orcamento_coerentes_com_plano(monkeypatch):
    from timetable.experiments import irace_campanha
    monkeypatch.setattr(irace_campanha, "relancar", lambda *a, **kw: None)
    from scripts.analises.gerar_planilha_parametros import ler_opcao_scenario

    pasta = ROOT / "tuning/irace/scenarios/alns_reativo_740_4inst"
    plano = carregar_protocolo(pasta / "protocolo.toml")["campanha"]
    texto = (pasta / "scenario.txt").read_text()
    def valor(nome):
        return int(ler_opcao_scenario(texto, nome))
    assert valor("maxExperiments") == plano["avaliacoes_por_rodada"] == 10000
    assert valor("firstTest") * valor("blockSize") == valor("mu") == 12
    assert plano["rodadas"] * valor("maxExperiments") + plano["reserva_selecao"] == 33000
    assert plano["sementes_reavaliacao_por_instancia"] == 15
    for nome in ("nbIterations", "nbConfigurations", "minNbSurvival", "capping",
                 "deterministic"):
        assert valor(nome) == 0
    assert valor("sampleInstances") == valor("elitist") == valor("postselection") == 1
    capturado = {}

    def executar(args):
        capturado.update(vars(args))
        return 0

    monkeypatch.setattr(irace_campanha, "executar", executar)
    monkeypatch.setattr(sys, "argv", ["irace_campanha", "--campanha", "nova", "--preparar"])
    assert irace_campanha.main() == 0
    assert capturado["rodadas"] == plano["rodadas"] == 3
    assert capturado["cenario"] == pasta.name
    assert capturado["iters"] == 740
    producao = tomllib.loads((ROOT / "config/ufes/experimento.toml").read_text(
        encoding="utf-8"))["parametros"]["alns"]
    # O perfil atual é temporal; o cenário histórico acima continua a 740 passos.
    assert producao["iters"] == 740  # Horizonte térmico, não limite da busca temporal.
    assert producao["tempo_max_s"] == 180
    assert producao.get("max_iters_sem_melhoria") is None


@pytest.mark.parametrize("cenario,iters,teto_b", [
    ("alns_reativo_740_4inst", 740, 140), ("alns_reativo_1480", 1480, 290),
])
def test_horizonte_e_derivados_do_cenario(monkeypatch, cenario, iters, teto_b):
    from timetable.experiments import irace_campanha
    monkeypatch.setattr(irace_campanha, "relancar", lambda *a, **kw: None)

    piloto = carregar_piloto()
    pasta = ROOT / "tuning/irace/scenarios" / cenario
    protocolo = carregar_protocolo(pasta / "protocolo.toml")
    configs = piloto.configuracoes(20, 42, cenario)
    assert len(instancias_treino(pasta / "scenario.txt", ROOT)) == 4
    for config in configs.values():
        efetivos = parametros_protocolo(protocolo, config)
        assert efetivos["iters"] == iters
        assert efetivos["max_iters_sem_melhoria"] == iters + 1
        assert 80 <= efetivos["selecao_reativa_b"] <= teto_b
    assert (iters - 1) // teto_b == 5
    capturado = {}
    monkeypatch.setattr(irace_campanha, "executar", lambda a: capturado.update(vars(a)))
    monkeypatch.setattr(sys, "argv", ["irace_campanha", "--cenario", cenario,
                                     "--campanha", "nova", "--preparar"])
    irace_campanha.main()
    assert capturado["iters"] == iters


@pytest.mark.parametrize("conteudo", ["# vazio\n", "fora.txt\n"])
def test_lista_invalida_nao_vira_conjunto_de_iniciais(tmp_path, conteudo):
    (tmp_path / "train.txt").write_text(conteudo)
    cenario = tmp_path / "scenario.txt"
    cenario.write_text('trainInstancesFile = "train.txt"\n')
    with pytest.raises(ValueError, match="vazia|fora"):
        instancias_treino(cenario, tmp_path)


def test_confronto_exige_lista_explicita_mas_worker_nao(monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location(
        "confrontar_configuracoes", ROOT / "tuning/irace/bin/confrontar_configuracoes.py")
    confronto = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(confronto)
    with pytest.raises(SystemExit) as erro:
        confronto.main(["--iters", "1480"])
    assert erro.value.code == 2
    assert "--instancias-de" in capsys.readouterr().err
    chamadas = []
    monkeypatch.setattr(confronto, "worker", lambda *args: chamadas.append(args) or 0)
    assert confronto.main(["--worker", "elite", "42", "instancia.txt", "1480",
                           "--config-file", "configs.json"]) == 0
    assert chamadas == [("elite", 42, "instancia.txt", 1480, "configs.json")]
