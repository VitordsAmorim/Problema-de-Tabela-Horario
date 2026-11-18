"""O piloto de faixas diagnostica um fator por vez sem repartir a sintonia."""

import copy

import pytest

from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.faixas_ufes import PONTOS_FAIXAS, configuracoes_faixas
from timetable.experiments.comparacao.piloto import matriz_piloto, plano_piloto

pytestmark = pytest.mark.rapido


def test_faixas_preservam_referencia_e_variam_somente_um_fator():
    referencia = modelo("ufes", "alns")["configuracoes"][0]
    antes = copy.deepcopy(referencia)
    configuracoes = configuracoes_faixas(referencia)
    assert referencia == antes
    assert len(configuracoes) == 21
    assert configuracoes[0] == referencia
    assert len({c["id"] for c in configuracoes}) == len(configuracoes)
    for cfg in configuracoes[1:]:
        diferentes = {k for k, v in cfg["parametros"].items()
                      if referencia["parametros"][k] != v}
        assert diferentes == {cfg["fator_diagnostico"]}
        assert cfg["parametros"][cfg["fator_diagnostico"]] == cfg["valor_diagnostico"]
    for nome, pontos in PONTOS_FAIXAS.items():
        assert set(pontos) <= {cfg["parametros"][nome] for cfg in configuracoes}


def test_perfil_faixas_tem_custo_explicito_e_somente_treino_ufes():
    plano = plano_piloto("ufes", 180, [101, 211], perfil="faixas")
    assert plano["perfil_piloto"] == "faixas"
    assert set(plano["configuracoes_piloto"]) == {"alns"}
    assert not plano["representativas"]  # Não satisfaz a guarda da calibração de vazão.
    tarefas = matriz_piloto(plano, 1)
    assert len(tarefas) == 252
    assert sum(t["limite_s"] for t in tarefas) == 45360
    assert set(t["instancia"] for t in tarefas) == set(plano["particoes"]["treino"])


def test_perfil_vazao_continua_com_referencia_leve_e_ampla():
    plano = plano_piloto("ufes", 180, [101], metodos=["alns"], representativas=True)
    assert plano["perfil_piloto"] == "vazao"
    assert [c["id"] for c in plano["configuracoes_piloto"]["alns"]] == [
        "referencia", "leve", "ampla"]


@pytest.mark.parametrize("problema,opcoes", [
    ("itc2007_cbctt", {}),
    ("ufes", {"metodos": ["brkga"]}),
    ("ufes", {"metodos": ["alns", "brkga"]}),
    ("ufes", {"representativas": True}),
])
def test_faixas_recusam_outro_problema_metodo_ou_uso_como_vazao(problema, opcoes):
    with pytest.raises(ValueError, match="faixas"):
        plano_piloto(problema, 180, [101], perfil="faixas", **opcoes)


def test_faixas_nao_recomendam_nem_calibram_b_e_horizonte():
    from timetable.experiments.comparacao.piloto import calibrar, recomendacoes

    plano = plano_piloto("ufes", 180, [101], perfil="faixas")
    assert recomendacoes(plano, []) == []
    with pytest.raises(ValueError, match="perfil vazao"):
        calibrar(plano, {"perfil_piloto": "faixas"})


@pytest.mark.parametrize("perfil", ["vazao", "faixas"])
def test_plano_explicito_rebaseia_todas_variacoes_e_dispensa_inicial_pronta(perfil):
    from timetable.experiments.comparacao.piloto import aplicar_referencia_piloto

    ref = modelo("ufes", "alns")
    ref["configuracoes"][0]["parametros"]["temperatura_inicial"] = 100
    for nome in ref["particoes"]["treino"]:
        ref["entradas"][nome]["inicial"] = "PREENCHER.json"
    plano = plano_piloto("ufes", 180, [101], metodos=["alns"], perfil=perfil,
                         representativas=perfil == "vazao")
    aplicar_referencia_piloto(plano, ref)
    for cfg in plano["configuracoes_piloto"]["alns"]:
        if cfg.get("fator_diagnostico") != "temperatura_inicial":
            assert cfg["parametros"]["temperatura_inicial"] == 100


def test_referencia_legada_nao_se_mistura_com_temperaturas_absolutas():
    from timetable.experiments.comparacao.piloto import aplicar_referencia_piloto

    ref = modelo("ufes", "alns", espaco_parametros="padrao")
    plano = plano_piloto("ufes", 180, [101], metodos=["alns"], representativas=True)
    aplicar_referencia_piloto(plano, ref)
    assert plano["espaco_parametros"] == "padrao"
    for cfg in plano["configuracoes_piloto"]["alns"]:
        assert cfg["parametros"]["razao_declinio"] == 0.0476
        assert "temperatura_inicial" not in cfg["parametros"]
