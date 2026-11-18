# Conferir nao compila, nao prepara plano e nao inicia buscas.
[CmdletBinding()]
param(
    [ValidateSet("Auto", "Brisingr", "VIX")][string]$Maquina = "Auto",
    [ValidateSet("Conferir", "Compilar", "Preparar", "Executar", "Analisar")]
    [string]$Etapa = "Conferir"
)
$ErrorActionPreference = "Stop"
$raizChavesApi = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../..")).Path
$pythonChavesApi = Join-Path $raizChavesApi ".venv/Scripts/python.exe"
if (!(Test-Path -LiteralPath $pythonChavesApi -PathType Leaf)) {
    throw "Prepare a .venv Python 3.11.9 deste checkout conforme docs/EXECUCAO_WINDOWS.md."
}
if ($Maquina -eq "Auto") {
    switch ([Environment]::MachineName.ToUpperInvariant()) {
        "BRISINGR" { $Maquina = "Brisingr" }
        "VIXNBK235659" { $Maquina = "VIX" }
        default { throw "Maquina desconhecida. Use -Maquina Brisingr ou VIX." }
    }
}
$perfilChavesApi = $Maquina.ToLowerInvariant()
$configChavesApi = "config/ufes/comparacao_chaves_api_$perfilChavesApi.json"
$nomeChavesApi = "chaves_api_cfg3_180s_$perfilChavesApi"
$planoChavesApi = Join-Path $raizChavesApi "outputs/ufes/brkga/campanhas/$nomeChavesApi/plano.json"
$variaveisChavesApi = @(
    "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"
)
$anterioresChavesApi = @{}
foreach ($varChavesApi in $variaveisChavesApi) {
    $anterioresChavesApi[$varChavesApi] = [Environment]::GetEnvironmentVariable($varChavesApi)
}
function Invoke-ChavesApi([string[]]$Argumentos) {
    & $pythonChavesApi -B @Argumentos
    if ($LASTEXITCODE -ne 0) { throw "Etapa falhou ($LASTEXITCODE); fluxo interrompido." }
}
function Assert-PlanoChavesApi {
    $salvoChavesApi = Get-Content -LiteralPath $planoChavesApi -Raw | ConvertFrom-Json
    $hashChavesApi = (Get-FileHash -LiteralPath (Join-Path $raizChavesApi $configChavesApi)).Hash
    $previstoChavesApi = $salvoChavesApi.entradas_sha256.PSObject.Properties[$configChavesApi]
    if (!$previstoChavesApi -or $previstoChavesApi.Value -ine $hashChavesApi -or
            $salvoChavesApi.motor_brkga -ne "api_cpp") {
        throw "Plano existente difere deste perfil API. Nao retomar com outra configuracao."
    }
}
Push-Location $raizChavesApi
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizChavesApi
    $env:TIMETABLE_REPOSITORIO = $raizChavesApi
    $env:TIMETABLE_CODIGO_JSON = $null
    $env:TIMETABLE_CHECKOUT_REVISAO = $null
    $env:OMP_NUM_THREADS = "1"
    $env:OPENBLAS_NUM_THREADS = "1"
    $env:MKL_NUM_THREADS = "1"
    $env:NUMEXPR_NUM_THREADS = "1"
    $moduloChavesApi = @("-m", "timetable.experiments.chaves_brkga")
    switch ($Etapa) {
        "Compilar" { Invoke-ChavesApi @("-m", "timetable.solver.brkga.compilar_api") }
        "Conferir" {
            Invoke-ChavesApi ($moduloChavesApi + @("--conferir", "--config", $configChavesApi))
        }
        "Preparar" {
            Invoke-ChavesApi ($moduloChavesApi + @(
                "--preparar", $nomeChavesApi, "--config", $configChavesApi))
        }
        "Executar" {
            if (!(Test-Path -LiteralPath $planoChavesApi)) {
                Invoke-ChavesApi ($moduloChavesApi + @(
                    "--preparar", $nomeChavesApi, "--config", $configChavesApi))
            }
            Assert-PlanoChavesApi
            Invoke-ChavesApi ($moduloChavesApi + @("--executar", $nomeChavesApi))
        }
        "Analisar" {
            Assert-PlanoChavesApi
            Invoke-ChavesApi ($moduloChavesApi + @("--analisar", $nomeChavesApi))
        }
    }
} finally {
    Pop-Location
    foreach ($varChavesApi in $variaveisChavesApi) {
        [Environment]::SetEnvironmentVariable($varChavesApi, $anterioresChavesApi[$varChavesApi])
    }
}
