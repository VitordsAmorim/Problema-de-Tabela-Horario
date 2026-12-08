# ========================================================================
# .latexmkrc: pasta SBPO 2026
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
$jobname = 'tabela_horario_atualizado';
$out_dir = 'build';
$aux_dir = 'build';
$pdflatex = 'pdflatex -synctex=1 -interaction=nonstopmode -file-line-error %O %S';
$bibtex_use = 2;        # roda bibtex sempre que necessario
$max_repeat = 5;

# Garante que bibtex encontre .bib e .bst no diretorio raiz do projeto.
# latexmk muda para build/ antes de invocar bibtex; o bibtex padrao do
# MiKTeX no Windows aceita caminho relativo "..;" (subindo um nivel).
$ENV{'BIBINPUTS'} = '..;';
$ENV{'BSTINPUTS'} = '..;';

@generated_exts = (
    'aux', 'bbl', 'blg', 'idx', 'ind', 'lof', 'lot', 'out',
    'toc', 'fdb_latexmk', 'fls', 'synctex.gz',
);
