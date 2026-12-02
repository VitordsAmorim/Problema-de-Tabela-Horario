@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "etapa=executar"
if not "%~1"=="" set "etapa=%~1"
if not "%~2"=="" goto uso
for %%E in (conferir executar status empacotar) do if /I "%etapa%"=="%%E" goto preparar
:uso
echo Uso: %~nx0 [conferir^|executar^|status^|empacotar]
exit /b 2

:preparar
pushd "%~dp0..\.." || exit /b 1
set "pythonProjeto=%CD%\.venv\Scripts\python.exe"
if exist "%pythonProjeto%" goto ambiente
echo Prepare a .venv na raiz seguindo a secao "Experimento de 14 dias na UFES" do README.
set "resultado=1"
goto finalizar

:ambiente
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%CD%"
set "TIMETABLE_REPOSITORIO=%CD%"
set "TIMETABLE_CODIGO_JSON="
set "TIMETABLE_CHECKOUT_REVISAO="
if exist "%CD%\.venv\R-library\" set "R_LIBS_USER=%CD%\.venv\R-library"
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
set "NUMEXPR_NUM_THREADS=1"
if not defined TT_RSCRIPT set "TT_RSCRIPT=%ProgramFiles%\R\R-4.6.1\bin\Rscript.exe"
if exist "C:\rtools45\x86_64-w64-mingw32.static.posix\bin\g++.exe" set "PATH=C:\rtools45\x86_64-w64-mingw32.static.posix\bin;%PATH%"
where.exe g++ >nul 2>&1
if errorlevel 1 if exist "C:\msys64\ucrt64\bin\g++.exe" set "PATH=C:\msys64\ucrt64\bin;%PATH%"
"%pythonProjeto%" -B -m timetable.experiments.irace_professor %etapa% --rscript "%TT_RSCRIPT%"
set "resultado=%ERRORLEVEL%"

:finalizar
popd
if "%~1"=="" pause
exit /b %resultado%
