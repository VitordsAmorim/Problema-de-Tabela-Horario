@echo off
setlocal DisableDelayedExpansion
if "%~2"=="" (
    echo Uso: %~nx0 conferir^|auditar-sementes^|executar "pasta com ufes.json e itc.json"
    exit /b 2
)
set "decisoes=%~f2"
pushd "%~dp0..\.." || exit /b 1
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
".venv\Scripts\python.exe" -B -u -m timetable.experiments.fila_iccsa "%~1" "%decisoes%"
set "resultado=%ERRORLEVEL%"
popd
exit /b %resultado%
