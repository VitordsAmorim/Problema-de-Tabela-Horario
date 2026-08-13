# =============================================================================
# tuning/irace/bin/extrair_melhor.R
#
# Extrai de um irace.Rdata:
#   - melhores_configuracoes.csv : elites finais (1 linha por configuracao)
#   - desempenho_teste.csv       : custo de cada elite em cada instancia de TESTE
#   - resumo.txt                 : sumario textual do irace
#
# O CSV das melhores e a entrada do aplicar_config.py, que gera o TOML.
#
# Uso:
#     Rscript tuning/irace/bin/extrair_melhor.R <caminho/irace.Rdata> [dir_saida]
# =============================================================================

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 1) {
  stop("Uso: Rscript extrair_melhor.R <irace.Rdata> [dir_saida]")
}

arquivo <- args[1]
saida <- if (length(args) >= 2) args[2] else dirname(arquivo)

suppressPackageStartupMessages(library(irace))
load(arquivo)  # cria o objeto `iraceResults`

dir.create(saida, showWarnings = FALSE, recursive = TRUE)

# ── Elites finais, sem as colunas de metadados do irace ──────────────────────
ids_elite <- iraceResults$iterationElites
elites <- iraceResults$allConfigurations[
  iraceResults$allConfigurations$.ID. %in% ids_elite, , drop = FALSE
]
elites_limpo <- removeConfigurationsMetaData(elites)
elites_limpo$.ID. <- elites$.ID.

utils::write.csv(
  elites_limpo,
  file.path(saida, "melhores_configuracoes.csv"),
  row.names = FALSE, na = "NA"
)

# ── Desempenho no conjunto de TESTE (o que vai para a tabela da dissertacao) ─
if (!is.null(iraceResults$testing) && !is.null(iraceResults$testing$experiments)) {
  utils::write.csv(
    iraceResults$testing$experiments,
    file.path(saida, "desempenho_teste.csv"),
    row.names = TRUE, na = "NA"
  )
} else {
  message("AVISO: sem resultados de teste no Rdata. ",
          "Confira testNbElites/testInstancesFile no scenario.txt.")
}

# ── Resumo textual ───────────────────────────────────────────────────────────
sink(file.path(saida, "resumo.txt"))
cat("Arquivo:", arquivo, "\n")
cat("Extraido em:", format(Sys.time(), "%Y-%m-%d %H:%M:%S"), "\n\n")
cat("Experimentos usados:", iraceResults$state$experimentsUsedSoFar, "\n")
cat("Iteracoes:", iraceResults$state$nbIterations, "\n\n")
cat("== Melhores configuracoes (linhas de comando) ==\n")
print(configurations2df(elites_limpo))
sink()

cat("OK — arquivos escritos em:", saida, "\n")
