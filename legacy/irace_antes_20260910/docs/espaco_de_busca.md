# Espaço de busca e parâmetros fixos do ALNS proposto

> Levantamento de 2026-09-04, conferido **contra o código**, não contra documentação
> anterior. Fonte de cada linha indicada por arquivo e linha.
>
> **Por que este arquivo existe.** O `parameters.txt` do cenário descreve os parâmetros que o
> irace sintoniza, e descreve bem. O que não existia era o quadro completo: dos 51 parâmetros
> que o solver aceita via `PARAMETROS_ALNS`, **9 são sintonizados**, 2 são derivados, 3 são
> orçamento e **37 estão fixos**, dos quais 26 não têm efeito nenhum na versão-base. Sem esse
> quadro, a tabela de parâmetros da dissertação sai errada, e foi por falta dele que
> apareceram três descrições paralelas do espaço de busca fora do controle de versão (duas
> planilhas e três PDFs, todos vencidos).
>
> **Conferência automática.** Os números deste arquivo são verificados contra o código por
> `scripts/verificar_consistencia_docs.py`, que roda como teste em
> `tests/test_consistencia_docs.py`. Ao mudar o espaço de busca, rode-o: ele aponta qual
> documento ficou para trás. A ficha em `.xlsx` sai de `scripts/gerar_planilha_parametros.py`.
>
> Referências de código: `timetable/solver/config.py` (dicionário `PARAMETROS_ALNS`),
> `timetable/solver/alns.py` (assinatura de `alns_search` e a busca),
> `tuning/irace/scenarios/alns_proposto/parameters.txt` (espaço declarado),
> `tuning/irace/target-runner` e `target-runner.bat` (o que é fixado por fora).

---

## 0. Vocabulário, para os três casos não se confundirem

Três coisas diferentes deixam um parâmetro sem variar, e chamá-las pelo mesmo nome já causou
defeito silencioso neste projeto. A partir de 2026-09-04:

| Termo | O que é | Quem consegue mudar |
|---|---|---|
| **Default** | O valor em `PARAMETROS_ALNS` (`timetable/solver/config.py`) | Qualquer camada acima: o `experimento.toml`, o wrapper, o irace |
| **Fixado pelo wrapper** | Valor passado na linha de comando pelo `target-runner`, **depois** do `"$@"` / `%*` | Ninguém, sem editar os dois wrappers |
| **Derivado** | Calculado dentro do `alns.py` a partir de outros parâmetros | Ninguém: não é configuração. É o caso de `taxa_resfriamento` e `temperatura_minima`, que saem de `razao_declinio` e do orçamento $I$ |

O termo genérico é **sobreposição**; a do wrapper é uma **sobreposição final**, porque nada
depois dela pode alterá-la. No texto da dissertação, a formulação é "parâmetros fixados fora do
espaço de busca".

**Por que a distinção importa.** Um **default** o irace sobrepõe sem problema. Um **fixado pelo
wrapper** ele não sobrepõe, mas continua sorteando o valor e registrando nos logs como se
sobrepusesse: as elites saem com números que nunca foram executados. Foi o que aconteceu no
piloto de 25/08, em que as cinco elites trouxeram `selecao_reativa_b` entre 45 e 381 sem um
único recálculo ter ocorrido.

---

## 1. O que o irace sintoniza: 9 parâmetros

| Parâmetro | Tipo | Domínio | `default.txt` | O que governa |
|---|---|---|---|---|
| `minimo_destroy` | inteiro | (1, 10) | 3 | Piso do tamanho da destruição, em aulas |
| `fracao_destroy` | real | (0,05; 0,40) | 0,18 | Fração das aulas alocadas removida por iteração |
| `fracao_piora_inicial` | real | (0,01; 0,30) | 0,05 | O $X$ de $T_0 = -X f(s_0)/\ln(0{,}5)$, no modo `auto` |
| `razao_declinio` | real, log | (0,0001; 0,1) | 0,0476 | $\rho = T_{final}/T_0$, decisão D9 |
| `penalidade_nao_alocada` | real, log | (100; 10000) | 1000,0 | Penalidade por aula não alocada na FO da busca |
| `repair_k_regret` | inteiro | (2, 8) | 5 | $k$ do reparo por arrependimento |
| `repair_noise_insercao` | real | (0,0; 0,20) | 0,04 | Amplitude do ruído na inserção |
| `repair_noise_prioridade` | inteiro | (1, 12) | 6 | Ruído na ordem de prioridade de reinserção |
| `selecao_reativa_delta` | real, log | (0,5; 12,0) | 2,0 | Expoente $\delta$ de $q_i = (1/M_i)^{\delta}$: o quanto a seleção reativa concentra nos bons operadores |

**Restrição declarada** (`[forbidden]`): `(minimo_destroy > 8) & (fracao_destroy < 0.10)`.
Sem ela o irace pode propor piso alto com fração baixa, combinação em que a fração não tem
efeito porque o piso sempre vence.

**Nenhum parâmetro condicional.** As 9 declarações são exercitadas em **todas** as
avaliações. Os dois condicionais que existiam (o ramo da temperatura inicial) saíram do espaço
em 2026-09-01. `digits = 6` no bloco `[global]`.

O tamanho do espaço saiu de 34 parâmetros na versão inicial para 18 (12/08), 13 (25/08), 9
(01/09), 8 (02/09, D9) e 9 outra vez (04/09, com a entrada de `selecao_reativa_delta`). O histórico com o motivo de cada corte está na seção 5b do
`tuning/irace/README.md`.

---

## 2. Derivados em tempo de execução: 2 parâmetros

| Parâmetro | Valor em `config.py` | O que vale de fato na sintonia |
|---|---|---|
| `taxa_resfriamento` | 0,97 | $\beta = \rho^{1/I}$, derivado de `razao_declinio` e do orçamento $I$ |
| `temperatura_minima` | 0,05 | $T_{min} = \rho \cdot T_0$ |

Os valores do `config.py` são **ignorados** sempre que `razao_declinio` vem informado, o que
na campanha é sempre (`alns.py`, bloco do cronograma). Decisão D9.

**Assimetria a não esquecer:** em produção, pelo CLI, `razao_declinio` é `None` por padrão e o
cronograma volta a ser o absoluto (0,97 e 0,05). Quem aplicar a configuração sintonizada com
orçamento de **tempo** herda um $\beta$ calculado para um horizonte em iterações que talvez
não se cumpra. É a contrapartida declarada da D9 e tem item próprio no `PENDENCIAS.md`.

---

## 3. Orçamento: 3 parâmetros, fixados por fora

**Regra de dono, adotada em 2026-09-04:** cada orçamento tem exatamente um dono, e os outros
arquivos não podem contradizê-lo. Igualar os três seria errado, porque sintonizar em orçamento
curto e avaliar em orçamento longo é a decisão D1.

| Parâmetro | `config.py` (último recurso) | `experimento.toml` (avaliação final) | Wrappers (sintonia) |
|---|---|---|---|
| `iters` | 1500 | **740** | **200** |
| `tempo_max_s` | 3600 | 1500 (teto de 25 min) | 2400 (teto) |
| `max_iters_sem_melhoria` | 500 | 741, desativado | `iters + 1`, desativado |

O teto do `config.py` subiu de 300 para 3600 s em 04/09 por coerência: com 300 s as 1500
iterações declaradas nunca aconteciam, a busca parava perto da iteração 185. O 740 do
`experimento.toml` são os 20 min da D1 divididos por 1,62 s por iteração, medido na `ALG_20232`
com a configuração default, e é **provisório** até a configuração sintonizada existir.

O JSON de run grava o bloco `orcamento_alns` com o valor efetivo e o `PYTHONHASHSEED`, para que
não se dependa de adivinhar qual dos três valeu.

A parada por estagnação **precisa** sair do caminho: se disparasse, uma avaliação rodaria
menos iterações que as outras e a igualdade de orçamento, que é todo o motivo desta unidade,
se perderia.

---

## 4. Fixos e ativos: governam a versão-base

| Parâmetro | Valor | Quem fixa | Observação |
|---|---|---|---|
| `selecao_operador` | `"selecao_reativa"` | `--selecao-operador` nos wrappers | O irace sintoniza os parâmetros do método, não escolhe o método |
| `selecao_reativa_b` | 100 | `--selecao-reativa-b` nos wrappers | **Ver a seção 7: neste orçamento o mecanismo não adapta** |
| ~~`selecao_reativa_delta`~~ | 2,0 | **sintonizado desde 2026-09-04**, ver §1 | A fixação foi removida dos dois wrappers |
| `destroy_ops_ativos` | `None` | `config.py` | Todos os 16 destrutivos |
| `repair_ops_ativos` | `None` | `config.py` | Todos os 11 reparos. Entrou no `PARAMETROS_ALNS` em 2026-09-04; antes existia só na assinatura de `alns_search`, e por isso a campanha nunca conseguia reduzir o portfólio de reparos |
| `temperatura_inicial_modo` | `"auto"` | `--temperatura-inicial-modo` | $T_0$ derivado da FO inicial |
| `resfriamento_modo` | `"geometrico"` | `config.py` | |
| `checar_regras_de_dominio` | `True` | `config.py` | Custa tempo por iteração; nunca foi medido quanto |
| `worst_sample_size` | 12 | `config.py` | Amostra dos operadores `worst_*`; parâmetro de método, não sintonizado |
| `destroy_kappa` | 5,0 | `config.py` | **Exposto em 2026-09-06**; antes só na assinatura. O $\kappa$ de Kiefer (Alg. 3, Seção 3.2.3): a roleta interna sorteia `idx = floor(n * U(0,1)^kappa)`. $\kappa = 1$ é uniforme; 5,0 concentra forte nas piores candidatas. Usado por pelo menos quatro destrutivos |
| `destroy_beta` | 1,0 | `config.py` | **Exposto em 2026-09-06**. Peso do termo de *relatedness* (Seção 3.2.1) no `related_destroy` |

---

## 5. Fixos desligados: features declaradas fora da versão-base

Os dois primeiros são **fixados em 0 pelos wrappers**, não só pelo default do `config.py`, o
que é mais forte: mesmo que voltassem ao `parameters.txt`, o wrapper sobreporia.

| Parâmetro | Valor | Situação |
|---|---|---|
| `destroy_limit_decrescente` | `False` | Fixado em 0 pelos wrappers |
| `penalidade_adaptativa` | `False` | Fixado em 0 pelos wrappers |
| `destroy_pct_inicial`, `destroy_delta` | 0,30 e 3 | Inertes: só operam com o limite decrescente ligado |
| `penalidade_alpha`, `penalidade_p_max` | 1,001 e `None` | Inertes: só operam com a penalidade adaptativa ligada |
| `reheat_ativo` | `False` | Default do `config.py` |
| `reheat_iters`, `reheat_psi` | 1500 e 0,04 | Inertes: só operam com reheat ligado |

Motivo declarado em 2026-08-25: são as features adaptativas de Kiefer et al. (2017) ausentes
do pseudocódigo de referência. Mantê-las no espaço permitia ao irace devolver uma configuração
que **não corresponde ao algoritmo descrito nos pseudocódigos A1 e A2**. Reativar qualquer uma
exige reativá-la também no pseudocódigo e no texto.

---

## 6. Inertes porque o esquema de pesos de Ropke e Pisinger está desligado: 13 parâmetros

`pesos_rp_ativos = sel_reativa_d is None` (`alns.py:1894`). Com `selecao_reativa` no comando,
`sel_reativa_d` não é `None`, então `pesos_rp_ativos` é **falso** e a atualização dos pesos
nunca acontece (`if not pesos_rp_ativos: pass`, `alns.py:2294`).

`reaction_factor`, `tamanho_segmento`, `peso_minimo`, `usar_scores_kiefer`, `sigma1`,
`sigma2`, `sigma3`, `reward_best`, `reward_improve`, `reward_accept`, `reward_reject`,
`normalizar_pesos_por_tempo`, `operador_referencia_tempo`.

Dois detalhes que valem registro:

- A **recompensa continua sendo calculada** a cada iteração e depois descartada. Não altera a
  busca, mas é trabalho inútil e uma fonte de confusão ao ler o código.
- `normalizar_pesos_por_tempo` está em `True` no `config.py` e por isso aparece como "ainda
  ligada" no `divergencias_codigo_vs_pseudocodigo.md`. **Na versão-base ela não opera**, porque
  depende de `pesos_rp_ativos` (`alns.py:1964`). Isso importa mais do que parece: se ela
  operasse, a trajetória da busca dependeria de tempo de parede e portanto da carga da máquina,
  e nenhuma medição sob paralelismo seria confiável. Não é o caso.

Outros 4 inertes por motivos próprios: `temperatura_inicial` (5,0, inerte porque o modo é
`auto`), `repair_p_max_noise` (`None`, estimado dos pesos das softs por `estimar_p_max`),
`debug` (`False`, forçado pelo `target_runner`) e `debug_intervalo`.

---

## 7. O ponto mais importante deste levantamento

**No orçamento em que a sintonia acontece, a seleção reativa opera como seleção uniforme.**

O recálculo das probabilidades roda em `if iteracao % selecao_reativa_b == 0`
(`alns.py:2144`), com `selecao_reativa_b = 100`. E o `escolher()` da classe
(`selecao/selecao_reativa.py:118`) começa com **warm-up**: enquanto houver operador nunca
escolhido, ele é sorteado da fila de pendentes, sem consultar probabilidade nenhuma. O
portfólio tem 16 destrutivos e 11 reparos.

| Orçamento | Iterações de warm-up (destroy) | Recálculos úteis | Regime efetivo |
|---|---|---|---|
| 100 iterações | 16 | **1**, na última iteração | Uniforme de ponta a ponta |
| 200 iterações (atual) | 16 | **2** | Uniforme na 1ª metade; distribuição adaptada, estimada de ~6 amostras por operador, na 2ª |
| 1500 iterações (default de produção) | 16 | 15 | O regime que o mecanismo pressupõe |

Isso já está escrito no `parameters.txt` (seção da seleção reativa, com a tabela de amostras
por operador em função de B) e a conclusão de lá é literal: *"no orçamento avaliado, a seleção
reativa opera com a distribuição inicial uniforme 1/n do início ao fim"*. O levantamento de
hoje confirma no código e acrescenta o warm-up, que a nota não mencionava.

**Três consequências, que precisam entrar na leitura de qualquer resultado:**

1. **O mecanismo que é a contribuição central da dissertação está inerte no regime
   sintonizado.** O que a campanha sintoniza é um ALNS com seleção praticamente uniforme.
2. **A escolha do orçamento (decisão D14) tem um critério que não é o SNR.** Passar de 100
   para 200 iterações não se justifica pelo sinal do racing, mas dobra o número de recálculos,
   de 1 para 2. Se o argumento for "o orçamento tem de permitir que o mecanismo opere", ele
   pede orçamento **maior**, não menor, e aí o problema deixa de ser estatístico e passa a ser
   de velocidade do solver.
3. **`selecao_reativa_b` e `selecao_reativa_delta` estão fixados nos dois wrappers**, depois
   do `%*` que repassa os parâmetros do irace. Reativá-los como parâmetros sintonizados exige
   remover as linhas dos **dois** wrappers; só reescrever o `parameters.txt` não basta, e o
   sintoma seria silencioso.

---

## 7b. O que fazer para a seleção reativa operar

**A condição.** Para o mecanismo adaptar de fato, duas coisas têm de valer ao mesmo tempo:
$S$ recálculos ao longo da busca, e $m$ amostras por operador em cada segmento. Como
destruição e reparo compartilham o mesmo $B$, quem manda é o maior dos dois portfólios,
$P = \max(|D|, |R|)$:

$$B = m \cdot P \qquad\text{e}\qquad I \ge S \cdot B = S \cdot m \cdot P$$

$m \ge 5$ para a média $M_i$ não sair de uma ou duas observações, e $S \ge 5$ para a
distribuição ter onde evoluir. **As duas são escolhas de julgamento, não medições**, e são da
mesma ordem da nota do `parameters.txt`, que estimou "~500 iterações para cinco recálculos com
estimativa sadia".

Há um agravante que a nota não menciona: no `atualizar()`, operador **não usado** no segmento
recebe `mi = media_global`, isto é, é puxado de volta para o neutro. Com $B/P < 1$, a maioria
dos operadores fica sem amostra em cada segmento e tem a probabilidade reneutralizada a cada
recálculo. Com portfólio grande e $B$ pequeno o mecanismo não é só ruidoso: ele **churna**.

**A tabela, com $m = 5$ e $S = 5$**, e a parede da campanha calculada sobre os 316 s por
avaliação medidos a $I = 100$ e a concorrência de 5,77x medida em 04/09
(parede $\approx 0{,}365 \cdot I$ horas para 2400 avaliações):

| $P = \max(\|D\|,\|R\|)$ | $B$ | $I$ mínimo | Parede da campanha nesse $I$ |
|---|---|---|---|
| **16 (hoje)** | 80 | **400** | **146 h, seis dias** |
| 11 | 55 | 275 | 100 h |
| 8 | 40 | 200 | 73 h (o orçamento atual) |
| 6 | 30 | 150 | 55 h |
| 4 | 20 | 100 | 37 h |

**A leitura.** O que impede a seleção reativa de operar não é o orçamento, é o **tamanho do
portfólio**. Com 27 operadores, fazer o mecanismo funcionar custa seis dias de máquina. Cortar
o portfólio para 6 a 8 operadores por distribuição traz a exigência para dentro do orçamento
que já está em uso.

Isso reposiciona a triagem de sensibilidade (item `[ALTA]`, decisão D8): ela não é só
parcimônia nem só limpeza de portfólio, **é o que torna a contribuição central operacional**.
E cortar o portfólio ajuda duas vezes, porque também reduz a diluição da seleção entre
operadores, que é o outro motivo pelo qual o racing vê pouco sinal.

**Ordem das ações, então:**

1. Corrigir a unidade de orçamento da triagem, que hoje só aceita tempo e não iterações (item
   próprio no `PENDENCIAS.md`). Sem isso a triagem pune o operador caro por um motivo que não
   existe no regime da campanha.
2. Rodar a triagem e cortar. **Cortar as duas distribuições**: baixar só a de destruição de 16
   para 8 deixa $P = 11$ pelos reparos, e a exigência cai para 275 iterações, não 200.
3. Recalcular $B = m \cdot P$ com o portfólio enxuto, e só então fixar $I$ (decisão D14).
4. Reativar `selecao_reativa_b` e `selecao_reativa_delta` no espaço de busca, se sobrar
   orçamento, **removendo os pinos dos dois wrappers**, não só reescrevendo o `parameters.txt`.

**Alternativa que não exige cortar nada: mudar o estimador.** O `atualizar()` zera o histórico
a cada segmento, então cada recálculo usa apenas as observações daquele segmento. Se em vez
disso ele acumulasse entre segmentos com esquecimento (média móvel exponencial), $B$ pequeno
deixaria de significar estimativa pobre, porque a informação se soma. **Os acumuladores já
existem**: `_soma_fo_total` e `_contagem_total` (`selecao_reativa.py:104`), hoje usados só para
relatório em `snapshot_estatisticas`. A mudança é pequena em código.

O preço não é técnico, é conceitual: memória exponencial é exatamente o esquema de Ropke e
Pisinger, e o projeto separa deliberadamente os dois mecanismos (ver o item de redação no
`PENDENCIAS.md`, "Separar os dois esquemas de adaptação"). Adotar EMA transforma a seleção
reativa num híbrido, que passa a precisar de justificativa própria e enfraquece a distinção
que a dissertação faz entre estilo GRASP reativo (reinício por bloco, Prais e Ribeiro) e
estilo R&P (memória indefinida). É uma decisão de mérito, não de conveniência.

**E a opção de não fazer nada, que é legítima.** Sintonizar no regime uniforme, declarar isso
no texto, e deixar a validação de transferência responder. Vale notar que **na avaliação final
o mecanismo opera**: a 20 min por rodada, com o custo medido de cerca de 1,6 s por iteração na
`ALG_20232`, cabem em torno de 740 iterações, ou 7 recálculos com $B = 100$. Ou seja a
configuração seria sintonizada com seleção uniforme e aplicada com seleção adaptativa. Esse
descasamento de regime é uma ameaça à validade que precisa estar declarada, e é precisamente o
que o teste pareado `default` contra sintonizado a 20 min mede.

---

## 8. Parâmetros do método que não estão expostos em lugar nenhum

Existem na assinatura de `alns_search` e **não** estão em `PARAMETROS_ALNS`, portanto não são
sintonizáveis, não são configuráveis pelo TOML e não apareceriam numa tabela de parâmetros
gerada a partir do dicionário:

| Parâmetro | Default | O que faz |
|---|---|---|
| `operator_metrics` | `None` | Gancho de instrumentação |
| `progresso` | `None` | Callback de andamento, sem consumo de RNG |

**Eram três até 2026-09-06.** `destroy_kappa` e `destroy_beta` foram levados para o
`PARAMETROS_ALNS` como fixos e ativos (seção 4), e restaram os ganchos de instrumentação (`progresso` foi incluído em 08/09). O
motivo de expô-los: $\kappa = 5$ é intensificação forte, e é plausível que pese mais no
desempenho do que `repair_noise_prioridade`, que **está** no espaço de busca. Enquanto o
parâmetro era invisível ao dicionário, essa hipótese não podia nem ser formulada a partir da
configuração. Se entram no espaço de busca é decisão para depois da triagem de sensibilidade.

---

## 9. Fixo fora do `PARAMETROS_ALNS`

| O quê | Valor | Onde |
|---|---|---|
| Inicial | melhor construção salva, revalidada | `experiments/artefatos.py`, `target_runner.py` |
| Variante de janelas | `periodos_vagos` | `VARIANTE_JANELAS`, `target_runner.py` |
| Explosão (construtivo) | ativada, profundidade ilimitada, `fator_limite = 0,5` | `PARAMETROS_EXPLOSAO`, `config.py` |
| Portfólio de operadores | 16 destrutivos, 11 reparos | `alns_destroy_ops.py`, `REPAIR_OPERATOR_STATES`. **Não** é parâmetro do irace: cortar operador não reduz o espaço de busca |
| `rng` | geradores separados para a construção salva e para o ALNS | `target_runner.py` |
| `PYTHONHASHSEED` | **0**, fixado desde 04/09 | `export` nos dois wrappers (`target-runner:65`, `target-runner.bat:93`) e nos dois launchers (`run_irace.sh:44`, `run_irace.ps1:90`), gravado no manifesto (`run_irace.ps1:255`, `run_irace.sh:124`) e no JSON de run (`runner.py:1032`). Medido em 04/09: responde por 64% da variância residual. Resta a causa raiz, a dependência de ordem de iteração de `set`/`dict` |

**Parâmetros do irace** (`scenario.txt`): `maxExperiments = 2400`, `mu = 20`,
`firstTest = 10`, `eachTest = 1`, `testType = "friedman"`, `confidence = 0,95`,
`elitist = 1`, `testNbElites = 3`, `testIterationElites = 1`, `targetRunnerRetries = 2`,
`parallel = 6`, `seed = 42`, `debugLevel = 1`. Treino: `train.txt`, 12 linhas, 2 instâncias
repetidas 6 vezes, com a ressalva de que o irace **estende** a sequência além das linhas
declaradas.

---

## 10. Contagem final

| Categoria | Quantos | Efeito na busca |
|---|---|---|
| Sintonizados pelo irace | **9** | Sim |
| Derivados dos sintonizados | 2 | Sim (o valor do `config.py` é ignorado) |
| Orçamento, fixado por fora | 3 | Sim |
| Fixos e ativos | 11 | Sim, com a ressalva da seção 7 |
| Fixos desligados, mais os inertes que dependem deles | 9 | Não |
| Inertes pelo esquema de pesos desligado | 13 | Não |
| Inertes por motivo próprio | 4 | Não |
| **Total em `PARAMETROS_ALNS`** | **51** | |
| Só na assinatura, invisíveis ao `config.py` | 2 | Não (`operator_metrics` e `progresso`, instrumentação) |

**Dos 51 parâmetros do dicionário, 26 não têm efeito nenhum na versão-base.** Eles não
atrapalham a busca, mas atrapalham a leitura: qualquer tabela de parâmetros gerada a partir do
`PARAMETROS_ALNS` sem esta classificação descreve um algoritmo que não é o que roda.

## Atualização de 08/09/2026

`avaliacao_incremental=True` é um parâmetro fixo ativo de implementação.
O modo `False` mantém o avaliador completo para comparações de equivalência.
`progresso` é um callback opcional, sem consumo de RNG.
As descrições e medições anteriores são históricas quando citam a construção
dentro do target-runner; o fluxo atual carrega a melhor construção salva.
