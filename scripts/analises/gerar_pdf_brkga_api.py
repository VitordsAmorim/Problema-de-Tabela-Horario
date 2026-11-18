"""Gera seis páginas didáticas a partir do decoder real da Toy congelada, sem campanha."""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path
from unittest.mock import patch

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from timetable.experiments.brkga import preparar  # noqa: E402
from timetable.solver.brkga import ufes  # noqa: E402

AZUL = colors.HexColor("#16354B")
VERDE = colors.HexColor("#087F83")
CLARO = colors.HexColor("#EDF5F6")
CINZA = colors.HexColor("#526574")
OURO = colors.HexColor("#B77D17")


def exemplo() -> dict:
    entrada = RAIZ / "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
    referencia = (RAIZ / "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909"
                  / "construtivos/toy_UFES/melhor.json")
    dec, metadados = preparar("ufes", entrada, referencia=referencia, seed_referencia=42,
                             chave_compartilhada=False)
    rng = random.Random(7)
    cromossomo = tuple(rng.random() for _ in range(dec.tamanho))
    etapas, lista_atual = [], []
    original_rcl, original_alocar = ufes.heapq.nsmallest, ufes.alocar

    def capturar_rcl(*args, **kwargs):
        lista_atual[:] = original_rcl(*args, **kwargs)
        return list(lista_atual)

    def capturar_alocacao(sol, problema, aula, periodo, recurso, professor):
        original_alocar(sol, problema, aula, periodo, recurso, professor)
        i = dec.indice[aula.id_aula]
        etapas.append({"aula": aula.id_aula, "fixa": aula.eh_fixa,
                       "p": cromossomo[i], "q": cromossomo[len(dec.aulas) + i],
                       "dia": periodo.dia, "horario": periodo.horario,
                       "sala": recurso.codigo, "professor": professor,
                       "rcl": [{"fo": custo, "dia": p.dia, "horario": p.horario,
                                "sala": r.codigo, "professor": prof}
                               for custo, _, (p, r, prof) in lista_atual]})

    with patch.object(ufes.heapq, "nsmallest", capturar_rcl), \
            patch.object(ufes, "alocar", capturar_alocacao):
        resultado = dec.decodificar(cromossomo)
    dec.validar(resultado)
    if not resultado.factivel or len(etapas) != 16:
        raise ValueError("Exemplo Toy deve ser completo e factível")
    return {"etapas": etapas, "cromossomo": cromossomo, "fo": resultado.objetivo,
            "entrada_sha256": hashlib.sha256(entrada.read_bytes()).hexdigest(),
            "metadados": metadados, "faltantes": resultado.faltantes,
            "componentes": resultado.avaliacao.soft_penalidades,
            "custos": resultado.avaliacao.soft_custos}


class Fluxo(Flowable):
    def __init__(self, caixas: list[str]):
        super().__init__()
        self.caixas = caixas
        self.width, self.height = 503, 70

    def draw(self):
        c = self.canv
        largura = (self.width - 13 * (len(self.caixas) - 1)) / len(self.caixas)
        for i, texto in enumerate(self.caixas):
            x = i * (largura + 13)
            c.setFillColor(CLARO)
            c.roundRect(x, 8, largura, 55, 6, stroke=0, fill=1)
            c.setFillColor(AZUL)
            c.setFont("GuiaBold", 9)
            linhas = texto.split("\n")
            for j, linha in enumerate(linhas):
                c.drawCentredString(x + largura / 2, 44 - 13 * j, linha)
            if i + 1 < len(self.caixas):
                c.setStrokeColor(VERDE)
                c.line(x + largura + 2, 35, x + largura + 11, 35)
                c.line(x + largura + 8, 38, x + largura + 11, 35)
                c.line(x + largura + 8, 32, x + largura + 11, 35)


def gerar() -> Path:
    fonte = Path("C:/Windows/Fonts")
    pdfmetrics.registerFont(TTFont("Guia", str(fonte / "segoeui.ttf")))
    pdfmetrics.registerFont(TTFont("GuiaBold", str(fonte / "segoeuib.ttf")))
    pdfmetrics.registerFontFamily("Guia", normal="Guia", bold="GuiaBold", italic="Guia")
    estilos = getSampleStyleSheet()
    estilos.add(ParagraphStyle("TextoGuia", fontName="Guia", fontSize=10.3, leading=15.1,
                               textColor=AZUL, spaceAfter=10))
    estilos.add(ParagraphStyle("TituloGuia", fontName="GuiaBold", fontSize=26, leading=30,
                               textColor=AZUL, spaceAfter=15))
    estilos.add(ParagraphStyle("SubGuia", fontName="GuiaBold", fontSize=13, leading=18,
                               textColor=VERDE, spaceBefore=8, spaceAfter=7))
    estilos.add(ParagraphStyle("PequenoGuia", fontName="Guia", fontSize=8.2, leading=11.7,
                               textColor=CINZA, spaceAfter=8))
    estilos.add(ParagraphStyle("CelulaGuia", fontName="Guia", fontSize=9, leading=12,
                               textColor=AZUL))
    estilos.add(ParagraphStyle("DestaqueGuia", fontName="GuiaBold", fontSize=13, leading=19,
                               textColor=VERDE, alignment=TA_CENTER, spaceAfter=13))
    conteudo = []

    def p(texto, estilo="TextoGuia"):
        conteudo.append(Paragraph(texto, estilos[estilo]))

    def titulo(numero, texto, linha):
        if numero > 1:
            conteudo.append(PageBreak())
        p(f"{numero:02d} / BRKGA PARA TABELA-HORÁRIO UFES", "PequenoGuia")
        p(texto, "TituloGuia")
        p(linha)

    def tabela(linhas, larguras):
        celulas = [[Paragraph(str(v), estilos["CelulaGuia"]) for v in row] for row in linhas]
        tabela = Table(celulas, colWidths=larguras, repeatRows=1, hAlign="LEFT")
        tabela.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CLARO),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8FA")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LINEBELOW", (0, 0), (-1, 0), 1, VERDE),
        ]))
        conteudo.extend([tabela, Spacer(1, 12)])

    e = exemplo()
    etapas = e["etapas"]
    livre = next(a for a in etapas if not a["fixa"] and len(a["rcl"]) == 3)
    indice = int(livre["q"] * len(livre["rcl"]))

    titulo(1, "Do cromossomo à grade", "Dois genes por aula, um decodificador Python e duas "
           "formas de executar a evolução. Este guia explica o código existente, sem presumir "
           "que a API tenha melhor desempenho.")
    conteudo.append(Fluxo(["Chaves reais\n(cromossomo)", "Decoder\nconstrói a grade",
                          "Avaliador\nconfere e pontua", "Motor\nevolui chaves"]))
    p("O que o algoritmo procura", "SubGuia")
    p("Uma grade completa e factível, com a menor <b>função objetivo (FO)</b> possível. "
      "A FO soma as seis penalidades soft ponderadas da UFES. Ela mede preferências; "
      "as restrições hard definem se a grade é admissível.")
    p("Encoder: como representar uma solução candidata", "SubGuia")
    p("Para <b>n aulas</b>, usamos um vetor de <b>2n números reais em [0, 1)</b>. "
      "Esse vetor é o cromossomo. Ele representa decisões para construir uma grade; "
      "não guarda diretamente sala, horário ou professor.")
    p("No código, o papel do <b>encoder</b> é o esquema dessa representação. A população "
      "inicial nasce de chaves aleatórias. Não existe aqui uma operação inversa que receba "
      "uma grade pronta e a converta em um cromossomo equivalente.")
    tabela([["Termo", "No seu problema"],
            ["Gene / chave", "Um número real; controla prioridade ou escolha de candidato."],
            ["Cromossomo / indivíduo", "O vetor inteiro, com dois genes para cada aula."],
            ["Decoder", "Transforma as chaves em alocações admissíveis, passo a passo."],
            ["Fitness", "Classificação da grade: factibilidade, violações, faltantes e FO."],
            ["População / geração", "Conjunto de indivíduos / uma rodada de reprodução."]],
           [126, 377])
    p("A separação central", "SubGuia")
    p("<b>O motor manipula números; o decoder entende tabela-horário.</b> Por isso é possível "
      "trocar o motor Python por C++ e preservar as regras e a construção da grade em Python.")

    titulo(2, "Os dois genes de cada aula", "As aulas têm ordem estável por identificador. "
           "Os genes ficam em dois blocos: todas as prioridades e, depois, todas as escolhas.")
    p("c = [p₀, p₁, ... , pₙ₋₁ | q₀, q₁, ... , qₙ₋₁]", "DestaqueGuia")
    tabela([["Chave", "O que controla", "O que não codifica diretamente"],
            ["pᵢ: prioridade", "Menor valor ganha o desempate entre aulas com a mesma "
             "situação de fixação e o mesmo número de candidatos.", "Não é o horário da aula."],
            ["qᵢ: escolha", "Escolhe uma posição da lista restrita de candidatos (RCL) "
             "daquela aula.", "Não é um código fixo de sala ou de professor."]], [92, 252, 159])
    p("Um recorte real da Toy", "SubGuia")
    p("Usamos a <b>Toy congelada</b>: 16 aulas, 32 genes, cinco aulas fixas. "
      "O exemplo gera um único cromossomo com <b>random.Random(7)</b> e o decodifica com "
      "RCL 3 e referência de fixações da construção com semente 42. Não é uma busca completa.")
    escolhidas = sorted(etapas, key=lambda a: a["aula"])[:5]
    tabela([["Aula", "Fixa?", "pᵢ", "qᵢ", "Posição na decodificação"]] + [
        [a["aula"], "Sim" if a["fixa"] else "Não", f"{a['p']:.4f}", f"{a['q']:.4f}",
         etapas.index(a) + 1] for a in escolhidas], [130, 48, 75, 75, 175])
    p("Valores impressos são arredondados; o exemplo executa com precisão completa.", "PequenoGuia")
    p("Por que manter duas chaves?", "SubGuia")
    p("Uma aula pode precisar de <b>alta prioridade</b> e, ao mesmo tempo, escolher o "
      "segundo ou terceiro candidato da RCL. Duas chaves permitem controlar essas decisões "
      "separadamente. Com uma chave compartilhada, mudar a prioridade também muda a "
      "escolha de alocação. Isso altera a representação; a superioridade em FO precisa "
      "ser verificada pela campanha de uma versus duas chaves.")
    p("Genes também existem para as fixas. Quando há uma única alocação admissível, "
      "o gene de escolha não muda a decisão. Isso é esperado.")

    titulo(3, "Como o decoder decide", "A decodificação é determinística: mesmas chaves, "
           "mesma instância, pesos, referência e configuração produzem a mesma grade "
           "quando a execução termina. Não há sorteio dentro do decoder.")
    tabela([["Etapa", "Operação no código UFES"],
            ["1. Começar", "Criar uma grade vazia e vincular os professores das aulas fixas."],
            ["2. Filtrar", "Eliminar candidatos incompatíveis com as ocupações da grade parcial."],
            ["3. Escolher aula", "Ordenar por: fixa primeiro; menos candidatos; menor pᵢ; ID."],
            ["4. Formar RCL", "Avaliar cada inserção admissível e reter até três com menor FO "
             "parcial. Empatar por dia, horário, recurso e professor."],
            ["5. Escolher posição", "Calcular k = piso(qᵢ × tamanho da RCL), "
             "com posições desde zero."],
            ["6. Alocar e repetir", "Inserir o candidato k, atualizar opções e continuar. "
             "Sem candidato, a aula fica faltante; não há reparo oculto."]], [110, 393])
    passo = etapas.index(livre) + 1
    p(f"Passo {passo} da Toy: aula {livre['aula']}", "SubGuia")
    tabela([["k", "Dia / horário", "Recurso", "Professor", "FO parcial"]] + [
        [i, f"{a['dia']} / {a['horario']}", a["sala"], a["professor"], a["fo"]]
        for i, a in enumerate(livre["rcl"])], [36, 111, 102, 146, 108])
    p(f"q = {livre['q']:.6f}; piso(q × 3) = <b>{indice}</b>. Portanto, escolhe o "
      f"candidato da posição {indice}: dia {livre['dia']}, horário {livre['horario']}, "
      f"recurso {livre['sala']} e professor {livre['professor']}.")
    p("Os dias e horários são índices da instância, iniciados em zero. A RCL é recalculada "
      "no estado atual da grade: o mesmo q pode apontar para outra alocação em outro "
      "cromossomo. Os custos acima são da grade parcial, não da solução final.", "PequenoGuia")
    p("A referência preserva horário e professor das fixas, e sala explícita quando houver. "
      "Ela <b>não é inserida na população inicial</b>. Ao final, o avaliador completo "
      "confere todas as restrições e as seis parcelas da FO.")

    titulo(4, "Como a população evolui", "O BRKGA é elitista e usa cruzamento enviesado "
           "por chave. Aqui há uma população, sem busca local, ejeções ou operadores ALNS.")
    conteudo.append(Fluxo(["Gerar população\naleatória", "Decodificar\ne classificar",
                          "Preservar elites\ne reproduzir", "Repetir até\no orçamento"]))
    tabela([["Com população 30", "Quantidade", "Origem"],
            ["Elites (20%)", "6", "Melhores indivíduos passam intactos; sem nova avaliação."],
            ["Mutantes (10%)", "3", "Cromossomos inteiros novos, com chaves aleatórias uniformes."],
            ["Filhos", "21", "Um pai elite e um pai não elite; escolha independente por gene."]],
           [170, 78, 255])
    p("A primeira população exige 30 avaliações; cada geração completa seguinte exige "
      "24. Ao esgotar o tempo, a última geração pode ficar incompleta. Gerações não são "
      "iterações ALNS.")
    p("Exemplo de cruzamento de uma aula", "SubGuia")
    tabela([["Origem", "pᵢ", "qᵢ"], ["Pai elite", "0,20", "0,80"],
            ["Pai não elite", "0,65", "0,10"],
            ["Um filho possível", "0,20 (elite)", "0,10 (não elite)"]], [240, 130, 133])
    p("Com <b>ρ = 0,7</b>, cada posição herda o gene do pai elite com probabilidade 70%. "
      "O par de genes de uma aula não precisa vir do mesmo pai. Não se faz média das chaves. "
      "Os números acima são ilustrativos do operador.")
    p("FO menor só importa depois da factibilidade", "SubGuia")
    p("A ordem de comparação é <b>(não factível, outras violações hard, faltantes, FO)</b>, "
      "com cromossomo no desempate. Assim, uma grade parcial com FO 5 não supera uma "
      "grade factível com FO 50. Não se mistura penalidade artificial por faltantes à FO.")
    p("Toda avaliação concluída passa pela validação completa. O motor guarda a melhor "
      "factível já validada, inclusive se encontrada durante uma geração incompleta. "
      "Sem factível, registra ausência de solução admissível; não publica grade parcial.")

    titulo(5, "O que muda com a API C++", "A integração usa a brkgaAPI de Toso e Resende "
           "com adaptações explícitas. O conhecimento sobre o problema continua no Python.")
    tabela([["Responsabilidade", "Motor atual", "Integração híbrida"],
            ["População, pais, crossover, mutantes", "Python", "brkgaAPI em C++"],
            ["RNG e sequência evolutiva", "random.Random", "MTRand da API"],
            ["Representação", "2 genes por aula", "Os mesmos 2 genes por aula"],
            ["Decoder, restrições e FO", "Python canônico", "O mesmo Python canônico"],
            ["Comunicação", "Chamadas Python", "DLL + ctypes + callback Python"],
            ["Paralelismo neste piloto", "Uma thread", "Uma thread; OpenMP desativado"]],
           [219, 137, 147])
    conteudo.append(Fluxo(["C++ pede\nfitness(c)", "ctypes leva\nas chaves",
                          "Python decodifica\ne valida", "C++ recebe\na classificação"]))
    p("Adaptações que precisam ser relatadas", "SubGuia")
    p("A distribuição original trabalha com fitness escalar. A integração usa uma "
      "<b>tupla lexicográfica</b>, com desempate pelo cromossomo; garante ao menos um elite, "
      "atualiza sintaxe antiga para C++17 e trata liberação de memória em interrupções "
      "da inicialização. Os operadores evolutivos e o algoritmo do RNG vêm da API.")
    p("As fontes originais estão preservadas. O build grava um patch, hashes das fontes "
      "e DLL, compilador e flags. Na dissertação, descreva como <b>brkgaAPI adaptada</b>, "
      "não como reprodução sem alterações da biblioteca.")
    p("O ganho possível e o limite", "SubGuia")
    p("A evolução pode ficar mais rápida em C++; porém, o decoder e o avaliador continuam "
      "consumindo tempo em Python, e a ponte adiciona chamadas. O ganho total depende "
      "dessa divisão de custo. A API oferece procedência ao motor, mas não valida "
      "automaticamente o modelo nem garante melhor FO.")
    p("Mesma semente não significa mesma população: os RNGs e a ordem de geração de "
      "filhos e mutantes diferem. A equivalência exigida é da decodificação de um "
      "mesmo cromossomo, não da trajetória inteira.", "PequenoGuia")

    titulo(6, "Da Toy ao piloto de treino", "O exemplo confirma a interpretação das chaves. "
           "O piloto proposto mede comportamento por tempo nas instâncias de treino.")
    p(f"Toy: 16 aulas alocadas | 0 faltantes | FO {e['fo']:g}", "DestaqueGuia")
    p("Resultado do cromossomo único das páginas 2 e 3, aprovado pelo avaliador canônico. "
      "Não é prova de ótimo nem comparação entre motores. As chaves foram geradas em "
      "Python e decodificadas uma vez; o exemplo não executa evolução.")
    componentes = e["componentes"]
    tabela([["Parcela soft", "Bruto", "Peso", "Custo"]] + [
        [k, v, e["metadados"]["pesos_soft"][k], e["custos"][k]]
        for k, v in componentes.items()], [275, 76, 76, 76])
    p("Protocolo pronto para executar", "SubGuia")
    p("<b>ALG_20232, ALG_20241, VIX_20232 e VIX_20241</b>; 10 sementes pareadas por "
      "instância; Python e API; 120 s por braço; população 30, elite 0,2, mutantes 0,1, "
      "ρ 0,7 e RCL 3. São 80 execuções sequenciais, 2h40 nominais mais overhead.")
    p("O teto inclui preparação do decoder e população inicial. Compilação e construção "
      "prévia das referências ficam fora; gravação e verificações finais são contabilizadas "
      "à parte. A curva da FO só aceita melhorias dentro do teto. Cada braço inicia "
      "em processo novo; as ordens são balanceadas e os pares ficam adjacentes.")
    p("A análise informa taxa de factibilidade, média/desvio/melhor/pior da FO factível, "
      "diferenças pareadas, avaliações por segundo e curvas de melhoria. Wilcoxon e "
      "correção de Holm apoiam a leitura exploratória; dez sementes não transformam "
      "este piloto em conclusão competitiva. Execute com a máquina livre da campanha atual.")
    p("Fontes e rastreabilidade", "SubGuia")
    p('Toso, R. F.; Resende, M. G. C. (2015). <i>A C++ application programming interface for '
      'biased random-key genetic algorithms</i>. Optimization Methods and Software, 30, 81-93. '
      '<link href="https://doi.org/10.1080/10556788.2014.890197" color="#087F83">'
      'doi:10.1080/10556788.2014.890197</link>. API: '
      '<link href="https://github.com/rfrancotoso/brkgaAPI" color="#087F83">'
      'github.com/rfrancotoso/brkgaAPI</link>, commit c0c6460a37db.', "PequenoGuia")
    p("Código: timetable/solver/brkga/{motor,ufes,hibrido,compilar_api}.py. "
      "Guia vigente: docs/BRKGA_E_CPLEX.md. Entrada do exemplo: "
      "tests/fixtures/regressao_toy_740/toy_UFES.ctt. SHA-256 (prefixo): "
      f"{e['entrada_sha256'][:16]}. Os pesos vêm de config/ufes/pesos_soft.toml.", "PequenoGuia")

    def rodape(canvas, doc):
        canvas.setTitle("BRKGA UFES: dois genes, decoder Python e API C++")
        canvas.setAuthor("Projeto Tabela-Horário UFES")
        canvas.setStrokeColor(CLARO)
        canvas.line(46, 39, A4[0] - 46, 39)
        canvas.setFont("Guia", 8)
        canvas.setFillColor(CINZA)
        canvas.drawString(46, 25, "Guia didático | Implementação do projeto | 15/11/2026")
        canvas.drawRightString(A4[0] - 46, 25, f"{doc.page} / 6")

    destino = RAIZ / ".tmp/documentacao/brkga_python_api_guia.pdf"
    destino.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(destino), pagesize=A4, leftMargin=46, rightMargin=46,
                      topMargin=42, bottomMargin=52).build(
        conteudo, onFirstPage=rodape, onLaterPages=rodape)
    evidencia = RAIZ / "tmp/pdfs/exemplo_toy.json"
    evidencia.parent.mkdir(parents=True, exist_ok=True)
    evidencia.write_text(json.dumps(e, ensure_ascii=False, indent=2), encoding="utf-8")
    print(destino)
    return destino


if __name__ == "__main__":
    gerar()
