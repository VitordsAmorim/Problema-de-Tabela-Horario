"""Fechamento real Toy, integridade, completude e preservação dos originais."""
import argparse
import json
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from tests.apoio.registros_v2 import consolidar_registros
from timetable.experiments.artefatos import escrever_json, sha256_arquivo
from timetable.experiments.campanha import execucao_campanha
from timetable.experiments.fechamento import conferir_pacote, fechar_campanha, validar
from timetable.experiments.registros import ler_registro
from timetable.experiments.runner import ExperimentConfig, run_instance
from timetable.problems.ufes.evaluation.pesos import carregar_perfil_pesos

ROOT = Path(__file__).resolve().parents[2]


pytestmark = pytest.mark.integracao


@pytest.fixture
def campanha(tmp_path, monkeypatch):
    # Exercita o acervo V2 histórico, inclusive seus arquivos e ponteiros originais.
    from tests.apoio.registros_v2 import _salvar_v2
    from timetable.experiments import runner
    monkeypatch.setattr(runner, "salvar_registro", _salvar_v2)
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    pasta = tmp_path / "outputs/campanhas/toy_fechamento"
    pasta.mkdir(parents=True)
    fontes = pasta / "fontes"
    shutil.copytree(ROOT / "timetable", fontes / "timetable",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (fontes / "config/ufes").mkdir(parents=True)
    shutil.copy2(ROOT / "config/ufes/pesos_soft.toml", fontes / "config/ufes/pesos_soft.toml")
    (fontes / "data/instances/ufes").mkdir(parents=True)
    instancia = fontes / "data/instances/ufes/toy_UFES.ctt"
    shutil.copy2(ROOT / "data/instances/ufes/toy_UFES.ctt", instancia)
    hashes = {p.relative_to(fontes).as_posix(): sha256_arquivo(p)
              for p in fontes.rglob("*") if p.is_file()}
    with ZipFile(pasta / "fontes.zip", "x", compression=ZIP_DEFLATED) as z:
        for nome in hashes:
            z.write(fontes / nome, nome)
    escrever_json(pasta / "manifesto.json", {
        "hashes": hashes, "fontes_zip_sha256": sha256_arquivo(pasta / "fontes.zip"),
        "perfil_pesos": carregar_perfil_pesos(fontes / "config/ufes/pesos_soft.toml"),
        "pythonhashseed": "0", "rodadas_previstas": [
            {"instancia": "toy_UFES", "run_id": "teste", "seed": 42, "iters": 3}],
    })
    base = dict(caminho_instancia=instancia, run_id="teste", raiz=pasta,
                args=argparse.Namespace(elite=0.5), seed_utilizada=42,
                construtivos_a_executar=["fo_gulosa_cpp"])
    diretorio = str(pasta / "construtivos")
    with execucao_campanha(pasta):
        run_instance(**base, config=ExperimentConfig(
            etapa="construir", dir_construtivos=diretorio))
        run_instance(**base, config=ExperimentConfig(
            dir_construtivos=diretorio,
            parametros_alns={"iters": 3, "max_iters_sem_melhoria": 4, "tempo_max_s": None}))
    return tmp_path, pasta


def rodada(pasta):
    return pasta / "outputs/execucoes/toy_UFES/teste.json"


def test_fecha_campanha_movida_sem_colidir_problema_algoritmo(campanha):
    raiz, antiga = campanha
    nova = raiz / "outputs/ufes/alns/completas/toy_fechamento"
    nova.parent.mkdir(parents=True)
    antiga.rename(nova)
    pacote, resumo = fechar_campanha(antiga, raiz=raiz)
    assert pacote.name == "ufes__alns__toy_fechamento.zip"
    assert resumo is None
    assert not (raiz / "outputs/acervo/ufes/derivados").exists()
    assert conferir_pacote(pacote)["rodadas"] == 1


@pytest.fixture
def piloto(campanha):
    raiz, pasta = campanha
    m = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
    r = ler_registro(rodada(pasta))
    r["run_id"] = "referencia_seed42"
    path = rodada(pasta).with_name("referencia_seed42.json")
    rodada(pasta).rename(path)
    escrever_json(path, r)
    plano = {"versao": 2, "hashes": m["hashes"], "pythonhashseed": "0",
             "tarefas": [{"instancia": "toy_UFES.ctt", "config": "referencia", "seed": 42}],
             "sementes_construcao": {"toy_UFES.ctt": 42},
             "parametros_efetivos": {"referencia": r["parametros_alns"]},
             "iniciais": {"toy_UFES": {"sha256": r["construcao"]["arquivo_sha256"]}}}
    escrever_json(pasta / "plano.json", plano)
    (pasta / "plano.sha256").write_text(sha256_arquivo(pasta / "plano.json"))
    return raiz, pasta, path


def test_piloto_fecha_sem_modificar_registros_ou_publicar(piloto):
    raiz, pasta, path = piloto
    original = path.read_bytes()
    pacote, resumo = fechar_campanha(pasta, raiz=raiz)
    assert conferir_pacote(pacote)["tipo"] == "piloto"
    assert path.read_bytes() == original
    assert resumo is None
    assert not (raiz / "outputs/acervo/ufes/derivados").exists()


def test_piloto_interrompido_nao_e_confundido_com_concluido(piloto):
    raiz, pasta, path = piloto
    path.unlink()
    with pytest.raises(ValueError, match="incompleto"):
        fechar_campanha(pasta, raiz=raiz)
    pacote, resumo = fechar_campanha(pasta, raiz=raiz, interrompida="worker interrompido")
    assert conferir_pacote(pacote)["estado"] == "interrompida"
    with ZipFile(pacote) as arquivo:
        assert "ausente" in arquivo.read("_acervo/resumo.csv").decode("utf-8-sig")
    assert resumo is None


def test_piloto_com_worker_ativo_nao_pode_ser_arquivado(piloto):
    raiz, pasta, _ = piloto
    (pasta / "em_uso.lock").write_text("123")
    with pytest.raises(ValueError, match="em uso"):
        fechar_campanha(pasta, raiz=raiz, interrompida="não pode contornar o lock")


def editar(path, func):
    from timetable.experiments.fechamento import ler
    r = ler(path)
    func(r)
    escrever_json(path, r)


def test_toy_fecha_confere_move_e_repetir_nao_duplica(campanha):
    raiz, pasta = campanha
    original = rodada(pasta).read_bytes()
    pacote, resumo = fechar_campanha(pasta, mover_originais=True, raiz=raiz)
    assert not pasta.exists()
    assert (raiz / "to_delete/campanhas/toy_fechamento" / rodada(pasta).relative_to(pasta)
            ).read_bytes() == original
    assert conferir_pacote(pacote)["rodadas"] == 1
    with ZipFile(pacote) as z:
        assert z.read("outputs/execucoes/toy_UFES/teste.json") == original
        assert "fontes.zip" in z.namelist()
        assert not any(n.startswith("fontes/") for n in z.namelist())
        assert "_acervo/resumo.csv" in z.namelist()
        assert "fo_media" in z.read("_acervo/resumo.csv").decode("utf-8-sig")
    assert resumo is None
    antes = sha256_arquivo(pacote)
    assert fechar_campanha(pasta, mover_originais=True, raiz=raiz) == (pacote, resumo)
    assert antes == sha256_arquivo(pacote)
    assert len(list((raiz / "outputs/acervo/ufes").glob("*.zip"))) == 1


@pytest.mark.parametrize("caso", ["ativa", "faltante", "extra", "orcamento", "seed",
                                 "inviavel", "fo", "fonte", "inicial", "pesos"])
def test_recusa_campanha_invalida_sem_publicar_ou_mover(campanha, caso):
    raiz, pasta = campanha
    if caso == "ativa":
        editar(pasta / "execucao.json", lambda r: r.update(estado="em_execucao"))
    elif caso == "faltante":
        editar(pasta / "manifesto.json", lambda r: r["rodadas_previstas"].append(
            {"instancia": "toy_UFES", "run_id": "faltante", "seed": 43, "iters": 3}))
    elif caso == "extra":
        shutil.copy2(rodada(pasta), rodada(pasta).with_name("duplicada.json"))
    elif caso == "orcamento":
        editar(rodada(pasta), lambda r: r["orcamento"].update(iteracoes_executadas=2))
    elif caso == "seed":
        editar(rodada(pasta), lambda r: r.update(seed_alns=99))
    elif caso == "inviavel":
        editar(rodada(pasta), lambda r: r["depois"]["avaliacao"].update(hard_ok=False))
    elif caso == "fo":
        editar(rodada(pasta), lambda r: r["depois"]["avaliacao"].update(objetivo=0))
    elif caso == "fonte":
        with (pasta / "fontes/timetable/__init__.py").open("a") as f:
            f.write("\n# alterado")
    elif caso == "inicial":
        editar(pasta / "construtivos/toy_UFES/melhor.json", lambda r: r.update(seed_construcao=7))
    elif caso == "pesos":
        editar(rodada(pasta), lambda r: r["configuracao"]["pesos_soft"].update(janelas_professor=1))
    with pytest.raises(ValueError):
        fechar_campanha(pasta, mover_originais=True, raiz=raiz)
    assert pasta.exists()
    assert not (raiz / "outputs/acervo/ufes/toy_fechamento.zip").exists()
    assert not (raiz / "outputs/acervo/ufes/derivados/toy_fechamento/resumo.csv").exists()


def test_campanha_alterada_apos_fechamento_nao_sobrescreve(campanha):
    raiz, pasta = campanha
    pacote, _ = fechar_campanha(pasta, raiz=raiz)
    sha = sha256_arquivo(pacote)
    (pasta / "novo.txt").write_text("novo")
    with pytest.raises(ValueError, match="mudou"):
        fechar_campanha(pasta, raiz=raiz)
    assert sha256_arquivo(pacote) == sha


def test_repeticao_preserva_resumo_embutido_sem_publicacao(campanha):
    raiz, pasta = campanha
    pacote, resumo = fechar_campanha(pasta, raiz=raiz)
    sha = sha256_arquivo(pacote)
    with ZipFile(pacote) as arquivo:
        dados = arquivo.read("_acervo/resumo.csv")
    fechar_campanha(pasta, raiz=raiz)
    with ZipFile(pacote) as arquivo:
        assert arquivo.read("_acervo/resumo.csv") == dados
    assert sha256_arquivo(pacote) == sha
    assert resumo is None
    assert not (raiz / "outputs/acervo/ufes/derivados").exists()


def test_fecha_colecao_consolidada_reavaliando_fontes_congeladas(campanha):
    raiz, pasta = campanha
    consolidar_registros(pasta / "outputs/execucoes")
    ponteiro = rodada(pasta).read_bytes()
    assert json.loads(ponteiro)["tipo"] == "referencia_execucao"
    assert len(validar(pasta)) == 1
    pacote, resumo = fechar_campanha(pasta, raiz=raiz)
    with ZipFile(pacote) as arquivo:
        original = arquivo.read("_acervo/resumo.csv")
    with ZipFile(pacote) as arquivo:
        assert arquivo.read("outputs/execucoes/toy_UFES/teste.json") == ponteiro
        assert "outputs/execucoes/registros.jsonl.gz" in arquivo.namelist()
        assert arquivo.read("_acervo/resumo.csv") == original
    fechar_campanha(pasta, raiz=raiz)
    with ZipFile(pacote) as arquivo:
        assert arquivo.read("_acervo/resumo.csv") == original
    assert resumo is None


def test_pacote_adulterado_e_recusado(campanha):
    raiz, pasta = campanha
    pacote, _ = fechar_campanha(pasta, raiz=raiz)
    with ZipFile(pacote, "a") as z:
        z.writestr("intruso.txt", "alteração não prevista")
    with pytest.raises(ValueError, match="Inventário"):
        conferir_pacote(pacote)


def test_ablacao_reconhece_plano_e_inicial_congelada(campanha):
    _, pasta = campanha
    editar(pasta / "manifesto.json", lambda m: (
        m.pop("rodadas_previstas"), m.update(tarefas=[{
            "instancia": "data/instances/ufes/toy_UFES.ctt", "configuracao": "base",
            "semente": 42, "iters": 3}])))
    editar(rodada(pasta), lambda r: r.update(run_id="base_seed42"))
    assert len(validar(pasta)) == 1


def test_estado_registra_falha_sem_rotular_conclusao(tmp_path):
    with pytest.raises(RuntimeError):
        with execucao_campanha(tmp_path):
            raise RuntimeError("falhou")
    assert json.loads((tmp_path / "execucao.json").read_text())["estado"] == "falhou"


def test_recusa_caminhos_fora_de_outputs(tmp_path):
    with pytest.raises(ValueError, match="subpasta"):
        fechar_campanha(tmp_path, raiz=tmp_path)
