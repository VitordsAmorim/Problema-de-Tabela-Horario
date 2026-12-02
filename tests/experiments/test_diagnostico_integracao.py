"""Diagnóstico, sensibilidade e cache da sintonia do ALNS reativo."""

import json

import pytest

from timetable.experiments import diagnostico_alns
from timetable.experiments.comparacao import adaptadores, campanha, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.registros import ler_registro

pytestmark = pytest.mark.integracao


def test_diagnostico_real_toy_grava_somente_resumo(repositorio, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setattr(diagnostico_alns, "TREINO_UFES", ("toy_UFES",))
    origem = repositorio / "data/instances/ufes/toy_UFES.ctt"
    origem.with_suffix(".txt").write_bytes(origem.read_bytes())
    config = repositorio / "config/ufes/diagnostico_toy.toml"
    config.write_text('versao=1\nconfiguracao="config/ufes/alns_selecionado.json"\n'
                      'iters=8\ninstancias=["toy_UFES"]\nsementes=[31,37]\n'
                      'modos=["selecao_reativa"]\n', encoding="utf-8")
    saida = repositorio / ".tmp/testes/ufes/alns/diagnostico/em_execucao"
    r = diagnostico_alns.executar(config, saida, raiz=repositorio)
    assert r["completo"] and len(r["execucoes"]) == 2
    assert {p.name for p in saida.iterdir()} == {"resumo.json"}
    assert all(x["factivel"] and x["iteracoes"] == 8 for x in r["execucoes"])


def test_estudo_real_toy_preserva_matriz_e_historico_compacto(repositorio, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setattr(diagnostico_alns, "TREINO_UFES", ("toy_UFES",))
    monkeypatch.setattr(diagnostico_alns, "TREINO_UFES_HISTORICO", ("toy_UFES",))
    monkeypatch.setattr(diagnostico_alns, "RAIZ", repositorio)
    monkeypatch.setattr(diagnostico_alns.platform, "node", lambda: "VIXNBK235659")
    monkeypatch.setattr(diagnostico_alns, "codigo_em_execucao", lambda _: {"commit": "teste"})
    origem = repositorio / "data/instances/ufes/toy_UFES.ctt"
    origem.with_suffix(".txt").write_bytes(origem.read_bytes())
    selecionado = repositorio / "config/ufes/alns_selecionado.json"
    cfg = json.loads(selecionado.read_bytes())
    cfg["parametros"]["iters"] = 4
    selecionado.write_text(json.dumps(cfg), encoding="utf-8")
    config = repositorio / "config/ufes/diagnostico_toy.toml"
    config.write_text('versao=1\nconfiguracao="config/ufes/alns_selecionado.json"\n'
                      'iters=4\ninstancias=["toy_UFES"]\nsementes=[31,37]\n'
                      'modos=["selecao_reativa"]\n[estudo]\n'
                      'maquina="VIXNBK235659"\nsementes=[41,43]\n'
                      'ruidos=[0.0]\npenalidades=[1000.0]\niters_ampliado=8\n',
                      encoding="utf-8")
    saida = repositorio / "outputs/ufes/alns/campanhas/estudo_toy"
    r = diagnostico_alns.executar(config, saida, raiz=repositorio, estudo=True,
                                 maquina_livre=True)
    assert r["completo"] and len(r["execucoes"]) == 10
    assert {p.name for p in saida.iterdir()} == {"catalogo.json", "estado.json", "resumo.json"}
    assert all(x["factivel"] and "parametros" not in x for x in r["execucoes"])
    assert {x["iteracoes"] for x in r["execucoes"]} == {4, 8}
    assert json.loads((saida / "estado.json").read_bytes())["estado"] == "completa"
    antes = (saida / "resumo.json").read_bytes()
    with pytest.raises(FileExistsError):
        diagnostico_alns.executar(config, saida, raiz=repositorio, estudo=True,
                                 maquina_livre=True)
    assert (saida / "resumo.json").read_bytes() == antes


def test_target_reativo_real_e_cache(repositorio, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setattr(adaptadores, "__file__", str(
        repositorio / "timetable/experiments/comparacao/adaptadores.py"))
    p = modelo("ufes", "alns", espaco_parametros="padrao")
    p.update(etapa="sintonia", nome="referencia", tempo_total_s=2, max_experiments=20,
             seeds_irace=[17],
             instancias=["toy"], instancias_sintonia=["toy"])
    p["particoes"] = {"treino": ["toy"], "validacao": [], "avaliacao_final": [], "descritivo": []}
    p["entradas"] = {"toy": {
        "arquivo": "data/instances/ufes/toy_UFES.ctt",
        "inicial": f"{diagnostico_alns.INICIAIS}/toy_UFES/melhor.json", "seed_construcao": 42}}
    pasta = tmp_path / "campanha"
    campanha.preparar(p, pasta, preservado=False)
    rodada = pasta / "rodadas/r01"
    rodada.mkdir(parents=True)
    base, _ = adaptadores.parametros(p, p["configuracoes"][0])
    vals = {k: base[k] for k in sintonia.dominios(p)}
    args = [str(pasta), str(rodada), "c1_i1_s7", "toy", "7"]
    args.extend(x for k, v in vals.items() for x in (k, str(v)))
    sintonia.target(args)
    primeiro = capsys.readouterr().out
    sintonia.target(args)
    assert capsys.readouterr().out == primeiro
    recibo = json.loads((rodada / "avaliacoes/c1_i1_s7/conclusao.json").read_bytes())
    r = ler_registro(rodada / "avaliacoes/c1_i1_s7" / recibo["registro"])
    assert r["parametros_alns"]["selecao_operador"] == "selecao_reativa"
    assert r["depois"]["avaliacao"]["hard_ok"]
