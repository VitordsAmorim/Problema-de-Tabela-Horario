@echo off
setlocal
pushd "%~dp0..\.." || exit /b 1
set "PYTHONHASHSEED=0"
set "PYTHONUTF8=1"
".venv\Scripts\python.exe" scripts\manutencao\teste_rapido.py --problema itc --algoritmo alns --categoria metodos_itc --finalidade sanidade -- python -m pytest -q -s tests/itc2007/test_metodos_toy.py
set "resultado=%errorlevel%"
popd
exit /b %resultado%
