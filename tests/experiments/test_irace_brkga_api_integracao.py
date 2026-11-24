"""R/irace chama a API nativa real e a coleção mantém a identidade do motor."""

import os
import shutil
import subprocess
import sys

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.comparacao import adaptadores, campanha, sintonia
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.irace_brkga_api import carregar
from timetable.experiments.registros import ler_registro, listar_registros
from timetable.solver.brkga import compilar_api

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize("genes,espaco", [(2, "brkga_api_ufes"), (1, "brkga_api_ufes_uma_chave")])
def test_check_real_api_cache_e_binario_congelado(repositorio, tmp_path, monkeypatch, genes, espaco):
    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript e irace 4.4.3")
    env = dict(os.environ, PYTHONPATH=str(repositorio), PYTHONHASHSEED="0")
    subprocess.run([sys.executable, "-m", "timetable.solver.brkga.compilar_api"],
                   cwd=repositorio, env=env, check=True, capture_output=True, timeout=120)
    monkeypatch.setenv("TIMETABLE_REPOSITORIO", str(repositorio))
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    monkeypatch.setattr(compilar_api, "DESTINO", repositorio / ".tmp/brkga_api")
    p = modelo("ufes", "brkga")
    p.update(etapa="sintonia", tempo_total_s=5, seeds_irace=[2026111811],
             max_experiments=400, parallel=1, motor_brkga="api_cpp", genes_por_aula=genes,
             espaco_parametros=espaco, compilacao_api=compilar_api.conferir_binario()[1])
    p["racing"].update(nbIterations=2, minNbSurvival=2)
    p["instancias"] = p["instancias_sintonia"] = ["toy_UFES"]
    p["particoes"] = {"treino": ["toy_UFES"], "validacao": [],
                       "avaliacao_final": [], "descritivo": []}
    p["entradas"] = {"toy_UFES": {
        "arquivo": "data/instances/ufes/toy_UFES.ctt",
        "inicial": "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/"
                   "construtivos/toy_UFES/melhor.json", "seed_construcao": 42}}
    pasta = tmp_path / "pasta com espacos" / "irace_api"
    campanha.preparar(p, pasta, preservado=False)
    monkeypatch.setattr(sintonia, "RAIZ", repositorio)
    sintonia.rodar_irace(pasta, rscript, check=True)
    rodada = pasta / "verificacao_irace/r01"
    recibos = {f: f.read_bytes() for f in rodada.glob("avaliacoes/*/conclusao.json")}
    assert len(recibos) == 3 and not (pasta / "rodadas").exists()
    registros = [ler_registro(path) for path in listar_registros(rodada)]
    assert len(registros) == 3
    for r in registros:
        motor = r["configuracao"]["motor_brkga"]
        assert motor["nome"] == "api_cpp" and motor["compilacao"] == p["compilacao_api"]
        assert r["entrada"]["decodificador"]["genes_por_aula"] == genes
        assert r["depois"]["avaliacao"]["hard_ok"]
        assert r["status"] == "admissivel"
        assert r["orcamento"]["criterio"] == "tempo"
        assert r["contabilidade"]["limite_s"] == 5
    sintonia.rodar_irace(pasta, rscript, check=True)
    assert recibos == {f: f.read_bytes() for f in recibos}
    # Antes de carregar a DLL neste processo: Windows bloqueia arquivos carregados.
    binario, _ = compilar_api.conferir_binario()
    original = binario.read_bytes()
    try:
        binario.write_bytes(original + b"alterado")
        with pytest.raises(ValueError, match="alterado"):
            campanha.conferir(pasta)
    finally:
        binario.write_bytes(original)
    # Um worker real da calibração preserva instrumentação e orçamento próprios.
    p.update(nome="calibracao_toy", etapa="piloto", medir_desempenho=True, sementes=[211])
    destino = tmp_path / "calibracao_toy"
    monkeypatch.setattr(adaptadores, "__file__",
                        str(repositorio / "timetable/experiments/comparacao/adaptadores.py"))
    m = campanha.preparar(p, destino, preservado=False)
    campanha.worker(destino, m["tarefas"][0]["id"])
    _, linhas = campanha.resultados(destino)
    registro = linhas[0]["registro"]
    assert registro["entrada"]["decodificador"]["genes_por_aula"] == genes
    assert linhas[0]["observacao"]["factivel"]
    assert registro["orcamento"]["geracoes_completas"] > 0
    assert registro["desempenho"]["populacao_inicial_completa"]
    for fase in ("decodificacao", "validacao"):
        medicao = registro["desempenho"]["fases"][fase]
        assert medicao["n"] > 0 and 0 < medicao["max_s"] <= medicao["total_s"]


@pytest.mark.parametrize("perfil,custo", [
    ("24h", "ordenado"), ("semana", "ordenado"), ("6h", "ordenado"),
    ("6h", "empate"), ("6h", "aleatorio"),
])
def test_racing_perfis_com_r_real_e_custo_sintetico(tmp_path, perfil, custo):
    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript e irace 4.4.3")
    config, perfil_config = carregar(RAIZ, perfil, "VIX" if perfil == "6h" else "Brisingr")
    rodada = tmp_path / "rodada"
    rodada.mkdir()
    p = modelo("ufes", "brkga")
    p.update(motor_brkga="api_cpp", espaco_parametros="brkga_api_ufes_uma_chave")
    shutil.copyfile(sintonia.arquivo_parametros(p), rodada / "parameters.txt")
    nomes = list(config["referencia"])
    (rodada / "default.txt").write_text(" ".join(nomes) + "\n" + " ".join(
        str(config["referencia"][n]) for n in nomes) + "\n", encoding="utf-8")
    (rodada / "treino.txt").write_text("a\nb\nc\nd\n", encoding="utf-8")
    driver = tmp_path / "sintetico.R"
    driver.write_text('''args <- commandArgs(trailingOnly=TRUE)
expressoes <- parse(file.path(args[4], "tuning/irace/comparacao/executar.R"))
for (expr in expressoes) {
  atrib <- is.call(expr) && identical(expr[[1]], as.name("<-"))
  if (atrib && identical(expr[[2]], as.name("args"))) next
  eval(expr, envir=.GlobalEnv)
  if (atrib && identical(expr[[2]], as.name("target"))) {
    target <- function(experiment, scenario) {
      cfg <- experiment$configuration
      nomes <- setdiff(names(cfg), c(".ID.", ".PARENT."))
      list(cost=sum(as.numeric(unlist(cfg[nomes]))), time=180)
    }
  }
}
res <- irace::read_logfile(file.path(rodada, "irace.Rdata"))
stopifnot(nrow(irace::getFinalElites(res, n=0)) > 0,
          sum(!is.na(res$experiments)) > 0,
          res$scenario$maxExperiments == as.integer(args[5]),
          res$scenario$blockSize == 4L, res$scenario$parallel == 1L,
          res$scenario$firstTest == 1L, res$scenario$mu == 4L,
          identical(res$scenario$capping, FALSE))
''', encoding="utf-8")
    if custo != "ordenado":
        texto = driver.read_text(encoding="utf-8")
        texto = texto.replace("sum(as.numeric(unlist(cfg[nomes])))",
                              "1e12" if custo == "empate" else "runif(1)")
        driver.write_text(texto, encoding="utf-8")
    if perfil == "6h":
        with driver.open("a", encoding="utf-8") as f:
            f.write("\nstopifnot(res$scenario$nbIterations == 2L, "
                    "res$scenario$minNbSurvival == 2L)\n")
    args = [rscript, "--vanilla", str(driver), str(tmp_path), str(rodada), sys.executable,
            str(RAIZ), str(perfil_config["max_experiments"]),
            str(perfil_config["seeds_irace"][0]), "1"]
    for k in ("firstTest", "blockSize", "eachTest", "mu", "confidence", "elitist",
              "postselection", "testType"):
        valor = config["racing"][k]
        args.append(str(int(valor)) if type(valor) is bool else str(valor))
    if "nbIterations" in config["racing"]:
        args.extend(str(config["racing"][k]) for k in ("nbIterations", "minNbSurvival"))
    proc = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    orcamento = campanha.ler(rodada / "orcamento_irace.json")
    assert orcamento["solicitadas"] == perfil_config["max_experiments"]
    assert orcamento["realizadas"] > 0 and orcamento["blockSize"] == 4
