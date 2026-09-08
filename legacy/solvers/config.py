"""
timetable.solver.config
=======================

Parâmetros de configuração dos algoritmos de melhoria (Tabu Search e ALNS).

Edite os valores aqui para ajustar o comportamento sem precisar mexer no cli.py.
"""

# ----------------------------------------------------------------------
# Tabu Search
# ----------------------------------------------------------------------
PARAMETROS_TABU = {
    # Número de iterações do Tabu Search
    "iters": 200,
    # Candidatos avaliados por iteração (vizinhança amostrada)
    "amostras_por_iter": 1000,
    # Tamanho da lista tabu (tenure)
    "tenure": 12,
    # Probabilidade de aplicar relocate em vez de swap a cada iteração
    "p_relocate": 0.6,
    # Ativa prints de depuração durante a busca
    "debug": False,
    # Intervalo de iterações entre prints de progresso (quando debug=True)
    "debug_intervalo": 10,
    # Aplica verificações extras de domínio nas restrições hard
    "checar_regras_de_dominio": True,
    # Usa a variante híbrida com Ruin & Recreate (ver EXECUTAR_TABU_HIBRIDO no cli.py)
    "usar_ruin_recriate": True,
    # Critério de parada antecipada: máximo de iterações sem melhoria
    "max_iters_sem_melhoria": 12,
    # Configuração do operador Ruin & Recreate usado na variante híbrida
    "ruin_recriate_config": {
        # Fração de aulas destruídas por aplicação
        "fracao_ruina": 0.18,
        # Mínimo de aulas destruídas por aplicação
        "minimo_ruina": 3,
        # Máximo de tentativas por aula no recriate (None = sem limite)
        "max_tentativas_por_aula": None,
        # Prioriza aulas não alocadas na fase de recriate
        "priorizar_nao_alocadas": True,
        # Ativa prints de depuração dentro do ruin & recreate
        "debug": False,
        # Aplica verificações extras de domínio no recriate
        "checar_regras_de_dominio": True,
    },
}

# ----------------------------------------------------------------------
# Explosão: reparo por deslocamento em cascata.
# Nome canônico do projeto: EXPLOSÃO (decisão de 2026-08-13). Na literatura o
# mecanismo é conhecido como *ejection chain* (Glover 1996; Rego 1998); o termo
# em inglês é mantido apenas no abstract e nas keywords em inglês do artigo.
# ----------------------------------------------------------------------
# Ativado automaticamente no construtivo quando uma aula não pode ser
# alocada por nenhum candidato viável.
#
# max_profundidade:
#   None   → ilimitado (a cadeia roda até esgotar opções ou ter sucesso).
#   int    → limite fixo de passos (ex.: 20).
#   "auto" → limite dinâmico = int(total_aulas × fator_limite).
#
# fator_limite:
#   Usado apenas quando max_profundidade == "auto".
#   Exemplo: total_aulas=60, fator_limite=0.5 → limite=30.
# ----------------------------------------------------------------------
PARAMETROS_EXPLOSAO = {
    "ativada": True,
    "max_profundidade": None,  # None = ilimitado
    "fator_limite": 0.5,  # referência para o modo "auto"
}

# ----------------------------------------------------------------------
# ALNS: implementação modular "alns_kiefer" (ARQUIVADA / desplugada)
# ----------------------------------------------------------------------
# A implementação paralela ``alns_kiefer`` e a análise de sensibilidade que a
# usava foram MOVIDAS para ``legacy/analise_sensibilidade/`` em ~01/07/2026
# (era uma versão distinta do ALNS de produção; ver o README de lá e
# ``docs/analises.md (seção análise de sensibilidade)``). O código de produção é o
# ``timetable.solver.alns.alns_search`` (16 destrutivos + 11 reparos), com
# parâmetros no dict ``PARAMETROS_ALNS`` abaixo.
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Seleção de destrutivos ativos no ALNS "proposto" (alns_search)
# ----------------------------------------------------------------------
# Permite LIGAR/DESLIGAR operadores de destruição para os experimentos
# comparativos. Vale apenas para o ALNS "proposto"; o ALNS-SBPO usa
# seu próprio conjunto de destrutivos.
#
#   None  → usa TODOS os 16 operadores ativos (comportamento padrão).
#   lista → usa SOMENTE os nomes listados, ex.:
#       DESTROY_OPS_ATIVOS = ["random_destroy", "worst_destroy", "worst_curso_destroy"]
#
# Nomes válidos (timetable/solver/alns_destroy_ops.py → DESTROY_OPS_DISPONIVEIS):
#   random_destroy, worst_destroy, worst_curso_destroy, related_destroy,
#   random_penalty_destroy, random_period_destroy, room_day_destroy,
#   isolation_capacity_destroy, spread_stability_destroy, curriculum_destroy,
#   teacher_destroy, unassigned_focused_destroy, worst_turno_destroy,
#   janelas_professor_destroy, sobrecarga_professor_destroy, optativas_turno_destroy
DESTROY_OPS_ATIVOS = None

# ----------------------------------------------------------------------
# Seleção de reparos ativos no ALNS "proposto" (alns_search)
# ----------------------------------------------------------------------
# Simétrico ao DESTROY_OPS_ATIVOS acima. Exposto aqui em 2026-09-04: o
# parâmetro já existia na assinatura do ``alns_search`` (usado pelo harness de
# sensibilidade, que o passa direto), mas NÃO estava no ``PARAMETROS_ALNS``, e
# por isso a campanha do irace nunca conseguia reduzir o portfólio de reparos.
#
#   None  → usa TODOS os 11 reparos (comportamento padrão).
#   lista → usa SOMENTE os nomes listados.
#
# Nomes válidos (timetable/solver/alns.py → REPAIR_OPERATOR_STATES):
#   greedy_repair, best_insertion_repair, regret_repair, greedy_noise_repair,
#   regret_noise_repair, 2stage_best_repair, 2stage_best_noise_repair,
#   sobrecarga_professor_repair, compactacao_curriculo_repair,
#   janelas_professor_repair, optativas_turno_repair
#
# ══════════════════════════════════════════════════════════════════════
# POR QUE ISTO IMPORTA MAIS DO QUE PARECE (2026-09-04)
#
# A seleção reativa recalcula as probabilidades a cada B iterações e estima
# M_i a partir das amostras do segmento. Com P = max(|D|, |R|) operadores, um
# segmento dá B/P amostras por operador. Para o mecanismo ADAPTAR, e não só
# churnar, valem duas condições ao mesmo tempo:
#
#       B = m . P        e        I >= S . B = S . m . P
#
# com m amostras por operador (m >= 5, para M_i não sair de uma ou duas
# observações) e S recálculos (S >= 5, para a distribuição ter onde evoluir).
# m e S são escolhas de julgamento, da mesma ordem da nota do parameters.txt.
#
# Hoje P = max(16, 11) = 16, o que exige I >= 400 iterações, ou 146 h de
# campanha. Com P = 8 a exigência cai para I >= 200, que é o orçamento já em
# uso. Cortar SÓ a destruição não resolve: com 16 -> 8 destrutivos e 11
# reparos, P continua 11 pelos reparos e a exigência fica em 275.
#
# Por isso as duas listas precisam ser cortadas juntas, e por isso esta
# variável precisou existir.
# ══════════════════════════════════════════════════════════════════════
#
# PENDENTE: preencher as duas listas com os sobreviventes da triagem de
# sensibilidade (decisão D8). Enquanto forem None, o portfólio é o completo e
# a seleção reativa NÃO opera no orçamento da campanha.
REPAIR_OPS_ATIVOS = None

# ----------------------------------------------------------------------
# Modo de seleção dos operadores (destruição e reparo) no ALNS "proposto"
# ----------------------------------------------------------------------
#   "selecao_reativa" → SELEÇÃO REATIVA DE OPERADORES: probabilidades
#                     recalculadas a cada B iterações a partir da FO média de
#                     cada operador no segmento (qi=(1/Mi)^δ, Pi=qi/Σqj); ver
#                     timetable/solver/selecao/selecao_reativa.py.
#                     **PADRÃO: é o mecanismo da versão-base da dissertação.**
#   "roleta_pesos"  → roleta proporcional ao peso adaptativo (Ropke & Pisinger, 2006).
#   "uniforme"      → todos os operadores com a MESMA probabilidade de escolha.
# Nos três modos os pesos continuam sendo atualizados; muda só o critério de
# ESCOLHA, permitindo comparar os esquemas com a mesma mecânica.
#
# ── Decisão de 2026-08-12 (a): padrão ────────────────────────────────────
# O padrão era "roleta_pesos". O pseudocódigo aprovado com a orientação
# (Artigo_Dissertacao/pseudocodigos/) monta o laço do ALNS inteiro em
# torno da SELEÇÃO REATIVA, tratando-a como *o* mecanismo do algoritmo: não
# como um modo opcional. Padrão alinhado ao pseudocódigo.
#
# "roleta_pesos" e "uniforme" permanecem disponíveis como tratamentos
# experimentais para o comparativo entre esquemas de seleção.
#
# ── Decisão de 2026-08-12 (b): nomenclatura (ponto P1) ───────────────────
# O termo "grasp_reativo" foi ELIMINADO dos identificadores do projeto. O
# método usado e defendido na dissertação é a **seleção reativa de
# operadores**; o GRASP com α reativo (Prais & Ribeiro, 2000; Souza, 2024) é
# a *fonte de inspiração* do mecanismo, não o método em si, e continua
# citado como tal na prosa e nas referências.
#
# Renomes aplicados:
#   valor da flag ...  "grasp_reativo"        → "selecao_reativa"
#   módulo .......... selecao/grasp_reativo.py → selecao/selecao_reativa.py
#   classe .......... SelecaoGraspReativa      → SelecaoReativa
#   parâmetros ...... grasp_reativo_b/_delta   → selecao_reativa_b/_delta
#   switches irace .. --grasp-reativo-*        → --selecao-reativa-*
SELECAO_OPERADOR = "selecao_reativa"

# ----------------------------------------------------------------------
# ALNS (Adaptive Large Neighborhood Search): versão própria do projeto
# ----------------------------------------------------------------------
PARAMETROS_ALNS = {
    # Subconjunto de destrutivos ativos (None = todos). Editar em DESTROY_OPS_ATIVOS acima.
    "destroy_ops_ativos": DESTROY_OPS_ATIVOS,
    "repair_ops_ativos": REPAIR_OPS_ATIVOS,
    # Modo de seleção de operadores. Editar em SELECAO_OPERADOR acima.
    "selecao_operador": SELECAO_OPERADOR,
    # Parâmetros da seleção reativa (usados quando SELECAO_OPERADOR="selecao_reativa",
    # que é o padrão): B = nº de iterações entre recálculos das probabilidades
    # (Eqs. 1/2 do pseudocódigo); delta = expoente de intensificação.
    "selecao_reativa_b": 100,
    "selecao_reativa_delta": 2.0,
    # Número máximo de iterações do ALNS (limite superior; pode encerrar
    # antes via `max_iters_sem_melhoria` ou `tempo_max_s`).
    "iters": 1500,
    # ── Tamanho da destruição ────────────────────────────────────────────
    # Fração das aulas ALOCADAS removidas por iteração. Com o esquema padrão
    # (destroy_limit_decrescente=False):
    #     k = max(minimo_destroy, round(|s| × fracao_destroy))
    # O arredondamento é para o inteiro mais próximo, não faz sentido
    # remover "1,6 aulas"; com |s|=9 e fração 0,18 remove-se 2.
    "fracao_destroy": 0.18,
    # Mínimo de aulas destruídas por iteração
    "minimo_destroy": 3,
    # ── Critério de aceitação (Simulated Annealing) ──────────────────────
    # Temperatura inicial:
    #   "fixo" → usa literalmente `temperatura_inicial` abaixo.
    #   "auto" → calcula T₀ = -X · f(s₀) / ln(0.5) com X=fracao_piora_inicial,
    #            garantindo que uma piora de X% sobre a FO inicial seja
    #            aceita com prob ≈ 0.5 (Kirkpatrick generalizado).
    "temperatura_inicial_modo": "auto",
    "temperatura_inicial": 5.0,
    "fracao_piora_inicial": 0.05,
    # Taxa de resfriamento geométrico por iteração (γ do pseudocódigo)
    "taxa_resfriamento": 0.97,
    # Temperatura mínima (piso do resfriamento)
    "temperatura_minima": 0.05,
    # ── Razão de declínio ρ = T_final/T₀ (decisão D9, 2026-09-02) ────────
    # Quando DIFERENTE de None, `taxa_resfriamento` e `temperatura_minima`
    # acima deixam de ser lidos: os dois são DERIVADOS por
    # timetable/solver/alns.py a partir de ρ e do orçamento em iterações I,
    #
    #     T_min = ρ · T₀            β = ρ^(1/I)
    #
    # de modo que o declínio termine exatamente no fim do orçamento. É o
    # parâmetro do cronograma entregue ao irace na campanha da dissertação
    # (`--razao-declinio`), no lugar dos dois anteriores. Motivo, com os
    # números medidos: tuning/irace/scenarios/alns_proposto/parameters.txt,
    # seção "Critério de aceitação".
    #
    # PADRÃO None, DE PROPÓSITO. A derivação pressupõe que a rodada termina
    # pelo ORÇAMENTO EM ITERAÇÕES, o que vale na campanha do irace
    # (`--iters` com `max_iters_sem_melhoria` desativado e `tempo_max_s`
    # apenas como teto). Em uso de produção o corte pode vir de `tempo_max_s`
    # antes de `iters`, e nesse caso β seria derivado de um horizonte nominal
    # que a rodada não cumpre: o declínio ficaria truncado. Enquanto o
    # orçamento de produção for tempo, o esquema absoluto acima é o correto
    # aqui. Ver o item de coerência de horizonte em docs/PENDENCIAS.md.
    "razao_declinio": None,
    # ── Esquema de resfriamento (decisão de 2026-08-12) ──────────────────
    # "geometrico" → T ← max(T_min, γ·T).  VERSÃO-BASE DA DISSERTAÇÃO:
    #                idêntico ao pseudocódigo aprovado com a orientação
    #                (Artigo_Dissertacao/pseudocodigos/).
    # "adaptativo" → ρ_i = (T_end/T_i)^(1/μ_i), μ_i = ν·(1 − t/t_end)
    #                (Kiefer 2017, Sec. 3.1.2; Lewis & Thompson 2015).
    #                Faz T chegar a T_min exatamente no fim do orçamento,
    #                dispensando calibrar γ à mão. RESERVADO para a etapa
    #                de melhorias, o código está pronto e testado em
    #                timetable/solver/alns.py::_cooling_rate_iteracao.
    #
    # Histórico: até 2026-08-12 o código usava "adaptativo" de fato (γ só
    # entrava como fallback quando tempo_max_s E iters eram None, o que
    # nunca ocorre em produção). Como os professores pediram a versão
    # simples primeiro e as melhorias depois, o padrão passou a ser
    # "geometrico". Nada foi removido.
    "resfriamento_modo": "geometrico",
    # ── Penalidade por aulas não alocadas no score de aceitação ──────────
    # f(s') = FO_soft + penalidade_nao_alocada × nº_aulas_fora
    #
    # É a penalidade EFETIVA da versão-base (`penalidade_adaptativa=False`).
    # O valor precisa DOMINAR a FO soft para garantir ordenação lexicográfica
    # de fato: qualquer grade completa vence qualquer grade incompleta. Nas
    # instâncias do projeto a FO soft fica na casa de 10¹-10³, então 1000 por
    # aula fora cumpre esse papel, e foi verificado empiricamente
    # (ALG_20232: melhor solução volta a ter 0 aulas não alocadas).
    "penalidade_nao_alocada": 1000.0,
    # ── Atualização adaptativa dos pesos (Ropke & Pisinger 2006) ─────────
    # Fator de reação α na média ponderada.
    "reaction_factor": 0.20,
    # Tamanho do segmento (iterações). >0 ativa o esquema R&P clássico
    # (acumular dentro do segmento; atualizar no fim). 0 → EMA por iteração.
    "tamanho_segmento": 100,
    # ── Pontuação dos operadores (σ₁, σ₂, σ₃, σ₄) ────────────────────────
    "reward_best": 8.0,  # melhorou o best global
    "reward_improve": 4.0,  # melhorou a solução corrente
    "reward_accept": 1.5,  # aceito pelo SA sem melhoria
    "reward_reject": 0.5,  # rejeitado
    # Peso mínimo garantido para cada operador.
    # 0.0 = fiel ao artigo de Kiefer (sem piso). Operadores que nunca
    # produzem score convergem assintoticamente para zero conforme
    # w^(k) = (1-r)^k · w^(0), sendo "esquecidos" suavemente pela roleta.
    # >0 mantém diversidade mínima às custas de desviar do artigo.
    "peso_minimo": 0.0,
    # ── Critério híbrido de parada (qualquer um ativa o break) ───────────
    # Iterações consecutivas sem melhorar o best global; None desativa.
    "max_iters_sem_melhoria": 500,
    # Orçamento de tempo por chamada do ALNS (segundos); None desativa.
    #
    # TETO ELEVADO DE 300 PARA 3600 EM 2026-09-04, por coerência interna.
    # O default acima declara iters = 1500, e 300 s NUNCA davam 1500 iterações:
    # medido em 04/09, a configuração default gasta 1,62 s por iteração na
    # ALG_20232 e 1,39 s na VIX_20232, então 300 s paravam a busca em torno da
    # iteração 185, e as 1500 declaradas eram um número que nunca acontecia.
    # 1500 x 2,15 s (média medida sobre as 3 configurações e as 2 instâncias de
    # treino) = 3225 s, arredondado para 3600.
    #
    # ISTO É TETO DE SEGURANÇA, NÃO ORÇAMENTO, e este valor NUNCA é o operativo:
    # o pipeline de produção o sobrepõe pelo config/experimento.toml e a campanha
    # de sintonia o sobrepõe por TT_IRACE_TEMPO_MAX_S nos wrappers. Ele só vale
    # para quem chama o solver sem informar nada, ou seja scripts de diagnóstico.
    # A contrapartida de elevá-lo é que uma configuração patológica chamada sem
    # orçamento explícito agora pode rodar até 1 h antes de ser cortada.
    "tempo_max_s": 3600,
    # ── Operador worst_destroy ───────────────────────────────────────────
    # Tamanho da amostra para avaliar impacto sem custar O(N).
    "worst_sample_size": 12,
    # ── Debug / runtime ──────────────────────────────────────────────────
    "debug": False,
    "debug_intervalo": 10,
    "checar_regras_de_dominio": True,
    # =================================================================
    # Features adaptativas inspiradas em Kiefer et al. (2017)
    # =================================================================
    # Todas opt-in. Para replicar o comportamento "estilo Kiefer", basta
    # ativar as cinco. Defaults adaptados ao porte do projeto.
    #
    # (1) Destroy limit decrescente: Sec. 3.1.3 do artigo.
    #     n_max parte de destroy_pct_inicial * total_aulas e decai até
    #     ~n0_max/destroy_delta no fim da busca; k é sorteado em
    #     [minimo_destroy, n_max(i)].
    #
    #     MELHORIA FUTURA: DESATIVADA por padrão desde 2026-08-12.
    #     O pseudocódigo aprovado define k como fração de |s| arredondada,
    #     sem esquema decrescente, e NÃO menciona esta feature (diferente do
    #     reheat, que ele omite declaradamente). Enquanto ligada, ela
    #     SUBSTITUI `fracao_destroy` no cálculo de k: os dois parâmetros são
    #     mutuamente exclusivos na prática.
    #     Ver docs/divergencias_codigo_vs_pseudocodigo.md, item 3.
    "destroy_limit_decrescente": False,
    "destroy_pct_inicial": 0.30,  # 30% das aulas, regra ITC-2007 pequena
    "destroy_delta": 3,
    # (2) Penalidade adaptativa para inviabilidade, Sec. 3.1.5.
    #     Substitui `penalidade_nao_alocada` constante; ajusta p a cada
    #     iteração aceita:  aceita inviável → p·α ;  aceita viável → p/α.
    #
    #     MELHORIA FUTURA: DESATIVADA por padrão desde 2026-08-12.
    #     O pseudocódigo aprovado trata f = "softs + penalidade não alocada"
    #     como função FIXA. Mas a razão principal para desligar é empírica:
    #     no orçamento deste projeto a feature **não funciona e produz
    #     soluções finais incompletas**.
    #
    #     Medido em ALG_20232 (fo_gulosa_cpp, seed 42):
    #       - p_inicial = f₀/n_aulas ≈ 17,4, cerca de 1% da FO soft (~1600),
    #         ou seja, deixar uma aula fora quase sempre compensa;
    #       - com α = 1,001, ir de 17,4 até p_max = 550 exigiria ~3.456
    #         aceites inviáveis CONSECUTIVOS. Observado: após 40 iterações,
    #         p foi de 17,39 para 17,59. É uma penalidade constante baixa
    #         disfarçada de adaptativa (α é calibrado para as ~60.000
    #         iterações do artigo; aqui rodamos dezenas a centenas);
    #       - consequência: o ALNS RECEBIA grade completa do construtivo
    #         (0 não alocadas) e devolvia "melhor solução" com 3 aulas fora
    #         (FO 1405). Com penalidade constante 1000: FO 1475 e 0 fora.
    #         A FO menor era ilusória: grade incompleta não é comparável.
    #
    #     Para reativar como melhoria, p_inicial e α precisam ser
    #     recalibrados ao porte do projeto (α ≈ 1,05-1,10 daria movimento
    #     em centenas de iterações). Ver docs/divergencias_codigo_vs_pseudocodigo.md.
    "penalidade_adaptativa": False,
    "penalidade_alpha": 1.001,
    "penalidade_p_max": None,  # None = estimar pelos pesos_soft
    # (3) Normalização dos pesos pelo tempo médio dos operadores
    #     (Sec. 3.1.1, Pisinger & Ropke 2007). Aplica-se só ao repair.
    # O artigo (parágrafo "We decided to pick the 2-stage best operator")
    # usa 2-stage best como referência t_ref. Mantemos fiel.
    "normalizar_pesos_por_tempo": True,
    "operador_referencia_tempo": "2stage_best_repair",
    # (4) Reheats, Sec. 3.1.4. Após N iters sem melhora, T é reaquecida
    #     E o destroy limit é restaurado ao valor inicial.
    #
    #     MELHORIA FUTURA: DESATIVADO por padrão desde 2026-08-12.
    #     O pseudocódigo aprovado OMITE o reheat de propósito e declara isso
    #     nas notas ("melhoria futura"). A versão-base da dissertação não o
    #     inclui.
    #
    #     Nota: mesmo quando `reheat_ativo=True`, o reheat NUNCA disparava na
    #     configuração padrão, `reheat_iters=1500` exige 1500 iterações sem
    #     melhoria, mas `max_iters_sem_melhoria=500` aborta a busca antes; e
    #     `iters=1500` faria o gatilho cair, no melhor caso, na última
    #     iteração. Medido em toy_UFES: 830 iterações executadas, 0 reheats.
    #     Ou seja, código e pseudocódigo concordavam POR ACIDENTE; agora
    #     concordam por decisão.
    #
    #     Para reativar como melhoria: `reheat_iters` precisa ser MENOR que
    #     `max_iters_sem_melhoria` (ex.: 150-300 contra 500), senão a busca
    #     para antes de o gatilho ser atingido.
    "reheat_ativo": False,
    "reheat_iters": 1_500,
    "reheat_psi": 0.04,
    # (5) Esquema de scores Kiefer (σ1=30, σ2=15, σ3=18). Quando False,
    #     usa reward_best/improve/accept/reject acima.
    "usar_scores_kiefer": True,
    "sigma1": 30.0,
    "sigma2": 15.0,
    "sigma3": 18.0,
    # (6) Parametros dos novos operadores de reparo (Kiefer Alg. 4 e 5)
    #     k = 5 (5-regret), ruido mu = 0.04 (no custo) e nu = 6 (na prioridade).
    #     Nota (2026-07-15): "repair_eta" foi removido junto com os operadores
    #     2stage_mean*/2stage_mean_noise*, sem penalidade soft de capacidade
    #     nesta formulacao, o mean nao tem contraparte teorica (ver CHANGELOG).
    "repair_k_regret": 5,
    "repair_noise_insercao": 0.04,
    "repair_p_max_noise": None,
    "repair_noise_prioridade": 6,
    # ── (7) Hiperparametros dos operadores de destruicao ─────────────────
    # EXPOSTOS AQUI EM 2026-09-06. Os dois existiam apenas na assinatura de
    # `alns_search`, com o mesmo valor que aparece abaixo. Ficavam invisiveis:
    # nao eram configuraveis pelo `experimento.toml` e nao apareciam em
    # nenhuma tabela de parametros gerada a partir deste dicionario.
    #
    # `destroy_kappa` e o kappa de Kiefer (Algoritmo 3, Secao 3.2.3): a roleta
    # interna dos operadores sorteia `idx = floor(n * U(0,1)^kappa)`. Com
    # kappa = 1 a escolha e uniforme; kappa = 5 concentra fortemente nas piores
    # candidatas. E usado por pelo menos quatro destrutivos.
    #
    # POR QUE ISTO IMPORTA. Uma intensificacao de kappa = 5 e forte, e e
    # plausivel que pese mais no desempenho do que `repair_noise_prioridade`,
    # que ESTA no espaco de busca do irace. Enquanto o parametro era invisivel,
    # essa hipotese nao podia nem ser formulada a partir da configuracao.
    #
    # FIXADOS, NAO SINTONIZADOS. Entram com o valor que a assinatura ja usava,
    # entao o comportamento nao muda. Se entram no espaco de busca e decisao
    # para DEPOIS da triagem de sensibilidade: acrescentar parametro ao espaco
    # antes de saber quais operadores se pagam e gastar orcamento de campanha.
    "destroy_kappa": 5.0,
    "destroy_beta": 1.0,
}

# ----------------------------------------------------------------------
# ALNS: réplica fiel do artigo SBPO 2024 (Inácio et al.)
# ----------------------------------------------------------------------
# Variante implementada em ``timetable.solver.alns_sbpo.alns_sbpo_search``.
# É uma segunda metaheurística ALNS, independente do PARAMETROS_ALNS acima,
# usada para comparação metodológica. Mantém a estrutura do Algoritmo 1 do
# artigo: SA com restart de temperatura, scores σ1/σ2/σ3, atualização de
# pesos por segmento φ, parada por tempo (ω_MAX), 4 destroy + 3 repair.
#
# Valores do artigo (Tabela 2, calibrados para o roteamento florestal):
#   T_i=300, T_f=0.0015, β=0.985, η=500, σ1=50, σ2=10, σ3=7, φ=50, λ=40%.
# Aqui mantemos os parâmetros do SA/scores fiéis ao artigo e ADAPTAMOS ao
# timetabling apenas o que o porte exige (documentado em cada campo):
#   - λ (fracao_destroy): o artigo usa 0.40; no timetabling cada avaliação da
#     FO é cara, então usamos 0.20 como default operacional. Para replicar o
#     artigo, mude para 0.40.
#   - tempo_max_s (ω_MAX): orçamento por chamada do ALNS; ajustar ao porte da
#     instância (no artigo era proporcional ao nº de talhões).
# ----------------------------------------------------------------------
PARAMETROS_ALNS_SBPO = {
    # ── Simulated Annealing (artigo, Tabela 2) ───────────────────────────
    "temperatura_inicial": 300.0,  # T_i
    "temperatura_final": 0.0015,  # T_f
    "taxa_resfriamento": 0.985,  # beta
    "iters_por_ciclo": 500,  # eta, iterações por nível de temperatura
    # ── Pontuação adaptativa (artigo) ────────────────────────────────────
    "sigma1": 50.0,  # melhorou o best global
    "sigma2": 10.0,  # melhorou a corrente (mas não o best)
    "sigma3": 7.0,  # piorou mas foi aceita pelo SA
    "tamanho_segmento": 50,  # phi, periodicidade da atualização de pesos
    "reaction_factor": 0.10,  # r da média ponderada dos pesos
    "peso_minimo": 0.0,  # 0.0 = fiel ao artigo (sem piso)
    # ── Destruição / Reconstrução ────────────────────────────────────────
    # λ: artigo usa 0.40; 0.20 é o default operacional p/ timetabling (ver nota).
    "fracao_destroy": 0.20,
    "minimo_destroy": 2,
    "worst_sample_size": 20,  # amostra do "remoção do pior" (desempenho)
    "k_regret": 2,  # k da inserção do arrependimento
    # ── Aceitação / penalidade ───────────────────────────────────────────
    # Penalidade por aula não alocada no score de aceitação (mesma do ALNS
    # atual, para comparação justa). O artigo penaliza inviabilidade na FO.
    "penalidade_nao_alocada": 1000.0,
    # ── Critério de parada (1ª modificação do artigo: por TEMPO) ─────────
    "tempo_max_s": 60.0,  # ω_MAX (segundos), ajustar ao porte
    "iters": None,  # teto opcional de iterações (None = só tempo)
    "max_iters_sem_melhoria": None,  # parada por estagnação (None = desativado)
    # ── Runtime ──────────────────────────────────────────────────────────
    "checar_regras_de_dominio": True,
    "debug": False,
    "debug_intervalo": 50,
}
