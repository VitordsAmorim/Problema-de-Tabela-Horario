param(
    [ValidateSet("6h", "24h", "semana")][string]$Perfil = "24h",
    [ValidateSet("Auto", "Brisingr", "VIX")][string]$Maquina = "Auto",
    [ValidateSet(1, 2)][int]$GenesPorAula = 1,
    [ValidateSet("Conferir", "Compilar", "Calibrar", "Preparar", "Verificar", "Executar",
                 "Completo", "Status", "Selecionar", "Resumir")]
    [string]$Etapa = "Conferir",
    [string]$Rscript = "",
    [switch]$MaquinaOciosa
)
$ErrorActionPreference = "Stop"
$raizBrkgaIrace = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pythonBrkgaIrace = Join-Path $raizBrkgaIrace ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $pythonBrkgaIrace)) {
    throw "Crie a .venv Python 3.11.9 da raiz conforme docs/EXECUCAO_WINDOWS.md."
}
if (!$Rscript) {
    if ($env:TT_RSCRIPT) { $Rscript = $env:TT_RSCRIPT }
    elseif (Get-Command Rscript -ErrorAction SilentlyContinue) {
        $Rscript = (Get-Command Rscript).Source
    } else { $Rscript = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe" }
}
$variaveisBrkgaIrace = @(
    "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"
)
$anterioresBrkgaIrace = @{}
foreach ($nomeBrkgaIrace in $variaveisBrkgaIrace) {
    $anterioresBrkgaIrace[$nomeBrkgaIrace] = [Environment]::GetEnvironmentVariable($nomeBrkgaIrace)
}
Push-Location $raizBrkgaIrace
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizBrkgaIrace
    $env:TIMETABLE_REPOSITORIO = $raizBrkgaIrace
    $env:TIMETABLE_CODIGO_JSON = $null
    $env:TIMETABLE_CHECKOUT_REVISAO = $null
    $env:OMP_NUM_THREADS = "1"
    $env:OPENBLAS_NUM_THREADS = "1"
    $env:MKL_NUM_THREADS = "1"
    $env:NUMEXPR_NUM_THREADS = "1"
    if ($Etapa -eq "Compilar") {
        & $pythonBrkgaIrace -B -m timetable.solver.brkga.compilar_api
    } else {
        $argumentosBrkgaIrace = @(
            "-B", "-m", "timetable.experiments.irace_brkga_api", $Etapa.ToLowerInvariant(),
            "--perfil", $Perfil, "--rscript", $Rscript, "--maquina", $Maquina,
            "--genes-por-aula", $GenesPorAula
        )
        if ($MaquinaOciosa) { $argumentosBrkgaIrace += "--maquina-ociosa" }
        & $pythonBrkgaIrace @argumentosBrkgaIrace
    }
    if ($LASTEXITCODE -ne 0) { throw "Etapa $Etapa falhou ($LASTEXITCODE); fluxo interrompido." }
} finally {
    Pop-Location
    foreach ($nomeBrkgaIrace in $variaveisBrkgaIrace) {
        [Environment]::SetEnvironmentVariable(
            $nomeBrkgaIrace, $anterioresBrkgaIrace[$nomeBrkgaIrace])
    }
}
