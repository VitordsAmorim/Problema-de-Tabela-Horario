@echo off
setlocal
title Comparacao BRKGA UFES - uma e duas chaves
echo Comparacao BRKGA UFES - 240 execucoes, aproximadamente 8 horas.
echo O perfil da maquina e a pasta de resultados sao detectados automaticamente.
echo.
if "%~1"=="" (
    powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0comparacao_chaves_brkga.ps1" -Etapa Completo
) else (
    powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0comparacao_chaves_brkga.ps1" %*
)
set "codigoChaves=%ERRORLEVEL%"
echo.
if not "%codigoChaves%"=="0" (
    echo O fluxo parou com erro. Leia a mensagem acima.
    echo Se houver alteracoes Git pendentes, prepare uma revisao experimental limpa.
) else (
    echo Etapa concluida. Consulte a pasta indicada acima.
)
echo.
pause
exit /b %codigoChaves%
