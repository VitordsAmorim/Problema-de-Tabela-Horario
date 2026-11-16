# Verificação sem chamar o algoritmo alvo, antes da calibração local.
if (as.character(getRversion()) != "4.6.1") stop("Exige R 4.6.1")
if (as.character(packageVersion("irace")) != "4.4.3") stop("Exige irace 4.4.3")
cat("R 4.6.1 e irace 4.4.3 disponíveis.\n")
