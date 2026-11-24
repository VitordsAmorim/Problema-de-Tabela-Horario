"""O terminal encaminha perfis, falha cedo e restaura o ambiente do usuário."""

import json
import os
import shutil
import subprocess

import pytest

from tests.apoio.caminhos import RAIZ

pytestmark = pytest.mark.rapido


@pytest.mark.parametrize("shell_nome", ["powershell", "pwsh"])
@pytest.mark.parametrize("etapa,perfil,maquina,genes,falhar", [
    ("Conferir", "6h", "Brisingr", None, False),
    ("Conferir", "24h", "Auto", 1, False),
    ("Completo", "semana", "Brisingr", 2, False),
    ("Executar", "24h", "VIX", 2, True)])
def test_terminal_encaminha_e_restaura(
    tmp_path, shell_nome, etapa, perfil, maquina, genes, falhar,
):
    shell = shutil.which(shell_nome)
    if not shell:
        pytest.skip(f"{shell_nome} não disponível")
    script = tmp_path / "scripts/experimentos/irace_brkga_api.ps1"
    script.parent.mkdir(parents=True)
    texto = (RAIZ / "scripts/experimentos/irace_brkga_api.ps1").read_text(encoding="utf-8")
    script.write_text(texto.replace('.venv/Scripts/python.exe', '.venv/Scripts/falso.ps1'),
                      encoding="utf-8")
    falso = tmp_path / ".venv/Scripts/falso.ps1"
    falso.parent.mkdir(parents=True)
    falso.write_text('''@{argumentos=@($args); hashseed=$env:PYTHONHASHSEED;
threads=$env:OMP_NUM_THREADS; codigo=$env:TIMETABLE_CODIGO_JSON} |
ConvertTo-Json -Compress | Set-Content -LiteralPath $env:TEST_LOG -Encoding UTF8
$global:LASTEXITCODE = [int]$env:TEST_FAIL
''', encoding="utf-8")
    comando = '''$env:PYTHONHASHSEED='antes'; $env:OMP_NUM_THREADS='7'
$env:TIMETABLE_CODIGO_JSON='codigo anterior'
$erro=$null
try {
  $extra=@{}
  if ($env:TEST_GENES) { $extra.GenesPorAula=[int]$env:TEST_GENES }
  & $env:TEST_SCRIPT -Etapa $env:TEST_STAGE -Perfil $env:TEST_PROFILE `
    -Maquina $env:TEST_MACHINE -MaquinaOciosa @extra
} catch { $erro=$_.Exception.Message }
@{erro=$erro; hashseed=$env:PYTHONHASHSEED; threads=$env:OMP_NUM_THREADS;
codigo=$env:TIMETABLE_CODIGO_JSON} | ConvertTo-Json -Compress |
Set-Content -LiteralPath $env:TEST_RESULT -Encoding UTF8
'''
    env = dict(os.environ, TEST_SCRIPT=str(script), TEST_STAGE=etapa, TEST_PROFILE=perfil,
               TEST_LOG=str(tmp_path / "chamadas.json"), TEST_RESULT=str(tmp_path / "fim.json"),
               TEST_MACHINE=maquina, TEST_GENES="" if genes is None else str(genes),
               TEST_FAIL="9" if falhar else "0")
    proc = subprocess.run([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", comando],
                          env=env, capture_output=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    chamada = json.loads((tmp_path / "chamadas.json").read_text(encoding="utf-8-sig"))
    fim = json.loads((tmp_path / "fim.json").read_text(encoding="utf-8-sig"))
    assert chamada["argumentos"][3] == etapa.lower()
    assert chamada["argumentos"][5] == perfil
    indice_maquina = chamada["argumentos"].index("--maquina")
    assert chamada["argumentos"][indice_maquina + 1] == maquina
    indice_genes = chamada["argumentos"].index("--genes-por-aula")
    assert str(chamada["argumentos"][indice_genes + 1]) == str(genes or 1)
    assert "--maquina-ociosa" in chamada["argumentos"]
    assert chamada["hashseed"] == "0" and chamada["threads"] == "1"
    assert not chamada["codigo"]
    assert fim["hashseed"] == "antes" and fim["threads"] == "7"
    assert fim["codigo"] == "codigo anterior"
    assert bool(fim["erro"]) == falhar
