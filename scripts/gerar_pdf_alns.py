"""
scripts.gerar_pdf_alns
======================

Gera um PDF didático e técnico explicando o ALNS (Adaptive Large
Neighborhood Search) implementado neste projeto, com base no algoritmo
de Kiefer, Hartl & Schnell (2017).

Inclui:
    - Conceito geral do ALNS e fluxo da busca.
    - Operadores de destruição implementados (descrição + uso).
    - Operadores de reparo (descrição + uso).
    - Mecanismos adaptativos (destroy limit decrescente, penalidade
      adaptativa, normalização por tempo, reheat).
    - Heurísticas auxiliares (regras de prioridade, SA, scores).
    - Parâmetros (Tabela 3 do artigo) e adaptações do projeto.
    - Métricas calculadas por tempo: trajetória da FO, iters/s, distribuição
      de seleção de operadores.

Uso:
    python scripts/gerar_pdf_alns.py
        [--instancia data/instances/toy_UFES.ctt]
        [--tempo-max-s 6]
        [--saida docs/alns_kiefer_explicacao.pdf]

O PDF é gerado em ``docs/alns_kiefer_explicacao.pdf`` por padrão.
"""
from __future__ import annotations

import argparse
import io
import logging
import random
import sys
import time
from pathlib import Path
from typing import List, Sequence

# Garante import do pacote timetable mesmo quando executado fora da raiz
_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

# Reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)


# =====================================================================
# Estilos
# =====================================================================

def _estilos():
    base = getSampleStyleSheet()
    estilos = {
        "titulo": ParagraphStyle(
            "Titulo", parent=base["Title"], fontSize=20, spaceAfter=18,
            alignment=TA_CENTER, textColor=colors.HexColor("#1B3A57"),
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontSize=15, spaceBefore=14,
            spaceAfter=8, textColor=colors.HexColor("#1B3A57"),
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontSize=12, spaceBefore=10,
            spaceAfter=4, textColor=colors.HexColor("#2C5777"),
        ),
        "corpo": ParagraphStyle(
            "Corpo", parent=base["BodyText"], fontSize=10, leading=14,
            alignment=TA_JUSTIFY, spaceAfter=6,
        ),
        "corpo_pequeno": ParagraphStyle(
            "CorpoPequeno", parent=base["BodyText"], fontSize=9, leading=12,
            alignment=TA_JUSTIFY, spaceAfter=4,
        ),
        "codigo": ParagraphStyle(
            "Codigo", parent=base["Code"], fontSize=8.5, leading=11,
            spaceAfter=6, leftIndent=10, textColor=colors.HexColor("#1D3F5E"),
        ),
        "tabela_cabecalho": TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B3A57")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("FONTSIZE", (0, 1), (-1, -1), 8.5),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.HexColor("#F5F8FA"), colors.white]),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]),
    }
    return estilos


# =====================================================================
# Construção do conteúdo
# =====================================================================

def _capa(estilos):
    return [
        Spacer(1, 3 * cm),
        Paragraph(
            "Adaptive Large Neighborhood Search<br/>"
            "para o problema de Tabela-Horário",
            estilos["titulo"],
        ),
        Spacer(1, 0.5 * cm),
        Paragraph(
            "Replicação adaptada de Kiefer, Hartl & Schnell (2017)",
            ParagraphStyle("subtitulo", parent=estilos["corpo"],
                           fontSize=12, alignment=TA_CENTER,
                           textColor=colors.HexColor("#555555")),
        ),
        Spacer(1, 2 * cm),
        Paragraph(
            "Documento técnico gerado automaticamente a partir do código-fonte "
            "do projeto. Apresenta a estrutura algorítmica, os operadores de "
            "destruição e reparo, as heurísticas auxiliares, os parâmetros "
            "calibrados e as métricas observadas durante a execução.",
            estilos["corpo"],
        ),
        Spacer(1, 0.4 * cm),
        Paragraph(
            "Referência principal: Kiefer, A., Hartl, R. F., &amp; Schnell, A. "
            "(2017). <i>Adaptive large neighborhood search for the "
            "curriculum-based course timetabling problem</i>. Annals of "
            "Operations Research 252(2):255–282.",
            estilos["corpo_pequeno"],
        ),
        PageBreak(),
    ]


def _secao_introducao(estilos):
    return [
        Paragraph("1. Visão geral do ALNS", estilos["h1"]),
        Paragraph(
            "ALNS é uma metaheurística baseada em destruição parcial e reparo "
            "iterativos da solução, proposta por Ropke &amp; Pisinger (2006) como "
            "extensão do LNS de Shaw (1998). A cada iteração, dois operadores são "
            "escolhidos por roleta ponderada — um destrói parte da solução "
            "corrente, removendo aulas; o outro reconstrói a parte removida. "
            "A nova solução é aceita ou rejeitada por um critério tipo "
            "Simulated Annealing. Pesos dos operadores são ajustados ao longo "
            "do tempo conforme o desempenho histórico, tornando o algoritmo "
            "adaptativo.",
            estilos["corpo"],
        ),
        Paragraph(
            "A implementação deste projeto segue o esqueleto do Algoritmo 1 "
            "de Kiefer et al. (2017) com cinco mecanismos adaptativos:",
            estilos["corpo"],
        ),
        Paragraph(
            "<b>(1)</b> destroy limit decrescente — o número máximo de aulas "
            "removidas por iteração cai gradualmente ao longo da busca, "
            "favorecendo intensificação no final.",
            estilos["corpo"],
        ),
        Paragraph(
            "<b>(2)</b> penalidade adaptativa para soluções inviáveis — a "
            "penalidade por aula não alocada se autorregula segundo a "
            "frequência de aceitação de inviáveis.",
            estilos["corpo"],
        ),
        Paragraph(
            "<b>(3)</b> normalização dos pesos dos operadores de reparo pelo "
            "tempo computacional médio — operadores caros que entregam "
            "qualidade não são penalizados pela roleta.",
            estilos["corpo"],
        ),
        Paragraph(
            "<b>(4)</b> reheats de temperatura combinados com restauração "
            "do destroy limit — após estagnação por h iterações, o SA é "
            "reaquecido e a destruição volta ao máximo, escapando de ótimos "
            "locais.",
            estilos["corpo"],
        ),
        Paragraph(
            "<b>(5)</b> esquema de scores adaptativo σ1=30, σ2=15, σ3=18 — "
            "diferentemente do esquema clássico, σ3 &gt; σ2 favorece "
            "explicitamente a diversificação via aceitação de pioras.",
            estilos["corpo"],
        ),
        Spacer(1, 0.3 * cm),

        Paragraph("Fluxo por iteração", estilos["h2"]),
        Paragraph(
            "1. Seleção do par destroy + repair por roleta ponderada.<br/>"
            "2. Sorteio do número n de aulas a remover em [1, n_max(i)].<br/>"
            "3. Destruição: <code>d(x, n)</code> remove n aulas.<br/>"
            "4. Reparo: <code>r(d(x, n))</code> reinsere as aulas removidas.<br/>"
            "5. Avaliação: cálculo da FO soft + penalidade · #inviáveis.<br/>"
            "6. Critério de aceitação (Simulated Annealing).<br/>"
            "7. Atualização de scores e contadores dos operadores.<br/>"
            "8. Ao fim do segmento (s iterações): atualização dos pesos.<br/>"
            "9. Decrescimento de n_max(i) e da temperatura.<br/>"
            "10. Se h iters sem melhora: reheat + restauração do destroy limit.",
            estilos["corpo"],
        ),
    ]


def _secao_destroy(estilos):
    """
    Tabela detalhada dos 17 destroy operators, organizados em três
    blocos:
        - Bloco 1: do artigo Kiefer (11 operadores).
        - Bloco 2: específicos do projeto (variantes turno + soft próprias).

    Cada linha mostra: nome, regra de k, soft alvo, e por que funciona.
    """
    cabec = ["Operador", "Quantas remove (regra de k)", "Soft que ataca", "Por quê"]

    # Bloco 1 — do artigo
    bloco_artigo = [
        ["random_destroy",
         "Exatamente min(k, n_alocadas).",
         "—",
         "Baseline. Mantém diversidade mesmo quando outros operadores ficam viesados."],
        ["worst_destroy",
         "Exatamente k aulas dentro de uma amostra de worst_sample_size (=12).",
         "Delta da FO ao remover.",
         "Intensifica. Aulas cuja remoção reduz mais a FO são candidatas óbvias para reescalonar."],
        ["worst_curso_destroy",
         "Blocos: remove TODAS as aulas de cursos escolhidos por κ=5. Pode exceder k.",
         "Soma de penalidades soft por curso.",
         "Fiel ao artigo (§3.2.3). Reescalonar curso inteiro pode quebrar conflitos estruturais."],
        ["related_destroy",
         "Exatamente k aulas similares à semente. Shaw 1998.",
         "Estrutural (similaridade entre cursos).",
         "Aulas similares (mesmos alunos/conflitos) são fáceis de trocar entre si no reparo."],
        ["random_penalty_destroy",
         "Exatamente k aulas, priorizando cursos com penalidade > 0. Completa com aleatórias.",
         "Soma soft por curso.",
         "Compromisso entre random e worst: amostra aleatória dentro de cursos problemáticos."],
        ["random_period_destroy",
         "Blocos: remove TODAS as aulas de pares (dia, período) sorteados. Varia.",
         "estabilidade_sala (rearranjo).",
         "Permite trocar salas dentro do mesmo período sem afetar compactness."],
        ["room_day_destroy",
         "Blocos: remove TODAS as aulas de pares (sala, dia) sorteados. Varia.",
         "compactacao_curriculo, estabilidade_horario.",
         "Reorganiza um dia inteiro em uma sala. Cada aula vai pra outro dia/período."],
        ["isolation_capacity_destroy",
         "Até k aulas, ordenadas por contagem de isolamentos no currículo. κ=5.",
         "compactacao_curriculo (isolated lectures).",
         "Adaptação: como capacity é HARD no projeto, foca só em IsolatedLectures."],
        ["spread_stability_destroy",
         "Blocos de curso. Pode exceder k.",
         "estabilidade_horario + estabilidade_sala.",
         "Adaptação: mapeia MinWorkingDays + RoomStability do artigo para os equivalentes do projeto."],
        ["curriculum_destroy",
         "Blocos de currículo. Remove TODAS as aulas dos piores currículos. Pode exceder k.",
         "compactacao_curriculo.",
         "Ataca diretamente a compacidade do currículo, sem mexer em outros."],
        ["teacher_destroy",
         "Blocos de professor. Remove TODAS as aulas do(s) escolhido(s). Pode exceder k.",
         "Conflitos e janelas de professor.",
         "Reescalonar um professor inteiro pode resolver janelas crônicas e dupla jornada."],
    ]

    # Bloco 2 — específicos do projeto
    bloco_projeto = [
        ["unassigned_focused_destroy",
         "Até k aulas que bloqueiam as não-alocadas. Pode ser menos.",
         "Estrutural (recurso/professor/currículo).",
         "Específico do projeto: abre espaço para aulas que o construtivo não posicionou."],
        ["worst_turno_destroy",
         "Até k aulas do turno (matutino/vesp/noturno) com pior penalidade total.",
         "Soma de TODAS as soft por turno.",
         "Específico: ataca o turno onde a carga de penalidades está concentrada."],
        ["worst_curso_turno_destroy",
         "Até k aulas do par (curso × turno) com pior score = pen_curso × n_aulas.",
         "Soma soft por curso × concentração.",
         "Variante refinada: foca em onde o curso está pior, não no curso inteiro."],
        ["janelas_professor_destroy",
         "Até k aulas EXTREMAS (primeira/última do dia) dos professores com mais janelas.",
         "janelas_professor.",
         "Remover extremos reduz o 'span' do dia → diminui as janelas."],
        ["sobrecarga_professor_destroy",
         "Até k aulas dos professores mais sobrecarregados, sorteadas via κ.",
         "sobrecarga_professor (dupla jornada, noturno→matutino).",
         "Ataca diretamente a sobrecarga reescalonando aulas do professor afetado."],
        ["optativas_turno_destroy",
         "Até k aulas optativas que estão em turno diferente do esperado pelo currículo.",
         "optativas_turno.",
         "Específico: remove optativas mal-alocadas em turno errado, para realocação certa."],
    ]

    def _tabela(linhas):
        cabec_e_linhas = [cabec] + [
            [
                Paragraph(c, estilos["corpo_pequeno"]) for c in linha
            ] for linha in linhas
        ]
        t = Table(
            cabec_e_linhas,
            colWidths=[3.6 * cm, 4.8 * cm, 3.4 * cm, 5.2 * cm],
        )
        t.setStyle(estilos["tabela_cabecalho"])
        return t

    return [
        Paragraph("2. Operadores de destruição", estilos["h1"]),
        Paragraph(
            "Dezessete operadores compõem o portfólio de destruição atual. "
            "Cada um ataca um tipo específico de defeito. A roleta ponderada "
            "decide qual usar a cada iteração, com pesos que se ajustam ao "
            "desempenho histórico.",
            estilos["corpo"],
        ),
        Spacer(1, 0.2 * cm),
        Paragraph(
            "<b>Como é decidido o número k de aulas removidas por iteração:</b> "
            "Quando ``destroy_limit_decrescente`` está ativo, k é sorteado em "
            "[minimo_destroy, n_max(i)], onde n_max(i) decai de 30 % das aulas até "
            "~1/δ disso (δ=3) ao longo da busca. Quando desativado, "
            "k = max(minimo_destroy, round(qtd_alocadas × fracao_destroy)). "
            "Cada operador pode remover EXATAMENTE k, MENOS (quando faltam candidatos) "
            "ou MAIS (operadores que removem em blocos — cursos, currículos, professores).",
            estilos["corpo"],
        ),
        Spacer(1, 0.3 * cm),

        Paragraph("2.1 Operadores do artigo de Kiefer (11)", estilos["h2"]),
        _tabela(bloco_artigo),
        Spacer(1, 0.4 * cm),

        Paragraph("2.2 Operadores específicos do projeto (6)", estilos["h2"]),
        _tabela(bloco_projeto),
        Spacer(1, 0.3 * cm),
        Paragraph(
            "<b>Aulas fixas:</b> todos os operadores protegem aulas declaradas "
            "como ``eh_fixa=True`` na instância — elas nunca são removidas. "
            "Isso é garantido pelo helper ``_eh_removivel`` no módulo "
            "``alns_destroy_ops``.",
            estilos["corpo"],
        ),
    ]


def _secao_repair(estilos):
    """Sete operadores de reparo detalhados."""
    cabec = ["Operador", "Regra de inserção", "Complexidade", "Origem"]
    linhas = [
        ["greedy_repair",
         "Para cada aula pendente (ordenada por MRV), insere no PRIMEIRO candidato "
         "viável da lista <code>candidatos_ordenados</code> (respeita turnos).",
         "Barata — sem avaliação da FO.",
         "1-stage clássico."],
        ["best_insertion_repair",
         "Para cada aula pendente, avalia delta da FO em TODAS as posições viáveis "
         "e insere na de menor impacto.",
         "Cara — O(n · positions).",
         "1-stage clássico. Operador de referência para normalização por tempo."],
        ["regret_repair",
         "5-regret: a cada passo, calcula regret = Σ(custo_i − custo_1) para i=2..5. "
         "Insere a aula de MAIOR regret em sua melhor posição.",
         "Muito cara.",
         "Kiefer Alg. 5 / Ropke &amp; Pisinger 2006."],
        ["greedy_noise_repair",
         "Como greedy_repair, mas adiciona ruído uniforme μ·p_max ao custo de "
         "inserção. μ=0.04.",
         "Barata.",
         "Kiefer Alg. 5 com noise."],
        ["regret_noise_repair",
         "Como regret_repair, mas com ruído μ·p_max no custo.",
         "Muito cara.",
         "Kiefer Alg. 5 com noise."],
        ["2stage_best_repair",
         "Versão PURA (ν=0): sorteia SD/LD/random, ordena por prioridade determinística "
         "e insere cada aula no slot de menor delta da FO. Estágio 2: tenta trocar sala "
         "dentro do mesmo período se reduzir FO.",
         "Cara (dois estágios).",
         "Kiefer Alg. 4 — pura."],
        ["2stage_mean_repair",
         "Como 2stage_best PURO (ν=0), mas custo dividido por η=1.3 — tolera penalidades "
         "moderadas e distribui de forma mais uniforme.",
         "Cara.",
         "Kiefer Alg. 4 — pura."],
        ["2stage_best_noise_repair",
         "Variante 2stage_best com ruído duplo: ν=6 perturba a prioridade na ordenação E "
         "μ·p_max=0.04·p_max perturba o custo de inserção. Diversifica.",
         "Cara.",
         "Kiefer Alg. 4 — noise."],
        ["2stage_mean_noise_repair",
         "Como 2stage_mean com o mesmo ruído duplo (ν=6 + μ=0.04). Combina suavização "
         "η e perturbação estocástica.",
         "Cara.",
         "Kiefer Alg. 4 — noise."],
    ]
    cabec_e_linhas = [cabec] + [
        [Paragraph(c, estilos["corpo_pequeno"]) for c in linha] for linha in linhas
    ]
    tabela = Table(cabec_e_linhas, colWidths=[3.6 * cm, 6.4 * cm, 2.6 * cm, 4.4 * cm])
    tabela.setStyle(estilos["tabela_cabecalho"])

    return [
        Paragraph("3. Operadores de reparo", estilos["h1"]),
        Paragraph(
            "Nove operadores de reparo compõem o portfólio atual — todos os 8 do "
            "artigo de Kiefer (Algoritmos 4 e 5) mais o <code>best_insertion_repair</code> "
            "pré-existente do projeto. Todos respeitam as restrições hard via "
            "<code>violacoes_hard</code> e geram soluções hard-viáveis (ou parcialmente, "
            "se faltarem candidatos). Diferentemente dos destroy, o reparo SEMPRE TENTA "
            "ALOCAR as aulas pendentes — não há regra de k aqui.",
            estilos["corpo"],
        ),
        Paragraph(
            "<b>Reparo de aulas não inseridas:</b> quando um candidato não tem posição "
            "hard-viável, o ALNS deixa a aula como não-alocada (contabilizada pela "
            "penalidade adaptativa). Para recuperação pesada, o projeto usa a "
            "<b>cadeia de ejeção</b> (módulo <code>timetable/solver/explosao.py</code>), "
            "que removia conflitos em cadeia para abrir espaço — preservada por já se "
            "mostrar mais eficiente que o backtracking estilo Carter et al. (1996) "
            "descrito no artigo.",
            estilos["corpo"],
        ),
        Spacer(1, 0.2 * cm),
        tabela,
        Spacer(1, 0.3 * cm),
        Paragraph(
            "<b>Hiperparâmetros relevantes:</b> ``repair_k_regret``=5 (k do "
            "regret-k), ``repair_noise_insercao``=0.04 (μ no ruído de inserção), "
            "``repair_eta``=1.3 (suavização do 2-stage mean), "
            "``repair_noise_prioridade``=6 (ν no ruído da prioridade do 2-stage). "
            "Os defaults seguem a Tabela 3 do artigo.",
            estilos["corpo_pequeno"],
        ),
    ]


def _secao_features(estilos):
    features = [
        ("Destroy limit decrescente (Seção 3.1.3)",
         "n_max(i) = ⌊n_0_max − i^y⌋, com y = log_m((δ−1)/δ · n_0_max). "
         "Garante n_max(∞) ≈ n_0_max / δ. Implementação: classe "
         "DestroyLimitDecrescente em <code>alns_features.py</code>."),
        ("Penalidade adaptativa para inviabilidade (Seção 3.1.5)",
         "p = max(1, p/α) ao aceitar viável; p = min(p·α, p_max) ao aceitar "
         "inviável. Substitui a penalidade fixa pelo esquema de Gendreau "
         "et al. (1994). p_max é estimado pelos pesos soft do problema. "
         "Implementação: PenalidadeInviabAdaptativa."),
        ("Normalização de pesos pelo tempo (Seção 3.1.1)",
         "w_j ← (1-r) w_j + r · (π_j/φ_j) · (t_ref/t_j). Aplica-se apenas "
         "a operadores de reparo. Garante que operadores caros mas bons "
         "não percam espaço na roleta. Implementação: TempoOperadorTracker."),
        ("Reheats (Seção 3.1.4)",
         "Após h iterações sem novo melhor global, T ← -ψ·f(incumbente)/ln 0.5 "
         "e n_max é restaurado ao valor inicial. Mecanismo principal de "
         "escape de ótimos locais. Implementação: Reheater."),
        ("Scores Kiefer σ1/σ2/σ3 (Seção 3.1.1)",
         "σ1=30 (novo melhor global), σ2=15 (melhora corrente), "
         "σ3=18 (aceita piora). σ3 &gt; σ2 favorece diversificação."),
    ]
    linhas = [["Mecanismo", "Descrição"]]
    linhas.extend([
        [Paragraph(nome, estilos["corpo_pequeno"]),
         Paragraph(desc, estilos["corpo_pequeno"])]
        for nome, desc in features
    ])
    tabela = Table(linhas, colWidths=[5.5 * cm, 10.5 * cm])
    tabela.setStyle(estilos["tabela_cabecalho"])

    return [
        Paragraph("4. Mecanismos adaptativos", estilos["h1"]),
        Paragraph(
            "Cinco mecanismos do artigo foram incorporados como features "
            "opt-in à função <code>alns_search</code>. Todos preservam "
            "retrocompatibilidade — quando desativados, o ALNS funciona "
            "como antes.",
            estilos["corpo"],
        ),
        Spacer(1, 0.2 * cm),
        tabela,
    ]


def _secao_parametros(estilos, parametros_usados):
    tabela_artigo = [
        ["Parâmetro", "Valor (artigo)", "Default no projeto", "Significado"],
        ["ψ (psi)", "4 %", "4 %", "Aceita ψ% pior com prob. 50 % no início"],
        ["T_end", "0.02", "≥ temperatura_minima", "Temperatura-alvo do SA"],
        ["h (reheat_iters)", "60 000", "1 500 (ou tunável)",
         "Iters sem melhora para reheat"],
        ["σ1 / σ2 / σ3", "30 / 15 / 18", "30 / 15 / 18", "Scores ALNS"],
        ["r (reaction_factor)", "0.16", "0.20", "Taxa de atualização de pesos"],
        ["α (penalty α)", "1.001", "1.001", "Ajuste da penalidade inviável"],
        ["d_s / d_l", "30 % / 25 %", "30 %", "% inicial de destruição"],
        ["δ (destroy_delta)", "3", "3", "Fator de decréscimo de n_max"],
        ["β (relatedness)", "1", "n/a", "Peso de estudantes em related"],
        ["κ (kappa)", "5", "5", "Probabilidade de seleção em destroy"],
        ["s (segmento_iters)", "100", "100", "Tamanho do segmento adaptativo"],
    ]
    t_artigo = Table(tabela_artigo, colWidths=[3.5 * cm, 2.8 * cm, 3.5 * cm, 6.2 * cm])
    t_artigo.setStyle(estilos["tabela_cabecalho"])

    return [
        Paragraph("5. Parâmetros (Tabela 3 do artigo)", estilos["h1"]),
        Paragraph(
            "Os parâmetros foram preservados do artigo sempre que possível. "
            "As adaptações refletem o porte das instâncias do projeto "
            "(geralmente 30–300 aulas em vez das ~400 do ITC-2007).",
            estilos["corpo"],
        ),
        Spacer(1, 0.2 * cm),
        t_artigo,
        Spacer(1, 0.4 * cm),
        Paragraph(
            "<b>Justificativa para h = 1 500.</b> O artigo usa h = 60 000 "
            "porque executa por 480 s a ~100 iters/s em instâncias grandes. "
            "Como este projeto opera com instâncias menores e laços de "
            "200–1 500 iters, h = 60 000 nunca dispararia. h = 1 500 — "
            "comparável a 1–2 segmentos — preserva a semântica.",
            estilos["corpo"],
        ),
    ]


def _secao_metricas(estilos, ctx_runtime):
    """Tabela com métricas reais coletadas pela execução."""
    if not ctx_runtime:
        return [
            Paragraph("6. Métricas calculadas por tempo", estilos["h1"]),
            Paragraph(
                "Esta seção fica vazia quando o PDF é gerado sem uma "
                "execução de referência. Para preenchê-la, rode o "
                "script passando --instancia.",
                estilos["corpo"],
            ),
        ]

    res = ctx_runtime["resultado"]
    tempo_total = ctx_runtime["tempo_s"]
    instancia = ctx_runtime["instancia"]
    n_aulas = ctx_runtime["n_aulas"]
    fo_ini = res.avaliacao_inicial.objetivo
    fo_best = res.avaliacao_best_global.objetivo
    iters = res.iteracoes
    iters_por_s = iters / tempo_total if tempo_total > 0 else 0

    resumo = [
        ["Métrica", "Valor"],
        ["Instância", instancia],
        ["Aulas expandidas", str(n_aulas)],
        ["Iterações executadas", str(iters)],
        ["Tempo total (s)", f"{tempo_total:.2f}"],
        ["Iters por segundo", f"{iters_por_s:.1f}"],
        ["FO inicial", f"{fo_ini:.3f}"],
        ["FO best global", f"{fo_best:.3f}"],
        ["Melhoria absoluta", f"{fo_ini - fo_best:.3f}"],
        ["Melhoria relativa", f"{(fo_ini - fo_best)/max(fo_ini, 1e-9)*100:.1f}%"],
        ["Movimentos aceitos", str(res.movimentos_aceitos)],
        ["Melhorias do best global", str(res.melhorias_best_global)],
        ["Melhorias da solução corrente", str(res.melhorias_corrente)],
        ["Reheats disparados", str(getattr(res, "n_reheats", 0))],
        ["Inviáveis geradas / aceitas",
         f"{getattr(res, 'n_inviaveis_geradas', 0)} / {getattr(res, 'n_inviaveis_aceitas', 0)}"],
    ]
    t_resumo = Table(resumo, colWidths=[7.0 * cm, 9.0 * cm])
    t_resumo.setStyle(estilos["tabela_cabecalho"])

    # Tabela de operadores
    ops = [["Operador", "Tipo", "Usos", "Melhorias", "Aceitos", "Peso final"]]
    for s in res.estatisticas_operadores:
        ops.append([
            s.nome_operador, s.tipo_operador, str(s.vezes_usado),
            str(s.melhorias), str(s.aceitos), f"{s.peso_final:.3f}",
        ])
    t_ops = Table(ops, colWidths=[5.0 * cm, 1.8 * cm, 1.6 * cm, 2.0 * cm, 1.8 * cm, 2.4 * cm])
    t_ops.setStyle(estilos["tabela_cabecalho"])

    return [
        Paragraph("6. Métricas calculadas por tempo", estilos["h1"]),
        Paragraph(
            "Os números abaixo vêm de uma execução real do ALNS na "
            "instância especificada via linha de comando.",
            estilos["corpo"],
        ),
        Spacer(1, 0.2 * cm),
        Paragraph("Resumo da execução", estilos["h2"]),
        t_resumo,
        Spacer(1, 0.4 * cm),
        Paragraph("Estatísticas por operador", estilos["h2"]),
        t_ops,
        Spacer(1, 0.3 * cm),
        Paragraph(
            f"<i>O ratio iters/s ≈ {iters_por_s:.1f} é a métrica-chave para "
            "dimensionar h (reheat_iters): h ≈ iters_alvo / 5 funciona bem "
            "para permitir 5 reheats em um budget típico.</i>",
            estilos["corpo_pequeno"],
        ),
    ]


def _secao_referencias(estilos):
    return [
        PageBreak(),
        Paragraph("7. Referências", estilos["h1"]),
        Paragraph(
            "Kiefer, A., Hartl, R. F., &amp; Schnell, A. (2017). Adaptive "
            "large neighborhood search for the curriculum-based course "
            "timetabling problem. <i>Annals of Operations Research</i>, "
            "252(2), 255–282.",
            estilos["corpo"],
        ),
        Paragraph(
            "Ropke, S., &amp; Pisinger, D. (2006). An adaptive large "
            "neighborhood search heuristic for the pickup and delivery "
            "problem with time windows. <i>Transportation Science</i>, "
            "40(4), 455–472.",
            estilos["corpo"],
        ),
        Paragraph(
            "Pisinger, D., &amp; Ropke, S. (2007). A general heuristic for "
            "vehicle routing problems. <i>Computers and Operations "
            "Research</i>, 34(8), 2403–2435.",
            estilos["corpo"],
        ),
        Paragraph(
            "Shaw, P. (1998). Using constraint programming and local search "
            "methods to solve vehicle routing problems. In <i>Principles and "
            "Practice of Constraint Programming—CP98</i>. LNCS 1520, 417–431.",
            estilos["corpo"],
        ),
        Paragraph(
            "Kirkpatrick, S., Gelatt, C. D., &amp; Vecchi, M. P. (1983). "
            "Optimization by simulated annealing. <i>Science</i>, "
            "220(4598), 671–680.",
            estilos["corpo"],
        ),
        Paragraph(
            "Gendreau, M., Hertz, A., &amp; Laporte, G. (1994). A tabu search "
            "heuristic for the vehicle routing problem. <i>Management "
            "Science</i>, 40(10), 1276–1290.",
            estilos["corpo"],
        ),
        Paragraph(
            "Lewis, R., &amp; Thompson, J. (2015). Analysing the effects of "
            "solution space connectivity with an effective metaheuristic for "
            "the course timetabling problem. <i>European Journal of "
            "Operational Research</i>, 240(3), 637–648.",
            estilos["corpo"],
        ),
    ]


# =====================================================================
# Execução de referência
# =====================================================================

def _executar_alns_para_metricas(caminho_instancia: Path, tempo_max_s: float):
    """Executa ALNS para coletar métricas reais que entram no PDF."""
    from timetable.parsing.parser_ctt import load_ctt
    from timetable.expansion.expandir_aulas import expandir_aulas
    from timetable.domain.dominio import dominios as construir_dominios
    from timetable.constraints.hard_preprocess import construir_cache_hard
    from timetable.evaluation.avaliador import Avaliador
    from timetable.solver.construtivo import (
        construir_solucao_guloso_restricao_mrv_lcv,
    )
    from timetable.solver.alns import alns_search

    problema = load_ctt(str(caminho_instancia))
    aulas = expandir_aulas(problema)
    doms = construir_dominios(problema, aulas)
    cache = construir_cache_hard(problema)
    avaliador = Avaliador(
        problema, aulas, cache_hard=cache,
        pesos_soft=problema.pesos_soft, variante_janelas="v1",
    )
    resc = construir_solucao_guloso_restricao_mrv_lcv(
        problema=problema, aulas=aulas, doms=doms, cache=cache,
        rng=random.Random(42),
    )
    sol = resc.solucao

    t0 = time.perf_counter()
    res = alns_search(
        sol=sol, problema=problema, aulas=aulas, doms=doms,
        avaliador=avaliador, cache=cache,
        iters=10_000, tamanho_segmento=100,
        rng=random.Random(42),
        tempo_max_s=tempo_max_s,
        destroy_limit_decrescente=True, destroy_pct_inicial=0.30,
        penalidade_adaptativa=True,
        normalizar_pesos_por_tempo=True,
        reheat_ativo=True, reheat_iters=1_500,
        usar_scores_kiefer=True,
    )
    tempo_total = time.perf_counter() - t0

    return {
        "instancia": caminho_instancia.name,
        "n_aulas": len(aulas),
        "tempo_s": tempo_total,
        "resultado": res,
    }


# =====================================================================
# Main
# =====================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Gera PDF didático sobre o ALNS deste projeto."
    )
    parser.add_argument(
        "--instancia", type=Path,
        default=Path("data/instances/toy_UFES.ctt"),
        help="Instância para coletar métricas reais.",
    )
    parser.add_argument(
        "--tempo-max-s", type=float, default=6.0,
        help="Tempo máximo da execução de referência.",
    )
    parser.add_argument(
        "--saida", type=Path,
        default=Path("docs/alns_kiefer_explicacao.pdf"),
        help="Caminho do PDF de saída.",
    )
    parser.add_argument(
        "--sem-execucao", action="store_true",
        help="Não executa ALNS; gera PDF apenas com a parte conceitual.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    estilos = _estilos()

    # Coleta métricas reais (opcional)
    ctx_runtime = None
    if not args.sem_execucao:
        if not args.instancia.exists():
            logger.warning(
                "Instância %s não encontrada — gerando PDF sem métricas.",
                args.instancia,
            )
        else:
            logger.info(
                "Executando ALNS em %s (tempo máx %.1fs) para coletar métricas…",
                args.instancia, args.tempo_max_s,
            )
            ctx_runtime = _executar_alns_para_metricas(
                args.instancia, args.tempo_max_s
            )
            logger.info(
                "Execução concluída: FO %.3f → %.3f em %d iters / %.2fs",
                "Execução concluída: FO %.3f → %.3f em %d iters / %.2fs",
                ctx_runtime["resultado"].avaliacao_inicial.objetivo,
                ctx_runtime["resultado"].avaliacao_best_global.objetivo,
                ctx_runtime["resultado"].iteracoes,
                ctx_runtime["tempo_s"],
            )

    # Monta o documento
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(args.saida),
        pagesize=A4,
        leftMargin=2.2 * cm, rightMargin=2.2 * cm,
        topMargin=2.0 * cm, bottomMargin=2.0 * cm,
        title="ALNS - Replicacao para Tabela-Horario",
        author="Projeto Tabela-Horario",
    )

    elementos: List = []
    elementos.extend(_capa(estilos))
    elementos.extend(_secao_introducao(estilos))
    elementos.append(PageBreak())
    elementos.extend(_secao_destroy(estilos))
    elementos.extend(_secao_repair(estilos))
    elementos.append(PageBreak())
    elementos.extend(_secao_features(estilos))
    elementos.append(PageBreak())
    elementos.extend(_secao_parametros(estilos, {}))
    elementos.append(PageBreak())
    elementos.extend(_secao_metricas(estilos, ctx_runtime))
    elementos.extend(_secao_referencias(estilos))

    doc.build(elementos)
    logger.info("PDF gerado em %s (%d bytes)", args.saida, args.saida.stat().st_size)


if __name__ == "__main__":
    main()
