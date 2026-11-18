"""Menu PowerShell com um Python falso; nenhum construtivo ou BRKGA e executado."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.rapido
RAIZ = Path(__file__).resolve().parents[2]

PYTHON_FALSO = r'''
$registroMenuTeste = @{
    argumentos = @($args)
    cwd = (Get-Location).Path
    hashseed = $env:PYTHONHASHSEED
    threads = $env:OMP_NUM_THREADS
    codigo_herdado = $env:TIMETABLE_CODIGO_JSON
    checkout_herdado = $env:TIMETABLE_CHECKOUT_REVISAO
}
$registroMenuTeste | ConvertTo-Json -Compress |
    Add-Content -LiteralPath $env:MENU_TEST_LOG -Encoding UTF8
$global:LASTEXITCODE = 0
if ($env:MENU_TEST_FAIL -and $args -contains $env:MENU_TEST_FAIL) {
    $global:LASTEXITCODE = 9
    return
}
if ($args -contains '--conferir') {
    @{pronto_para_preparar_nesta_maquina = ($env:MENU_TEST_READY -eq '1');
      pendencias = @('conferencia sintetica')} | ConvertTo-Json -Compress
} elseif ($args -contains '--etapa') {
    $nomeMenuTeste = $args[[array]::IndexOf($args, '--preservar') + 1]
    $destinoMenuTeste = Join-Path $env:MENU_TEST_ROOT (
        'outputs/ufes/solucoes_construtivas/campanhas/' + $nomeMenuTeste + '/construtivos')
    New-Item -ItemType Directory -Path $destinoMenuTeste -Force | Out-Null
    '{}' | Set-Content -LiteralPath (Join-Path $destinoMenuTeste 'manifesto.json') -Encoding UTF8
} elseif ($args -contains '--preparar') {
    $nomeMenuTeste = $args[[array]::IndexOf($args, '--preparar') + 1]
    $configMenuTeste = $args[[array]::IndexOf($args, '--config') + 1]
    $perfilMenuTeste = Get-Content -LiteralPath $configMenuTeste -Raw | ConvertFrom-Json
    $destinoMenuTeste = Join-Path $env:MENU_TEST_ROOT ('outputs/ufes/brkga/campanhas/' + $nomeMenuTeste)
    New-Item -ItemType Directory -Path $destinoMenuTeste -Force | Out-Null
    $shaMenuTeste = [Security.Cryptography.SHA256]::Create()
    try {
        $hashMenuTeste = [BitConverter]::ToString($shaMenuTeste.ComputeHash(
            [IO.File]::ReadAllBytes((Join-Path $env:MENU_TEST_ROOT $configMenuTeste))))
        $hashMenuTeste = $hashMenuTeste.Replace('-', '').ToLowerInvariant()
    } finally {
        $shaMenuTeste.Dispose()
    }
    @{maquina = $perfilMenuTeste.maquina; entradas_sha256 = @{$configMenuTeste = $hashMenuTeste}} |
        ConvertTo-Json -Compress -Depth 4 |
        Set-Content -LiteralPath (Join-Path $destinoMenuTeste 'plano.json') -Encoding UTF8
}
'''

COMANDO_MENU = r'''
$ErrorActionPreference = 'Stop'
$env:PYTHONHASHSEED = 'antes'
$env:OMP_NUM_THREADS = '7'
$env:TIMETABLE_CODIGO_JSON = 'codigo anterior'
$env:TIMETABLE_CHECKOUT_REVISAO = 'checkout anterior'
if ($env:MENU_TEST_SELECTION) {
    function global:Read-Host { return $env:MENU_TEST_SELECTION }
}
$falhaMenuTeste = $null
try {
    & $env:MENU_TEST_SCRIPT -Maquina $env:MENU_TEST_PROFILE -Etapa $env:MENU_TEST_STAGE `
        -Python $env:MENU_TEST_PYTHON
} catch {
    $falhaMenuTeste = $_.Exception.Message
}
@{hashseed = $env:PYTHONHASHSEED; threads = $env:OMP_NUM_THREADS;
  codigo = $env:TIMETABLE_CODIGO_JSON; checkout = $env:TIMETABLE_CHECKOUT_REVISAO;
  erro = $falhaMenuTeste} | ConvertTo-Json -Compress |
    Set-Content -LiteralPath $env:MENU_TEST_RESULT -Encoding UTF8
if ($falhaMenuTeste) { Write-Output $falhaMenuTeste; exit 1 }
'''


@pytest.fixture(params=("powershell", "pwsh"))
def cenario_menu(tmp_path, request):
    shell = shutil.which(request.param)
    if shell is None:
        pytest.skip(f"{request.param} indisponivel para contrato do menu")
    script = tmp_path / "scripts/experimentos/comparacao_chaves_brkga.ps1"
    script.parent.mkdir(parents=True)
    shutil.copyfile(RAIZ / script.relative_to(tmp_path), script)
    config = tmp_path / "config/ufes"
    config.mkdir(parents=True)
    for nome in ("comparacao_chaves.json", "comparacao_chaves_local.json"):
        shutil.copyfile(RAIZ / "config/ufes" / nome, config / nome)
    python_falso = tmp_path / ".venv/Scripts/python_falso.ps1"
    python_falso.parent.mkdir(parents=True)
    python_falso.write_text(PYTHON_FALSO, encoding="utf-8")
    return shell, tmp_path, script, python_falso


def _rodar(cenario, etapa, *, maquina="Brisingr", perfil="Auto", opcao="", pronto=True,
           falhar=""):
    shell, raiz, script, python_falso = cenario
    log, resultado = raiz / "chamadas.jsonl", raiz / "resultado.json"
    env = {**os.environ, "COMPUTERNAME": maquina, "MENU_TEST_ROOT": str(raiz),
           "MENU_TEST_SCRIPT": str(script), "MENU_TEST_PYTHON": str(python_falso),
           "MENU_TEST_LOG": str(log), "MENU_TEST_RESULT": str(resultado),
           "MENU_TEST_PROFILE": perfil, "MENU_TEST_STAGE": etapa,
           "MENU_TEST_SELECTION": opcao, "MENU_TEST_READY": "1" if pronto else "0",
           "MENU_TEST_FAIL": falhar}
    proc = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-Command", COMANDO_MENU], env=env, cwd=raiz, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=30,
    )
    chamadas = [json.loads(linha.lstrip("\ufeff"))
                for linha in log.read_text(encoding="utf-8-sig").splitlines()] if log.exists() else []
    estado = json.loads(resultado.read_text(encoding="utf-8-sig"))
    return proc, chamadas, estado


def _plano_existente(raiz: Path, maquina: str = "Brisingr", adulterar: bool = False) -> None:
    pasta = raiz / "outputs/ufes/brkga/campanhas/chaves_ufes_treino_brisingr_180s"
    pasta.mkdir(parents=True)
    config = "config/ufes/comparacao_chaves_local.json"
    digest = hashlib.sha256((raiz / config).read_bytes()).hexdigest()
    (pasta / "plano.json").write_text(json.dumps({
        "maquina": maquina, "entradas_sha256": {config: "0" * 64 if adulterar else digest},
    }), encoding="utf-8")


def test_menu_sair_nao_invoca_python(cenario_menu):
    proc, chamadas, estado = _rodar(cenario_menu, "Menu", opcao="0")
    assert proc.returncode == 0, proc.stderr
    assert chamadas == []
    assert estado["hashseed"] == "antes" and estado["codigo"] == "codigo anterior"


def test_conferir_usa_perfil_local_sem_busca_e_restaura_ambiente(cenario_menu):
    proc, chamadas, estado = _rodar(cenario_menu, "Conferir", pronto=False)
    assert proc.returncode == 0, proc.stderr
    assert len(chamadas) == 1
    assert chamadas[0]["argumentos"] == [
        "-B", "scripts/experimentos/comparacao_chaves_brkga.py", "--conferir", "--config",
        "config/ufes/comparacao_chaves_local.json",
    ]
    assert chamadas[0]["hashseed"] == "0" and chamadas[0]["threads"] == "1"
    assert chamadas[0]["codigo_herdado"] in (None, "")
    assert chamadas[0]["checkout_herdado"] in (None, "")
    assert estado == {"hashseed": "antes", "threads": "7", "codigo": "codigo anterior",
                      "checkout": "checkout anterior", "erro": None}


def test_completo_encadeia_so_treino_e_nome_do_perfil(cenario_menu):
    proc, chamadas, _ = _rodar(cenario_menu, "Completo")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    argumentos = [c["argumentos"] for c in chamadas]
    assert len(argumentos) == 6
    assert "-c" in argumentos[0]
    construcao = argumentos[1]
    assert construcao[construcao.index("--preservar") + 1] == "iniciais_chaves_ufes_local"
    instancias = [construcao[i + 1] for i, a in enumerate(construcao) if a == "--instancia"]
    assert set(instancias) == {f"data/instances/ufes/{n}.txt" for n in (
        "ALG_20232", "ALG_20241", "VIX_20232", "VIX_20241")}
    assert "--conferir" in argumentos[2]
    assert "--preparar" in argumentos[3]
    assert "--executar" in argumentos[4]
    assert "--analisar" in argumentos[5]
    assert all("chaves_ufes_treino_brisingr_180s" in a for a in argumentos[3:])


def test_preparar_para_quando_preflight_tem_pendencias(cenario_menu):
    proc, chamadas, estado = _rodar(cenario_menu, "Preparar", pronto=False)
    assert proc.returncode == 1
    assert len(chamadas) == 1 and "--conferir" in chamadas[0]["argumentos"]
    assert "Conferencia pendente" in estado["erro"]


def test_revisao_suja_impede_construcao_e_fluxo_completo(cenario_menu):
    proc, chamadas, estado = _rodar(cenario_menu, "Completo", falhar="-c")
    assert proc.returncode == 1
    assert len(chamadas) == 1 and "-c" in chamadas[0]["argumentos"]
    assert "codigo 9" in estado["erro"]
    assert estado["hashseed"] == "antes"


def test_retomada_pula_construcao_e_preflight_das_proprias_sementes(cenario_menu):
    _, raiz, _, _ = cenario_menu
    _plano_existente(raiz)
    proc, chamadas, _ = _rodar(cenario_menu, "Completo", pronto=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert len(chamadas) == 2
    assert "--executar" in chamadas[0]["argumentos"]
    assert "--analisar" in chamadas[1]["argumentos"]


def test_execucao_em_maquina_diferente_e_recusada_antes_do_python(cenario_menu):
    proc, chamadas, estado = _rodar(cenario_menu, "Completo", perfil="VIX")
    assert proc.returncode == 1 and chamadas == []
    assert "maquina atual" in estado["erro"]


def test_vix_tem_perfil_e_nome_proprios(cenario_menu):
    proc, chamadas, _ = _rodar(cenario_menu, "Completo", maquina="VIXNBK235659")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    argumentos = [c["argumentos"] for c in chamadas]
    assert "iniciais_chaves_ufes_atual" in argumentos[1]
    assert "config/ufes/comparacao_chaves.json" in argumentos[2]
    assert all("chaves_ufes_treino_vix_180s" in a for a in argumentos[3:])


def test_plano_de_outro_perfil_nao_e_executado(cenario_menu):
    _, raiz, _, _ = cenario_menu
    _plano_existente(raiz, maquina="VIXNBK235659")
    proc, chamadas, estado = _rodar(cenario_menu, "Executar")
    assert proc.returncode == 1 and chamadas == []
    assert "outro perfil" in estado["erro"]


def test_plano_da_mesma_maquina_com_outro_protocolo_e_recusado(cenario_menu):
    _, raiz, _, _ = cenario_menu
    _plano_existente(raiz, adulterar=True)
    proc, chamadas, estado = _rodar(cenario_menu, "Executar")
    assert proc.returncode == 1 and chamadas == []
    assert "protocolo congelado difere" in estado["erro"]
