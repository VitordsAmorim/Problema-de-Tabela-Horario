"""Abertura do volume de estudo BRKGA com a execução observada na Toy congelada."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from textwrap import dedent
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

REVISAO = "b045f9a28645c1f1f9a57d6abf5ed7388d64841e"
REPO = f"https://github.com/VitordsAmorim/Problema-de-Tabela-Horario/blob/{REVISAO}/"
BRKGA = "timetable/solver/brkga/"
UFES = "timetable/problems/ufes/"
EXPER = "timetable/experiments/"
TOY = "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
PESOS = "config/ufes/pesos_soft.toml"
AZUL = HexColor("#142e42")
VERDE = HexColor("#096665")
CINZA = HexColor("#425b68")
LINHA = HexColor("#ccdad9")
GELO = HexColor("#edf5f3")
LARGURA, ALTURA = A4
MARGEM = 44
AREA = LARGURA - 2 * MARGEM

# Uma linha por inserção do primeiro cromossomo emitido pelo MTRand (semente 7).
# O arredondamento das chaves se aplica exclusivamente à apresentação.
INSERCOES = [
    ("ArcTec#1", "0,076308", 1, 0, "0 / 1", "rB", "Indaco", 100),
    ("TecCos#1", "0,065936", 2, 0, "0 / 3", "rB", "Rosa", 300),
    ("Geotec#2", "0,538496", 3, 1, "0 / 8", "rB", "Scarlatti", 400),
    ("SceCosC#1", "0,679230", 3, 2, "0 / 2", "rC", "Ocra", 200),
    ("Geotec#1", "0,977990", 3, 2, "0 / 9", "rC", "Scarlatti", 110),
    ("ArcTec#3", "0,438409", 23, 1, "1 / 1", "rB", "Indaco", 210),
    ("ArcTec#4", "0,723465", 22, 2, "0 / 0", "rB", "Indaco", 215),
    ("ArcTec#2", "0,779919", 21, 2, "2 / 1", "rB", "Indaco", 315),
    ("Prog#1", "0,072051", 28, 0, "0 / 7", "lab1", "Maria", 415),
    ("Prog#2", "0,268439", 27, 0, "0 / 6", "lab1", "Maria", 320),
    ("Prog#3", "0,499883", 26, 1, "1 / 7", "lab1", "Maria", 520),
    ("SceCosC#3", "0,380941", 72, 1, "2 / 2", "rC", "Ocra", 420),
    ("SceCosC#2", "0,803739", 69, 2, "1 / 2", "rA", "Ocra", 325),
    ("Geotec#3", "0,501120", 75, 1, "1 / 8", "rC", "Scarlatti", 225),
    ("TecCos#2", "0,288146", 76, 0, "0 / 4", "rB", "Rosa", 130),
    ("TecCos#3", "0,909594", 72, 2, "1 / 3", "rB", "Rosa", 230),
]


def link(titulo: str, url: str) -> str:
    return f'<a href="{escape(url)}" color="#096665"><u>{escape(titulo)}</u></a>'


def fonte(titulo: str, caminho: str, linha: int = 1) -> str:
    return link(titulo, f"{REPO}{caminho}#L{linha}")


class Caderno:
    """Diagramação das páginas A4. As quebras acompanham as etapas do exemplo."""

    def __init__(self, canvas: Canvas):
        self.c = canvas
        self.numero = 0
        self.y = 0.0

    def texto(self, texto: str, *, tamanho: float = 11.1, entrelinha: float = 16,
              cor=AZUL, fonte_nome: str = "Estudo", margem: float = 9) -> None:
        estilo = ParagraphStyle("texto", fontName=fonte_nome, fontSize=tamanho,
                                leading=entrelinha, textColor=cor)
        p = Paragraph(texto, estilo)
        _, altura = p.wrap(AREA, ALTURA)
        self.y -= altura
        p.drawOn(self.c, MARGEM, self.y)
        self.y -= margem

    def pagina(self, secao: str, titulo: str, resumo: str) -> None:
        self.numero += 1
        self.c.bookmarkPage(f"etapa{self.numero}")
        self.c.addOutlineEntry(f"{self.numero:02d}   {titulo}", f"etapa{self.numero}")
        self.c.setFont("EstudoBold", 9)
        self.c.setFillColor(VERDE)
        self.c.drawString(MARGEM, ALTURA - 40, f"TABELA-HORÁRIO UFES    /    {secao.upper()}")
        self.c.setStrokeColor(LINHA)
        self.c.line(MARGEM, ALTURA - 51, LARGURA - MARGEM, ALTURA - 51)
        self.y = ALTURA - 70
        self.texto(escape(titulo), tamanho=28, entrelinha=33, fonte_nome="CadernoSerif",
                   margem=10)
        self.texto(resumo, tamanho=12.3, entrelinha=17.8, cor=CINZA, margem=16)

    def subtitulo(self, texto: str) -> None:
        self.texto(texto, tamanho=14.2, entrelinha=19, fonte_nome="EstudoBold", margem=5)

    def tabela(self, colunas: list[float], linhas: list, *, tamanho: float = 9.9,
               espaco: float = 5.3, destaque: int | None = None) -> None:
        celulas = []
        for i, linha in enumerate(linhas):
            estilo = ParagraphStyle("celula", fontName="EstudoBold" if i == 0 else "Estudo",
                                    fontSize=tamanho, leading=tamanho * 1.32,
                                    textColor=white if i == 0 else AZUL)
            celulas.append([Paragraph(str(v), estilo) for v in linha])
        larguras = [AREA * v / sum(colunas) for v in colunas]
        t = Table(celulas, colWidths=larguras, hAlign="LEFT")
        regras = [
            ("BACKGROUND", (0, 0), (-1, 0), AZUL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, HexColor("#f3f6f6")]),
            ("LINEBELOW", (0, 1), (-1, -1), .35, LINHA),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), espaco),
            ("BOTTOMPADDING", (0, 0), (-1, -1), espaco), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]
        if destaque is not None:
            regras.append(("BACKGROUND", (0, destaque), (-1, destaque), HexColor("#d8eeea")))
        t.setStyle(TableStyle(regras))
        _, altura = t.wrap(AREA, ALTURA)
        self.y -= altura
        t.drawOn(self.c, MARGEM, self.y)
        self.y -= 15

    def codigo(self, trecho: str) -> None:
        linhas = dedent(trecho).strip("\n").splitlines()
        tamanho = 9.15
        maior = max(pdfmetrics.stringWidth(linha, "EstudoMono", tamanho) for linha in linhas)
        if maior > AREA - 22:
            raise ValueError(f"Código excede a margem na página {self.numero}")
        altura = len(linhas) * 12.8 + 17
        self.c.setFillColor(GELO)
        self.c.roundRect(MARGEM, self.y - altura, AREA, altura, 4, fill=1, stroke=0)
        self.c.setFillColor(AZUL)
        self.c.setFont("EstudoMono", tamanho)
        for i, linha in enumerate(linhas):
            self.c.drawString(MARGEM + 11, self.y - 17 - i * 12.8, linha)
        self.y -= altura + 13

    def fim(self, *leituras: str) -> None:
        if self.y < 65:
            raise ValueError(f"Conteúdo invade o rodapé na página {self.numero}: {self.y:.1f}")
        self.y = 61
        self.texto("NO CÓDIGO   " + "   ·   ".join(leituras), tamanho=8.7, entrelinha=11.2)
        if self.y < 28:
            raise ValueError(f"Referências longas na página {self.numero}")
        self.c.setStrokeColor(LINHA)
        self.c.line(MARGEM, 32, LARGURA - MARGEM, 32)
        self.c.setFillColor(CINZA)
        self.c.setFont("Estudo", 8.6)
        self.c.drawString(MARGEM, 18, "PPGI / UFES     •     BRKGA e API C++")
        self.c.drawRightString(LARGURA - MARGEM, 18, f"CADERNO    /    {self.numero:02d}")
        self.c.showPage()


def faixa_escolha(g: Caderno) -> None:
    """Mostra quais intervalos de uma chave selecionam cada posição da RCL de três."""
    c = g.c
    x0, x1 = MARGEM + 12, LARGURA - MARGEM - 12
    dx = (x1 - x0) / 3
    y = g.y - 26
    for j, legenda in enumerate(("j = 0", "j = 1", "j = 2")):
        x = x0 + j * dx
        c.setFillColor(VERDE if j == 1 else GELO)
        c.rect(x, y - 14, dx - 1, 18, fill=1, stroke=0)
        c.setFillColor(white if j == 1 else AZUL)
        c.setFont("EstudoBold", 9)
        c.drawCentredString(x + dx / 2, y - 9, legenda)
    posicao = x0 + (x1 - x0) * 0.438409
    c.setFillColor(AZUL)
    c.setStrokeColor(AZUL)
    c.line(posicao, y + 4, posicao, y + 14)
    c.circle(posicao, y + 5, 2.2, stroke=0, fill=1)
    c.setFont("EstudoBold", 9)
    c.drawCentredString(posicao, y + 17, "chave 0,438409…")
    c.setFont("Estudo", 9)
    for j, limite in enumerate(("0", "1/3", "2/3", "1 (excluído)")):
        if j < 3:
            c.drawString(x0 + dx * j, y - 26, limite)
        else:
            c.drawRightString(x1, y - 26, limite)
    g.y = y - 40


def ida_e_volta(g: Caderno) -> None:
    """Fluxo dos dados do primeiro indivíduo entre os dois lados da API."""
    c = g.c
    meio = LARGURA / 2
    y = g.y - 51
    for x, titulo, rotulo in [(MARGEM, "C++", "Motor genético"),
                              (LARGURA - MARGEM - 110, "Python", "Decodificador UFES")]:
        c.setFillColor(GELO)
        c.roundRect(x, y, 110, 47, 4, fill=1, stroke=0)
        c.setFillColor(AZUL)
        c.setFont("EstudoBold", 13)
        c.drawCentredString(x + 55, y + 27, titulo)
        c.setFont("Estudo", 9.5)
        c.drawCentredString(x + 55, y + 12, rotulo)
    esquerda, direita = MARGEM + 119, LARGURA - MARGEM - 119
    c.setStrokeColor(VERDE)
    c.setFillColor(VERDE)
    c.setFont("Estudo", 9.5)
    for de, para, altura, legenda in [
        (esquerda, direita, y + 33, "cromossomo de 16 chaves"),
        (direita, esquerda, y + 4, "classificação (0, 0, 0, 230) e identidade"),
    ]:
        c.drawCentredString(meio, altura + 5, legenda)
        c.line(de, altura, para, altura)
        recuo = 5 if para > de else -5
        c.line(para - recuo, altura + 3, para, altura)
        c.line(para - recuo, altura - 3, para, altura)
    g.y = y - 16


def roteiro(g: Caderno) -> None:
    g.pagina("Guia de estudo", "Do cromossomo à tabela-horário",
             "Como uma biblioteca genética em C++ produz uma grade da UFES com a ajuda de "
             "um decodificador em Python. Acompanhe uma execução real, do primeiro gene "
             "à melhor grade encontrada.")
    g.texto("<b>BRKGA</b> significa <i>Biased Random-Key Genetic Algorithm</i>, um algoritmo "
            "genético de chaves aleatórias com viés. O viés é a maior probabilidade de "
            "herdar um gene de um dos melhores indivíduos, chamado elite. "
            "<b>API</b> é a interface de programação pela qual o projeto usa a biblioteca.")
    g.subtitulo("Quem sabe o quê?")
    g.texto("A <b>brkgaAPI</b> sabe criar, cruzar e ordenar vetores de números. Para avaliar "
            "um vetor, ela chama uma função do projeto. Essa função conhece as aulas, monta a "
            "grade e devolve sua classificação. É o padrão de uso da biblioteca. A UFES definiu "
            "o significado das chaves, as regras da grade e a maneira de comparar as soluções.")
    g.tabela([22, 40, 38], [
        ["Quem age", "O que recebe", "O que entrega"],
        ["Python · preparo", "Instância UFES, pesos e referência das aulas fixas",
         "Um decodificador pronto para avaliar muitos vetores"],
        ["C++ · evolução", "Tamanho do vetor, população, parâmetros, semente e funções",
         "Um vetor de chaves a cada avaliação"],
        ["Python · avaliação", "Vetor e contexto UFES já preparado",
         "Grade em memória e classificação devolvida ao C++"],
        ["C++ e Python", "Classificações dos indivíduos", "Nova população no C++ e melhor "
         "grade factível guardada em Python"],
    ])
    g.subtitulo("Escolha por onde começar")
    for inicio, intervalo, assunto in [
        (2, "02–03", "Preparar as entradas e localizar o gene de uma aula."),
        (4, "04–06", "Refazer uma decisão, ler a grade e calcular a função objetivo."),
        (7, "07–08", "Ver os argumentos da API e a ida e volta de um cromossomo."),
        (9, "09–11", "Cruzar dois pais, ler o resultado e identificar as adaptações."),
        (12, "12–13", "Rodar a Toy no seu computador e conferir o que aprendeu."),
    ]:
        g.texto(f'<a href="#etapa{inicio}" color="#096665"><b>{intervalo}</b></a>   {assunto}',
                tamanho=10.7, entrelinha=14.4, margem=3)
    g.texto("Após a página 13 começam os anexos históricos, com a própria numeração. "
            "A UFES usa uma chave por aula nas novas execuções. Os exemplos antigos com duas "
            "chaves documentam a variante que essas coletas executaram.", tamanho=9.6,
            entrelinha=13.5, cor=CINZA, margem=0)
    g.fim(fonte("Guia do projeto", "docs/BRKGA_E_CPLEX.md", 50),
          link("Biblioteca original", "https://mauricio.resende.info/src/brkgaAPI/"))


def preparar(g: Caderno) -> None:
    g.pagina("Entrada", "Da instância ao decodificador",
             "Uma disciplina ocupa uma linha do arquivo. Cada encontro semanal vira uma "
             "aula com identificador próprio. É sobre esses encontros que os genes atuam.")
    g.texto("Na Toy congelada, <b>ArcTec</b> tem quatro encontros, 42 estudantes e o docente "
            "Indaco. A expansão cria ArcTec#1, #2, #3 e #4. Só a sala rB, com 50 lugares, "
            "atende à turma. rA tem 32 lugares e rC tem 40. O laboratório tem outro tipo. "
            "O primeiro encontro está fixado no dia 0, horário 1.")
    g.codigo("""
        from pathlib import Path
        from timetable.experiments.brkga import preparar

        toy = Path("tests/fixtures/regressao_toy_740/toy_UFES.ctt")
        base = Path("outputs/ufes/solucoes_construtivas")
        ref = (base / "iniciais_producao_20260909" / "construtivos"
               / "toy_UFES" / "melhor.json")
        dec, entrada = preparar("ufes", toy, referencia=ref,
                                seed_referencia=42, rcl_tamanho=3,
                                chave_compartilhada=True)
    """)
    g.tabela([25, 75], [
        ["Argumento", "Para que serve"],
        ["toy", "Descreve disciplinas, recursos, currículos, turnos, fixações e "
         "indisponibilidades. A expansão desta Toy produz 16 aulas, cinco delas fixas."],
        ["ref e 42", "Carregam e conferem a grade de referência, seu manifesto e a semente de "
         "construção. O horário fixo vem da instância e o professor fixo é vinculado pela "
         "referência compatível. Sala explícita também é obrigatória."],
        ["3 e True", "Permitem até três inserções na lista restrita e usam uma chave por aula. "
         "Os seis pesos vêm do perfil canônico carregado pelo contexto."],
    ])
    g.texto("<b>O retorno.</b> dec contém as aulas, seus candidatos estáticos, o avaliador "
            "e as fixações docentes. entrada guarda metadados, incluindo versão do decoder, "
            "tamanho do cromossomo e origem dos pesos. Uma grade vazia inicia cada decodificação. "
            "A população genética nasce do gerador aleatório.")
    g.texto("<b>O que fica pronto antes da busca?</b> O contexto lê o CTT, expande as aulas "
            "e monta o domínio de cada uma (pares de período e recurso). O decoder combina "
            "cada par com os docentes elegíveis e filtra as triplas pelas regras obrigatórias "
            "em uma grade vazia com as fixações docentes. A lista resultante é reutilizada "
            "a cada cromossomo. A ocupação será conferida novamente a cada inserção.")
    g.fim(fonte("Instância Toy", TOY, 13), fonte("montar_contexto", UFES+"contexto.py", 33),
          fonte("preparar", EXPER+"brkga.py", 40), fonte("DecodificadorUFES", BRKGA+"ufes.py", 17))


def representar(g: Caderno) -> None:
    g.pagina("Representação", "Onde está a chave de cada aula?",
             "Um cromossomo é um vetor de números reais no intervalo [0, 1). O valor zero "
             "é permitido. O valor um fica fora. A posição identifica a aula e o valor orienta "
             "duas decisões durante a construção.")
    por_id = sorted((a[0], a[1]) for a in INSERCOES)
    linhas = [["i", "Aula", "Chave", "i", "Aula", "Chave"]]
    for i in range(8):
        linhas.append([i, *por_id[i], i + 8, *por_id[i + 8]])
    g.tabela([5, 18, 19, 5, 18, 19], linhas)
    g.texto("O quadro traz o <b>primeiro vetor emitido pelo C++</b> com semente 7. Os "
            "identificadores estão em ordem textual fixa. Assim, <b>x[2] = 0,438409…</b> "
            "pertence sempre a ArcTec#3, mesmo quando essa é a sexta aula escolhida. Os "
            "números impressos foram arredondados. Os cálculos usaram as chaves em "
            "precisão dupla, sem o arredondamento da tabela.")
    g.subtitulo("Uma ou duas chaves por aula")
    g.texto("<b>Uma chave (padrão UFES).</b> x[i] desempata a prioridade da aula e seleciona "
            "a posição na lista de candidatos. Se duas aulas empatarem em fixação e em número "
            "de opções, a menor chave dá precedência. Para aquela aula, uma chave baixa também "
            "favorece uma posição inicial da lista.")
    g.texto("<b>Duas chaves.</b> O vetor tem 32 posições nesta Toy. x[i] serve à prioridade "
            "e x[16+i] serve à escolha. Para ArcTec#3, são x[2] e x[18]. Na CLI, use "
            "<b>--genes-por-aula 2</b> na UFES. O ITC usa uma chave e um decodificador próprio. "
            "As páginas seguintes acompanham o padrão UFES.")
    g.texto("Aqui, “codificar” significa escolher essa representação. O projeto gera "
            "as chaves diretamente. Valores diferentes no mesmo intervalo escolhem a mesma "
            "posição da lista. Se a ordem das aulas e as escolhas se mantêm, a grade se repete.",
            tamanho=10.2,
            entrelinha=14.4, cor=CINZA)
    g.fim(fonte("Índice e deslocamento das chaves", BRKGA+"ufes.py", 25),
          fonte("Validação do vetor", BRKGA+"motor.py", 99),
          fonte("Opções da CLI", EXPER+"brkga_cli.py", 43))


def decodificar(g: Caderno) -> None:
    g.pagina("Decodificação", "Refaça a sexta escolha",
             "Cinco aulas fixas já entraram. Para decidir a próxima aula, o decoder conta as "
             "opções ainda admissíveis de cada aula pendente. Uma opção é uma tripla de "
             "período, recurso e professor.")
    g.subtitulo("Por que ArcTec#3?")
    g.texto("A regra de menor domínio disponível (MRV) trata primeiro a aula com menos "
            "opções, dentro do mesmo grupo de fixação. ArcTec#3 começa com 26 triplas "
            "possíveis. No dia 0, o horário 1 já está "
            "ocupado por ArcTec#1. O horário 2 conflita com SceCosC#1 pelo currículo EC_1, "
            "mesmo com outros docentes e salas. O horário 3 conflita com TecCos#1. Sobram "
            "<b>23</b>. ArcTec#3, #4 e #2 empatam com 23 opções. Suas chaves são 0,438409, "
            "0,723465 e 0,779919. A menor faz #3 entrar primeiro.")
    g.codigo("""
        # Ordem de prioridade, da primeira comparação à última
        (not aula.eh_fixa, numero_de_opcoes, chave_de_prioridade, id_aula)
    """)
    g.subtitulo("Qual das 23 opções ela recebe?")
    g.texto("Para cada tripla admissível, o avaliador incremental calcula a função objetivo "
            "(FO) que a "
            "grade parcial teria após a inserção. A lista restrita de candidatos (RCL) retém "
            "as três menores FOs. Empates seguem dia, horário, código do recurso e docente.")
    g.tabela([11, 15, 15, 15, 22, 22], [
        ["Índice j", "Dia", "Horário", "Recurso", "Professor", "FO parcial"],
        ["0", "0", "0", "rB", "Indaco", "115"],
        ["1", "1", "1", "rB", "Indaco", "210"],
        ["2", "2", "1", "rB", "Indaco", "210"],
    ], destaque=2)
    g.codigo("""
        # len(rcl) = 3. O índice começa em zero.
        j = int(0.438409 * 3)       # int(1.315227) = 1
        # Alocação: ArcTec#3, dia 1, horário 1, sala rB, Indaco.
    """)
    faixa_escolha(g)
    g.texto("Antes da inserção, a FO parcial era 110. A posição escolhida acrescenta "
            "uma aula isolada ao currículo e leva a FO a 210. A chave permite escolher "
            "qualquer posição da RCL, inclusive uma inserção localmente mais cara. Com uma "
            "única opção, j sempre vale zero. Com zero opções, a aula é retirada das pendentes "
            "e conta como faltante ao final.")
    g.fim(fonte("Filtro de ocupação", UFES+"solution/operacoes.py", 20),
          fonte("Prioridade e RCL", BRKGA+"ufes.py", 63),
          fonte("Custo após a inserção", UFES+"evaluation/incremental.py", 100))


def grade(g: Caderno) -> None:
    g.pagina("Grade observada", "As 16 inserções do mesmo vetor",
             "Leia de cima para baixo. Cada linha usa a grade deixada pela linha anterior. "
             "Os dias, horários e índices da RCL começam em zero.")
    linhas = [["Passo", "Aula", "Opções", "j", "Dia / h", "Recurso", "Professor", "FO"]]
    for passo, (aula, _, opcoes, j, periodo, recurso, prof, custo) in enumerate(INSERCOES, 1):
        linhas.append([passo, aula, opcoes, j, periodo, recurso, prof, custo])
    g.tabela([8, 19, 11, 5, 14, 12, 20, 9], linhas, tamanho=9.6, espaco=5, destaque=6)
    g.texto("<b>Opções</b> conta todas as triplas admissíveis para a aula naquele instante. "
            "<b>j</b> indexa somente as melhores, até o limite da RCL. No passo 12, por "
            "exemplo, 72 triplas concorrem e a aula recebe a segunda das três retidas.")
    g.texto("<b>Como a FO pode cair ao acrescentar uma aula?</b> Compactação avalia se há "
            "aula vizinha no mesmo currículo e dia. Uma nova aula pode deixar outra menos "
            "isolada. Cada FO da última coluna já é o total da grade naquele passo. Para "
            "encontrar a FO final, leia a última linha.")
    g.codigo("""
        # As três linhas do decoder que efetivam cada escolha.
        escolha = cromossomo[self.inicio_escolhas + self.indice[aid]]
        candidato = rcl[int(escolha * len(rcl))][2]
        alocar(sol, ctx.problema, aula, *candidato)
    """)
    g.fim(fonte("Construção completa", BRKGA+"ufes.py", 51),
          fonte("Mudança da grade por alocação", UFES+"solution/operacoes.py", 84))


def avaliar(g: Caderno) -> None:
    g.pagina("Validação e objetivo", "De onde vêm os 230 pontos?",
             "Fechada a grade, o avaliador completo confere os dados das alocações e apura "
             "as seis penalidades. A FO é a soma de cada quantidade multiplicada pelo seu peso.")
    g.tabela([22, 50, 9, 9, 10], [
        ["Componente", "Unidade contada", "Qtd.", "Peso", "Custo"],
        ["Estabilidade de sala", "Recursos distintos além do primeiro, por disciplina.",
         2, 5, 10],
        ["Estabilidade de horário", "Aulas fora do horário mais frequente de sua disciplina, "
         "considerando todos os dias.", 4, 5, 20],
        ["Janelas do professor", "Horários vagos entre duas aulas do mesmo professor no dia, "
         "inclusive entre turnos.", 0, 50, 0],
        ["Compactação do currículo", "Horários ocupados sem aula vizinha em h−1 ou h+1 "
         "no mesmo currículo e dia.", 2, 100, 200],
        ["Turno de optativas", "Vínculos optativos com turno definido descumprido por uma "
         "aula sem vínculo obrigatório.", 0, 100, 0],
        ["Sobrecarga do professor", "Manhã e noite no mesmo dia ou noite e manhã seguinte, "
         "sem ligação circular entre dias extremos.", 0, 1000, 0],
    ], tamanho=9.75, espaco=5.7)
    g.texto("<b>10 + 20 + 0 + 200 + 0 + 0 = 230.</b> Por exemplo, Geotec usa rB e rC, "
            "e SceCosC usa rC e rA. Cada disciplina acrescenta uma unidade de instabilidade "
            "de sala. As demais usam um recurso cada.")
    g.texto("Você pode conferir também as duas isoladas na página 5. No dia 1, o currículo "
            "EC_1 ocupa os horários 1, 2, 3 e 7. Só o 7 fica isolado. CC_1 ocupa 3, 7 e 8. "
            "Só o 3 fica isolado. Isso explica os 200 pontos da maior parcela.")
    g.subtitulo("O que torna essa grade publicável?")
    g.texto("As 16 aulas estão alocadas exatamente uma vez. O avaliador verifica conflitos "
            "de professor, disciplina, recurso e currículo (incluindo vínculos optativos), "
            "elegibilidade docente, tipo e capacidade do recurso, horizonte, turnos "
            "obrigatórios, indisponibilidades e fixações. A verificação completa aprova "
            "essa grade. O decoder registra zero faltantes e zero outras violações.")
    g.texto("No callback, <b>validar</b> avalia a grade novamente e confere o resultado e os "
            "professores fixos. Um resultado inconsistente gera erro. Uma grade parcial pode "
            "ter FO pequena e ainda assim ficar atrás de qualquer factível.")
    g.fim(fonte("Pesos operacionais", PESOS, 3),
          fonte("Avaliador completo", UFES+"evaluation/avaliador.py", 212),
          fonte("Conferência do decoder", BRKGA+"ufes.py", 94))


def chamada(g: Caderno) -> None:
    g.pagina("Interface da biblioteca", "O que eu passo para a API?",
             "No seu código Python, a busca recebe três informações principais. A ponte "
             "converte essa chamada para a assinatura nativa da biblioteca local.")
    g.codigo("""
        from timetable.solver.brkga.hibrido import buscar
        from timetable.solver.brkga.motor import ParametrosBRKGA

        parametros = ParametrosBRKGA(
            populacao=10, geracoes=2, fracao_elite=0.20,
            fracao_mutantes=0.10, probabilidade_elite=0.70,
            criterio_parada="geracoes", tempo_max_s=None,
        )
        busca = buscar(dec, seed=7, parametros=parametros)
    """)
    g.texto("<b>dec</b> é o objeto preparado na página 2. A busca usa seu tamanho e seus "
            "métodos decodificar e validar. <b>seed=7</b> inicializa o gerador do motor "
            "genético. <b>parametros</b> controla a reprodução e a parada. A semente 42 "
            "serviu antes para conferir a referência das fixas.")
    g.subtitulo("A chamada que ctypes monta na DLL")
    g.codigo("""
        executar_brkga(n, p, pe, pm, rho, seed, geracoes, por_tempo,
                       avaliar, registrar, erro, capacidade)
    """)
    g.tabela([29, 20, 51], [
        ["Argumentos, na ordem", "Neste exemplo", "Leitura"],
        ["n, p", "16, 10", "Comprimento de um vetor em genes e número de indivíduos."],
        ["pe, pm, rho", "0,20 · 0,10 · 0,70", "Frações de elite e mutantes e probabilidade "
         "de herdar uma posição do pai elite."],
        ["seed, geracoes, por_tempo", "7, 2, 0", "Semente MTRand, limite de gerações e "
         "indicador de parada temporal. Em modo temporal o Python acompanha os segundos."],
        ["avaliar, registrar", "Duas funções", "Endereços que o C++ chama para pontuar um "
         "vetor e para relatar uma população completa."],
        ["erro, capacidade", "Buffer, 2048", "Memória e tamanho reservados para mensagens "
         "de erro nativo."],
    ], tamanho=9.65)
    g.texto("A instância, os pesos, os candidatos e a referência continuam no Python, "
            "acessíveis por dec. A DLL recebe o comprimento do cromossomo e um caminho "
            "para pedir sua avaliação.", tamanho=10.3, entrelinha=14.7)
    g.fim(fonte("buscar e tipos ctypes", BRKGA+"hibrido.py", 20),
          fonte("Chamada à DLL", BRKGA+"hibrido.py", 145),
          fonte("Assinatura C", BRKGA+"native/ponte.cpp", 30))


def callback(g: Caderno) -> None:
    g.pagina("Comunicação Python e C++", "Uma avaliação atravessa a ponte",
             "Um callback é uma função que você entrega a outra função para que ela a chame "
             "quando precisar. Aqui o C++ chama o Python uma vez por indivíduo novo.")
    ida_e_volta(g)
    g.tabela([25, 75], [
        ["Etapa", "Acompanhe o primeiro indivíduo"],
        ["1 · C++ → Python", "DecodificadorPonte::decode recebe o vetor e chama avaliar com "
         "o endereço das chaves, tamanho 16, geração 0 e um endereço para gravar a resposta."],
        ["2 · Python", "avaliar copia as chaves para uma tupla, confere tamanho e intervalo, "
         "chama dec.decodificar e dec.validar. É aqui que se constrói a grade de FO 230."],
        ["3 · Python → C++", "O callback escreve os campos (0, 0, 0, 230, id) na estrutura "
         "AvaliacaoC e devolve o código de controle 0. A grade continua no Python."],
        ["4 · C++", "O motor associa o vetor à sua fitness, ordena a população e seleciona "
         "os pais. Quando a população está completa, registrar envia os valores ao Python "
         "para atualizar a trajetória."],
    ])
    g.subtitulo("Como a biblioteca decide quem está na frente")
    g.codigo("""
        (nao_factivel, outras_violacoes, faltantes, FO, cromossomo)
    """)
    g.texto("A comparação é <b>lexicográfica</b>. Lê-se da esquerda para a direita. No "
            "primeiro campo diferente, vence o menor valor. Uma grade completa com "
            "<b>(0, 0, 0, 230)</b> vem antes de uma parcial com <b>(1, 0, 1, 5)</b>. "
            "Entre duas grades factíveis, FO 55 vem antes de FO 230. Se os quatro campos "
            "empatarem, os vetores de chaves são comparados posição a posição.")
    g.texto("O campo <b>id</b> representa a identidade da grade. O Python calcula um hash "
            "das alocações ordenadas e associa um inteiro a cada hash observado. O registro "
            "usa esse inteiro para contar grades distintas. Já o <b>retorno inteiro do "
            "callback</b> serve ao controle de execução. Um retorno 1 solicita a interrupção.")
    g.texto("A melhor grade factível já vista fica guardada por cópia no Python. Só uma "
            "melhora estrita da FO troca essa cópia. Assim, duas grades factíveis de mesmo "
            "custo podem trocar de posição na população e a incumbente continuar a mesma.")
    g.codigo("""
        # Resposta do callback Python, escrita na memória indicada pelo C++.
        saida[0] = AvaliacaoC(not res.factivel, res.violacoes, res.faltantes,
                              res.objetivo, identidade)
        return 0
    """)
    g.fim(fonte("DecodificadorPonte::decode", BRKGA+"native/ponte.cpp", 17),
          fonte("avaliar e registrar", BRKGA+"hibrido.py", 71),
          fonte("Fitness::operator<", BRKGA+"native/fitness.h", 13))


def evoluir(g: Caderno) -> None:
    g.pagina("Evolução", "Como nasce o primeiro filho?",
             "A geração zero tem dez vetores produzidos por MTRand. O C++ chama o decoder "
             "para cada um. Nesta execução, todos os dez geraram grades factíveis.")
    g.tabela([25] + [7.5] * 10, [
        ["Avaliação nº", *range(1, 11)],
        ["FO", 230, 145, 210, "<b>55</b>", 145, 150, 145, 245, "<b>140</b>", 235],
    ], tamanho=9.5, espaco=6)
    g.texto("Com P = 10 e frações 0,20 e 0,10, o motor copia as duas elites (nº 4 e nº 9), "
            "produz sete filhos e cria um mutante. Para cada filho, sorteia um pai entre as "
            "elites e outro entre os oito restantes. Para cada gene, um novo sorteio u "
            "escolhe o valor da elite se u &lt; 0,70 e o do outro pai nos demais casos.")
    g.subtitulo("Seis posições do cruzamento observado")
    g.tabela([18, 19, 21, 20, 22], [
        ["Posição", "Elite nº 9", "Outro pai nº 1", "Filho nº 11", "Origem"],
        ["x[0]", "0,975140", "0,076308", "0,076308", "Pai nº 1"],
        ["x[1]", "0,274259", "0,779919", "0,779919", "Pai nº 1"],
        ["x[2]", "0,169101", "0,438409", "0,169101", "Elite nº 9"],
        ["x[3]", "0,876701", "0,723465", "0,723465", "Pai nº 1"],
        ["x[4]", "0,909182", "0,977990", "0,977990", "Pai nº 1"],
        ["x[5]", "0,197533", "0,538496", "0,197533", "Elite nº 9"],
    ])
    g.texto("Nas 16 posições, o filho herdou dez chaves da elite e seis do outro pai. "
            "A probabilidade de 70% vale para cada sorteio. O C++ chama o decoder para o "
            "filho inteiro e obtém FO 140. A FO dos pais não entra nesse cálculo.")
    g.subtitulo("O que precisa de nova avaliação?")
    g.texto("As elites levam a classificação já conhecida. Cada filho e cada mutante "
            "precisam ser decodificados. Um mutante é um vetor inteiramente novo. Aqui "
            "a primeira geração acrescentou sete avaliações de filhos e uma de mutante.")
    g.fim(fonte("Geração inicial", BRKGA+"native/upstream/BRKGA.h", 289),
          fonte("Seleção, cruzamento e mutantes", BRKGA+"native/upstream/BRKGA.h", 307))


def resultado(g: Caderno) -> None:
    g.pagina("Leitura do resultado", "Das 26 avaliações à melhor grade",
             "Uma geração é a formação de uma nova população. Uma avaliação é a "
             "decodificação e validação de um indivíduo. O projeto registra ambas.")
    g.tabela([17, 26, 29, 28], [
        ["Geração", "Avaliações acumuladas", "Factíveis na população", "Melhor FO até aqui"],
        ["0 · inicial", 10, "10 de 10", 55], [1, 18, "10 de 10", 55],
        [2, 26, "10 de 10", 45],
    ], destaque=3)
    g.texto("O vetor que estudamos foi o primeiro a ser avaliado (230). O melhor da "
            "população inicial foi o quarto (55). A primeira geração manteve 55, e a "
            "segunda encontrou 45. Redecodificar o melhor cromossomo reproduziu a mesma "
            "grade, a factibilidade e os 45 pontos.")
    g.codigo("""
        # A contagem vale para gerações completas.
        E = max(1, int(P * fracao_elite))
        M = int(P * fracao_mutantes)
        filhos = P - E - M
        avaliacoes = P + G * (P - E)     # 10 + 2 * (10 - 2) = 26
    """)
    g.texto("O arquivo-base da CLI UFES usa P=30, 30 gerações, frações 0,20 e 0,10, "
            "herança 0,70 e RCL 3. Isso dá 6 elites, 21 filhos e 3 mutantes por geração. "
            "Há um teto de segurança de 180 s. As 750 avaliações previstas só ocorrem se "
            "as 30 gerações couberem no teto. O exercício usa P=10 e G=2 para poder segui-lo.")
    g.subtitulo("Onde procuro a resposta no Python e no registro?")
    g.tabela([37, 63], [
        ["Em ResultadoBRKGA", "No registro de execução da CLI"],
        ["inicial e melhor.resultado", "antes.avaliacao é o melhor da população inicial. "
         "depois guarda grade e avaliação da melhor factível encontrada."],
        ["geracoes, avaliacoes e trajetoria", "orcamento distingue gerações completas, "
         "avaliações iniciadas e concluídas. O perfil diagnóstico permite inspecionar "
         "a trajetória e o melhor cromossomo."],
        ["melhor é None", "status = sem_solucao_admissivel e depois é nulo. O sistema "
         "continua distinguindo ausência de grade factível e erro técnico."],
    ], tamanho=9.65)
    g.texto("Em modo temporal, a verificação do prazo pode interromper uma decodificação "
            "ou uma geração. A melhor factível já aceita no prazo pode vir de uma geração "
            "incompleta. Esta Toy exemplifica o mecanismo, sem estimar desempenho ou ótimo.",
            tamanho=9.8, entrelinha=13.5)
    g.fim(fonte("Configuração-base", "config/ufes/brkga.toml"),
          fonte("ResultadoBRKGA", BRKGA+"motor.py", 83),
          fonte("Registro de execução", EXPER+"brkga.py", 145))


def adaptacoes(g: Caderno) -> None:
    g.pagina("Método e implementação", "O que é padrão? O que a UFES adaptou?",
             "O projeto usa o mecanismo evolutivo clássico da brkgaAPI de Toso e Resende, "
             "com adaptações na integração e na classificação dos indivíduos.")
    g.tabela([25, 75], [
        ["Camada", "O que acontece nesta implementação"],
        ["BRKGA clássico", "População de chaves aleatórias, cópia das elites, um pai elite e "
         "um não elite por filho, herança enviesada por posição e mutantes aleatórios. O "
         "motor segue os operadores e o gerador MTRand da distribuição fixada."],
        ["Decodificador do problema", "A biblioteca prevê que o usuário forneça decode. "
         "Na UFES, o projeto define os genes por aula, a prioridade às fixas, a regra de "
         "menor número de opções, a RCL e o avaliador com seis componentes."],
        ["Fitness adaptada", "O original armazena um double por fitness. O projeto usa "
         "Fitness com a ordem lexicográfica da página 8. Preserva as prioridades de "
         "factibilidade e dá desempate reprodutível por cromossomo."],
        ["Quantidade de elites", "O build garante pelo menos uma elite. Com P=3 e fração "
         "0,2, o piso de 0,6 é zero e o projeto reserva uma elite para o cruzamento."],
        ["Ponte e execução", "ctypes carrega a DLL no próprio processo. A ponte fornece "
         "avaliação e registro, propaga interrupções e configura uma população e uma thread. "
         "A evolução é clássica, sem busca local."],
        ["Compilação", "Há ajustes de sintaxe para C++17, execução sem OpenMP e liberação "
         "de memória se a inicialização for interrompida. A busca confere a DLL e as "
         "fontes contra o manifesto de compilação."],
    ], tamanho=10.0, espaco=6.2)
    g.texto("<b>Como conferir a procedência.</b> As fontes recebidas estão em "
            "timetable/solver/brkga/native/upstream/. origem.json identifica a revisão "
            "c0c6460a da biblioteca e os hashes. A compilação escreve as cópias adaptadas, "
            "adaptacoes.patch, a DLL e compilacao.json em .tmp/brkga_api/.")
    g.codigo("""
        // Ponte C++: o construtor já cria e avalia a população inicial.
        MTRand rng(seed);
        BRKGA<DecodificadorPonte, MTRand> algoritmo(
            n, p, pe, pm, rho, decoder, rng, 1, 1);
        // No laço da ponte, algoritmo.evolve() avança uma geração.
    """)
    g.texto("<b>Qual motor estou usando?</b> A CLI do BRKGA usa o motor Python por padrão. "
            "A opção <b>--motor-brkga api_cpp</b> ativa o híbrido na UFES. Os dois usam o "
            "mesmo decoder UFES para um dado vetor. O motor Python usa random.Random e gera "
            "mutantes antes dos filhos. Com a mesma semente, as populações dos dois motores "
            "podem diferir.")
    g.texto("Nos anexos, a configuração histórica cfg3 usou dois genes, P=20, elite "
            "0,3061, mutantes 0,105, herança 0,6875 e RCL 2. Esses valores identificam "
            "aquela coleta.", tamanho=9.8, entrelinha=13.2)
    g.fim(fonte("Origem e hashes", BRKGA+"native/origem.json"),
          fonte("Patch do build", BRKGA+"compilar_api.py", 29),
          link("Artigo da brkgaAPI", "https://doi.org/10.1080/10556788.2014.890197"))


def reproduzir(g: Caderno) -> None:
    g.pagina("Laboratório", "Rode o exemplo na sua máquina",
             "Use o PowerShell na raiz do repositório com o Python 3.11.9 da .venv. "
             "O exercício acompanha apenas a Toy congelada e a sua referência compatível.")
    g.subtitulo("1. Execute o exercício que mostra as chaves")
    g.codigo(r"""
        $py = ".\.venv\Scripts\python.exe"
        $env:PYTHONHASHSEED = "0"
        $env:PYTHONUTF8 = "1"
        & $py notebooks/brkga_toy/estudar_api_ufes.py
    """)
    g.texto("Se o checkout ainda precisa da DLL ou o verificador pedir recompilação, "
            "com g++ no PATH execute o comando abaixo uma vez e repita o exercício. "
            "O suporte usado neste caderno é Windows x64 com MinGW.")
    g.codigo(r"""
        & $py -m timetable.solver.brkga.compilar_api
    """)
    g.texto("O exercício usa um observador que guarda a primeira tupla recebida da DLL e "
            "encaminha cada chamada ao decoder original. Leia a linha de x[2], o total "
            "230 e a trajetória 55, 55, 45. O PDF traz uma cópia do script na lista de "
            "arquivos anexados. Para executá-lo, use a pasta indicada no comando.")
    g.subtitulo("2. Faça a mesma busca pela CLI para obter um registro")
    g.codigo(r"""
        $toy = "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
        $base = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
        $ref = Join-Path $base "construtivos/toy_UFES/melhor.json"
        $opcoes = @(
            "--problema", "ufes", "--metodo", "brkga", $toy,
            "--motor-brkga", "api_cpp", "--genes-por-aula", "1",
            "--referencia-fixas", $ref, "--seed-referencia", "42",
            "--seed", "7", "--populacao", "10", "--geracoes", "2",
            "--criterio-parada", "geracoes", "--perfil-saida", "diagnostico"
        )
        & $py -m timetable.cli @opcoes
    """)
    g.texto("A CLI imprime o diretório do teste e, concluídas as duas gerações, informa "
            "<b>FO 45, factível, 2 gerações e 26 avaliações</b>. O teto de segurança do TOML "
            "se aplica à CLI. O exercício em memória usa apenas o número de gerações. "
            "Para a Toy corrente em data/instances/ufes/, use uma referência produzida "
            "para aquela entrada. Os dois arquivos chamados toy_UFES.ctt têm bytes diferentes.")
    g.fim(fonte("CLI do BRKGA", EXPER+"brkga_cli.py", 36),
          fonte("Compilação e conferência", BRKGA+"compilar_api.py", 60),
          fonte("Preparação do ambiente", "docs/EXECUCAO_WINDOWS.md"))


def experimentar(g: Caderno) -> None:
    g.pagina("Exercício comentado", "Mude uma chave e preveja a grade",
             "No primeiro vetor da DLL, ArcTec#3 tem prioridade 0,438409… e recebe a "
             "segunda opção da RCL. Troque apenas esse gene por 0,10. Tente prever a "
             "consequência antes de consultar a saída.")
    g.codigo("""
        # No exercício, vetor contém o primeiro cromossomo capturado.
        y = list(vetor)
        y[dec.indice["ArcTec#3"]] = 0.10
        alterado = dec.decodificar(tuple(y))
        dec.validar(alterado)
        print(alterado.factivel, alterado.objetivo)   # True 240.0
    """)
    g.texto("<b>Qual decisão mudou?</b> ArcTec#3 continua na sexta posição porque 0,10 "
            "ainda é menor que as chaves de #4 e #2. Agora o índice da RCL é "
            "piso(3 × 0,10) = 0. A aula vai ao dia 0, horário 0. O custo parcial nesse "
            "passo cai de 210 para 115.")
    g.texto("<b>O que acontece até a última aula?</b> Seis alocações mudam. A FO final "
            "sobe de 230 para 240, com 10 de salas, 30 de horários, 100 de janelas e "
            "100 de compactação. O custo local menor altera as opções disponíveis para "
            "as aulas seguintes.")
    g.texto("<b>Como isolar apenas a escolha?</b> Prepare outro decodificador com "
            "chave_compartilhada=False. Use <b>vetor + vetor</b> como cromossomo de 32 genes "
            "para reproduzir a primeira grade. Depois use <b>vetor + tuple(y)</b>. As "
            "prioridades ficam no primeiro bloco e só a escolha de ArcTec#3 muda no segundo. "
            "Neste caso, o resultado volta a ser a grade de FO 240.")
    g.subtitulo("Mapa para continuar a leitura")
    g.texto("O ponto de entrada está em <b>timetable/experiments/brkga.py</b> (preparar e "
            "executar). Em <b>timetable/solver/brkga/</b>, abra <b>ufes.py</b> para a "
            "construção, <b>hibrido.py</b> para os callbacks, <b>native/ponte.cpp</b> para "
            "a chamada nativa e <b>native/fitness.h</b> para a comparação. Os links no "
            "rodapé de cada página abrem o código na revisão estudada.")
    g.texto("Revisão do código estudado <b>b045f9a</b> · Python 3.11.9 · DLL SHA-256 "
            "<b>b8ec05d67bd1…</b>. O notebook brkga_toy_passo_a_passo.ipynb e os anexos "
            "seguintes permitem estudar a variante de duas chaves. Os capítulos históricos "
            "conservam a representação, os parâmetros e a numeração das fontes de origem.",
            tamanho=9.9, entrelinha=14.4, cor=CINZA)
    g.fim(fonte("Comparação das representações", BRKGA+"ufes.py", 25),
          fonte("Notebook da Toy", "notebooks/brkga_toy/brkga_toy_passo_a_passo.ipynb"),
          link("Método clássico", "https://doi.org/10.1007/s10732-010-9143-1"))


def abertura() -> bytes:
    fontes = Path("C:/Windows/Fonts")
    for nome, arquivo in [
        ("Estudo", "segoeui.ttf"), ("EstudoBold", "segoeuib.ttf"), ("EstudoIt", "segoeuii.ttf"),
        ("EstudoMono", "consola.ttf"), ("CadernoSerif", "georgia.ttf"),
    ]:
        pdfmetrics.registerFont(TTFont(nome, str(fontes / arquivo)))
    pdfmetrics.registerFontFamily("Estudo", normal="Estudo", bold="EstudoBold", italic="EstudoIt")
    saida = BytesIO()
    canvas = Canvas(saida, pagesize=A4, invariant=1, pageCompression=1)
    canvas.setTitle("Do cromossomo à tabela-horário | BRKGA e API C++")
    canvas.setAuthor("Projeto Tabela-horário UFES")
    guia = Caderno(canvas)
    for capitulo in (roteiro, preparar, representar, decodificar, grade, avaliar, chamada,
                     callback, evoluir, resultado, adaptacoes, reproduzir, experimentar):
        capitulo(guia)
    canvas.save()
    return saida.getvalue()
