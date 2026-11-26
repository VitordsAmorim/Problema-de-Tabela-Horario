"""A seleção do complemento decorre de atingir a FO certificada na primeira hora."""

import json
from pathlib import Path

import pytest

from timetable.experiments.milp_complementar import selecionar_pares
from timetable.experiments.milp_referencias import IDENTIDADES

pytestmark = pytest.mark.rapido


@pytest.fixture
def linhas() -> dict:
    dados = {}
    for nome, alvo, fo_highs, fo_glpk in (("toy_UFES", 25, 25, 25), ("ALG_20261", 715, 745, 1110)):
        for solver, fo in (("cplex", alvo), ("highs", fo_highs), ("glpk", fo_glpk)):
            dados[nome, solver] = {
                **{chave: nome + chave for chave in IDENTIDADES},
                "fo": fo, "factivel": True, "otimo_comprovado": solver == "cplex",
                "registro": f"resultados/{nome}/{solver}_seed7.json",
            }
    return dados


def test_alvo_atingido_sem_prova_nao_entra_e_alvo_vem_do_certificado(linhas):
    pares = {"highs": ["ALG_20261"], "glpk": ["ALG_20261"]}
    tarefas = selecionar_pares(linhas, pares)
    assert list(tarefas) == [("ALG_20261", "highs"), ("ALG_20261", "glpk")]
    alvo = tarefas["ALG_20261", "highs"]
    assert (alvo["fo_alvo"], alvo["fo_1h"]) == (715, 745)
    assert alvo["registro_certificado"] == "resultados/ALG_20261/cplex_seed7.json"
    assert alvo["registro_1h"] == "resultados/ALG_20261/highs_seed7.json"
    assert alvo["linear_sha256"] == linhas["ALG_20261", "cplex"]["linear_sha256"]


@pytest.mark.parametrize("solver,campo,valor,mensagem", [
    ("glpk", "fo", 715, "Pares previstos"),
    ("highs", "fo", 714, "inferior ao ótimo"),
    ("cplex", "otimo_comprovado", False, "Certificado"),
    ("glpk", "linear_sha256", "outra matriz", "identidade incompatível"),
])
def test_recusa_divergencias_nos_registros_de_uma_hora(linhas, solver, campo, valor, mensagem):
    linhas["ALG_20261", solver][campo] = valor
    with pytest.raises(ValueError, match=mensagem):
        selecionar_pares(linhas, {"highs": ["ALG_20261"], "glpk": ["ALG_20261"]})


def test_configuracao_seleciona_os_14_pares():
    config = Path(__file__).resolve().parents[2] / "config/ufes/milp_tempo_ate_otimo.json"
    pares = json.loads(config.read_bytes())["pares"]
    reais = {f"{campus}_{semestre}" for campus in ("ALG", "VIX")
             for semestre in ("20232", "20241", "20251", "20252", "20261", "20262")}
    assert set(pares) == {"highs", "glpk"}
    assert pares["highs"] == ["ALG_20261", "ALG_20262"]
    assert set(pares["glpk"]) == reais and len(pares["glpk"]) == 12
