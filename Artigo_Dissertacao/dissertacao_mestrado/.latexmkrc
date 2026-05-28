# =========================================================================
# .latexmkrc — Dissertação de Mestrado (abntex2)
#
# Mantém auxiliares + PDF em build/. Roda bibtex automaticamente.
# --shell-escape é necessário para converter figuras .eps em pdflatex.
#
# Uso:
#     latexmk dissertacao-nomealuno     # compila
#     latexmk -pvc dissertacao-nomealuno  # modo "watch" (recompila ao salvar)
#     latexmk -c                        # limpa auxiliares
#     latexmk -C                        # limpa tudo, inclusive PDF
# =========================================================================

$pdf_mode = 1;
$out_dir  = 'build';
$aux_dir  = 'build';
$pdflatex = 'pdflatex -shell-escape -synctex=1 -interaction=nonstopmode -file-line-error %O %S';
$bibtex_use = 2;
$max_repeat = 5;

# Garante que bibtex encontre bibliografia.bib no diretório raiz.
# latexmk muda para build/ antes de invocar bibtex, então usa ..
$ENV{'BIBINPUTS'} = '..;';
$ENV{'BSTINPUTS'} = '..;';

@generated_exts = (
    'aux', 'bbl', 'blg', 'idx', 'ind', 'lof', 'lot', 'out',
    'toc', 'fdb_latexmk', 'fls', 'synctex.gz', 'acn', 'acr',
    'alg', 'glg', 'glo', 'gls', 'ist', 'loa',
);
