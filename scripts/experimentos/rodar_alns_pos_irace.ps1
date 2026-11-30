param(
    [ValidateSet("20sementes", "5h", "r02-brisingr")][string]$Perfil = "20sementes",
    [ValidateSet("Conferir", "Preparar", "Executar", "Completo", "Status", "Resumir")]
    [string]$Etapa = "Conferir",
    [switch]$MaquinaOciosa
)
$ErrorActionPreference = "Stop"
$raizAlnsPos = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pythonAlnsPos = Join-Path $raizAlnsPos ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $pythonAlnsPos)) { throw "Prepare a .venv Python 3.11.9 da raiz." }
$variaveisAlnsPos = @(
    "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"
)
$anterioresAlnsPos = @{}
foreach ($nomeAlnsPos in $variaveisAlnsPos) {
    $anterioresAlnsPos[$nomeAlnsPos] = [Environment]::GetEnvironmentVariable($nomeAlnsPos)
}
Push-Location $raizAlnsPos
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizAlnsPos
    $env:TIMETABLE_REPOSITORIO = $raizAlnsPos
    $env:TIMETABLE_CODIGO_JSON = $null
    $env:TIMETABLE_CHECKOUT_REVISAO = $null
    $env:OMP_NUM_THREADS = "1"
    $env:OPENBLAS_NUM_THREADS = "1"
    $env:MKL_NUM_THREADS = "1"
    $env:NUMEXPR_NUM_THREADS = "1"
    $argumentosAlnsPos = @("-B", "-m", "timetable.experiments.alns_pos_irace",
                           $Etapa.ToLowerInvariant(), "--perfil", $Perfil)
    if ($MaquinaOciosa) { $argumentosAlnsPos += "--maquina-ociosa" }
    & $pythonAlnsPos @argumentosAlnsPos
    if ($LASTEXITCODE -ne 0) { throw "Etapa $Etapa falhou; evidências preservadas." }
} finally {
    Pop-Location
    foreach ($nomeAlnsPos in $variaveisAlnsPos) {
        [Environment]::SetEnvironmentVariable($nomeAlnsPos, $anterioresAlnsPos[$nomeAlnsPos])
    }
}
