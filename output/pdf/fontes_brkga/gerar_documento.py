"""Rebuild the explanatory opening and preserve the verified evolution chapter.

Run with the bundled Python (ReportLab, pypdf, pdfplumber). The input PDF can be
the previous or current edition: preserved chapters are located by their titles.
"""
from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape
import json
import math
import textwrap
import argparse
import hashlib

from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream, NameObject
import pdfplumber

HERE = Path(__file__).resolve().parent
ROOT = Path(r'C:/Users/Vitor/Documents/Mestrado UFES/Problema-de-Tabela-Horario')
BASE = ROOT / 'output/pdf/brkga_ufes_por_extenso.pdf'
DATA = json.loads((HERE/'exemplo_verificado.json').read_text(encoding='utf-8'))
ap = argparse.ArgumentParser()
ap.add_argument('--output', type=Path, default=BASE)
args = ap.parse_args()
for relative, expected in DATA['hashes'].items():
    assert hashlib.sha256((ROOT/relative).read_bytes()).hexdigest() == expected, relative

for name, file in [('Body','calibri.ttf'),('Bold','calibrib.ttf'),('Italic','calibrii.ttf'),('Mono','consola.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(Path('C:/Windows/Fonts')/file)))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Bold',italic='Italic',boldItalic='Bold')
W,H = A4
M=46
CW=W-2*M
NAVY=HexColor('#17324d'); TEAL=HexColor('#087f80'); INK=HexColor('#26384a')
MUTED=HexColor('#617386'); LINE=HexColor('#dce5eb'); BLUE=HexColor('#edf4f8')
GREEN=HexColor('#e8f5f0'); GOLD=HexColor('#fff2d5'); PALE=HexColor('#f5f8fa')
buf=BytesIO(); c=canvas.Canvas(buf,pagesize=A4)
c.setTitle('Algoritmo genético de chaves aleatórias com viés - Toy passo a passo')
page_index=0; y=0; snippets=[]; page_titles=[]

def style(size=11,leading=None,color=INK,bold=False,align=0):
    return ParagraphStyle('p',fontName='Bold' if bold else 'Body',fontSize=size,
                          leading=leading or size*1.32,textColor=color,alignment=align)

def para(text,x,top,w,size=11,leading=None,color=INK,bold=False,align=0):
    p=Paragraph(text,style(size,leading,color,bold,align)); _,h=p.wrap(w,H)
    p.drawOn(c,x,H-top-h)
    return h

def p(text,size=11,gap=12,color=INK,bold=False):
    global y
    y+=para(text,M,y,CW,size,color=color,bold=bold)+gap

def section(text):
    global y
    y+=para(text,M,y,CW,12,color=TEAL,bold=True)+8

def note(title,text,fill=GREEN):
    global y
    h1=Paragraph(title,style(11,bold=True)).wrap(CW-24,H)[1]
    h2=Paragraph(text,style(10)).wrap(CW-24,H)[1]
    h=h1+h2+30
    c.setFillColor(fill); c.roundRect(M,H-y-h,CW,h,7,fill=1,stroke=0)
    para(title,M+12,y+10,CW-24,11,bold=True)
    para(text,M+12,y+15+h1,CW-24,10)
    y+=h+14

def start(title,kicker,subtitle=None):
    global page_index,y
    page_index+=1; page_titles.append(title)
    c.setFillColor(NAVY); c.rect(0,H-12,W,12,fill=1,stroke=0)
    c.setFillColor(TEAL); c.setFont('Bold',8.8); c.drawString(M,H-39,'ALGORITMO GENÉTICO / TABELA-HORÁRIO')
    c.setFillColor(MUTED); c.setFont('Body',8.4); c.drawRightString(W-M,H-39,kicker)
    h=para(title,M,61,CW,24,27,NAVY,True)
    y=61+h+12
    if subtitle: p(subtitle,10,gap=15)

def end():
    assert y<785, (page_index,page_titles[-1],y)
    c.showPage()

def code(file,start_line,end_line,title='Trecho implementado',size=8):
    global y
    lines=(ROOT/file).read_text(encoding='utf-8').splitlines()[start_line-1:end_line]
    snippets.append({'arquivo':file,'inicio':start_line,'fim':end_line,'linhas':lines})
    text=textwrap.dedent('\n'.join(lines)).splitlines()
    maxwidth=max(pdfmetrics.stringWidth(t,'Mono',size) for t in text)
    if maxwidth>CW-52: size*= (CW-52)/maxwidth
    assert size>=6.9,(file,start_line,size)
    lh=size*1.35; h=43+lh*len(text)
    c.setFillColor(BLUE); c.roundRect(M,H-y-h,CW,h,7,fill=1,stroke=0)
    para(title,M+12,y+9,CW-24,9.1,bold=True)
    para(f'{file} | linhas {start_line}-{end_line}',M+12,y+22,CW-24,7.8)
    top=y+39
    for i,t in enumerate(text):
        c.setFont('Mono',7); c.setFillColor(MUTED)
        c.drawRightString(M+32,H-top-7,str(start_line+i))
        c.setFont('Mono',size); c.setFillColor(INK); c.drawString(M+40,H-top-size,t)
        top+=lh
    y+=h+15

def table(headers,rows,widths=None,size=10,highlights=None,row_heights=None,padding=6):
    global y
    widths=widths or [CW/len(headers)]*len(headers)
    assert abs(sum(widths)-CW)<1
    def cell(t,head=False):
        return Paragraph(str(t),style(size if not head else size-.2,
                                       color=white if head else INK,bold=head))
    cells=[[cell(t,True) for t in headers]]+[[cell(t) for t in row] for row in rows]
    t=Table(cells,colWidths=widths,rowHeights=row_heights,hAlign='LEFT')
    commands=[('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
              ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
              ('TOPPADDING',(0,0),(-1,-1),padding),('BOTTOMPADDING',(0,0),(-1,-1),padding),
              ('LINEBELOW',(0,0),(-1,-1),.4,LINE)]
    for j in range(1,len(cells)):
        commands.append(('BACKGROUND',(0,j),(-1,j),PALE if j%2==0 else white))
    for j in highlights or []: commands.append(('BACKGROUND',(0,j+1),(-1,j+1),GREEN))
    t.setStyle(TableStyle(commands)); _,h=t.wrap(CW,H); t.drawOn(c,M,H-y-h); y+=h+13

def box(x,top,w,h,title,body='',fill=BLUE,size=11):
    c.setFillColor(fill);c.setStrokeColor(LINE);c.roundRect(x,H-top-h,w,h,7,fill=1,stroke=1)
    ph=para(title,x+10,top+9,w-20,size,color=NAVY,bold=True,align=1)
    if body: para(body,x+10,top+14+ph,w-20,9.4,align=1)

def arrow(points,color=TEAL):
    c.setStrokeColor(color);c.setFillColor(color);c.setLineWidth(1.3)
    path=c.beginPath(); path.moveTo(points[0][0],H-points[0][1])
    for xx,yy in points[1:]:path.lineTo(xx,H-yy)
    c.drawPath(path)
    ax,ay=points[-2];bx,by=points[-1];theta=math.atan2(by-ay,bx-ax)
    pth=c.beginPath();pth.moveTo(bx,H-by)
    for dt in (-.5,.5):
        pth.lineTo(bx-6*math.cos(theta+dt),H-(by-6*math.sin(theta+dt)))
    pth.close();c.drawPath(pth,fill=1,stroke=0)

def fixed_label(aid):
    return aid+('*' if next(a['fixa'] for a in DATA['aulas'] if a['id']==aid) else '')

def fmt(n): return f'{n:.6f}'

# 1. New reader's map, with references to the resulting 23-page document.
start('Algoritmo genético de chaves<br/>aleatórias com viés','MATERIAL PARA DISCUSSÃO',
      'Aplicado à tabela-horário da Universidade Federal do Espírito Santo.')
p('Da entrada de dados ao vetor, do vetor à grade e da população inicial à melhor solução. '
  'O exemplo acompanha a instância Toy preservada e a implementação atual do projeto.')
yy=y
for j,(num,label) in enumerate([('16','aulas'),('32','genes por indivíduo'),('10','indivíduos'),('4','gerações')]):
    xx=M+j*(CW+8)/4
    box(xx,yy,(CW-24)/4,80,num,label,fill=GREEN,size=25)
y+=100
section('Percurso de leitura')
table(['Páginas','O que será possível acompanhar'],[
    ['2','Diagrama do algoritmo completo, com repetição, seleção e parada.'],
    ['3-6','Arquivo de entrada, objetos Aula, índice estável e os 32 genes de A01.'],
    ['7-11','Domínios, fixações, população e decisões concretas de decodificação.'],
    ['12-13','As 16 inserções de A01 e a grade produzida pelo mesmo vetor.'],
    ['14-20','Avaliação, elite, mutantes, cruzamento, gerações e parada.'],
    ['21-23','Melhor grade da evolução, reprodução e conferência das fontes.']],
    [62,CW-62],10.4)
note('Uma distinção central','Os dados determinam quais aulas existem e o significado de cada posição. '
     'O motor sorteia as chaves. O decodificador combina essas chaves com os dados e com a grade parcial '
     'para escolher dia, horário, recurso e professor.')
p('A01, o primeiro vetor sorteado, produz uma grade factível com custo <b>65</b>. '
  'A evolução encontra uma grade com custo <b>40</b> após 42 avaliações. '
  'É uma demonstração didática, sem certificado de ótimo ou conclusão de desempenho.',10)
end()

# 2. Real control flow with loop and stopping decision.
start('Diagrama do algoritmo','VISÃO GERAL',
      'Uma população de vetores; cada avaliação chama o decodificador determinístico.')
box(148,129,300,58,'1. Preparar o problema','Ler dados, expandir aulas, montar domínios,<br/>pesos e referência das aulas fixas.')
arrow([(298,187),(298,204)])
box(148,204,300,54,'2. Sortear a população inicial','Toy: 10 vetores de 32 chaves em [0, 1).')
arrow([(298,258),(298,275)])
box(148,275,300,66,'3. Decodificar, validar e ordenar','Vetor + contexto → grade → avaliação.<br/>Guardar a melhor solução factível.',fill=GREEN)
arrow([(298,341),(298,358)])
path=c.beginPath();path.moveTo(298,H-358);path.lineTo(397,H-397)
path.lineTo(298,H-436);path.lineTo(199,H-397);path.close()
c.setFillColor(GOLD);c.setStrokeColor(TEAL);c.drawPath(path,fill=1,stroke=1)
para('Critério de parada<br/>atingido?',235,382,126,11,bold=True,align=1)
arrow([(397,397),(420,397)])
para('Sim',399,379,26,8.5,color=TEAL)
box(420,354,129,100,'Finalizar','Revalidar a melhor factível e publicar a grade.<br/>Sem factível: informar ausência de solução.',fill=GREEN,size=10.5)
arrow([(298,436),(298,461)])
para('Não',306,440,30,9,color=TEAL)
c.setStrokeColor(TEAL);c.line(123,H-461,471,H-461)
for xx in (123,298,471): arrow([(xx,461),(xx,478)])
box(46,478,154,77,'Copiar 2 elites','Cromossomos e resultados<br/>já avaliados.',fill=GREEN)
box(220,478,154,77,'Criar 1 mutante','Novo vetor inteiro<br/>sorteado em [0, 1).',fill=GOLD)
box(394,478,155,77,'Criar 7 filhos','Pai elite + pai não elite;<br/>herança elite = 0,7.')
for xx in (123,298,471): arrow([(xx,555),(xx,574)])
c.setStrokeColor(TEAL);c.line(123,H-574,471,H-574)
arrow([(298,574),(298,592)])
box(148,592,300,78,'4. Avaliar e formar a próxima geração',
    'Decodificar e validar os 8 novos indivíduos.<br/>Reunir os 10, ordenar, atualizar a melhor factível<br/>e incrementar o número da geração.',fill=GREEN)
arrow([(148,631),(32,631),(32,397),(199,397)])
para('Repetir',78,603,65,9,color=TEAL)
y=691
p('No exemplo, a parada ocorre após quatro gerações completas. O teto de tempo, quando configurado, '
  'também é verificado durante as avaliações. Uma interrupção conserva a melhor factível já validada.',9.6)
p('O motor cria e combina números. O decodificador consulta o problema para construir a grade. '
  'A implementação não aplica busca local nem reparos por ejeção.',9.6)
end()

# 3. Input -> typed context.
start('1. Ler os dados de entrada','ARQUIVO → OBJETO PROBLEMA')
p('O leitor de dados, chamado <i>parser</i> no código, transforma o arquivo em objetos: disciplinas, '
  'docentes elegíveis, salas, laboratório, currículos, turnos, fixações e indisponibilidades. '
  '<b>Nesta etapa ainda não existe cromossomo.</b>')
note('Linha real da Toy preservada','<font name="Mono">TecCos 2 Rosa Scarlatti 3 4 40 S</font>',BLUE)
table(['Campo','Valor','Significado'],[
    ['codigo','TecCos','Identificador da disciplina.'],
    ['n_prof / professores','2 / Rosa, Scarlatti','Dois docentes elegíveis.'],
    ['aulas','3','Três ocorrências semanais, que serão alocadas individualmente.'],
    ['min_dias_trabalho','4','Metadado; não impõe mínimo de dias neste modelo.'],
    ['alunos / tipo','40 / S','Sala com capacidade para pelo menos 40 alunos.']],
    [126,114,CW-240],10)
p('O resultado é <font name="Mono">problema.cursos["TecCos"]</font>, um objeto Curso. '
  'Os nomes Rosa e Scarlatti continuam no contexto; eles não são substituídos por genes numéricos.',10.4)
code('timetable/problems/ufes/parsing/parser_ctt.py',269,277)
code('timetable/problems/ufes/contexto.py',98,101,'Sequência canônica após a leitura')
p('Arquivo usado em todo o exemplo: <font name="Mono">tests/fixtures/regressao_toy_740/toy_UFES.ctt</font>. '
  'Ele é compatível com a referência de fixações utilizada; a Toy de outra pasta possui bytes diferentes.',9.5)
end()

# 4. Course expansion.
start('2. Expandir disciplinas em aulas','5 DISCIPLINAS → 16 AULAS')
p('Cada ocorrência semanal vira um objeto Aula. É essa ocorrência, identificada por '
  '<font name="Mono">disciplina#número</font>, que será ligada a dois genes e alocada na grade.')
table(['Disciplina','Aulas','Identificadores produzidos'],[
 ['SceCosC','3','SceCosC#1, SceCosC#2, SceCosC#3'],
 ['ArcTec','4','ArcTec#1, ArcTec#2, ArcTec#3, ArcTec#4'],
 ['TecCos','3','TecCos#1, TecCos#2, TecCos#3'],
 ['Geotec','3','Geotec#1, Geotec#2, Geotec#3'],
 ['Prog','3','Prog#1, Prog#2, Prog#3']], [86,44,CW-130],10.2)
note('Uma disciplina, três decisões de alocação','TecCos#1, TecCos#2 e TecCos#3 herdam os 40 alunos, '
     'o tipo sala e os docentes elegíveis. TecCos é obrigatória em EC_1 (matutino) e optativa em CC_1 '
     '(vespertino). O turno obrigatório limita suas aulas à manhã; o vínculo optativo também conta nos conflitos. '
     'A primeira ocorrência, TecCos#1, está marcada como fixa.')
code('timetable/problems/ufes/expansion/expandir_aulas.py',104,127,size=7.7)
p('Total: <b>3 + 4 + 3 + 3 + 3 = 16 aulas</b>. A ordem de expansão segue a entrada. '
  'Para associar genes, o decodificador ordena depois essas aulas por identificador.',10)
end()

# 5. Representation, with two aligned banks and explicit ownership.
start('3. Definir o significado do vetor','16 AULAS → 32 POSIÇÕES')
p('Primeiro, o decodificador ordena as 16 aulas por identificador e atribui um índice '
  '<b>i de 0 a 15</b>. Depois, o motor cria um vetor x de comprimento 2 × 16 = 32.')
code('timetable/solver/brkga/ufes.py',26,28,'Definir a correspondência entre aula e posição',size=8.5)
section('Dois blocos contíguos, com a mesma ordem de aulas')
p('O vetor guarda todas as prioridades primeiro e todas as escolhas depois. '
  'Os dois genes de uma aula ficam separados por 16 posições.',10.5)
top=y
cellw=CW/8
for row in range(4):
    block=0 if row<2 else 1
    top_row=top+row*57+(18 if row>=2 else 0)
    for col in range(8):
        pos=row*8+col
        aid=DATA['aulas'][pos%16]['id']
        fill=BLUE if block==0 else GREEN
        if pos in (3,19): fill=GOLD
        c.setFillColor(fill);c.setStrokeColor(white)
        c.rect(M+col*cellw,H-top_row-53,cellw,53,fill=1,stroke=1)
        para(f'<b>x[{pos}]</b>',M+col*cellw+2,top_row+5,cellw-4,9,align=1)
        para(aid,M+col*cellw+2,top_row+22,cellw-4,8.2,align=1)
        para('prioridade' if block==0 else 'escolha',M+col*cellw+2,top_row+37,cellw-4,8,align=1)
y=top+4*57+28
note('Exemplo destacado: ArcTec#4, índice i = 3',
     '<b>x[3]</b> é sua prioridade. <b>x[16 + 3] = x[19]</b> escolhe uma posição da lista de candidatos. '
     'O valor de x[19] não é um dia, um horário, uma sala ou um professor: a lista será montada '
     'quando chegar a vez dessa aula.',GOLD)
p('Esse vínculo entre índice e aula é o mesmo para todos os indivíduos. A01 e A02 têm '
  'significados idênticos nas posições; o que muda são os números sorteados e, por consequência, as decisões.',10.5)
end()

# 6. Full 32-gene mapping.
start('O vetor A01, posição por posição','PRIMEIRO INDIVÍDUO / SEMENTE 7')
p('O motor sorteou as 32 chaves abaixo em [0, 1). A tabela coloca os dois blocos lado a lado '
  'para facilitar a leitura; no vetor eles continuam contíguos. Índices começam em zero.',10.5)
rows=[]
for i,a in enumerate(DATA['aulas']):
    rows.append([str(i),fixed_label(a['id']),f'x[{i}] = {fmt(DATA["vetor"][i])}',
                 f'x[{16+i}] = {fmt(DATA["vetor"][16+i])}'])
table(['i','Aula','Bloco 1: prioridade','Bloco 2: escolha'],rows,
      [29,110,180,CW-319],10,highlights=[i for i,a in enumerate(DATA['aulas']) if a['fixa']])
p('* Aula fixa. Valores mostrados com seis casas decimais; as contas usam a precisão completa. '
  'Mesmo as cinco aulas fixas têm dois genes. A prioridade participa da ordem de processamento, '
  'e o gene de escolha pode decidir entre recursos admissíveis.',9.8)
note('Quem cria o quê?',
     '<b>Entrada:</b> quais aulas e restrições existem. <b>Decodificador:</b> índice e tamanho do vetor. '
     '<b>Motor:</b> valores das chaves. <b>Decodificação:</b> alocações concretas, usando o vetor e a grade em construção.')
end()

# 7. Candidates and reference constraints.
start('4. Preparar candidatos e fixações','CONTEXTO CONSULTADO PELO DECODIFICADOR')
p('Cada candidato é uma tripla <b>(período, recurso, professor)</b>. O período contém dia e horário. '
  'O domínio fornece períodos e recursos; o decodificador combina cada opção com os docentes elegíveis '
  'e aplica as verificações obrigatórias em uma solução vazia.')
table(['Aula','Candidatos<br/>estáticos','Por que esse número?'],[
 ['ArcTec#1','1','Dia 0, horário 1; Indaco. São 42 alunos: apenas rB tem capacidade.'],
 ['TecCos#1','2','Dia 0, horário 3; docente fixa Rosa; salas rB ou rC.'],
 ['Prog#1','30','5 dias × 6 horários vespertinos × lab1 × Maria.'],
 ['TecCos#2','104','26 períodos × 2 salas × 2 docentes. Indisponibilidades já filtradas.']],
 [83,76,CW-159],10)
note('Fixa não significa necessariamente sala fixa',
     'A Toy fixa horários e usa uma referência validada para conservar os professores das cinco aulas fixas. '
     'Não há sala explícita nas fixações da Toy; por isso TecCos#1 ainda pode escolher rB ou rC. '
     'A referência não é inserida na população.')
code('timetable/solver/brkga/ufes.py',29,36,'Exigir a referência e preservar seus professores fixos',size=7.8)
code('timetable/solver/brkga/ufes.py',37,44,'Combinar domínio e docentes; filtrar candidatos estáticos',size=7.8)
p('Essas são possibilidades antes de ocupar a grade. Durante a decodificação, cada inserção pode retirar '
  'opções de outras aulas por conflito de professor, currículo, disciplina ou recurso.',10)
end()

# 8. Population initialization.
start('5. Sortear a população inicial','10 VETORES, CADA UM COM 32 GENES')
p('A geração 0 começa com dez indivíduos. Cada vetor usa o mesmo mapa de posições, mas recebe '
  '32 novos números do gerador pseudoaleatório de semente 7. Depois do sorteio, cada vetor é decodificado e avaliado.')
code('timetable/solver/brkga/motor.py',142,143,'Criar um cromossomo: um sorteio para cada posição',size=8.5)
table(['Indivíduo','x[0]','x[1]','x[16]','Custo da grade'],[
 [a['id'],fmt(a['vetor'][0]),fmt(a['vetor'][1]),fmt(a['vetor'][16]),int(a['custo'])]
 for a in DATA['avaliacoes'][:3]],[67,102,102,102,CW-373],10.2)
note('Sorteio e avaliação são momentos diferentes',
     'A01 terá custo 65, A02 terá 250 e A03 terá 150. Esses custos só são conhecidos depois '
     'de construir suas grades. A semente 7 controla os sorteios do motor; a semente 42 identifica '
     'a referência de fixações já salva.')
code('timetable/solver/brkga/motor.py',195,203,'Avaliar cada vetor e ordenar a população')
section('Agora acompanhe somente A01')
p('Nas próximas cinco páginas, mantemos o mesmo vetor: começamos com a grade vazia, '
  'seguimos as escolhas do decodificador e terminamos na grade de custo 65. '
  'A grade de custo 40, na página 21, virá da evolução da população.')
end()

# 9. Fixed steps, dynamic loop represented concisely.
start('6. Começar a decodificação de A01','GRADE VAZIA → CINCO AULAS FIXAS')
p('O decodificador começa com uma solução vazia e com todas as aulas pendentes. Em cada repetição: '
  '<b>filtra opções → escolhe uma aula → ordena candidatos por custo → usa a segunda chave → aloca</b>. '
  'A grade é atualizada antes da próxima repetição.')
section('Primeiro passo: ArcTec#1')
p('ArcTec#1 é fixa e tem apenas um candidato: (dia 0, horário 1, rB, Indaco). '
  'Seu índice é i = 0. O gene de escolha é x[16] = 0,627433. '
  'Como a lista tem um elemento, <b>j = inteiro(0,627433 × 1) = 0</b>. '
  'A primeira alocação ocupa rB e Indaco nesse período.',10.8)
section('Segundo passo: TecCos#1')
p('TecCos#1 é fixa, mas ainda tem duas salas admissíveis. Seu índice é i = 13, e o gene '
  'usado é x[29] = 0,581600. Os dois candidatos têm custo parcial 300; o código da sala desempata a ordem.',10.8)
table(['j','Dia / horário','Sala / professora','Custo após inserir'],[
 ['0','0 / 3','rB / Rosa','300'],['1','0 / 3','rC / Rosa','300']],
 [32,113,184,CW-329],10.3,highlights=[1])
note('A conta e o efeito na grade',
     '<b>j = inteiro(0,581600 × 2) = 1.</b> A segunda opção é escolhida: '
     '<b>TecCos#1 → dia 0, horário 3, rC, Rosa</b>. A sala rC e a professora Rosa ficam ocupadas. '
     'A aula também bloqueia esse período para as outras aulas dos currículos a que pertence.',GOLD)
section('As cinco primeiras inserções')
table(['Passo','Aula fixa','Gene de escolha','j / tamanho','Destino: dia, horário, recurso'],[
 [s['passo'],s['aula'],fmt(s['escolha']),f'{s["j"]} / {len(s["lista"])}',
  f'{s["candidato"][0]}, {s["candidato"][1]}, {s["candidato"][2]}']
 for s in DATA['passos'][:5]], [37,91,99,76,CW-303],9.5)
p('As fixas entram primeiro. Entre fixas, decide o menor número de opções; depois, a prioridade. '
  'Com três opções cada, SceCosC#1 precede Geotec#2 e Geotec#1 porque 0,069855 &lt; 0,365689 &lt; 0,535882.',9.8)
end()

# 10. Dynamic priority logic and changing feasible sets.
start('Escolher a próxima aula','PASSO 6 / POR QUE ArcTec#4?')
p('Depois das cinco fixas, as opções são filtradas novamente. A aula escolhida é a que possui '
  'a menor tupla <b>(não é fixa, número de opções, prioridade, identificador)</b>. '
  'A comparação usa o primeiro campo diferente: a prioridade é o terceiro critério.')
table(['Aula pendente','Fixa?','Opções atuais','Prioridade','Resultado'],[
 ['ArcTec#4','não','23','0.072436','escolhida'],
 ['ArcTec#2','não','23','0.150849','aguarda'],
 ['ArcTec#3','não','23','0.650934','aguarda'],
 ['Prog#2','não','28','0.037496','aguarda']],
 [100,43,86,99,CW-328],10.1,highlights=[0])
note('Uma chave menor não garante que a aula seja a próxima',
     'Prog#2 tem prioridade 0,037496, menor que a de ArcTec#4. Mesmo assim, ArcTec#4 é escolhida '
     'porque tem menos opções: 23 contra 28. Dentro das três ArcTec empatadas, x[3] = 0,072436 desempata.')
code('timetable/solver/brkga/ufes.py',59,72,'Filtrar pela ocupação atual e escolher a aula',size=7.7)
section('A lista de possibilidades muda com a grade')
p('As aulas não fixas de ArcTec tinham 26 candidatos estáticos: 30 períodos matutinos menos quatro '
  'indisponibilidades. As fixas ArcTec#1, SceCosC#1 e TecCos#1 ocupam três períodos do currículo EC_1; '
  'sobram 23. Depois de inserir ArcTec#4, sobram 22 para ArcTec#2 e ArcTec#3.',10.4)
p('O vetor permanece igual durante toda a decodificação. O que muda é a grade e, com ela, '
  'o conjunto de opções. Se uma aula ficar sem candidato, ela é retirada das pendentes e permanece faltante.',10.2)
end()

# 11. Choice formula, intervals and actual assignment.
start('7. Transformar uma chave em alocação','PASSO 6 / USANDO x[19]')
p('Para ArcTec#4, há 23 candidatos disponíveis. O avaliador calcula o custo da grade parcial '
  'após cada possível inserção. A lista restrita contém até três candidatos de menor custo; '
  'empates usam dia, horário, recurso e professor.')
table(['j','Dia','Horário','Recurso / professor','Custo após','Variação'],[
 [j,choice['candidato'][0],choice['candidato'][1],
  f'{choice["candidato"][2]} / {choice["candidato"][3]}',int(choice['custo']),
  f'{choice["custo"]-110:+.0f}'] for j,choice in enumerate(DATA['passos'][5]['lista'])],
 [28,35,51,165,75,CW-354],10.1,highlights=[1])
note('Do número à posição; da posição à tripla',
     'ArcTec#4 tem i = 3. Seu gene é <b>x[16 + 3] = x[19] = 0,396680...</b><br/>'
     '<b>j = inteiro(x[19] × 3) = inteiro(1,190041...) = 1.</b><br/>'
     'A posição 1 é a segunda da lista: <b>(dia 1, horário 1, rB, Indaco)</b>. '
     'O custo parcial passa de 110 para 210.',GOLD)
top=y
for j,(label,interval) in enumerate([('j = 0','[0, 1/3)'),('j = 1','[1/3, 2/3)'),('j = 2','[2/3, 1)')]):
    ww=CW/3
    box(M+j*ww,top,ww-3,58,label,interval,fill=GOLD if j==1 else BLUE)
y+=74
p('Em geral, <b>j = inteiro(chave × tamanho real da lista)</b>. Com duas opções, divide-se '
  '[0, 1) em duas faixas; com uma, qualquer chave escolhe a única opção. '
  'Dia, horário, sala e professor vêm juntos do candidato selecionado.',10.2)
code('timetable/solver/brkga/ufes.py',74,81,'Calcular custos, montar a lista e efetuar a alocação',size=7.7)
p('A opção escolhida não precisa ser a mais barata: o gene escolheu a segunda posição. '
  'Na repetição seguinte, o período (1, 1) já está ocupado por ArcTec#4, e as opções das demais aulas são recalculadas.',10.2)
end()

# 12. All sixteen real decisions from trace, not hand-entered.
start('A01: os 16 passos até a grade','SEQUÊNCIA REAL DE DECODIFICAÇÃO')
p('Cada linha é uma inserção observada no decodificador do projeto. '
  '“Opções” é a quantidade disponível antes de formar a lista restrita. '
  '“Custo” é o valor da função objetivo da grade parcial após a inserção.',10.5)
rows=[]
for s in DATA['passos']:
    d,h,r,pr=s['candidato']
    rows.append([s['passo'],fixed_label(s['aula']),s['opcoes'],f'{s["j"]}/{len(s["lista"])}',
                 f'{d}, {h}',f'{r} / {pr}',int(s['depois'])])
table(['Passo','Aula','Opções','j / lista','Dia, h','Recurso / docente','Custo'],rows,
      [38,88,50,52,48,176,CW-452],9.1,highlights=list(range(5)),padding=4.5)
p('* Aula fixa. Dia, horário e índice de escolha começam em zero. '
  '2/3 significa escolher a terceira opção de uma lista com três candidatos.',9.4)
note('Por que o custo pode diminuir ao inserir uma aula?',
     'Inserir uma vizinha pode eliminar uma penalidade de isolamento curricular. Por isso, '
     'o custo parcial cai de 300 para 100 no passo 3. A série de custos parciais não é crescente. '
     'Ao final, A01 tem 16 aulas alocadas e custo 65.')
code('timetable/solver/brkga/ufes.py',79,83,'Da escolha à avaliação completa',size=7.7)
end()

# 13. The missing bridge: a rendered timetable of exactly A01.
start('A grade produzida pelo vetor A01','MESMO VETOR, MESMAS 16 INSERÇÕES',
      '16 de 16 aulas alocadas; nenhuma violação obrigatória; função objetivo = 65.')
p('Localize a aula na tabela da página anterior e procure o mesmo dia e horário nesta grade. '
  'Por exemplo, o passo 6 insere ArcTec#4 no dia 1, horário 1. '
  'A referência temporal é a da instância: não se presume hora civil ou nome de dia.',10.3)
grid=[]
for hour in range(12):
    row=[f'h = {hour}']
    for day in range(5):
        cells=[a for a in DATA['grade_a01'] if a['dia']==day and a['horario']==hour]
        row.append('<br/>'.join(f'<b>{fixed_label(a["aula"])}</b><br/>{a["recurso"]} / {a["professor"]}' for a in cells) or '')
    grid.append(row)
table(['Horário','Dia 0','Dia 1','Dia 2','Dia 3','Dia 4'],grid,
      [48]+[(CW-48)/5]*5,9.1,row_heights=[27]+[34]*12)
p('* Aula fixa. Manhã: horários 0-5; tarde: 6-11. Os dias 2, 3 e 4 ficaram vazios em A01. '
  'O mínimo de dias do arquivo é metadado e não obriga a distribuir aulas por esses dias.',9.6)
note('Fechando a transformação',
     '<b>Arquivo → 16 aulas → mapa de 32 posições → chaves sorteadas → decisões do decodificador → grade A01.</b><br/>'
     'O custo 65 é a soma de 20 por estabilidade de sala e 45 por estabilidade de horário. '
     'Os outros quatro componentes têm custo zero. A partir daqui, o motor compara A01 com os demais indivíduos.')
end()

# These next two generated pages will follow the eight preserved evolution pages.
start('Como reproduzir e ler o exemplo','PARÂMETROS E EXECUÇÃO')
table(['Parâmetro','Padrão do modelo','Exemplo'],[
 ['População','30','10'],['Gerações','30','4'],['Fração elite','0,2','0,2'],
 ['Fração de mutantes','0,1','0,1'],['Probabilidade de herdar da elite','0,7','0,7'],
 ['Tamanho da lista restrita','3','3'],['Tempo máximo','120 segundos','Sem teto na verificação'],
 ['Critério de parada','geracoes','geracoes'],['Semente do algoritmo / referência','42 / explícita','7 / 42']],
 [230,133,CW-363],10)
p('Este comando usa o mesmo par de arquivos e os mesmos parâmetros genéticos, com o teto padrão '
  'de 120 segundos. Ao completar as quatro gerações no mesmo ambiente, o resultado esperado é '
  '<b>custo 40, 16 aulas alocadas e 42 avaliações</b>.',10.3)
cmd='''$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$instancia = "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
$base = "outputs/ufes/solucoes_construtivas/"
$ref = $base + "iniciais_producao_20260909/construtivos/"
$ref += "toy_UFES/melhor.json"
.\\.venv\\Scripts\\python.exe -m timetable.cli `
    --problema ufes --metodo brkga $instancia `
    --seed 7 --populacao 10 --geracoes 4 `
    --referencia-fixas $ref --seed-referencia 42 `
    --perfil-saida diagnostico'''
h=32+11*len(cmd.splitlines())
c.setFillColor(BLUE);c.roundRect(M,H-y-h,CW,h,7,fill=1,stroke=0)
para('PowerShell na raiz do projeto / Python 3.11.9',M+12,y+9,CW-24,9,bold=True)
for i,line in enumerate(cmd.splitlines()):
    c.setFont('Mono',8);c.setFillColor(INK);c.drawString(M+12,H-y-33-11*i,line)
y+=h+14
p('A interface informa a pasta final no campo “Saída”. A execução diagnóstica usada nesta revisão '
  'chamou o motor em memória, sem substituir campanhas ou iniciais salvas.',10)
note('Dois arquivos Toy têm bytes diferentes',
     'Use a Toy preservada indicada acima com essa referência de produção. A Toy em '
     '<font name="Mono">data/instances/ufes/</font> possui outro hash. '
     'A referência define as fixações; ela não vira um indivíduo da população.')
end()

start('Fontes e conferência do material','RASTREABILIDADE DA REVISÃO')
p('<b>Conceito geral.</b> Gonçalves e Resende. <i>Biased random-key genetic algorithms for combinatorial '
  'optimization.</i> Journal of Heuristics, 17, 487-525, 2011. Identificador: '
  '<link href="https://doi.org/10.1007/s10732-010-9143-1" color="#087f80">10.1007/s10732-010-9143-1</link>. '
  'A representação e as regras específicas deste documento são as do código do projeto.',9.7)
section('O que foi conferido nesta revisão')
p('A Toy foi executada em <b>Python 3.11.9</b>, com semente 7 e referência de semente 42. '
  'Foram observadas as 16 inserções de A01, incluindo opções, lista restrita, chave, índice escolhido '
  'e custos antes e depois. Uma repetição sem instrumentação produziu exatamente a mesma grade e avaliação.',10.1)
p('A execução completa foi repetida: <b>42 avaliações, custos por geração 65 → 50 → 50 → 50 → 40</b>, '
  'mesmo melhor cromossomo e mesma grade. Os dez custos iniciais e o primeiro filho de custo 400 também '
  'foram conferidos. Os excertos de código foram confrontados com os arquivos atuais. '
  'Esta revisão não executou a suíte completa de testes.',10.1)
section('Fontes locais')
p('Motor: <font name="Mono">timetable/solver/brkga/motor.py</font>.<br/>'
  'Decodificador: <font name="Mono">timetable/solver/brkga/ufes.py</font>.<br/>'
  'Leitura e expansão: módulos de <font name="Mono">timetable/problems/ufes/</font>.<br/>'
  'Integração: <font name="Mono">timetable/experiments/brkga.py</font>.<br/>'
  'Cada trecho identifica arquivo e linhas; somente a indentação externa é removida para leitura.',9.7)
section('Identidade da entrada e dos componentes')
for label,key in [('Instância Toy','tests/fixtures/regressao_toy_740/toy_UFES.ctt'),
                  ('Referência de fixações','outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json'),
                  ('Perfil de pesos','config/ufes/pesos_soft.toml'),
                  ('Motor genético','timetable/solver/brkga/motor.py'),
                  ('Decodificador','timetable/solver/brkga/ufes.py')]:
    p(f'<b>{label}</b><br/><font name="Mono">{DATA["hashes"][key]}</font>',8.8,gap=8)
note('Alcance dos resultados',
     'Os diagramas descrevem o algoritmo clássico de uma população, sem busca local, para o modelo da '
     'Universidade Federal do Espírito Santo. O custo 40 é uma solução encontrada, sem certificado de ótimo. '
     'Uma semente e quatro gerações não constituem avaliação científica de desempenho.')
end()
c.save()

# Locate unchanged evolution chapters by content, so reruns accept either edition.
with pdfplumber.open(BASE) as original:
    texts=[p.extract_text() or '' for p in original.pages]
    first=next(i for i,t in enumerate(texts) if '8. Avaliar e verificar a grade' in t)
    last=next(i for i,t in enumerate(texts) if 'A grade final encontrada' in t)
    assert last-first==7
    # Verify every numbered source line in these pages against current source.
    import re
    checked=0
    for text in texts[first:last+1]:
        active=None; end_number=0
        for line in text.splitlines():
            match=re.match(r'(timetable/.*\.py) \| linhas (\d+)-(\d+)',line)
            if match:
                active=match.group(1); end_number=int(match.group(3)); continue
            match=re.match(r'(\d+) (.*)',line)
            if active and match and int(match.group(1))<=end_number:
                number=int(match.group(1))
                actual=(ROOT/active).read_text(encoding='utf-8').splitlines()[number-1].strip()
                assert actual==match.group(2).strip(),(active,number,actual,match.group(2))
                checked+=1
                if number==end_number: active=None

generated=PdfReader(buf); old=PdfReader(BASE)
writer=PdfWriter()
for page in generated.pages[:13]: writer.add_page(page)
for page in old.pages[first:last+1]:
    stream=ContentStream(page.get_contents(),old)
    ops=[]; block=[]; skip=False
    # Original footers are direct drawString blocks at y=28, with x>=46.
    for operands,operator in stream.operations:
        if operator==b'BT': block=[(operands,operator)];skip=False
        elif block:
            block.append((operands,operator))
            if operator==b'Tm' and float(operands[5])==28 and float(operands[4])>=46:
                skip=True
            if operator==b'ET':
                if not skip: ops.extend(block)
                block=[]
        else: ops.append((operands,operator))
    stream.operations=ops;page[NameObject('/Contents')]=stream
    writer.add_page(page)
for page in generated.pages[13:]: writer.add_page(page)
assert len(writer.pages)==23

# One clean footer and sequential numbering on every page.
foot=BytesIO(); fc=canvas.Canvas(foot,pagesize=A4)
for i in range(23):
    fc.setFillColor(white);fc.rect(0,0,W,45,stroke=0,fill=1)
    fc.setStrokeColor(LINE);fc.setLineWidth(.5);fc.line(M,43,W-M,43)
    fc.setFillColor(MUTED);fc.setFont('Body',8)
    fc.drawString(M,28,'Algoritmo genético | termos por extenso | exemplo verificado')
    fc.drawRightString(W-M,28,f'{i+1:02} / 23');fc.showPage()
fc.save(); fr=PdfReader(foot)
for i,page in enumerate(writer.pages): page.merge_page(fr.pages[i])
writer.add_metadata({'/Title':'Algoritmo genético de chaves aleatórias com viés - Toy passo a passo',
                     '/Subject':'Dos dados de entrada ao cromossomo e à grade de horários',
                     '/Author':'Material didático do projeto de tabela-horário UFES',
                     '/Lang':'pt-BR'})
for title,number in [('Diagrama do algoritmo',1),('Dados de entrada',2),('Representação do vetor',4),
                     ('Vetor A01 completo',5),('Decodificação passo a passo',8),
                     ('As 16 inserções',11),('Grade do primeiro vetor A01',12),
                     ('Avaliação e evolução',13),('Melhor grade encontrada',20),
                     ('Reprodução',21),('Fontes e conferência',22)]:
    writer.add_outline_item(title,number)
args.output.parent.mkdir(parents=True,exist_ok=True)
serialized=BytesIO()
writer.write(serialized)
args.output.write_bytes(serialized.getvalue())
(HERE/'manifesto_documento.json').write_text(json.dumps({'paginas':23,'trechos_novos':snippets,
    'linhas_preservadas_conferidas':checked,'entrada_sha256':DATA['hashes'],
    'pdf_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest()},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pdf':str(args.output),'paginas':23,'novos_trechos':len(snippets),
                  'linhas_preservadas_conferidas':checked},ensure_ascii=False))
