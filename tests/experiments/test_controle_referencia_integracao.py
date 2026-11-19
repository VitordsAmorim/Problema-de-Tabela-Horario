"""Executa controles ALNS UFES na Toy com persistência e retomada reais."""

import copy

import pytest

from timetable.experiments.comparacao import campanha, exposicao, iniciais, protocolo
from timetable.experiments.comparacao.analise import resumir
from timetable.experiments.comparacao.controle_referencia import controles
from timetable.experiments.comparacao.dados import modelo

pytestmark = pytest.mark.integracao


def test_controle_toy_real_matriz_completa_iniciais_medidas_e_retomada(repositorio, monkeypatch):
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    validar = protocolo.validar_plano
    monkeypatch.setattr(iniciais, "validar_plano", lambda p, r, **kw: validar(
        p, r, preservado=False, conferir_iniciais=kw.get("conferir_iniciais", True)))
    p = modelo("ufes", "alns", espaco_parametros="padrao")
    treino = copy.deepcopy(p["particoes"]["treino"])
    p.update(instancias=["toy_UFES"], tempo_total_s=2)
    p["particoes"] = {
        "treino": ["toy_UFES"], "validacao": [], "avaliacao_final": [], "descritivo": [],
    }
    p["entradas"]["toy_UFES"] = {"arquivo": "data/instances/ufes/toy_UFES.ctt"}
    pasta = repositorio / "outputs/ufes/solucoes_construtivas/campanhas/controle_toy"
    p = iniciais.preparar_iniciais(p, pasta, repositorio / "plano_toy.json")
    p["particoes"]["treino"] = treino
    p["particoes"]["avaliacao_final"] = ["toy_UFES"]
    referencia = p["configuracoes"][0]
    selecionada = {"id": "elite", "parametros": {"razao_declinio": 0.02}}
    p.update(
        nome="controle_toy", etapa="controle_referencia", parallel=1,
        configuracoes=controles(p, selecionada, [referencia]), sementes=[901, 902],
        decisoes_experimentais={"sementes_final": [901, 902]},
        selecao_origem={"tipo": "proveniencia_sintetica_do_teste"},
    )
    # A Toy não é teste reservado científico nem foi sintonizada. Só a origem e a
    # aprovação nominal são sintéticas; execução, inicial, ambiente e recibos são reais.
    monkeypatch.setattr(protocolo, "conferir_origem", lambda *_: None)
    monkeypatch.setattr(exposicao, "conferir_teste_ufes", lambda *_: None)
    destino = repositorio / "outputs/ufes/alns/campanhas/controle_toy"
    campanha.preparar(p, destino)
    assert campanha.executar_plano(destino)["completa"]
    recibos = {f: f.read_bytes() for f in destino.glob("tentativas/*/*/conclusao.json")}
    assert len(recibos) == 4
    assert campanha.executar_plano(destino)["completa"]
    assert recibos == {f: f.read_bytes() for f in destino.glob("tentativas/*/*/conclusao.json")}
    r = resumir(destino)
    assert len(r["grupos"]) == 2
    assert all(g["taxa_factivel"] == 1 and g["n_execucoes"] == 2 for g in r["grupos"])
    assert r["configuracao_congelada"] == "selecionado"
    assert r["controle_referencia"]["pares"][0]["todos_pares_factiveis"]
    next(iter(recibos)).unlink()
    with pytest.raises(ValueError, match="Matriz incompleta"):
        resumir(destino)
    p["entradas"]["toy_UFES"].pop("medicao_construcao")
    with pytest.raises(ValueError, match="comprovante"):
        validar(p, repositorio, preservado=True)
