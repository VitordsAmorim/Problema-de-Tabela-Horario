"""Valida iniciais por factibilidade e o executor temporal real na Toy."""

import shutil

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import alns_pos_irace as fluxo
from timetable.experiments.comparacao import adaptadores, campanha, protocolo
from timetable.experiments.registros import ler_registro, listar_registros

pytestmark = pytest.mark.integracao


def test_preparacao_completa_retomada_e_alns_toy(repositorio, monkeypatch):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(protocolo.platform, "node", lambda: "Brisingr")
    c = fluxo.carregar(RAIZ)
    for relativo in (
        "outputs/acervo/ufes/derivados/alns_vix_24h/selecionados",
        "outputs/ufes/solucoes_construtivas/iniciais_fo_gulosa_treino_100",
    ):
        shutil.copytree(RAIZ / relativo, repositorio / relativo)
    pasta = fluxo.pastas(repositorio, c)
    m = fluxo.preparar(repositorio, c, pasta)
    p = m["plano"]
    assert len(m["tarefas"]) == 200 and not (pasta / "tentativas").exists()
    antes = {f: f.read_bytes() for f in pasta.rglob("*.json")}
    assert fluxo.preparar(repositorio, c, pasta) == m
    assert antes == {f: f.read_bytes() for f in pasta.rglob("*.json")}
    base = repositorio / "outputs/ufes/solucoes_construtivas/testes/atual/pos_irace"
    # Apenas construção e checagem hard com política já fixa; não busca ALNS nas reservadas.
    for n in p["particoes"]["avaliacao_final"]:
        e = p["entradas"][n]
        r = campanha.ler(repositorio / e["inicial"])
        assert r["melhor"]["avaliacao"]["hard_ok"]
        assert e["seed_construcao"] == 42
        assert set(r["resultados_construtivos"]) == set(c["construtivos_novas"])
    e = fluxo.inicial_nova(repositorio, {"arquivo": "data/instances/ufes/toy_UFES.ctt"},
                          base / "toy", c)
    p.update(tempo_total_s=2, instancias=["toy_UFES"], entradas={"toy_UFES": e})
    t = {"id": "toy_pos_irace", "instancia": "toy_UFES", "seed": 291}
    destino = base / "resultado_toy"
    adaptadores.executar(p, t, p["configuracoes"][0],
                        codigo={"tipo": "checkout_descartavel"}, destino=destino)
    r = ler_registro(listar_registros(destino)[0])
    assert r["depois"]["avaliacao"]["hard_ok"]
    assert r["contabilidade"]["limite_s"] == 2
    assert r["contabilidade"]["construcao_creditada_s"] > 0
    assert r["orcamento"]["criterio"] == "tempo"
