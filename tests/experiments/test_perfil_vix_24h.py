"""Protege a matriz comum, as duas configurações e o bloqueio de sementes reutilizadas."""

import json
import shutil

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import perfil_vix_24h as fluxo
from timetable.experiments.comparacao.protocolo import tarefas, validar_particoes

pytestmark = pytest.mark.rapido


def test_perfil_reproduz_as_elites_e_os_480_orcamentos():
    p = fluxo.carregar_perfil(RAIZ)
    entradas = {n: {"inicial": f"exemplo/{n}/melhor.json"} for n in p["instancias_sha256"]}
    api = {"api": {"commit": p["origens"]["brkga"]["api_commit"]}, "threads": 1, "populacoes": 1}
    planos = fluxo.planos_metodos(RAIZ, p, entradas, api)
    alns, brkga = planos["alns"], planos["brkga"]
    validar_particoes(alns["particoes"])
    assert alns["particoes"] == brkga["particoes"]
    assert "ALG_20252" in alns["particoes"]["avaliacao_final"]
    assert alns["exposicao_sintonia_alns"] == ["ALG_20252"]
    assert alns["entradas"] == brkga["entradas"] == entradas
    assert alns["horizonte_resfriamento_iteracoes"] == 4757
    assert alns["configuracoes"][0]["id"] == "r02_elite004"
    assert brkga["configuracoes"] == [{
        "id": "r02_elite002", "parametros": {
            "populacao": 46, "fracao_elite": 0.3012, "fracao_mutantes": 0.114,
            "probabilidade_elite": 0.8156, "rcl_tamanho": 2,
        },
    }]
    assert brkga["motor_brkga"] == "api_cpp" and brkga["genes_por_aula"] == 1
    assert brkga["compilacao_api"] == api
    assert alns["tempo_total_s"] == brkga["tempo_total_s"] == 180
    blocos = [{(t["instancia"], t["seed"]) for t in tarefas(plano)} for plano in planos.values()]
    assert blocos[0] == blocos[1] and len(blocos[0]) == 240
    assert sum(len(tarefas(plano)) * plano["tempo_total_s"] for plano in planos.values()) == 86400
    with pytest.raises(ValueError, match="API"):
        fluxo.planos_metodos(RAIZ, p, entradas, {**api, "threads": 2})


def test_procedencia_rejeita_edicao_e_aceita_crlf(tmp_path):
    p = json.loads((RAIZ / fluxo.PERFIL).read_bytes())
    relativos = (fluxo.PERFIL, "requirements-lock.txt", "config/ufes/protocolo.toml",
                 "config/ufes/pesos_soft.toml", *(o["arquivo"] for o in p["origens"].values()))
    for relativo in relativos:
        destino = tmp_path / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / relativo, destino)
    shutil.copytree(RAIZ / "data/instances/ufes", tmp_path / "data/instances/ufes")
    fonte = tmp_path / p["origens"]["brkga"]["arquivo"]
    lf = fonte.read_bytes().replace(b"\r\n", b"\n")
    fonte.write_bytes(lf.replace(b"\n", b"\r\n"))
    assert fluxo.carregar_perfil(tmp_path)["configuracoes"]["brkga"]["id"] == "r02_elite002"
    fonte.write_bytes(lf.replace(b"0.8156", b"0.7000"))
    with pytest.raises(ValueError, match="Ficha versionada"):
        fluxo.carregar_perfil(tmp_path)


def test_auditoria_detecta_acervo_e_reserva_e_permite_retomada(tmp_path):
    p = {"nome": "comparacao_alns_brkga_vix_24h", "sementes": [111, 222]}
    raiz = tmp_path / "outputs/ufes"
    entrada = raiz / "alns/campanhas/historico/manifesto.json"
    entrada.parent.mkdir(parents=True)
    entrada.write_text('{"plano":{"sementes":[111,333]}}', encoding="utf-8")
    with pytest.raises(ValueError, match="111"):
        fluxo.auditar_sementes(tmp_path, p)
    entrada.unlink()

    registro = raiz / "brkga/campanhas/historico/resultados/inst/qualquer.json"
    registro.parent.mkdir(parents=True)
    registro.write_text('{"tipo":"execucao_brkga","versao":1,"seed_brkga":222}', encoding="utf-8")
    with pytest.raises(ValueError, match="222"):
        fluxo.auditar_sementes(tmp_path, p)
    proprio = raiz / "brkga/campanhas" / p["nome"] / registro.name
    proprio.parent.mkdir(parents=True)
    registro.rename(proprio)
    assert fluxo.auditar_sementes(tmp_path, p)["registros"] == 0
