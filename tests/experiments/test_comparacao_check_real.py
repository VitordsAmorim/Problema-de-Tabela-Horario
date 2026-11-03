"""A checagem temporal exercita R e os dois ALNS reais, sem iniciar racing."""

import shutil

import pytest

from tests.apoio.itc import TOY
from timetable.experiments.comparacao import campanha, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.itc_iniciais import preparar_inicial
from timetable.solver.construtivos.itc2007.cb_ctt import ParametrosConstrucao

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize("problema", ["ufes", "itc2007_cbctt"])
def test_check_irace_executa_alns_real_e_preserva_rodadas(
    repositorio, tmp_path, monkeypatch, problema
):
    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript com irace 4.4.3")
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    nome = "toy_UFES" if problema == "ufes" else "comp01"
    plano = modelo(problema, "alns")
    plano.update(etapa="sintonia", tempo_total_s=2, seeds_irace=[101, 211],
                 max_experiments=500, parallel=2, particoes_aprovadas=True)
    plano["instancias"] = plano["instancias_sintonia"] = [nome]
    plano["particoes"] = {
        "treino": [nome], "validacao": [], "avaliacao_final": [], "descritivo": []}
    if problema == "ufes":
        plano["entradas"] = {nome: {
            "arquivo": "data/instances/ufes/toy_UFES.ctt",
            "inicial": "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/"
                       "construtivos/toy_UFES/melhor.json", "seed_construcao": 42}}
    else:
        arquivo = repositorio / "data/instances/itc2007/cb_ctt/comp01.ctt"
        arquivo.write_text(TOY, encoding="utf-8")
        deposito = repositorio / "outputs/itc/solucoes_construtivas/testes/atual/objetos_check"
        ref, _ = preparar_inicial(arquivo, deposito, seed=42,
                                 parametros=ParametrosConstrucao(),
                                 codigo={"tipo": "checkout_descartavel"})
        manifesto = deposito.parent / "manifesto_check.json"
        campanha.gravar(manifesto, {"problema": problema, "iniciais": {
            nome: {**ref, "base_deposito": "manifesto", "deposito": "objetos_check"}}})
        plano["entradas"] = {nome: {
            "arquivo": arquivo.relative_to(repositorio).as_posix(),
            "manifesto": manifesto.relative_to(repositorio).as_posix(), "seed_construcao": 42}}
    pasta = tmp_path / "pasta com espacos" / "check_temporal"
    campanha.preparar(plano, pasta, preservado=False)
    monkeypatch.setattr(sintonia, "RAIZ", repositorio)
    sintonia.rodar_irace(pasta, rscript, check=True)
    verificada = pasta / "verificacao_irace/r01"
    assert (verificada / "verificada.json").is_file()
    assert len(list(verificada.glob("avaliacoes/*/conclusao.json"))) == 3
    assert not (pasta / "rodadas").exists()
    assert not list(verificada.glob("irace.Rdata"))
    recibos = {p: p.read_bytes() for p in verificada.glob("avaliacoes/*/conclusao.json")}
    sintonia.rodar_irace(pasta, rscript, check=True)
    assert recibos == {p: p.read_bytes() for p in verificada.glob("avaliacoes/*/conclusao.json")}
