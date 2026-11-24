@echo off
setlocal DisableDelayedExpansion
title UFES - Comparacao CPLEX, HiGHS e GLPK
set "resultadoExatos=1"
pushd "%~dp0..\.."
if errorlevel 1 goto finalizar
set "raizExatos=%CD%"
set "pythonExatos=%raizExatos%\.venv\Scripts\python.exe"
if not exist "%pythonExatos%" (
    echo Prepare a .venv Python 3.11.9 da raiz antes de executar.
    goto retornar
)
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%raizExatos%"
set "TIMETABLE_REPOSITORIO=%raizExatos%"
set "TIMETABLE_CODIGO_JSON="
set "TIMETABLE_CHECKOUT_REVISAO="
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
set "NUMEXPR_NUM_THREADS=1"
echo CPLEX, HiGHS e GLPK em sequencia; uma thread; sem inicio MIP.
echo Padrao: Toy UFES completa, semente 7, ate 180 segundos por solver.
echo.
"%pythonExatos%" -B scripts\experimentos\comparar_exatos_ufes.py %*
set "resultadoExatos=%ERRORLEVEL%"
:retornar
popd
:finalizar
if not "%resultadoExatos%"=="0" echo Falha na comparacao. Confira a mensagem e os logs.
if "%~1"=="" pause
exit /b %resultadoExatos%
