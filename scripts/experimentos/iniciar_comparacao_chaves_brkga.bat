@echo off
setlocal
set "checkoutChaves=%USERPROFILE%\.codex\worktrees\brkga-coleta\Problema-de-Tabela-Horario"
set "lancadorChaves=%checkoutChaves%\scripts\experimentos\iniciar_comparacao_chaves_brkga.bat"
if not exist "%lancadorChaves%" (
    echo Checkout da coleta ausente:
    echo %checkoutChaves%
    pause
    exit /b 1
)
echo Usando o checkout isolado da coleta:
echo %checkoutChaves%
call "%lancadorChaves%" %*
exit /b %ERRORLEVEL%
