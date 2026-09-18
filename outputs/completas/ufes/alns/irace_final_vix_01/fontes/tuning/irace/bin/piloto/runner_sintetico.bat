@echo off
REM =============================================================================
REM runner_sintetico.bat  -  wrapper Windows do target-runner sintetico.
REM Existe porque o Windows nao executa .py com shebang, mesma razao do
REM tuning/irace/target-runner.bat.
REM =============================================================================
setlocal
set "AQUI=%~dp0"
if not defined TT_PYTHON set "TT_PYTHON=python"
"%TT_PYTHON%" "%AQUI%runner_sintetico.py" %*
exit /b %ERRORLEVEL%
