# Coordenador sequencial. Não instala dependências nem altera o código ao iniciar.
[CmdletBinding()]
param(
    [ValidateSet("Conferir", "Executar", "Status")]
    [string]$Etapa = "Conferir",
    [string]$Rscript = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
)
$ErrorActionPreference = "Stop"
$raizSequencia = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
$pythonSequencia = Join-Path $raizSequencia ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $pythonSequencia)) {
    throw "Prepare a .venv Python 3.11.9; consulte docs/EXECUCAO_WINDOWS.md."
}
$nomesSequencia = @("PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "TIMETABLE_JOB_SEQUENCIA", "PATH")
$anteriorSequencia = @{}
foreach ($nomeSequencia in $nomesSequencia) {
    $anteriorSequencia[$nomeSequencia] = [Environment]::GetEnvironmentVariable($nomeSequencia)
}
Push-Location $raizSequencia
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizSequencia
    $env:TIMETABLE_REPOSITORIO = $raizSequencia
    Remove-Item Env:TIMETABLE_CODIGO_JSON -ErrorAction SilentlyContinue
    Remove-Item Env:TIMETABLE_JOB_SEQUENCIA -ErrorAction SilentlyContinue
    foreach ($nomeSequencia in @("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                  "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")) {
        [Environment]::SetEnvironmentVariable($nomeSequencia, "1")
    }
    if (!(Get-Command "g++" -ErrorAction SilentlyContinue) -and
        (Test-Path -LiteralPath "C:/Strawberry/c/bin/g++.exe")) {
        $env:PATH = "C:\Strawberry\c\bin;" + $env:PATH
    }
    & $pythonSequencia -B -m timetable.experiments.irace_sequencia `
        $Etapa.ToLowerInvariant() --rscript $Rscript
    if ($LASTEXITCODE -ne 0) {
        throw "Sequencia interrompida. Registros preservados; consulte o erro acima e estado.json."
    }
} finally {
    Pop-Location
    foreach ($nomeSequencia in $nomesSequencia) {
        [Environment]::SetEnvironmentVariable($nomeSequencia, $anteriorSequencia[$nomeSequencia])
    }
}
