"""Identidade e isolamento do estudo API de uma versus duas chaves."""

import copy
import json
from collections import Counter
from pathlib import Path

import pytest

from timetable.experiments import chaves_brkga as estudo
from timetable.experiments.chaves_brkga_analise import selecionar_pares

pytestmark = pytest.mark.rapido
RAIZ = Path(__file__).resolve().parents[2]


def config(perfil="brisingr"):
    return json.loads((RAIZ / f"config/ufes/comparacao_chaves_api_{perfil}.json").read_bytes())


def test_perfis_api_balanceados_isolados_e_parametros_comuns():
    local, vix = config(), config("vix")
    for perfil in (local, vix):
        estudo.validar_config(perfil, RAIZ)
        matriz = estudo.tarefas(perfil)
        assert len(matriz) == 160
        assert 160 * perfil["limite_total_s"] / 3600 == 8
        primeiras = Counter((t["instancia"], t["grupo"]) for t in matriz[::2])
        assert set(primeiras.values()) == {10}
        assert set(perfil["instancias"]) == {"ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"}
        assert perfil["genes_por_variante"] == {"duas_chaves": 2, "compartilhada": 1}
    assert not set(local["sementes"]) & set(vix["sementes"])
    for campo in ("parametros", "rcl", "limite_total_s", "instancias"):
        assert local[campo] == vix[campo]


@pytest.mark.parametrize("campo,valor", [
    ("genes_por_variante", {"duas_chaves": 1, "compartilhada": 2}),
    ("limite_total_s", 120),
    ("rcl", 3),
    ("motor_brkga", "desconhecido"),
    ("configuracao_base_sha256", "0" * 64),
])
def test_config_api_recusa_desvio(campo, valor):
    perfil = config()
    perfil[campo] = valor
    with pytest.raises(ValueError):
        estudo.validar_config(perfil, RAIZ)


def test_config_api_recusa_seed_fora_uint32_e_quantidade_errada():
    perfil = config()
    perfil["sementes"][0] = 2**32
    with pytest.raises(ValueError, match="uint32"):
        estudo.validar_config(perfil, RAIZ)
    perfil = config()
    perfil["sementes"].pop()
    with pytest.raises(ValueError, match="20 sementes"):
        estudo.validar_config(perfil, RAIZ)


def test_hash_configuracao_portavel_mas_mudanca_de_parametro_recusada(monkeypatch, tmp_path):
    perfil = config()
    fonte = RAIZ / perfil["configuracao_base"]
    conteudo = json.loads(fonte.read_bytes())
    copia = tmp_path / "base.json"
    copia.write_bytes(json.dumps(conteudo, indent=4).replace("\n", "\r\n").encode())
    caminho_original = estudo.caminho
    monkeypatch.setattr(estudo, "caminho", lambda raiz, relativo: (
        copia if relativo == perfil["configuracao_base"] else caminho_original(raiz, relativo)))
    estudo.validar_config(perfil, RAIZ)
    conteudo["configuracao"]["parametros"]["populacao"] += 1
    copia.write_text(json.dumps(conteudo), encoding="utf-8")
    with pytest.raises(ValueError, match="Configuração base mudou"):
        estudo.validar_config(perfil, RAIZ)


def test_trabalhador_encaminha_motor_chave_e_seed_da_referencia(monkeypatch, tmp_path):
    plano = config()
    plano.update(codigo={"commit": "teste"}, ambiente={"maquina": "Brisingr"})
    plano["tarefas"] = estudo.tarefas(plano)
    for ref in plano["instancias"].values():
        ref["referencia"] = "referencia_teste.json"
    monkeypatch.setattr(estudo, "ler_plano", lambda pasta: plano)
    monkeypatch.setattr(estudo, "conferir_execucao", lambda *args: None)
    monkeypatch.setattr(estudo, "registro_existe", lambda *args: False)
    chamadas = []

    def executar(*args, **kwargs):
        chamadas.append(kwargs)
        return {"orcamento": {"orcamento_completo": True}}

    monkeypatch.setattr(estudo, "executar", executar)
    for tarefa in plano["tarefas"][:2]:
        estudo.trabalhador(tmp_path, tarefa["id"], 1)
        chamada = chamadas[-1]
        assert chamada["motor"] == "api_cpp"
        assert chamada["chave_compartilhada"] == (tarefa["grupo"] == "compartilhada")
        ref = plano["instancias"][tarefa["instancia"]]
        assert chamada["seed_referencia"] == ref["seed_referencia"]


def test_preparacao_congela_compilacao_sem_busca_e_recusa_troca(monkeypatch, tmp_path):
    perfil = config()
    ambiente = {"maquina": "Brisingr"}
    monkeypatch.setattr(estudo, "ambiente_execucao", lambda *args: ambiente)
    monkeypatch.setattr(estudo, "identificar", lambda *args: {"commit": "teste"})
    monkeypatch.setattr(estudo, "referencias", lambda *args: (perfil["instancias"], {}, []))
    monkeypatch.setattr(estudo, "auditar_sementes", lambda *args: {"conflitos": [], "erros": []})
    monkeypatch.setattr(estudo, "compilacao", lambda *args: {"dll": "original"})
    monkeypatch.setattr(estudo, "pasta_campanha", lambda *args: tmp_path / "campanha")

    def proibido(*args, **kwargs):
        raise AssertionError("Preparação não pode iniciar busca")

    monkeypatch.setattr(estudo, "executar", proibido)
    pasta = estudo.preparar_campanha(
        RAIZ / "config/ufes/comparacao_chaves_api_brisingr.json", "teste_api", RAIZ)
    plano = estudo.ler_plano(pasta)
    assert plano["compilacao_api"] == {"dll": "original"}
    assert plano["entradas_sha256"][perfil["configuracao_base"]] == (
        estudo.sha256_arquivo(RAIZ / perfil["configuracao_base"]))
    assert not (pasta / "resultados").exists()
    estudo.conferir_execucao(plano, RAIZ)
    monkeypatch.setattr(estudo, "compilacao", lambda *args: {"dll": "trocada"})
    with pytest.raises(ValueError, match="Compilação"):
        estudo.conferir_execucao(plano, RAIZ)


def par_api():
    """Registro mínimo para exercitar a validação de identidade, sem rodar solver."""
    tarefas = [dict(id=v, par_id="par", grupo=v, instancia="Toy", seed=7)
               for v in estudo.VARIANTES]
    plano = dict(tarefas=tarefas, codigo={}, limite_total_s=180, instancias={"Toy": {}},
                 motor_brkga="api_cpp", compilacao_api={"sha": "congelado"},
                 genes_por_variante={"duas_chaves": 2, "compartilhada": 1})
    registros = []
    for t in tarefas:
        genes = plano["genes_por_variante"][t["grupo"]]
        registros.append(dict(
            tipo="execucao_brkga", problema="ufes", instancia="Toy.txt", seed_brkga=7,
            protocolo=dict(tipo="comparacao_chaves_ufes", tarefa_id=t["id"], par_id="par",
                           variante=t["grupo"], tentativa_par=1),
            configuracao=dict(codigo={}, motor_brkga=dict(
                nome="api_cpp", compilacao=plano["compilacao_api"])),
            contabilidade=dict(limite_s=180),
            entrada=dict(decodificador=dict(genes_por_aula=genes, versao=(
                "ufes_chave_compartilhada_mrv_rcl_v1" if genes == 1
                else "ufes_prioridades_mrv_rcl_v1"))),
            execucao_status="concluida", orcamento=dict(
                orcamento_completo=True, motivo_parada="tempo"),
        ))
    return registros, plano


@pytest.mark.parametrize("divergencia", ["motor", "compilacao", "genes", "versao"])
def test_analise_recusa_mistura_de_motor_ou_representacao(divergencia):
    registros, plano = par_api()
    assert len(selecionar_pares(registros, plano)[0]) == 2
    errado = copy.deepcopy(registros)
    if divergencia == "motor":
        errado[0]["configuracao"]["motor_brkga"]["nome"] = "python"
    elif divergencia == "compilacao":
        errado[0]["configuracao"]["motor_brkga"]["compilacao"] = {}
    elif divergencia == "genes":
        errado[0]["entrada"]["decodificador"]["genes_por_aula"] = 1
    else:
        errado[0]["entrada"]["decodificador"]["versao"] = "outra"
    with pytest.raises(ValueError, match="representação"):
        selecionar_pares(errado, plano)
