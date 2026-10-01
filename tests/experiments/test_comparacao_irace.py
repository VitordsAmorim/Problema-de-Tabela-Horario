"""Integração do executor R com irace real; função sintética, sem campanha científica."""

import shutil
import subprocess
import sys
from dataclasses import asdict, is_dataclass

import pytest

from tests.apoio.caminhos import RAIZ
from timetable.experiments.comparacao.adaptadores import parametros
from timetable.experiments.comparacao.dados import modelo
from timetable.experiments.comparacao.sintonia import arquivo_parametros, dominios

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize(
    "problema,metodo", [("ufes", "alns"), ("itc2007_cbctt", "alns"), ("itc2007_cbctt", "brkga")]
)
def test_rdata_elites_sementes_e_paralelismo(tmp_path, problema, metodo):
    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript e irace 4.4.3")
    p = modelo(problema, metodo)
    p["tempo_total_s"] = 2
    cfg, rcl = parametros(p, p["configuracoes"][0])
    base = asdict(cfg) if is_dataclass(cfg) else cfg
    base["rcl_tamanho"] = rcl
    nomes = list(dominios(p))
    rodada = tmp_path / "rodada com espacos"
    rodada.mkdir()
    (rodada / "parameters.txt").write_bytes(arquivo_parametros(p).read_bytes())
    (rodada / "default.txt").write_text(
        " ".join(nomes) + "\n" + " ".join(str(base[k]) for k in nomes) + "\n", encoding="utf-8"
    )
    (rodada / "treino.txt").write_text("a\nb\nc\nd\ne\n", encoding="utf-8")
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
          sum(!is.na(res$experiments)) > 0, res$scenario$parallel == 2L,
          res$scenario$firstTest == 5L, res$scenario$blockSize == 1L,
          res$scenario$eachTest == 1L, res$scenario$mu == 5L,
          res$scenario$confidence == .95, isTRUE(res$scenario$elitist),
          identical(res$scenario$postselection, FALSE), res$scenario$testType == "friedman")
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            rscript,
            "--vanilla",
            str(driver),
            str(tmp_path),
            str(rodada),
            sys.executable,
            str(RAIZ),
            "500",
            "1942",
            "2",
            *(str(int(p["racing"][k])) if type(p["racing"][k]) is bool
              else str(p["racing"][k]) for k in (
                  "firstTest", "blockSize", "eachTest", "mu", "confidence",
                  "elitist", "postselection", "testType")),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
