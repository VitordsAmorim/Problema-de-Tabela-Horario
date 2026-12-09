"""Medição VIX das grades conhecidas, retomada e detecção de trocas no preparo."""

import shutil
from pathlib import Path

import pytest

from tests.apoio.caminhos import INSTANCIA_TOY, RAIZ
from timetable.experiments import referencias_vix_24h as refs
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.comparacao import campanha, protocolo
from timetable.experiments.construcao import CONSTRUTIVOS


@pytest.mark.rapido
def test_receitas_correspondem_ao_recorte_publicado_das_doze() -> None:
    documento = campanha.ler(RAIZ / refs.RECEITAS)
    recorte = campanha.ler(
        RAIZ / "Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/ufes_r02_20_sementes_180s.json",
    )
    assert documento["origem"]["manifesto_sha256"] == recorte["manifesto_sha256"]
    assert documento["origem"]["commit"] == recorte["codigo"]["commit"]
    grupos = {g["instancia"]: g for g in recorte["grupos"]}
    assert set(documento["instancias"]) == set(grupos) and len(grupos) == 12
    for nome, receita in documento["instancias"].items():
        assert receita["seed_construcao"] == grupos[nome]["seed_construcao"]
        metodos = CONSTRUTIVOS if receita["seed_construcao"] == 42 else ("fo_gulosa_cpp",)
        assert tuple(receita["construtivos"]) == metodos
        assert len(bytes.fromhex(receita["alocacoes_sha256"])) == 32


@pytest.fixture
def toy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    entrada = tmp_path / "data/instances/ufes/toy_UFES.txt"
    entrada.parent.mkdir(parents=True)
    shutil.copyfile(INSTANCIA_TOY, entrada)
    pesos = tmp_path / refs.PESOS
    pesos.parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / refs.PESOS, pesos)
    campanha.gravar(tmp_path / refs.PERFIL_ALNS, {
        "instancias_sha256": {"toy_UFES": sha256_arquivo(entrada)},
        "pesos_sha256": sha256_arquivo(pesos),
    })
    reg = campanha.ler(RAIZ / "tests/fixtures/regressao_toy_740/referencia.json")
    alocacoes = sorted(reg["antes"]["solucao"]["alocacoes"], key=lambda aula: aula["id_aula"])
    campanha.gravar(tmp_path / refs.RECEITAS, {"instancias": {"toy_UFES": {
        "seed_construcao": 42, "construtivos": list(CONSTRUTIVOS),
        "alocacoes_sha256": protocolo.identidade(alocacoes),
    }}})
    ambiente = {**protocolo.ambiente(), "maquina": "VIXNBK235659",
                "python": "3.11.9", "pythonhashseed": "0"}
    monkeypatch.setattr(protocolo, "ambiente", lambda: ambiente)
    monkeypatch.setattr(campanha, "codigo_atual", lambda: {"tipo": "revisao_teste"})
    return tmp_path


@pytest.mark.integracao
def test_mede_portfolio_na_toy_e_retoma_sem_reconstruir(
    toy: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    destino = toy / "outputs/preparacao"
    entradas = refs.preparar_referencias(toy, destino)
    entrada = entradas["toy_UFES"]
    inicial = campanha.ler(toy / entrada["inicial"])
    assert inicial["melhor"]["avaliacao"]["objetivo"] == 40
    custo = sum(r["tempo_s"] for r in inicial["resultados_construtivos"].values())
    prova = campanha.ler(toy / entrada["medicao_construcao"])
    assert custo > 0 and prova["custos_s"]["toy_UFES"] == custo
    assert set(inicial["resultados_construtivos"]) == set(CONSTRUTIVOS)
    monkeypatch.setattr(refs, "preparar_construtivos", lambda *a, **kw: pytest.fail("reconstruiu"))
    assert refs.preparar_referencias(toy, destino) == refs.entradas_preparadas(toy, destino)
    arquivo = toy / entrada["inicial"]
    arquivo.write_bytes(arquivo.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="alterada"):
        refs.preparar_referencias(toy, destino)


@pytest.mark.integracao
def test_grade_divergente_nao_certifica_tentativa(toy: Path) -> None:
    receita = campanha.ler(toy / refs.RECEITAS)
    receita["instancias"]["toy_UFES"]["alocacoes_sha256"] = "0" * 64
    campanha.gravar(toy / refs.RECEITAS, receita)
    destino = toy / "outputs/preparacao"
    with pytest.raises(ValueError, match="diverge da inicial"):
        refs.preparar_referencias(toy, destino)
    assert not (destino / "medicao_construcao.json").exists()
    assert not (destino / "toy_UFES.json").exists()
