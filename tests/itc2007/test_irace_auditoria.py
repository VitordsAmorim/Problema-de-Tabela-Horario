"""O fechamento real do irace deve conservar histórico, não só a tabela de elites."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


pytestmark = pytest.mark.integracao


def test_fechamento_r_preserva_rdata_e_exporta_elite(tmp_path):
    rscript = shutil.which('Rscript')
    if rscript is None:
        pytest.skip('Integração de auditoria exige Rscript com irace 4.4.3')
    pasta = tmp_path / 'auditoria com espacos'
    pasta.mkdir()
    (pasta / 'treino.txt').write_text('\n'.join(
        str(RAIZ / f'data/instances/itc2007/cb_ctt/comp{i:02}.ctt')
        for i in range(1, 8)), encoding='utf-8')
    driver = tmp_path / 'auditoria.R'
    driver.write_text('''args <- commandArgs(trailingOnly = TRUE)
expressoes <- parse(file.path(args[3], "tuning/irace/itc2007/executar.R"))
for (expr in expressoes) {
  atribuicao <- is.call(expr) && identical(expr[[1]], as.name("<-"))
  if (atribuicao && identical(expr[[2]], as.name("args"))) next
  eval(expr, envir=.GlobalEnv)
  if (atribuicao && identical(expr[[2]], as.name("target"))) {
    target <- function(experiment, scenario) {
      list(cost=experiment$configuration$destroy_kappa + experiment$configuration$ruido)
    }
  }
}
load(file.path(pasta, "irace.Rdata"))
stopifnot(is.list(iraceResults), !is.data.frame(iraceResults),
          sum(!is.na(iraceResults$experiments)) > 0,
          length(iraceResults$allElites) > 0,
          nrow(iraceResults$allConfigurations) >= 2,
          nrow(read.csv(file.path(pasta, "elite.csv"))) == 1,
          normalizePath(iraceResults$scenario$execDir) == normalizePath(pasta))
''', encoding='utf-8')
    proc = subprocess.run([rscript, '--vanilla', str(driver), str(pasta), sys.executable,
                           str(RAIZ), '84', '1942'], capture_output=True, text=True,
                          encoding='utf-8', errors='replace', timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
