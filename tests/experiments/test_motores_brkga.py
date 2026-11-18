"""Piloto dos motores: desenho, proveniência, retomada e análise sem campanha real."""

import copy
import json
import random
from collections import Counter
from contextlib import nullcontext
from pathlib import Path

import pytest

from timetable.experiments import motores_brkga as estudo
from timetable.experiments import motores_brkga_analise as analise

pytestmark = pytest.mark.rapido


@pytest.fixture
def config():
    return json.loads((estudo.RAIZ / estudo.CONFIG).read_bytes())


@pytest.fixture
def plano(config):
    config.update(codigo={"commit": "teste"}, compilacao_api={"sha256": "binario"},
                  ambiente={"maquina": "Brisingr"})
    config["tarefas"] = estudo.tarefas(config)[:2]
    nome = config["tarefas"][0]["instancia"]
    config["instancias"] = {nome: {**config["instancias"][nome],
                                  "referencia_sha256": "ref", "fo_referencia": 100,
                                  "referencia": "referencias/melhor.json"}}
    return config


def registro(plano, motor, *, tentativa=1, completo=True, fo=80):
    t = next(t for t in plano["tarefas"] if t["grupo"] == motor)
    ref = plano["instancias"][t["instancia"]]
    return {
        "tipo": "execucao_brkga", "problema": "ufes", "instancia": ref["arquivo"],
        "instancia_sha256": ref["instancia_sha256"], "seed_brkga": t["seed"],
        "run_id": f"{motor}_p{tentativa}",
        "protocolo": {"tipo": estudo.TIPO, "variante": motor, "tarefa_id": t["id"],
                      "par_id": t["par_id"], "tentativa_par": tentativa, "maquina": "Brisingr"},
        "configuracao": {"codigo": plano["codigo"], "motor_brkga": {
            "nome": motor, "compilacao": plano["compilacao_api"]}},
        "entrada": {"referencia_fixas": {"sha256": "ref"},
                    "perfil_pesos": {"sha256": plano["pesos_sha256"]},
                    "decodificador": {"rcl_tamanho": 3,
                                      "versao": "ufes_prioridades_mrv_rcl_v1"}},
        "parametros_brkga": {**plano["parametros"], "tempo_max_s": plano["limite_total_s"] - 1},
        "contabilidade": {"limite_s": plano["limite_total_s"], "preparacao_s": 1,
                          "deslocamento_curva_s": 1, "limite_busca_s": plano["limite_total_s"] - 1},
        "tempos_s": {"brkga": plano["limite_total_s"] - 1,
                     "total_contabilizado": plano["limite_total_s"] + 1},
        "orcamento": {"orcamento_completo": completo, "avaliacoes": 60,
                      "geracoes_completas": 2,
                      "motivo_parada": "tempo" if completo else "interrompida"},
        "execucao_status": "concluida" if completo else "interrompida",
        "depois": {"avaliacao": {"hard_ok": True, "objetivo": fo},
                   "solucao": {"nao_alocadas": 0}} if fo is not None else None,
        "brkga": {"eventos_melhoria": [{"tempo_s": 5, "objetivo": 150},
                                       {"tempo_s": 110, "objetivo": fo}]
                  if fo is not None else []},
    }


def test_matriz_treino_balanceada_e_sementes_novas(config):
    estudo.validar_config(config, estudo.RAIZ)
    assert config["limite_total_s"] == config["parametros"]["tempo_max_s"] == 180
    assert config["marcos_s"] == [45, 90, 135, 180]
    assert config["maquina"] == "VIXNBK235659"
    assert "/iniciais_motores_brkga_vix/" in config["dir_referencias"]
    rng = random.getstate()
    matriz = estudo.tarefas(config)
    assert rng == random.getstate() and matriz == estudo.tarefas(config)
    assert len(matriz) == len({t["id"] for t in matriz}) == 80
    assert set(Counter((t["instancia"], t["grupo"]) for t in matriz[::2]).values()) == {5}
    for a, b in zip(matriz[::2], matriz[1::2], strict=True):
        assert (a["par_id"], a["seed"], a["instancia"]) == (
            b["par_id"], b["seed"], b["instancia"])
        assert {a["grupo"], b["grupo"]} == {"python", "api_cpp"}
    for p in ("comparacao_chaves.json", "comparacao_chaves_local.json"):
        anterior = json.loads((estudo.RAIZ / "config/ufes" / p).read_bytes())
        assert not set(config["sementes"]) & set(anterior["sementes"])


@pytest.mark.parametrize("campo,valor", [
    ("genes_por_aula", 1), ("motores", ["python", "python"]),
    ("sementes", list(range(2**32, 2**32 + 10))), ("sementes", [101] * 10),
    ("limite_total_s", 60), ("tipo", "comparacao_chaves_ufes"),
    ("instancias", {"ALG_20261": {}}),
])
def test_config_recusa_mudanca_de_fator(config, campo, valor):
    config[campo] = valor
    with pytest.raises(ValueError):
        estudo.validar_config(config, estudo.RAIZ)


def test_conferir_nao_compila_nem_busca(config, monkeypatch, tmp_path):
    def proibido(*args, **kwargs):
        raise AssertionError("Não executar buscas")

    monkeypatch.setattr(estudo, "executar", proibido)
    monkeypatch.setattr(estudo, "referencias", lambda *args: ({}, {}, ["Referências ausentes"]))
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args: {"conflitos": [], "erros": []})
    monkeypatch.setattr(estudo, "ambiente_execucao", lambda *args: {})
    monkeypatch.setattr(estudo, "identificar", lambda *args: {})

    def ausente():
        raise RuntimeError("DLL ausente")

    monkeypatch.setattr(estudo, "conferir_binario", ausente)
    resumo = estudo.conferir(config, estudo.RAIZ)
    assert resumo["buscas_executadas"] == 0 and resumo["execucoes_previstas"] == 80
    assert resumo["orcamento_nominal_h"] == 4
    assert resumo["pendencias"] == ["Referências ausentes", "DLL ausente"]


@pytest.mark.parametrize("alterar", [
    lambda r: r["configuracao"]["motor_brkga"].update(nome="python"),
    lambda r: r["configuracao"]["motor_brkga"].update(compilacao={"sha256": "alterado"}),
    lambda r: r["entrada"]["decodificador"].update(versao="ufes_chave_compartilhada_mrv_rcl_v1"),
    lambda r: r["protocolo"].update(maquina="VIXNBK235659"),
    lambda r: r["parametros_brkga"].update(populacao=40),
    lambda r: r["contabilidade"].update(limite_s=60),
])
def test_analise_recusa_registro_divergente(plano, alterar):
    r = registro(plano, "api_cpp")
    alterar(r)
    with pytest.raises(ValueError):
        analise.selecionar_pares([r], plano)


def test_analise_censura_teto_e_factibilidade(plano):
    py, api = registro(plano, "python", fo=None), registro(plano, "api_cpp", fo=20)
    api["brkga"]["eventos_melhoria"][-1]["tempo_s"] = plano["limite_total_s"]
    resumo = analise.resumir_registros([py, api], plano)
    assert resumo["completo"] and resumo["pares"][0]["fo_api"] == 150
    assert resumo["pares"][0]["delta_fo_api_menos_python"] is None
    assert resumo["comparacoes"][0]["so_api_factivel"] == 1
    assert resumo["comparacoes"][0]["p_fo"] is None
    assert resumo["execucoes"][1]["eventos_apos_teto"] == 1
    parcial = analise.resumir_registros([api], plano)
    assert not parcial["completo"] and not parcial["execucoes"]


def test_delta_e_vazao_por_par(plano):
    rs = [registro(plano, "python", fo=100), registro(plano, "api_cpp", fo=80)]
    rs[1]["orcamento"]["avaliacoes"] = 120
    resultado = analise.resumir_registros(rs, plano)
    assert resultado["pares"][0]["delta_fo_api_menos_python"] == -20
    assert resultado["pares"][0]["razao_vazao_api_python"] == 2
    assert resultado["comparacoes"][0]["api_melhor"] == 1


def test_retomada_refaz_par_orfao_sem_reaproveitar_braco(plano, tmp_path, monkeypatch):
    original = registro(plano, plano["tarefas"][0]["grupo"])
    registros = {tmp_path / "orfao.json": copy.deepcopy(original)}
    chamadas = []
    monkeypatch.setattr(estudo, "ler_plano", lambda *args: plano)
    monkeypatch.setattr(estudo, "conferir_execucao", lambda *args: None)
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args, **kw: {
        "conflitos": [], "erros": []})
    monkeypatch.setattr(estudo, "travar_diretorio", lambda *args: nullcontext())
    monkeypatch.setattr(estudo, "listar_registros", lambda *args: list(registros))
    monkeypatch.setattr(estudo, "ler_registro", lambda p: registros[p])
    monkeypatch.setattr(estudo, "registrar_tarefa", lambda *args, **kw: None)
    monkeypatch.setattr(estudo, "encerrar_campanha", lambda *args, **kw: None)
    monkeypatch.setattr(analise, "resumir", lambda *args: {})

    def processo(comando, raiz):
        assert comando[3] == "timetable.experiments.motores_brkga"
        tid = comando[comando.index("--tarefa") + 1]
        tentativa = int(comando[comando.index("--tentativa") + 1])
        t = next(t for t in plano["tarefas"] if t["id"] == tid)
        chamadas.append((tid, tentativa))
        registros[tmp_path / f"{tid}_{tentativa}.json"] = registro(
            plano, t["grupo"], tentativa=tentativa)

    monkeypatch.setattr(estudo, "executar_processo", processo)
    estudo.executar_campanha(tmp_path, tmp_path)
    assert chamadas == [(t["id"], 2) for t in plano["tarefas"]]
    assert registros[tmp_path / "orfao.json"] == original
    estudo.executar_campanha(tmp_path, tmp_path)
    assert len(chamadas) == 2


@pytest.mark.parametrize("motor", estudo.MOTORES)
def test_trabalhador_encaminha_mesmo_orcamento_e_decoder(plano, tmp_path, monkeypatch, motor):
    monkeypatch.setattr(estudo, "ler_plano", lambda *args: plano)
    monkeypatch.setattr(estudo, "conferir_execucao", lambda *args: None)
    monkeypatch.setattr(estudo, "registro_existe", lambda *args: False)
    chamadas = []

    def executar(*args, **kw):
        chamadas.append(kw)
        return {"orcamento": {"orcamento_completo": True}}

    monkeypatch.setattr(estudo, "executar", executar)
    t = next(t for t in plano["tarefas"] if t["grupo"] == motor)
    estudo.trabalhador(tmp_path, t["id"], 1)
    assert chamadas[0]["tempo_total_s"] == plano["limite_total_s"]
    assert chamadas[0]["motor"] == motor and chamadas[0]["rcl_tamanho"] == 3
    assert chamadas[0]["parametros"].criterio_parada == "tempo"
    assert not chamadas[0].get("chave_compartilhada", False)


def test_execucao_recusa_dll_trocada(plano, tmp_path, monkeypatch):
    monkeypatch.setattr(estudo, "ambiente_execucao", lambda *args: plano["ambiente"])
    monkeypatch.setattr(estudo, "identificar", lambda *args: plano["codigo"])
    monkeypatch.setattr(estudo, "conferir_fontes", lambda *args: None)
    monkeypatch.setattr(estudo, "conferir_binario", lambda: (Path("dll"), {"sha256": "outro"}))
    with pytest.raises(ValueError, match="Compilação nativa"):
        estudo.conferir_execucao(plano, tmp_path)
