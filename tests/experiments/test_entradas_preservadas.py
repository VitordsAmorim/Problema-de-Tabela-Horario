"""Identidade das entradas independe de diretórios de campanhas descompactadas."""

import json
import shutil
from pathlib import Path

import pytest

from scripts.manutencao.controle_toy import entrada_controle
from tests.apoio.caminhos import RAIZ
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.brkga import instancia_salva
from timetable.experiments.entradas import resolver_instancia_ufes

pytestmark = pytest.mark.rapido
FIXTURE = RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
REFERENCIA = json.loads((FIXTURE.parent / "referencia.json").read_bytes())


def test_controle_independe_de_campanhas_e_nao_usa_toy_atual(tmp_path: Path) -> None:
    preservada = tmp_path / FIXTURE.relative_to(RAIZ)
    preservada.parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE, preservada)
    atual = tmp_path / "data/instances/ufes/toy_UFES.ctt"
    atual.parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / atual.relative_to(tmp_path), atual)
    assert sha256_arquivo(atual) != REFERENCIA["instancia_sha256"]
    assert entrada_controle(tmp_path, REFERENCIA) == preservada
    assert not (tmp_path / "outputs").exists()


@pytest.mark.parametrize("conteudo", [None, b"entrada adulterada"])
def test_recusa_entrada_preservada_ausente_ou_adulterada(tmp_path, conteudo) -> None:
    preservada = tmp_path / FIXTURE.relative_to(RAIZ)
    preservada.parent.mkdir(parents=True)
    if conteudo is not None:
        preservada.write_bytes(conteudo)
    atual = tmp_path / "data/instances/ufes/toy_UFES.ctt"
    atual.parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / atual.relative_to(tmp_path), atual)
    with pytest.raises(ValueError, match="não substituir"):
        entrada_controle(tmp_path, REFERENCIA)


@pytest.mark.parametrize("nome", ["ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"])
def test_iniciais_de_producao_localizam_bytes_historicos_sem_usar_entrada_atual(nome: str) -> None:
    inicial = RAIZ / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
    sha = json.loads((inicial / nome / "melhor.json").read_bytes())["instancia_sha256"]
    versao = "v20261111_alegre_labs" if nome.startswith("ALG") else "v20261111_lab2_20"
    esperada = RAIZ / "data/instances_historicas/ufes" / versao / f"{nome}.txt"
    assert resolver_instancia_ufes(f"Z:/campanha_ausente/fontes/{nome}.txt", sha) == esperada
    assert sha256_arquivo(esperada) == sha
    assert sha256_arquivo(RAIZ / "data/instances/ufes" / f"{nome}.txt") != sha


@pytest.mark.parametrize("nome", ["ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241"])
def test_historica_real_adulterada_nao_libera_inicial_antiga(nome, tmp_path) -> None:
    inicial = RAIZ / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos"
    sha = json.loads((inicial / nome / "melhor.json").read_bytes())["instancia_sha256"]
    preservada = resolver_instancia_ufes(f"Z:/ausente/{nome}.txt", sha).relative_to(RAIZ)
    copia = tmp_path / preservada
    copia.parent.mkdir(parents=True)
    copia.write_bytes((RAIZ / preservada).read_bytes() + b"\n")
    atual = tmp_path / "data/instances/ufes" / f"{nome}.txt"
    atual.parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / atual.relative_to(tmp_path), atual)
    with pytest.raises(ValueError, match="não substituir"):
        resolver_instancia_ufes(f"Z:/ausente/{nome}.txt", sha, raiz=tmp_path)


def test_brkga_cplex_localizam_toy_preservada_sem_campanha() -> None:
    registro = {
        "instancia": "Z:/campanha_ausente/fontes/toy_UFES.ctt",
        "instancia_sha256": REFERENCIA["instancia_sha256"],
        "problema": "ufes",
    }
    assert instancia_salva(registro) == FIXTURE
