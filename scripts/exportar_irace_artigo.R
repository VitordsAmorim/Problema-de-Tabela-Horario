# Leitura do Rdata para figuras/tabelas do artigo; nao executa o algoritmo.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
suppressPackageStartupMessages(library(irace))
env <- new.env()
load(args[1], envir = env)
x <- env$iraceResults
ids <- tail(x$allElites, 1)[[1]]
elites <- getFinalElites(x, n = 0)
elites <- elites[match(ids, elites$.ID.), , drop = FALSE]
stopifnot(!anyNA(elites$.ID.))
log <- as.data.frame(x$state$experiment_log)
instances <- as.data.frame(x$state$instances_log)
log$seed <- instances$seed[log$instance]
log$instancia <- basename(x$scenario$instances[instances$instanceID[log$instance]])
write.csv(elites, file.path(args[2], "elites.csv"), row.names = FALSE)
write.csv(log, file.path(args[2], "avaliacoes.csv"), row.names = FALSE)
meta <- data.frame(
  irace_version = paste(x$irace_version, collapse = "."),
  estado = x$state$completed,
  configuracoes = nrow(x$allConfigurations), seed = x$scenario$seed,
  max_experiments = x$scenario$maxExperiments, test_type = x$scenario$testType
)
write.csv(meta, file.path(args[2], "meta.csv"), row.names = FALSE)
