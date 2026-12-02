@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0..\.." || exit /b 1
set "etapa=%~1"
if not defined etapa set "etapa=executar"
if not exist ".venv\Scripts\python.exe" (
    echo Prepare a .venv Python 3.11.9 conforme docs\EXECUCAO_WINDOWS.md.
    popd
    exit /b 1
)
set "PYTHONPATH=%CD%"
set "TIMETABLE_REPOSITORIO=%CD%"
set "TIMETABLE_CODIGO_JSON="
set "TIMETABLE_JOB_SEQUENCIA="
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
set "NUMEXPR_NUM_THREADS=1"
where.exe g++ >nul 2>&1
if errorlevel 1 if exist "C:\Strawberry\c\bin\g++.exe" set "PATH=C:\Strawberry\c\bin;%PATH%"
".venv\Scripts\python.exe" -B -u -m timetable.experiments.comparacao_vix_24h "%etapa%"
set "resultado=%ERRORLEVEL%"
popd
if "%~1"=="" pause
exit /b %resultado%
