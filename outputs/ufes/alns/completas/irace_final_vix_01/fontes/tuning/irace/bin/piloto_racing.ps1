# =============================================================================
# tuning/irace/bin/piloto_racing.ps1
#
# PILOTO DE CALIBRACAO DO RACING. Responde, em minutos, duas perguntas que hoje
# custariam horas de campanha:
#
#   (a) Quantas configuracoes o irace DERIVA por iteracao para cada valor de
#       `mu`, no orcamento real de 1200 experimentos?
#   (b) Quantos blocos (pares instancia x semente) e quanta razao sinal/ruido o
#       racing precisa para efetivamente ELIMINAR configuracoes?
#
# MOTIVO. A campanha de 01/09 (log em outputs/campanhas/irace/alns_proposto/
# 20260901_114053) fez 2 eventos de eliminacao em ~36 testes de Friedman, com
# Kendall W caindo de 0,65 para 0,21 dentro de uma iteracao. O racing nao esta
# correndo: gasta o orcamento reavaliando configuracoes que nunca caem. Antes de
# gastar mais 17 h, vale saber se o problema e a FORMA do teste (poucas blocos,
# configuracoes demais) ou a FALTA DE SINAL do solver.
#
# COMO ELE SEPARA AS DUAS COISAS. Usa um target-runner SINTETICO
# (bin/piloto/runner_sintetico.py) em que efeito dos parametros e ruido entre
# execucoes sao BOTOES. O item (a) nao depende do custo devolvido, entao sai
# exato. O item (b) sai como limiar: descobre-se de quanta razao sinal/ruido o
# racing precisa, e depois mede-se se o solver real alcanca.
#
# O QUE ELE NAO RESPONDE. Nada sobre a qualidade do ALNS: o solver nao roda.
# A medicao do sinal real do solver e um passo separado.
#
# USO
#   .\tuning\irace\bin\piloto_racing.ps1                    # varredura padrao
#   .\tuning\irace\bin\piloto_racing.ps1 -Mu 5,15 -Blocos 12,20
#   .\tuning\irace\bin\piloto_racing.ps1 -MaxExperiments 750   # mais rapido
#
# PISO DE ORCAMENTO: o irace recusa `maxExperiments` abaixo de um minimo que
# depende de `mu` e `firstTest`. Medido em 03/09: com mu = 20 e firstTest = 10 o
# minimo e 750, e a mensagem e explicita ("Insufficient budget: ... at least").
#
# Depois:
#   python tuning\irace\bin\resumir_piloto.py <pasta do piloto>
# =============================================================================
[CmdletBinding()]
param(
    # PRIMEIRA PASSADA (02/09) JA RESOLVEU `mu`: N_1 = floor(B_1/(mu+1)), com
    # B_1 = maxExperiments/nbIterations. Confirmado em 4 pontos:
    #   mu= 5 -> 40 configuracoes    mu=15 -> 15
    #   mu=10 -> 21                  mu=20 -> 11
    # Por isso o default aqui e um valor so. Para refazer a varredura:
    #   -Mu 5,10,15,20
    [int[]]    $Mu = @(5),
    [int[]]    $Blocos = @(12, 20),
    # DESVIO-PADRAO do sinal dos parametros, como fracao da FO. Depois da
    # padronizacao de 03/09, `Efeito` e `Ruido` sao comparaveis e a razao
    # Efeito/Ruido E a razao sinal/ruido. O default de 0,10 e a ordem de
    # grandeza medida em VIX_20232 em 02/09 (FO 11, 13 e 14 entre configuracoes
    # contrastantes, sobre base ~12).
    [double]   $Efeito = 0.10,
    # RUIDO DE INTERACAO configuracao x bloco. E o eixo desta segunda passada:
    # e o unico ruido que muda POSTO dentro do bloco, portanto o unico que o
    # Friedman enxerga. Ver a correcao de 03/09 em piloto/runner_sintetico.py.
    # Varredura em razao sinal/ruido: com Efeito = 0,10, estes valores dao
    # SNR = 4, 2, 1, 0,5 e 0,25.
    [double[]] $Ruido = @(0.025, 0.05, 0.10, 0.20, 0.40),
    # EFEITO DE BLOCO ("esta linha e mais dificil"). O Friedman o remove ao
    # ranquear dentro do bloco, entao nao precisa variar; fica fixo e realista.
    [double]   $Bloco = 0.10,
    [int]      $MaxExperiments = 1200,
    [int]      $Parallel = 4,
    # firstTest FIXADO AQUI, e nao herdado do scenario.txt (correcao de
    # 2026-09-03). O cenario base passou a declarar firstTest = 10, e herda-lo
    # QUEBRARIA o braco mu = 5 deste piloto: com 40 configuracoes e orcamento de
    # iteracao de 240, um primeiro teste em 10 instancias exigiria 400
    # avaliacoes, e o irace recusa por orcamento insuficiente. As passadas 1 a 4
    # rodaram com firstTest = 5; manter o valor aqui preserva a comparabilidade
    # com aqueles resultados.
    [int]      $FirstTest = 5,
    [string]   $Cenario = "alns_proposto",
    [string]   $Saida = "",
    [string]   $Preservar = ""
)

$ErrorActionPreference = "Stop"
$Aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$Raiz = (Resolve-Path (Join-Path $Aqui "..\..\..")).Path
Set-Location $Raiz

if ($Saida -and $Preservar) { throw 'Escolha -Saida ou -Preservar.' }
if (-not $Saida -and -not $Preservar) {
    $json = ($PSBoundParameters | ConvertTo-Json -Compress).Replace("'", "''")
    $script = $MyInvocation.MyCommand.Path.Replace("'", "''")
    $comando = '$p=ConvertFrom-Json ''' + $json + '''; $h=@{}; ' +
        '$p.PSObject.Properties | ForEach-Object { $h[$_.Name]=$_.Value }; ' +
        '$h["Saida"]="{saida}/racing"; & ''' + $script + ''' @h'
    $python = Join-Path $Raiz '.venv/Scripts/python.exe'
    $shell = (Get-Process -Id $PID).Path
    & $python scripts/teste_rapido.py --categoria racing -- $shell -NoProfile `
        -ExecutionPolicy Bypass -Command $comando
    exit $LASTEXITCODE
}

# Mesma resolucao do run_irace.ps1: o instalador do R no Windows nao mexe no PATH.
function Resolve-Rscript {
    if ($env:TT_RSCRIPT) {
        if (Test-Path $env:TT_RSCRIPT) { return (Resolve-Path $env:TT_RSCRIPT).Path }
        Write-Error "TT_RSCRIPT aponta para caminho inexistente: $($env:TT_RSCRIPT)"
    }
    $noPath = Get-Command Rscript -ErrorAction SilentlyContinue
    if ($noPath) { return $noPath.Source }
    $cands = @("$env:ProgramFiles\R", "${env:ProgramFiles(x86)}\R", "$env:LOCALAPPDATA\Programs\R") |
        Where-Object { Test-Path $_ } |
        ForEach-Object { Get-ChildItem $_ -Directory -Filter "R-*" -ErrorAction SilentlyContinue } |
        ForEach-Object { Join-Path $_.FullName "bin\Rscript.exe" } |
        Where-Object { Test-Path $_ }
    $esc = $cands | Sort-Object {
        if ($_ -match 'R-(\d+)\.(\d+)\.(\d+)') { [version]"$($Matches[1]).$($Matches[2]).$($Matches[3])" }
        else { [version]"0.0.0" }
    } -Descending | Select-Object -First 1
    if ($esc) { return $esc }
    Write-Error "Rscript nao encontrado. Defina `$env:TT_RSCRIPT."
}
$Rscript = Resolve-Rscript
Write-Host ">> Rscript: $Rscript"

$carimbo = Get-Date -Format "yyyyMMdd_HHmmss"
if ($Preservar) {
    if ($Preservar -notmatch '^[A-Za-z0-9][A-Za-z0-9_.-]*$') { throw 'Nome inválido.' }
    $Base = "outputs/pilotos/$Preservar"
} else { $Base = $Saida }
if (Test-Path -LiteralPath $Base) { throw "Destino já existe: $Base" }
New-Item -ItemType Directory -Path $Base | Out-Null
$Base = $Base -replace '\\', '/'
@{ tipo = 'piloto_sintetico'; mede_qualidade_alns = $false;
   parametros = $PSBoundParameters; data = (Get-Date -Format o) } |
    ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 (Join-Path $Base 'finalidade.json')

$CenarioBase = "tuning/irace/scenarios/$Cenario/scenario.txt"
$Runner = "tuning/irace/bin/piloto/runner_sintetico.bat"
foreach ($f in @($CenarioBase, $Runner)) {
    if (-not (Test-Path $f)) { Write-Error "arquivo inexistente: $f" }
}
# O conteudo do scenario base e copiado e recebe overrides ao final: o arquivo e
# lido como codigo R, entao a ultima atribuicao vence. Copiar, em vez de passar
# tudo por linha de comando, evita depender do nome exato de cada flag.
# LEITURA EXPLICITA EM UTF-8, E SO AS ATRIBUICOES.
# Dois defeitos que isto corrige, observados na primeira execucao (02/09 22:22):
#   1. `Get-Content -Raw` no Windows PowerShell 5.1 le como ANSI, e os
#      comentarios acentuados do scenario.txt viravam mojibake no arquivo
#      gerado ("â”€â”€â”€" no lugar de "───").
#   2. Comentario nao e necessario aqui e so traz risco de codificacao. As
#      atribuicoes do scenario.txt sao ASCII puro.
$TextoBase = ([System.IO.File]::ReadAllText(
                 (Resolve-Path $CenarioBase).Path,
                 [System.Text.Encoding]::UTF8) -split "`r?`n" |
              Where-Object { $_ -notmatch '^\s*#' -and $_.Trim() -ne "" } |
              ForEach-Object { ($_ -replace '\s+#.*$', '').TrimEnd() }) -join "`n"

# Escrita SEM BOM. `Set-Content -Encoding UTF8` no PowerShell 5.1 grava BOM, e o
# BOM quebra o arquivo de instancias: a primeira linha deixa de comecar por "#",
# entao o irace a le como CAMINHO DE INSTANCIA em vez de comentario. Foi o que
# derrubou a primeira execucao do piloto.
$Utf8SemBom = New-Object System.Text.UTF8Encoding($false)
function Write-Texto([string] $caminho, [string] $texto) {
    $abs = if ([System.IO.Path]::IsPathRooted($caminho)) { $caminho } else {
        [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $caminho))
    }
    [System.IO.File]::WriteAllText($abs, $texto, $Utf8SemBom)
}

# Instancias de treino: o numero de BLOCOS e o numero de linhas, e cada linha
# recebe do irace uma semente diferente. Alterna as duas instancias de 2023/2.
function New-TrainFile([int] $n, [string] $destino) {
    $insts = @("data/instances/ALG_20232.txt", "data/instances/VIX_20232.txt")
    $linhas = @("# gerado por piloto_racing.ps1: $n blocos (pares instancia x semente)")
    for ($i = 0; $i -lt $n; $i++) { $linhas += $insts[$i % 2] }
    Write-Texto $destino (($linhas -join "`n") + "`n")
}

$total = $Mu.Count * $Blocos.Count * $Ruido.Count
$k = 0
Write-Host ">> $total corridas: mu={$($Mu -join ',')} blocos={$($Blocos -join ',')} ruido={$($Ruido -join ',')}"
Write-Host ">> efeito=$Efeito (sinal)  bloco=$Bloco (dificuldade da linha)"
Write-Host ">> maxExperiments=$MaxExperiments parallel=$Parallel runner=SINTETICO (o ALNS NAO roda)`n"

$tInicio = Get-Date
foreach ($m in $Mu) {
  foreach ($b in $Blocos) {
    foreach ($ru in $Ruido) {
      $k++
      $ef = $Efeito
      $rot = "mu$($m)_blocos$($b)_ef$($ef)_ru$($ru)".Replace(".", "p")
      $dir = "$Base/$rot"
      New-Item -ItemType Directory -Force -Path $dir | Out-Null

      $train = "$dir/train.txt"
      New-TrainFile -n $b -destino $train

      # Overrides. `testNbElites = 0` desliga a fase de teste: ela nao responde
      # nenhuma das duas perguntas e custaria tempo.
      $cen = "$dir/scenario.txt"
      $over = @"

## ---------- overrides do piloto (gerados por piloto_racing.ps1) ----------
mu                 = $m
firstTest          = $FirstTest
maxExperiments     = $MaxExperiments
parallel           = $Parallel
trainInstancesFile = "$train"
trainInstancesDir  = ""
testNbElites       = 0
targetRunner       = "$Runner"
"@
      Write-Texto $cen ($TextoBase + $over + "`n")

      $env:TT_PILOTO_EFEITO = "$ef"
      $env:TT_PILOTO_RUIDO  = "$ru"
      $env:TT_PILOTO_BLOCO  = "$Bloco"
      if (-not $env:TT_PYTHON) { $env:TT_PYTHON = "python" }

      Write-Host ("[{0}/{1}] mu={2} blocos={3} efeito={4} ruido={5}" -f $k, $total, $m, $b, $ef, $ru) -NoNewline
      $t0 = Get-Date
      $argumentosR = @('--scenario', $cen, '--exec-dir', $dir, '--log-file', 'irace.Rdata')
      $r = "library(irace); irace_cmdline(commandArgs(TRUE))"
      # `$ErrorActionPreference = "Stop"` faz o PowerShell tratar a PRIMEIRA linha
      # de stderr de um comando nativo como erro terminante, e o script morria na
      # primeira corrida, com o log cortado no meio. Aqui o codigo de saida e
      # quem decide.
      $prev = $ErrorActionPreference
      $ErrorActionPreference = "Continue"
      & $Rscript -e $r @argumentosR *> "$dir/irace.stdout.log"
      $rc = $LASTEXITCODE
      $ErrorActionPreference = $prev
      $dt = (Get-Date) - $t0

      $conteudo = if (Test-Path "$dir/irace.stdout.log") {
          Get-Content "$dir/irace.stdout.log" -Raw } else { "" }
      $leuParametros = $conteudo -match "Reading parameter file"
      if ($rc -ne 0 -or -not $leuParametros) {
          Write-Host ("  ->  FALHOU (rc={0}) apos {1:mm\:ss}" -f $rc, $dt) -ForegroundColor Red
          Write-Host "  ---- ultimas linhas do log ----" -ForegroundColor Red
          Get-Content "$dir/irace.stdout.log" -Tail 15 | ForEach-Object {
              Write-Host "  $_" -ForegroundColor DarkYellow }
          Write-Host "  cenario gerado: $cen" -ForegroundColor DarkYellow
          Write-Error ("Piloto interrompido na primeira falha: rodar as demais " +
                       "combinacoes so multiplicaria o mesmo erro.")
      }
      Write-Host ("  ->  {0:mm\:ss}" -f $dt)
    }
  }
}
$parede = (Get-Date) - $tInicio
Write-Host "`n>> piloto concluido em $("{0:hh\:mm\:ss}" -f $parede)"
Write-Host ">> pasta: $Base"
Write-Host ">> resumo: python tuning\irace\bin\resumir_piloto.py $Base"
