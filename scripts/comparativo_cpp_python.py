"""
Gera o Excel comparativo entre construtor_ic (C++) e timetable (Python).
Estado: atualizado 2026-04-15 — inclui alterações de sobrecarga_professor,
modo multi-construtivo, exportação de horarios.xlsx e PDF com detalhes por soft.

Localizado em scripts/ pois é uma ferramenta auxiliar (one-off) e não parte
do pipeline principal. O arquivo de saída é resolvido em relação à raiz do
projeto, então funciona independente do CWD em que o script for invocado.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# Raiz do projeto = pai da pasta scripts/ onde este arquivo vive.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

wb = Workbook()

# ── helpers ────────────────────────────────────────────────────────────────
BORDER_THIN = Border(
    left=Side("thin"), right=Side("thin"),
    top=Side("thin"), bottom=Side("thin"),
)
HDR_FILL  = PatternFill("solid", fgColor="1F3864")
SUB_FILL  = PatternFill("solid", fgColor="2E75B6")
ALT_FILL  = PatternFill("solid", fgColor="D9E2F3")
OK_FILL   = PatternFill("solid", fgColor="E2EFDA")
GAP_FILL  = PatternFill("solid", fgColor="FCE4D6")
DIFF_FILL = PatternFill("solid", fgColor="FFF2CC")
WHITE     = PatternFill("solid", fgColor="FFFFFF")
GREY_FILL = PatternFill("solid", fgColor="F2F2F2")
DARK_FILL = PatternFill("solid", fgColor="404040")
NOTE_FILL = PatternFill("solid", fgColor="FFF9C4")

HDR_FONT  = Font(name="Arial", bold=True, color="FFFFFF", size=11)
BODY_FONT = Font(name="Arial", size=10)
BOLD_FONT = Font(name="Arial", bold=True, size=10)
SMALL_FONT = Font(name="Arial", size=9)
MONO_FONT = Font(name="Courier New", size=9)
MONO_FONT_10 = Font(name="Courier New", size=10)

CENTER   = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT     = Alignment(horizontal="left",   vertical="center", wrap_text=True)
LEFT_TOP = Alignment(horizontal="left",   vertical="top",    wrap_text=True)


def hdr(ws, row, col, value, merge_to_col=None, fill=HDR_FILL, font=HDR_FONT):
    c = ws.cell(row=row, column=col, value=value)
    c.fill, c.font, c.alignment, c.border = fill, font, CENTER, BORDER_THIN
    if merge_to_col and merge_to_col > col:
        ws.merge_cells(start_row=row, start_column=col,
                       end_row=row, end_column=merge_to_col)


def cell(ws, row, col, value, fill=WHITE, font=BODY_FONT, align=LEFT):
    c = ws.cell(row=row, column=col, value=value)
    c.fill, c.font, c.alignment, c.border = fill, font, align, BORDER_THIN
    return c


# ══════════════════════════════════════════════════════════════════════════════
#  ABA 1 — Restrições Soft
# ══════════════════════════════════════════════════════════════════════════════
ws1 = wb.active
ws1.title = "Restricoes Soft"
for col_letter, w in [("A",5),("B",30),("C",22),("D",12),("E",25),("F",14),("G",18),("H",60)]:
    ws1.column_dimensions[col_letter].width = w

hdr(ws1, 1, 1, "COMPARATIVO: Restrições Soft — construtor_ic (C++) vs timetable (Python)", merge_to_col=8)
ws1.row_dimensions[1].height = 28

for i, h in enumerate(["#","Restrição","Nome C++","Peso C++","Nome Python","Peso Python","Status","Observações"], 1):
    hdr(ws1, 2, i, h, fill=SUB_FILL)
ws1.row_dimensions[2].height = 30

soft_data = [
    ("S1", "Turno Optativa",
     "calculaVariacaoTurnoOptativa", "100",
     "optativas_turno", "100.0",
     "✅ Implementado",
     "Penaliza optativas alocadas fora do turno do currículo. Lógica equivalente. "
     "Pesos iguais (lidos do arquivo de entrada). "
     "Pendente: verificar com professor se optativas não obrigatórias em nenhum currículo devem ser isentas."),
    ("S2", "Estabilidade de Sala",
     "calculaVariacaoAulaMesmaSala", "5",
     "estabilidade_sala", "5.0",
     "✅ Implementado",
     "Penaliza aulas da mesma disciplina em salas diferentes. Mesma lógica. Pesos iguais."),
    ("S3", "Estabilidade de Horário",
     "calculaVariacaoAulaMesmoHorario", "5",
     "estabilidade_horario", "5.0",
     "✅ Implementado",
     "Penaliza aulas da mesma disciplina em períodos diferentes. Mesma lógica. Pesos iguais."),
    ("S4", "Compactação de Currículo",
     "calculaVariacaoAulaCurriculoAdjacente", "100",
     "compactacao_curriculo", "100.0",
     "✅ Implementado",
     "Ambos verificam 'aulas isoladas' (sem vizinho adjacente no dia). "
     "C++ avalia incrementalmente durante a construção (pode super-penalizar); "
     "Python avalia a solução final (mais preciso). Pesos iguais."),
    ("S5", "Janelas do Professor",
     "calculaVariacaoAulaProfessorAdjacente", "50",
     "janelas_professor", "50.0",
     "✅ Implementado",
     "Penaliza gaps no horário do professor por dia: (pmax - pmin + 1) - qtd_aulas. "
     "Fórmula idêntica. Pesos iguais."),
    ("S6", "Sobrecarga do Professor",
     "calculaVariacaoSobrecargaProfessor", "1000",
     "sobrecarga_professor", "1000.0",
     "⚠️ Fórmula diferente",
     "DIFERENÇA IMPORTANTE:\n"
     "C++: usa turnos do *currículo* da disciplina (não globais). "
     "Com <3 turnos: penaliza Mat+Not sem Vesp no mesmo dia. "
     "Com >=3 turnos: penaliza SOMENTE se os 3 turnos (Mat+Vesp+Not) estiverem presentes no dia. "
     "Transição Not(D)→Mat(D+1) em ambos os casos. "
     "Bug potencial: loop aninhado com variável 'i' sombreada (shadow variable).\n"
     "Python (2026-04-15): usa turnos globais do problema. "
     "Regra 1: qualquer período do noturno dia D → qualquer período do matutino dia D+1. "
     "Regra 2: matutino + noturno no mesmo dia (independente do vespertino). "
     "Python segue a orientação atualizada dos professores da UFES."),
]

for i, row_data in enumerate(soft_data):
    r = i + 3
    row_bg = ALT_FILL if i % 2 == 1 else WHITE
    status_fill = OK_FILL if "✅" in row_data[6] else (DIFF_FILL if "⚠️" in row_data[6] else GAP_FILL)
    for col, val in enumerate(row_data, 1):
        if col in (1, 4, 6):
            cell(ws1, r, col, val, fill=row_bg, font=BOLD_FONT, align=CENTER)
        elif col == 7:
            cell(ws1, r, col, val, fill=status_fill, font=BOLD_FONT, align=CENTER)
        else:
            cell(ws1, r, col, val, fill=row_bg, font=BODY_FONT, align=LEFT)
    ws1.row_dimensions[r].height = 70 if "S6" in row_data[0] else 48

# legenda
r = len(soft_data) + 4
hdr(ws1, r, 1, "Legenda", merge_to_col=8, fill=DARK_FILL)
for status_txt, fill, desc in [
    ("✅ Implementado", OK_FILL, "Restrição existe em ambos os projetos com lógica equivalente."),
    ("⚠️ Fórmula diferente", DIFF_FILL, "Restrição existe em ambos, mas com fórmula de cálculo diferente."),
    ("❌ Faltando", GAP_FILL, "Restrição existe no C++ mas NÃO está implementada no Python."),
]:
    r += 1
    cell(ws1, r, 1, status_txt, fill=fill, font=BOLD_FONT, align=CENTER)
    ws1.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    cell(ws1, r, 3, desc, fill=WHITE, font=SMALL_FONT, align=LEFT)
    ws1.merge_cells(start_row=r, start_column=3, end_row=r, end_column=8)

# ══════════════════════════════════════════════════════════════════════════════
#  ABA 2 — Pesos
# ══════════════════════════════════════════════════════════════════════════════
ws2 = wb.create_sheet("Pesos e Calibragem")
for col_letter, w in [("A",5),("B",28),("C",14),("D",22),("E",14),("F",14),("G",50)]:
    ws2.column_dimensions[col_letter].width = w

hdr(ws2, 1, 1, "CALIBRAGEM DE PESOS — construtor_ic (C++) vs timetable (Python)", merge_to_col=7)
ws2.row_dimensions[1].height = 28

for i, h in enumerate(["#","Restrição","Peso C++","Nome Python","Peso Python","Status","Observações"], 1):
    hdr(ws2, 2, i, h, fill=SUB_FILL)
ws2.row_dimensions[2].height = 30

peso_data = [
    ("S1","Turno Optativa",       100,"optativas_turno",      100.0,"✅ Igual",
     "Pesos lidos do arquivo de entrada (seção PESOS_SOFT). Antes era 1.0 hardcoded no cli.py."),
    ("S2","Estabilidade de Sala",   5,"estabilidade_sala",      5.0,"✅ Igual",
     "Antes era 2.0. Agora lido do arquivo."),
    ("S3","Estabilidade de Horário",5,"estabilidade_horario",   5.0,"✅ Igual",
     "Antes era 3.0. Agora lido do arquivo."),
    ("S4","Compactação Currículo",100,"compactacao_curriculo", 100.0,"✅ Igual",
     "Antes era 1.0. Mesma fórmula (aulas isoladas). C++ avalia incrementalmente; Python avalia solução final (mais preciso)."),
    ("S5","Janelas do Professor",  50,"janelas_professor",     50.0,"✅ Igual",
     "Antes era 1.0. Agora lido do arquivo."),
    ("S6","Sobrecarga Professor",1000,"sobrecarga_professor", 1000.0,"✅ Igual",
     "Peso igual. Fórmula diferente (ver aba 'Restricoes Soft' para detalhes)."),
]

for i, (num, nome, peso_cpp, nome_py, peso_py, status, obs) in enumerate(peso_data):
    r = i + 3
    bg = ALT_FILL if i % 2 == 1 else WHITE
    st_fill = OK_FILL if "✅" in status else (DIFF_FILL if "⚠️" in status else GAP_FILL)
    cell(ws2, r, 1, num,      fill=bg, font=BOLD_FONT, align=CENTER)
    cell(ws2, r, 2, nome,     fill=bg, font=BODY_FONT, align=LEFT)
    cell(ws2, r, 3, peso_cpp, fill=bg, font=BOLD_FONT, align=CENTER)
    cell(ws2, r, 4, nome_py,  fill=bg, font=BODY_FONT, align=LEFT)
    cell(ws2, r, 5, peso_py,  fill=st_fill, font=BOLD_FONT, align=CENTER)
    cell(ws2, r, 6, status,   fill=st_fill, font=BOLD_FONT, align=CENTER)
    cell(ws2, r, 7, obs,      fill=bg, font=SMALL_FONT, align=LEFT_TOP)
    ws2.row_dimensions[r].height = 45

# nota
r2 = len(peso_data) + 4
hdr(ws2, r2, 1, "Como os pesos são configurados no Python", merge_to_col=7, fill=DARK_FILL)
r2 += 1
nota = (
    "Os pesos são lidos diretamente do arquivo de entrada, na seção PESOS_SOFT:\n\n"
    "    PESOS_SOFT:\n"
    "    optativas_turno 100\n"
    "    estabilidade_sala 5\n"
    "    estabilidade_horario 5\n"
    "    compactacao_curriculo 100\n"
    "    janelas_professor 50\n"
    "    sobrecarga_professor 1000\n\n"
    "Se a seção não existir no arquivo, o cli.py usa os defaults originais como fallback.\n"
    "Implementado em: parser_ctt.py (campo pesos_soft do dataclass Problema)."
)
c = ws2.cell(row=r2, column=1, value=nota)
c.font = MONO_FONT; c.alignment = LEFT_TOP; c.fill = GREY_FILL; c.border = BORDER_THIN
ws2.merge_cells(start_row=r2, start_column=1, end_row=r2, end_column=7)
ws2.row_dimensions[r2].height = 150

# Tabela de pesos anteriores (referência)
r3 = r2 + 2
hdr(ws2, r3, 1, "Referência: pesos anteriores (hardcoded em cli.py)", merge_to_col=7, fill=DARK_FILL)
r3 += 1
pesos_anteriores = [
    ("estabilidade_sala", "2.0", "5.0"),
    ("janelas_professor", "1.0", "50.0"),
    ("estabilidade_horario", "3.0", "5.0"),
    ("compactacao_curriculo", "1.0", "100.0"),
    ("optativas_turno", "1.0", "100.0"),
    ("sobrecarga_professor", "n/a", "1000.0"),
]
for i, h in enumerate(["Restrição","Peso Antigo (cli.py)","Peso Atual (arquivo)"], 1):
    hdr(ws2, r3, i, h, fill=SUB_FILL)
r3 += 1
for i, (nome, antigo, atual) in enumerate(pesos_anteriores):
    bg = ALT_FILL if i % 2 == 1 else WHITE
    cell(ws2, r3, 1, nome,   fill=bg, font=BODY_FONT, align=LEFT)
    cell(ws2, r3, 2, antigo, fill=GAP_FILL, font=BOLD_FONT, align=CENTER)
    cell(ws2, r3, 3, atual,  fill=OK_FILL,  font=BOLD_FONT, align=CENTER)
    r3 += 1

# ══════════════════════════════════════════════════════════════════════════════
#  ABA 3 — Algoritmos
# ══════════════════════════════════════════════════════════════════════════════
ws3 = wb.create_sheet("Algoritmos")
for col_letter, w in [("A",28),("B",40),("C",40),("D",18),("E",40)]:
    ws3.column_dimensions[col_letter].width = w

hdr(ws3, 1, 1, "COMPARATIVO: Algoritmos e Estratégias", merge_to_col=5)
ws3.row_dimensions[1].height = 28

for i, h in enumerate(["Aspecto","C++ (construtor_ic)","Python (timetable)","Status","Observações"], 1):
    hdr(ws3, 2, i, h, fill=SUB_FILL)
ws3.row_dimensions[2].height = 30

alg_data = [
    ("Fase construtiva",
     "Algoritmo único: MRV + escolhe slot que minimiza ΔFO.",
     "4 variantes: guloso (só MRV+LCV), aleatorio, fo_gulosa_cpp (= C++), fo_elite.\n"
     "Modo multi-construtivo: cli.py executa todos os 4 em sequência e compara no XLSX.",
     "✅ Coberto",
     "fo_gulosa_cpp replica o algoritmo do C++. Controle por flags:\n"
     "EXECUTAR_GULOSO, EXECUTAR_ALEATORIO, EXECUTAR_FO_GULOSO, EXECUTAR_FO_ELITE."),
    ("Fase de melhoria",
     "Não existe. Apenas construtivo.",
     "Tabu Search puro, Tabu + Ruin & Recreate, ALNS.\n"
     "Temporariamente desativados (comentados em cli.py).",
     "🚀 Python superior",
     "Para reativar: descomentar os blocos correspondentes em main()."),
    ("Seleção de variável (MRV)",
     "Menor domínio restante. Desempate: não documentado.",
     "Menor domínio restante. Desempate: mais currículos → mais alunos.",
     "✅ Equivalente+",
     "Verificar se o desempate do C++ usa aleatoriedade pura ou outro critério."),
    ("Seleção de valor (LCV)",
     "Para cada candidato calcula ΔFO e escolhe o menor.",
     "fo_gulosa_cpp faz o mesmo. Variante guloso NÃO calcula ΔFO (só respeita hard).",
     "✅ Coberto",
     "fo_gulosa_cpp é a variante para comparação direta."),
    ("Avaliação de soft constraints",
     "Incremental (ΔFO calculada slot a slot durante construção). Não retroage.",
     "Final (avalia a solução completa). Resultado mais preciso que o incremental.",
     "🚀 Python mais preciso",
     "A FO final do Python reflete o estado real; C++ pode super-penalizar por efeito de ordem."),
    ("Reprodutibilidade",
     "std::random_device — NÃO reproduzível entre execuções.",
     "Seed configurável (--seed). Resultados 100% reproduzíveis.",
     "🚀 Python superior",
     "Permite experimentos científicos comparáveis."),
    ("Falha de alocação",
     "exit(1) — aborta o programa se não conseguir alocar uma aula.",
     "Mantém aula não alocada, reporta, e marca hard_ok=False (RF1).",
     "🚀 Python mais robusto",
     "Soluções com aulas faltando são classificadas como inviáveis e nunca selecionadas como melhor."),
    ("Busca local",
     "Não existe.",
     "relocate.py, swap (busca_local.py) — movimentos de melhoria local.",
     "🚀 Python superior",
     "Usada internamente por Tabu e ALNS."),
    ("Leitura de pesos",
     "Seção PESOS: no .txt. Posicional: 9 hards (-1) + 6 softs.",
     "Seção PESOS_SOFT: nomeada no .ctt/.txt. Retrocompatível se ausente.",
     "🚀 Python mais flexível",
     "Formato nomeado é auto-documentado e resistente a mudanças de ordem."),
    ("Formato de entrada",
     "Formato .txt UFES-customizado.",
     "Formato .ctt (variação PT). Lê os mesmos .txt do C++ sem adaptação.",
     "✅ Compatível",
     "parser_ctt.py lê corretamente ALG_20232.txt e ALG_20241.txt."),
    ("Saídas / Exportação",
     "Apenas solução impressa no terminal.",
     "XLSX com comparação dos 4 construtivos + PDFs por sala/currículo/professor + "
     "analise_fo.pdf com detalhe de cada soft + horarios.xlsx com grades formatadas.",
     "🚀 Python superior",
     "Todos os artefatos gerados na pasta outputs/."),
]

for i, row_data in enumerate(alg_data):
    r = i + 3
    bg = ALT_FILL if i % 2 == 1 else WHITE
    status = row_data[3]
    if "❌" in status:
        st_fill = GAP_FILL
    elif "⚠️" in status:
        st_fill = DIFF_FILL
    elif "🚀" in status:
        st_fill = OK_FILL
    else:
        st_fill = OK_FILL
    cell(ws3, r, 1, row_data[0], fill=bg, font=BOLD_FONT, align=LEFT_TOP)
    cell(ws3, r, 2, row_data[1], fill=bg, font=SMALL_FONT, align=LEFT_TOP)
    cell(ws3, r, 3, row_data[2], fill=bg, font=SMALL_FONT, align=LEFT_TOP)
    cell(ws3, r, 4, row_data[3], fill=st_fill, font=BOLD_FONT, align=CENTER)
    cell(ws3, r, 5, row_data[4], fill=bg, font=SMALL_FONT, align=LEFT_TOP)
    ws3.row_dimensions[r].height = 60

# ══════════════════════════════════════════════════════════════════════════════
#  ABA 4 — Detalhe Sobrecarga Professor (C++ vs Python)
# ══════════════════════════════════════════════════════════════════════════════
ws_sob = wb.create_sheet("Sobrecarga - Detalhe")
for col_letter, w in [("A",20),("B",48),("C",48)]:
    ws_sob.column_dimensions[col_letter].width = w

hdr(ws_sob, 1, 1, "DETALHE: Sobrecarga do Professor (S6) — C++ vs Python", merge_to_col=3)
ws_sob.row_dimensions[1].height = 28

for i, h in enumerate(["Aspecto","C++ (VariacaoFO.cpp linhas 273-356)","Python (sobrecarga_professor.py)"], 1):
    hdr(ws_sob, 2, i, h, fill=SUB_FILL)
ws_sob.row_dimensions[2].height = 30

sob_data = [
    ("Fonte dos turnos",
     "d->getCurriculo()->getTurnos()\n"
     "Usa os turnos do CURRÍCULO da disciplina sendo alocada.\n"
     "Se currículo tem turnos=[\"Not\"], não encontra \"Mat\" → retorna 0 (falso negativo).",
     "problema.turnos (turnos GLOBAIS do problema).\n"
     "Identifica matutino (menor periodo_inicio) e noturno (maior periodo_inicio) "
     "automaticamente. Sempre encontra os extremos se existirem 2+ turnos."),
    ("Regra mesmo dia (<3 turnos)",
     "Mat AND (NOT Vesp) AND Not.\n"
     "Exige que NÃO haja vespertino. Se o currículo não tem \"Not\", "
     "professorTemAulaNoturno() retorna false → sem penalidade.",
     "Mat AND Not (independente do vespertino).\n"
     "Qualquer presença simultânea nos turnos extremos gera penalidade."),
    ("Regra mesmo dia (>=3 turnos)",
     "Mat AND Vesp AND Not (os TRÊS turnos presentes).\n"
     "Se professor tem Mat + Not sem Vesp no dia, NÃO penaliza.",
     "Mat AND Not (mesma regra, não depende do qtd de turnos).\n"
     "Penaliza Mat + Not independente da presença de Vesp."),
    ("Regra dias consecutivos",
     "Not dia D-1 AND Mat dia D → penaliza.\n"
     "Usa turnos do currículo → se currículo não tem \"Mat\", não detecta.",
     "Not dia D AND Mat dia D+1 → penaliza.\n"
     "Usa turnos globais → sempre detecta se o problema tem Mat e Not."),
    ("Bug no C++",
     "Loop aninhado na linha 304 reutiliza variável 'i' do loop externo (linha 288), "
     "sombreando-a (shadow variable). Pode causar avaliação incorreta quando a "
     "disciplina tem múltiplos professores.",
     "Sem bug. Cada professor é avaliado independentemente por dia."),
    ("Justificativa da diferença",
     "Implementação original do construtor_ic.",
     "Segue orientação atualizada dos professores da UFES (2026-04-15):\n"
     "1) Professor com aula em qualquer horário noturno → não pode ter matutino no dia seguinte.\n"
     "2) Professor não pode ter matutino E noturno no mesmo dia.\n"
     "Regra mais restritiva e independente da composição do currículo."),
]

for i, (aspecto, cpp, py) in enumerate(sob_data):
    r = i + 3
    bg = ALT_FILL if i % 2 == 1 else WHITE
    cell(ws_sob, r, 1, aspecto, fill=bg, font=BOLD_FONT, align=LEFT_TOP)
    cell(ws_sob, r, 2, cpp,     fill=bg, font=SMALL_FONT, align=LEFT_TOP)
    cell(ws_sob, r, 3, py,      fill=bg, font=SMALL_FONT, align=LEFT_TOP)
    ws_sob.row_dimensions[r].height = 80

# ══════════════════════════════════════════════════════════════════════════════
#  ABA 5 — Pesos no Arquivo de Entrada
# ══════════════════════════════════════════════════════════════════════════════
ws4 = wb.create_sheet("Explicacao PESOS")
for col_letter, w in [("A",8),("B",10),("C",18),("D",15),("E",50)]:
    ws4.column_dimensions[col_letter].width = w

hdr(ws4, 1, 1, "EXPLICAÇÃO DA LINHA PESOS NO ARQUIVO DE ENTRADA (C++)", merge_to_col=5)
ws4.row_dimensions[1].height = 28

r = 2
hdr(ws4, r, 1, "Linha no arquivo:", fill=DARK_FILL, merge_to_col=2)
c = ws4.cell(row=r, column=3, value="-1 -1 -1 -1 -1 -1 -1 -1 -1 100 5 5 100 50 1000")
c.font = Font(name="Courier New", bold=True, size=11, color="C00000")
c.fill = GREY_FILL; c.alignment = LEFT; c.border = BORDER_THIN
ws4.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)

r = 3
cell(ws4, r, 1, "Total de pesos:", font=BOLD_FONT)
ws4.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
c2 = ws4.cell(row=r, column=3, value="15 valores = 9 restrições HARD + 6 restrições SOFT")
c2.font = BODY_FONT; c2.fill = WHITE; c2.alignment = LEFT; c2.border = BORDER_THIN
ws4.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)

r = 4
cell(ws4, r, 1, "Constante no código:", font=BOLD_FONT)
ws4.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
c3 = ws4.cell(row=r, column=3, value='QTD_OBRIGATORIAS = 9   (em Constantes.h)')
c3.font = MONO_FONT_10; c3.fill = GREY_FILL; c3.alignment = LEFT; c3.border = BORDER_THIN
ws4.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)

r += 2
for i, h in enumerate(["Pos.","Valor","Tipo","ehForte (C++)","O que representa"], 1):
    hdr(ws4, r, i, h, fill=SUB_FILL)
ws4.row_dimensions[r].height = 28

pesos_linha = [
    (1,  -1,  "HARD", "true",  "RF1 — Todas as aulas devem ser alocadas"),
    (2,  -1,  "HARD", "true",  "RF2 — Sala não pode ter duas aulas no mesmo slot"),
    (3,  -1,  "HARD", "true",  "RF3 — Professor não pode ter duas aulas no mesmo slot"),
    (4,  -1,  "HARD", "true",  "RF4 — Currículo não pode ter duas aulas no mesmo slot"),
    (5,  -1,  "HARD", "true",  "RF5 — Curso não pode ter duas aulas no mesmo slot"),
    (6,  -1,  "HARD", "true",  "RF6 — Indisponibilidade do curso/professor deve ser respeitada"),
    (7,  -1,  "HARD", "true",  "RF7 — Aulas fixas devem ser alocadas no slot especificado"),
    (8,  -1,  "HARD", "true",  "RF8 — Capacidade da sala >= número de alunos"),
    (9,  -1,  "HARD", "true",  "RF9 — Disciplinas obrigatórias devem estar no turno do currículo"),
    (10, 100, "SOFT", "false", "S1 — Turno optativa: optativa fora do turno do currículo"),
    (11,   5, "SOFT", "false", "S2 — Estabilidade de sala: aulas da mesma disciplina em salas diferentes"),
    (12,   5, "SOFT", "false", "S3 — Estabilidade de horário: aulas da mesma disciplina em períodos diferentes"),
    (13, 100, "SOFT", "false", "S4 — Compactação de currículo: aulas isoladas (sem adjacência) no dia"),
    (14,  50, "SOFT", "false", "S5 — Janelas do professor: gaps no horário do professor no dia"),
    (15,1000, "SOFT", "false", "S6 — Sobrecarga do professor: noturno→matutino e dupla jornada"),
]

for i, (pos, val, tipo, eh_forte, desc) in enumerate(pesos_linha):
    row = r + 1 + i
    bg = GAP_FILL if tipo == "HARD" else (ALT_FILL if i % 2 == 0 else WHITE)
    ft = BOLD_FONT if tipo == "HARD" else BODY_FONT
    cell(ws4, row, 1, pos,      fill=bg, font=ft, align=CENTER)
    cell(ws4, row, 2, val,      fill=bg, font=ft, align=CENTER)
    cell(ws4, row, 3, tipo,     fill=bg, font=ft, align=CENTER)
    cell(ws4, row, 4, eh_forte, fill=bg, font=Font(name="Courier New", size=10, bold=(tipo=="HARD")), align=CENTER)
    cell(ws4, row, 5, desc,     fill=bg, font=ft, align=LEFT)
    ws4.row_dimensions[row].height = 20

exp_row = r + len(pesos_linha) + 2
hdr(ws4, exp_row, 1, "Por que -1 e não 0 para restrições hard?", merge_to_col=5, fill=DARK_FILL)
exp_row += 1
explicacao = (
    "O valor -1 é uma CONVENÇÃO de sinalização, não um peso numérico utilizado em cálculos.\n\n"
    "No código C++ (Problema.cpp, linha 318):\n"
    "   if(peso == -1) { ehForte = true; }\n\n"
    "Isso significa:\n"
    "• Quando o parser lê -1, ele seta o flag ehForte = true na restrição.\n"
    "• Restrições hard (ehForte=true) são verificadas ANTES da construção da solução.\n"
    "  Se violadas, o slot é eliminado do domínio — a aula simplesmente não pode ser alocada ali.\n"
    "• O valor -1 em si NUNCA entra em nenhuma fórmula de custo/penalidade.\n"
    "• Restrições soft (ehForte=false) usam o peso normalmente: custo += penalidade * peso.\n\n"
    "No Python, as restrições hard são checadas em código (avaliador.py → checar_hard).\n"
    "Não usamos -1; simplesmente não há peso configurável para elas — são binárias por definição."
)
c_exp = ws4.cell(row=exp_row, column=1, value=explicacao)
c_exp.font = BODY_FONT; c_exp.alignment = LEFT_TOP; c_exp.fill = NOTE_FILL; c_exp.border = BORDER_THIN
ws4.merge_cells(start_row=exp_row, start_column=1, end_row=exp_row, end_column=5)
ws4.row_dimensions[exp_row].height = 185

# ══════════════════════════════════════════════════════════════════════════════
#  ABA 6 — Plano de Ação
# ══════════════════════════════════════════════════════════════════════════════
ws5 = wb.create_sheet("Plano de Acao")
for col_letter, w in [("A",6),("B",14),("C",35),("D",55),("E",22)]:
    ws5.column_dimensions[col_letter].width = w

hdr(ws5, 1, 1, "PLANO DE AÇÃO — Reproduzir e superar o C++", merge_to_col=5)
ws5.row_dimensions[1].height = 28

for i, h in enumerate(["#","Prioridade","Ação","Detalhe","Arquivo(s) afetado(s)"], 1):
    hdr(ws5, 2, i, h, fill=SUB_FILL)
ws5.row_dimensions[2].height = 30

plano = [
    ("1", "✅ CONCLUÍDO",
     "Implementar S6 — Sobrecarga do Professor",
     "Implementado em evaluation/sobrecarga_professor.py.\n"
     "Regra atualizada (2026-04-15): noturno→matutino entre dias consecutivos "
     "E dupla jornada (mat+not no mesmo dia).\n"
     "Usa turnos globais do problema (não do currículo como o C++).",
     "evaluation/\n  sobrecarga_professor.py\navaliador.py"),
    ("2", "✅ CONCLUÍDO",
     "Calibrar pesos — leitura do arquivo de entrada",
     "Pesos lidos da seção PESOS_SOFT: do arquivo (formato nomeado).\n"
     "Todos os .txt/.ctt atualizados com pesos do C++.\n"
     "Fallback em cli.py para arquivos sem a seção.\n"
     "Campo pesos_soft adicionado ao dataclass Problema.",
     "data/instances/*.txt\nparsing/parser_ctt.py\ncli.py"),
    ("3", "✅ CONCLUÍDO",
     "Fórmula de compactação de currículo (S4)",
     "Confirmado que C++ e Python usam a mesma lógica (aulas isoladas).\n"
     "C++ avalia incrementalmente; Python avalia solução final (mais correto).",
     "evaluation/\n  compactacao_curriculo.py"),
    ("4", "✅ CONCLUÍDO",
     "Renomear fo_gulosa → fo_gulosa_cpp",
     "Construtivo equivalente ao C++ renomeado para fo_gulosa_cpp\n"
     "em cli.py, construtivo.py e experiment_logger.py.",
     "cli.py\nsolver/construtivo.py\nutils/experiment_logger.py"),
    ("5", "✅ CONCLUÍDO",
     "Modo multi-construtivo em cli.py",
     "cli.py executa todos os 4 construtivos em sequência, partindo do mesmo estado.\n"
     "Flags booleanas: EXECUTAR_GULOSO, EXECUTAR_ALEATORIO, etc.\n"
     "Tabu/ALNS comentados (não apagados). Resultados de todos no XLSX.",
     "cli.py\nutils/experiment_logger.py"),
    ("6", "✅ CONCLUÍDO",
     "Exportar horarios.xlsx com 3 abas",
     "Arquivo Excel com abas Salas, Curriculos e Professores.\n"
     "Grades formatadas com cores por disciplina, equivalentes aos 3 PDFs.\n"
     "Salvo em outputs/horarios_pdf/melhor_construtivo/.",
     "visualization/\n  export_pipeline.py\ncli.py"),
    ("7", "✅ CONCLUÍDO",
     "PDF analise_fo com detalhe de cada soft",
     "Ordem das páginas segue a tabela resumo (alfabética).\n"
     "Adicionada página de sobrecarga_professor.\n"
     "Números inteiros sem casas decimais (100 em vez de 100.0000).",
     "visualization/\n  export_softs_pdf.py"),
    ("8", "🟡 PENDENTE",
     "Verificar restrição optativas_turno com professor",
     "Professor indicou que optativas não obrigatórias em nenhum currículo\n"
     "podem ser alocadas fora do turno sem penalidade.\n"
     "C++ e Python atual penalizam todas as optativas.\n"
     "Aguardando confirmação para ajustar a lógica.",
     "evaluation/optativas_turno.py"),
    ("9", "🟢 MELHORIA",
     "Ativar Tabu Search / ALNS",
     "Com pesos corretos e todas as 6 softs implementadas,\n"
     "ativar descomentando os blocos em cli.py.\n"
     "Vai além do C++ que não tinha fase de melhoria.",
     "timetable/cli.py"),
]

for i, (num, prio, acao, detalhe, arquivos) in enumerate(plano):
    r = i + 3
    bg = ALT_FILL if i % 2 == 1 else WHITE
    if "🔴" in prio:
        prio_fill = GAP_FILL
    elif "🟡" in prio:
        prio_fill = DIFF_FILL
    elif "✅" in prio:
        prio_fill = OK_FILL
    else:
        prio_fill = PatternFill("solid", fgColor="E2EFDA")
    cell(ws5, r, 1, num,      fill=bg,       font=BOLD_FONT, align=CENTER)
    cell(ws5, r, 2, prio,     fill=prio_fill, font=BOLD_FONT, align=CENTER)
    cell(ws5, r, 3, acao,     fill=bg,       font=BOLD_FONT, align=LEFT_TOP)
    cell(ws5, r, 4, detalhe,  fill=bg,       font=SMALL_FONT, align=LEFT_TOP)
    cell(ws5, r, 5, arquivos, fill=bg,       font=MONO_FONT,  align=LEFT_TOP)
    ws5.row_dimensions[r].height = 75

# ══════════════════════════════════════════════════════════════════════════════
for _ws in wb.worksheets:
    _ws.sheet_view.showGridLines = False

out = OUTPUT_DIR / "comparativo_cpp_vs_python.xlsx"
wb.save(out)
print(f"Salvo em: {out}")
