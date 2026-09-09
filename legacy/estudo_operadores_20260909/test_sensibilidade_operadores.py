"""Contratos da ablação: um fator, pares válidos e separação treino/teste."""

from dataclasses import replace

import pytest

from scripts.sensibilidade_operadores import (
    INSTANCIAS_TREINO, INSTANCIAS_TESTE, NOMES_DESTROY, NOMES_REPAIR,
    _params_da_tarefa, main, montar_tarefas, par_valido, resumir,
)
from timetable.experiments.config_io import carregar_config_experimento
from tests.conftest import RAIZ


def test_ablate_um_operador_preserva_toml_semente_e_orcamento():
    params = carregar_config_experimento(RAIZ / "config" / "experimento.toml")["parametros"]["alns"]
    tarefas = montar_tarefas(INSTANCIAS_TREINO, [42, 43], 2400, params, 740)
    assert len(tarefas) == 28 * 2 * 2
    for t in tarefas:
        efetivos = _params_da_tarefa(t)
        assert efetivos["iters"] == 740
        assert efetivos["max_iters_sem_melhoria"] == 741
        assert efetivos["tempo_max_s"] == 2400
        base = _params_da_tarefa(replace(t, tipo="base", operador_removido=""))
        if t.tipo == "base":
            assert efetivos == base
        else:
            chave = "destroy_ops_ativos" if t.tipo == "destroy" else "repair_ops_ativos"
            catalogo = NOMES_DESTROY if t.tipo == "destroy" else NOMES_REPAIR
            assert efetivos.pop(chave) == [n for n in catalogo if n != t.operador_removido]
            base.pop(chave, None)
            assert efetivos == base


def test_respeita_portfolio_reduzido_do_toml():
    params = {"destroy_ops_ativos": NOMES_DESTROY[:2], "repair_ops_ativos": NOMES_REPAIR[:2]}
    ts = montar_tarefas(INSTANCIAS_TREINO[:1], [42], 2400, params, 740)
    assert len(ts) == 5
    assert _params_da_tarefa(ts[1])["destroy_ops_ativos"] == NOMES_DESTROY[1:2]
    assert params["destroy_ops_ativos"] == NOMES_DESTROY[:2]


def linha(inst="ALG", seed=42, tipo="base", fo=10, **kw):
    return {"instancia": inst, "semente": seed, "tipo": tipo,
            "operador_removido": "op" if tipo != "base" else "",
            "status": "concluida", "hard_ok": True, "orcamento_completo": True,
            "iteracoes": 740, "iters_orcamento": 740, "inicial_sha256": "abc",
            "fo_best": fo, "tempo_s": 1, **kw}


@pytest.mark.parametrize("alteracao", [
    {"status": "erro"}, {"hard_ok": False}, {"orcamento_completo": False},
    {"iteracoes": 739}, {"inicial_sha256": "diferente"}, {"fo_best": float("nan")},
    {"iters_orcamento": 200, "iteracoes": 200},
])
def test_pares_incomparaveis_nao_entram_na_media(alteracao):
    b = linha()
    r = linha(tipo="destroy", **alteracao)
    assert not par_valido(r, b)
    resumo = resumir([b, r])[0]
    assert resumo["n_pares_invalidos"] == 1
    assert resumo["delta_medio"] is None
    assert not resumo["comparacao_completa"]


def test_sem_base_nao_resumir_como_contribuicao():
    r = resumir([linha(tipo="destroy")])[0]
    assert r["n_pares_validos"] == 0 and r["delta_medio"] is None


def test_resumo_separa_instancias_e_pareia_sementes():
    rs = [linha(fo=1000), linha(tipo="destroy", fo=1005),
          linha(seed=43, fo=900), linha(seed=43, tipo="destroy", fo=895),
          linha(inst="VIX", fo=11), linha(inst="VIX", tipo="destroy", fo=12)]
    a, b = resumir(rs)
    assert a["delta_medio"] == 0 and a["n_pares_validos"] == 2
    assert a["pares_piorou"] == a["pares_melhorou"] == 1
    assert b["instancia"] == "VIX" and b["delta_medio"] == 1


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
