"""Gera os três guias de consulta, sem executar algoritmos ou alterar fontes.

Requer reportlab e pypdf. Os PDFs históricos são lidos do ZIP preservado;
os parâmetros vigentes vêm dos JSONs canônicos. Uso na raiz do repositório:
    python scripts/analises/consolidar_guias.py
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "outputs/documentacao/guias"
ACERVO = RAIZ / "outputs/documentacao/acervo/guias_originais.zip"
AZUL = colors.HexColor("#17435A")


def sha256(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def estilos() -> dict[str, ParagraphStyle]:
    fontes = Path("C:/Windows/Fonts")
    for nome, arquivo in (("Guia", "segoeui.ttf"), ("GuiaBold", "segoeuib.ttf")):
        pdfmetrics.registerFont(TTFont(nome, str(fontes / arquivo)))
    pdfmetrics.registerFontFamily("Guia", normal="Guia", bold="GuiaBold")
    return {
        "titulo": ParagraphStyle(
            "titulo", fontName="GuiaBold", fontSize=24, leading=29,
            textColor=AZUL, spaceAfter=20,
        ),
        "secao": ParagraphStyle(
            "secao", fontName="GuiaBold", fontSize=14, leading=19,
            textColor=AZUL, spaceBefore=13, spaceAfter=7,
        ),
        "texto": ParagraphStyle(
            "texto", fontName="Guia", fontSize=10.5, leading=16,
            spaceAfter=10, alignment=TA_LEFT,
        ),
        "pequeno": ParagraphStyle(
            "pequeno", fontName="Guia", fontSize=8.4, leading=12,
            spaceAfter=7, wordWrap="CJK",
        ),
    }


def paginas_editoriais(paginas: list[list[tuple]], titulo: str) -> bytes:
    estilo = estilos()
    elementos = []
    for i, pagina in enumerate(paginas):
        if i:
            elementos.append(PageBreak())
        for tipo, conteudo in pagina:
            if tipo == "tabela":
                linhas = [
                    [Paragraph(escape(str(c)), estilo["pequeno"]) for c in linha]
                    for linha in conteudo
                ]
                tabela = Table(linhas, colWidths=[280, 210], hAlign="LEFT")
                tabela.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E4EFF4")),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#CAD9E0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]))
                elementos.extend([tabela, Spacer(1, 12)])
            else:
                elementos.append(Paragraph(conteudo, estilo[tipo]))
    buffer = io.BytesIO()

    def rodape(canvas, doc):
        canvas.setFont("Guia", 8)
        canvas.setFillColor(AZUL)
        canvas.drawString(50, 30, "UFES | Coleção de consulta | " + titulo)
        canvas.drawRightString(A4[0] - 50, 30, str(doc.page))

    SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=50, leftMargin=50,
        topMargin=48, bottomMargin=50, title=titulo, author="Projeto Tabela-horário UFES",
    ).build(elementos, onFirstPage=rodape, onLaterPages=rodape)
    return buffer.getvalue()


def conteudo() -> list[tuple[str, str, list, list]]:
    alns = json.loads((RAIZ / "config/ufes/alns_pos_irace.json").read_text("utf-8"))
    brkga = json.loads((RAIZ / "config/ufes/brkga_pos_irace.json").read_text("utf-8"))
    bp = brkga["configuracao"]["parametros"]
    ap = alns["configuracao"]["parametros"]
    brkga_paginas = [[
        ("pequeno", "GUIA 01 / REPRESENTAÇÃO, DECODIFICAÇÃO E EVOLUÇÃO"),
        ("titulo", "BRKGA e API C++"),
        ("texto", "Um percurso completo: da entrada UFES às chaves aleatórias, à grade "
         "decodificada e à evolução da população. O exemplo detalhado usa a Toy; a parte "
         "final mostra a chamada real da API e a ponte com o decodificador Python."),
        ("secao", "Como ler esta edição"),
        ("texto", "Use os marcadores laterais do PDF para navegar. Foram mantidas as páginas "
         "com explicações, código e exemplos mais completos. As páginas incorporadas conservam "
         "a numeração e a identificação das fontes; os marcadores indicam sua posição neste guia."),
        ("texto", "O percurso Python e a demonstração C++ são exemplos históricos distintos. "
         "População 10, quatro gerações ou lista de candidatos de tamanho 3, quando aparecerem "
         "nesses exemplos, são escolhas didáticas: não são a configuração selecionada atual. "
         "Python e C++ não têm obrigação de produzir a mesma trajetória com a mesma semente."),
        ("secao", "Configuração registrada nas coletas pós-irace"),
        ("tabela", [["BRKGA / " + brkga["configuracao"]["id"], "Valor"],
                    ["Genes por aula / motor / decodificador", "2 / C++ / Python"],
                    ["População", bp["populacao"]],
                    ["Fração de elite", bp["fracao_elite"]],
                    ["Fração de mutantes", bp["fracao_mutantes"]],
                    ["Probabilidade de herdar do elite", bp["probabilidade_elite"]],
                    ["Tamanho da lista restrita de candidatos", bp["rcl_tamanho"]]]),
        ("pequeno", "Fonte dos parâmetros: config/ufes/brkga_pos_irace.json. "
         "Conceitos e comandos vigentes: docs/BRKGA_E_CPLEX.md. "
         "O estudo de uma ou duas chaves ao final é evidência de treino; "
         "não representa comparação final entre métodos."),
    ]]
    alns_paginas = [[
        ("pequeno", "GUIA 02 / BUSCA ADAPTATIVA E FORMULAÇÃO MATEMÁTICA"),
        ("titulo", "ALNS e modelo exato"),
        ("texto", "Dois caminhos para o mesmo problema UFES: o ALNS explora uma vizinhança "
         "por destruição e reparo; o MILP representa decisões e restrições matematicamente. "
         "A formulação exata serve de referência quando há solução e certificado disponíveis."),
        ("secao", "ALNS: o que muda a cada passo"),
        ("texto", "O algoritmo parte de uma inicial salva e compatível. Escolhe operadores, "
         "remove aulas, repara a grade, avalia a candidata e decide sua aceitação. A seleção "
         "reativa atualiza as probabilidades dos operadores a partir do desempenho observado. "
         "A melhor solução factível fica preservada mesmo quando a busca explora uma candidata "
         "parcial ou aceita piora pelo critério térmico."),
        ("secao", "Modelo exato: o que o solver certifica"),
        ("texto", "CPLEX, HiGHS e GLPK usam a mesma formulação. Uma incumbente factível é "
         "uma solução disponível; um limite inferior informa o que ainda pode ser melhorado; "
         "o gap relaciona os dois. Atingir limite de tempo ou de licença não prova inviabilidade. "
         "A solução devolvida passa pelo avaliador canônico."),
        ("secao", "Roteiro de leitura"),
        ("texto", "A próxima página registra a configuração ALNS selecionada. Em seguida, "
         "duas páginas explicam modelo, ciclo, aceitação e reação. O capítulo MILP contém "
         "variáveis, linearizações, recursos dos solvers e interpretação dos certificados. "
         "O índice lateral permite ir diretamente a cada parte."),
        ("pequeno", "Fontes vigentes: docs/MODELO_E_ALGORITMO.md, docs/BRKGA_E_CPLEX.md "
         "e config/ufes/alns_pos_irace.json. As páginas incorporadas preservam sua numeração "
         "original. Exemplos de comandos históricos exigem conferir os caminhos no guia vigente."),
    ], [
        ("titulo", "ALNS: parâmetros selecionados"),
        ("texto", "Configuração " + alns["configuracao"]["id"] + ". "
         "Os valores abaixo são lidos do arquivo canônico, sem nova sintonia."),
        ("tabela", [["Parâmetro", "Valor"]] + [[rotulo, ap[chave]] for rotulo, chave in [
            ("Fração destruída", "fracao_destroy"),
            ("Viés do destrutivo (kappa)", "destroy_kappa"),
            ("Penalidade interna por aula faltante", "penalidade_nao_alocada"),
            ("Ordem do reparo regret", "repair_k_regret"),
            ("Ruído de inserção", "repair_noise_insercao"),
            ("Ruído de prioridade", "repair_noise_prioridade"),
            ("Bloco reativo B", "selecao_reativa_b"),
            ("Expoente reativo delta", "selecao_reativa_delta"),
            ("Temperatura inicial", "temperatura_inicial"),
            ("Temperatura mínima", "temperatura_minima"),
            ("Amostra do operador worst", "worst_sample_size"),
        ]]),
        ("texto", "Horizonte térmico registrado: " +
         str(alns["horizonte_resfriamento_iteracoes"]) + "; orçamento nominal: " +
         str(alns["tempo_total_s"]) + " s totais. O horizonte define o resfriamento; "
         "não transforma o critério de parada em um limite de iterações."),
        ("pequeno", "A penalidade por faltantes guia a busca, mas não é um componente "
         "da FO publicada de uma grade completa. Calibração e tempo de construção dependem "
         "da máquina. Ver docs/EXPERIMENTOS.md para o protocolo de execução."),
    ]]
    exp_paginas = [
        [
            ("pequeno", "GUIA 03 / SINTONIA, CAMPANHAS E LEITURA DOS RESULTADOS"),
            ("titulo", "Experimentos, irace e evolução da FO"),
            ("texto", "Este guia reúne a orientação de consulta para planejar execuções, "
             "interpretar a sintonia e ler os gráficos. Os comandos completos, as decisões "
             "e as condições de cada campanha continuam em docs/EXPERIMENTOS.md."),
            ("secao", "Três etapas que respondem a perguntas diferentes"),
            ("texto", "<b>Calibração:</b> mede custos e viabilidade do orçamento na máquina "
             "alvo. <b>Sintonia:</b> usa o irace nas instâncias de treino para escolher "
             "parâmetros dentro de um domínio. <b>Avaliação:</b> executa a configuração "
             "congelada com várias sementes e resume qualidade, factibilidade e tempo."),
            ("texto", "Ter a melhor candidata observada no irace não demonstra que ela "
             "seja universalmente ótima. Seu resultado depende do treino, das sementes, "
             "do espaço de busca e do orçamento utilizados."),
            ("secao", "Onde está a configuração escolhida"),
            ("tabela", [["Método", "Registro canônico"],
                        ["ALNS", "config/ufes/alns_pos_irace.json"],
                        ["BRKGA com API", "config/ufes/brkga_pos_irace.json"]]),
            ("texto", "O guia 01 explica os genes e a API; o guia 02 explica ALNS e MILP. "
             "Este terceiro volume concentra a interpretação experimental para evitar "
             "repeti-la nos outros dois."),
        ], [
            ("titulo", "Do treino à configuração congelada"),
            ("secao", "O que o irace recebe e devolve"),
            ("texto", "Cada avaliação combina uma configuração candidata, uma instância "
             "e uma semente. O executor temporal retorna a melhor FO factível encontrada "
             "dentro do orçamento total; sem incumbente factível no prazo, retorna "
             "10<super>12</super>. Esse custo de insucesso não é FO de uma grade válida."),
            ("texto", "O racing distribui avaliações e elimina candidatas conforme sua "
             "evidência. Por isso, o número de chamadas não precisa ser igual por candidata. "
             "Preservar o arquivo irace.Rdata, logs, elites e seleção permite auditar a decisão."),
            ("secao", "Separação das instâncias"),
            ("texto", "Treino UFES: ALG_20232, ALG_20241, VIX_20232 e VIX_20241. "
             "As outras seis instâncias reais estão reservadas no protocolo para avaliação; "
             "a auditoria da exposição histórica permanece necessária. A Toy é didática."),
            ("texto", "Uma observação nas instâncias reservadas não deve ser usada para "
             "escolher parâmetros ou tempo de execução. Se isso ocorrer, o papel experimental "
             "dessas observações precisa ser revisto e declarado."),
            ("secao", "O que congelar"),
            ("texto", "Parâmetros, domínios, instâncias e pesos por hash; fixações e iniciais; "
             "critério de parada; sementes por função; revisão Git e ambiente. Não reutilizar "
             "calibração de uma máquina como medição de outra."),
        ], [
            ("titulo", "Orçamento e repetição"),
            ("secao", "180 segundos: protocolo temporal"),
            ("texto", "A comparação temporal prevê o mesmo orçamento total por execução, "
             "incluindo preparação e construção quando aplicáveis. Cento e oitenta segundos "
             "apenas de busca não equivalem a 180 segundos totais. Gerações BRKGA e iterações "
             "ALNS também não são unidades equivalentes de trabalho."),
            ("secao", "Quantidade planejada e quantidade observada"),
            ("texto", "Vinte sementes por instância e método compõem o plano de avaliação. "
             "O tamanho efetivo da amostra deve vir dos registros concluídos, e a taxa de "
             "factibilidade deve considerar as tentativas. Não inferir vinte repetições "
             "a partir do título de um arquivo ou da existência de um plano."),
            ("texto", "Os perfis curtos e os pilotos respondem a verificações rápidas. "
             "Resultados de 40 s, 120 s e 180 s precisam manter sua identificação; "
             "não formam automaticamente uma única amostra de orçamento comum."),
            ("secao", "Uma semente não identifica todo o experimento"),
            ("texto", "Registrar separadamente semente de construção, do algoritmo e do "
             "irace. Usar o mesmo número em motores Python e C++ não garante a mesma "
             "sequência aleatória. Para comparação, o pareamento é definido pelo protocolo, "
             "pela instância e pelas condições, sem presumir trajetórias idênticas."),
            ("pequeno", "Ambiente ALNS: Python 3.11.9 da .venv e dependências do lock. "
             "As medições da Brisingr e da VIX permanecem identificadas separadamente."),
        ], [
            ("titulo", "Como ler a evolução da FO"),
            ("secao", "Qual curva está sendo desenhada?"),
            ("texto", "Para a melhor incumbente factível, a curva de cada execução só "
             "desce ou fica constante. Em um instante t, usar a última incumbente obtida "
             "até t: não interpolar uma melhoria futura para um tempo anterior."),
            ("texto", "Antes da primeira solução factível, há ausência de incumbente. "
             "Não preencher esse trecho com zero ou com o custo artificial de insucesso. "
             "Ao calcular médias, informar quantas execuções têm valor em cada instante; "
             "mudanças de amostra podem distorcer a aparência de evolução."),
            ("secao", "Melhoria no último minuto"),
            ("texto", "Com o mesmo conjunto de execuções válidas nos dois instantes, "
             "a redução média é média(FO aos 120 s) menos média(FO aos 180 s). "
             "Uma redução positiva mostra ganho nesse trecho. Ela não demonstra que "
             "mais tempo sempre produzirá ganho nem autoriza escolher orçamento no teste."),
            ("secao", "Pasta de gráficos"),
            ("texto", "outputs/graficos/trabalho/alns_ufes_180s reúne a curva completa, "
             "o detalhe de 60 a 180 s e o destaque do último minuto. "
             "brkga_chaves reúne o estudo de uma ou duas chaves. "
             "historicos separa figuras de estudos anteriores."),
            ("pequeno", "O índice da pasta registra caminho de origem e SHA-256. "
             "São cópias de consulta: os arquivos exigidos por campanhas e pelo artigo "
             "permanecem nos seus locais de reprodução."),
        ], [
            ("titulo", "Estatísticas sem perder contexto"),
            ("secao", "FO e factibilidade são informações diferentes"),
            ("texto", "Primeiro conferir aulas alocadas e validação completa. Uma FO baixa "
             "não comprova factibilidade. Relatar número de tentativas, sucessos e faltantes "
             "separadamente das estatísticas da FO das soluções completas e factíveis."),
            ("secao", "Média, dispersão e extremos"),
            ("texto", "A média descreve o resultado típico; o desvio-padrão amostral "
             "descreve a variação entre sementes; melhor e pior mostram os extremos observados. "
             "Uma única execução não permite estimar desvio-padrão amostral."),
            ("secao", "Melhoria relativa e referência"),
            ("texto", "Para uma referência positiva r e um resultado f, "
             "100 × (r - f) / r mede redução relativa da FO. Identificar sempre a referência "
             "usada: grade Manual, inicial construtiva ou outra base. Ausência de referência "
             "não equivale a zero. Limites inferiores e gaps de solver têm outra interpretação."),
            ("secao", "Comparar métodos"),
            ("texto", "Usar as mesmas entradas, pesos, fixações, máquina e orçamento. "
             "Repetições dentro de uma instância não são novas instâncias independentes. "
             "Testes pareados, como Wilcoxon para dois métodos, exigem verificar suas "
             "condições; ausência de significância não prova equivalência."),
        ], [
            ("titulo", "Onde guardar e como reproduzir"),
            ("tabela", [["Material", "Local"],
                        ["Três guias de consulta", "outputs/documentacao/guias/"],
                        ["Originais preservados",
                         "outputs/documentacao/acervo/guias_originais.zip"],
                        ["Gráficos organizados", "outputs/graficos/trabalho/"],
                        ["Fontes textuais vigentes", "docs/"],
                        ["Registros científicos", "outputs/<problema>/<metodo>/"],
                        ["Artigo e dissertação", "Artigo_Dissertacao/"]]),
            ("texto", "O PDF é uma leitura derivada. Antes de executar um comando histórico "
             "impresso nos capítulos, conferir o comando vigente no guia do assunto e os "
             "caminhos presentes na revisão preparada."),
            ("secao", "Regerar a coleção"),
            ("texto", "Executar scripts/analises/consolidar_guias.py com Python que tenha "
             "reportlab e pypdf, na máquina Windows com fontes Segoe UI. O script exige o "
             "ZIP original, valida seus hashes e gera somente PDFs e manifesto de consulta. "
             "Não inicia campanha, não sintoniza e não altera registros experimentais."),
            ("secao", "Fontes desta orientação"),
            ("pequeno", "docs/EXPERIMENTOS.md; docs/EXECUCAO_WINDOWS.md; "
             "docs/MODELO_E_ALGORITMO.md; docs/BRKGA_E_CPLEX.md; "
             "outputs/README.md; config/ufes/alns_pos_irace.json; "
             "config/ufes/brkga_pos_irace.json. O manifesto da coleção registra "
             "os hashes das fontes usadas na geração."),
        ],
    ]
    return [
        ("01_brkga_e_api.pdf", "BRKGA e API C++", brkga_paginas, [
            ("brkga_ufes_por_extenso.pdf", list(range(2, 24)), "Toy: percurso Python completo"),
            ("brkga_api_passo_a_passo_toy_com_codigo.pdf", list(range(1, 7)),
             "Toy: API C++ e código comentado"),
            ("brkga_python_api_guia.pdf", [5], "Ponte Python/C++ e integração"),
            ("brkga_duas_chaves_ufes.pdf", [1, 2], "Estudo de treino: uma ou duas chaves"),
        ]),
        ("02_alns_e_modelo_exato.pdf", "ALNS e modelo exato", alns_paginas, [
            ("ALNS_documentacao_atual.pdf", [1, 2], "ALNS: modelo e ciclo de busca"),
            ("MILP_documentacao_atual.pdf", list(range(1, 6)), "MILP: formulação e solvers"),
        ]),
        ("03_experimentos_irace_e_resultados.pdf", "Experimentos, irace e resultados",
         exp_paginas, []),
    ]


def gerar() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    manifesto = {"acervo_sha256": sha256(ACERVO.read_bytes()), "fontes": {}, "guias": []}
    with ZipFile(ACERVO) as arquivo:
        if arquivo.testzip() is not None:
            raise ValueError("Acervo corrompido")
        fontes = {item["name"]: item for item in json.loads(arquivo.read("inventario.json"))}
        for item in fontes.values():
            if sha256(arquivo.read(item["arquivo_zip"])) != item["sha256"]:
                raise ValueError(f"Hash divergente: {item['name']}")
        for nome, titulo, paginas, anexos in conteudo():
            escritor = PdfWriter()
            escritor.append(PdfReader(io.BytesIO(paginas_editoriais(paginas, titulo))),
                             outline_item="Orientação de leitura e parâmetros")
            selecao = []
            for fonte, numeros, marcador in anexos:
                dados = arquivo.read(fontes[fonte]["arquivo_zip"])
                escritor.append(PdfReader(io.BytesIO(dados)),
                                 pages=[n - 1 for n in numeros], outline_item=marcador,
                                 import_outline=False)
                selecao.append({"fonte": fonte, "paginas": numeros,
                                "sha256": fontes[fonte]["sha256"]})
            escritor.add_metadata({"/Title": titulo, "/Author": "Projeto Tabela-horário UFES"})
            destino = DESTINO / nome
            with destino.open("wb") as saida:
                escritor.write(saida)
            paginas_final = len(PdfReader(destino).pages)
            manifesto["guias"].append({"arquivo": nome, "paginas": paginas_final,
                                       "sha256": sha256(destino.read_bytes()), "selecao": selecao})
            print(f"{nome}: {paginas_final} páginas")
    for caminho in (
        "docs/EXPERIMENTOS.md", "docs/EXECUCAO_WINDOWS.md", "docs/MODELO_E_ALGORITMO.md",
        "docs/BRKGA_E_CPLEX.md", "outputs/README.md", "config/ufes/alns_pos_irace.json",
        "config/ufes/brkga_pos_irace.json", "scripts/analises/consolidar_guias.py",
    ):
        manifesto["fontes"][caminho] = sha256((RAIZ / caminho).read_bytes())
    (DESTINO / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    gerar()
