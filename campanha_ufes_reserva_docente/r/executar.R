# Cada rodada tem seus próprios logs, sementes, elites e estado recuperável.
args <- commandArgs(trailingOnly = TRUE)
modo_check <- length(args) > 0L && identical(tail(args, 1L), "--check")
modo_orcamento <- identical(tail(args, 1L), "--conferir-orcamento")
if (modo_check || modo_orcamento) args <- head(args, -1L)
if (!length(args) %in% c(15L, 17L)) stop("Argumentos do executor inválidos")
pasta <- normalizePath(args[1], winslash = "/", mustWork = TRUE)
rodada <- normalizePath(args[2], winslash = "/", mustWork = TRUE)
# No Ubuntu, o executável de uma venv é um link. O target precisa iniciar pela venv.
if (!file.exists(args[3])) stop("Python do target ausente: ", args[3])
python <- file.path(normalizePath(dirname(args[3]), winslash = "/", mustWork = TRUE),
                    basename(args[3]))
raiz <- normalizePath(args[4], winslash = "/", mustWork = TRUE)
if (as.character(packageVersion("irace")) != "4.4.3") stop("Exige irace 4.4.3")
setwd(rodada)
target <- function(experiment, scenario) {
  d <- scenario$targetRunnerData
  cfg <- experiment$configuration
  nomes <- setdiff(names(cfg), c(".ID.", ".PARENT."))
  id <- paste(experiment$id_configuration, experiment$id_instance, experiment$seed, sep = "_")
  comando <- c(file.path(d$raiz, "alvo_irace.py"), d$pasta,
               d$rodada, id, experiment$instance, experiment$seed)
  for (nome in nomes) {
    if (!is.na(cfg[[nome]])) comando <- c(comando, nome, format(
      cfg[[nome]], scientific = FALSE, trim = TRUE, digits = 17))
  }
  saida <- system2(d$python, shQuote(comando), stdout = TRUE,
                   stderr = file.path(d$rodada, paste0("target_", id, ".log")))
  status <- attr(saida, "status")
  if (!is.null(status) && status != 0) stop(paste("Target falhou; consulte", id))
  valores <- suppressWarnings(as.numeric(saida))
  if (length(valores) != 2 || any(!is.finite(valores))) stop("Saída inválida do target")
  list(cost = valores[1], time = valores[2])
}
scenario <- list(
  parameters = irace::readParameters(file.path(rodada, "parameters.txt")),
  configurationsFile = file.path(rodada, "default.txt"),
  targetRunner = target,
  targetRunnerData = list(pasta = pasta, rodada = rodada, python = python, raiz = raiz),
  instances = readLines(file.path(rodada, "treino.txt")),
  maxExperiments = as.integer(args[5]), seed = as.integer(args[6]),
  parallel = as.integer(args[7]), logFile = file.path(rodada, "irace.Rdata"),
  firstTest = as.integer(args[8]), blockSize = as.integer(args[9]),
  eachTest = as.integer(args[10]), mu = as.integer(args[11]),
  confidence = as.numeric(args[12]), elitist = as.logical(as.integer(args[13])),
  testType = args[15],
  execDir = rodada, testNbElites = 0L, testIterationElites = FALSE,
  capping = FALSE, postselection = as.logical(as.integer(args[14])),
  deterministic = FALSE, debugLevel = 1L
)
if (length(args) == 17L) {
  scenario$nbIterations <- as.integer(args[16])
  scenario$minNbSurvival <- as.integer(args[17])
  if (anyNA(c(scenario$nbIterations, scenario$minNbSurvival)) ||
      scenario$nbIterations < 1L || scenario$minNbSurvival < 1L) {
    stop("Iterações e sobreviventes devem ser positivos")
  }
}
if (isTRUE(scenario$postselection)) stop("Racing não declarado")
if (modo_orcamento) {
  # Mesma política do irace_run na versão 4.4.3 exigida acima, sem chamar o target.
  s <- irace::checkScenario(scenario)
  referencia <- irace::readConfigurationsFile(s$configurationsFile, s$parameters)
  if (nrow(referencia) != 1L) stop("A rodada requer uma referência declarada")
  n <- s$parameters$nbVariable
  iter <- if (s$nbIterations > 0L) s$nbIterations else floor(irace:::computeNbIterations(n))
  surv <- if (s$minNbSurvival > 0L) s$minNbSurvival else floor(irace:::computeTerminationOfRace(n))
  minimo <- irace:::computeMinimumBudget(s, surv, iter, s$elitistNewInstances * s$blockSize)
  if (s$maxExperiments < minimo) {
    stop(sprintf("maxExperiments=%d abaixo do mínimo %d para %d parâmetros", s$maxExperiments,
                 minimo, n))
  }
  cat(sprintf('{"minimo":%d,"solicitado":%d,"parametros":%d,"iteracoes":%d,"sobreviventes":%d}\n',
              minimo, s$maxExperiments, n, iter, surv))
  quit(status = 0L)
}
if (modo_check) {
  set.seed(scenario$seed)
  if (!isTRUE(irace::checkIraceScenario(scenario))) stop("Verificação irace falhou")
  quit(status = 0L)
}
executar_racing <- TRUE
if (file.exists(scenario$logFile)) {
  # A entrada da recuperação precisa sobreviver às gravações do log da rodada.
  hash <- unname(tools::md5sum(scenario$logFile))
  recuperacao <- file.path(rodada, paste0("recuperacao_", hash, ".Rdata"))
  if (!file.exists(recuperacao) && !file.copy(scenario$logFile, recuperacao)) {
    stop("Não foi possível preservar o checkpoint irace")
  }
  if (!identical(unname(tools::md5sum(recuperacao)), hash)) {
    stop("Cópia de recuperação irace divergente do checkpoint")
  }
  anterior <- irace::read_logfile(recuperacao)
  if (!identical(anterior$scenario$seed, scenario$seed) ||
      !identical(anterior$scenario$targetRunnerData, scenario$targetRunnerData)) {
    stop("Checkpoint irace de outra rodada")
  }
  executar_racing <- identical(anterior$state$completed, "Incomplete")
  if (executar_racing) {
    # O primeiro checkpoint pode preceder os resultados. Nesse caso o target
    # reutiliza os recibos validados ao repetir a sequência da mesma semente.
    registros <- nrow(anterior$state$experiment_log) +
      sum(vapply(anterior$state$race_experiment_log, nrow, integer(1)))
    if (registros > 0L) {
      scenario$recoveryFile <- recuperacao
    } else {
      message("Checkpoint inicial sem avaliações; repetindo a sequência com cache")
    }
  }
}
if (executar_racing) invisible(irace::irace(scenario))
res <- irace::read_logfile(file.path(rodada, "irace.Rdata"))
elites <- irace::getFinalElites(res, n = 0)
write.csv(elites, file.path(rodada, "elites.csv"), row.names = FALSE)
write.csv(irace::get_instanceID_seed_pairs(res),
          file.path(rodada, "sementes.csv"), row.names = FALSE)
writeLines(as.character(packageVersion("irace")), file.path(rodada, "versao_irace.txt"))
# O irace pode exceder maxExperiments ao completar um bloco; registrar o realizado.
writeLines(sprintf('{"solicitadas":%d,"realizadas":%d,"blockSize":%d}',
                   scenario$maxExperiments, sum(!is.na(res$experiments)), scenario$blockSize),
           file.path(rodada, "orcamento_irace.json"))
