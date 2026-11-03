"""Confirmação da sintonia: referência exata, amostra congelada e pares finais."""

import copy

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.comparacao import analise
from timetable.experiments.comparacao.campanha import gravar
from timetable.experiments.comparacao.controle_referencia import plano_controle, resumir_controle
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.protocolo import (
    conferir_origem,
    identidade,
    tarefas,
    validar_plano,
)

pytestmark = pytest.mark.rapido


@pytest.fixture
def final(tmp_path, monkeypatch):
    selecao = modelo("itc2007_cbctt", "alns")
    selecao.update(
        etapa="selecao", tempo_total_s=60, dados_aprovados=True,
        sementes=[701, 702], sementes_utilizadas=[101, 211],
        decisoes_experimentais={"sementes_selecao": [701, 702], "sementes_final": [901, 902]},
    )
    selecao["configuracoes"].append({"id": "elite", "parametros": {"fracao_piora_inicial": 0.25}})
    resumo = {"vencedor_sem_empate": "elite"}
    monkeypatch.setattr(analise, "resumir", lambda _: resumo)
    manifesto = {"plano": selecao, "codigo": {"tipo": "teste"}}
    manifesto["sha256"] = identidade(manifesto)
    gravar(tmp_path / "manifesto.json", manifesto)
    p = copy.deepcopy(selecao)
    p.update(
        etapa="avaliacao_final", configuracoes=[p["configuracoes"][1]],
        sementes=[901, 902], sementes_utilizadas=[101, 211, 701, 702],
        instancias=p["particoes"]["avaliacao_final"],
        selecao_origem={"pasta": str(tmp_path), "manifesto_sha256": manifesto["sha256"],
                        "resumo_sha256": identidade(resumo)},
    )
    return p


def test_controle_preserva_final_iniciais_protocolo_e_alterna_ordem(final):
    antes = copy.deepcopy(final)
    p = plano_controle(final, "controle")
    assert final == antes
    for campo in ("entradas", "tempo_total_s", "sementes", "selecao_origem"):
        assert p[campo] == final[campo]
    assert [c["id"] for c in p["configuracoes"]] == ["selecionado", "referencia"]
    validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    conferir_origem(p, {"tipo": "teste"})
    ts = tarefas(p)
    assert len(ts) == 2 * 7 * 2
    assert [t["configuracao"] for t in ts[:4]] == [
        "selecionado", "referencia", "referencia", "selecionado",
    ]
    assert ts[0]["seed"] == ts[1]["seed"]
    assert ts[0]["instancia"] == ts[1]["instancia"]
    p["etapa"] = "avaliacao_final"
    with pytest.raises(ValueError, match="uma configuração congelada"):
        validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)


@pytest.mark.parametrize("mudanca", ["semente", "parallel", "treino"])
def test_controle_recusa_mudar_amostra_ou_orcamento(final, mudanca):
    p = plano_controle(final, "controle")
    if mudanca == "semente":
        p["sementes"] = [999, 1000]
    elif mudanca == "parallel":
        p["parallel"] = 2
    else:
        p["instancias"] = p["particoes"]["treino"]
    with pytest.raises(ValueError):
        validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)


@pytest.mark.parametrize("mudanca", ["referencia", "rotulos", "orcamento", "historico"])
def test_controle_recusa_origem_modificada(final, mudanca):
    p = plano_controle(final, "controle")
    if mudanca == "referencia":
        p["configuracoes"][1]["parametros"]["fracao_piora_inicial"] = 0.3
    elif mudanca == "rotulos":
        a, b = p["configuracoes"]
        a["id"], b["id"] = b["id"], a["id"]
    elif mudanca == "orcamento":
        p["tempo_total_s"] = 120
    else:
        p["sementes_utilizadas"] = []
    with pytest.raises(ValueError):
        conferir_origem(p, {"tipo": "teste"})


def test_referencia_vencedora_nao_duplica_execucao_nem_inventa_contraste(final, monkeypatch):
    from pathlib import Path

    from timetable.experiments.comparacao.campanha import ler

    pasta = Path(final["selecao_origem"]["pasta"])
    m = ler(pasta / "manifesto.json")
    final["configuracoes"] = [m["plano"]["configuracoes"][0]]
    resumo = {"vencedor_sem_empate": "referencia"}
    monkeypatch.setattr(analise, "resumir", lambda _: resumo)
    final["selecao_origem"]["resumo_sha256"] = identidade(resumo)
    p = plano_controle(final, "controle")
    assert len(p["configuracoes"]) == 1
    conferir_origem(p, {"tipo": "teste"})
    validar_plano(p, RAIZ, preservado=False, conferir_iniciais=False)
    r = resumir_controle(p, [])
    assert r["configuracoes_identicas"]
    assert "motivo" in r["inferencia_por_instancia"]


def test_inferencia_usa_instancias_e_recusa_excluir_pares_inviaveis(final):
    p = plano_controle(final, "controle")
    linhas = [{"tarefa": t, "observacao": {"factivel": True,
               "fo": 10 if t["configuracao"] == "selecionado" else 20}}
              for t in tarefas(p)]
    r = resumir_controle(p, linhas)
    assert r["inferencia_por_instancia"]["n_instancias"] == 7
    assert r["sensibilidade_sem_equivalentes_ao_treino"]["inferencia"]["n_instancias"] == 6
    assert all(x["vitorias_selecionado"] == 2 for x in r["pares"])
    linhas[0]["observacao"].update(factivel=False, fo=None)
    r = resumir_controle(p, linhas)
    assert r["pares"][0]["diferenca_referencia_menos_selecionado"]["n"] == 0
    assert "motivo" in r["inferencia_por_instancia"]


def test_resumo_final_nao_se_torna_uma_nova_selecao(final, tmp_path, monkeypatch):
    p = plano_controle(final, "controle")
    m = {"plano": p, "sha256": "teste", "entradas_sha256": {
        p["entradas"][n]["arquivo"]: n for n in p["instancias"]
    }}
    linhas = [{"tarefa": t, "observacao": {"factivel": True, "tempo": 60,
               "fo": 10 if t["configuracao"] == "referencia" else 20},
               "registro": {}}
              for t in tarefas(p)]
    monkeypatch.undo()
    monkeypatch.setattr(analise, "resultados", lambda _: (m, linhas))
    monkeypatch.setattr(analise, "eventos", lambda _: [])
    resumo = analise.resumir(tmp_path)
    assert resumo["vencedor_sem_empate"] is None
    assert resumo["configuracao_congelada"] == "selecionado"
    assert resumo["ranking"][0]["configuracao"] == "referencia"
    assert resumo["uso"] == "avaliacao_configuracao_congelada"
