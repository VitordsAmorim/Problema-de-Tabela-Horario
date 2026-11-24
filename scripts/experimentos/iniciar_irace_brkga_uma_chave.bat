@echo off
setlocal DisableDelayedExpansion
call "%~dp0iniciar_irace_ufes_5dias.bat" --brkga-uma-chave %*
exit /b %errorlevel%
