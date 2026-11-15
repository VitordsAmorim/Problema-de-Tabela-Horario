# Pilotos de diagnóstico; executar sem outra campanha consumindo a mesma máquina.
[CmdletBinding()]
param(
    [ValidateSet("Conferir", "Executar", "Resumir")]
    [string]$Etapa = "Conferir",
    [ValidateSet("itc", "ufes", "ambos")]
    [string]$Problema = "ambos",
    [ValidateSet("alns", "brkga", "ambos")]
    [string]$Metodo = "ambos",
    [ValidateRange(1, 86400)]
    [int]$TempoTotalS = 60,
    [int[]]$Sementes = @(101),
    [int[]]$LimitesTempoS = @(),
    [int[]]$Parallel = @(1),
    [switch]$Representativas,
    [ValidateSet("vazao", "faixas")]
    [string]$Perfil = "vazao",
    [switch]$MaquinaOciosa,
    [ValidateRange(1, 100000000)]
    [int]$Horizonte = 740,
    [string[]]$Instancias = @(),
    [string]$Plano = "",
    [string]$Python = ""
)
$ErrorActionPreference = "Stop"
$raizPiloto = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
if ($Instancias.Count -gt 0 -and $Problema -eq "ambos") {
    throw "Com -Instancias, selecione apenas um -Problema."
}
if ($Plano -and $Problema -eq "ambos") {
    throw "Com -Plano, selecione apenas um -Problema."
}
if ($Plano) { $Plano = (Resolve-Path -LiteralPath $Plano).Path }
if (!$Python) {
    $Python = Join-Path $raizPiloto ".venv/Scripts/python.exe"
    if (!(Test-Path -LiteralPath $Python)) {
        $gitComumPiloto = & git -C $raizPiloto rev-parse --path-format=absolute --git-common-dir
        if ($LASTEXITCODE -ne 0) { throw "Não foi possível localizar o Git compartilhado." }
        $Python = Join-Path (Split-Path $gitComumPiloto -Parent) ".venv/Scripts/python.exe"
    }
}
if (!(Test-Path -LiteralPath $Python)) {
    throw "Python do projeto não localizado. Informe -Python com o caminho da .venv."
}
$Python = (Resolve-Path -LiteralPath $Python).Path
$envAnteriorPiloto = @{}
foreach ($nomeEnvPiloto in @("PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE",
                            "PYTHONPATH", "TIMETABLE_REPOSITORIO")) {
    $envAnteriorPiloto[$nomeEnvPiloto] = [Environment]::GetEnvironmentVariable($nomeEnvPiloto)
}
Push-Location $raizPiloto
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizPiloto
    $env:TIMETABLE_REPOSITORIO = $raizPiloto
    $problemasPiloto = if ($Problema -eq "ambos") { @("itc", "ufes") } else { @($Problema) }
    Write-Host "Código: $raizPiloto"
    Write-Host "Python: $Python"
    foreach ($itemPiloto in $problemasPiloto) {
        $idPiloto = if ($itemPiloto -eq "itc") { "itc2007_cbctt" } else { "ufes" }
        $argsPiloto = @("-m", "timetable.experiments.comparacao.piloto",
                         $Etapa.ToLowerInvariant(), "--problema", $idPiloto)
        if ($Etapa -eq "Resumir") {
            $saidaPiloto = Join-Path $raizPiloto ".tmp/testes/$itemPiloto/alns/desempenho/atual"
            $argsPiloto += @("--saida", $saidaPiloto)
        } else {
            if ($Metodo -ne "ambos") { $argsPiloto += @("--metodos", $Metodo) }
            $argsPiloto += @("--perfil", $Perfil)
            if ($Plano) { $argsPiloto += @("--plano", $Plano) }
            $argsPiloto += @("--tempo-total-s", "$TempoTotalS", "--sementes")
            $argsPiloto += @($Sementes | ForEach-Object { "$_" })
            if ($Instancias.Count -gt 0) { $argsPiloto += @("--instancias") + $Instancias }
            if ($LimitesTempoS.Count -gt 0) {
                $argsPiloto += @("--limites") + @($LimitesTempoS | ForEach-Object { "$_" })
            } elseif ($Plano -and $PSBoundParameters.ContainsKey("TempoTotalS")) {
                # Uma duração explícita também prevalece sobre o plano de referência.
                $argsPiloto += @("--limites", "$TempoTotalS")
            }
            if (!$Plano -or $PSBoundParameters.ContainsKey("Parallel")) {
                $argsPiloto += @("--parallel") + @($Parallel | ForEach-Object { "$_" })
            }
            if ($Representativas) { $argsPiloto += "--representativas" }
            if ($MaquinaOciosa) { $argsPiloto += "--maquina-ociosa" }
            if ($PSBoundParameters.ContainsKey("Horizonte")) {
                $argsPiloto += @("--horizonte", "$Horizonte")
            }
        }
        if ($Etapa -eq "Executar") {
            Write-Host "Diagnóstico descartável. O slot desempenho/atual será substituído ao concluir."
            $gerenciadorPiloto = @("scripts/manutencao/teste_rapido.py",
                "--categoria", "piloto_temporal", "--problema", $itemPiloto,
                "--algoritmo", "alns", "--finalidade", "desempenho", "--", "python")
            & $Python @gerenciadorPiloto @argsPiloto --saida "{saida}"
        } else {
            & $Python @argsPiloto
        }
        if ($LASTEXITCODE -ne 0) {
            throw "Etapa $Etapa falhou para $itemPiloto. Consulte a mensagem e o slot desempenho/falha."
        }
    }
} finally {
    Pop-Location
    foreach ($nomeEnvPiloto in $envAnteriorPiloto.Keys) {
        [Environment]::SetEnvironmentVariable($nomeEnvPiloto, $envAnteriorPiloto[$nomeEnvPiloto])
    }
}
