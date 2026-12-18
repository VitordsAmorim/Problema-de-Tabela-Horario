#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export PATH="$PWD/.venv/bin:$PATH"
if [[ ! -f outputs/estado.json && ! -f .venv/preparo_concluido ]]; then
    bash preparar.sh
fi
exec .venv/bin/python -B rodar.py executar
