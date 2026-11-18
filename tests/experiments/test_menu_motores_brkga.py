"""Contrato do terminal na VIX, usando Python falso e sem iniciar campanhas."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.rapido
RAIZ = Path(__file__).resolve().parents[2]

PYTHON_FALSO = r'''
@{args = @($args); hashseed = $env:PYTHONHASHSEED; threads = $env:OMP_NUM_THREADS;
  codigo = $env:TIMETABLE_CODIGO_JSON; checkout = $env:TIMETABLE_CHECKOUT_REVISAO} |
    ConvertTo-Json -Compress | Add-Content -LiteralPath $env:MOTOR_TEST_LOG -Encoding UTF8
$global:LASTEXITCODE = 0
if ($env:MOTOR_TEST_FAIL -and $args -contains $env:MOTOR_TEST_FAIL) {
    $global:LASTEXITCODE = 9
    return
}
if ($args -contains '--etapa') {
    $configTeste = Get-Content config/ufes/piloto_motores_brkga.json -Raw | ConvertFrom-Json
    New-Item -ItemType Directory -Path $configTeste.dir_referencias -Force | Out-Null
    '{}' | Set-Content (Join-Path $configTeste.dir_referencias 'manifesto.json') -Encoding UTF8
}
'''

COMANDO = r'''
$ErrorActionPreference = 'Stop'
$env:PYTHONHASHSEED = 'anterior'
$env:OMP_NUM_THREADS = '7'
$env:TIMETABLE_CODIGO_JSON = 'codigo anterior'
$env:TIMETABLE_CHECKOUT_REVISAO = 'checkout anterior'
function global:Read-Host { return '0' }
$erroTeste = $null
try {
    & $env:MOTOR_TEST_SCRIPT -Etapa $env:MOTOR_TEST_STAGE -Python $env:MOTOR_TEST_PYTHON
} catch { $erroTeste = $_.Exception.Message }
@{erro = $erroTeste; hashseed = $env:PYTHONHASHSEED; threads = $env:OMP_NUM_THREADS;
  codigo = $env:TIMETABLE_CODIGO_JSON; checkout = $env:TIMETABLE_CHECKOUT_REVISAO} |
    ConvertTo-Json -Compress | Set-Content -LiteralPath $env:MOTOR_TEST_RESULT -Encoding UTF8
if ($erroTeste) { exit 1 }
'''


@pytest.fixture(params=("powershell", "pwsh"))
def cenario(tmp_path, request):
    shell = shutil.which(request.param)
    if shell is None:
        pytest.skip(f"{request.param} indisponível")
    for relativo in ("scripts/experimentos/piloto_motores_brkga.ps1",
                     "config/ufes/piloto_motores_brkga.json"):
        destino = tmp_path / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / relativo, destino)
    falso = tmp_path / ".venv/Scripts/python_falso.ps1"
    falso.parent.mkdir(parents=True)
    falso.write_text(PYTHON_FALSO, encoding="utf-8")
    return shell, tmp_path, falso


def rodar(cenario, etapa, *, maquina="VIXNBK235659", falhar=""):
    shell, raiz, falso = cenario
    log, resultado = raiz / "chamadas.jsonl", raiz / "estado.json"
    env = {**os.environ, "COMPUTERNAME": maquina, "MOTOR_TEST_STAGE": etapa,
           "MOTOR_TEST_LOG": str(log), "MOTOR_TEST_RESULT": str(resultado),
           "MOTOR_TEST_SCRIPT": str(raiz / "scripts/experimentos/piloto_motores_brkga.ps1"),
           "MOTOR_TEST_PYTHON": str(falso), "MOTOR_TEST_FAIL": falhar}
    proc = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-Command", COMANDO], cwd=raiz, env=env, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=30)
    chamadas = [json.loads(s.lstrip("\ufeff")) for s in
                log.read_text(encoding="utf-8-sig").splitlines()] if log.exists() else []
    return proc, chamadas, json.loads(resultado.read_text(encoding="utf-8-sig"))


@pytest.mark.parametrize("etapa,alvo", [
    ("Conferir", "--conferir"), ("Compilar", "timetable.solver.brkga.compilar_api"),
    ("Preparar", "--preparar"),
])
def test_preparacao_nao_inicia_campanha(cenario, etapa, alvo):
    proc, chamadas, estado = rodar(cenario, etapa)
    assert proc.returncode == 0, proc.stderr
    assert len(chamadas) == 1 and alvo in chamadas[0]["args"]
    assert "--executar" not in chamadas[0]["args"]
    assert chamadas[0]["hashseed"] == "0" and chamadas[0]["threads"] == "1"
    assert chamadas[0]["codigo"] in (None, "")
    assert chamadas[0]["checkout"] in (None, "")
    assert estado == {"erro": None, "hashseed": "anterior", "threads": "7",
                      "codigo": "codigo anterior", "checkout": "checkout anterior"}


def test_menu_sair_sem_executar_python(cenario):
    proc, chamadas, _ = rodar(cenario, "Menu")
    assert proc.returncode == 0 and chamadas == []


def test_completo_compila_localmente_antes_das_referencias_e_plano(cenario):
    proc, chamadas, _ = rodar(cenario, "Completo")
    assert proc.returncode == 0, proc.stderr
    args = [c["args"] for c in chamadas]
    assert len(args) == 7
    assert "-c" in args[0] and "-c" in args[2]
    assert "timetable.solver.brkga.compilar_api" in args[1]
    assert "--etapa" in args[3] and "iniciais_motores_brkga_vix" in args[3]
    assert {args[3][i + 1] for i, a in enumerate(args[3]) if a == "--instancia"} == {
        f"data/instances/ufes/{nome}.txt"
        for nome in ("ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241")}
    assert "--preparar" in args[4] and "--executar" in args[5] and "--analisar" in args[6]
    assert all("piloto_motores_brkga_vix_180s" in a for a in args[4:])


def test_compilacao_falha_nao_dispara_referencias_ou_matriz(cenario):
    proc, chamadas, estado = rodar(cenario, "Completo",
                                   falhar="timetable.solver.brkga.compilar_api")
    assert proc.returncode == 1 and len(chamadas) == 2
    assert estado["hashseed"] == "anterior" and estado["threads"] == "7"


def test_retomada_nao_recompila_nem_reconstroi(cenario):
    _, raiz, _ = cenario
    pasta = raiz / "outputs/ufes/brkga/campanhas/piloto_motores_brkga_vix_180s"
    pasta.mkdir(parents=True)
    (pasta / "plano.json").write_text("{}", encoding="utf-8")
    proc, chamadas, _ = rodar(cenario, "Completo")
    assert proc.returncode == 0 and len(chamadas) == 2
    assert "--executar" in chamadas[0]["args"] and "--analisar" in chamadas[1]["args"]


def test_executar_recusa_maquina_errada_antes_do_trabalhador(cenario):
    proc, chamadas, estado = rodar(cenario, "Executar", maquina="Brisingr")
    assert proc.returncode == 1 and chamadas == []
    assert "VIXNBK235659" in estado["erro"]
