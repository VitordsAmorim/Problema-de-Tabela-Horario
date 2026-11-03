# Somente leitura: exporta o log e a genealogia sem executar target-runner.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
e <- new.env()
load(args[1], envir = e)
x <- e$iraceResults
stopifnot(is.character(x$state$completed), nzchar(x$state$completed))
log <- as.data.frame(x$state$experiment_log)
casos <- as.data.frame(x$state$instances_log)
log$seed <- casos$seed[log$instance]
log$instance_id <- casos$instanceID[log$instance]
log$instancia <- basename(x$scenario$instances[log$instance_id])
stopifnot(!anyNA(log$seed), !anyNA(log$instancia))
write.csv(log, file.path(args[2], "avaliacoes.csv"), row.names = FALSE)
write.csv(x$allConfigurations, file.path(args[2], "configuracoes.csv"), row.names = FALSE)
elites <- do.call(rbind, lapply(seq_along(x$allElites), function(i) {
  data.frame(iteration = i, posicao = seq_along(x$allElites[[i]]),
             configuration = x$allElites[[i]])
}))
write.csv(elites, file.path(args[2], "elites.csv"), row.names = FALSE)
meta <- data.frame(
  irace_version = paste(x$irace_version, collapse = "."), seed = x$scenario$seed,
  max_experiments = x$scenario$maxExperiments, parallel = x$scenario$parallel,
  wallclock_s = unname(x$state$elapsed["wallclock"])
)
write.csv(meta, file.path(args[2], "meta.csv"), row.names = FALSE)
