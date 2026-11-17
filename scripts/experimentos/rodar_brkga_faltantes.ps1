param(
    [ValidateSet("180s", "10min", "ALG_20262_40s")][string]$Perfil = "180s",
    [ValidateSet("Conferir", "Preparar", "Executar", "Completo", "Status", "Resumir")]
    [string]$Etapa = "Conferir",
    [switch]$MaquinaOciosa
)
$ErrorActionPreference = "Stop"
$raizBrkgaPos = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pythonBrkgaPos = Join-Path $raizBrkgaPos ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $pythonBrkgaPos)) { throw "Prepare a .venv Python 3.11.9 da raiz." }
$variaveisBrkgaPos = @(
    "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"
)
$anterioresBrkgaPos = @{}
foreach ($nomeBrkgaPos in $variaveisBrkgaPos) {
    $anterioresBrkgaPos[$nomeBrkgaPos] = [Environment]::GetEnvironmentVariable($nomeBrkgaPos)
}
Push-Location $raizBrkgaPos
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizBrkgaPos
    $env:TIMETABLE_REPOSITORIO = $raizBrkgaPos
    $env:TIMETABLE_CODIGO_JSON = $null
    $env:TIMETABLE_CHECKOUT_REVISAO = $null
    $env:OMP_NUM_THREADS = "1"
    $env:OPENBLAS_NUM_THREADS = "1"
    $env:MKL_NUM_THREADS = "1"
    $env:NUMEXPR_NUM_THREADS = "1"
    $argumentosBrkgaPos = @("-B", "-m", "timetable.experiments.brkga_pos_irace",
                           $Etapa.ToLowerInvariant(), "--perfil", $Perfil)
    if ($MaquinaOciosa) { $argumentosBrkgaPos += "--maquina-ociosa" }
    & $pythonBrkgaPos @argumentosBrkgaPos
    if ($LASTEXITCODE -ne 0) { throw "Etapa $Etapa falhou; evidências preservadas." }
} finally {
    Pop-Location
    foreach ($nomeBrkgaPos in $variaveisBrkgaPos) {
        [Environment]::SetEnvironmentVariable($nomeBrkgaPos, $anterioresBrkgaPos[$nomeBrkgaPos])
    }
}
