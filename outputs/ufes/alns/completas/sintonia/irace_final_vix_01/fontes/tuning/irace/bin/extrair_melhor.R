# =============================================================================
# tuning/irace/bin/extrair_melhor.R
#
# Extrai de um irace.Rdata:
#   - melhores_configuracoes.csv : elites FINAIS (1 linha por configuracao)
#   - desempenho_teste.csv       : custo de cada elite em cada instancia de TESTE
#   - resumo.txt                 : sumario textual do irace
#
# O CSV das melhores e a entrada do aplicar_config.py, que gera o TOML.
#
# Uso:
#     Rscript tuning/irace/bin/extrair_melhor.R <caminho/irace.Rdata> [dir_saida]
#
# REVISAO 2026-08-31 (irace 4.4.3): a versao anterior usava
# `configurations2df()`, que NAO existe nesta versao do pacote, e lia as elites
# de `iraceResults$iterationElites`, que devolveu um conjunto que nao coincide
# com as elites finais do log. Passou a usar `getFinalElites()` com fallback, e
# monta as linhas de comando lendo os switches do proprio parameters.txt, sem
# depender de API interna do irace. Os campos de `iraceResults$state` sao
# resolvidos por tentativa, e os nomes disponiveis vao para o resumo.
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

# ---- Elites FINAIS ----------------------------------------------------------
# getFinalElites(n = 0) devolve todas as elites da ultima iteracao, na ordem
# do ranking. Se a funcao nao existir na versao instalada, cai no filtro por
# allElites da ultima iteracao, e so entao em iterationElites.
elites <- NULL
origem_elites <- NA_character_
if (exists("getFinalElites")) {
  elites <- try(getFinalElites(iraceResults = iraceResults, n = 0), silent = TRUE)
  if (inherits(elites, "try-error")) elites <- NULL else origem_elites <- "getFinalElites"
}
if (is.null(elites) && !is.null(iraceResults$allElites)) {
  ids <- iraceResults$allElites[[length(iraceResults$allElites)]]
  elites <- iraceResults$allConfigurations[
    iraceResults$allConfigurations$.ID. %in% ids, , drop = FALSE
  ]
  origem_elites <- "allElites[ultima iteracao]"
}
if (is.null(elites)) {
  ids <- iraceResults$iterationElites
  elites <- iraceResults$allConfigurations[
    iraceResults$allConfigurations$.ID. %in% ids, , drop = FALSE
  ]
  origem_elites <- "iterationElites (FALLBACK: confira contra o log)"
}

# ORDEM DO RANKING. Verificado em 2026-08-31 com irace 4.4.3: `getFinalElites`
# devolveu as elites em ordem CRESCENTE DE ID (45, 56, 60, 63, 65), e nao na
# ordem do racing que o log reporta (45, 63, 60, 56, 65). Como o
# `aplicar_config.py` seleciona a elite por INDICE de linha (--linha), servir o
# CSV fora de ordem faria `--linha 1` pegar a 4a colocada achando que e a 2a.
# Reordena pelo vetor de IDs da ultima iteracao de `allElites`, que preserva o
# ranking.
if (!is.null(iraceResults$allElites)) {
  ordem_rank <- iraceResults$allElites[[length(iraceResults$allElites)]]
  pos <- match(ordem_rank, elites$.ID.)
  pos <- pos[!is.na(pos)]
  if (length(pos) == nrow(elites)) {
    elites <- elites[pos, , drop = FALSE]
  } else {
    message("AVISO: nao foi possivel reordenar as elites pelo ranking; ",
            "o CSV sai na ordem devolvida por getFinalElites.")
  }
}

elites_limpo <- removeConfigurationsMetaData(elites)
elites_limpo$.ID. <- elites$.ID.

utils::write.csv(
  elites_limpo,
  file.path(saida, "melhores_configuracoes.csv"),
  row.names = FALSE, na = "NA"
)

# ---- Desempenho no conjunto de TESTE ----------------------------------------
# As colunas do irace vem como IDs de configuracao e as linhas como "1t","2t".
# Traduz as linhas para o caminho da instancia quando o cenario o registra.
if (!is.null(iraceResults$testing) && !is.null(iraceResults$testing$experiments)) {
  exp_teste <- iraceResults$testing$experiments
  inst <- iraceResults$scenario$testInstances
  if (!is.null(inst) && length(inst) == nrow(exp_teste)) {
    rownames(exp_teste) <- inst
  }
  utils::write.csv(
    exp_teste,
    file.path(saida, "desempenho_teste.csv"),
    row.names = TRUE, na = "NA"
  )
} else {
  message("AVISO: sem resultados de teste no Rdata. ",
          "Confira testNbElites/testInstancesFile no scenario.txt.")
}

# ---- Linhas de comando, montadas a partir do parameters.txt -----------------
# Nao usa API do irace de proposito: `configurations2df` nao existe em 4.4.3 e
# o nome equivalente muda entre versoes.
linhas_cmd <- function(df, param_file) {
  if (is.null(param_file) || !file.exists(param_file)) {
    return("(parameters.txt nao localizado: linhas de comando nao montadas)")
  }
  txt <- readLines(param_file, warn = FALSE)
  m <- regmatches(txt, regexec('^\\s*(\\w+)\\s+"([^"]+)"', txt))
  switches <- list()
  for (x in m) if (length(x) == 3) switches[[x[2]]] <- trimws(x[3])
  out <- character(0)
  for (i in seq_len(nrow(df))) {
    partes <- character(0)
    for (nome in names(df)) {
      if (nome == ".ID.") next
      v <- df[i, nome]
      if (is.na(v)) next
      sw <- switches[[nome]]
      if (is.null(sw)) next
      # digits = 15 evita o corte em 7 digitos significativos do format() default,
      # que reescrevia 1899.137657 como 1899.138.
      partes <- c(partes, sw, format(v, trim = TRUE, digits = 15))
    }
    out <- c(out, paste(c(df[i, ".ID."], partes), collapse = " "))
  }
  out
}

param_file <- iraceResults$scenario$parameterFile

# ---- Resumo textual ---------------------------------------------------------
con <- file(file.path(saida, "resumo.txt"), open = "wt")
sink(con)
on.exit({ sink(); close(con) }, add = TRUE)

cat("Arquivo:", arquivo, "\n")
cat("Extraido em:", format(Sys.time(), "%Y-%m-%d %H:%M:%S"), "\n")
cat("irace:", as.character(utils::packageVersion("irace")),
    "| R:", as.character(getRversion()), "\n")
cat("Origem das elites:", origem_elites, "\n\n")

cat("Campos disponiveis em iraceResults$state:\n")
cat("  ", paste(names(iraceResults$state), collapse = ", "), "\n\n")

# irace 4.x: `state` e um objeto R6 e nao expoe mais `experimentsUsedSoFar`
# nem `nbIterations`. Os dois numeros saem do `experiment_log`, que registra
# uma linha por (iteracao, instancia, configuracao) executada.
log_exp <- iraceResults$state$experiment_log
if (!is.null(log_exp) && is.data.frame(log_exp)) {
  cat("Experimentos usados:", nrow(log_exp), " [nrow(state$experiment_log)]\n")
  if ("iteration" %in% names(log_exp)) {
    cat("Iteracoes:", max(log_exp$iteration), " [max(state$experiment_log$iteration)]\n")
  } else {
    cat("Iteracoes: (coluna 'iteration' ausente; colunas: ",
        paste(names(log_exp), collapse = ", "), ")\n")
  }
} else {
  cat("Experimentos usados: (state$experiment_log ausente)\n")
  cat("Iteracoes: (state$experiment_log ausente)\n")
}
if (!is.null(iraceResults$state$timeUsed)) {
  cat("Tempo de target-runner (s):", iraceResults$state$timeUsed, "\n")
}
cat("\n")

cat("== Elites finais ==\n")
print(elites_limpo)
cat("\n== Elites finais (linhas de comando; o 1o numero e o ID) ==\n")
cat(linhas_cmd(elites_limpo, param_file), sep = "\n")
cat("\n")

sink()
close(con)
on.exit()

cat("OK - arquivos escritos em:", saida, "\n")
