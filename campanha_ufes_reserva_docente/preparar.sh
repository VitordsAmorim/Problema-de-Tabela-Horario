#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ -f outputs/estado.json ]]; then
    echo "A campanha já tem um ambiente registrado. Consulte python3 rodar.py status." >&2
    exit 2
fi
mkdir -p .tmp
export UV_CACHE_DIR="$PWD/.tmp/uv-cache"
export PIP_CACHE_DIR="$PWD/.tmp/pip-cache"
if [[ ! -x .venv/bin/python ]]; then
    if command -v python3.11 >/dev/null && python3.11 -c 'import sys; assert sys.version_info[:3] == (3,11,9)' 2>/dev/null; then
        python3.11 -m venv .venv
    else
        python3 -m venv .tmp/preparo-python
        .tmp/preparo-python/bin/python -m pip install uv
        export UV_PYTHON_INSTALL_DIR="$PWD/.tmp/python"
        .tmp/preparo-python/bin/uv venv --managed-python --python cpython@3.11.9 --seed .venv
    fi
fi
.venv/bin/python -c 'import sys; assert sys.version_info[:3] == (3,11,9), sys.version'
.venv/bin/python -m pip install -r requirements-lock.txt -r config/ufes/requirements-cplex-lock.txt
.venv/bin/python -m pip check
if [[ -n ${CPLEX_STUDIO_DIR222:-} ]]; then
    .venv/bin/docplex config --upgrade "$CPLEX_STUDIO_DIR222"
fi
if [[ -x /opt/R/4.6.1/bin/Rscript ]]; then
    ln -sf /opt/R/4.6.1/bin/Rscript .venv/bin/Rscript
fi
export PATH="$PWD/.venv/bin:$PATH"
export R_LIBS_USER="$PWD/.venv/R-library"
Rscript --vanilla r/instalar_irace.R
.venv/bin/python -B rodar.py conferir
touch .venv/preparo_concluido
