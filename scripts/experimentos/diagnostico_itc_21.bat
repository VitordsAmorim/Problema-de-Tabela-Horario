@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
set "OMP_NUM_THREADS=1"
set "TIMETABLE_REPOSITORIO=%CD%"
if "%~1"=="" (
    ".venv\Scripts\python.exe" -u -m timetable.experiments.itc_lote conferir
) else (
    ".venv\Scripts\python.exe" -u -m timetable.experiments.itc_lote %*
)
set "resultado=%errorlevel%"
popd
exit /b %resultado%
