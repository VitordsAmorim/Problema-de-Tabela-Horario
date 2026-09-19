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
#     bash tuning/irace/bin/run_irace.sh <cenario> [teto_tempo_s] [parallel]
#
# ORCAMENTO EM ITERACOES (2026-09-01): o orcamento por avaliacao e
# TT_IRACE_ITERS (740 no cenário novo; 200 nos anteriores). O 2o argumento
# passou a ser apenas o TETO DE SEGURANCA em segundos. Motivo e medicao no
# cabecalho de tuning/irace/target_runner.py.
#     TT_IRACE_ITERS=150 bash tuning/irace/bin/run_irace.sh alns_proposto 600 6
#
# Exemplos:
#     TT_IRACE_ITERS=740 bash tuning/irace/bin/run_irace.sh alns_proposto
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

# Uso local com 740 e quatro instâncias; 1480 permanece como cenário explícito.
# O cenário alns_reativo_740 sem sufixo conserva o protocolo histórico.
CENARIO="${1:-alns_reativo_740_4inst}"
ARG2="${2:-}"
# PARALELISMO: vazio = NAO INFORMADO, e o valor vem do scenario.txt.
# Corrigido em 2026-09-04, mesmo motivo do run_irace.ps1: a linha de comando
# sobrepoe o arquivo de cenario no irace, e o default de 4 fazia a campanha
# rodar com 4 processos com o scenario.txt pedindo 6.
PARALLEL="${3:-}"

# Ver o cabecalho de tuning/irace/target-runner: reprodutibilidade, nao SNR.
export PYTHONHASHSEED="${PYTHONHASHSEED:-0}"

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
# ORCAMENTO: aqui a variavel de ambiente E a interface (nao ha flag), entao o
# valor herdado vale de proposito. Mas o valor efetivo vai ECOADO abaixo e para
# o manifesto, porque um valor esquecido na sessao produziu campanha com
# orcamento errado em 31/08/2026 (ver run_irace.ps1).
# ORCAMENTO 200 ITERACOES E TETO 2400 s (decisao de 2026-09-03). Motivo e aritmetica no bloco de orcamento do scenario.txt.
export TT_PYTHON="${TT_PYTHON:-python3}"
PROTOCOLO="${RAIZ}/tuning/irace/scenarios/${CENARIO}/protocolo.toml"
ITERS_PADRAO=200
if [[ -f "${PROTOCOLO}" ]]; then
    export TT_IRACE_PROTOCOLO="${PROTOCOLO}"
    ITERS_PADRAO=$("${TT_PYTHON}" -c "import sys,tomllib; print(tomllib.load(open(sys.argv[1],'rb'))['iters'])" "${PROTOCOLO}")
else
    unset TT_IRACE_PROTOCOLO
fi
if [[ "${ARG2}" == "--check" ]]; then ITERS_PADRAO=2; fi
export TT_IRACE_ITERS="${TT_IRACE_ITERS:-${ITERS_PADRAO}}"
export TT_IRACE_TEMPO_MAX_S="${TT_IRACE_TEMPO_MAX_S:-2400}"
echo ">> orcamento: iters=${TT_IRACE_ITERS}, teto_tempo_s=${TT_IRACE_TEMPO_MAX_S}"
export TT_IRACE_CONSTRUTIVO="${TT_IRACE_CONSTRUTIVO:-fo_gulosa_cpp}"
export TT_PYTHON="${TT_PYTHON:-python3}"

# Wrapper que o irace chama a cada avaliacao. No Linux e o script bash; no
# Windows e o .bat (ver bin/run_irace.ps1). Passado por linha de comando para
# nao depender de qual dos dois o scenario.txt declara.
TARGET_RUNNER="${TT_TARGET_RUNNER:-tuning/irace/target-runner}"
if [[ ! -x "${TARGET_RUNNER}" && ! -f "${TARGET_RUNNER}" ]]; then
    echo "target-runner inexistente: ${TARGET_RUNNER}" >&2
    exit 1
fi

freeze_pesos() {
    export TT_IRACE_PESOS_SOFT="${RAIZ}/$1/pesos_soft.toml"
    TT_IRACE_PESOS_SHA256=$("${TT_PYTHON}" -m timetable.experiments.congelar_pesos "${TT_IRACE_PESOS_SOFT}")
    export TT_IRACE_PESOS_SHA256
}

# ── Modo --check: valida cenario, parametros e o target-runner ───────────────
if [[ "${ARG2}" == "--check" ]]; then
    echo ">> irace --check (${CENARIO})"
    # As tres flags sao obrigatorias, nao cosmeticas: no irace 4.x o execDir do
    # scenario.txt e resolvido a partir do diretorio DO CENARIO, e sem
    # --exec-dir o --check aborta com "execution directory does not exist"; o
    # --log-file leva SO o nome (ele e relativo ao execDir); e o --target-runner
    # tem de ser passado porque no Windows o wrapper e o .bat.
    "${TT_PYTHON}" -m timetable.experiments.verificar_irace \
          --cenario "${SCENARIO_FILE}" --runner "${TARGET_RUNNER}" \
          --parallel "${PARALLEL:-0}"
    exit $?
fi

[[ -n "${ARG2}" ]] && export TT_IRACE_TEMPO_MAX_S="${ARG2}"

CAMPANHA="${TT_IRACE_CAMPANHA:-}"
RODADAS="${TT_IRACE_RODADAS:-1}"
if [[ -n "${TT_IRACE_CAMPANHA:-}" ]]; then RODADAS="${TT_IRACE_RODADAS:-3}"; fi
EXTRA=()
if [[ -n "$CAMPANHA" ]]; then EXTRA+=(--campanha "$CAMPANHA"); else EXTRA+=(--teste); fi
[[ "${TT_IRACE_PREPARAR:-0}" == 1 ]] && EXTRA+=(--preparar)
[[ -n "${TT_IRACE_RECUPERAR:-}" ]] && EXTRA+=(--recuperar "$TT_IRACE_RECUPERAR")
exec "${TT_PYTHON}" -m timetable.experiments.irace_campanha \
    --cenario "$CENARIO" --rscript "${TT_RSCRIPT:-Rscript}" \
    --rodada "${TT_IRACE_RODADA:-1}" --rodadas "$RODADAS" --seed "${TT_IRACE_SEED:-0}" \
    --iters "$TT_IRACE_ITERS" --tempo "$TT_IRACE_TEMPO_MAX_S" \
    --parallel "${PARALLEL:-0}" --max-experiments "${TT_IRACE_MAX_EXPERIMENTS:-0}" \
    "${EXTRA[@]}"
