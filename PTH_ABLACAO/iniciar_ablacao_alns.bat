@echo off
setlocal
set "REPOSITORIO_ABLACAO=%~f2"
if not defined REPOSITORIO_ABLACAO for %%D in ("%~dp0..") do set "REPOSITORIO_ABLACAO=%%~fD"
cd /d "%~dp0" || exit /b 1
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
set "PYTHONPATH="
set "OMP_NUM_THREADS=1"
set "OPENBLAS_NUM_THREADS=1"
set "MKL_NUM_THREADS=1"
where g++ >nul 2>&1
if errorlevel 1 if exist "C:\Strawberry\c\bin\g++.exe" set "PATH=C:\Strawberry\c\bin;%PATH%"
if not defined PYTHON_ABLACAO set "PYTHON_ABLACAO=%REPOSITORIO_ABLACAO%\.venv\Scripts\python.exe"
if not exist "%PYTHON_ABLACAO%" (
    echo Defina PYTHON_ABLACAO com o caminho do python.exe da .venv do projeto na VIX. 1>&2
    exit /b 2
)
if /I "%~1"=="testar" goto testar
for %%M in (aguardar completo retomar) do if /I "%~1"=="%%M" goto aguardar
"%PYTHON_ABLACAO%" -B -S -u -X utf8 campanha.py "%~1"
exit /b %errorlevel%

:aguardar
"%PYTHON_ABLACAO%" -B -S -u -X utf8 aguardar_fila_vix.py "%REPOSITORIO_ABLACAO%"
exit /b %errorlevel%

:testar
"%PYTHON_ABLACAO%" -B -S -u -X utf8 -m unittest -v verificar teste_fila_vix
if errorlevel 1 exit /b %errorlevel%
cd /d "%REPOSITORIO_ABLACAO%" || exit /b 1
"%PYTHON_ABLACAO%" -B -u -X utf8 "%~dp0teste_sementes_vix.py" -v
exit /b %errorlevel%
