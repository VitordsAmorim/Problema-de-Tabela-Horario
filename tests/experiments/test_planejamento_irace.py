"""Decisões de amostragem são anteriores aos resultados do racing."""

import pytest

from timetable.experiments.comparacao import planejamento

pytestmark = pytest.mark.rapido


@pytest.fixture
def argumentos(monkeypatch):
    monkeypatch.setattr(planejamento, "calibrar", lambda p, r: p)
    monkeypatch.setattr(planejamento, "validar_plano", lambda *a, **kw: {})
    return {
        "problema": "ufes", "nome": "alns_temporal", "resumo": {"sementes": [101, 211]},
        "tempo_total_s": 120, "parallel": 1, "max_experiments": 1000,
        "seeds_irace": [811, 821, 823], "sementes_selecao": [4001, 4002],
        "sementes_final": [5001, 5002], "decisao_treino": "Manter espaço após estudar o treino",
        "justificativa_orcamento": "Orçamento definido pelos custos medidos no piloto",
    }


@pytest.mark.parametrize("problema,n_treino,n_selecao", [("ufes", 6, 6),
                                                        ("itc2007_cbctt", 7, 7)])
def test_planejar_respeita_particoes_e_congela_amostra(argumentos, problema, n_treino, n_selecao):
    p = planejamento.montar_plano(**{**argumentos, "problema": problema})
    assert len(p["instancias"]) == n_treino
    assert len(p["particoes"][p["escopo_selecao"]]) == n_selecao
    assert not set(p["instancias"]) & set(p["particoes"]["avaliacao_final"])
    assert p["decisoes_experimentais"]["sementes_final"] == [5001, 5002]
    assert p["decisoes_experimentais"]["empate"].startswith("interromper")
    assert 1234567 in p["sementes_utilizadas"]


@pytest.mark.parametrize("campo,sementes", [
    ("sementes_selecao", [4001, 101]), ("sementes_final", [4001, 5001]),
    ("sementes_final", [5001, 1234567]), ("sementes_selecao", [4001, 4001]),
    ("seeds_irace", [2147483648]),
])
def test_recusa_reuso_ou_sementes_invalidas(argumentos, campo, sementes):
    with pytest.raises(ValueError):
        planejamento.montar_plano(**{**argumentos, campo: sementes})


def test_recusa_semente_de_historico_declarado(argumentos):
    with pytest.raises(ValueError, match="inéditos"):
        planejamento.montar_plano(**argumentos, sementes_utilizadas=[4002])


def test_resumo_iccsa_preserva_treino_e_representacao_do_brkga(argumentos):
    from timetable.solver.brkga.itc2007 import decodificador_itc

    perfil = {"genes_por_aula": 2, "motor_brkga": "api_cpp",
              "decodificador_brkga": decodificador_itc(2).versao}
    resumo = {"sementes": [862601, 862602],
              "plano": {"protocolo_iccsa": True, "perfil_brkga": perfil}}
    p = planejamento.montar_plano(**{**argumentos, "problema": "itc2007_cbctt",
                                     "tempo_total_s": 78, "metodo": "brkga", "resumo": resumo})
    assert p["protocolo_iccsa"] and p["particoes"]["validacao"] == []
    assert p["instancias"] == p["particoes"]["treino"]
    assert p["genes_por_aula"] == 2 and p["decodificador_brkga"] == perfil["decodificador_brkga"]


def test_ampliar_amostra_depois_do_racing_nao_e_permitido(argumentos):
    p = planejamento.montar_plano(**argumentos)
    planejamento.conferir_sementes_planejadas(p, "selecao", [4001, 4002])
    with pytest.raises(ValueError, match="decisão anterior"):
        planejamento.conferir_sementes_planejadas(p, "selecao", [4001, 4002, 4003])
    with pytest.raises(ValueError, match="decisão anterior"):
        planejamento.conferir_sementes_planejadas(p, "avaliacao_final", [5001, 5003])


def test_compatibilidade_com_plano_sem_nova_predeclaracao():
    planejamento.conferir_sementes_planejadas({}, "selecao", [31, 47])
