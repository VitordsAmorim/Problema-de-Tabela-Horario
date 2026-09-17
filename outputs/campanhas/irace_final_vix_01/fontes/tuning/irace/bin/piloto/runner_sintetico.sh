#!/bin/bash
# Wrapper POSIX do target-runner sintetico (equivalente ao .bat).
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${TT_PYTHON:-python3}" "${AQUI}/runner_sintetico.py" "$@"
