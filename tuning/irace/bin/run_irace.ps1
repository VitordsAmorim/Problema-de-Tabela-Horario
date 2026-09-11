# =============================================================================
# tuning/irace/bin/run_irace.ps1
#
# Equivalente PowerShell do run_irace.sh, para a maquina do experimento
# (Windows, sem bash). Lanca uma campanha irace de forma reprodutivel:
#   - roda sempre a partir da RAIZ do projeto (caminhos do scenario.txt);
#   - cria o execDir carimbado com data/hora e grava o manifesto;
#   - fixa via ambiente o que nao pertence ao espaco de busca.
#
# Uso:
#     .\tuning\irace\bin\run_irace.ps1 <cenario> [teto_tempo_s] [parallel] [-Iters N]
#
# ORCAMENTO EM ITERACOES (2026-09-01): o orcamento por avaliacao e -Iters
# (740 no cenário novo; 200 nos anteriores). O segundo posicional passou a ser
# apenas o TETO DE SEGURANCA em segundos. Motivo e medicao no cabecalho de
# tuning/irace/target_runner.py.
#
# Exemplos:
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto -Iters 740   # horizonte de producao
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto 120 8
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto -Check
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto -Iters 10 -MaxExperiments 750  # piloto
#
# PISO DE ORCAMENTO (medido em 2026-09-03): o irace recusa `maxExperiments`
# abaixo de um minimo que depende de `mu` e `firstTest`. Com os valores atuais
# do cenario, mu = 20 e firstTest = 10, esse minimo e 750, e a mensagem e
# explicita: "Insufficient budget: With the current settings, irace will
# require a value of 'maxExperiments' of at least '750'". Pilotos com 200 ou
# 600, que os exemplos antigos sugeriam, agora FALHAM na largada.
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar auto            # retoma a ultima
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto -Verboso                    # sem filtro de saida
#     .\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar outputs/campanhas/irace/alns_proposto/20260901_114053
#
# DIFERENCAS EM RELACAO AO run_irace.sh, todas por causa do Windows:
#   1. TT_PYTHON default = "python" (no Windows `python3` costuma ser o stub da
#      Microsoft Store, que abre a loja em vez de rodar).
#   2. target-runner = target-runner.bat (o wrapper bash nao executa aqui).
#   3. o irace e chamado por `Rscript -e "irace_cmdline(...)"`, porque o
#      executavel `irace` nao entra no PATH no Windows e pode nem existir como
#      .exe dentro da biblioteca do pacote.
#   5. o caminho do Rscript e resolvido pelo proprio script (TT_RSCRIPT >
#      PATH > instalacoes padrao), porque o instalador do R no Windows nao
#      mexe no PATH e terminal ja aberto nao recarrega o PATH de usuario.
#   4. --log-file recebe SO o nome do arquivo: no irace 4.x ele e resolvido
#      relativo ao --exec-dir, e repetir o caminho duplica e aborta.
# =============================================================================
[CmdletBinding()]
param(
    [string] $Cenario = "alns_reativo_740",
    # TETO DE SEGURANCA em segundos, nao o orcamento (ver o cabecalho).
    [double] $TempoMaxS = 0,
    # ORCAMENTO POR AVALIACAO, em iteracoes do ALNS.
    [int]    $Iters = 0,
    # PARALELISMO. 0 = NAO INFORMADO, e nesse caso o valor vem do scenario.txt.
    #
    # CORRIGIDO EM 2026-09-04. Antes o default era 4 e o launcher passava
    # --parallel SEMPRE. Como no irace a linha de comando sobrepoe o arquivo de
    # cenario, o comando documentado da campanha rodava com 4 processos mesmo
    # com o scenario.txt declarando 6, e o manifesto registrava 4: o defeito nao
    # era silencioso, mas so aparecia depois de rodar. As ~73 h de parede foram
    # calculadas sobre um log com parallel = 6.
    #
    # Mesmo principio ja adotado para o maxExperiments: o arquivo de cenario e a
    # fonte de verdade, e a linha de comando so sobrepoe quando alguem pede.
    [int]    $Parallel = 0,
    # Sobrepoe o maxExperiments do scenario.txt SEM editar o arquivo. Serve para
    # piloto: `-MaxExperiments 750` (750 e o PISO com mu = 20 e firstTest = 10;
    # abaixo disso o irace recusa). Editar o scenario.txt e depois esquecer de
    # reverter e como se roda a campanha final com orcamento de piloto sem
    # perceber; por isso a sobreposicao e por linha de comando.
    [int]    $MaxExperiments = 0,
    # ROTULO DA MAQUINA (2026-09-07). Entra no NOME da pasta da campanha. A
    # partir de 2026-09 os experimentos rodam em duas maquinas, uma para
    # desenvolver e outra so para queimar CPU, e SO OS NUMEROS DA PRIMEIRA
    # entram na dissertacao. Duas pastas nomeadas so por carimbo de tempo
    # obrigam a abrir o manifesto para saber de qual maquina veio cada uma.
    #
    # O padrao e o nome da maquina, nao vazio: rotulo que precisa ser lembrado
    # e rotulo que sera esquecido, e a pasta resultante fica com a cara de quem
    # veio da maquina principal. Use algo curto: -Rotulo exp.
    [string] $Rotulo = "",
    [switch] $Check,
    [string] $Campanha = "",
    [ValidateRange(1, 999)] [int] $Rodada = 1,
    [ValidateRange(0, 2147483647)] [int] $Seed = 0,
    # RETOMADA de uma campanha interrompida. Recebe o execDir da corrida morta,
    # ou "auto" para pegar a mais recente do cenario que tenha irace.Rdata.
    # A opcao do irace e `--recovery-file`, e ela recebe o LOG SALVO da corrida
    # anterior, isto e o irace.Rdata. Motivo de existir: a campanha de 01/09
    # morreu em 13,6 h e foi descartada inteira; com maxExperiments = 2400 a
    # parede vai a ~73 h e perder tudo custaria tres dias.
    [string] $Recuperar = "",
    # Mostra no terminal TUDO o que o irace imprime. Por padrao o terminal
    # recebe so o essencial, e o log em disco continua completo.
    [switch] $Verboso
)

$ErrorActionPreference = "Stop"

# Ver o cabecalho de tuning/irace/target-runner: a trajetoria do ALNS depende da
# ordem de iteracao de set/dict, e sem esta variavel a semente nao identifica a
# execucao. E reprodutibilidade, nao ganho estatistico.
if (-not $env:PYTHONHASHSEED) { $env:PYTHONHASHSEED = "0" }

$Aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$Raiz = (Resolve-Path (Join-Path $Aqui "..\..\..")).Path
Set-Location $Raiz

$ScenarioFile = "tuning/irace/scenarios/$Cenario/scenario.txt"
if (-not (Test-Path $ScenarioFile)) {
    $parqueado = "tuning/irace/scenarios/_futuro/$Cenario/scenario.txt"
    if (Test-Path $parqueado) {
        Write-Error ("Cenario '$Cenario' esta ESTACIONADO em scenarios/_futuro/. " +
                     "Instrucoes de reativacao: tuning/irace/scenarios/_futuro/README.md")
    }
    $ativos = (Get-ChildItem "tuning/irace/scenarios" -Directory |
               Where-Object { $_.Name -notlike "_*" } | Select-Object -ExpandProperty Name) -join " "
    Write-Error "Cenario inexistente: $ScenarioFile. Cenarios ativos: $ativos"
}

# ── Configuracao repassada ao target-runner via ambiente ─────────────────────
# O nome do cenario NEM SEMPRE e o nome do solver: cenarios auxiliares como
# "smoke_toy" sintonizam o alns_proposto.
$solverDoCenario = if ($Cenario -in @("alns_proposto", "alns_sbpo")) { $Cenario } else { "alns_proposto" }
if (-not $env:TT_IRACE_SOLVER)      { $env:TT_IRACE_SOLVER = $solverDoCenario }
if (-not $env:TT_PYTHON) {
    $pythonVenv = Join-Path $Raiz ".venv\Scripts\python.exe"
    $env:TT_PYTHON = if (Test-Path $pythonVenv) { $pythonVenv } else { "python" }
}
# ORCAMENTO: NUNCA herdado da sessao (correcao de 31/08/2026).
# A versao anterior so definia a variavel quando ela nao existia, e variavel de
# ambiente PERSISTE entre invocacoes no mesmo terminal. Consequencia observada:
# um `-Check` rodado antes com `10 6` deixou TT_IRACE_TEMPO_MAX_S=10 na sessao,
# e a campanha seguinte, lancada sem informar teto, herdou 10 s em silencio. O
# teto cortou as avaliacoes em 16 de 100 iteracoes. O manifesto registrou
# `teto_tempo_s = 10`, mas ninguem olha o manifesto antes de dormir.
# Agora o launcher SEMPRE define o orcamento a partir do parametro ou do
# default, e avisa em voz alta se havia outro valor na sessao.
$tetoHerdado  = $env:TT_IRACE_TEMPO_MAX_S
$itersHerdado = $env:TT_IRACE_ITERS
$env:TT_IRACE_TEMPO_MAX_S = if ($TempoMaxS -gt 0) { "$TempoMaxS" } else { "2400" }
$protocoloCenario = Join-Path (Split-Path -Parent $ScenarioFile) "protocolo.toml"
$itersPadrao = 200
if (Test-Path $protocoloCenario) {
    $env:TT_IRACE_PROTOCOLO = (Resolve-Path $protocoloCenario).Path
    $itersPadrao = [int](& $env:TT_PYTHON -c "import sys,tomllib; print(tomllib.load(open(sys.argv[1],'rb'))['iters'])" $env:TT_IRACE_PROTOCOLO)
    if ($LASTEXITCODE -ne 0) { throw "Protocolo de sintonia invalido." }
} else {
    Remove-Item Env:TT_IRACE_PROTOCOLO -ErrorAction SilentlyContinue
}
$env:TT_IRACE_ITERS = if ($Iters -gt 0) { "$Iters" } elseif ($Check) { "2" } else { "$itersPadrao" }
if ($tetoHerdado -and $tetoHerdado -ne $env:TT_IRACE_TEMPO_MAX_S) {
    Write-Host (">> AVISO: TT_IRACE_TEMPO_MAX_S valia '{0}' nesta sessao e foi " +
                "SOBRESCRITO para '{1}'." -f $tetoHerdado, $env:TT_IRACE_TEMPO_MAX_S) `
               -ForegroundColor Yellow
}
if ($itersHerdado -and $itersHerdado -ne $env:TT_IRACE_ITERS) {
    Write-Host (">> AVISO: TT_IRACE_ITERS valia '{0}' nesta sessao e foi " +
                "SOBRESCRITO para '{1}'." -f $itersHerdado, $env:TT_IRACE_ITERS) `
               -ForegroundColor Yellow
}

$TargetRunner = "tuning/irace/target-runner.bat"
# O Git prescreve CRLF, mas editores podem gravar LF no working tree.
# O cmd.exe pode interpretar fragmentos de comentarios/comandos nesse caso.
$batchTexto = [IO.File]::ReadAllText((Join-Path $Raiz $TargetRunner))
if ($batchTexto -match '(?<!\r)\n') {
    throw "$TargetRunner precisa de finais de linha CRLF. Converta o arquivo para CRLF antes de iniciar o irace."
}

# -- Resolucao do Rscript, independente do PATH -------------------------------
# Motivo: no Windows o instalador do R NAO adiciona R-x.y.z\bin ao PATH, e
# alterar o PATH de usuario nao afeta terminais ja abertos (o VSCode repassa aos
# terminais filhos o ambiente que capturou ao iniciar). Sem isto a campanha
# depende de configuracao de maquina em vez de estar no repositorio.
#
# Precedencia: TT_RSCRIPT (escape manual) > PATH > instalacoes padrao, versao
# mais nova primeiro. O caminho resolvido vai para o manifesto: sem ele o
# registro nao distingue qual R rodou a campanha quando ha mais de um instalado.
function Resolve-Rscript {
    if ($env:TT_RSCRIPT) {
        if (Test-Path $env:TT_RSCRIPT) { return (Resolve-Path $env:TT_RSCRIPT).Path }
        Write-Error "TT_RSCRIPT aponta para caminho inexistente: $($env:TT_RSCRIPT)"
    }
    $noPath = Get-Command Rscript -ErrorAction SilentlyContinue
    if ($noPath) { return $noPath.Source }
    $candidatos = @("$env:ProgramFiles\R", "${env:ProgramFiles(x86)}\R",
                    "$env:LOCALAPPDATA\Programs\R") |
        Where-Object { Test-Path $_ } |
        ForEach-Object { Get-ChildItem $_ -Directory -Filter "R-*" -ErrorAction SilentlyContinue } |
        ForEach-Object { Join-Path $_.FullName "bin\Rscript.exe" } |
        Where-Object { Test-Path $_ }
    # Ordena por versao numerica decrescente. Ordem alfabetica erraria:
    # "R-4.10.0" viria antes de "R-4.6.1" como texto.
    $escolhido = $candidatos | Sort-Object {
        if ($_ -match 'R-(\d+)\.(\d+)\.(\d+)') {
            [version]"$($Matches[1]).$($Matches[2]).$($Matches[3])"
        } else { [version]"0.0.0" }
    } -Descending | Select-Object -First 1
    if ($escolhido) { return $escolhido }
    Write-Error ("Rscript nao encontrado no PATH nem nas instalacoes padrao do R. " +
                 "Instale o R, ou aponte o caminho explicitamente: " +
                 '$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"')
}
$Rscript = Resolve-Rscript
Write-Host ">> Rscript: $Rscript"

function Invoke-Irace([string] $argumentos) {
    # Escapa as aspas simples para dentro da string R.
    $r = "library(irace); irace_cmdline('" + $argumentos.Replace("'", "\\'") + "')"
    # Windows PowerShell 5.1 transforma stderr nativo em ErrorRecord. Com
    # Stop, a primeira linha abortava o pipeline e ocultava a causa real.
    # A falha do processo e tratada pelo codigo de saida, apos ler TODAS as linhas.
    $ErrorActionPreference = "Continue"
    $PSNativeCommandUseErrorActionPreference = $false
    & $Rscript -e $r 2>&1 | ForEach-Object { $_.ToString() }
    $script:IraceExitCode = $LASTEXITCODE
}

# Pesos congelados por campanha; o target verifica o hash antes de cada rodada.
function Freeze-Pesos([string] $destino, [string] $anterior = "") {
    $perfilDestino = Join-Path $destino "pesos_soft.toml"
    $argumentosPesos = @("-m", "timetable.experiments.congelar_pesos", $perfilDestino)
    if ($anterior) { $argumentosPesos += @("--comparar", $anterior) }
    $hashPesos = & $env:TT_PYTHON @argumentosPesos
    if ($LASTEXITCODE -ne 0) { throw "Perfil de pesos inválido ou retomada incompatível." }
    $env:TT_IRACE_PESOS_SOFT = (Resolve-Path $perfilDestino).Path
    $env:TT_IRACE_PESOS_SHA256 = $hashPesos.Trim()
}

# ── Modo -Check: valida cenario, parametros e o target-runner ────────────────
if ($Check) {
    Write-Host ">> irace --check ($Cenario)"
    & $env:TT_PYTHON -m timetable.experiments.verificar_irace `
        --cenario $ScenarioFile --runner $TargetRunner --rscript $Rscript --parallel $Parallel
    exit $LASTEXITCODE
}

# ── Retomada: localiza e COPIA o log da corrida interrompida ────────────────
# A copia e deliberada. O irace grava o log novo em --log-file enquanto le o
# antigo em --recovery-file; apontar os dois para o mesmo arquivo e pedir para
# sobrescrever a fonte durante a leitura. Copiando, a corrida morta fica
# intacta para auditoria e a retomada trabalha sobre uma copia.
$arquivoRecuperacao = ""
if ($Recuperar) {
    if ($Recuperar -eq "auto") {
        $base = "outputs/campanhas/irace/$Cenario"
        $cand = Get-ChildItem $base -Directory -ErrorAction SilentlyContinue |
                Where-Object { Test-Path (Join-Path $_.FullName "irace.Rdata") } |
                Sort-Object Name -Descending | Select-Object -First 1
        if (-not $cand) { Write-Error "nenhuma corrida com irace.Rdata em $base" }
        $origem = Join-Path $cand.FullName "irace.Rdata"
    } else {
        $origem = if (Test-Path (Join-Path $Recuperar "irace.Rdata")) {
            Join-Path $Recuperar "irace.Rdata" } else { $Recuperar }
        if (-not (Test-Path $origem)) { Write-Error "arquivo de recuperacao inexistente: $origem" }
    }
    $origem = (Resolve-Path $origem).Path
    Write-Host ">> RETOMADA a partir de: $origem" -ForegroundColor Cyan
    Write-Host ">> ATENCAO: a retomada so e valida se o cenario NAO mudou desde" -ForegroundColor Yellow
    Write-Host "   aquela corrida (parametros, dominios, instancias, orcamento)." -ForegroundColor Yellow
    Write-Host "   Compare o commit no manifesto da corrida antiga com o de agora." -ForegroundColor Yellow
}

# ── Diretorio de execucao carimbado (rastreabilidade experimental) ───────────
$carimbo = Get-Date -Format "yyyyMMdd_HHmmss"
$rotuloBruto = if ($Rotulo) { $Rotulo } elseif ($env:COMPUTERNAME) { $env:COMPUTERNAME } else { "desconhecido" }
$rotulo = ($rotuloBruto -replace '[^A-Za-z0-9]+', '-').Trim('-').ToLower()
if (-not $rotulo) { $rotulo = "desconhecido" }
if ($rotulo.Length -gt 24) { $rotulo = $rotulo.Substring(0, 24) }
if ($Campanha) {
    if ($Campanha -notmatch '^[A-Za-z0-9][A-Za-z0-9_.-]*$') { throw "Nome de campanha inválido." }
    $execDir = "outputs/campanhas/$Campanha/rodada_$('{0:D2}' -f $Rodada)"
} else {
    $execDir = "outputs/campanhas/irace/$Cenario/${carimbo}_$rotulo"
}
if (Test-Path -LiteralPath $execDir) { throw "Rodada preservada já existe: $execDir" }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $execDir) | Out-Null
New-Item -ItemType Directory -Path $execDir | Out-Null
$baseIniciais = if ($Campanha) { Split-Path -Parent $execDir } else { $execDir }
$dirIniciais = Join-Path $baseIniciais "construtivos"
$shaIniciais = & $env:TT_PYTHON -m timetable.experiments.iniciais --destino $dirIniciais
if ($LASTEXITCODE -ne 0) { throw "Não foi possível congelar/conferir as iniciais da campanha." }
$env:TT_IRACE_INICIAIS_MANIFESTO = (Resolve-Path (Join-Path $dirIniciais "manifesto.json")).Path
$env:TT_IRACE_INICIAIS_SHA256 = [string]$shaIniciais

if ($arquivoRecuperacao -eq "" -and $Recuperar) {
    $arquivoRecuperacao = Join-Path $execDir "irace_recuperacao.Rdata"
    Copy-Item $origem $arquivoRecuperacao
    # BARRA PARA A FRENTE, OBRIGATORIO. O argumento inteiro vai para dentro de
    # uma string R em `irace_cmdline('...')`, e o R interpreta a barra invertida
    # como escape: um caminho como `outputs\tuning\irace\...` faz o R abortar com
    # "'\i' is an unrecognized escape in character string". Defeito observado no
    # primeiro teste de retomada, em 03/09. Os outros caminhos do script nao
    # sofrem disso porque ja sao escritos com barra para a frente.
    $arquivoRecuperacao = $arquivoRecuperacao -replace '\\', '/'
    Write-Host ">> copia para retomada: $arquivoRecuperacao"
}

$perfilAnterior = if ($Recuperar) {
    Join-Path (Split-Path -Parent $origem) "pesos_soft.toml"
} else { "" }
Freeze-Pesos $execDir $perfilAnterior

# Manifesto do experimento: sem isto a campanha nao e reproduzivel.
$commit   = (& git rev-parse HEAD 2>$null); if (-not $commit) { $commit = "sem-git" }
$sujos    = (& git status --porcelain 2>$null | Measure-Object -Line).Lines
$pyVer    = (& $env:TT_PYTHON --version 2>&1)
$iraceVer = (& $Rscript -e "cat(as.character(packageVersion('irace')))" 2>&1 | Select-Object -Last 1)
$rVer     = (& $Rscript -e "cat(as.character(getRversion()))" 2>&1 | Select-Object -Last 1)

$manifesto = @(
    "iniciais_manifesto = $($env:TT_IRACE_INICIAIS_MANIFESTO)"
    "iniciais_sha256    = $($env:TT_IRACE_INICIAIS_SHA256)"
    "perfil_pesos       = $($env:TT_IRACE_PESOS_SOFT)"
    "pesos_sha256       = $($env:TT_IRACE_PESOS_SHA256)"
    "cenario            = $Cenario"
    "campanha           = $Campanha"
    "rodada             = $Rodada"
    "seed_irace         = $(if ($Seed -gt 0) { $Seed } else { 'do scenario.txt' })"
    "protocolo          = $($env:TT_IRACE_PROTOCOLO)"
    "data_hora          = $(Get-Date -Format o)"
    "rotulo             = $rotulo$(if (-not $Rotulo) { '  (do COMPUTERNAME; use -Rotulo para trocar)' })"
    "commit             = $commit"
    "git_sujo           = $sujos arquivo(s) modificado(s)"
    "orcamento         = iteracoes (unidade adotada em 2026-09-01)"
    "iters              = $($env:TT_IRACE_ITERS)"
    "teto_tempo_s       = $($env:TT_IRACE_TEMPO_MAX_S)"
    "solucao_inicial    = melhor salvo por instancia em $dirIniciais"
    "parallel           = $(if ($Parallel -gt 0) { "$Parallel (sobreposto na linha de comando)" } else { "do scenario.txt" })"
    "pythonhashseed     = $($env:PYTHONHASHSEED)"
    "python             = $pyVer"
    "irace              = $iraceVer"
    "R                  = $rVer"
    "rscript            = $Rscript"
    "host               = $env:COMPUTERNAME"
    "os                 = $([System.Environment]::OSVersion.VersionString)"
    "cpus_logicos       = $([System.Environment]::ProcessorCount)"
    "max_experiments    = $(if ($MaxExperiments -gt 0) { "$MaxExperiments (sobreposto na linha de comando)" } else { "do scenario.txt" })"
    "retomada_de        = $(if ($Recuperar) { $origem } else { "nao (corrida nova)" })"
)
$manifesto | Set-Content -Encoding UTF8 (Join-Path $execDir "manifesto.txt")

Write-Host ">> execDir: $execDir"
$manifesto | ForEach-Object { Write-Host $_ }
Write-Host ""

$extra = ""
if ($Seed -gt 0) { $extra += " --seed $Seed" }
if ($MaxExperiments -gt 0) {
    $extra += " --max-experiments $MaxExperiments"
    Write-Host ">> maxExperiments sobreposto para $MaxExperiments (piloto)"
}
if ($arquivoRecuperacao) {
    $extra += " --recovery-file $arquivoRecuperacao"
}

# ── EXIBICAO FILTRADA ───────────────────────────────────────────────────────
# O irace em debugLevel >= 1 imprime o dump inteiro do cenario, a estrutura dos
# 8 parametros, a tabela de configuracoes e, em debugLevel 2, o modelo completo
# a cada iteracao. Sao centenas de linhas que soterram o que se quer olhar: a
# tabela do racing, o orcamento e as elites.
#
# O `Tee-Object` grava TUDO em disco ANTES do filtro, entao nada e perdido: o
# irace.stdout.log continua completo e auditavel. O filtro atua so no que chega
# ao terminal. `-Verboso` desliga o filtro.
$manter = @(
    '^\|',                       # linhas da tabela do racing
    '^\+-\+',                    # bordas da tabela
    '^# +\d{4}-\d{2}-\d{2}.*(Iteration|Extracting elites|End of iteration|Recover|Launch race|Testing|Finished|Initialization)',
    '^# (experimentsUsed|remainingBudget|currentBudget|nbConfigurations|nbIterations|minNbSurvival|budget|mu|deterministic|Iteration|Total CPU|number of elites|Available experiments)',
    '^# Stopped because',
    '^# (Elitist|You may either)',
    '^Best-so-far configuration',
    '^Error|^Warning|Insufficient budget'
) -join '|'

if ($Parallel -gt 0) { $extra += " --parallel $Parallel" }

$exibirErro = $false
Invoke-Irace ("--scenario $ScenarioFile --target-runner $TargetRunner " +
              "--exec-dir $execDir --log-file irace.Rdata" + $extra) `
    2>&1 | Tee-Object -FilePath (Join-Path $execDir "irace.stdout.log") |
    Where-Object {
        if ($_ -match '^Error|^Execution halted|^Traceback') { $exibirErro = $true }
        $Verboso -or $exibirErro -or ($_ -match $manter)
    }

if ($script:IraceExitCode -ne 0) {
    Write-Host ">> Campanha falhou (codigo $script:IraceExitCode). Diagnostico completo: $execDir/irace.stdout.log" -ForegroundColor Red
    exit $script:IraceExitCode
}

if (-not $Verboso) {
    Write-Host ""
    Write-Host (">> saida filtrada. O log COMPLETO esta em " +
                "$execDir/irace.stdout.log (use -Verboso para ver tudo no terminal).") `
               -ForegroundColor DarkGray
}

Write-Host ""
# CORRIGIDO EM 2026-09-07. A mensagem antiga mandava passar o `irace.Rdata`
# direto ao `aplicar_config.py`, que espera o `melhores_configuracoes.csv`: ela
# OMITIA o passo do `extrair_melhor.R`. Rodada como estava, a linha morre com
# UnicodeDecodeError, porque o .Rdata e binario. Ver a docstring do
# aplicar_config.py, secao "Fluxo completo apos a campanha".
Write-Host ">> Campanha concluida. Proximos passos:"
Write-Host ""
Write-Host "   1. extrair a melhor configuracao do .Rdata para CSV:"
Write-Host "      Rscript tuning/irace/bin/extrair_melhor.R $execDir/irace.Rdata"
Write-Host ""
Write-Host "   2. gerar o TOML a partir do CSV:"
Write-Host "      python tuning/irace/aplicar_config.py ``"
Write-Host "          $execDir/melhores_configuracoes.csv ``"
Write-Host "          --solver $Cenario --saida config/experimento_tuned_$Cenario.toml"
Write-Host ""
Write-Host "   3. CONFERIR o TOML contra o log da campanha, que nao passa pela cadeia acima:"
Write-Host "      python tuning/irace/bin/conferir_config_tuned.py ``"
Write-Host "          --toml config/experimento_tuned_$Cenario.toml ``"
Write-Host "          --log $execDir/irace.stdout.log"
Write-Host ""
Write-Host "   4. confrontar default x sintonizado, nos DOIS orcamentos:"
Write-Host "      python tuning/irace/bin/confrontar_configuracoes.py ``"
Write-Host "          --sintonizado-de config/experimento_tuned_$Cenario.toml ``"
Write-Host "          --iters 200 --sementes 10 --parallel 4"
Write-Host "      (repita com --iters do orcamento da avaliacao final)"
