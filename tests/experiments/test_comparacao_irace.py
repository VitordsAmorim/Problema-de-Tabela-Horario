"""Integração do executor R com irace real; função sintética, sem campanha científica."""

import csv
import json
import shutil
import subprocess

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.sintonia import (
    _comando_rodada,
    _entradas_rodada,
    conferir_orcamento_irace,
)

pytestmark = pytest.mark.integracao


def executar_r_sintetico(tmp_path, plano, seed_irace, rscript):
    rodada = tmp_path / "rodada com espacos"
    rodada.mkdir()
    for nome, conteudo in _entradas_rodada(plano).items():
        (rodada / nome).write_text(conteudo, encoding="utf-8")
    driver = tmp_path / "auditoria.R"
    driver.write_text(
        """args <- commandArgs(trailingOnly = TRUE)
expressoes <- parse(file.path(args[4], "tuning/irace/comparacao/executar.R"))
for (expr in expressoes) {
  atrib <- is.call(expr) && identical(expr[[1]], as.name("<-"))
  if (atrib && identical(expr[[2]], as.name("args"))) next
  eval(expr, envir=.GlobalEnv)
  if (atrib && identical(expr[[2]], as.name("target"))) {
    target <- function(experiment, scenario) {
      cfg <- experiment$configuration
      nomes <- setdiff(names(cfg), c(".ID.", ".PARENT."))
      list(cost=sum(as.numeric(unlist(cfg[nomes]))), time=.001)
    }
  }
}
res <- irace::read_logfile(file.path(rodada, "irace.Rdata"))
stopifnot(nrow(irace::getFinalElites(res, n=0)) > 0,
          nrow(read.csv(file.path(rodada, "sementes.csv"))) > 0,
          sum(!is.na(res$experiments)) > 0, res$scenario$parallel == as.integer(args[7]),
          res$scenario$firstTest == 5L, res$scenario$blockSize == 1L,
          res$scenario$eachTest == 1L, res$scenario$mu == 5L,
          res$scenario$confidence == .95, isTRUE(res$scenario$elitist),
          identical(res$scenario$postselection, FALSE), res$scenario$testType == "friedman")
""",
        encoding="utf-8",
    )
    comando = _comando_rodada(plano, rscript, tmp_path, rodada, seed_irace)
    comando[2] = str(driver)
    return subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )


@pytest.fixture
def rscript():
    executavel = shutil.which("Rscript")
    if not executavel:
        pytest.skip("Exige Rscript e irace 4.4.3")
    return executavel


@pytest.mark.parametrize(
    "problema,metodo", [("ufes", "alns"), ("itc2007_cbctt", "alns"), ("itc2007_cbctt", "brkga")]
)
def test_rdata_elites_sementes_e_paralelismo(tmp_path, rscript, problema, metodo):
    p = modelo(problema, metodo)
    p.update(tempo_total_s=2, parallel=2, max_experiments=500,
             instancias=["a", "b", "c", "d", "e"])
    proc = executar_r_sintetico(tmp_path, p, 1942, rscript)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.parametrize("braco", [
    "alns", "brkga_uma_chave", "brkga_duas_chaves", "brkga_uma_chave_rcl3",
])
@pytest.mark.parametrize("rodada", [0, 1])
def test_cenarios_iccsa_orcamento_real_com_custo_sintetico(tmp_path, rscript, braco, rodada):
    decisao = json.loads((RAIZ / "config/itc2007/cb_ctt/itc.json").read_bytes())
    alns = braco == "alns"
    p = modelo("itc2007_cbctt", "alns" if alns else "brkga", iccsa=True)
    revisao = braco == "brkga_uma_chave_rcl3"
    if revisao:
        nova = json.loads((RAIZ / "config/itc2007/cb_ctt/iccsa_comp05.json").read_bytes())
        p["decisoes_experimentais"] = {"revisao_comp05": nova}
        p["seeds_irace"] = nova["seeds_irace"]
    else:
        p["seeds_irace"] = decisao["seeds_irace"][braco]
    p["max_experiments"] = decisao["max_experiments"]
    if alns:
        p["calibracao_temporal"] = {"dominio": [60, 140]}
        p["horizonte_resfriamento_iteracoes"] = 5738
        p["configuracoes"][0]["parametros"]["selecao_reativa_b"] = 60
    else:
        duas = braco == "brkga_duas_chaves"
        if duas:
            p.update(genes_por_aula=2, decodificador_brkga="itc_duas_chaves_mrv_posicoes_rcl_v2")
        p["calibracao_temporal"] = {"dominio": [3, 40 if duas else 16]}
        p["configuracoes"][0]["parametros"]["populacao"] = 30 if duas else 16
    if rodada == 0:
        minimo = 300 if alns else 180
        assert conferir_orcamento_irace(p, rscript) == {
            "minimo": minimo, "solicitado": 300, "parametros": 9 if alns else 5,
            "iteracoes": 5 if alns else 4, "sobreviventes": 5 if alns else 4,
        }
        with pytest.raises(ValueError, match=str(minimo)):
            conferir_orcamento_irace({**p, "max_experiments": minimo - 1}, rscript)
        # O racing real recusa o orçamento insuficiente antes da primeira chamada.
        abaixo = tmp_path / "abaixo_do_piso"
        abaixo.mkdir()
        insuficiente = {**p, "max_experiments": 200 if alns else minimo - 1}
        proc = executar_r_sintetico(abaixo, insuficiente, p["seeds_irace"][rodada], rscript)
        assert proc.returncode != 0 and f"at least '{minimo}'" in proc.stdout + proc.stderr
    proc = executar_r_sintetico(tmp_path, p, p["seeds_irace"][rodada], rscript)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    if revisao:
        pasta = tmp_path / "rodada com espacos"
        with (pasta / "elites.csv").open(encoding="utf-8") as arquivo:
            elites = list(csv.DictReader(arquivo))
        assert elites and all(3 <= int(c["rcl_tamanho"]) <= 8 for c in elites)
        with (pasta / "sementes.csv").open(encoding="utf-8") as arquivo:
            sorteadas = {int(linha["seed"]) for linha in csv.DictReader(arquivo)}
        assert sorteadas.isdisjoint(nova["sementes_selecao"] + decisao["sementes_final"])
