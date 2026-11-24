"""Proteções contra exposição ao treino, ablação confundida e vantagem após o prazo."""

import copy
import json
import zipfile

import pytest

from timetable.experiments.comparacao.ablacao import conferir_configuracoes, plano_ablacao
from timetable.experiments.comparacao.adaptadores import custo_irace, observacao
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.execucao_pareada import ordem_pareada
from timetable.experiments.comparacao.exposicao import conferir_teste_ufes, usos_locais
from timetable.experiments.persistencia import sha256_bytes

pytestmark = pytest.mark.rapido


def salvar(path, objeto):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(objeto), encoding="utf-8")


@pytest.fixture
def teste_ufes(tmp_path):
    entrada = tmp_path / "data/instances/ufes/nova.txt"
    entrada.parent.mkdir(parents=True)
    entrada.write_bytes(b"entrada sintetica")
    p = {
        "particoes": {"avaliacao_final": ["nova"]},
        "entradas": {"nova": {"arquivo": "data/instances/ufes/nova.txt"}},
        "aprovacoes_ufes": {"nova": {
            "sha256": sha256_bytes(entrada.read_bytes()),
            "confirmacao_institucional": "Autor confirma dados",
            "auditoria_outras_maquinas": "Autor confirma ausência de influência",
            "exposicoes_sem_influencia": [],
        }},
    }
    return p, tmp_path, entrada


def test_teste_ufes_recusa_bytes_novos_e_reutilizacao_do_treino(teste_ufes):
    p, raiz, entrada = teste_ufes
    conferir_teste_ufes(p, raiz)
    entrada.write_bytes(b"entrada alterada")
    with pytest.raises(ValueError, match="confirmar instituição"):
        conferir_teste_ufes(p, raiz)
    p["aprovacoes_ufes"]["nova"]["sha256"] = sha256_bytes(entrada.read_bytes())
    (entrada.parent / "ALG_20232.txt").write_bytes(entrada.read_bytes())
    with pytest.raises(ValueError, match="usada no treino"):
        conferir_teste_ufes(p, raiz)


def test_exposicao_comprovada_impede_independencia_sem_acervo_local(tmp_path):
    from tests.apoio.caminhos import RAIZ
    from timetable.experiments.comparacao.exposicao import protocolo_ufes

    relativo = "config/ufes/protocolo.toml"
    protocolo = tmp_path / relativo
    protocolo.parent.mkdir(parents=True)
    protocolo.write_bytes((RAIZ / relativo).read_bytes())
    nome = "ALG_20252"
    vigente = protocolo_ufes(tmp_path)
    entrada = tmp_path / vigente["instancias"][nome]["arquivo"]
    entrada.parent.mkdir(parents=True)
    entrada.write_bytes((RAIZ / vigente["instancias"][nome]["arquivo"]).read_bytes())
    plano = {"particoes": {"avaliacao_final": [nome]},
             "entradas": {nome: vigente["instancias"][nome]},
             "aprovacoes_ufes": {nome: vigente["aprovacoes_ufes"][nome]}}
    assert not (tmp_path / "outputs").exists()
    assert usos_locais(tmp_path, [nome])["instancias"][nome] == []
    with pytest.raises(ValueError, match="uso anterior em sintonia.*não é independente"):
        conferir_teste_ufes(plano, tmp_path)


def test_piloto_conhecido_exige_declaracao_e_tuning_impede_teste(teste_ufes):
    p, raiz, entrada = teste_ufes
    path = raiz / "outputs/ufes/brkga/campanhas/piloto/manifesto.json"
    salvar(path, {"instancia_sha256": sha256_bytes(entrada.read_bytes()), "metodo": "brkga"})
    with pytest.raises(ValueError, match="uso anterior"):
        conferir_teste_ufes(p, raiz)
    e = usos_locais(raiz, ["nova"])["instancias"]["nova"][0]
    p["aprovacoes_ufes"]["nova"]["exposicoes_sem_influencia"] = [
        {**e, "justificativa": "Somente verificação funcional"}
    ]
    conferir_teste_ufes(p, raiz)
    salvar(path, {"plano": {"etapa": "sintonia", "instancias": ["nova"]}})
    with pytest.raises(ValueError, match="escolha de parâmetros"):
        conferir_teste_ufes(p, raiz)


def test_auditoria_inclui_zip_mas_nao_snapshot_nem_instancia_reservada(tmp_path):
    salvar(tmp_path / "outputs/fontes/manifesto.json", {"instancias": ["nova"]})
    salvar(tmp_path / "outputs/campanha/manifesto.json", {
        "plano": {"etapa": "sintonia", "instancias": ["treino"],
                  "particoes": {"avaliacao_final": ["nova"]}},
        "hashes": {"data/instances/ufes/nova.txt": "hash"},
    })
    path = tmp_path / "outputs/acervo/antiga.zip"
    path.parent.mkdir()
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("campanha/manifesto.json", json.dumps({"instancias": ["nova"]}))
        z.writestr("fontes/manifesto.json", json.dumps({"instancias": ["nova"]}))
    audit = usos_locais(tmp_path, ["nova"])
    assert not audit["erros"] and len(audit["instancias"]["nova"]) == 1
    assert ".zip!" in audit["instancias"]["nova"][0]["arquivo"]


def test_ablacao_muda_so_selecao_e_reserva_sementes():
    from timetable.experiments.comparacao.protocolo import tarefas

    p = modelo("ufes", "alns")
    p.update(etapa="avaliacao_final", tempo_total_s=10)
    controle = plano_ablacao(p, "ablacao", [701, 702])
    conferir_configuracoes(controle)
    controle["instancias"] = ["ALG_20261", "ALG_20262"]
    controle["sementes"] = [701]
    assert [t["configuracao"] for t in tarefas(controle)] == [
        "reativa", "uniforme", "uniforme", "reativa"]
    assert set(p["sementes"]) <= set(controle["sementes_utilizadas"])
    controle["configuracoes"][1]["parametros"]["fracao_destroy"] = 0.9
    with pytest.raises(ValueError, match="somente selecao_operador"):
        conferir_configuracoes(controle)
    assert len(p["configuracoes"]) == 1


def test_ablacao_recusa_vencedora_uniforme_com_condicionais_inativos():
    p = modelo("ufes", "alns")
    p.update(etapa="avaliacao_final", tempo_total_s=10, espaco_parametros="alns_ufes_selecao")
    p["configuracoes"][0]["parametros"]["selecao_operador"] = "uniforme"
    with pytest.raises(ValueError, match="reativa congelada"):
        plano_ablacao(p, "ablacao", [701, 702])


def test_teste_reservado_nao_pode_entrar_no_piloto():
    from tests.apoio.caminhos import RAIZ
    from timetable.experiments.comparacao.protocolo import validar_plano

    p = modelo("ufes", "alns")
    p["particoes"]["treino"] = ["ALG_20261"]
    p["particoes"]["avaliacao_final"] = []
    p.update(instancias=["ALG_20261"], tempo_total_s=10)
    with pytest.raises(ValueError, match="reservado UFES"):
        validar_plano(p, RAIZ, preservado=False)


def test_ablacao_resume_pares_sem_excluir_falha_do_efeito(tmp_path, monkeypatch):
    from timetable.experiments.comparacao import analise

    p = modelo("ufes", "alns")
    p.update(etapa="avaliacao_final", tempo_total_s=10, instancias=["ALG_20261", "ALG_20262"])
    p = plano_ablacao(p, "ablacao", [701, 702])
    m = {"plano": p, "sha256": "teste", "entradas_sha256": {
        p["entradas"][n]["arquivo"]: n for n in p["instancias"]}}
    linhas = [{"tarefa": {"instancia": n, "seed": s, "configuracao": c},
               "registro": {}, "observacao": {"factivel": True, "tempo": 10,
               "fo": 20 if c == "uniforme" else 10}}
              for n in p["instancias"] for s in p["sementes"] for c in ("reativa", "uniforme")]
    monkeypatch.setattr(analise, "resultados", lambda _: (m, linhas))
    monkeypatch.setattr(analise, "eventos", lambda _: [])
    r = analise.resumir(tmp_path)
    assert all(x["diferenca_uniforme_menos_reativa"]["media"] == 10
               for x in r["ablacao"]["pares"])
    linhas[0]["observacao"].update(factivel=False, fo=None)
    r = analise.resumir(tmp_path)
    assert r["ablacao"]["pares"][0]["diferenca_uniforme_menos_reativa"]["n"] == 0
    assert "motivo" in r["ablacao"]["inferencia_por_instancia"]


def test_congelar_exige_matriz_completa_sem_empate_e_nao_reescreve(tmp_path, monkeypatch):
    from timetable.experiments import selecao_elites as mod

    pasta = tmp_path / "selecao"
    pasta.mkdir()
    (pasta / "plano.json").write_bytes(b"plano de teste")
    p = {"configuracoes": {"referencia": {}, "elite": {}}, "instancias": ["i"],
         "sementes_alns": [11, 13], "parametros_efetivos": {"referencia": {}, "elite": {}},
         "codigo": {"tipo": "teste"}, "protocolo": {"iters": 740},
         "criterio": {"principal": "posto médio"}}
    linhas = [{"config": c, "instancia": "i", "seed": s, "valido": True,
               "fo": 10 if c == "elite" else 20, "tempo_s": 1, "componentes": {}}
              for c in p["configuracoes"] for s in p["sementes_alns"]]
    monkeypatch.setattr(mod, "validar_plano", lambda _: (p, None))
    monkeypatch.setattr(mod, "conferir_worker", lambda *_: p["parametros_efetivos"])
    monkeypatch.setattr(mod, "ler_linhas", lambda *_: linhas)
    monkeypatch.setattr(mod, "raiz_dados", lambda: tmp_path)
    saida = tmp_path / "selecionada.json"
    assert mod.congelar(pasta, saida)["configuracao"] == "elite"
    original = saida.read_bytes()
    mod.congelar(pasta, saida)
    assert saida.read_bytes() == original
    linhas[0]["valido"] = False
    with pytest.raises(ValueError, match="incompleta"):
        mod.congelar(pasta, saida)
    linhas[0]["valido"] = True
    for r in linhas:
        r["fo"] = 20
    with pytest.raises(ValueError, match="Empate"):
        mod.congelar(pasta, saida)


def test_objetivo_temporal_usa_somente_incumbente_disponivel_no_prazo():
    r = {
        "tipo": "execucao_alns", "orcamento": {"orcamento_completo": True},
        "contabilidade": {"limite_s": 10, "deslocamento_curva_s": 2},
        "tempos_s": {"total_contabilizado": 11},
        "depois": {"avaliacao": {"hard_ok": True, "objetivo": 5, "soft_custos": {}},
                   "solucao": {"nao_alocadas": 0}},
        "alns": {"historico_fo": [
            {"tempo_s": 0, "objetivo": 20, "iteracao": 0},
            {"tempo_s": 7, "objetivo": 10, "iteracao": 1},
            {"tempo_s": 8.1, "objetivo": 5, "iteracao": 2},
        ]},
    }
    obs = observacao(r)
    assert obs["fo"] == custo_irace(r) == 10
    assert obs["fo_encerramento"] == 5 and obs["componentes"] is None
    assert obs["excesso_tempo_s"] == 1
    r["contabilidade"]["deslocamento_curva_s"] = 11
    assert not observacao(r)["factivel"] and custo_irace(r) == 1e12


def test_ordem_dos_metodos_alterna_em_blocos_sem_mudar_sementes():
    ms = []
    for metodo in ("alns", "brkga"):
        p = modelo("itc2007_cbctt", metodo)
        p.update(instancias=["comp01", "comp02"], sementes=[11, 13], tempo_total_s=10)
        ms.append({"plano": p, "ambiente": {}, "codigo": {},
                   "entradas_sha256": {p["entradas"][n]["arquivo"]: n for n in p["instancias"]},
                   "tarefas": [{"id": f"{n}_{s}", "instancia": n, "seed": s}
                               for s in p["sementes"] for n in p["instancias"]]})
    ordem = ordem_pareada(ms)
    assert [i for i, _ in ordem] == [0, 1, 1, 0, 0, 1, 1, 0]
    assert all(ordem[i][1] == ordem[i + 1][1] for i in range(0, 8, 2))
    outro = copy.deepcopy(ms)
    outro[1]["plano"]["tempo_total_s"] = 11
    with pytest.raises(ValueError, match="tempo_total_s"):
        ordem_pareada(outro)
