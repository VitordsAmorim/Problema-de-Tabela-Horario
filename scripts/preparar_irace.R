if (!requireNamespace('irace', quietly=TRUE)) {
    if (Sys.getenv('TT_PREPARAR_VERIFICAR') == '1') stop('irace 4.4.3 ausente')
    repos <- c(CRAN='https://cloud.r-project.org')
    disponiveis <- available.packages(repos=repos, type='binary')
    if (!('irace' %in% rownames(disponiveis)) ||
        disponiveis['irace', 'Version'] != '4.4.3') {
        stop('Binario irace 4.4.3 indisponivel no repositorio; instalar essa versao explicitamente.')
    }
    destino <- path.expand(Sys.getenv('R_LIBS_USER'))
    if (!nzchar(destino)) stop('R_LIBS_USER nao definido')
    dir.create(destino, recursive=TRUE, showWarnings=FALSE)
    .libPaths(c(destino, .libPaths()))
    install.packages('irace', repos=repos, type='binary', lib=destino)
}
stopifnot(as.character(packageVersion('irace')) == '4.4.3')
cat('irace ', as.character(packageVersion('irace')), '\n')
