"""Contratos do cruzamento completo, blocos e separação treino/teste."""
from dataclasses import asdict

import pytest

from scripts.experimentos.sensibilidade_operadores import (
    INSTANCIAS_TESTE,
    INSTANCIAS_TREINO,
    NOMES_DESTROY,
    NOMES_REPAIR,
    _params_da_tarefa,
    main,
    montar_tarefas,
)
from timetable.experiments.fatorial import resumir_fatorial

pytestmark = pytest.mark.rapido


def test_fatorial_cruza_todos_os_pares_com_referencia_reativa():
    params = {"temperatura_inicial": 50}
    tarefas = montar_tarefas(INSTANCIAS_TREINO, [42, 43], 2400, params, 740)
    assert len(tarefas) == 177 * 2 * 2
    assert tarefas == montar_tarefas(INSTANCIAS_TREINO, [42, 43], 2400, params, 740)
    for t in tarefas:
        p = _params_da_tarefa(t)
        assert p["iters"] == 740 and p["max_iters_sem_melhoria"] == 741
        assert p["tempo_max_s"] == 2400 and p["temperatura_inicial"] == 50
        assert p["selecao_operador"] == "selecao_reativa"
        if t.tipo == "par":
            assert p["destroy_ops_ativos"] == [t.destroy]
            assert p["repair_ops_ativos"] == [t.repair]
        else:
            assert t.configuracao == "base"
            assert "destroy_ops_ativos" not in p
    for inst in INSTANCIAS_TREINO:
        for seed in [42, 43]:
            pares = {(t.destroy, t.repair) for t in tarefas
                     if t.instancia == inst and t.semente == seed and t.tipo == "par"}
            assert pares == {(d, r) for d in NOMES_DESTROY for r in NOMES_REPAIR}


def exemplo():
    params = {"destroy_ops_ativos": NOMES_DESTROY[:2], "repair_ops_ativos": NOMES_REPAIR[:2]}
    ts = montar_tarefas(INSTANCIAS_TREINO[:1], [42], 2400, params, 740)
    assert len(ts) == 5
    valores = [[10, 20], [30, 60]]
    rs = []
    for t in ts:
        y = (25 if t.tipo == "base" else
             valores[NOMES_DESTROY.index(t.destroy)][NOMES_REPAIR.index(t.repair)])
        rs.append({"configuracao": t.configuracao, "instancia": "ALG_20232", "semente": 42,
                   "destroy": t.destroy, "repair": t.repair, "fo_best": y, "tempo_s": 1,
                   "status": "concluida", "hard_ok": True, "orcamento_completo": True,
                   "inicial_sha256": "abc", "iteracoes": 740, "iters_orcamento": 740})
    return rs, [asdict(t) for t in ts]


def test_efeitos_e_interacoes_conhecidos():
    rs, ts = exemplo()
    resumo = resumir_fatorial(rs, ts)
    assert resumo["campanha_completa"]
    efeitos = {(e["medida"], e["destroy"], e["repair"]): e["media"]
               for e in resumo["efeitos"]}
    d, r = NOMES_DESTROY[0], NOMES_REPAIR[0]
    assert efeitos["efeito_destroy", d, ""] == -15
    assert efeitos["efeito_repair", "", r] == -10
    assert efeitos["interacao", d, r] == 5
    assert efeitos["delta_base", d, r] == -15
    assert all(e["n"] == 1 and e["desvio_amostral"] is None for e in resumo["efeitos"])


@pytest.mark.parametrize("mudanca", [
    {"status": "erro"}, {"hard_ok": False}, {"orcamento_completo": False},
    {"iteracoes": 739}, {"inicial_sha256": "diferente"}, {"fo_best": float("nan")},
    {"tempo_s": float("inf")}, {"iters_orcamento": 200}, {"destroy": "errado"},
])
def test_bloco_incompleto_nao_produz_efeitos(mudanca):
    rs, ts = exemplo()
    next(r for r in rs if r["configuracao"] != "base").update(mudanca)
    resumo = resumir_fatorial(rs, ts)
    assert not resumo["campanha_completa"] and resumo["efeitos"] == []


def test_sem_base_e_sem_celula_nao_calcular_cruzamento():
    rs, ts = exemplo()
    assert not resumir_fatorial([r for r in rs if r["configuracao"] != "base"], ts)[
        "campanha_completa"]
    assert not resumir_fatorial(rs[:-1], ts)["campanha_completa"]
    with pytest.raises(ValueError, match="duplicado"):
        resumir_fatorial(rs + rs[:1], ts)


@pytest.mark.parametrize("argumentos", [
    ["--instancias", INSTANCIAS_TESTE[0]], ["--seeds", "42", "42"],
    ["--iters", "0"], ["--processos", "0"], ["--sementes", "0"],
    ["--tempo-max-s", "nan"],
])
def test_cli_rejeita_vazamento_teste_e_orcamentos_invalidos(argumentos, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    with pytest.raises(SystemExit) as exc:
        main(["--modo", "triagem", *argumentos])
    assert exc.value.code == 2
