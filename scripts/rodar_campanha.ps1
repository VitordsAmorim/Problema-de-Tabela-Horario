# =============================================================================
# scripts/rodar_campanha.ps1
#
# Executa as rodadas de uma campanha irace em sequencia, sem supervisao.
#
# IDEMPOTENTE: rodada que ja tem resultado_irace.json e pulada, entao o mesmo
# comando serve para comecar do zero e para continuar de onde parou.
#
# PARA NA PRIMEIRA FALHA. Rodada incompleta exige retomada explicita com
# -Recuperar; o script imprime o comando pronto em vez de tentar sozinho,
# porque retomar e decisao de quem viu o log, nao automatismo.
#
# NAO altere nada em timetable/, tuning/irace/, data/instances/, config/*.toml,
# requirements-lock.txt ou pyproject.toml enquanto a campanha nao terminar: o
# preparador recalcula os hashes desses caminhos a cada rodada e recusa a
# campanha se algum mudou. scripts/, docs/ e tests/ estao fora dessa lista.
#
# Uso:
#     .\scripts\rodar_campanha.ps1
#     .\scripts\rodar_campanha.ps1 -Somente 7,8,9,10
#     .\scripts\rodar_campanha.ps1 -Campanha irace_final_vix_02 -Rodadas 5
# =============================================================================
[CmdletBinding()]
param(
    [string] $Campanha       = "irace_final_vix_01",
    [string] $Cenario        = "alns_reativo_740",
    [int]    $Rodadas        = 10,
    [int]    $Iters          = 740,
    [int]    $Parallel       = 6,
    [int]    $MaxExperiments = 2400,
    # Semente do irace da rodada N = SementeBase + N.
    [int]    $SementeBase    = 1000,
    # Subconjunto de rodadas, na ordem informada. Vazio = 1 ate $Rodadas.
    [int[]]  $Somente
)

$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

# Reprodutibilidade: a trajetoria do ALNS depende da ordem de iteracao de
# set/dict, e sem isto a semente nao identifica a execucao.
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8     = "1"

function Localizar-Campanha {
    $local = & .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py --localizar $Campanha
    if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel localizar a campanha." }
    return $local.Trim()
}
$base = Localizar-Campanha

# O log fica FORA da pasta da campanha de proposito: criar a pasta antes da
# preparacao faz o preparador entrar no ramo "campanha ja existe" e procurar um
# manifesto.json que ainda nao existe.
$dirLog = Join-Path ([IO.Path]::GetTempPath()) "timetable-logs-campanha"
New-Item -ItemType Directory -Force -Path $dirLog | Out-Null
$log = Join-Path $dirLog ("{0}_{1}.log" -f $Campanha, (Get-Date -Format yyyyMMdd_HHmmss))
Start-Transcript -Path $log | Out-Null
Write-Host ">>> log desta sessao: $log" -ForegroundColor DarkGray

try {
    # Preparacao: cria na primeira vez, e nas seguintes apenas confere fontes,
    # ambiente, protocolo e iniciais. Chamar de novo e seguro.
    Write-Host ">>> preparando/conferindo a campanha $Campanha" -ForegroundColor Cyan
    .\tuning\irace\bin\run_irace.ps1 -Cenario $Cenario -Campanha $Campanha `
        -Rodadas $Rodadas -Iters $Iters -Parallel $Parallel `
        -MaxExperiments $MaxExperiments -Preparar
    $base = Localizar-Campanha
    if (-not (Test-Path (Join-Path $base "manifesto.json"))) {
        throw "Preparacao nao concluida: manifesto.json ausente em $base"
    }

    $alvos = if ($Somente) { $Somente } else { 1..$Rodadas }
    foreach ($r in $alvos) {
        $seed  = $SementeBase + $r
        $pasta = Join-Path $base ("rodada_{0:D2}" -f $r)
        $marca = Join-Path $pasta "resultado_irace.json"

        if (Test-Path $marca) {
            Write-Host ">>> rodada $r ja concluida, pulando" -ForegroundColor DarkGray
            continue
        }
        if (Test-Path $pasta) {
            Write-Host ">>> rodada $r existe e NAO concluiu. Retome esta rodada antes de seguir:" -ForegroundColor Red
            Write-Host "    .\tuning\irace\bin\run_irace.ps1 -Cenario $Cenario -Campanha $Campanha ``"
            Write-Host "        -Rodadas $Rodadas -Rodada $r -Seed $seed -Iters $Iters -Parallel $Parallel ``"
            Write-Host "        -MaxExperiments $MaxExperiments -Recuperar $pasta\irace.Rdata"
            break
        }

        $ini = Get-Date
        Write-Host ">>> rodada $r | semente $seed | inicio $($ini.ToString('yyyy-MM-dd HH:mm:ss'))" -ForegroundColor Cyan
        .\tuning\irace\bin\run_irace.ps1 -Cenario $Cenario -Campanha $Campanha `
            -Rodadas $Rodadas -Rodada $r -Seed $seed -Iters $Iters `
            -Parallel $Parallel -MaxExperiments $MaxExperiments
        $base = Localizar-Campanha
        $pasta = Join-Path $base ("rodada_{0:D2}" -f $r)
        $marca = Join-Path $pasta "resultado_irace.json"

        $min = [int]((Get-Date) - $ini).TotalMinutes
        # A conferencia e pelo arquivo, nao pelo codigo de saida: o
        # resultado_irace.json so e escrito depois que o irace termina, o Rdata
        # e inspecionado e a semente efetiva confere com a planejada.
        if (-not (Test-Path $marca)) {
            Write-Host ">>> rodada $r FALHOU apos $min min. Laco interrompido; veja $pasta" -ForegroundColor Red
            break
        }
        Write-Host ">>> rodada $r OK em $min min" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host ">>> situacao da campanha $Campanha" -ForegroundColor Cyan
    1..$Rodadas | ForEach-Object {
        $p = Join-Path $base ("rodada_{0:D2}\resultado_irace.json" -f $_)
        $e = Join-Path $base ("rodada_{0:D2}\execucao.json" -f $_)
        if (Test-Path $p) {
            $j = Get-Content $p -Raw | ConvertFrom-Json
            $h = ""
            if (Test-Path $e) {
                $x = Get-Content $e -Raw | ConvertFrom-Json
                $h = "{0:N1}" -f ((([datetime]$x.fim) - ([datetime]$x.inicio)).TotalHours)
            }
            [pscustomobject]@{
                Rodada = $_; Semente = $j.seed; Avaliacoes = $j.avaliacoes
                Configs = $j.configuracoes; Elites = $j.elites
                Avisos = $j.avisos_orcamento; Horas = $h
            }
        } else {
            [pscustomobject]@{
                Rodada = $_; Semente = "-"; Avaliacoes = "-"
                Configs = "-"; Elites = "-"; Avisos = "-"; Horas = "pendente"
            }
        }
    } | Format-Table -AutoSize
}
finally {
    Stop-Transcript | Out-Null
    $base = Localizar-Campanha
    if (Test-Path (Join-Path $base "manifesto.json")) {
        $destinoLog = Join-Path $base "logs"
        New-Item -ItemType Directory -Force -Path $destinoLog | Out-Null
        Move-Item -LiteralPath $log -Destination $destinoLog
    }
}
