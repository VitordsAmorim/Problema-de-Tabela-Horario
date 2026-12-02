@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0..\.." || exit /b 1
call :preparar
set "resultado=%ERRORLEVEL%"
popd
exit /b %resultado%

:preparar
set "py=.venv\Scripts\python.exe"
if exist "%py%" goto conferir_python
if exist ".venv" (
    echo A .venv existente nao tem um Python Windows. Use outro checkout para esta instalacao.
    exit /b 1
)
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links"
where.exe uv.exe >nul 2>&1
if errorlevel 1 (
    winget install --id astral-sh.uv --exact --source winget --scope user --accept-source-agreements --accept-package-agreements
    if errorlevel 1 exit /b 1
)
uv.exe venv --python cpython@3.11.9 --seed .venv || exit /b 1

:conferir_python
"%py%" -c "import platform,sys; sys.exit(0 if platform.python_version()=='3.11.9' and platform.python_implementation()=='CPython' and sys.maxsize>2**32 else 'A .venv precisa de CPython 3.11.9 x64. Use outro checkout.')" || exit /b 1
if defined TT_RSCRIPT if not exist "%TT_RSCRIPT%" (
    echo Confira o caminho de Rscript.exe definido em TT_RSCRIPT.
    exit /b 1
)
if not defined TT_RSCRIPT set "TT_RSCRIPT=%ProgramFiles%\R\R-4.6.1\bin\Rscript.exe"
set "cran=https://cloud.r-project.org/bin/windows"
if not exist "%TT_RSCRIPT%" (
    call :instalar "%cran%/base/old/4.6.1/R-4.6.1-win.exe" C5424C40CD70EF85765A55D2FF96BB602B5F30ED536938FF004F14DB5DB3C2DF "%ProgramFiles%\R\R-4.6.1"
    if errorlevel 1 exit /b 1
)
if not exist "C:\rtools45\x86_64-w64-mingw32.static.posix\bin\g++.exe" (
    call :instalar "%cran%/Rtools/rtools45/files/rtools45-6768-6492.exe" 614C7378150A012E70B16EDCFE5236DCEAD47F491F1F54203EA8D451C7743A75 "C:\rtools45"
    if errorlevel 1 exit /b 1
)
set "R_LIBS_USER=%CD%\.venv\R-library"
"%TT_RSCRIPT%" --vanilla scripts\manutencao\instalar_irace_professor.R || exit /b 1
"%py%" -m pip install -r requirements-lock.txt || exit /b 1
"%py%" -m pip install --no-deps -e . || exit /b 1
"%py%" -m pip check || exit /b 1
call scripts\experimentos\irace_professor_ufes.bat conferir
exit /b %ERRORLEVEL%

:instalar
set "instalador=%TEMP%\ufes-irace-%RANDOM%-%RANDOM%.exe"
echo Baixando %~1
curl.exe --fail --location --retry 2 --output "%instalador%" "%~1" || exit /b 1
certutil.exe -hashfile "%instalador%" SHA256 | findstr.exe /I /X "%~2" >nul
if errorlevel 1 (
    echo O SHA-256 do instalador diverge do publicado. Verifique o download.
    exit /b 1
)
start "" /wait "%instalador%" /ALLUSERS /VERYSILENT /SUPPRESSMSGBOXES /NORESTART "/DIR=%~3"
set "instalacao=%ERRORLEVEL%"
del "%instalador%"
exit /b %instalacao%
