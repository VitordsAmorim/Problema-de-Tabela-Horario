# ========================================================================
# .latexmkrc — pasta SBPO 2026
#
# Mantem auxiliares + PDF em build/. Roda bibtex automaticamente.
#
# Uso:
#     latexmk tabela_horario           # compila
#     latexmk -pvc tabela_horario      # modo "watch"
#     latexmk -c                       # limpa auxiliares
#     latexmk -C                       # limpa tudo, inclusive PDF
# ========================================================================

$pdf_mode = 1;
$out_dir = 'build';
$aux_dir = 'build';
$pdflatex = 'pdflatex -synctex=1 -interaction=nonstopmode -file-line-error %O %S';
$bibtex_use = 2;        # roda bibtex sempre que necessario
$max_repeat = 5;

@generated_exts = (
    'aux', 'bbl', 'blg', 'idx', 'ind', 'lof', 'lot', 'out',
    'toc', 'fdb_latexmk', 'fls', 'synctex.gz',
);
