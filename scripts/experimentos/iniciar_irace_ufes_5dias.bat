@echo off
setlocal
title UFES - ALNS e BRKGA API - VIX - 5 dias por metodo
echo Este arquivo inicia ou retoma a sequencia na VIXNBK235659 dedicada.
echo Mantenha o computador conectado a tomada e a janela aberta.
echo A suspensao automatica fica bloqueada durante a execucao.
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0irace_ufes_5dias.ps1" -Etapa Executar
set "resultadoSequencia=%ERRORLEVEL%"
echo.
if "%resultadoSequencia%"=="0" (echo Sequencia concluida.) else (echo Sequencia interrompida. Leia o erro acima.)
pause
exit /b %resultadoSequencia%
