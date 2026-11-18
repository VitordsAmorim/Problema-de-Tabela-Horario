# Irace ITC independente dos cenários e target UFES. Um Rdata por rodada.
args <- commandArgs(trailingOnly = TRUE)
pasta <- normalizePath(args[1], winslash = "/", mustWork = TRUE)
python <- normalizePath(args[2], winslash = "/", mustWork = TRUE)
raiz <- normalizePath(args[3], winslash = "/", mustWork = TRUE)
setwd(pasta)
if (as.character(packageVersion("irace")) != "4.4.3") stop("Exige irace 4.4.3")
contador <- 0L
nomes <- c("destroy_fracao_max", "destroy_kappa", "regret_k", "ruido",
           "selecao_reativa_delta", "fracao_piora_inicial", "razao_declinio",
           "penalidade_nao_alocada")
# Avalia uma configuracao ITC e reserva stdout exclusivamente ao custo do irace.
target <- function(experiment, scenario) {
  contador <<- contador + 1L
  comando <- c(file.path(raiz, "tuning/irace/itc2007/target.py"),
               "--pasta", pasta, "--instancia", experiment$instance,
               "--seed", experiment$seed, "--run-id", sprintf("irace_%05d", contador))
  for (nome in nomes) {
    comando <- c(comando, paste0("--", gsub("_", "-", nome)),
                 format(experiment$configuration[[nome]], scientific = FALSE, trim = TRUE))
  }
  saida <- system2(python, shQuote(comando), stdout = TRUE,
                   stderr = file.path(pasta, "target_stderr.log"))
  status <- attr(saida, "status")
  if (!is.null(status) && status != 0) stop(paste("Target ITC falhou:", paste(saida, collapse=" ")))
  custo <- suppressWarnings(as.numeric(saida))
  if (length(custo) != 1 || !is.finite(custo)) stop("Saída inválida do target ITC")
  list(cost = custo)
}
scenario <- list(
  parameters = irace::readParameters(file.path(raiz, "tuning/irace/itc2007/parameters.txt")),
  configurationsFile = file.path(raiz, "tuning/irace/itc2007/default.txt"),
  targetRunner = target, instances = readLines(file.path(pasta, "treino.txt")),
  maxExperiments = as.integer(args[4]), seed = as.integer(args[5]),
  logFile = file.path(pasta, "irace.Rdata"), execDir = pasta,
  nbIterations = 2L, nbConfigurations = 6L, minNbSurvival = 2L, mu = 2L,
  firstTest = 7L, eachTest = 1L, blockSize = 1L, sampleInstances = TRUE,
  testNbElites = 0L, testIterationElites = FALSE, parallel = 1L,
  capping = FALSE, deterministic = FALSE, debugLevel = 1L
)
invisible(irace::irace(scenario))
# irace() retorna configurações; o Rdata completo já foi salvo em logFile.
elite <- irace::getFinalElites(file.path(pasta, "irace.Rdata"), n = 1)
write.csv(elite[, nomes, drop = FALSE], file.path(pasta, "elite.csv"), row.names = FALSE)
