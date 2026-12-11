"""Protege a matriz comum, as duas configurações e o bloqueio de sementes reutilizadas."""

import json
import shutil

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import perfil_vix_24h as fluxo
from timetable.experiments.colecao import conectar, gravar_item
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


def test_auditoria_itc_consulta_envelope_sem_restaurar_inicial_e_verifica_digest(tmp_path):
    raiz = tmp_path / "outputs/acervo/itc/legacy/brkga/comparacao/resultados"
    chave = "comp01/alns_seed11.json"
    envelope = {
        "tipo": "execucao_alns", "versao": 2, "run_id": "alns_seed11", "seed_alns": 11,
        "_armazenamento": {"formato": "colecao_v3", "inicial": "a" * 64},
    }
    with conectar(raiz, escrita=True) as db:
        gravar_item(db, "registros", chave, envelope)
    p = {"nome": "pilotos_iccsa_vix", "sementes": [862601, 862602]}
    assert fluxo.auditar_sementes(tmp_path, p, problema="itc")["registros"] == 1
    with pytest.raises(ValueError, match="11"):
        fluxo.auditar_sementes(tmp_path, {**p, "sementes": [11]}, problema="itc")
    with conectar(raiz, escrita=True) as db:
        db.execute("UPDATE registros SET digest='divergente'")
    with pytest.raises(ValueError, match="Hash divergente"):
        fluxo.auditar_sementes(tmp_path, p, problema="itc")


def test_recibo_nao_mascara_colisao_nem_semente_ausente_no_registro(tmp_path):
    base = tmp_path / "outputs/ufes/alns/campanhas/antiga"
    registro = base / "resultados/inst/a.json"
    registro.parent.mkdir(parents=True)
    (base / "conclusao.json").write_text(
        '{"tarefa":{"id":"a","instancia":"inst","seed":7}}', encoding="utf-8",
    )
    p = {"nome": "nova", "sementes": [11]}
    registro.write_text('{"tipo":"execucao_alns","versao":1,"seed_alns":11}', encoding="utf-8")
    with pytest.raises(ValueError, match="11"):
        fluxo.auditar_sementes(tmp_path, p)
    registro.write_text('{"tipo":"execucao_alns","versao":1}', encoding="utf-8")
    with pytest.raises(ValueError, match="semente de busca"):
        fluxo.auditar_sementes(tmp_path, p)
    registro.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON ilegível"):
        fluxo.auditar_sementes(tmp_path, p)


def test_sorteios_irace_incluem_rodadas_sem_conclusao_e_arquivos_homonimos(tmp_path):
    p = {"nome": "fila_nova", "sementes": [862601]}
    fonte = tmp_path / "outputs/itc/alns/campanhas/fila_nova/rodadas/r01/sementes.csv"
    fonte.parent.mkdir(parents=True)
    fonte.write_text('"instanceID","seed"\n1,862601\n', encoding="utf-8")
    assert fluxo.auditar_sementes(tmp_path, p, problema="itc")["csv_irace"] == 0
    with pytest.raises(ValueError, match="862601"):
        fluxo.auditar_sementes(tmp_path, p, problema="itc", excluir_propria=False)
    fonte.write_text("seed\n21\n34\n", encoding="utf-8")
    prova = fluxo.auditar_sementes(tmp_path, p, problema="itc", excluir_propria=False)
    assert (prova["arquivos"], prova["csv_irace"], prova["linhas_csv_irace"]) == (0, 1, 2)
    for invalido in ("seed\n", "indice\n1\n", "instanceID,seed\n1,inválida\n",
                     "seed\n1,2\n", "instanceID,seed\n,11\n"):
        fonte.write_text(invalido, encoding="utf-8")
        with pytest.raises(ValueError, match="sementes.csv"):
            fluxo.auditar_sementes(tmp_path, p, problema="itc", excluir_propria=False)
