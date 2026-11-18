# Menu isolado; abri-lo nao inicia uma coleta.
[CmdletBinding()]
param(
    [ValidateSet("Menu", "Compilar", "Conferir", "Referencias", "Preparar", "Executar",
                 "Analisar", "Completo")]
    [string]$Etapa = "Menu",
    [string]$Nome = "piloto_motores_brkga_vix",
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$raizMotores = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../..")).Path
$pythonMotores = if ($Python) { $Python } else {
    Join-Path $raizMotores ".venv/Scripts/python.exe"
}
$configMotores = "config/ufes/piloto_motores_brkga.json"
$perfilMotores = Get-Content -LiteralPath (Join-Path $raizMotores $configMotores) -Raw |
    ConvertFrom-Json
if ($Nome -notmatch "^[A-Za-z0-9][A-Za-z0-9_.-]*$") { throw "Nome invalido: $Nome" }
if (!(Test-Path -LiteralPath $pythonMotores -PathType Leaf)) {
    throw "Prepare a .venv Python 3.11.9 deste checkout antes de usar o piloto."
}
$pythonMotores = (Resolve-Path -LiteralPath $pythonMotores).Path
$prefixoVenvMotores = [IO.Path]::GetFullPath((Join-Path $raizMotores ".venv")).TrimEnd(
    [IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
if (!$pythonMotores.StartsWith($prefixoVenvMotores, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Use o Python da .venv deste checkout; nao reutilize outro ambiente."
}
$planoMotores = Join-Path $raizMotores "outputs/ufes/brkga/campanhas/$Nome/plano.json"
$refsMotores = Join-Path $raizMotores $perfilMotores.dir_referencias
$campanhaRefsMotores = Split-Path $refsMotores -Parent

Write-Host "Piloto: Python x API C++ | 2 genes por aula | $($perfilMotores.maquina)"
Write-Host "4 instancias x 10 sementes x 2 motores, 120 s cada: 2 h 40 min nominais."
Write-Host "Execute depois da campanha atual, sem outras buscas intensivas na maquina."
if ($Etapa -eq "Menu") {
    Write-Host "1 Conferir | 2 Compilar API | 3 Referencias | 4 Preparar plano"
    Write-Host "5 Executar/retomar | 6 Analisar | 7 Completo (inicia buscas) | 0 Sair"
    switch (Read-Host "Etapa") {
        "0" { return }
        "1" { $Etapa = "Conferir" }
        "2" { $Etapa = "Compilar" }
        "3" { $Etapa = "Referencias" }
        "4" { $Etapa = "Preparar" }
        "5" { $Etapa = "Executar" }
        "6" { $Etapa = "Analisar" }
        "7" { $Etapa = "Completo" }
        default { throw "Opcao invalida; nenhuma etapa executada." }
    }
}
if ($Etapa -in @("Referencias", "Preparar", "Executar", "Completo")) {
    $maquinaMotores = [Environment]::MachineName
    if ($env:COMPUTERNAME) { $maquinaMotores = $env:COMPUTERNAME }
    if ($maquinaMotores -ine $perfilMotores.maquina) {
        throw "Este piloto exige $($perfilMotores.maquina); maquina atual: $maquinaMotores."
    }
}

# Interrompe o fluxo se o comando Python falhar.
function Invoke-PythonMotores([string[]]$Argumentos) {
    & $pythonMotores @Argumentos
    if ($LASTEXITCODE -ne 0) { throw "Python falhou ($LASTEXITCODE); fluxo interrompido." }
}

# Encaminha a etapa ao executor, usando o perfil de motores selecionado.
function Invoke-ExecutorMotores([string]$Modo) {
    $argumentosMotores = @("-B", "scripts/experimentos/piloto_motores_brkga.py", $Modo)
    if ($Modo -ne "--conferir") { $argumentosMotores += $Nome }
    Invoke-PythonMotores ($argumentosMotores + @("--config", $configMotores))
}

# Exige perfil, ambiente e revisao Git compativeis antes de preservar resultados.
function Assert-AmbienteMotores {
    $codigoMotores = "import json; from pathlib import Path; " +
        "from timetable.experiments.motores_brkga import ambiente_execucao, validar_config; " +
        "from timetable.experiments.revisoes import identificar; " +
        "c=json.loads(Path('config/ufes/piloto_motores_brkga.json').read_bytes()); " +
        "validar_config(c, Path.cwd()); ambiente_execucao(c); identificar(Path.cwd())"
    Invoke-PythonMotores @("-B", "-c", $codigoMotores)
}

# Prepara referencias de fixacoes sem substituir um conjunto ja existente.
function New-ReferenciasMotores {
    Assert-AmbienteMotores
    if (Test-Path -LiteralPath (Join-Path $refsMotores "manifesto.json")) { return }
    if (Test-Path -LiteralPath $campanhaRefsMotores) {
        throw "Referencias existem sem manifesto: conferir a tentativa, sem sobrescrever."
    }
    $argumentosMotores = @(
        "-B", "-m", "timetable.cli", "--etapa", "construir", "--seed", "42",
        "--seed-construcao", "42", "--construtivos",
        "guloso_restricao_mrv_lcv,aleatorio,fo_gulosa_cpp,fo_elite",
        "--preservar", (Split-Path $campanhaRefsMotores -Leaf)
    )
    foreach ($instanciaMotor in $perfilMotores.instancias.PSObject.Properties) {
        $argumentosMotores += @("--instancia", $instanciaMotor.Value.arquivo)
    }
    Invoke-PythonMotores $argumentosMotores
    if (!(Test-Path -LiteralPath (Join-Path $refsMotores "manifesto.json"))) {
        throw "Construcao sem manifesto; nenhuma busca BRKGA iniciada."
    }
}

$variaveisMotores = @(
    "PYTHONHASHSEED", "PYTHONUTF8", "PYTHONDONTWRITEBYTECODE", "PYTHONPATH",
    "TIMETABLE_REPOSITORIO", "TIMETABLE_CODIGO_JSON", "TIMETABLE_CHECKOUT_REVISAO",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"
)
$anteriorMotores = @{}
foreach ($vMotor in $variaveisMotores) {
    $anteriorMotores[$vMotor] = [Environment]::GetEnvironmentVariable($vMotor)
}
Push-Location $raizMotores
try {
    $env:PYTHONHASHSEED = "0"
    $env:PYTHONUTF8 = "1"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONPATH = $raizMotores
    $env:TIMETABLE_REPOSITORIO = $raizMotores
    $env:TIMETABLE_CODIGO_JSON = $null
    $env:TIMETABLE_CHECKOUT_REVISAO = $null
    $env:OMP_NUM_THREADS = "1"
    $env:OPENBLAS_NUM_THREADS = "1"
    $env:MKL_NUM_THREADS = "1"
    $env:NUMEXPR_NUM_THREADS = "1"
    switch ($Etapa) {
        "Conferir" { Invoke-ExecutorMotores "--conferir" }
        "Compilar" {
            Invoke-PythonMotores @("-B", "-m", "timetable.solver.brkga.compilar_api")
        }
        "Referencias" { New-ReferenciasMotores }
        "Preparar" { Invoke-ExecutorMotores "--preparar" }
        "Executar" { Invoke-ExecutorMotores "--executar" }
        "Analisar" { Invoke-ExecutorMotores "--analisar" }
        "Completo" {
            if (!(Test-Path -LiteralPath $planoMotores)) {
                Assert-AmbienteMotores
                if (!(Test-Path -LiteralPath ".tmp/brkga_api/compilacao.json")) {
                    Invoke-PythonMotores @("-B", "-m", "timetable.solver.brkga.compilar_api")
                }
                New-ReferenciasMotores
                Invoke-ExecutorMotores "--preparar"
            }
            Invoke-ExecutorMotores "--executar"
            Invoke-ExecutorMotores "--analisar"
        }
    }
} finally {
    Pop-Location
    foreach ($vMotor in $variaveisMotores) {
        [Environment]::SetEnvironmentVariable($vMotor, $anteriorMotores[$vMotor])
    }
}
