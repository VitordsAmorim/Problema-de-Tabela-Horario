"""Regressões da integração cmd.exe / PowerShell, sem iniciar campanhas."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = [pytest.mark.integracao, pytest.mark.skipif(sys.platform != "win32", reason="Integração Windows")]


def test_batch_funciona_fora_da_raiz(tmp_path):
    env = dict(os.environ, TT_PYTHON=sys.executable)
    result = subprocess.run(
        [str(ROOT / "tuning/irace/target-runner.bat"),
         "1", "1", "42", "instancia.txt", "--parametro-inexistente", "1"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30,
    )
    # A rejeição deve vir do parser Python, nunca de comandos corrompidos
    # no cmd.exe ou de um caminho errado para target_runner.py.
    assert result.returncode == 1, result.stdout + result.stderr
    assert not result.stdout
    assert "[target_runner] parametro desconhecido: 'parametro_inexistente'" in result.stderr


@pytest.mark.parametrize("shell", ["powershell.exe", "pwsh.exe"])
def test_stderr_completo_e_codigo_de_falha(tmp_path, shell):
    executable = shutil.which(shell)
    if not executable:
        pytest.skip(f"{shell} indisponível")
    fake_r = tmp_path / "Rscript.cmd"
    fake_r.write_bytes(
        b"@echo off\r\necho Error: primeira linha 1>&2\r\n"
        b"echo causa detalhada na segunda linha 1>&2\r\nexit /b 7\r\n"
    )
    # Executa a função real do launcher com um processo nativo que falha.
    # Não executa o corpo do launcher nem depende de R/irace instalado.
    probe = tmp_path / "probe.ps1"
    probe.write_text(
        "$ErrorActionPreference = 'Stop'\n"
        "$ast = [System.Management.Automation.Language.Parser]::ParseFile("
        "$env:TEST_LAUNCHER, [ref]$null, [ref]$null)\n"
        "$fn = $ast.Find({param($node) "
        "$node -is [System.Management.Automation.Language.FunctionDefinitionAst] "
        "-and $node.Name -eq 'Invoke-Irace'}, $true)\n"
        ". ([scriptblock]::Create($fn.Extent.Text))\n"
        "$Rscript = $env:TEST_RSCRIPT\n"
        "Invoke-Irace '--check'\n"
        "exit $script:IraceExitCode\n",
        encoding="utf-8",
    )
    env = dict(
        os.environ, TEST_LAUNCHER=str(ROOT / "tuning/irace/bin/run_irace.ps1"),
        TEST_RSCRIPT=str(fake_r),
    )
    try:
        result = subprocess.run(
            [executable, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(probe)],
            env=env, capture_output=True, text=True, timeout=30,
        )
    except OSError as exc:
        # WinError 1260 = ERROR_ACCESS_DISABLED_BY_POLICY. O `shutil.which` acima
        # confirma que o executavel EXISTE, nao que pode ser EXECUTADO: numa
        # maquina com AppLocker ou SRP os dois divergem e o lancamento e recusado
        # pelo proprio sistema. Medido em 10/09/2026 no segundo computador, onde
        # o powershell.exe 5.1 legado esta bloqueado por politica de grupo e o
        # pwsh 7 funciona. E restricao da maquina, nao defeito do lancador, logo
        # vira skip. Qualquer outro OSError segue falhando, de proposito: este
        # ramo nao pode virar silenciador geral.
        if getattr(exc, "winerror", None) == 1260:
            pytest.skip(f"{shell} bloqueado por politica de grupo (WinError 1260)")
        raise
    assert result.returncode == 7, result.stdout + result.stderr
    assert "primeira linha" in result.stdout
    assert "causa detalhada na segunda linha" in result.stdout
