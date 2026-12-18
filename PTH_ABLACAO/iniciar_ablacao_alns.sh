#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONHASHSEED=0 PYTHONUTF8=1 PYTHONPATH=
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python=${PYTHON_ABLACAO:-python3.11}
if [ -x .venv/bin/python ]; then python=.venv/bin/python; fi
if [ "${1:-}" = testar ]; then exec "$python" -B -S -u -X utf8 verificar.py; fi
exec "$python" -B -S -u -X utf8 campanha.py "${1:-}"
