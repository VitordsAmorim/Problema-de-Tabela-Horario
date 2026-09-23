# Leitura sem executar target-runner: elites finais e sementes reservadas pelo racing.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1)
suppressPackageStartupMessages(library(irace))
load(args[1])
ids <- tail(iraceResults$allElites, 1)[[1]]
elites <- iraceResults$allConfigurations
elites <- elites[match(ids, elites$.ID.), , drop = FALSE]
stopifnot(nrow(elites) > 0, !anyNA(elites$.ID.))
limpas <- removeConfigurationsMetaData(elites)
limpas$.ID. <- elites$.ID.
seeds <- iraceResults$state$instances_log$seed
stopifnot(length(seeds) > 0, !anyNA(seeds))
cat("SEMENTES=", paste(unique(seeds), collapse = ","), "\n", sep = "")
write.csv(limpas, stdout(), row.names = FALSE)
