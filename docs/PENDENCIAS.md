# Pendências do projeto: Problema de Tabela-Horário

> Lista **única e rastreável** do que ainda **não** foi feito, no desenvolvimento do
> algoritmo (ALNS + seleção reativa de operadores) e na dissertação.
>
> **Este arquivo contém apenas trabalho em aberto.** Item concluído sai daqui; o registro
> histórico, com o porquê de cada decisão, fica no `CHANGELOG.md`, que é o arquivo de
> memória do projeto. As decisões, abertas e fechadas, ficam em
> [`decisoes.md`](decisoes.md).
>
> **Fonte única de backlog desde 2026-09-03.** Até essa data havia quatro listas de trabalho
> em aberto no repositório, somando 59 caixas, com números que se contradiziam: esta, o
> checklist de fases do `roteiro_dissertacao.md`, os próximos passos de julho do `alns.md` e a
> ordem de execução do `decisoes_abertas.md`. As três últimas foram aposentadas e apontam para
> cá. Item de backlog novo entra **aqui**, não no documento onde o assunto aparece.
>
> **Prioridade:** `[ALTA]` `[MÉDIA]` `[BAIXA]`. **Origem** = de onde o item veio, para
> rastreabilidade.

## 0. Escopo da versão-base (contexto, não é pendência)

> Quadro completo dos parâmetros, com o que é sintonizado, o que é derivado, o que é
> orçamento, o que é fixo e o que está inerte: [`espaco_de_busca.md`](espaco_de_busca.md),
> levantado em 2026-09-04 contra o código.

Fixado para evitar que as pendências abaixo sejam lidas fora de contexto:

- **Método único:** a versão-base roda **só** com `SELECAO_OPERADOR = "selecao_reativa"`.
  `roleta_pesos` e `uniforme` permanecem no código, mas **não são executados nem
  sintonizados**.
- **irace:** campanha de um único modo; `selecao_operador` está fora do espaço de busca.
- **Espaço de busca:** **9 parâmetros** (era 13 até 31/08, 8 até 03/09; `selecao_reativa_delta`
  entrou em 04/09, com domínio log-uniforme em (0,5; 12,0), e a fixação dele foi removida dos
  dois wrappers). As features que a versão-base
  declara desligadas não são grau de liberdade do tuning: limite de destruição decrescente e
  penalidade adaptativa são fixados em 0 pelo `target-runner`; em 2026-09-01 saíram
  `selecao_reativa_b`, `selecao_reativa_delta`, `temperatura_inicial_modo` e
  `temperatura_inicial`; em 2026-09-02 (D9) saíram `taxa_resfriamento` e
  `temperatura_minima`, substituídos por `razao_declinio`, do qual os dois são derivados
  pelo orçamento. Nenhum parâmetro condicional: as 9 declarações são exercitadas em todas as
  avaliações.
- **Orçamento:** contado em **iterações** desde 2026-09-01. Desde 2026-09-03 são **200 por
  avaliação** (`TT_IRACE_ITERS`), com teto de segurança de **2400 s**. `maxExperiments = 2400`
  (300 experimentos por parâmetro, **acima** dos 200 da regra de bolso pela primeira vez),
  `mu = 20` e `firstTest = 10`. Parede calculada sobre custo medido: **~73 h**, sendo 69,1 h de
  racing e 4,3 h de teste, ou seja três dias de máquina. Avaliação final a até 20 min por rodada.
- **Instâncias:** o experimento roda sobre **4 instâncias reais**, duas de treino
  (`ALG_20232`, `VIX_20232`, ambas 2023/2) e duas de teste (`ALG_20241`, `VIX_20241`,
  2024/1). A separação é **temporal**. A `toy_UFES` não conta: serve só ao smoke test.
  Fora do experimento: **`CC_20262`** (sem salas nem laboratórios informados; 0 de 76
  aulas alocadas) e **`ALG_20261`** (inviável; 1e12 em 3 sementes de 20 min).

## 0.1 Ordem de execução e dependências

Absorvida em 2026-09-03 do `decisoes_abertas.md`, que foi aposentado, e corrigida: a versão
de lá dimensionava a campanha em 16,3 h com `maxExperiments = 3600` e `parallel = 4`, valores
vencidos por um fator de 4,5 na parede. Aqui fica só a ordem e a dependência; o detalhe de
cada item está nas seções abaixo.

**Blocos 1 e 2 concluídos.** Pipeline destravado, suíte verde, R 4.6.1 e irace 4.4.3
instalados, cenário na série 4.x, `--check` passando, encanamento R → `target-runner.bat` →
Python → JSON exercitado em 932 experimentos na campanha de 01/09, retomada de campanha
validada de ponta a ponta em 03/09, e os nove commits de 03/09 feitos (`cd430f0` a
`a1a6f6d`).

**Bloco 3: validar a hipótese do orçamento, antes de gastar as 73 h.**

1. **`PYTHONHASHSEED=0`: fixação CONCLUÍDA em 2026-09-04**, nos dois wrappers
   (`target-runner`, `target-runner.bat`) e nos dois launchers (`run_irace.ps1`,
   `run_irace.sh`), com o valor registrado no `manifesto.txt`, no harness de sensibilidade e no
   bloco `orcamento_alns` do JSON de run. **A previsão de ganho de 1,6x a 2x no SNR foi
   refutada pela medição do mesmo dia**: o $\sigma_{res}$ variou de −20% a +38% nas seis
   células, sem redução sistemática. O que a fixação entrega é reprodutibilidade, não menos
   ruído. Restam a causa raiz (ordenar antes de iterar sobre `set`/`dict`) e a decisão sobre a
   Tabela 3. Detalhe e números na seção 1.
2. **Refazer a medição de SNR, com amostra aleatória de configurações.** As duas varreduras
   completas **não resolveram** o efeito do horizonte, e os intervalos de bootstrap seguem
   todos sobrepostos: 300 avaliações em 03/09 com hash aleatório, 180 em 04/09 já com
   `PYTHONHASHSEED=0`. O gargalo medido é o número de **configurações**, não de sementes: com
   as 3 configurações fixas do `medir_snr.py` o $\sigma_{config}$ tem 2 graus de liberdade e
   salta entre execuções. Aumentar sementes não fecha os intervalos, e por isso o item da
   amostra aleatória na seção 1 subiu para `[ALTA]`. **A campanha não parte antes da decisão
   D14, e a D14 não se decide sem esta medição.**
3. Vazão `parallel = 6` contra `parallel = 4`: **resolvido em 04/09**, 5,77x medido com 6
   processos. Não bloqueia mais nada.
4. **Resolver o conflito de `parallel` entre o `scenario.txt` e os launchers.** Sem isso a
   campanha roda com 4 processos mesmo com o cenário pedindo 6.
5. Solução inicial inviável na fase de teste: rodar as 10 sementes de `ALG_20241` com o
   `default` e conferir `hard_ok`, ~15 min. Pode encerrar a questão sem alterar a função de
   custo.

**Bloco 4: enxugar o portfólio.**

6. Triagem de sensibilidade, 0,7 h de parede, **só nas instâncias de treino**.

**Bloco 5: campanha.**

7. Campanha do irace com os parâmetros do §0, com o horizonte que a D14 fixar. ~73 h a 200
   iterações, ~37 h a 100, ~18 h a 50. Depende de 1, 2, 4 e 6.
8. Conferir o `avisos_orcamento.log` ao fim. Qualquer linha invalida a comparabilidade entre
   avaliações.
9. `aplicar_config.py` → `config/experimento_tuned_alns_proposto.toml`, que **não é
   versionado** (`.gitignore:79`) e deve ser regenerado após cada campanha.

**Bloco 6: resultado.**

10. Validação de transferência, `default` contra sintonizado. Depende de 7.
11. Medição definitiva de sensibilidade sobre a configuração sintonizada, 11,7 h de parede.
    Depende de 7.
12. Tabela final por instância (média, desvio, melhor, pior, gap). Teste agregado declarado
    como trabalho futuro, decisão D7.

## 1. Avaliação experimental

- [ ] **[ALTA] Fixar `PYTHONHASHSEED=0` no pipeline, por reprodutibilidade.** A não
  determinação é real e está provada: mesma célula (`frio_destroymin`, semente 42,
  `VIX_20232`, 25 iterações), FO best **13,0** com `PYTHONHASHSEED=0` nas duas repetições,
  **16,0** com 1 e **14,0** com 2, com FO inicial idêntica nos quatro casos. O construtivo é
  determinístico; o ALNS não é, porque a trajetória depende da ordem de iteração de
  `set`/`dict`.

  **Retratação de 2026-09-04:** eu havia previsto que fixar a variável reduziria
  $\sigma_{residuo}$ em 1,6x a 2x. **A medição refutou.** O $\sigma_{res}$ variou +38%, +8%,
  −20%, +26%, −20% e −10% nas seis células, sem redução sistemática. Reprodutibilidade não é
  redução de ruído: numa execução há uma observação por célula, e fixar o hash faz o desvio em
  relação ao modelo aditivo ser sempre o mesmo, não menor. Reduzir o resíduo exigiria
  **replicar dentro da célula**, não tornar uma trajetória repetível. Detalhes na entrada do
  `CHANGELOG.md` de 2026-09-04.

  **O que continua sendo obrigatório, e por quê.** Sem a variável fixada, semente, commit,
  parâmetros e ambiente **não bastam** para regenerar um resultado, ao contrário do que o
  protocolo do projeto declara, e a Tabela 3 do artigo (10 sementes, refeita em 03/09) não é
  reproduzível. Ações: (a) **CONCLUÍDA em 2026-09-04**: a variável é fixada em
  `target-runner`, `target-runner.bat`, `run_irace.ps1` e `run_irace.sh`, sempre na forma "só
  define se ainda não estiver definida", e o `manifesto.txt` passou a registrá-la, assim como o
  harness de sensibilidade e o bloco `orcamento_alns` do JSON de run; (b) corrigir a causa
  raiz, ordenando antes de iterar sobre `set`/`dict` na busca, para o determinismo não depender
  de variável de ambiente; (c) decidir se a Tabela 3 é refeita com a variável fixada ou se a
  limitação é declarada no texto.
  *Origem: medição de 2026-09-04; previsão de ganho estatístico refutada no mesmo dia.*
- [ ] **[ALTA] Amostra aleatória de configurações no `medir_snr.py`. Sem isso a D14 não se
  decide com este instrumento.** Promovido de `[MÉDIA]` em 2026-09-04, com evidência. Duas
  varreduras completas (300 avaliações em 03/09 com hash aleatório, 180 em 04/09 com
  `PYTHONHASHSEED=0`) e o efeito do horizonte **continua não resolvível**: todos os intervalos
  de bootstrap se sobrepõem.

  | Instância | 50 | 100 | 200 |
  |---|---|---|---|
  | `ALG_20232` | 0,39 [0,18; 0,99] | 0,83 [0,62; 1,58] | 0,46 [0,25; 0,99] |
  | `VIX_20232` | 1,16 [0,75; 2,31] | 0,91 [0,62; 1,59] | 0,89 [0,64; 1,69] |

  **O gargalo é o número de configurações, não de sementes.** O $\sigma_{config}$ tem
  **2 graus de liberdade** (3 configurações), e por isso salta entre execuções: 66,29 para
  48,21 a 50 iterações e 45,46 para 82,99 a 100, com as mesmas sementes. Dobrar sementes só
  melhora o $\sigma_{residuo}$, que já tem 18 graus de liberdade. As 3 configurações estão
  **fixas no código** (`CONFIGS`, linha 83) e são os dois cantos extremos mais o default, o que
  além de imprecisar também **superestima o sinal** e torna o nível incomparável ao 0,16 da
  campanha real.

  O amostrador já existe e está testado em `tuning/irace/bin/medir_custo_avaliacao.py`, que
  sorteia do `parameters.txt` respeitando log-uniforme e o bloco `[forbidden]`: é reaproveitá-lo
  atrás de um `--configs N`. Com 10 a 12 configurações o $\sigma_{config}$ passa a ter 9 a 11
  graus de liberdade, e o nível fica comparável ao da campanha.
  *Origem: duas varreduras de SNR, 03 e 04/09, com bootstrap.*
- [ ] **[MÉDIA] Corrigir o veredicto de tendência do `medir_snr.py`.** A saída "O SNR CRESCE
  COM O HORIZONTE?" compara **apenas o primeiro e o último** ponto (`vals[-1] > vals[0]`, na
  função `resumir`) e descarta os do meio. Na varredura de 5 pontos ela imprimiu "CRESCE, fator
  1,11" para a `ALG_20232`, cuja sequência é 0,60, 0,74, 0,49, 0,50, 0,67: não há tendência
  nenhuma. Trocar por regressão do SNR contra $\log(\text{iters})$ com intervalo, ou
  simplesmente imprimir a curva e o intervalo de bootstrap e **não** emitir veredicto.
  *Origem: leitura da saída em 2026-09-04.*
- [ ] **[ALTA] Declarar no texto que a seleção reativa está inerte no orçamento sintonizado, e
  decidir o que fazer com isso.** Confirmado no código em 2026-09-04, com o mecanismo que a
  nota do `parameters.txt` não mencionava: o `escolher()` da seleção reativa
  (`timetable/solver/selecao/selecao_reativa.py:118`) começa com **warm-up**, sorteando da fila
  de operadores nunca escolhidos sem consultar probabilidade alguma, e o portfólio tem 16
  destrutivos e 11 reparos; o recálculo das probabilidades roda em
  `if iteracao % selecao_reativa_b == 0` (`alns.py:2144`) com `B = 100`.

  | Orçamento | Warm-up (destroy) | Recálculos | Regime efetivo |
  |---|---|---|---|
  | 100 iterações | 16 | 1, na última iteração | **uniforme de ponta a ponta** |
  | 200 iterações (atual) | 16 | 2 | uniforme na 1ª metade |
  | 1500 (default de produção) | 16 | 15 | o regime que o mecanismo pressupõe |

  **O mecanismo que é a contribuição central da dissertação não opera no regime em que a
  campanha sintoniza.** Três consequências: (a) a campanha sintoniza um ALNS de seleção
  praticamente uniforme, e isso tem de estar declarado; (b) a decisão **D14** ganha um critério
  que não é o SNR, porque dobrar o orçamento dobra o número de recálculos, e se o critério for
  "o orçamento tem de permitir que o mecanismo opere", ele pede orçamento **maior**, o que
  transfere o problema para a velocidade do solver; (c) `selecao_reativa_b` e
  `selecao_reativa_delta` estão fixados nos **dois** wrappers, depois do `%*` que repassa os
  parâmetros do irace, então reativá-los como sintonizáveis exige editar os dois wrappers, e
  não só o `parameters.txt`: pelo `parameters.txt` sozinho a sobreposição seria silenciosa.
  *Origem: levantamento do espaço de busca em 2026-09-04, `docs/espaco_de_busca.md`.*
- [ ] **[MÉDIA] Expor `destroy_kappa` e `destroy_beta`, hoje invisíveis.** Os dois existem na
  assinatura de `alns_search` (`alns.py:1597` e `1598`) e **não** estão em `PARAMETROS_ALNS`,
  portanto não são sintonizáveis, não são configuráveis pelo TOML e não apareceriam numa tabela
  de parâmetros gerada a partir do dicionário. `destroy_kappa = 5,0` é o $\kappa$ de Kiefer
  (Algoritmo 3, Seção 3.2.3), que governa a roleta interna dos operadores
  (`idx = floor(n \cdot U(0,1)^{\kappa})`, $\kappa = 1$ é uniforme) e é usado por pelo menos
  quatro destrutivos; `destroy_beta = 1,0` pesa o termo de relatedness (Seção 3.2.1) no
  `related_destroy`. Uma intensificação de $\kappa = 5$ é forte, e é plausível que pese mais no
  desempenho do que `repair_noise_prioridade`, que **está** no espaço de busca. Ações: levar os
  dois para o `PARAMETROS_ALNS` (fixados, com o valor declarado), e decidir depois da triagem
  de sensibilidade se entram no espaço de busca. Também expor `repair_ops_ativos`, hoje
  assimétrico em relação a `destroy_ops_ativos`, que está no `config.py`.
  *Origem: levantamento do espaço de busca em 2026-09-04.*
- [ ] **[ALTA] Decidir o que fazer com a saturação da `VIX_20232`.** **Medida em 2026-09-04.**
  Com o `default`, a FO best chega a 11 e para:

  | `iters` | 25 | 50 | 100 | 200 | 400 |
  |---|---|---|---|---|---|
  | Sementes no mínimo (11) | 2/10 | 7/10 | 9/10 | **10/10** | **10/10** |
  | $\sigma_{config}$ | 1,91 | 1,50 | 1,37 | 0,81 | 0,40 |

  A partir de 200 iterações **todas as sementes** batem no mesmo valor e o sinal da instância
  desaba. Como o treino tem duas instâncias, **metade dos blocos do racing deixa de
  discriminar** nesse regime, e isso é explicação alternativa e mais simples para o SNR baixo
  do que qualquer teoria sobre o horizonte. Não se sabe se 11 é o ótimo: a instância não tem
  limite inferior nem melhor valor conhecido calculado, e sem isso não se pode afirmar
  saturação **no ótimo**, só saturação no que este ALNS alcança. Ações: (a) calcular um limite
  inferior para a `VIX_20232`, ainda que fraco; (b) se 11 for o ótimo ou muito perto, a
  instância é fácil demais para sintonizar e o treino fica efetivamente com uma instância, o
  que precisa ser declarado; (c) considerar horizonte curto na sintonia, onde ela ainda
  discrimina.
  *Origem: varredura de horizontes de 03/09, analisada em 2026-09-04.*
- [ ] **[MÉDIA] Amostra aleatória de configurações no `medir_snr.py`, para o nível do SNR ser
  comparável ao da campanha.** As 3 configurações estão **fixas no código** (`CONFIGS`, linha
  83) e são os dois cantos extremos mais o default. Não há flag para amostrar o espaço. Isso
  torna o nível medido inutilizável para comparar com a curva do piloto sintético, que é o que
  diria se o racing consegue eliminar. O amostrador já existe e está testado em
  `tuning/irace/bin/medir_custo_avaliacao.py`, que sorteia do `parameters.txt` respeitando
  log-uniforme e o bloco `[forbidden]`: é reaproveitá-lo atrás de um `--configs N`.
  *Origem: viés declarado pelo próprio script, cobrado em 2026-09-03.*
- [ ] **[ALTA] Rodar a campanha do irace.** O item central, que não estava listado: até
  2026-09-03 ele existia apenas dentro da ordem de execução do `decisoes_abertas.md`.
  Parâmetros vigentes, todos no §0: 200 iterações por avaliação com teto de 2400 s,
  `maxExperiments = 2400`, `mu = 20`, `firstTest = 10`, `parallel = 6`, `seed = 42`.

      .\tuning\irace\bin\run_irace.ps1 alns_proposto

  Parede calculada sobre 316 s por avaliação medidos: **~73 h**, sendo 69,1 h de racing e
  4,3 h de teste. Se interromper, retomar com `-Recuperar auto`, validado em 03/09; o sinal de
  que a retomada funcionou é `W time = 00:00:00` nas linhas reexecutadas mais
  `Recovery completed.`. **Não disparar antes dos itens de SNR e de vazão**, pela razão
  registrada na ordem de execução: 73 h é o custo de descobrir depois que o desenho estava
  errado. Ao fim, registrar semente, versão do código (hash do commit), parâmetros e ambiente
  junto com o resultado.
  *Origem: consolidação do backlog em 2026-09-03.*
- [ ] **[ALTA] Conferir o `avisos_orcamento.log` assim que a campanha terminar.** O teto
  subiu de 600 para 2400 s em 2026-09-03, junto com o orçamento de 100 para 200 iterações, e
  passou de 1,9x para 3,9x a média medida por avaliação. Se o arquivo no execDir tiver
  **qualquer linha**, as avaliações receberam orçamento desigual e os resultados não são
  comparáveis entre si: nesse caso o teto ainda está baixo e a campanha precisa ser refeita.
  Na de 01/09 foram 31 linhas, 2,6% das avaliações, com mediana de 55 de 100 iterações.
  *Origem: `20260901_114053/avisos_orcamento.log`; teto elevado em 2026-09-03.*
- [ ] **[ALTA] Medir a vazão real com `parallel = 4` contra `parallel = 6`, e redimensionar a
  parede.** **CORREÇÃO DE 2026-09-03, e o erro foi meu.** O item que estava aqui afirmava que
  o modelo de custo do `scenario.txt` (190 a 200 s por avaliação) "não se reproduz", com base
  em 306 s no `--check` de 01/09, 90 s no de 02/09 e 72 s em execução direta no Linux. **A
  comparação era inválida**: o `--check` roda 3 jobs em 6 slots e a execução direta rodou um
  processo sozinho, enquanto a campanha roda 6 processos disputando. Medido no log da
  campanha real de 01/09, com `parallel = 6` e `iters = 100`:

  | Iteração | Experimentos | Parede | s por avaliação |
  |---|---|---|---|
  | 1 | 240 | 4 h 58 min | 447 |
  | 2 | 236 | 4 h 39 min | 426 |
  | 3 | 237 | 2 h 03 min | 187 |
  | 4 | 219 | 1 h 56 min | 192 |

  Média ponderada: **316 s por avaliação**. O modelo do `scenario.txt` está certo para as
  iterações 3 e 4 e é 2,3x otimista para as iterações 1 e 2. **A parede de 12 h é que está
  errada:** foram 13,6 h para 932 dos 1200 experimentos, e ao mesmo ritmo os 1200 dariam
  **17,5 h só de racing**, mais a fase de teste.

  A queda de 447 para 187 s tem explicação compatível com a evidência: a iteração 1 amostra
  uniformemente o espaço, onde há configurações caras, e as iterações seguintes concentram
  nas elites, que são mais baratas. Os 31 cortes pelo teto estão todos nas iterações 1 e 2,
  o que reforça a leitura. **Consequência para o item anterior e para o
  `medir_custo_avaliacao.py`:** a deriva do custo ao longo da campanha ocorre na direção
  FAVORÁVEL, e a média sobre amostra uniforme é um TETO da parede, não um piso, ao contrário
  do que registrei em 02/09. **RESOLVIDO em 2026-09-04, sem precisar do script.** A varredura de SNR da noite deu a
  medida de graça, com a máquina dedicada: soma dos workers **28,1 h** contra **4,86 h** de
  parede, ou **concorrência efetiva de 5,77x** com `--parallel 6`. Ou seja `parallel = 6`
  entrega o que promete nesta máquina, e a base das ~73 h continua válida. A leitura anterior,
  de 2,18x, era artefato de a máquina estar rodando o piloto do racing simultaneamente.
  **O que sobra:** comparar 6 contra 4 continua sendo curiosidade legítima, mas deixou de ser
  pré-requisito da campanha. Rebaixado para `[BAIXA]`.
  *Origem: `20260901_114053/irace.stdout.log`, analisado em 2026-09-03.*
- [ ] **[ALTA] Decidir o que fazer com a solução inicial inviável na fase de teste do
  irace.** Medido em 2026-09-03: C3 completa a alocação em apenas **9 de 10 sementes** em
  `ALG_20241`, que é instância de **teste**. O `target_runner` devolve
  `CUSTO_INVIAVEL = 1e12` quando `hard_ok` é falso, e `hard_ok` fica falso com qualquer aula
  não alocada. Se o ALNS não recuperar a aula que o construtivo deixou fora, a configuração
  recebe 1e12 por motivo **alheio aos seus parâmetros**, e na fase de teste, com 10 linhas e
  cerca de 12 elites, uma linha envenenada distorce a comparação final. Três saídas, em
  ordem de preferência: (a) medir antes se o ALNS recupera, rodando as 10 sementes de
  `ALG_20241` com o `default` e verificando `hard_ok` no fim, o que custa cerca de 15 min e
  pode encerrar a questão; (b) trocar `CUSTO_INVIAVEL` por custo penalizado contínuo quando
  a inviabilidade for só RF1, preservando a ordenação lexicográfica sem a descontinuidade;
  (c) declarar a taxa de partida inviável junto com a tabela final. A opção (b) altera a
  função de custo do tuning e não deve ser feita sem (a).
  *Origem: medição de 2026-09-03; entrada no `CHANGELOG.md` da mesma data.*
- [ ] **[MÉDIA] Conferir o artigo contra o limite de páginas da chamada do SBPO.** O PDF
  commitado tem **13 páginas**. A Tabela 3 passou de 7 para 8 colunas e ganhou notas, a
  Tabela 4 ganhou 4 colunas, e a prosa cresceu em cinco pontos: medido em uma compilação
  comparativa (mesma cópia, com e sem as alterações, ambas sem os ambientes de algoritmo),
  o artigo cresceu **1 página**. Se a chamada limitar a 12, é preciso compactar. Onde cortar
  primeiro, sem perder informação: fundir as colunas `melhor` e `pior` da Tabela 3 em uma só
  (`melhor / pior`), e mover as notas da tabela para o texto. Não cortar as colunas $n$ nem
  $s$: são elas que sustentam a mudança de execução única para dez sementes.
  *Origem: revisão de 2026-09-03.*
- [ ] **[BAIXA] Remedir os tempos dos construtivos no ambiente declarado.** A Tabela 3 do
  artigo perdeu a coluna de tempo por semente, porque as FO foram remedidas em Linux e os
  tempos publicados são do Windows com a semente 42. O texto passou a citar apenas o teto
  observado (3,19 s). Se quiser tempo médio sobre as 10 sementes, é preciso rodar a
  varredura na máquina do experimento. Não bloqueia nada.
  *Origem: revisão da Tabela 3 em 2026-09-03.*
- [ ] **[MÉDIA] Declarar no texto que o orçamento em iterações não iguala trabalho.** Medido
  em 02/09, com a mesma semente e 100 iterações em `VIX_20232`, o custo por avaliação vai de
  13 s (canto frio, destruição mínima, `repair_k_regret = 2`) a 168 s (canto quente,
  destruição máxima, `repair_k_regret = 8`): **fator de 13**. O racing compara qualidade sob
  iterações iguais, mas o consumo de CPU por configuração é muito desigual, e configurações
  caras não pagam por isso. A contrapartida já está declarada em prosa no cabeçalho de
  `target_runner.py`; falta o número no texto da dissertação, e falta decidir se a unidade
  ideal (número de avaliações da função objetivo, que exigiria um contador em
  `timetable/evaluation/avaliador.py`) entra como trabalho futuro.
  *Origem: medição de 2026-09-02.*
- [ ] **[ALTA] Refazer a triagem comparando GRUPOS de operadores, não um a um.** A triagem
  um-a-um **rodou em 2026-09-04 e não sustenta corte nenhum**: 168 rodadas, 157 min, e
  **26 dos 27 operadores com IC95 cobrindo zero** na `ALG_20232`. Detalhes na entrada do
  `CHANGELOG.md`. Três defeitos, todos medidos:

  | Defeito | Evidência |
  |---|---|
  | A `VIX_20232` não informa nada | base FO 11,0 nas 3 sementes; **26 dos 27** operadores com delta exatamente 0,00 |
  | Ruído do tamanho do sinal | desvio dos deltas 105,73 contra desvio da base entre sementes 96,52, com $n = 3$ |
  | Deslocamento sistemático | delta médio **-43,27**; **25 dos 27** negativos, ou seja remover quase qualquer operador melhorou |

  **O deslocamento sistemático é o achado aproveitável:** com $P = 16$ e $B = 100$ em 200
  iterações, qualquer redução do portfólio melhora, por menos diluição, aquecimento mais curto
  e mais amostras por operador. A triagem mede isso somado à contribuição do operador, e as
  duas não se separam. É evidência a favor de cortar, e não diz o que cortar.

  **Desenho novo:** comparar poucas carteiras (completo, só genéricos, só dirigidos, sem os
  reparos dirigidos) com muitas sementes, em vez de 27 remoções com 27 testes simultâneos. Os
  efeitos ficam maiores e a pergunta passa a ser a da dissertação, se o portfólio dirigido se
  paga. Custo sobre os 332 s por rodada medidos: 4 carteiras × 20 sementes × 1 instância = 80
  rodadas, **1,2 h de parede**. Exige acrescentar ao harness um modo de carteira, hoje ele só
  remove um operador por vez.

  **Sobre a instância:** a 200 iterações a `VIX_20232` satura e não discrimina. Ou a medição
  roda só na `ALG_20232`, declarando isso, ou roda em horizonte curto (25 a 50 iterações), onde
  a `VIX_20232` ainda tinha $\sigma_{config}$ de 1,91 e 1,50, respectivamente.
  *Origem: sessão de 2026-08-25, decisão D8; triagem executada e desenho revisto em 2026-09-04.*
- [ ] **[ALTA] Validar a transferência da configuração sintonizada.** O tuning roda a **200 iterações**
  por avaliação, com teto de 2400 s, e a avaliação final a 20 min. Ao fim da campanha, comparar `default` ×
  `sintonizado` **a 20 min**, 10 sementes, por Wilcoxon pareado, nas 2 instâncias de teste
  (40 rodadas, 13,3 h de CPU, 3,3 h de parede em 4 processos). Se o sintonizado não vencer,
  o resultado é reportável: significa que os parâmetros ótimos dependem do orçamento.
  *Origem: sessão de 2026-08-26, decisão D1.*
- [ ] **[MÉDIA] Recalibrar o `iters` da avaliação final depois da campanha.** A unidade foi
  **resolvida em 2026-09-04**: o `config/experimento.toml` passou a carregar o orçamento da
  avaliação final em **iterações** (`iters = 740`, teto de 1500 s), o que preserva a derivação
  $\beta = \rho^{1/I}$ da D9 e evita o declínio truncado. O que sobra é aritmética que só pode
  ser feita depois da campanha: **740 saiu do custo da configuração DEFAULT** (1,62 s por
  iteração na `ALG_20232`, logo 1200/1,62), e a avaliação final roda a configuração
  **sintonizada**, cujo custo por iteração ainda não existe. Entre os cantos do espaço o custo
  varia por um fator de 13, então 740 iterações podem passar bem dos 20 min. Ação: medir o
  custo por iteração da configuração sintonizada em cada instância de teste e ajustar o `iters`,
  ou aceitar a diferença e declarar. Enquanto isso, o teto de 1500 s (25% acima do alvo) faz o
  caso aparecer no log em vez de correr em silêncio.
  *Origem: contrapartida da D9; unidade resolvida em 2026-09-04, valor pendente da campanha.*
- [ ] **[MÉDIA] Teste de significância agregado no conjunto de teste (ADIADO).** A tabela
  final reporta **por instância** (média, desvio, melhor, pior, gap sobre as sementes). O
  teste agregado entre instâncias entra quando o conjunto de teste crescer, o que depende
  da regeneração da `CC_20262` e da verificação da `ALG_20261`. Declarar como trabalho
  futuro no texto. Não afeta o `testType = "friedman"` do racing, que opera sobre os
  pares (instância, semente) do treino: o `train.txt` declara 12 linhas, mas o irace
  **estende a sequência** além delas (`deterministic = FALSE`, `sampleInstances = TRUE`), e na
  campanha de 01/09 usou os IDs de instância 1 a 19.
  *Origem: sessão de 2026-08-26, decisão D7.*
- [ ] **[MÉDIA] Declarar a limitação do treino no texto.** 2 instâncias reais repetidas 6
  vezes medem robustez a **semente**, não generalização entre **instâncias**. Declarar
  junto com o que compensa: a separação treino/teste é temporal. Não afirmar generalização
  entre instâncias arbitrárias.
  *Origem: sessão de 2026-08-26, decisão D5.*
- [ ] **[MÉDIA] Levar à coordenação as três perguntas sobre a `ALG_20261`:** o noturno tem
  mesmo 2 horários por dia (três currículos saturam 100% do turno)? `REDESCOMP` tem mesmo
  40 alunos, ou caberia em `lab2` (30)? As aulas fixas de `PROG1MAT` em (2,4) e (4,4) são
  imutáveis? Sem isso a instância não volta ao experimento.
  *Origem: sessão de 2026-08-26, decisão D6.*
- [ ] **[MÉDIA] `CC_20262`: obter as salas e laboratórios com a coordenação.** As seções
  `SALAS:` e `LABS:` contêm apenas comentários `PENDENTE UFES`. Enquanto isso, a instância
  fica fora do experimento. Ver `CC_20262_pendencias_ufes.md`.
  *Origem: 2026-08-13.*
- [ ] ⏸️ **[ADIADO em 2026-08-13] Comparar os 3 modos de seleção de operadores**
  (`roleta_pesos` × `uniforme` × `selecao_reativa`) sob mesmo orçamento e mesmas sementes,
  com testes estatísticos e `uniforme` como baseline. **Fora do escopo atual**: protocolo,
  justificativa e passos de reativação preservados em
  [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md).
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 2).*
- [x] **[MÉDIA] Aposentar a `tuning/irace/PARAMETROS_IRACE.xlsx`. FEITO em 2026-09-05.** A planilha existe no
  disco (20 KB, 12/08) e descreve o espaço de busca anterior, de 13 parâmetros. Ela **não é
  rastreada**: cai em `*.xlsx` no `.gitignore:82`, portanto nunca aparece em diff nem em
  revisão, e é uma fonte de verdade paralela e invisível sobre o espaço de busca. Sincronizar
  não resolve, só reinicia o relógio da próxima divergência. **Recomendação: apagar o
  arquivo** e declarar `tuning/irace/scenarios/alns_proposto/parameters.txt` como fonte única,
  que é o que ele já é de fato, com os domínios comentados linha por linha. Se a planilha for
  necessária para apresentação, gerá-la a partir do `parameters.txt` no momento do uso.

  **O problema é maior do que uma planilha.** Levantado em 2026-09-03, há **três** descrições
  do espaço de busca fora do controle de versão, todas capturadas por regras do `.gitignore`
  e portanto invisíveis em diff e em revisão:

  | Arquivo | Data | Espaço que descrevia | Situação em 2026-09-05 |
  |---|---|---|---|
  | `tuning/irace/PARAMETROS_IRACE.xlsx` | 12/08 | 13 parâmetros | **apagado**; a aba ALNS-SBPO era redundante com `scenarios/_futuro/alns_sbpo/parameters.txt`, que é versionado |
  | `docs/parametros_espaco_busca_alns_proposto_20260901.xlsx` | 01/09 | 9 parâmetros, antes da D9 | movido para `docs/historico/`, com README |
  | `docs/irace_fluxograma_parametros_2026-08-25*.pdf` (2 versões) e `docs/irace_COMP-UFES_fluxograma_parametros.pdf` | 25/08 | 13 parâmetros | **apagados** |
  | `docs/figuras_irace/{anatomia_campanha_irace_20260901,fig1_organizacao_arquivos,fig2_ciclo_iteracoes,fig3_uma_avaliacao,matriz_do_racing_irace}.pdf` | 25/08 e 01/09 | 9 parâmetros de 01/09, `iters = 100`, 1200 experimentos | movidos para `docs/historico/figuras_irace/`: **não há gerador no repositório**, apagar seria perda irreversível |
  | `docs/figuras_irace/{fig4_racing_eliminacao,fig5_treino_teste,custo_de_uma_configuracao_irace}.pdf` | 25/08 | nenhum valor de parâmetro | mantidas: ilustram o mecanismo do irace e não vencem. Versionar com `git add -f` |

  Nenhuma descrevia os 9 vigentes. A recomendação foi executada em 05/09, com uma diferença:
  em vez de manter só o `parameters.txt` como fonte única, a planilha passou a ser um
  **artefato regenerável**. O `scripts/gerar_planilha_parametros.py` lê `parameters.txt`,
  `default.txt`, `scenario.txt` e `PARAMETROS_ALNS`, e aborta se a classificação não cobrir
  todas as chaves do dicionário. O script é versionado; o `.xlsx` continua ignorado, e é isso
  que impede a próxima divergência: o arquivo fora do controle de versão deixou de ser fonte
  de verdade e passou a ser saída.

  **Pendência residual:** as cinco figuras vencidas foram movidas, não apagadas, porque não
  existe gerador delas no repositório. Ou se escreve o gerador, ou elas seguem sendo trabalho
  manual que vence a cada mudança do espaço.
  *Origem: sessão de 2026-08-25; situação reavaliada e ampliada em 2026-09-03.*

## 2. Redação e consistência com os pseudocódigos

- [ ] **[MÉDIA] Compilar a dissertação e conferir as duas seções inseridas em 2026-09-02**:
  "Sintonia automática de parâmetros" (`ch2-literatura.tex`) e "Calibração dos parâmetros"
  (`ch4-avaliacao.tex`). Os capítulos 2 e 4 eram esqueletos do template (`Texto.`), então as
  seções entraram como primeiro conteúdo e a numeração e o encaixe com o resto do capítulo
  ainda não foram verificados. Conferir também se o `abntex2cite` renderiza `ribeiro:25` e
  `lopez-ibanez:16` (entradas novas em `bibliografia.bib`, com `\textordmasculine` no
  `booktitle`). O fechamento da seção de `ch4` depende do desfecho da D9: há uma
  `NOTA DE REDACAO` no arquivo apontando isso.
  *Origem: reunião com os professores, 2026-09-02.*
- [ ] **[ALTA] Separar os dois esquemas de adaptação na redação**, sem misturar
  terminologia: (a) FO média por operador, com $P_i = (1/M_i)^{\delta} / \sum_j$, estilo
  GRASP reativo, pseudocódigo A1, **é o que está em uso**; (b) recompensa $\sigma$
  ($\sigma_1$/$\sigma_2$/$\sigma_3$) com pesos por média móvel exponencial $\rho$, estilo
  Ropke e Pisinger, laço principal do A2, presente no código, **não usado** na versão-base.
  São mecanismos distintos no sinal (média da FO × evento discreto), na memória (zera a cada
  segmento × memória indefinida) e no viés.
  *Origem: divergencias, Ponto 3.*
- [ ] **[MÉDIA] Alinhar o pseudocódigo A2** (`Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex`),
  que ainda descreve o esquema de pesos de Ropke e Pisinger no laço principal, enquanto o A1
  e o `pseudocodigo_selecao_reativa.tex` descrevem a seleção reativa. É a divergência mais
  visível entre texto e código hoje.
  *Origem: resto aberto do item de nomenclatura resolvido em 2026-08-12.*
- [ ] **[BAIXA] Conferir o nome da variável do conjunto de operadores candidatos** na classe
  da seleção reativa (ex.: `operadores` / `operadores_candidatos`, alinhado a $\mathcal{O}$),
  sem reaproveitar o nome usado para as aulas removidas.
  *Origem: divergencias, Ponto 9.*

## 3. Melhorias no algoritmo

- [ ] **[MÉDIA] Tornar `percentual_elite` reativo** no construtivo `fo_elite` (hoje é valor
  fixo), aplicando a mesma lógica reativa da seleção de operadores.
  **Ressalva registrada:** o mecanismo reativo precisa de média sobre várias construções, e
  o construtivo roda uma vez por instância. Só faz sentido dentro de um multi-start, que
  muda o construtivo, quando a contribuição declarada da dissertação está no ALNS.
  Candidato natural a trabalho futuro, não a escopo atual.
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 1).*
- [ ] **[BAIXA] Aleatorizar `k` por iteração, entre `[k_min, k_max]`.** Hoje o tamanho da
  destruição é determinístico dado o tamanho da solução:
  `k = min(|s|, max(minimo_destroy, round(|s| × fracao_destroy)))`
  (`timetable/solver/alns.py`, comentário na linha 2041). O irace sintoniza `minimo_destroy` e
  `fracao_destroy`, mas não há variabilidade de `k` dentro de uma rodada. Aleatorizar
  aumentaria a diversificação sem custo, ao preço de mais um parâmetro no espaço de busca, que
  hoje está em 8. **Decidir depois da campanha**, não antes: mexer no espaço de busca invalida
  a campanha em curso.
  *Origem: lista de julho do `alns.md`, migrada em 2026-09-03.*
- [ ] **[BAIXA] Mecanismo de restart ao best global após N iterações sem melhora.** Existe
  critério híbrido de parada por estagnação, mas não restart. Interage com a D9: um restart
  reinicia a busca sem reiniciar a temperatura, ou reinicia as duas, e a segunda opção muda o
  significado de $\beta = \rho^{1/I}$, porque $I$ deixa de ser um horizonte único. Declarar a
  escolha se for implementado.
  *Origem: lista de julho do `alns.md`, migrada em 2026-09-03.*
- [ ] **[BAIXA] Otimizar o `deepcopy` (backup preguiçoso).** É a otimização de desempenho mais
  citada nas notas antigas e nunca foi medida. Antes de implementar, medir: o
  `tuning/irace/bin/profile_alns.py` existe para isso. Se o `deepcopy` não aparecer no topo do
  perfil, o item se fecha sem código.
  *Origem: lista de julho do `alns.md`, migrada em 2026-09-03.*
- [ ] **[BAIXA] Reparos soft-específicos restantes:** `estabilidade_horario_repair` e
  `estabilidade_sala_repair`.
  **Ressalva registrada:** são as softs de menor peso (na linha `PESOS:` da `ALG_20232` os
  dois menores valem 5, contra 50, 100 e 1000 dos demais) e a estabilidade de sala já é
  parcialmente coberta pelo estágio 2 dos reparos `2stage`. Decidir **depois** da análise de
  sensibilidade: adicionar o 12º e o 13º reparo antes de saber se os 11 atuais se pagam é
  aumentar o portfólio com operadores de peso baixo.
  *Origem: CONTINUACAO §5 item 1.*

## 4. Higiene e versionamento

- [ ] **[MÉDIA] Preencher as lacunas do registro histórico.** Três mudanças de protocolo não
  têm entrada no `CHANGELOG.md`, e a rastreabilidade é requisito declarado do projeto:
  (a) as decisões de 2026-09-01 (orçamento contado em iterações, saída de `selecao_reativa_b`,
  `selecao_reativa_delta`, `temperatura_inicial_modo` e `temperatura_inicial` do espaço de
  busca), documentadas apenas nos comentários de `parameters.txt`, `scenario.txt` e
  `target_runner.py`, lacuna já reconhecida como "Nota de rastreabilidade" na entrada de
  02/09; (b) a queda de `maxExperiments` de 3600 para 1200, um fator de 3 num parâmetro do
  protocolo, sem registro; (c) a decisão D4 ("onde executar as rodadas"), que vigora mas não
  tem registro localizável, detalhada na ressalva do [`decisoes.md`](decisoes.md). As
  justificativas de (a) existem e estão com números medidos: é transcrição, não pesquisa.
  *Origem: auditoria da documentação em 2026-09-03.*
- [ ] **[BAIXA] Varredura de travessões no repositório.** Preferência de escrita do projeto:
  não usar travessão nem meia-risca como pausa, em nenhum contexto (documento, código,
  comentário). Já limpos em 26/08: os dois launchers do irace, `scenario.txt` e
  `parameters.txt` do `alns_proposto`; em 03/09, o `PENDENCIAS.md` e o `decisoes.md`. Restam ocorrências em `tuning/irace/` (`aplicar_config.py`,
  `extrair_melhor.R`, `smoke_test.py`, os arquivos de instância), em `docs/` e no LaTeX do
  artigo. A troca é por vírgula, dois-pontos, parênteses ou ponto, e **exige julgamento caso
  a caso**, então não vale automatizar em varredura cega; no LaTeX é preciso distinguir
  travessão de pausa de `---` tipográfico intencional. Fazer num commit isolado, sem misturar
  com mudança de conteúdo, para o diff ficar revisável.
  **Ferramenta:** `scripts/manutencao/limpar_travessoes.py`, commitada em 03/09 (`a1a6f6d`).
  Usar em modo de listagem primeiro, decidir caso a caso, e só então aplicar.
  *Origem: sessão de 2026-08-26.*
- [ ] **[BAIXA] Decidir o destino dos artefatos versionados em `outputs/`.** O `git status`
  mostra `outputs/analises/*.csv` e `outputs/config_snapshot_ultimo.json` como modificados,
  ou seja, estão no índice apesar de o `.gitignore` tentar excluir `outputs/`. Levantado em
  2026-09-03: são **13 arquivos rastreados**, 12 CSV (6 instâncias × destrutivos e reparos)
  mais o `config_snapshot_ultimo.json`. O `.gitignore` não os exclui porque ignore não
  desrastreia arquivo que já está no índice. Decidir se entram nos commits (e viram ruído a
  cada rodada) ou se saem do índice com `git rm --cached`. **Recomendação: sair**, com os CSV
  regenerados por execução, exceto se algum deles for citado como resultado oficial na
  dissertação, caso em que o lugar dele é `outputs/results/` com `git add -f`, que é o
  princípio declarado no topo do próprio `.gitignore`.
  *Origem: sessão de 2026-08-26.*
