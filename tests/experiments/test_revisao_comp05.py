"""Limites do novo treino e isolamento da campanha anterior do ITC."""

from unittest.mock import Mock

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import revisao_comp05 as rev
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.campanha import gravar, ler
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import identidade
from timetable.experiments.comparacao.sintonia import arquivo_parametros, valores_configuracao

pytestmark = pytest.mark.rapido


@pytest.fixture
def plano(tmp_path):
    d = ler(RAIZ / rev.CONFIG)
    cfg = ler(RAIZ / "config/itc2007/cb_ctt/itc.json")
    p = modelo("itc2007_cbctt", "brkga", iccsa=True)
    p.update(nome=rev.ORIGINAL, etapa="sintonia", max_experiments=300,
             seeds_irace=cfg["seeds_irace"]["brkga_uma_chave"],
             calibracao_temporal={"dominio": [3, 16]},
             decisoes_experimentais={"sementes_final": cfg["sementes_final"]})

    def registrar(nome, plano):
        m = {"codigo": {"commit": d["origem"]["revisao"]}, "plano": plano}
        m["sha256"] = identidade(m)
        gravar(tmp_path / rev.AREA / nome / "manifesto.json", m)
        return m["sha256"]

    a = registrar(rev.ORIGINAL, p)
    nome = rev.ORIGINAL + "_selecao"
    b = registrar(nome, {"sintonia_origem": {"manifesto_sha256": a},
                         "sementes_utilizadas": [1234567], "sementes": cfg["sementes_selecao"]})
    resumo = tmp_path / rev.AREA / nome / "resumo.json"
    gravar(resumo, {"manifesto_sha256": b, "vencedor_sem_empate": None})
    d["origem"].update(racing_sha256=a, selecao_sha256=b, resumo_sha256=rev.sha256_arquivo(resumo))
    gravar(tmp_path / rev.CONFIG, d)
    return rev.plano_revisado(tmp_path)


def test_apenas_revisao_limita_rcl_no_target_e_na_selecao(plano):
    valores = dict(populacao=16, fracao_elite=0.2, fracao_mutantes=0.1, probabilidade_elite=0.7)
    for rcl in (2, 3, 8, 9):
        cfg = {**valores, "rcl_tamanho": rcl}
        if rcl in (3, 8):
            assert valores_configuracao(plano, cfg) == cfg
            assert parametros(plano, {"parametros": cfg})[1] == rcl
        else:
            with pytest.raises(ValueError, match="rcl_tamanho"):
                valores_configuracao(plano, cfg)
            with pytest.raises(ValueError, match="RCL"):
                parametros(plano, {"parametros": cfg})
    for mudanca in ({"genes_por_aula": 2}, {"problema": "ufes"}, {"metodo": "alns"}):
        with pytest.raises(ValueError, match="exclusiva"):
            arquivo_parametros({**plano, **mudanca})
    original = modelo("itc2007_cbctt", "brkga", iccsa=True)
    original["calibracao_temporal"] = {"dominio": [3, 16]}
    assert valores_configuracao(original, {**valores, "rcl_tamanho": 2})["rcl_tamanho"] == 2


def test_reserva_propria_nao_oculta_colisao_no_acervo(tmp_path, plano):
    controle = tmp_path / "controle"
    assert rev.conferir_reservas(tmp_path, plano, controle)["colisoes"] == 0
    gravar(tmp_path / rev.AREA / "outra/manifesto.json", {"seed": 864013})
    with pytest.raises(ValueError, match="864013"):
        rev.conferir_reservas(tmp_path, plano, controle)
    gravar(tmp_path / rev.AREA / (rev.ORIGINAL + "_selecao") / "resumo.json", {})
    with pytest.raises(ValueError, match="Origem divergente"):
        rev.plano_revisado(tmp_path)


def test_maquina_e_lote_anterior(tmp_path, monkeypatch):
    monkeypatch.setattr(rev.platform, "node", lambda: "brisingr")
    with pytest.raises(ValueError, match="VIX"):
        rev.main(["executar"])
    with pytest.raises(ValueError, match="Aguarde"):
        rev.conferir_duas_chaves(tmp_path)
    gravar(tmp_path / rev.AREA / rev.DUAS / "resumo.json", {})
    p = {"nome": rev.DUAS, "genes_por_aula": 2, "etapa": "selecao"}
    monkeypatch.setattr(rev, "resultados", lambda _: ({"plano": p}, [None] * 629))
    with pytest.raises(ValueError, match="630"):
        rev.conferir_duas_chaves(tmp_path)


def test_fluxo_completo_retomada_e_bloqueios(tmp_path, plano, monkeypatch):
    pasta = tmp_path / rev.AREA / plano["nome"]
    eventos = []
    monkeypatch.setattr(rev, "preparar", lambda p, destino: eventos.append(destino))
    monkeypatch.setattr(rev, "rodar_irace", lambda pasta, r: eventos.append("racing"))
    monkeypatch.setattr(rev, "executar_plano", lambda destino: eventos.append("selecao"))
    d = plano["decisoes_experimentais"]
    s = {**plano, "nome": plano["nome"] + "_selecao", "sementes": d["sementes_selecao"],
         "etapa": "selecao"}
    assert len(rev.tarefas(s)) == 70
    selecionar = Mock(return_value=s)
    monkeypatch.setattr(rev, "plano_selecao", selecionar)
    monkeypatch.setattr(rev, "resumir", lambda _: {"vencedor_sem_empate": None})
    with pytest.raises(ValueError, match="inconclusiva"):
        rev.executar_treino(tmp_path, plano, "Rscript", "executar")
    assert eventos == [pasta, "racing", tmp_path / rev.AREA / s["nome"], "selecao"]
    selecionar.assert_called_once_with(pasta, nome=s["nome"], sementes=s["sementes"])
    gravar(pasta / "manifesto.json", {})
    eventos.clear()
    monkeypatch.setattr(rev, "resumir", lambda _: {"vencedor_sem_empate": "referencia"})
    rev.executar_treino(tmp_path, plano, "Rscript", "selecao")
    assert eventos == [pasta, tmp_path / rev.AREA / s["nome"], "selecao"]
    for seed in (864011, 865001):
        eventos.clear()
        s["sementes_utilizadas"] = [seed]
        with pytest.raises(ValueError, match="sorteada"):
            rev.executar_treino(tmp_path, plano, "Rscript", "racing")
        assert eventos == [pasta, "racing"]
