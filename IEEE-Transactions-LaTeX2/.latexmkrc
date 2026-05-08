# ========================================================================
# .latexmkrc — configuracao do latexmk para este artigo
#
# Mantem a pasta principal LIMPA: todos os arquivos auxiliares
# (.aux, .log, .out, .toc, .fls, .fdb_latexmk, .synctex.gz, .bbl, .blg)
# vao para a subpasta build/. O PDF final tambem fica em build/.
#
# Uso:
#     latexmk                 # compila tudo, gera build/<nome>.pdf
#     latexmk -pvc            # modo "watch": recompila a cada save
#     latexmk -c              # remove arquivos auxiliares (preserva PDF)
#     latexmk -C              # remove TUDO inclusive PDF
# ========================================================================

# Modo PDF (pdflatex direto, sem dvi)
$pdf_mode = 1;

# Pasta de saida (auxiliares + PDF)
$out_dir = 'build';
$aux_dir = 'build';

# Comando do pdflatex: inclui interaction=nonstopmode para nao parar
# perguntando "?" em erros, e file-line-error para mensagens mais claras.
$pdflatex = 'pdflatex -synctex=1 -interaction=nonstopmode -file-line-error %O %S';

# Numero maximo de passadas (caso ainda haja referencias nao resolvidas)
$max_repeat = 5;

# Limpa esses arquivos com latexmk -c (em build/)
@generated_exts = (
    'aux', 'bbl', 'blg', 'idx', 'ind', 'lof', 'lot', 'out',
    'toc', 'fdb_latexmk', 'fls', 'synctex.gz',
);
