# Leitura sem executar target-runner: elites finais e sementes reservadas pelo racing.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1)
suppressPackageStartupMessages(library(irace))
load(args[1])
elites <- getFinalElites(iraceResults, n = 0)
stopifnot(nrow(elites) > 0, !anyNA(elites$.ID.))
limpas <- removeConfigurationsMetaData(elites)
limpas$.ID. <- elites$.ID.
seeds <- iraceResults$state$instances_log$seed
seeds <- unique(c(seeds, iraceResults$psrace_log$instances$seed))
stopifnot(length(seeds) > 0, !anyNA(seeds))
cat("SEMENTES=", paste(unique(seeds), collapse = ","), "\n", sep = "")
instancias <- unique(iraceResults$scenario$instances)
stopifnot(length(instancias) > 0, !anyNA(instancias))
cat("INSTANCIAS=", paste(instancias, collapse = "\t"), "\n", sep = "")
write.csv(limpas, stdout(), row.names = FALSE)
