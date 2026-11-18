# Menu da comparacao UFES; abrir o menu nao inicia construtivos nem BRKGA.
[CmdletBinding()]
param(
    [ValidateSet("Auto", "Local", "VIX")]
    [string]$Maquina = "Auto",
    [ValidateSet("Menu", "Conferir", "Referencias", "Preparar", "Executar", "Analisar", "Completo")]
    [string]$Etapa = "Menu",
    [string]$Nome = "",
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$raizChaves = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../..")).Path
$maquinaChaves = [Environment]::MachineName
if ($env:COMPUTERNAME) { $maquinaChaves = $env:COMPUTERNAME }
if ($Maquina -eq "Auto") {
    switch ($maquinaChaves.ToUpperInvariant()) {
        "BRISINGR" { $Maquina = "Local" }
        "VIXNBK235659" { $Maquina = "VIX" }
        default { throw "Maquina desconhecida: $maquinaChaves. Selecione -Maquina Local ou VIX." }
    }
}
$configChaves = if ($Maquina -eq "Local") {
    "config/ufes/comparacao_chaves_local.json"
} else {
    "config/ufes/comparacao_chaves.json"
}
$protocoloChaves = Get-Content -LiteralPath (Join-Path $raizChaves $configChaves) -Raw |
    ConvertFrom-Json
if (!$Nome) {
    $Nome = if ($Maquina -eq "Local") {
        "chaves_ufes_treino_brisingr"
    } else {
        "chaves_ufes_treino_vix"
    }
}
if ($Nome -notmatch "^[A-Za-z0-9][A-Za-z0-9_.-]*$") {
    throw "Nome de campanha invalido: $Nome"
}
$pastaChaves = Join-Path $raizChaves "outputs/ufes/brkga/campanhas/$Nome"
$planoChaves = Join-Path $pastaChaves "plano.json"
$referenciasChaves = Join-Path $raizChaves $protocoloChaves.dir_referencias
$campanhaReferenciasChaves = Split-Path $referenciasChaves -Parent
$nomeReferenciasChaves = Split-Path $campanhaReferenciasChaves -Leaf
$manifestoChaves = Join-Path $referenciasChaves "manifesto.json"

Write-Host "Comparacao BRKGA: uma e duas chaves por aula"
Write-Host "Perfil: $Maquina | maquina prevista: $($protocoloChaves.maquina)"
Write-Host "Campanha: $Nome"
Write-Host "240 execucoes de 120 s: 8 h nominais, mais preparacao e gravacoes."
Write-Host "Resultados locais e da VIX ficam separados."
if ($Etapa -eq "Menu") {
    Write-Host "1 - Conferir (somente leitura)"
    Write-Host "2 - Gerar referencias de fixacoes"
    Write-Host "3 - Preparar plano (sem busca BRKGA)"
    Write-Host "4 - Executar ou retomar comparacao"
    Write-Host "5 - Analisar registros salvos"
    Write-Host "6 - Fluxo completo: referencias, plano, execucao e analise"
    Write-Host "0 - Sair"
    $opcaoChaves = Read-Host "Selecione a etapa"
    switch ($opcaoChaves) {
        "0" { return }
        "1" { $Etapa = "Conferir" }
        "2" { $Etapa = "Referencias" }
        "3" { $Etapa = "Preparar" }
        "4" { $Etapa = "Executar" }
        "5" { $Etapa = "Analisar" }
        "6" { $Etapa = "Completo" }
        default { throw "Opcao invalida; nenhuma etapa foi executada." }
    }
}
if ($Etapa -in @("Referencias", "Preparar", "Executar", "Completo") -and
        $maquinaChaves -ine $protocoloChaves.maquina) {
    throw "Este perfil exige $($protocoloChaves.maquina); maquina atual: $maquinaChaves."
}
if (!$Python) { $Python = Join-Path $raizChaves ".venv/Scripts/python.exe" }
if (!(Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Python ausente. Prepare a .venv Python 3.11.9 deste checkout conforme o guia."
}
$Python = (Resolve-Path -LiteralPath $Python).Path
$venvChaves = [IO.Path]::GetFullPath((Join-Path $raizChaves ".venv"))
$prefixoVenvChaves = $venvChaves.TrimEnd([IO.Path]::DirectorySeparatorChar) +
    [IO.Path]::DirectorySeparatorChar
if (!$Python.StartsWith($prefixoVenvChaves, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Use o Python da .venv deste checkout; nao reutilize outro ambiente."
}

# Propaga o codigo de falha para impedir que etapas dependentes continuem.
function Invoke-PythonChaves([string[]]$Argumentos) {
    $global:LASTEXITCODE = 0
    & $Python @Argumentos
    if ($LASTEXITCODE -ne 0) {
        throw "Comando Python falhou (codigo $LASTEXITCODE). O fluxo foi interrompido."
    }
}

# Consulta pendencias e, quando exigido, impede executar um perfil ainda incompleto.
function Invoke-ConferenciaChaves([switch]$ExigirPronto) {
    $textoChaves = @(Invoke-PythonChaves @(
        "-B", "scripts/experimentos/comparacao_chaves_brkga.py", "--conferir",
        "--config", $configChaves
    )) -join [Environment]::NewLine
    Write-Host $textoChaves
    $conferenciaChaves = $textoChaves | ConvertFrom-Json
    if ($ExigirPronto -and !$conferenciaChaves.pronto_para_preparar_nesta_maquina) {
        throw "Conferencia pendente. Resolva as pendencias antes de preparar ou executar."
    }
}

# Exige ambiente e revisao commitada antes de gerar evidencia preservada.
function Assert-RevisaoChaves {
    $codigoChaves = "from pathlib import Path; from timetable.experiments.revisoes import " +
        "identificar; from timetable.experiments.lote_ufes import conferir_ambiente; " +
        "conferir_ambiente(); identificar(Path.cwd())"
    Invoke-PythonChaves @("-B", "-c", $codigoChaves)
}

# Confere maquina e hash do perfil para nao misturar campanhas distintas.
function Assert-PlanoChaves {
    if (!(Test-Path -LiteralPath $planoChaves -PathType Leaf)) {
        throw "Plano ausente. Selecione Preparar ou Completo primeiro."
    }
    $existenteChaves = Get-Content -LiteralPath $planoChaves -Raw | ConvertFrom-Json
    if ($existenteChaves.maquina -ine $protocoloChaves.maquina) {
        throw "A campanha existente pertence a outro perfil de maquina. Use outro nome."
    }
    $shaPerfilChaves = [Security.Cryptography.SHA256]::Create()
    try {
        $bytesPerfilChaves = [IO.File]::ReadAllBytes((Join-Path $raizChaves $configChaves))
        $hashPerfilChaves = [BitConverter]::ToString($shaPerfilChaves.ComputeHash($bytesPerfilChaves))
        $hashPerfilChaves = $hashPerfilChaves.Replace("-", "").ToLowerInvariant()
    } finally {
        $shaPerfilChaves.Dispose()
    }
    $hashPlanoChaves = $existenteChaves.entradas_sha256.PSObject.Properties[$configChaves]
    if (!$hashPlanoChaves -or $hashPlanoChaves.Value -ine $hashPerfilChaves) {
        throw "O protocolo congelado difere do perfil selecionado. Use o perfil original."
    }
}

# Prepara fixacoes uma unica vez; uma tentativa incompleta exige conferencia explicita.
function New-ReferenciasChaves {
    Assert-RevisaoChaves
    if (Test-Path -LiteralPath $manifestoChaves -PathType Leaf) {
        Write-Host "Conjunto de referencias ja existe; nenhuma referencia sera sobrescrita."
        return
    }
    if (Test-Path -LiteralPath $campanhaReferenciasChaves) {
        throw "Pasta de referencias existente sem manifesto. Confira a tentativa antes de continuar."
    }
    $argumentosChaves = @(
        "-B", "-m", "timetable.cli", "--etapa", "construir", "--seed", "42",
        "--seed-construcao", "42", "--construtivos",
        "guloso_restricao_mrv_lcv,aleatorio,fo_gulosa_cpp,fo_elite",
        "--preservar", $nomeReferenciasChaves
    )
    foreach ($instanciaChaves in $protocoloChaves.instancias.PSObject.Properties) {
        $argumentosChaves += @("--instancia", $instanciaChaves.Value.arquivo)
    }
    Invoke-PythonChaves $argumentosChaves
    if (!(Test-Path -LiteralPath $manifestoChaves -PathType Leaf)) {
        throw "Construcao terminou sem manifesto citavel. Nenhuma busca BRKGA foi iniciada."
    }
}

# Congela o plano novo somente depois de conferir seus requisitos.
function New-PlanoChaves {
    if (Test-Path -LiteralPath $planoChaves) {
        throw "Plano ja existe. Selecione Executar para retomar ou Analisar para consultar."
    }
    Invoke-ConferenciaChaves -ExigirPronto
    Invoke-PythonChaves @(
        "-B", "scripts/experimentos/comparacao_chaves_brkga.py", "--preparar", $Nome,
        "--config", $configChaves
    )
}

# Executa ou retoma as pendencias, acrescentando o console ao log da campanha.
function Start-ComparacaoChaves {
    Assert-PlanoChaves
    $logChaves = Join-Path $pastaChaves "execucao_console.log"
    Start-Transcript -LiteralPath $logChaves -Append | Out-Null
    try {
        Invoke-PythonChaves @(
            "-B", "scripts/experimentos/comparacao_chaves_brkga.py", "--executar", $Nome
        )
    } finally {
        Stop-Transcript | Out-Null
    }
}

# Analisa os registros existentes sem iniciar novas buscas BRKGA.
function Get-AnaliseChaves {
    Assert-PlanoChaves
    Invoke-PythonChaves @(
        "-B", "scripts/experimentos/comparacao_chaves_brkga.py", "--analisar", $Nome
    )
}

$variaveisChaves = @(
    "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"
)
$ambienteAnteriorChaves = @{}
foreach ($variavelChaves in $variaveisChaves) {
    $ambienteAnteriorChaves[$variavelChaves] = [Environment]::GetEnvironmentVariable($variavelChaves)
}
Push-Location $raizChaves
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizChaves
    $env:TIMETABLE_REPOSITORIO = $raizChaves
    $env:TIMETABLE_CODIGO_JSON = $null
    $env:TIMETABLE_CHECKOUT_REVISAO = $null
    $env:OMP_NUM_THREADS = "1"
    $env:OPENBLAS_NUM_THREADS = "1"
    $env:MKL_NUM_THREADS = "1"
    $env:NUMEXPR_NUM_THREADS = "1"
    switch ($Etapa) {
        "Conferir" { Invoke-ConferenciaChaves }
        "Referencias" { New-ReferenciasChaves; Invoke-ConferenciaChaves }
        "Preparar" { New-PlanoChaves }
        "Executar" { Start-ComparacaoChaves }
        "Analisar" { Get-AnaliseChaves }
        "Completo" {
            if (!(Test-Path -LiteralPath $planoChaves)) {
                New-ReferenciasChaves
                New-PlanoChaves
            }
            Start-ComparacaoChaves
            Get-AnaliseChaves
        }
    }
    Write-Host "Pasta dos resultados: $pastaChaves"
    if ($Etapa -in @("Completo", "Analisar")) {
        Write-Host "Tabelas e dados para graficos: $(Join-Path $pastaChaves 'analise')"
    }
} finally {
    Pop-Location
    foreach ($variavelChaves in $variaveisChaves) {
        [Environment]::SetEnvironmentVariable($variavelChaves, $ambienteAnteriorChaves[$variavelChaves])
    }
}
