"""Protocolo de chaves: planejamento e retomada sem executar nenhum algoritmo."""

from __future__ import annotations

import copy
import json
import random
from collections import Counter
from contextlib import nullcontext
from pathlib import Path

import pytest

from timetable.experiments import chaves_brkga as estudo
from timetable.experiments import chaves_brkga_analise as analise

pytestmark = pytest.mark.rapido


def _proibir_busca(*args, **kwargs):
    raise AssertionError("Este teste não pode executar construtivo ou BRKGA")


@pytest.fixture(autouse=True)
def sem_algoritmos(monkeypatch):
    monkeypatch.setattr(estudo, "executar", _proibir_busca)
    monkeypatch.setattr(estudo, "preparar_decodificador", _proibir_busca)


@pytest.fixture
def protocolo(tmp_path, monkeypatch):
    raiz = Path(__file__).resolve().parents[2]
    config = json.loads((raiz / estudo.CONFIG).read_bytes())
    for nome, ref in config["instancias"].items():
        arquivo = tmp_path / ref["arquivo"]
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_bytes(f"Entrada sintética {nome}".encode("utf-8"))
        ref["instancia_sha256"] = estudo.sha256_arquivo(arquivo)
    pesos = tmp_path / "config/ufes/pesos_soft.toml"
    pesos.parent.mkdir(parents=True, exist_ok=True)
    pesos.write_bytes(b"pesos sinteticos")
    config["pesos_sha256"] = estudo.sha256_arquivo(pesos)
    vigente = {"treino": list(config["instancias"]), "avaliacao_final": ["RESERVADA"]}
    monkeypatch.setattr(estudo, "protocolo_ufes", lambda raiz: vigente)
    (tmp_path / "config/ufes/protocolo.toml").write_bytes(b"protocolo sintetico")
    return config


def test_tarefas_balanceadas_adjacentes_reproduziveis_sem_rng_global(protocolo):
    antes = random.getstate()
    matriz = estudo.tarefas(protocolo)
    assert random.getstate() == antes
    assert matriz == estudo.tarefas(protocolo)
    assert len(matriz) == 240
    assert len({t["id"] for t in matriz}) == 240
    primeiras = Counter()
    pares = set()
    for esquerda, direita in zip(matriz[::2], matriz[1::2], strict=True):
        assert esquerda["par_id"] == direita["par_id"]
        assert esquerda["instancia"] == direita["instancia"]
        assert esquerda["seed"] == direita["seed"]
        assert {esquerda["grupo"], direita["grupo"]} == set(estudo.VARIANTES)
        primeiras[esquerda["instancia"], esquerda["grupo"]] += 1
        pares.add((esquerda["instancia"], esquerda["seed"]))
    assert set(primeiras.values()) == {15}
    assert pares == {(nome, seed) for nome in protocolo["instancias"]
                     for seed in protocolo["sementes"]}
    outra_ordem = {**protocolo, "seed_ordem": protocolo["seed_ordem"] + 1}
    assert estudo.tarefas(outra_ordem) != matriz


def test_config_valida_confere_hashes_sem_carregar_instancia(protocolo, tmp_path):
    estudo.validar_config(protocolo, tmp_path)


@pytest.mark.parametrize("alteracao, mensagem", [
    ("teste_reservado", "quatro instâncias de treino"),
    ("sobreposicao", "quatro instâncias de treino"),
    ("hash_instancia", "Entrada diverge"),
    ("hash_pesos", "Pesos divergem"),
    ("caminho_instancia", "Caminho de treino divergente"),
    ("seed_historica", "30 sementes"),
    ("seed_duplicada", "30 sementes"),
    ("seed_booleana", "30 sementes"),
    ("orcamento_parametro", "mesmo orçamento temporal"),
    ("criterio_geracoes", "mesmo orçamento temporal"),
    ("marco_fora_teto", "Marcos"),
    ("alvo_invalido", "Alvos relativos"),
    ("outra_maquina", "VIXNBK235659"),
    ("seed_referencia", "42"),
    ("alpha_invalido", "[Aa]lpha|[Ee]stat"),
    ("bootstrap_vazio", "[Bb]ootstrap|[Ee]stat|[Rr]eplicas"),
    ("bootstrap_seed_invalida", "[Bb]ootstrap|[Ee]stat|[Ss]emente"),
])
def test_config_recusa_divergencias(protocolo, tmp_path, monkeypatch, alteracao, mensagem):
    nome = next(iter(protocolo["instancias"]))
    if alteracao == "teste_reservado":
        protocolo["instancias"]["RESERVADA"] = protocolo["instancias"].pop(nome)
    elif alteracao == "sobreposicao":
        monkeypatch.setattr(estudo, "protocolo_ufes", lambda raiz: {
            "treino": list(protocolo["instancias"]), "avaliacao_final": [nome],
        })
    elif alteracao == "hash_instancia":
        (tmp_path / protocolo["instancias"][nome]["arquivo"]).write_bytes(b"alterada")
    elif alteracao == "hash_pesos":
        (tmp_path / "config/ufes/pesos_soft.toml").write_bytes(b"alterados")
    elif alteracao == "caminho_instancia":
        protocolo["instancias"][nome]["arquivo"] = "data/instances/ufes/RESERVADA.txt"
    elif alteracao == "seed_historica":
        protocolo["sementes"][0] = 1
    elif alteracao == "seed_duplicada":
        protocolo["sementes"][0] = protocolo["sementes"][1]
    elif alteracao == "seed_booleana":
        protocolo["sementes"][0] = True
    elif alteracao == "orcamento_parametro":
        protocolo["parametros"]["tempo_max_s"] = protocolo["limite_total_s"] + 1
    elif alteracao == "criterio_geracoes":
        protocolo["parametros"]["criterio_parada"] = "geracoes"
    elif alteracao == "marco_fora_teto":
        protocolo["marcos_s"].append(protocolo["limite_total_s"] + 1)
    elif alteracao == "alvo_invalido":
        protocolo["alvos_relativos"].append(0)
    elif alteracao == "outra_maquina":
        protocolo["maquina"] = "MaquinaNaoPlanejada"
    elif alteracao == "seed_referencia":
        protocolo["seed_referencia"] = 43
    elif alteracao == "alpha_invalido":
        protocolo["estatistica"]["alpha"] = 0.1
    elif alteracao == "bootstrap_vazio":
        protocolo["estatistica"]["bootstrap_replicas"] = 0
    elif alteracao == "bootstrap_seed_invalida":
        protocolo["estatistica"]["seed_bootstrap"] = -1
    with pytest.raises(ValueError, match=mensagem):
        estudo.validar_config(protocolo, tmp_path)


def test_perfis_locais_e_vix_preservam_desenho_com_sementes_separadas():
    raiz = Path(__file__).resolve().parents[2]
    vix = json.loads((raiz / estudo.CONFIG).read_bytes())
    local = json.loads((raiz / "config/ufes/comparacao_chaves_local.json").read_bytes())
    estudo.validar_config(vix, raiz)
    estudo.validar_config(local, raiz)
    assert vix["limite_total_s"] == vix["parametros"]["tempo_max_s"] == 180
    assert vix["marcos_s"] == [45, 90, 135, 180]
    assert not set(vix["sementes"]) & set(local["sementes"])
    assert local["maquina"] == "Brisingr" and vix["maquina"] == "VIXNBK235659"
    assert local["dir_referencias"] != vix["dir_referencias"]
    comuns = set(vix) - {"maquina", "dir_referencias", "sementes"}
    assert {k: vix[k] for k in comuns} == {k: local[k] for k in comuns}


@pytest.mark.parametrize("prevista, atual", [("Brisingr", "VIXNBK235659"),
                                           ("VIXNBK235659", "Brisingr")])
def test_maquina_real_deve_coincidir_com_perfil(monkeypatch, prevista, atual):
    monkeypatch.setattr(estudo, "conferir_ambiente", lambda: {"maquina": atual})
    with pytest.raises(ValueError, match="Perfil exige"):
        estudo.ambiente_execucao({"maquina": prevista})


@pytest.mark.parametrize("maquina", ["Brisingr", "VIXNBK235659"])
def test_ambiente_aceita_apenas_maquina_congelada(monkeypatch, maquina):
    monkeypatch.setattr(estudo, "conferir_ambiente", lambda: {"maquina": maquina.upper()})
    for variavel in estudo.THREADS:
        monkeypatch.setenv(variavel, "1")
    ambiente = estudo.ambiente_execucao({"maquina": maquina})
    assert ambiente["maquina"] == maquina.upper()


def test_conferir_cli_retorna_pendencias_sem_busca_ou_gravacao(
        protocolo, tmp_path, monkeypatch, capsys):
    config = tmp_path / estudo.CONFIG
    config.write_text(json.dumps(protocolo), encoding="utf-8")
    monkeypatch.setattr(estudo, "RAIZ", tmp_path)
    monkeypatch.setattr(estudo, "referencias", lambda config, raiz: ({}, {}, ["Ausentes"]))
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args: {
        "conflitos": [], "erros": [], "escopo": "teste",
    })

    def ambiente_incorreto(config):
        raise ValueError("Máquina incorreta")

    def revisao_suja(raiz):
        raise ValueError("Revisão não commitada")

    monkeypatch.setattr(estudo, "ambiente_execucao", ambiente_incorreto)
    monkeypatch.setattr(estudo, "identificar", revisao_suja)
    monkeypatch.setattr(estudo, "escrever_atomico", _proibir_busca)
    monkeypatch.setattr(estudo, "registrar_campanha", _proibir_busca)
    monkeypatch.setattr(estudo.sys, "argv", ["comparacao_chaves", "--conferir"])
    antes = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    estudo.main()
    resultado = json.loads(capsys.readouterr().out)
    assert resultado["buscas_executadas"] == 0
    assert resultado["execucoes_previstas"] == 240
    assert resultado["orcamento_nominal_h"] == 12
    assert resultado["pronto_para_preparar_nesta_maquina"] is False
    assert resultado["pendencias"] == ["Ausentes", "Máquina incorreta", "Revisão não commitada"]
    assert {p.relative_to(tmp_path): p.read_bytes()
            for p in tmp_path.rglob("*") if p.is_file()} == antes


def test_preparar_congela_sem_busca_e_recusa_regravacao(protocolo, tmp_path, monkeypatch):
    config = tmp_path / estudo.CONFIG
    config.write_text(json.dumps(protocolo), encoding="utf-8")
    codigo = {"tipo": "teste", "commit": "0" * 40}
    ambiente = {"maquina": "VIXNBK235659", "python": "3.11.9"}
    entradas = {n: {**ref, "referencia": f"referencias/{n}/melhor.json",
                    "referencia_sha256": "1" * 64, "fo_referencia": 100.0}
                for n, ref in protocolo["instancias"].items()}
    monkeypatch.setattr(estudo, "referencias", lambda *args: (entradas, {}, []))
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args: {"conflitos": [], "erros": []})
    monkeypatch.setattr(estudo, "identificar", lambda raiz: codigo)
    monkeypatch.setattr(estudo, "ambiente_execucao", lambda config: ambiente)
    pasta = estudo.preparar_campanha(config, "chaves_teste", tmp_path)
    plano = estudo.ler_plano(pasta)
    assert plano["codigo"] == codigo and plano["ambiente"] == ambiente
    assert plano["tarefas"] == estudo.tarefas(protocolo)
    assert plano["instancias"] == entradas
    assert not (pasta / "resultados").exists()
    antes = (pasta / "plano.json").read_bytes()
    with pytest.raises(FileExistsError):
        estudo.preparar_campanha(config, "chaves_teste", tmp_path)
    assert (pasta / "plano.json").read_bytes() == antes
    (pasta / "plano.json").write_bytes(antes + b"\n")
    with pytest.raises(ValueError, match="Plano alterado"):
        estudo.ler_plano(pasta)


def _registro_sintetico(tarefa: dict, tentativa: int, plano: dict) -> dict:
    ref = plano["instancias"][tarefa["instancia"]]
    return {
        "tipo": "execucao_brkga", "problema": "ufes", "execucao_status": "concluida",
        "instancia": ref["arquivo"], "instancia_sha256": ref["instancia_sha256"],
        "seed_brkga": tarefa["seed"], "configuracao": {"codigo": plano["codigo"]},
        "contabilidade": {"limite_s": plano["limite_total_s"],
                          "limite_busca_s": plano["limite_total_s"] - 0.1},
        "parametros_brkga": {**plano["parametros"],
                             "tempo_max_s": plano["limite_total_s"] - 0.1},
        "entrada": {"perfil_pesos": {"sha256": plano["pesos_sha256"]},
                    "decodificador": {"rcl_tamanho": plano["rcl"]}},
        "orcamento": {"orcamento_completo": True, "motivo_parada": "tempo"},
        "protocolo": {"tipo": plano["tipo"], "tarefa_id": tarefa["id"],
                      "variante": tarefa["grupo"], "par_id": tarefa["par_id"],
                      "tentativa_par": tentativa},
        "depois": {"avaliacao": {"objetivo": 100, "hard_ok": True}},
    }


def test_retomada_repete_par_preserva_orfao_e_nao_repete_par_completo(
        protocolo, tmp_path, monkeypatch):
    plano = {**protocolo, "tarefas": estudo.tarefas(protocolo)[:2],
             "codigo": {"tipo": "teste", "commit": "0" * 40}}
    bloco = plano["tarefas"]
    pasta = tmp_path / "campanha_sintetica"
    orfao = _registro_sintetico(bloco[0], 1, plano)
    original = copy.deepcopy(orfao)
    registros = {pasta / "orfao.json": orfao}
    chamadas = []
    monkeypatch.setattr(estudo, "ler_plano", lambda pasta: plano)
    monkeypatch.setattr(estudo, "conferir_execucao", lambda *args: None)
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args, **kwargs: {
        "conflitos": [], "erros": [],
    })
    monkeypatch.setattr(estudo, "travar_diretorio", lambda pasta: nullcontext())
    monkeypatch.setattr(estudo, "listar_registros", lambda pasta: list(registros))
    monkeypatch.setattr(estudo, "ler_registro", lambda path: registros[path])
    monkeypatch.setattr(estudo, "registrar_tarefa", lambda *args, **kwargs: None)
    monkeypatch.setattr(estudo, "encerrar_campanha", lambda *args, **kwargs: None)
    monkeypatch.setattr(analise, "resumir", lambda *args: {})

    def processo_sintetico(comando, raiz):
        assert raiz == tmp_path
        assert comando[:4] == [estudo.sys.executable, "-B", "-m",
                               "timetable.experiments.chaves_brkga"]
        tarefa_id = comando[comando.index("--tarefa") + 1]
        tentativa = int(comando[comando.index("--tentativa") + 1])
        chamadas.append((tarefa_id, tentativa))
        tarefa = next(t for t in bloco if t["id"] == tarefa_id)
        registros[pasta / f"{tarefa_id}_p{tentativa}.json"] = _registro_sintetico(
            tarefa, tentativa, plano,
        )

    monkeypatch.setattr(estudo, "executar_processo", processo_sintetico)
    estudo.executar_campanha(pasta, tmp_path)
    assert chamadas == [(t["id"], 2) for t in bloco]
    assert registros[pasta / "orfao.json"] == original
    assert len(registros) == 3
    selecionados, diagnostico = analise.selecionar_pares(list(registros.values()), plano)
    assert {r["protocolo"]["tentativa_par"] for r in selecionados} == {2}
    assert diagnostico["completas_fora_dos_pares_selecionados"] == 1
    estudo.executar_campanha(pasta, tmp_path)
    assert chamadas == [(t["id"], 2) for t in bloco]


@pytest.mark.parametrize("exige_kill", [False, True])
def test_interrupcao_encerra_e_aguarda_filho_antes_de_propagar(
        tmp_path, monkeypatch, exige_kill):
    eventos = []

    class ProcessoFalso:
        esperas = 0

        def wait(self, timeout=None):
            self.esperas += 1
            eventos.append(("wait", timeout))
            if self.esperas == 1:
                raise KeyboardInterrupt("Interrupção simulada")
            if self.esperas == 2 and exige_kill:
                raise estudo.subprocess.TimeoutExpired("python_simulado", timeout)
            return -9 if exige_kill else -15

        def poll(self):
            eventos.append(("poll", None))
            return None

        def terminate(self):
            eventos.append(("terminate", None))

        def kill(self):
            eventos.append(("kill", None))

    def popen_sintetico(comando, *, cwd):
        assert comando == ["python_simulado"] and cwd == tmp_path
        eventos.append(("Popen", None))
        return ProcessoFalso()

    monkeypatch.setattr(estudo.subprocess, "Popen", popen_sintetico)
    with pytest.raises(KeyboardInterrupt, match="Interrupção simulada"):
        estudo.executar_processo(["python_simulado"], tmp_path)
    esperado = [("Popen", None), ("wait", None), ("poll", None),
                ("terminate", None), ("wait", 10)]
    if exige_kill:
        esperado.extend([("kill", None), ("wait", None)])
    assert eventos == esperado


def test_processo_com_falha_propaga_codigo_sem_continuar(tmp_path, monkeypatch):
    class ProcessoFalso:
        def wait(self):
            return 7

    monkeypatch.setattr(estudo.subprocess, "Popen", lambda comando, cwd: ProcessoFalso())
    with pytest.raises(estudo.subprocess.CalledProcessError) as erro:
        estudo.executar_processo(["python_simulado"], tmp_path)
    assert erro.value.returncode == 7
    assert erro.value.cmd == ["python_simulado"]
