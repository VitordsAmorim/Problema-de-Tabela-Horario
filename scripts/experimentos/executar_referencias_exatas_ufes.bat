@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0..\.."
if errorlevel 1 exit /b 1
set "resultadoMilp=1"
if not exist ".venv\Scripts\python.exe" (
    echo Prepare a .venv Python 3.11.9 da raiz para executar os solvers.
    goto fim
)
set "PYTHONUTF8=1"
set "PYTHONHASHSEED=0"
set "PYTHONDONTWRITEBYTECODE=1"
set "TIMETABLE_REPOSITORIO=%CD%"
set "TIMETABLE_CODIGO_JSON="
set "TIMETABLE_CHECKOUT_REVISAO="
set "PYTHONPATH=%CD%"
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
set "NUMEXPR_NUM_THREADS=1"
".venv\Scripts\python.exe" -B scripts\experimentos\referencias_exatas_ufes.py %*
set "resultadoMilp=%ERRORLEVEL%"
:fim
popd
if "%~1"=="" pause
exit /b %resultadoMilp%
