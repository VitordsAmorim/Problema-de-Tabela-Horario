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
REM   TT_IRACE_TEMPO_MAX_S orcamento por rodada, em s  (default: 60)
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
if not defined TT_IRACE_TEMPO_MAX_S set "TT_IRACE_TEMPO_MAX_S=60"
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

REM No Windows o executavel da venv e `python`; `python3` costuma ser o stub da
REM Microsoft Store, que abre a loja em vez de rodar.
if not defined TT_PYTHON            set "TT_PYTHON=python"

cd /d "%RAIZ%"

"%TT_PYTHON%" "%AQUI%target_runner.py" ^
    --solver "%TT_IRACE_SOLVER%" ^
    --tempo-max-s "%TT_IRACE_TEMPO_MAX_S%" ^
    --construtivo "%TT_IRACE_CONSTRUTIVO%" ^
    --selecao-operador "%TT_IRACE_SELECAO%" ^
    %* ^
    --destroy-limit-decrescente "%TT_DESTROY_LIMIT_DECRESCENTE%" ^
    --penalidade-adaptativa "%TT_PENALIDADE_ADAPTATIVA%"

exit /b %ERRORLEVEL%
