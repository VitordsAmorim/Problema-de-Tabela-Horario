use Cwd qw(abs_path);

$pdf_mode = 1;
$out_dir = 'build';

my $article_dir = abs_path('.');
my $template_dir = "$article_dir/template_lncs";
ensure_path('TEXINPUTS', $template_dir);
ensure_path('BIBINPUTS', $article_dir);
ensure_path('BSTINPUTS', $template_dir);
