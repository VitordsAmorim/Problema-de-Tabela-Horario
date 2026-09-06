@echo off
REM =============================================================================
REM tuning/irace/target-runner.bat
REM
REM Equivalente Windows do wrapper `target-runner` (bash). Existe porque o
REM Windows nao executa script com shebang: tanto o irace quanto o smoke_test
REM falham com "WinError 2 / arquivo nao encontrado" ao tentar rodar o wrapper
REM bash sem um shell.
REM
REM Mesmas responsabilidades do wrapper bash:
REM   1. localizar a raiz do projeto (o irace roda com cwd = execDir);
REM   2. fixar o que NAO faz parte do espaco de busca (solver, orcamento,
REM      construtivo e o mecanismo de selecao);
REM   3. repassar os switches gerados pelo irace ao target_runner.py.
REM
REM Contrato irace:
REM   %%1 = configuration_id  %%2 = instance_id  %%3 = seed  %%4 = instancia
REM   %%5.. = switches dos parametros
REM Saida: uma linha em stdout -> "<custo> <tempo_s>"
REM
REM Variaveis de ambiente (mesmos nomes do wrapper bash):
REM   TT_IRACE_SOLVER      alns_proposto | alns_sbpo   (default: alns_proposto)
REM   TT_IRACE_ITERS       ORCAMENTO por avaliacao, em iteracoes (default: 200)
REM   TT_IRACE_TEMPO_MAX_S TETO DE SEGURANCA, em s     (default: 2400)
REM
REM ORCAMENTO EM ITERACOES (2026-09-01): o orcamento por avaliacao deixou de ser
REM tempo. Motivo e medicao no cabecalho de target_runner.py.
REM   TT_IRACE_CONSTRUTIVO construtivo inicial fixo    (default: fo_gulosa_cpp)
REM   TT_IRACE_SELECAO     mecanismo de selecao        (default: selecao_reativa)
REM   TT_PYTHON            interpretador               (default: python)
REM
REM Uso com o irace no Windows:
REM   irace --scenario tuning/irace/scenarios/smoke_toy/scenario.txt ^
REM         --target-runner tuning/irace/target-runner.bat
REM =============================================================================
setlocal

set "AQUI=%~dp0"
for %%I in ("%AQUI%..\..") do set "RAIZ=%%~fI"

if not defined TT_IRACE_SOLVER      set "TT_IRACE_SOLVER=alns_proposto"
REM ORCAMENTO 200 ITERACOES E TETO 2400 s (decisao de 2026-09-03). Motivo e aritmetica no bloco de orcamento do scenario.txt.
if not defined TT_IRACE_ITERS       set "TT_IRACE_ITERS=200"
if not defined TT_IRACE_TEMPO_MAX_S set "TT_IRACE_TEMPO_MAX_S=2400"
if not defined TT_IRACE_CONSTRUTIVO set "TT_IRACE_CONSTRUTIVO=fo_gulosa_cpp"

REM Mecanismo de selecao FIXADO (decisao de 2026-08-12): nao faz parte do espaco
REM de busca. O irace sintoniza os PARAMETROS do metodo, nao ESCOLHE o metodo.
if not defined TT_IRACE_SELECAO     set "TT_IRACE_SELECAO=selecao_reativa"

REM Features adaptativas de Kiefer et al. (2017) que a versao-base declara
REM DESLIGADAS e que nao constam do pseudocodigo de referencia. Fixadas em 0
REM (decisao de 2026-08-25), pelo mesmo motivo do mecanismo de selecao.
REM Sairam do parameters.txt junto com destroy_pct_inicial, destroy_delta e
REM penalidade_alpha.
set "TT_DESTROY_LIMIT_DECRESCENTE=0"
set "TT_PENALIDADE_ADAPTATIVA=0"

REM Parametros da selecao reativa, FIXADOS nos defaults do projeto em
REM 2026-09-01 (sairam do parameters.txt no mesmo dia): nao operam no orcamento
REM desta campanha. Justificativa em scenarios/alns_proposto/parameters.txt.
if not defined TT_IRACE_SELECAO_REATIVA_B     set "TT_IRACE_SELECAO_REATIVA_B=100"

REM Modo da temperatura inicial, FIXADO em "auto" em 2026-09-01: o modo "fixo"
REM nao atende o conjunto de treino (VIX_20232 tem FO ~15, ALG_20232 ~1400, e
REM nenhum T0 literal serve as duas). Ver parameters.txt.
if not defined TT_IRACE_TEMPERATURA_MODO set "TT_IRACE_TEMPERATURA_MODO=auto"

REM No Windows o executavel da venv e `python`; `python3` costuma ser o stub da
REM Microsoft Store, que abre a loja em vez de rodar.
if not defined TT_PYTHON            set "TT_PYTHON=python"

:: ─────────────────────────────────────────────────────────────────────────────
:: PYTHONHASHSEED FIXADO EM 0 (2026-09-04)
::
:: Medido em 04/09: a MESMA celula (frio_destroymin, semente 42, VIX_20232, 25
:: iteracoes) devolve FO best 13,0 com PYTHONHASHSEED=0 nas duas repeticoes,
:: 16,0 com 1 e 14,0 com 2. A FO INICIAL e identica nos quatro casos, ou seja o
:: construtivo e deterministico e o ALNS nao e: a trajetoria depende da ordem de
:: iteracao de set/dict, que o Python randomiza por processo.
::
:: Sem esta variavel, SEMENTE + COMMIT + PARAMETROS + AMBIENTE NAO BASTAM para
:: regenerar um resultado, ao contrario do que o protocolo do projeto declara.
::
:: NAO melhora o SNR. Isso foi previsto e MEDIDO COMO FALSO em 04/09: com a
:: variavel fixada o sigma_residuo variou +38%, +8%, -20%, +26%, -20% e -10% nas
:: seis celulas, sem reducao sistematica. Reproducibilidade nao e reducao de
:: ruido. A razao de fixar e reprodutibilidade, so.
::
:: Tem de ser definida ANTES do interpretador arrancar, por isso vai aqui no
:: wrapper e nao dentro do target_runner.py.
:: ─────────────────────────────────────────────────────────────────────────────
if not defined PYTHONHASHSEED set "PYTHONHASHSEED=0"

REM O irace executa este wrapper com cwd = execDir da campanha, e o `cd` abaixo
REM troca isso pela raiz do projeto. Guarda o execDir antes, para que o
REM target_runner.py grave o avisos_orcamento.log ao lado do irace.Rdata.
if not defined TT_IRACE_EXECDIR set "TT_IRACE_EXECDIR=%CD%"

cd /d "%RAIZ%"

"%TT_PYTHON%" "%AQUI%target_runner.py" ^
    --solver "%TT_IRACE_SOLVER%" ^
    --iters "%TT_IRACE_ITERS%" ^
    --tempo-max-s "%TT_IRACE_TEMPO_MAX_S%" ^
    --construtivo "%TT_IRACE_CONSTRUTIVO%" ^
    --selecao-operador "%TT_IRACE_SELECAO%" ^
    %* ^
    --destroy-limit-decrescente "%TT_DESTROY_LIMIT_DECRESCENTE%" ^
    --penalidade-adaptativa "%TT_PENALIDADE_ADAPTATIVA%" ^
    --selecao-reativa-b "%TT_IRACE_SELECAO_REATIVA_B%" ^
    --temperatura-inicial-modo "%TT_IRACE_TEMPERATURA_MODO%"

exit /b %ERRORLEVEL%
