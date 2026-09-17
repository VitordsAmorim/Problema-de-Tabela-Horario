# Preparacao de ambiente e iniciais; nao inicia campanha nem altera o solver.
[CmdletBinding()]
param(
    [string] $PythonExe = "",
    [string] $RscriptExe = "",
    [switch] $SomenteVerificar,
    [string] $OrigemIniciais = ""
)
$ErrorActionPreference = "Stop"
$raizProjeto = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $raizProjeto
if ($SomenteVerificar -and $OrigemIniciais) {
    throw 'SomenteVerificar nao copia arquivos. Use OrigemIniciais sem esse switch.'
}

function Invoke-Checked([string] $Exe, [string[]] $Argumentos) {
    & $Exe @Argumentos
    if ($LASTEXITCODE -ne 0) { throw "Falha: $Exe (codigo $LASTEXITCODE)." }
}

# Uma venv existente tem prioridade e nunca e substituida silenciosamente.
$venvPython = Join-Path $raizProjeto ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    $PythonExe = $venvPython
} elseif (-not $PythonExe) {
    $candidatos = @(
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
    )
    $PythonExe = $candidatos | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $PythonExe) {
    throw "Instale Python 3.11.9 e informe -PythonExe com o caminho de python.exe."
}
Invoke-Checked $PythonExe @("-c", "import sys; assert sys.version_info[:3] == (3,11,9), sys.version; print(sys.version)")

if (-not $RscriptExe) {
    $RscriptExe = Join-Path $env:ProgramFiles "R\R-4.6.1\bin\Rscript.exe"
}
if (-not (Test-Path $RscriptExe)) {
    throw "Instale R 4.6.1 ou informe -RscriptExe com o caminho de Rscript.exe."
}
Invoke-Checked $RscriptExe @("-e", "stopifnot(as.character(getRversion()) == '4.6.1'); cat('R ', as.character(getRversion()), '\n')")

# Instalacao opcional do binario exato, apenas se ainda nao houver irace.
# Nunca aceitar a versao mais recente como substituta da versao experimental.

$env:TT_PREPARAR_VERIFICAR = if ($SomenteVerificar) { "1" } else { "0" }
try { Invoke-Checked $RscriptExe @((Join-Path $PSScriptRoot "preparar_irace.R")) }
finally { Remove-Item Env:\TT_PREPARAR_VERIFICAR -ErrorAction SilentlyContinue }

if (-not (Test-Path $venvPython)) {
    if ($SomenteVerificar) { throw "A .venv ainda nao existe." }
    Invoke-Checked $PythonExe @("-m", "venv", ".venv")
}
if (-not $SomenteVerificar) {
    Invoke-Checked $venvPython @("-m", "pip", "install", "-r", "requirements-lock.txt")
    Invoke-Checked $venvPython @("-m", "pip", "install", "--no-deps", "-e", ".")
}
Invoke-Checked $venvPython @("-m", "pip", "check")
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = $venvPython
$env:TT_RSCRIPT = (Resolve-Path $RscriptExe).Path

# Conferir tambem as versoes de todas as dependencias do lock.

$argsIniciais = @((Join-Path $PSScriptRoot "verificar_iniciais_preparacao.py"), [string][bool]$SomenteVerificar)
if ($OrigemIniciais) { $argsIniciais += @("--origem-iniciais", $OrigemIniciais) }
Invoke-Checked $venvPython $argsIniciais
if (-not $SomenteVerificar) {
    Invoke-Checked $venvPython @("-m", "pytest", "-q")
}
Invoke-Checked "git" @("rev-parse", "HEAD")
Write-Host "Ambiente e iniciais validados. Nenhuma campanha irace foi iniciada."
