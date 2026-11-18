"""Seleção por FO/seed e reuso byte a byte, sem nova busca construtiva."""

import copy
import json
import shutil
from pathlib import Path

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments import estudo_construtivos as estudo
from timetable.experiments import selecao_iniciais as selecao
from timetable.experiments.comparacao import piloto, protocolo
from timetable.experiments.persistencia import sha256_bytes
from timetable.experiments.registros import ler_registro

pytestmark = pytest.mark.integracao


@pytest.fixture
def estudo_toy(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"
    for relativo in ("data/instances/ufes/toy_UFES.ctt", "config/ufes/pesos_soft.toml",
                     "config/ufes/protocolo.toml", "requirements-lock.txt"):
        alvo = raiz / relativo
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / relativo, alvo)
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(raiz))
    for modulo in (estudo, selecao):
        monkeypatch.setattr(modulo, "particoes", lambda r: {"toy_UFES": "treino"})
    pasta = raiz / "outputs/estudo"
    estudo.executar(pasta, raiz, ["toy_UFES"], [1001, 1002], None,
                   {"tipo": "teste"}, protocolo.ambiente(), progresso=lambda s: None)
    return raiz, pasta


def test_desempate_usa_seed_e_descarta_inviavel_mesmo_com_fo_menor():
    base = {"instancia": "x", "construtivo": "fo_gulosa_cpp", "referencia": False,
            "factivel": True, "nao_alocadas": 0, "fo": 15}
    linhas = [{**base, "semente": 9, "tempo_construcao_s": 1},
              {**base, "semente": 3, "tempo_construcao_s": 10},
              {**base, "semente": 1, "factivel": False, "nao_alocadas": 1, "fo": 0},
              {**base, "semente": 2, "referencia": True, "fo": 0}]
    assert selecao.selecionar(linhas, ["x"])["x"]["semente"] == 3


def test_exporta_grade_medida_sem_reconstruir_e_piloto_conserva(estudo_toy, monkeypatch):
    from timetable.experiments import construcao

    raiz, pasta = estudo_toy
    destino = raiz / "outputs/iniciais"
    monkeypatch.setattr(construcao, "preparar_construtivos",
                        lambda *a, **k: pytest.fail("Reconstruiu uma inicial selecionada"))
    resultado = selecao.exportar(pasta, destino, raiz=raiz)
    escolha = resultado["selecao"]["toy_UFES"]
    reg = ler_registro(pasta / escolha["origem"]["registro"])
    arquivo = destino / "toy_UFES/melhor.json"
    payload = json.loads(arquivo.read_bytes())
    assert payload["melhor"]["solucao"] == reg["depois"]["solucao"]
    assert payload["seed_construcao"] == reg["seed_construcao"]
    assert payload["resultados_construtivos"]["fo_gulosa_cpp"]["tempo_s"] == (
        reg["medidas"]["tempo_construcao_s"] + reg["medidas"]["tempo_avaliacao_s"])
    entrada = {"arquivo": "data/instances/ufes/toy_UFES.ctt",
               "inicial": arquivo.relative_to(raiz).as_posix(),
               "inicial_sha256": sha256_bytes(arquivo.read_bytes()),
               "seed_construcao": payload["seed_construcao"],
               "maquina_construcao": protocolo.ambiente()["maquina"]}
    p = {"problema": "ufes", "instancias": ["toy_UFES"], "iniciais_fixas": True,
         "entradas": {"toy_UFES": entrada}}
    entradas, custos = piloto.preparar_iniciais(p, raiz / "outputs/piloto", {}, raiz=raiz)
    assert (raiz / entradas["toy_UFES"]["inicial"]).read_bytes() == arquivo.read_bytes()
    assert custos["toy_UFES"] == payload["resultados_construtivos"]["fo_gulosa_cpp"]["tempo_s"]
    assert entradas["toy_UFES"]["seed_construcao"] == payload["seed_construcao"]
    with pytest.raises(FileExistsError):
        selecao.exportar(pasta, destino, raiz=raiz)
    with pytest.raises(ValueError, match="hash congelado"):
        selecao.carregar_selecionada({**entrada, "inicial_sha256": "0" * 64}, raiz=raiz)
    with pytest.raises(ValueError, match="outra máquina"):
        selecao.carregar_selecionada({**entrada, "maquina_construcao": "outra"}, raiz=raiz)


def test_exportacao_recusa_matriz_parcial_e_entrada_alterada(estudo_toy):
    raiz, pasta = estudo_toy
    csv = pasta / "execucoes.csv"
    original = csv.read_bytes()
    csv.write_bytes(b"\n".join(original.splitlines()[:-1]) + b"\n")
    with pytest.raises(ValueError, match="incompleto"):
        selecao.exportar(pasta, raiz / "outputs/parcial", raiz=raiz)
    csv.write_bytes(original)
    entrada = raiz / "data/instances/ufes/toy_UFES.ctt"
    entrada.write_bytes(entrada.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Instância diferente"):
        selecao.exportar(pasta, raiz / "outputs/divergente", raiz=raiz)
    assert not (raiz / "outputs/parcial").exists()
    assert not (raiz / "outputs/divergente").exists()


def test_referencia_e_calibracao_conservam_as_iniciais(monkeypatch):
    from timetable.experiments.comparacao.dados import modelo

    ref = modelo("ufes", "alns")
    ref.update(tempo_total_s=180, parallel=1)
    ref["iniciais_fixas"] = True
    for nome in ref["instancias"]:
        ref["entradas"][nome].update(inicial=f"outputs/escolhidas/{nome}/melhor.json",
                                     seed_construcao=1035, inicial_sha256="a" * 64)
    p = piloto.plano_piloto("ufes", 180, [9001, 9002], metodos=["alns"])
    piloto.aplicar_referencia_piloto(p, ref)
    assert p["iniciais_fixas"]
    for nome in p["instancias"]:
        assert p["entradas"][nome] == ref["entradas"][nome]
    resumo = {"perfil_piloto": "vazao", "completo": True, "sem_carga_externa": True,
              "problema": "ufes", "espaco_parametros": p["espaco_parametros"],
              "representativas": True, "sementes": [9001, 9002], "plano": p,
              "instancias_treino": p["instancias"], "ambiente": {}, "codigo": {},
              "entradas_sha256": {}, "recomendacoes": [{"metodo": "alns", "parallel": 1,
                  "limite_s": 180, "dominio": [80, 140], "horizonte_resfriamento_iteracoes": 740}]}
    resumo["sha256"] = protocolo.identidade(resumo)
    monkeypatch.setattr(piloto, "conferir_calibracao", lambda plano: None)
    # Isola a propagação do conjunto; a prova térmica tem seus próprios testes.
    novo = piloto.calibrar(copy.deepcopy(ref), resumo)
    assert novo["iniciais_fixas"]
    for nome in p["instancias"]:
        assert novo["entradas"][nome] == ref["entradas"][nome]


def test_remedicao_preserva_grade_seed_e_origem_e_rejeita_mudanca(estudo_toy, monkeypatch):
    raiz, pasta = estudo_toy
    destino = raiz / "outputs/selecionadas"
    selecao.exportar(pasta, destino, raiz=raiz)
    arquivo = destino / "toy_UFES/melhor.json"
    original = arquivo.read_bytes()
    payload = json.loads(original)
    plano = {"iniciais_fixas": True, "instancias": ["toy_UFES"], "entradas": {
        "toy_UFES": {"arquivo": "data/instances/ufes/toy_UFES.ctt",
                     "inicial": arquivo.relative_to(raiz).as_posix(),
                     "inicial_sha256": sha256_bytes(original),
                     "seed_construcao": payload["seed_construcao"],
                     "maquina_construcao": "maquina_de_origem"}}}
    novo = selecao.remedir(plano, raiz / "outputs/remedidas", raiz=raiz, codigo={"teste": True})
    entrada = novo["entradas"]["toy_UFES"]
    remedida, _ = selecao.carregar_selecionada(entrada, raiz=raiz)
    assert remedida["melhor"] == payload["melhor"]
    assert remedida["origem_estudo"] == payload["origem_estudo"]
    assert remedida["seed_construcao"] == payload["seed_construcao"]
    assert remedida["origem_medicao"]["inicial_origem_sha256"] == sha256_bytes(original)
    assert arquivo.read_bytes() == original
    with pytest.raises(FileExistsError):
        selecao.remedir(plano, raiz / "outputs/remedidas", raiz=raiz, codigo={})
    real = estudo._uma_execucao

    def divergente(*a, **kw):
        r = real(*a, **kw)
        r["_estado"]["solucao"]["nao_alocadas"] = 1
        return r

    monkeypatch.setattr(estudo, "_uma_execucao", divergente)
    with pytest.raises(ValueError, match="outra grade"):
        selecao.remedir(plano, raiz / "outputs/recusadas", raiz=raiz, codigo={})
    assert not (raiz / "outputs/recusadas").exists()
    assert arquivo.read_bytes() == original


def test_remede_as_quatro_grades_selecionadas_do_treino(tmp_path, monkeypatch):
    plano = json.loads((RAIZ / "config/ufes/alns_irace_11.json").read_bytes())
    # Este controle reproduz as quatro grades históricas; as duas ALG novas ainda
    # dependem do estudo explícito e não são iniciais selecionadas no plano-base.
    plano["instancias"] = ["ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"]
    raiz = tmp_path / "repo"
    relativos = {"config/ufes/pesos_soft.toml", "config/ufes/protocolo.toml",
                 "requirements-lock.txt"}
    for nome in plano["instancias"]:
        entrada = plano["entradas"][nome]
        relativos.update([entrada["arquivo"], entrada["inicial"]])
        relativos.add(str(Path(entrada["inicial"]).parent.parent / "manifesto.json"))
    for relativo in relativos:
        destino = raiz / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / relativo, destino)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(raiz))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    novo = selecao.remedir(plano, raiz / "outputs/remedidas", raiz=raiz,
                          codigo={"tipo": "teste_descartavel"})
    for nome in plano["instancias"]:
        entrada = novo["entradas"][nome]
        payload, _ = selecao.carregar_selecionada(entrada, raiz=raiz)
        original = json.loads((RAIZ / plano["entradas"][nome]["inicial"]).read_bytes())
        assert payload["melhor"] == original["melhor"]
        assert entrada["seed_construcao"] == plano["entradas"][nome]["seed_construcao"]
