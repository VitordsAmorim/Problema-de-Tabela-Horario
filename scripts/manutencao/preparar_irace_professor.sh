#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )) || [[ $# == 1 && $1 != --docker ]]; then
    echo "Uso: bash preparar_irace_professor.sh [--docker]" >&2
    exit 2
fi
cd -- "$(dirname -- "$0")/../.."
. /etc/os-release
if [[ "$ID" != ubuntu || "$(dpkg --print-architecture)" != amd64 ]]; then
    echo "Use Ubuntu x86_64 para este preparo." >&2
    exit 1
fi

python_venv=.venv/bin/python
if [[ -e .venv && ! -x "$python_venv" ]]; then
    echo "A .venv existente não tem um Python Ubuntu. Use outro checkout." >&2
    exit 1
fi
apt=(env DEBIAN_FRONTEND=noninteractive apt-get)
if (( EUID != 0 )); then
    if ! command -v sudo >/dev/null; then
        echo "O preparo precisa de root ou sudo para instalar os pacotes do Ubuntu." >&2
        exit 1
    fi
    apt=(sudo "${apt[@]}")
fi
"${apt[@]}" update
"${apt[@]}" install -y ca-certificates curl build-essential gfortran python3-venv tini
temporario=$(mktemp -d)
trap 'rm -rf -- "$temporario"' EXIT
if [[ ! -x "$python_venv" ]]; then
    python3 -m venv "$temporario/uv"
    "$temporario/uv/bin/python" -m pip install uv
    UV_PYTHON_INSTALL_DIR="$PWD/.cache/irace-professor/python" \
        "$temporario/uv/bin/uv" venv --managed-python --python cpython@3.11.9 --seed .venv
fi
"$python_venv" - <<'PYTHON'
import platform
if platform.python_version() != "3.11.9" or platform.python_implementation() != "CPython":
    raise SystemExit("A .venv precisa de CPython 3.11.9. Use outro checkout.")
PYTHON

rscript_posit=/opt/R/4.6.1/bin/Rscript
rscript=${TT_RSCRIPT:-$rscript_posit}
if [[ ! -x "$rscript" && -z "${TT_RSCRIPT:-}" ]]; then
    if command -v Rscript >/dev/null && Rscript --vanilla -e 'stopifnot(getRversion() == "4.6.1")' 2>/dev/null; then
        rscript=$(command -v Rscript)
    else
        case "$VERSION_ID" in
            22.04|24.04|26.04) ;;
            *) echo "Instale R 4.6.1 e defina TT_RSCRIPT neste Ubuntu." >&2; exit 1 ;;
        esac
        pacote=r-4.6.1_1_amd64.deb
        curl --fail --location --retry 2 --output "$temporario/$pacote" \
            "https://cdn.posit.co/r/ubuntu-${VERSION_ID/./}/pkgs/$pacote"
        "${apt[@]}" install -y "$temporario/$pacote"
    fi
fi
export TT_RSCRIPT="$rscript"
export R_LIBS_USER="$PWD/.venv/R-library"
"$TT_RSCRIPT" --vanilla scripts/manutencao/instalar_irace_professor.R
"$python_venv" -m pip install -r requirements-lock.txt
"$python_venv" -m pip install --no-deps -e .
"$python_venv" -m pip check
if [[ ${1:-} == --docker ]]; then
    bash scripts/experimentos/irace_professor_ufes.sh conferir --docker
else
    python3 scripts/experimentos/rodar_irace.py conferir
fi
