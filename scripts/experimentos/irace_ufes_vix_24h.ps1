# Execute na VIX dedicada, usando a mesma revisão até concluir ou retomar.
[CmdletBinding()]
param(
    [ValidateSet("Conferir", "Executar")]
    [string]$Etapa = "Conferir",
    [switch]$MaquinaOciosa,
    [string]$Rscript = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
)
$ErrorActionPreference = "Stop"
$raizIraceVix = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
$pythonIraceVix = Join-Path $raizIraceVix ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $pythonIraceVix)) { throw "Prepare a .venv Python 3.11.9." }
if ($Etapa -eq "Executar" -and !(Test-Path -LiteralPath $Rscript)) {
    throw "R 4.6.1 não localizado; informe -Rscript."
}
$envAnteriorIrace = @{}
foreach ($nomeEnvIrace in @("PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE",
                            "PYTHONPATH", "TIMETABLE_REPOSITORIO")) {
    $envAnteriorIrace[$nomeEnvIrace] = [Environment]::GetEnvironmentVariable($nomeEnvIrace)
}
Push-Location $raizIraceVix
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizIraceVix
    $env:TIMETABLE_REPOSITORIO = $raizIraceVix
    $argsIraceVix = @("-m", "timetable.experiments.irace_vix", $Etapa.ToLowerInvariant(),
                      "--rscript", $Rscript)
    if ($MaquinaOciosa) { $argsIraceVix += "--maquina-ociosa" }
    & $pythonIraceVix @argsIraceVix
    if ($LASTEXITCODE -ne 0) { throw "Fluxo interrompido. Consulte o erro; evidências preservadas." }
} finally {
    Pop-Location
    foreach ($nomeEnvIrace in $envAnteriorIrace.Keys) {
        [Environment]::SetEnvironmentVariable($nomeEnvIrace, $envAnteriorIrace[$nomeEnvIrace])
    }
}
