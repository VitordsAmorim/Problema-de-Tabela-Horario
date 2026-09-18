# Extrai observações e parâmetros; não executa o target-runner.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
env <- new.env()
load(args[1], envir = env)
x <- env$iraceResults
log <- as.data.frame(x$state$experiment_log)
instances <- as.data.frame(x$state$instances_log)
configs <- as.data.frame(x$allConfigurations)
stopifnot(nrow(log) > 0L, !anyDuplicated(configs$.ID.))
log$seed <- instances$seed[log$instance]
log$instancia <- basename(x$scenario$instances[instances$instanceID[log$instance]])
idx <- match(log$configuration, configs$.ID.)
stopifnot(!anyNA(idx), !anyNA(log$seed), !anyNA(log$instancia))
params <- configs[idx, !grepl("^\\.", names(configs)), drop = FALSE]
names(params) <- paste0("param__", names(params))
write.csv(cbind(log, params), args[2], row.names = FALSE, fileEncoding = "UTF-8")
