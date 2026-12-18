stopifnot(as.character(getRversion()) == "4.6.1")
biblioteca <- Sys.getenv("R_LIBS_USER")
stopifnot(nzchar(biblioteca))
dir.create(biblioteca, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(biblioteca, .libPaths()))
opcoes <- c(CRAN = "https://cloud.r-project.org")

versao <- tryCatch(as.character(packageVersion("irace")), error = function(e) "")
if (versao != "4.4.3") {
    if (!requireNamespace("remotes", quietly = TRUE)) {
        install.packages("remotes", lib = biblioteca, repos = opcoes)
    }
    remotes::install_version("irace", version = "4.4.3", type = "source",
                             dependencies = NA, upgrade = "never", lib = biblioteca, repos = opcoes)
}
stopifnot(packageVersion("irace") == "4.4.3", requireNamespace("irace", quietly = TRUE))
