@echo off
setlocal DisableDelayedExpansion
title UFES - ALNS e BRKGA API - VIX - 5 dias por metodo
set "opcaoPerfil="
if /i "%~1"=="--brkga-uma-chave" (
    title UFES - BRKGA API com uma chave - VIX
    set "opcaoPerfil=--config config/ufes/irace_brkga_uma_chave_vix.json"
    shift /1
)
set "resultadoSequencia=1"
set "etapaSequencia="
if "%~1"=="" set "etapaSequencia=executar"
for %%E in (conferir executar status) do if /i "%~1"=="%%E" set "etapaSequencia=%%E"
if not defined etapaSequencia (
    echo Uso: %~nx0 [conferir^|executar^|status] [caminho do Rscript.exe]
    set "resultadoSequencia=2"
    goto finalizar
)

pushd "%~dp0..\.."
if errorlevel 1 goto finalizar
set "raizSequencia=%CD%"
set "pythonSequencia=%raizSequencia%\.venv\Scripts\python.exe"
if not exist "%pythonSequencia%" (
    echo Prepare a .venv Python 3.11.9; consulte docs/EXECUCAO_WINDOWS.md.
    goto retornar
)
set "rscriptSequencia=%ProgramFiles%\R\R-4.6.1\bin\Rscript.exe"
if not "%~2"=="" set "rscriptSequencia=%~2"

rem Definir antes de abrir o Python; nao depende de ativacao nem de outro PowerShell.
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%raizSequencia%"
set "TIMETABLE_REPOSITORIO=%raizSequencia%"
set "TIMETABLE_CODIGO_JSON="
set "TIMETABLE_JOB_SEQUENCIA="
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
set "NUMEXPR_NUM_THREADS=1"
where.exe g++ >nul 2>&1
if errorlevel 1 if exist "C:\Strawberry\c\bin\g++.exe" set "PATH=C:\Strawberry\c\bin;%PATH%"

if "%etapaSequencia%"=="executar" (
    echo Este arquivo inicia ou retoma a sequencia na VIXNBK235659 dedicada.
    echo Mantenha o computador conectado a tomada e a janela aberta.
    echo O coordenador impedira a suspensao automatica durante a coleta.
    echo.
)
"%pythonSequencia%" -B -m timetable.experiments.irace_sequencia %etapaSequencia% ^
    --rscript "%rscriptSequencia%" %opcaoPerfil%
set "resultadoSequencia=%ERRORLEVEL%"
if "%resultadoSequencia%"=="0" if "%etapaSequencia%"=="executar" echo Sequencia concluida.

:retornar
popd
:finalizar
if not "%resultadoSequencia%"=="0" echo Sequencia interrompida. Leia o erro acima.
if "%~1"=="" pause
exit /b %resultadoSequencia%
