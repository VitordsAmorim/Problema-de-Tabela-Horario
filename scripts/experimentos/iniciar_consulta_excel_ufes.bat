@echo off
setlocal
title Consulta visual ALNS UFES - r03_c374
pushd "%~dp0..\.."
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
echo Consulta visual: doze instancias UFES e Toy, uma semente por instancia.
echo Configuracao r03_c374, 180 segundos de busca ALNS por instancia.
echo Primeiro serao construidas novas iniciais, sem alterar as de producao.
echo A busca soma cerca de 39 minutos, alem da construcao e exportacao.
echo.
".venv\Scripts\python.exe" "scripts\experimentos\consulta_excel_ufes.py" %*
set "codigoConsulta=%ERRORLEVEL%"
echo.
if "%codigoConsulta%"=="0" (
    echo Consulta concluida. Os caminhos estao indicados acima.
) else (
    echo Consulta interrompida ou com erro. Consulte a mensagem acima.
    echo Evidencias parciais: outputs\ufes\alns\testes\falha
)
popd
echo.
pause
exit /b %codigoConsulta%
