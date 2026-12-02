#!/usr/bin/env bash
# O modo terminal usa Tini para supervisionar o grupo da campanha em primeiro plano.
set -euo pipefail

etapa=${1:-conferir}
modo=${2:-auto}
if (( $# > 2 )) || [[ ! "$etapa" =~ ^(conferir|executar|status|empacotar)$ ||
                      ! "$modo" =~ ^(auto|--terminal|--docker|--systemd)$ ]]; then
    echo "Uso: bash irace_professor_ufes.sh [conferir|executar|status|empacotar] [--terminal|--docker|--systemd]" >&2
    exit 2
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
raiz=$(pwd -P)
python="$raiz/.venv/bin/python"
if [[ ! -x "$python" ]]; then
    echo "Prepare a .venv conforme o roteiro do professor no README." >&2
    exit 1
fi

rscript=${TT_RSCRIPT:-Rscript}
if [[ -z ${TT_RSCRIPT:-} && -x /opt/R/4.6.1/bin/Rscript ]]; then
    rscript=/opt/R/4.6.1/bin/Rscript
fi
ambiente=(env -u TIMETABLE_JOB_SEQUENCIA -u TIMETABLE_CODIGO_JSON -u TIMETABLE_CHECKOUT_REVISAO
          -u TIMETABLE_PROFESSOR_TINI -u TIMETABLE_PROFESSOR_SYSTEMD
          "PATH=$PATH" "PYTHONPATH=$raiz" "TIMETABLE_REPOSITORIO=$raiz"
          PYTHONHASHSEED=0 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
          OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1)
if [[ -d "$raiz/.venv/R-library" ]]; then
    ambiente+=("R_LIBS_USER=$raiz/.venv/R-library")
elif [[ -n ${R_LIBS_USER:-} ]]; then
    ambiente+=("R_LIBS_USER=$R_LIBS_USER")
fi
comando=("$python" -B -m timetable.experiments.irace_professor "$etapa" --rscript "$rscript")
if [[ "$etapa" == status || "$etapa" == empacotar ]]; then
    exec "${ambiente[@]}" "${comando[@]}"
fi

if [[ "$modo" == --terminal || "$modo" == --docker ||
      ( "$modo" == auto && ( -e /.dockerenv || -e /run/.containerenv ) ) ]]; then
    if ! command -v tini >/dev/null; then
        echo "Instale tini com bash scripts/manutencao/preparar_irace_professor.sh." >&2
        exit 1
    fi
    exec tini -s -g -- "${ambiente[@]}" TIMETABLE_PROFESSOR_TINI=1 "${comando[@]}"
fi

unidade=()
if [[ "$etapa" == executar ]]; then unidade=(--unit=irace-professor-ufes.service); fi
exec systemd-run --user --collect --wait --pipe --quiet --same-dir --service-type=exec \
    --property=KillMode=control-group "${unidade[@]}" -- \
    /usr/bin/systemd-inhibit --what=sleep:idle --mode=block --why="Sintonia irace UFES" \
    "${ambiente[@]}" TIMETABLE_PROFESSOR_SYSTEMD=1 "${comando[@]}"
