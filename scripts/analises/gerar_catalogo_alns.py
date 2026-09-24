"""
scripts.analises.gerar_catalogo_alns
===========================

FONTE DA VERDADE do catálogo ``docs/guias/catalogo_alns.xlsx``.

Todo o conteúdo das 5 abas (Resumo, Destrutivos, Reparos, Janelas v1_v2_v3,
Softs) está embutido neste módulo como dados Python (listas/strings em
português). Para alterar o catálogo, edite os dados abaixo e regenere a
planilha: NÃO edite o .xlsx à mão, pois a próxima regeneração sobrescreve.

Uso::

    python -m scripts.analises.gerar_catalogo_alns
    python -m scripts.analises.gerar_catalogo_alns --saida outro/caminho.xlsx

A planilha gerada é texto puro (sem fórmulas), com o layout padrão do
catálogo: título mesclado, subtítulo, cabeçalhos azuis, zebra clara nas
linhas de dados e rodapés de nota em amarelo. Alturas de linha são
aproximadas pelo comprimento do texto (linhas = len/largura da coluna;
altura = linhas x 13,5 + 6).

Histórico relevante (2026-07-15): os reparos passaram de 13 para 11
operadores, ``2stage_mean_repair`` e ``2stage_mean_noise_repair`` foram
removidos (sem contraparte teórica na FO do COMP-UFES, onde capacidade de
sala é hard) e o estágio 2 dos operadores 2-stage (troca de sala
pós-inserção) foi ativado (bug corrigido). Ver CHANGELOG.md.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# ----------------------------------------------------------------------
# Paleta e estilos (idênticos ao catálogo original)
# ----------------------------------------------------------------------
AZUL_ESCURO = "1F4E79"   # títulos e cabeçalhos
AZUL_MEDIO = "2E74B5"    # subtítulo
ZEBRA = "F2F5FB"         # linhas pares das tabelas
NOTA_FUNDO = "FFF2CC"    # rodapés de nota (aba Reparos)
CINZA_NOTA = "595959"    # texto dos rodapés amarelos
CINZA_CLARO = "7F7F7F"   # nota cinza (aba Softs)

FONTE_TITULO = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
FONTE_SUBTITULO = Font(name="Calibri", size=10, italic=True, color="FFFFFF")
FONTE_SECAO = Font(name="Calibri", size=11, bold=True, color=AZUL_ESCURO)
FONTE_CABECALHO = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONTE_DADOS = Font(name="Calibri", size=10)
FONTE_NOTA = Font(name="Calibri", size=9, italic=True, color=CINZA_NOTA)
FONTE_NOTA_CINZA = Font(name="Calibri", size=9, italic=True, color=CINZA_CLARO)

FILL_TITULO = PatternFill("solid", fgColor=AZUL_ESCURO)
FILL_SUBTITULO = PatternFill("solid", fgColor=AZUL_MEDIO)
FILL_CABECALHO = PatternFill("solid", fgColor=AZUL_ESCURO)
FILL_ZEBRA = PatternFill("solid", fgColor=ZEBRA)
FILL_NOTA = PatternFill("solid", fgColor=NOTA_FUNDO)

ALTURA_TITULO = 26.0
ALTURA_SUBTITULO = 30.0
ALTURA_CABECALHO = 30.0


# ======================================================================
# ABA 1, Resumo
# ======================================================================
RESUMO = {
    "nome": "Resumo",
    "titulo": 'Catálogo do ALNS "proposto", COMP-UFES',
    "subtitulo": (
        "Referência dos operadores, softs e variantes de janela. "
        "Gerado a partir do código (timetable/), jul/2026."
    ),
    "larguras": [30.0, 74.0],
    "n_cols_titulo": 3,
    "freeze": "A4",
    "alinh_colunas": ["left", "left"],
    "conteudo": [
        ("vazio",),
        ("secao", "Conteúdo da planilha"),
        ("cabecalho", ["Aba", "O que contém"]),
        ("linha", ["Destrutivos",
                   "16 operadores de remoção (destroy), o que removem e qual soft visam."]),
        ("linha", ["Reparos",
                   "11 operadores de reinserção (repair), como reinserem, com exemplo, "
                   "e qual soft minimizam."]),
        ("linha", ["Janelas v1/v2/v3",
                   "Períodos vagos em produção; versões numeradas no histórico Git."]),
        ("linha", ["Softs",
                   "As 6 restrições fracas (RFc1-RFc6), o que conta como violação e os "
                   "pesos por campus."]),
        ("vazio",),
        ("secao", "Números do ALNS proposto"),
        ("cabecalho", ["Item", "Valor"]),
        ("linha", ["Operadores de destruição (ativos)", "16"]),
        ("linha", ["Operadores de reparo", "11"]),
        ("linha", ["Restrições fracas / softs (RFc1-6)", "6"]),
        ("linha", ["Variantes da soft de janelas",
                   '1 ativa: periodos_vagos; v1/v2/v3 no histórico Git']),
        ("linha", ["Modos de seleção de operadores",
                   "3,    selecao_reativa (PADRÃO), roleta_pesos, uniforme"]),
        ("linha", ["Restrições fortes / hard (RFt1-8)",
                   "8  (sempre respeitadas durante destroy e repair)"]),
        ("vazio",),
        ("secao", "Observações"),
        ("cabecalho", ["Tópico", "Nota"]),
        ("linha", ["Construtivo que alimenta o ALNS",
                   "O ALNS parte da melhor solução construtiva da instância (viável → "
                   "menos não-alocadas → menor FO); costuma ser o fo_gulosa_cpp. A "
                   "escolha da aula é por MRV em todos os construtivos. Ver "
                   "docs/MODELO_E_ALGORITMO.md."]),
        ("linha", ["Períodos vagos do professor",
                   "Cada período vazio entre aulas consecutivas vale uma unidade. "
                   "Zero/uma aula custa zero. Sem isenções implícitas entre turnos."]),
        ("linha", ["Seleção de operadores",
                   "O modo PADRÃO (e método defendido na dissertação) é a "
                   "selecao_reativa. Os modos roleta_pesos e uniforme seguem no "
                   "código como tratamentos de comparação, hoje ADIADOS (ver "
                   "docs/EXPERIMENTOS.md). Os 3 compartilham o MESMO "
                   "conjunto de 16+11 operadores; diferem só em como sorteiam o "
                   "par (destroy, repair) a cada iteração. Configurável em "
                   "solver/config.py (SELECAO_OPERADOR)."]),
        ("linha", ["Terminologia",
                   "período = (dia, horário);  timeslot = período + sala;  horário = "
                   "índice do horário dentro do dia. No código: Periodo(dia, horario) e "
                   "Timeslot(periodo, recurso)."]),
    ],
}


# ======================================================================
# ABA 2, Destrutivos
# ======================================================================
_DESTRUTIVOS_LINHAS = [
    (1, "random_destroy", "Diversificação pura (exploração base)",
     "- (nenhuma específica)",
     "Sorteia n aulas com probabilidade uniforme.", "Kiefer §3.2.2"),
    (2, "worst_destroy", "Remover as aulas de maior impacto na FO",
     "Todas (FO global)",
     "Amostra aulas, mede Δ da FO ao remover e tira as de maior impacto (por aula).",
     "Kiefer §3.2.3"),
    (3, "worst_curso_destroy", "Atacar os cursos mais penalizados",
     "Todas (por curso)",
     "Ordena cursos por penalidade soft e remove o pior via roleta κ.",
     "Kiefer §3.2.3 (fiel)"),
    (4, "related_destroy", "Intensificação por similaridade",
     "- (relatedness)",
     "Shaw 1998: remove aulas similares à semente (estudantes + conflitos "
     "compartilhados).",
     "Kiefer §3.2.1 / Shaw 1998"),
    (5, "random_penalty_destroy", "Focar cursos com penalidade > 0",
     "Todas (cursos penalizados)",
     "Sorteia entre aulas de cursos cuja soma de penalidades é positiva.",
     "Kiefer §3.2.4"),
    (6, "random_period_destroy", "Liberar um período inteiro",
     "compactacao_curriculo (indireto)",
     "Remove todas as aulas de um (dia, horário) sorteado.", "Kiefer §3.2.5"),
    (7, "room_day_destroy", "Reorganizar a ocupação de sala",
     "estabilidade_sala (indireto)",
     "Remove todas as aulas de uma (sala, dia) sorteada.", "Kiefer §3.2.6"),
    (8, "isolation_capacity_destroy", "Desfazer aulas isoladas no currículo",
     "compactacao_curriculo",
     "Foca aulas sem vizinho no período ±1 dentro do currículo.",
     "Kiefer §3.2.7 (adaptado)"),
    (9, "spread_stability_destroy", "Melhorar estabilidade temporal e de sala",
     "estabilidade_horario + estabilidade_sala",
     "Seleciona cursos com pior (estabilidade_horario + estabilidade_sala).",
     "Kiefer §3.2.8 (adaptado)"),
    (10, "curriculum_destroy", "Compactar currículos",
     "compactacao_curriculo",
     "Currículos com pior compactação → remove todas as suas aulas.",
     "Kiefer §3.2.9"),
    (11, "teacher_destroy", "Reorganizar a agenda de um professor",
     "janelas_professor / sobrecarga_professor",
     "Sorteia um professor e remove todas as suas aulas.", "Kiefer §3.2.10"),
    (12, "unassigned_focused_destroy",
     "Abrir espaço para aulas não-alocadas (viabilidade)",
     "- (foco em alocação)",
     "Remove aulas que bloqueiam aulas atualmente não alocadas.", "Projeto"),
    (13, "worst_turno_destroy", "Atacar o turno mais penalizado",
     "Todas (por turno)",
     "Identifica o turno (mat./vesp./not.) de pior FO e remove suas aulas.",
     "Projeto"),
    (14, "janelas_professor_destroy", "Reduzir janelas de professor",
     "janelas_professor",
     "Professores com mais janelas → remove aulas extremas do dia (1ª/última).",
     "Projeto"),
    (15, "sobrecarga_professor_destroy", "Reduzir sobrecarga docente",
     "sobrecarga_professor",
     "Professores mais sobrecarregados → remove suas aulas.", "Projeto"),
    (16, "optativas_turno_destroy", "Corrigir optativa em turno errado",
     "optativas_turno",
     "Remove optativas alocadas em turno diferente do currículo.", "Projeto"),
]

DESTRUTIVOS = {
    "nome": "Destrutivos",
    "titulo": "Operadores de destruição (destroy), 16",
    "subtitulo": (
        "Cada operador recebe n (nº de aulas a remover) e devolve as aulas "
        "retiradas. Softs-alvo = restrição fraca que o operador tende a melhorar."
    ),
    "larguras": [4.0, 27.0, 30.0, 26.0, 44.0, 20.0],
    "n_cols_titulo": 6,
    "freeze": "A5",
    "alinh_colunas": ["center", "left", "left", "left", "left", "left"],
    "conteudo": [
        ("vazio",),
        ("cabecalho", ["#", "Operador (código)", "Finalidade", "Softs-alvo",
                       "Como decide o que remover", "Origem"]),
    ] + [("linha", list(linha)) for linha in _DESTRUTIVOS_LINHAS],
}


# ======================================================================
# ABA 3: Reparos (11 operadores, auditados contra o código em 2026-07-15)
# ======================================================================
_REPAROS_LINHAS = [
    (1, "greedy_repair", "Reinserção rápida gulosa", "Todas (FO global)",
     "Ordena as pendentes da mais difícil para a mais fácil (menos posições "
     "viáveis primeiro; empate por mais currículos e mais alunos) e aloca cada "
     "uma na PRIMEIRA posição viável da sua lista de candidatos (ordem fixa do "
     "domínio), sem calcular a FO de nenhuma alternativa. É o único reparo que "
     "não avalia custo, por isso é o mais rápido e o menos preciso.",
     "Prog#1 tem 3 vagas viáveis: (seg 8h, Sala1), (ter 8h, Sala2), (qua 10h, "
     "Sala1). Entra na primeira da lista (seg 8h), mesmo que ter 8h criasse "
     "menos janelas. Segue para a próxima aula.",
     "Base do projeto"),
    (2, "best_insertion_repair", "Reinserção de menor impacto", "Todas (FO global)",
     "Mesma ordem de aulas do greedy, mas para CADA pendente simula a inserção "
     "em TODAS as posições viáveis: aloca, mede a FO, desaloca, e fica com a de "
     "menor FO (custo de inserção †). Empates são decididos por uma regra fixa "
     "(horário, dia, sala, professor), mantendo o resultado reprodutível.",
     "Prog#1 pode ir em 3 vagas. Simulando: seg 8h sobe a FO em +3 (cria "
     "janela), ter 8h em +0 (encosta em aula do professor), qua 10h em +2 "
     "(troca de sala). Escolhe ter 8h.",
     "Base do projeto"),
    (3, "regret_repair", "Priorizar quem 'mais perde' se esperar",
     "Todas (FO global)",
     "k-regret com k=5, por rodadas. Em cada rodada calcula, para TODAS as "
     "pendentes, os custos (†) das suas vagas em ordem crescente e o "
     "arrependimento = (2º−1º)+(3º−1º)+(4º−1º)+(5º−1º). Se a aula tem menos de "
     "5 vagas, cada vaga faltante soma a penalidade máxima estimada (p̂max): "
     "quem tem poucas opções ganha regret alto de propósito. Insere a aula de "
     "MAIOR regret na sua melhor vaga e recomeça (os custos mudam após cada "
     "inserção).",
     "Aula A: custos 1, 9, 10 e 2 vagas faltantes → regret = 8+9+p̂max+p̂max "
     "(altíssimo). Aula B: custos 2, 2, 3, 3, 4 → regret = 0+1+1+2 = 4. A "
     "entra primeiro e garante sua única vaga boa antes que B a ocupe.",
     "Kiefer 2017"),
    (4, "greedy_noise_repair", "Greedy com diversificação", "Todas (FO global)",
     "Igual ao best_insertion (testa todas as vagas e mede o custo †), mas soma "
     "a cada custo um ruído uniforme sorteado em [−0,04·p̂max, +0,04·p̂max], "
     "onde p̂max é a penalidade máxima estimada a partir dos pesos soft da "
     "instância. O ruído (4%) só inverte a escolha quando duas vagas estão "
     "quase empatadas, diversifica sem destruir a qualidade.",
     "Vagas com custos 10,0 e 10,3, ruído de até ±0,8: às vezes a de 10,3 "
     "'vence' e o ALNS explora um caminho que o guloso puro nunca visitaria. "
     "Uma vaga de custo 25 continua nunca sendo escolhida.",
     "Kiefer 2017"),
    (5, "regret_noise_repair", "Regret com diversificação", "Todas (FO global)",
     "O mesmo 5-regret do nº 3, com o ruído uniforme do nº 4 somado a cada "
     "custo antes de ordenar as vagas. O ruído muda tanto qual vaga é 'a "
     "melhor' de cada aula quanto a ordem em que as aulas são inseridas.",
     "Duas aulas com regrets 12,1 e 12,4: com ruído, ora uma entra primeiro, "
     "ora a outra, e quem entra primeiro pode ocupar a vaga que a outra "
     "queria, gerando soluções finais diferentes.",
     "Kiefer 2017"),
    (6, "2stage_best_repair", "2 estágios: prioridade + melhor vaga",
     "Todas (FO global)",
     "Estágio 1: sorteia (chances iguais) uma regra de ordenação, SD (menos "
     "períodos livres primeiro = aula mais 'sufocada'), LD (mais "
     "currículos+professores envolvidos primeiro) ou aleatória, e insere cada "
     "aula na vaga de menor custo (†), como o best_insertion. Estágio 2: ao "
     "final, para cada aula alocada, testa as salas alternativas livres no "
     "mesmo dia/horário (a checagem hard é feita com a aula desalocada) e "
     "efetiva a melhor troca quando ela reduz a FO.",
     "Com SD, a aula 'sufocada' com 1 vaga livre entra antes da que tem 12 "
     "vagas. No estágio 2, Prog#1 ficou na Sala3, mas a Sala1 (onde o curso já "
     "tem as demais aulas) está livre no mesmo dia/horário: a troca "
     "Sala3→Sala1 reduz estabilidade_sala e é efetivada.",
     "Kiefer 2017"),
    (7, "2stage_best_noise_repair", "2 estágios best + ruído",
     "Todas (FO global)",
     "O nº 6 com ruído em DOIS pontos: (a) na prioridade, soma um inteiro "
     "sorteado em [−6, +6] (ν=6) ao valor de SD/LD, bagunçando parcialmente a "
     "ordem de inserção; (b) no custo, o ruído uniforme de ±0,04·p̂max em "
     "cada vaga. Duas fontes independentes de diversificação. O estágio 2 "
     "(troca de sala no mesmo dia/horário quando reduz a FO) é idêntico ao do "
     "nº 6, sem ruído.",
     "Aulas com SD −3 e −5 (a de −3 é mais sufocada): com ruído inteiro de ±6 "
     "a ordem pode inverter; e mesmo com a ordem fixada, a vaga escolhida pode "
     "não ser a ótima.",
     "Kiefer 2017"),
    (8, "sobrecarga_professor_repair", "Reinserir aliviando o professor",
     "sobrecarga_professor",
     "Usa o mesmo esqueleto dos reparos gulosos (aulas difíceis primeiro, só "
     "vagas hard-viáveis), mas o critério é outro: para cada vaga mede APENAS "
     "o custo da soft sobrecarga_professor (excesso de aulas do professor no "
     "dia; sequência noite→manhã seguinte); empate decidido pela FO total. "
     "Conserta a soft-alvo sem piorar o resto à toa.",
     "O professor já tem 4 aulas na segunda. Vaga A (5ª aula na segunda): "
     "custo de sobrecarga alto. Vaga B (quarta, dia vazio): custo 0 → escolhe "
     "B. Se duas vagas zeram a sobrecarga, vence a de menor FO total.",
     "Projeto (soft-específico)"),
    (9, "compactacao_curriculo_repair", "Reinserir grudando as aulas do dia",
     "compactacao_curriculo",
     "Mesmo esqueleto do nº 8, com alvo na soft compactacao_curriculo: entre "
     "as vagas viáveis, escolhe a de menor custo de 'aula isolada' do "
     "currículo no dia (aula sem vizinha adjacente); empate pela FO total.",
     "O currículo tem aulas às 8h e 9h de terça. Vaga das 10h de terça: custo "
     "0 (encosta no bloco). Vaga das 15h: custo alto (aula isolada). Escolhe a "
     "das 10h.",
     "Projeto (soft-específico)"),
    (10, "janelas_professor_repair", "Reinserir fechando buracos do professor",
     "janelas_professor",
     "Mesmo esqueleto, com alvo na soft janelas_professor, avaliada na "
     "variante periodos_vagos (conta cada período vazio entre aulas do professor no "
     "dia, isento quando é a única aula dele no dia). Escolhe a vaga viável de "
     "menor custo dessa soft; empate pela FO total.",
     "O professor dá aula às 8h e 10h de quinta (janela às 9h). A vaga das 9h "
     "de quinta zera a janela → vence. Uma vaga solitária na sexta criaria "
     "nova aula isolada e perde.",
     "Projeto (soft-específico)"),
    (11, "optativas_turno_repair", "Reinserir a optativa no turno certo",
     "optativas_turno",
     "Mesmo esqueleto, com alvo na soft optativas_turno: minimiza a penalidade "
     "de disciplina optativa fora do turno do seu currículo, na prática, "
     "empurra a optativa para uma vaga dentro do turno esperado; empate pela "
     "FO total.",
     "Optativa de currículo noturno pendente. Vaga das 19h: custo 0. Vaga das "
     "10h: penalidade de turno. Entra às 19h: desde que hard-viável (sala "
     "livre, professor disponível).",
     "Projeto (soft-específico)"),
]

_NOTA_VAGA = (
    "(†) Vaga = candidato viável de inserção: um timeslot (período + sala) do "
    "domínio da aula que, no estado atual da solução, ainda está livre e não "
    "viola nenhuma restrição forte (hard), combinado com um professor "
    "elegível. Custo de inserção = quanto a FO (soma das penalidades soft) "
    "aumenta ao ocupar essa vaga; a \"melhor vaga\" é a de menor custo (menor "
    "impacto na FO). Só vagas viáveis entram na conta."
)

_NOTA_NAO_ALOCADA = (
    "(‡) E se o reparo NÃO conseguir reinserir todas as aulas?  Uma aula que "
    "ficou sem nenhum timeslot viável (depois da destruição) simplesmente "
    "permanece NÃO-ALOCADA na solução candidata: o reparo não força nem "
    "trava. O ALNS então avalia essa candidata somando uma penalidade alta "
    "por aula não-alocada (parâmetro penalidade_nao_alocada, padrão 1000) à "
    "FO. Isso a torna muito pior que uma solução completa, então o critério "
    "de aceitação (Simulated Annealing) quase sempre a REJEITA e a busca "
    "volta para a última solução completa. Ou seja: reparos parciais são "
    "tentados, mas praticamente nunca sobrevivem, a solução corrente nunca "
    "perde aulas."
)

_NOTA_AUDITORIA = (
    "(‡‡) Auditoria/decisão de 2026-07-15, conferida contra o código "
    "(timetable/solver/alns/ufes/reparacao.py e timetable/solver/alns/ufes/reparos/soft.py): os 11 "
    "operadores acima existem, estão registrados na roleta e executam. "
    "Mudanças desta data: (1) 2stage_mean_repair e 2stage_mean_noise_repair "
    "foram REMOVIDOS, no artigo de Kiefer et al. (2017), as variantes best e "
    "mean diferem apenas na estimativa da penalidade de capacidade de sala, "
    "que lá é restrição soft; no COMP-UFES capacidade é restrição HARD, logo "
    "o mean não tem contraparte teórica nesta FO (a aproximação anterior, "
    "dividir todos os custos por η, não alterava nenhuma escolha). (2) O "
    "estágio 2 dos operadores 2-stage (troca de sala pós-inserção no mesmo "
    "dia/horário) foi ATIVADO: estava inerte por bug; agora a checagem hard "
    "roda com a aula desalocada e a melhor troca é efetivada quando reduz a "
    "FO. Parâmetros vigentes (solver/config.py): k=5, μ=0,04, ν=6, p̂max "
    "estimado a partir dos pesos soft da instância, penalidade por aula "
    "não-alocada = 1000. Detalhes e impacto no oráculo de regressão: ver "
    "CHANGELOG.md. Convenção de leitura: (†) nas células remete à definição "
    "de vaga/custo de inserção neste rodapé."
)

REPAROS = {
    "nome": "Reparos",
    "titulo": "Operadores de reparo (repair), 11",
    "subtitulo": (
        "Depois da destruição, reinserem as aulas pendentes respeitando todas "
        "as hard. \"Custo de inserção\" (†) = quanto a FO sobe ao colocar a "
        "aula num timeslot; menor = melhor."
    ),
    "larguras": [4.0, 26.0, 24.0, 20.0, 54.0, 44.0, 20.0],
    "n_cols_titulo": 7,
    "freeze": "A5",
    "alinh_colunas": ["center", "left", "left", "left", "left", "left", "left"],
    "conteudo": [
        ("vazio",),
        ("cabecalho", ["#", "Operador (código)", "Finalidade", "Softs-alvo",
                       "Mecânica (como funciona)", "Exemplo fácil", "Origem"]),
    ] + [("linha", list(linha)) for linha in _REPAROS_LINHAS] + [
        ("vazio",),
        ("nota", _NOTA_VAGA),
        ("nota", _NOTA_NAO_ALOCADA),
        ("nota", _NOTA_AUDITORIA),
    ],
}


# ======================================================================
# ABA 4, Janelas v1_v2_v3
# ======================================================================
JANELAS = {
    "nome": "Janelas v1_v2_v3",
    "titulo": "Variantes da soft de janelas do professor (RFc5)",
    "subtitulo": (
        "Três formulações alternativas de \"buraco evitável\" na agenda do "
        "professor. Produção usa periodos_vagos; versões numeradas são históricas."
    ),
    "larguras": [8.0, 26.0, 34.0, 40.0, 24.0, 22.0],
    "n_cols_titulo": 6,
    "freeze": "A5",
    "alinh_colunas": ["left", "left", "left", "left", "left", "left"],
    "conteudo": [
        ("vazio",),
        ("cabecalho", ["Versão", "Módulo", "O que penaliza",
                       "Cálculo (por professor, por dia)", "Dia com 1 aula",
                       "Status"]),
        ("linha", ["periodos_vagos", "periodos_vagos_professor.py",
                   "Períodos vazios internos na agenda do professor",
                   "soma(h[i+1] - h[i] - 1), horários distintos ordenados",
                   "Isento", "ATIVA (padrão)"]),
        ("linha", ["v1", "janelas_professor.py",
                   "Janelas (buracos) entre a 1ª e a última aula do dia",
                   "gaps = span_dia − qtd_aulas_dia",
                   "Não gera gap (span = 1)", "Histórica (comparação)"]),
        ("linha", ["v2", "janelas_professor_v2.py",
                   "Aulas isoladas no dia (todos os dias)",
                   "Conta aulas sem vizinho imediato; inclui o dia de 1 aula",
                   "Penaliza (1 aula = isolada)", "Histórica (comparação)"]),
        ("linha", ["v3", "janelas_professor_v3.py",
                   "Aulas isoladas no dia, isentando o dia de 1 aula",
                   "Como a v2, mas dia com exatamente 1 aula recebe 0",
                   "Isento (penalidade 0)", "Histórica (Git)"]),
    ],
}


# ======================================================================
# ABA 5, Softs
# ======================================================================
SOFTS = {
    "nome": "Softs",
    "titulo": "Restrições fracas (softs), registro e pesos",
    "subtitulo": (
        "Cada soft é um módulo em timetable/problems/ufes/evaluation/. FO = soma ponderada "
        "das violações. Pesos vêm do arquivo da instância (ou padrão)."
    ),
    "larguras": [7.0, 25.0, 30.0, 44.0, 22.0, 10.0, 10.0, 11.0],
    "n_cols_titulo": 8,
    "freeze": "A5",
    "alinh_colunas": ["left", "left", "left", "left", "center", "center",
                      "center", "center"],
    "conteudo": [
        ("vazio",),
        ("cabecalho", ["RFc", "Componente (código)", "Módulo",
                       "O que conta como 1 violação", "Granularidade",
                       "Peso toy", "Peso ALG", "Peso VIX*"]),
        ("linha", ["RFc1", "compactacao_curriculo", "compactacao_curriculo.py",
                   "Cada aula isolada (gap interno) no dia de um currículo.",
                   "por currículo × dia", 1, 100, 1]),
        ("linha", ["RFc2", "estabilidade_sala", "estabilidade_sala.py",
                   "Cada sala extra usada por um curso na semana (mudança de sala).",
                   "por curso", 2, 5, 2]),
        ("linha", ["RFc3", "optativas_turno", "optativas_turno.py",
                   "Cada optativa alocada fora do turno principal do currículo.",
                   "por aula optativa", 1, 100, 1]),
        ("linha", ["RFc4", "estabilidade_horario", "estabilidade_horario.py",
                   "Dispersão temporal das aulas de um curso (horários não "
                   "recorrentes).",
                   "por curso", 1, 5, 3]),
        ("linha", ["RFc5", "janelas_professor", "periodos_vagos_professor.py (ativa)",
                   "Cada período vazio interno do professor no dia (isenta o dia de 1 "
                   "aula).",
                   "por professor × dia", 3, 50, 1]),
        ("linha", ["RFc6", "sobrecarga_professor", "sobrecarga_professor.py",
                   "Cada aula acima do máximo diário/semanal do professor.",
                   "por professor", 4, 1000, 1]),
        ("vazio",),
        ("nota_cinza",
         "* ALG = ALG_20232/20241 (mesmos pesos).  VIX usa os pesos padrão do "
         "runner; sobrecarga_professor não é declarada no arquivo VIX, então o "
         "combinador aplica peso 1,0 por padrão (conceitualmente ~0, pois VIX "
         "não tem 3 turnos). Pesos são ajustáveis por campus no cabeçalho da "
         "instância."),
    ],
}


ABAS = [RESUMO, DESTRUTIVOS, REPAROS, JANELAS, SOFTS]


# ----------------------------------------------------------------------
# Renderização
# ----------------------------------------------------------------------
def _altura_por_texto(pares_texto_largura) -> float:
    """Aproxima a altura da linha: linhas = len(texto)/largura_coluna;
    altura = linhas × 13,5 + 6 (a maior célula da linha manda)."""
    linhas_max = 1
    for texto, largura in pares_texto_largura:
        if texto is None:
            continue
        t = str(texto)
        if not t:
            continue
        linhas_max = max(linhas_max, math.ceil(len(t) / max(largura, 1.0)))
    return linhas_max * 13.5 + 6.0


def _construir_aba(wb: Workbook, spec: dict) -> None:
    ws = wb.create_sheet(spec["nome"])
    larguras = spec["larguras"]
    n_tab = len(larguras)                 # colunas da tabela
    n_tit = spec["n_cols_titulo"]         # colunas do título mesclado

    for i, largura in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(i)].width = largura

    # Título (linha 1) e subtítulo (linha 2), mesclados
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_tit)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_tit)
    for col in range(1, n_tit + 1):
        c1 = ws.cell(row=1, column=col)
        c1.font = FONTE_TITULO
        c1.fill = FILL_TITULO
        c1.alignment = Alignment(horizontal="left", vertical="center")
        c2 = ws.cell(row=2, column=col)
        c2.font = FONTE_SUBTITULO
        c2.fill = FILL_SUBTITULO
        c2.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.cell(row=1, column=1).value = spec["titulo"]
    ws.cell(row=2, column=1).value = spec["subtitulo"]
    ws.row_dimensions[1].height = ALTURA_TITULO
    ws.row_dimensions[2].height = ALTURA_SUBTITULO

    linha_atual = 3
    idx_zebra = 0  # reinicia a cada cabeçalho; linhas pares recebem fundo claro

    for item in spec["conteudo"]:
        tipo = item[0]

        if tipo == "vazio":
            linha_atual += 1
            continue

        if tipo == "secao":
            celula = ws.cell(row=linha_atual, column=1, value=item[1])
            celula.font = FONTE_SECAO
            linha_atual += 1
            continue

        if tipo == "cabecalho":
            for col, valor in enumerate(item[1], start=1):
                c = ws.cell(row=linha_atual, column=col, value=valor)
                c.font = FONTE_CABECALHO
                c.fill = FILL_CABECALHO
                c.alignment = Alignment(
                    horizontal="center", vertical="center", wrap_text=True
                )
            ws.row_dimensions[linha_atual].height = ALTURA_CABECALHO
            idx_zebra = 0
            linha_atual += 1
            continue

        if tipo == "linha":
            valores = item[1]
            usar_zebra = idx_zebra % 2 == 1
            for col in range(1, n_tab + 1):
                valor = valores[col - 1] if col <= len(valores) else None
                c = ws.cell(row=linha_atual, column=col, value=valor)
                c.font = FONTE_DADOS
                c.alignment = Alignment(
                    horizontal=spec["alinh_colunas"][col - 1],
                    vertical="top",
                    wrap_text=True,
                )
                if usar_zebra:
                    c.fill = FILL_ZEBRA
            ws.row_dimensions[linha_atual].height = _altura_por_texto(
                (valores[i], larguras[i]) for i in range(min(len(valores), n_tab))
            )
            idx_zebra += 1
            linha_atual += 1
            continue

        if tipo in ("nota", "nota_cinza"):
            texto = item[1]
            fonte = FONTE_NOTA if tipo == "nota" else FONTE_NOTA_CINZA
            ws.merge_cells(
                start_row=linha_atual, start_column=1,
                end_row=linha_atual, end_column=n_tab,
            )
            for col in range(1, n_tab + 1):
                c = ws.cell(row=linha_atual, column=col)
                c.font = fonte
                c.alignment = Alignment(
                    horizontal="left", vertical="top", wrap_text=True
                )
                if tipo == "nota":
                    c.fill = FILL_NOTA
            ws.cell(row=linha_atual, column=1).value = texto
            ws.row_dimensions[linha_atual].height = _altura_por_texto(
                [(texto, sum(larguras))]
            )
            linha_atual += 1
            continue

        raise ValueError(f"Tipo de item desconhecido no conteúdo da aba: {tipo!r}")

    if spec.get("freeze"):
        ws.freeze_panes = spec["freeze"]


def gerar_catalogo(saida: Path) -> None:
    """Gera o catálogo completo (5 abas) em ``saida``."""
    wb = Workbook()
    wb.remove(wb.active)  # descarta a aba vazia padrão
    for spec in ABAS:
        _construir_aba(wb, spec)
    saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(saida)


def main() -> None:
    raiz = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(
        description="Regenera docs/guias/catalogo_alns.xlsx a partir dos dados "
        "embutidos neste script (fonte da verdade do catálogo do ALNS)."
    )
    parser.add_argument(
        "--saida",
        type=Path,
        default=raiz / "docs" / "guias" / "catalogo_alns.xlsx",
        help="Caminho do .xlsx de saída (default: docs/guias/catalogo_alns.xlsx).",
    )
    args = parser.parse_args()
    gerar_catalogo(args.saida)
    print(f"Catálogo gerado em: {args.saida}")


if __name__ == "__main__":
    main()
