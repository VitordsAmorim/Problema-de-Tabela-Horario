#!/bin/bash
# =============================================================================
# tuning/irace/bin/run_irace.sh
#
# Lanca uma campanha irace de forma reprodutivel:
#   - roda sempre a partir da RAIZ do projeto (caminhos do scenario.txt);
#   - cria o execDir e carimba a data/hora + commit do codigo;
#   - fixa via env o que nao pertence ao espaco de busca (solver, orcamento).
#
# Uso:
#     bash tuning/irace/bin/run_irace.sh <cenario> [tempo_max_s] [parallel]
#
# Exemplos:
#     bash tuning/irace/bin/run_irace.sh alns_proposto            # 60 s/rodada
#     bash tuning/irace/bin/run_irace.sh alns_proposto 120 8
#
# Cenarios ATIVOS ficam em tuning/irace/scenarios/. Os estacionados ficam em
# scenarios/_futuro/ e este script recusa roda-los (ver README de la).
#
# Antes de rodar a campanha inteira, valide o encanamento:
#     bash tuning/irace/bin/run_irace.sh alns_proposto --check
# =============================================================================
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(cd "${AQUI}/../../.." && pwd)"
cd "${RAIZ}"

CENARIO="${1:-alns_proposto}"
ARG2="${2:-}"
PARALLEL="${3:-4}"

SCENARIO_FILE="tuning/irace/scenarios/${CENARIO}/scenario.txt"
if [[ ! -f "${SCENARIO_FILE}" ]]; then
    # Cenario estacionado? Mensagem util em vez de "arquivo nao encontrado".
    if [[ -f "tuning/irace/scenarios/_futuro/${CENARIO}/scenario.txt" ]]; then
        echo "Cenario '${CENARIO}' esta ESTACIONADO em scenarios/_futuro/." >&2
        echo "Instrucoes de reativacao: tuning/irace/scenarios/_futuro/README.md" >&2
        exit 2
    fi
    echo "Cenario inexistente: ${SCENARIO_FILE}" >&2
    echo "Cenarios ativos: $(ls -1 tuning/irace/scenarios | grep -v '^_' | tr '\n' ' ')" >&2
    exit 1
fi

# ── Configuracao repassada ao target-runner via ambiente ─────────────────────
# O nome do cenario NEM SEMPRE e o nome do solver: cenarios auxiliares como
# "smoke_toy" sintonizam o alns_proposto. Mapeia explicitamente e cai no
# alns_proposto para qualquer cenario que nao seja um solver conhecido.
case "${CENARIO}" in
    alns_proposto|alns_sbpo) SOLVER_DO_CENARIO="${CENARIO}" ;;
    *)                       SOLVER_DO_CENARIO="alns_proposto" ;;
esac
export TT_IRACE_SOLVER="${TT_IRACE_SOLVER:-${SOLVER_DO_CENARIO}}"
export TT_IRACE_TEMPO_MAX_S="${TT_IRACE_TEMPO_MAX_S:-60}"
export TT_IRACE_CONSTRUTIVO="${TT_IRACE_CONSTRUTIVO:-fo_gulosa_cpp}"
export TT_PYTHON="${TT_PYTHON:-python3}"

# ── Modo --check: valida cenario, parametros e o target-runner ───────────────
if [[ "${ARG2}" == "--check" ]]; then
    mkdir -p "outputs/tuning/irace/${CENARIO}"
    echo ">> irace --check (${CENARIO})"
    irace --scenario "${SCENARIO_FILE}" --check
    exit $?
fi

[[ -n "${ARG2}" ]] && export TT_IRACE_TEMPO_MAX_S="${ARG2}"

# ── Diretorio de execucao carimbado (rastreabilidade experimental) ───────────
CARIMBO="$(date +%Y%m%d_%H%M%S)"
EXECDIR="outputs/tuning/irace/${CENARIO}/${CARIMBO}"
mkdir -p "${EXECDIR}"

# Manifesto do experimento — sem isto a campanha nao e reproduzivel.
{
    echo "cenario            = ${CENARIO}"
    echo "data_hora          = $(date -Iseconds)"
    echo "commit             = $(git rev-parse HEAD 2>/dev/null || echo 'sem-git')"
    echo "git_sujo           = $(git status --porcelain 2>/dev/null | wc -l) arquivo(s) modificado(s)"
    echo "tempo_max_s        = ${TT_IRACE_TEMPO_MAX_S}"
    echo "construtivo        = ${TT_IRACE_CONSTRUTIVO}"
    echo "parallel           = ${PARALLEL}"
    echo "python             = $(${TT_PYTHON} --version 2>&1)"
    echo "irace              = $(irace --version 2>&1 | head -1)"
    echo "host               = $(hostname)"
} > "${EXECDIR}/manifesto.txt"

echo ">> execDir: ${EXECDIR}"
cat "${EXECDIR}/manifesto.txt"
echo

irace --scenario "${SCENARIO_FILE}" \
      --exec-dir "${EXECDIR}" \
      --log-file "${EXECDIR}/irace.Rdata" \
      --parallel "${PARALLEL}" \
      2>&1 | tee "${EXECDIR}/irace.stdout.log"

echo
echo ">> Campanha concluida. Proximo passo — gerar o TOML da melhor config:"
echo "   python tuning/irace/aplicar_config.py ${EXECDIR}/irace.Rdata \\"
echo "       --solver ${CENARIO} --saida config/experimento_tuned_${CENARIO}.toml"
