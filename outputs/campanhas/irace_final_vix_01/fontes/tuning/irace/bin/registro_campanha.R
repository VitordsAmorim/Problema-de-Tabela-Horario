# Vetor de argumentos preserva caminhos com espaços, sem interpolação de código R.
args <- commandArgs(trailingOnly = TRUE)
if (args[1] == "executar") {
  irace::irace_cmdline(args[-1])
} else if (args[1] == "inspecionar") {
  env <- new.env()
  load(args[2], envir = env)
  if (!exists("iraceResults", envir = env, inherits = FALSE)) stop("Rdata sem iraceResults")
  r <- env$iraceResults
  if (is.null(r$experiments) || is.null(r$allConfigurations)) stop("Rdata incompleto")
  elites <- irace::getFinalElites(r, n = 0)
  if (!nrow(elites)) stop("Rdata sem elites finais")
  linha <- data.frame(seed = r$scenario$seed,
                      avaliacoes = sum(!is.na(r$experiments)),
                      configuracoes = nrow(r$allConfigurations),
                      elites = nrow(elites))
  write.csv(linha, stdout(), row.names = FALSE)
} else stop("Operação desconhecida")
