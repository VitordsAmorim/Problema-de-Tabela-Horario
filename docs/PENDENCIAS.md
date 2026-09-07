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

- [ ] **[ALTA] `PYTHONHASHSEED`: corrigir a causa raiz, ordenando antes de iterar sobre
  `set`/`dict`.** A fixação em si está **feita** desde 2026-09-04, ver a ação (a) abaixo, e a
  ação (c), sobre a Tabela 3, **fechou em 2026-09-06 por medição**, ver o bloco de correção. O
  que mantém este item aberto é só a ação (b). A não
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

  **CORREÇÃO DE 2026-09-06, medida: a Tabela 3 do artigo NÃO está exposta, e a ação (c) sai.**
  O item afirmava que a `tab:construtivo` (10 sementes, refeita em 03/09) não seria reproduzível.
  **É falso, e a medição prova.** A tabela reporta a **solução construtiva**, e o construtivo é
  invariante ao `PYTHONHASHSEED`: com `--alns-variante nenhum --construtivos fo_gulosa_cpp` e
  quatro valores de hash (0, 1, 2 e 7), a FO é idêntica em três casos escolhidos por serem os
  mais expostos a ordem de iteração:

  | Caso | `PYTHONHASHSEED` 0 / 1 / 2 / 7 |
  |---|---|
  | `VIX_20232`, semente 42 | 18 / 18 / 18 / 18 |
  | `ALG_20232`, semente 42 | 1635 / 1635 / 1635 / 1635 |
  | `ALG_20241`, semente 51 (a que deixa aula fora, exercita o reparo por explosão) | 400 / 400 / 400 / 400 |
  | `ALG_20241`, semente 44 (o "pior" da tabela) | 2435 / 2435 / 2435 / 2435 |

  **E as duas tabelas de resultado do ALNS estão inteiramente em `\pendente{}`**, conferido no
  `tabela_horario.tex` na mesma data: `tab:resultados` e `tab:comparacao` não têm um único número
  publicado. Ou seja, **nada que hoje está no artigo depende da trajetória do ALNS.**

  **O que isso muda no item:** a ação (c) fecha, sem trabalho, porque não havia exposição. A ação
  (b) continua obrigatória, mas o prazo dela não é "corrigir o que já foi publicado", e sim
  **antes de a campanha preencher a `tab:resultados`**: é pré-requisito do item de rodar a
  campanha, não conserto de resultado divulgado.

  **O que continua sendo obrigatório, e por quê.** Sem a variável fixada, semente, commit,
  parâmetros e ambiente **não bastam** para regenerar um resultado do ALNS, ao contrário do que o
  protocolo do projeto declara. Ações: (a) **CONCLUÍDA em 2026-09-04**: a variável é fixada em
  `target-runner`, `target-runner.bat`, `run_irace.ps1` e `run_irace.sh`, sempre na forma "só
  define se ainda não estiver definida", e o `manifesto.txt` passou a registrá-la, assim como o
  harness de sensibilidade e o bloco `orcamento_alns` do JSON de run; (b) corrigir a causa
  raiz, ordenando antes de iterar sobre `set`/`dict` na busca, para o determinismo não depender
  de variável de ambiente; (c) decidir se a Tabela 3 é refeita com a variável fixada ou se a
  limitação é declarada no texto.
  *Origem: medição de 2026-09-04; previsão de ganho estatístico refutada no mesmo dia.*
- [ ] **[ALTA] Decidir o que fazer com a seleção reativa inerte no orçamento sintonizado
  (decisão D14).** **A metade de redação foi CONCLUÍDA e verificada em 2026-09-06:** o parágrafo
  de limitações do artigo declara o regime com os números ($|\mathcal{D}| = 16$,
  $|\mathcal{R}| = 11$, $B = 100$, 6,3 e 9,1 observações por operador, 2 atualizações na
  calibração contra 7 na avaliação, distribuição uniforme por metade do horizonte calibrado e
  por 14% do avaliado), e os cinco números estão protegidos por trava no verificador. **O que
  resta é decisão, não texto**, e ela depende do instrumento do item do `medir_snr.py`: sem
  amostra aleatória de configurações a D14 não se decide. Confirmado no código em 2026-09-04, com o mecanismo que a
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
- [ ] **[ALTA] Gerar o TOML da configuração sintonizada e conferi-lo.** A campanha terminou em
  2026-09-07 e a melhor configuração é a **137**, com $\delta = 5{,}21$. O comando está no
  rodapé da saída do `run_irace.ps1`:

      python tuning/irace/aplicar_config.py `
          outputs/tuning/irace/alns_proposto/20260904_201625/irace.Rdata `
          --solver alns_proposto --saida config/experimento_tuned_alns_proposto.toml

  **ATENÇÃO, o comando acima é o que o `run_irace.ps1` imprimia e ELE ESTAVA ERRADO.** O
  `aplicar_config.py` recebe o `melhores_configuracoes.csv`, não o `.Rdata`, e a mensagem omitia
  o passo do `extrair_melhor.R`. Corrigido no `run_irace.ps1` em 2026-09-07. A sequência certa,
  já com a conferência automática:

      Rscript tuning/irace/bin/extrair_melhor.R `
          outputs/tuning/irace/alns_proposto/20260904_201625/irace.Rdata

      python tuning/irace/aplicar_config.py `
          outputs/tuning/irace/alns_proposto/20260904_201625/melhores_configuracoes.csv `
          --solver alns_proposto --saida config/experimento_tuned_alns_proposto.toml

      python tuning/irace/bin/conferir_config_tuned.py `
          --toml config/experimento_tuned_alns_proposto.toml `
          --log outputs/tuning/irace/alns_proposto/20260904_201625/irace.stdout.log

  **A conferência deixou de ser manual.** O `conferir_config_tuned.py`, escrito em 2026-09-07,
  compara os nove valores contra o bloco `Best configurations as commandlines` do log, que **não
  passa pela cadeia `.Rdata` → CSV → TOML** e por isso a valida por inteiro; confere o `iters`
  contra o `manifesto.txt`; e repete a checagem de vazamento treino/teste. Sai com código 1 e
  nomeia cada divergência. Verificado contra o log real: TOML correto passa, TOML da elite errada
  acusa as nove divergências.
  *Origem: campanha concluída em 2026-09-07; comando corrigido e conferência automatizada na
  mesma data.*
- [ ] **[ALTA] Decidir o que fazer com a saturação da `VIX_20232`.** **Medida em 2026-09-04.**
  Com o `default`, a FO best chega a 11 e para:

  | `iters` | 25 | 50 | 100 | 200 | 400 |
  |---|---|---|---|---|---|
  | Sementes no mínimo (11) | 2/10 | 7/10 | 9/10 | **10/10** | **10/10** |
  | $\sigma_{config}$ | 1,91 | 1,50 | 1,37 | 0,81 | 0,40 |

  A partir de 200 iterações **todas as sementes** batem no mesmo valor e o sinal da instância
  desaba. Como o treino tem duas instâncias, **metade dos blocos do racing deixa de
  discriminar** nesse regime, e isso é explicação alternativa e mais simples para o SNR baixo
  do que qualquer teoria sobre o horizonte.

  **CONFIRMADO E AGRAVADO em 2026-09-06, agora sobre 12 configurações amostradas do espaço, não
  sobre o `default`:**

  | `iters` | Células com FO 11 | $\sigma_{config}$ | SNR | Friedman (12 configs, 5 sementes) |
  |---|---|---|---|---|
  | 100 | não medido | 0,49 | 0,39 | $p = 0{,}63$, não detecta |
  | **200 (o da campanha)** | **58 de 60** | 0,12 | 0,45 | $p = 0{,}44$, não detecta |
  | 400 | **60 de 60** | **0,00** | degenerado (0/0) | impossível: não há postos a formar |

  **A instância é DEGENERADA a 400 iterações**, no sentido literal: sinal zero sobre ruído
  zero. E a 200, o orçamento em que a campanha rodou, ela discrimina em **2 de 60 células**. Na
  prática o treino da campanha de 04/09 teve **uma instância**, não duas.

  Não se sabe se 11 é o ótimo: a instância não tem limite inferior nem melhor valor conhecido
  calculado, e sem isso não se pode afirmar saturação **no ótimo**, só saturação no que este
  ALNS alcança. Ações: (a) calcular um limite inferior para a `VIX_20232`, ainda que fraco;
  (b) declarar que o treino é efetivamente de uma instância, o que já não é hipótese e sim
  medida; (c) **substituir ou complementar a `VIX_20232` no treino**, que é a ação que a
  medição de 06/09 promoveu de "considerar" a "necessária": horizonte curto (25 a 50) devolve
  sinal à instância mas contradiz o orçamento da avaliação final, então trocar a instância é o
  caminho que não cria uma segunda incoerência.
  *Origem: varredura de horizontes de 03/09, analisada em 2026-09-04; confirmada sobre amostra
  do espaço em 2026-09-06 e lida contra a campanha em 2026-09-07.*
- [ ] **[ALTA] Declarar que a campanha rodou com a árvore de trabalho SUJA, e decidir se isso
  a torna reportável.** O `manifesto.txt` de `20260904_201625` registra
  `commit = 0314166` e **`git_sujo = 21 arquivo(s) modificado(s)`**. Pior: dois arquivos sob
  `timetable/` foram editados **durante** as 57,7 h de corrida, e cada avaliação do irace abre
  um processo Python novo, logo importou o que estava no disco naquele instante:

  | Quando | Arquivo | O que mudou |
  |---|---|---|
  | 2026-09-05 | `timetable/solver/selecao/selecao_reativa.py` | `self.nomes` renomeado para `self.operadores` |
  | 2026-09-06 | `timetable/solver/config.py` | `destroy_kappa` e `destroy_beta` entraram no `PARAMETROS_ALNS` |

  **O argumento a favor de manter a campanha:** as duas mudanças foram verificadas como
  neutras em comportamento no dia em que entraram, pelos testes de regressão bit-a-bit, e a
  segunda entrou com os mesmos valores que a assinatura já usava. **O argumento contra:** a
  verificação foi feita fora da campanha, e o protocolo do projeto declara que semente, commit,
  parâmetros e ambiente bastam para regenerar um resultado. Com árvore suja, o hash não
  identifica o código que rodou.
  **Recomendação:** manter a campanha e declarar, citando a verificação bit-a-bit como a razão,
  em vez de refazer 58 h. E adotar a regra que faltava: **não editar `timetable/` com campanha
  em curso.**
  *Origem: campanha de 04/09 a 07/09, conferida em 2026-09-07.*
- [ ] **[BAIXA] Comparar `parallel = 6` contra `parallel = 4`.** Deixou de ser pré-requisito
  da campanha em 2026-09-04, quando a varredura de SNR mediu concorrência efetiva de **5,77x**
  com `--parallel 6` (28,1 h de soma dos workers contra 4,86 h de parede, máquina dedicada):
  `parallel = 6` entrega o que promete nesta máquina e a base das ~73 h continua válida. A
  leitura anterior, de 2,18x, era artefato de a máquina rodar o piloto do racing ao mesmo
  tempo. Comparar com 4 segue sendo curiosidade legítima, não bloqueio.
  *Origem: `20260901_114053/irace.stdout.log`, analisado em 2026-09-03; resolvido em 2026-09-04.*
- [ ] **[BAIXA] Declarar no texto a taxa de partida inviável do construtivo.** **O risco que
  este item descrevia NÃO se materializou, e a campanha de 04/09 é a medida.** A fase de teste
  rodou 10 configurações em 10 linhas, 100 avaliações, nas duas instâncias de teste, e **não há
  um único `1e12` na tabela de resultados**: os valores ficam entre 12 e 14 na `VIX_20241` e
  entre 125 e 260 na `ALG_20241`. Nenhuma configuração recebeu `CUSTO_INVIAVEL` por motivo
  alheio aos seus parâmetros.

  **Por que a ação (b) sai de pauta:** trocar `CUSTO_INVIAVEL` por custo penalizado contínuo
  alteraria a função de custo do tuning para resolver um problema que não ocorreu. O que
  resta é a ação (c), declarar a taxa junto com a tabela final, que é redação.

  **Ressalva, e é o motivo de o item não fechar de todo:** a semente que falha na `ALG_20241` é
  a **51**, e as sementes de instância da fase de teste são geradas pelo irace (603338598,
  2058957450 e as demais). A campanha é evidência de que o caso é raro, não prova de que não
  ocorre. O guarda natural já existe: qualquer `1e12` na tabela final salta aos olhos.
  *Origem: medição de 2026-09-03; risco descartado pela fase de teste da campanha em 2026-09-07.*
- [ ] **[BAIXA] Resolver os três `Overfull \hbox` do artigo do SBPO.** Não é questão de
  contagem de páginas, é texto saindo da margem no PDF, visível a quem avalia. Medidos na
  compilação de 2026-09-06: **56,4 pt** no parágrafo da fórmula de $k$ (linhas 484 a 491), quase
  2 cm fora da margem, que se resolve levando a expressão para display; e **24,1 pt** em cada uma
  das duas tabelas de resultados (linhas 798 a 806 e 826 a 835), que estouram a largura do texto.
  *Origem: revisão de 2026-09-03; medidos em 2026-09-06; separado do item de compactação quando
  este foi adiado.*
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

  **DESBLOQUEADO em 2026-09-07:** a campanha terminou e o `sintonizado` é a configuração
  **137**. O item deixa de esperar a campanha e passa a esperar apenas o TOML, gerado no item
  acima.

  **Expectativa a registrar ANTES de rodar, para não virar racionalização depois:** o Friedman
  sobre as 10 linhas da fase de teste deu $\chi^2 = 3{,}55$ com 9 graus de liberdade e
  $p = 0{,}94$, ou seja **as dez elites são indistinguíveis entre si** no conjunto de teste. Se
  as elites não se separam umas das outras, é plausível que a sintonizada também não se separe
  do `default`. O Wilcoxon contra o `default` continua valendo a pena, porque `default` não
  esteve na fase de teste e a comparação é outra, mas o resultado provável é empate, e empate
  **é** resultado: significa que, neste orçamento e neste conjunto, o espaço de parâmetros não
  tem gradiente que o irace possa explorar.

  **INSTRUMENTO PRONTO em 2026-09-07:** `tuning/irace/bin/confrontar_configuracoes.py`. Wilcoxon
  pareado exato por enumeração de sinais, sem scipy, com Hodges-Lehmann e $r$ de postos ao lado
  do $p$. Dois guardas: confere que as duas configurações partem da **mesma** solução inicial por
  semente, e recusa interpretar a instância se não partirem; e declara `DEGENERADO` em vez de
  devolver número quando todas as diferenças pareadas são zero, caso nada remoto, porque a
  `VIX_20232` já é degenerada a 400 iterações.

  **Rodar em DOIS orçamentos, e a razão não é zelo.** Um orçamento só confunde "a sintonia não
  encontrou nada" com "encontrou algo que não transfere", e os dois aparecem como o mesmo $p$:

      # teste de fumaca primeiro, poucos minutos
      python tuning/irace/bin/confrontar_configuracoes.py `
          --sintonizado-de config/experimento_tuned_alns_proposto.toml `
          --iters 25 --sementes 2 --parallel 4

      # orcamento da SINTONIA
      python tuning/irace/bin/confrontar_configuracoes.py `
          --sintonizado-de config/experimento_tuned_alns_proposto.toml `
          --iters 200 --sementes 10 --parallel 4

      # orcamento da AVALIACAO FINAL
      python tuning/irace/bin/confrontar_configuracoes.py `
          --sintonizado-de config/experimento_tuned_alns_proposto.toml `
          --iters 740 --sementes 10 --parallel 4

  Custo estimado sobre a fase de teste da campanha, que rodou 100 avaliações a 200 iterações em
  1 h 23 com 6 processos, ou seja cerca de 1,5 s por iteração nas instâncias de teste: **40
  rodadas a 200 iterações somam por volta de 3,3 h de CPU**, e a 740 iterações **por volta de
  12 h**. Com `--parallel 4`, aproximadamente 50 min e 3 h de parede. **Estimativa de ordem de
  grandeza**, extraída de média sobre dez elites e duas instâncias, não medida para a 137.
  *Origem: sessão de 2026-08-26, decisão D1; desbloqueado pela campanha e instrumentado em
  2026-09-07.*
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

  **Dependência criada em 2026-09-05 e AMARRADA POR TRAVA em 2026-09-06:** o parágrafo de
  limitações do artigo cita as **740 iterações**, as **sete atualizações** da distribuição e a
  fração de horizonte em regime uniforme (**14%**), os três derivados de `iters` e de
  `selecao_reativa_b`. Cinco declarações novas em
  [`verificar_consistencia_docs.py`](../scripts/verificar_consistencia_docs.py) conferem os três
  números, mais o período $B$ nos dois lugares em que o parágrafo o declara, contra
  `config/experimento.toml` e o `PARAMETROS_ALNS`. **Consequência prática: quando o `iters` for
  recalibrado, o verificador falha e nomeia as três linhas do artigo**, e a suíte acusa junto,
  porque o verificador roda em `tests/test_consistencia_docs.py`. Verificado por teste
  destrutivo: trocando `iters` para 900, as três divergências aparecem (740, 7 e 14 contra 900,
  9 e 11). O que sobra do item é só a medição do custo por iteração da configuração sintonizada,
  que depende da campanha.
  *Origem: contrapartida da D9; unidade resolvida em 2026-09-04, dependência do texto travada em
  2026-09-06, valor pendente da campanha.*
- [ ] **[BAIXA] Transportar para a dissertação as três limitações e o trabalho futuro do
  artigo.** **Todas já declaradas no artigo**, conferidas no texto em 2026-09-06; o que resta é
  transportar quando os capítulos 4 e 5 da dissertação saírem do esqueleto:

  1. **Tamanho do conjunto de sintonia** (decisão D5, declarada no artigo em 2026-09-04): duas
     instâncias reais repetidas em várias sementes medem robustez à **semente**, não
     generalização entre **instâncias**; compensa parcialmente a separação temporal entre
     sintonia e avaliação.
  2. **Tamanho do conjunto de avaliação** (decisão D7): duas instâncias, insuficiente para
     teste de significância agregado entre instâncias, razão pela qual os resultados são
     reportados por instância. A conclusão do artigo já prevê, como trabalho futuro, estender o
     conjunto de instâncias para substituir o reporte por instância pelo teste agregado.
     **Não afeta** o `testType = "friedman"` do racing, que opera sobre os pares (instância,
     semente) do treino: o `train.txt` declara 12 linhas, mas o irace **estende a sequência**
     além delas (`deterministic = FALSE`, `sampleInstances = TRUE`), e na campanha de 01/09 usou
     os IDs de instância 1 a 19.
  3. **Regime de operação da seleção reativa**, com os números do parágrafo de limitações, hoje
     protegidos pela trava do verificador (ver o item do `iters` da avaliação final).
  4. **A separação entre os dois esquemas de adaptação** (acrescentada aqui em 2026-09-06, quando
     se verificou que a redação já estava feita no artigo e só o transporte restava): o sinal
     (média da FO por operador, estilo GRASP reativo, **em uso**) contra a pontuação por evento
     discreto com média móvel exponencial (estilo Ropke e Pisinger, **presente no código e não
     usado**), e a memória reiniciada a cada bloco contra o decaimento exponencial. **Ao
     transportar, levar junto o comentário do fonte** que registra a condição exata no código
     (`pesos_rp_ativos = sel_reativa_d is None`, `alns.py:1894`; ramo inerte em `alns.py:2294`):
     ele existe para que a leitura isolada do código não sugira que os dois mecanismos atuam
     juntos.
  *Origem: decisões D5 e D7, sessão de 2026-08-26; declaradas no artigo em 2026-09-04 e
  2026-09-05; consolidadas em um item em 2026-09-06, quando se verificou que a parte de redação
  do artigo estava feita e só o transporte restava.*
- [ ] ⏸️ **[MÉDIA, AGUARDA ENVIO] Enviar à coordenação as três perguntas sobre a
  `ALG_20261`.** **Mensagem redigida em 2026-09-06 e com autoria, orientação e programa
  preenchidos na mesma data**, em
  [`mensagens_coordenacao_20260906.md`](mensagens_coordenacao_20260906.md), seção 1. As três
  perguntas: o noturno tem mesmo 2 horários por dia (três currículos saturam 100% do turno)?
  `REDESCOMP` tem mesmo 40 alunos, ou caberia em `lab2` (30)? As aulas fixas de `PROG1MAT` em
  (2,4) e (4,4) são imutáveis? Sem isso a instância não volta ao experimento. **O que falta é
  o envio**, e a resposta não depende do projeto: é o único item do backlog que rende em
  paralelo com todo o resto. Restam três lacunas na mensagem, todas de informação que o
  repositório não contém: o destinatário, o nome oficial do curso do noturno de Alegre (a
  instância traz só os códigos das disciplinas) e o contato de retorno, deixado em branco de
  propósito porque convém sair de endereço institucional.
  *Origem: sessão de 2026-08-26, decisão D6; mensagem redigida e assinada em 2026-09-06.*
- [ ] ⏸️ **[MÉDIA, AGUARDA ENVIO] `CC_20262`: enviar ao Departamento de Informática o pedido
  de salas e laboratórios.** **Mensagem redigida em 2026-09-06 e assinada na mesma data**, em
  [`mensagens_coordenacao_20260906.md`](mensagens_coordenacao_20260906.md), seção 2, com os
  três pontos bloqueantes (lista de salas com código e capacidade, exclusividade de uso, e
  quais disciplinas exigem laboratório) separados dos quatro que podem seguir com suposição
  declarada. As seções `SALAS:` e `LABS:` da instância têm apenas comentários
  `PENDENTE UFES`, e enquanto isso ela fica fora do experimento. Contexto completo em
  [`CC_20262_pendencias_ufes.md`](CC_20262_pendencias_ufes.md). Quando a resposta chegar, o
  teste `test_parse_instancia[CC_20262.txt]`, hoje `xfail`, volta a passar e a suíte acusa
  sozinha.
  *Origem: 2026-08-13; mensagem redigida em 2026-09-06.*
- [ ] ⏸️ **[ADIADO em 2026-08-13] Comparar os 3 modos de seleção de operadores**
  (`roleta_pesos` × `uniforme` × `selecao_reativa`) sob mesmo orçamento e mesmas sementes,
  com testes estatísticos e `uniforme` como baseline. **Fora do escopo atual**: protocolo,
  justificativa e passos de reativação preservados em
  [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md).
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 2).*
## 2. Redação e consistência com os pseudocódigos

- [ ] **[BAIXA] Conferir contra o PDF dos anais os números atribuídos a Ribeiro, Kampke e
  Mauri (2025)** na seção 4.1 da dissertação: $T_0 = 100$, $\beta = 0{,}9362$, $N_v = 500$,
  $T_{final} = 0{,}01$ e os seis parâmetros calibrados. Foram extraídos do PDF em 2026-09-02,
  conforme o comentário no `bibliografia.bib`, mas não foram reconferidos desde então, e o
  texto usa esses valores para sustentar a comparação de ordem de magnitude do número de
  aplicações de $\beta$. Atribuição de número a trabalho de terceiro não se sustenta em
  memória. **Fazer antes da defesa.**
  *Origem: conferência da compilação da dissertação, 2026-09-06.*

## 3. Melhorias no algoritmo

- [ ] ⏸️ **[ADIADO em 2026-09-06] Tornar `percentual_elite` reativo** no construtivo
  `fo_elite` (hoje é valor fixo), aplicando a mesma lógica reativa da seleção de operadores.
  **Reclassificado de `[MÉDIA]` para adiado**, porque o próprio texto do item já demonstrava
  que ele não é escopo atual e mantê-lo como item de média importância dava a impressão de
  trabalho pendente onde há decisão tomada. O mecanismo reativo precisa de média sobre várias
  construções, e o construtivo roda **uma vez por instância**: com uma observação não há média
  a reagir. Só faz sentido dentro de um multi-start, que muda o construtivo, quando a
  contribuição declarada da dissertação está no ALNS.
  **Critério para retomar:** existir multi-start no construtivo, ou seja, mais de uma
  construção por instância na mesma execução. Sem isso, o item não tem como ser implementado
  de forma que faça diferença, e o lugar dele é a seção de trabalhos futuros.
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 1); adiado em 2026-09-06.*
- [ ] **[BAIXA] Aleatorizar `k` por iteração, entre `[k_min, k_max]`.** Hoje o tamanho da
  destruição é determinístico dado o tamanho da solução:
  `k = min(|s|, max(minimo_destroy, round(|s| × fracao_destroy)))`
  (`timetable/solver/alns.py`, comentário na linha 2041). O irace sintoniza `minimo_destroy` e
  `fracao_destroy`, mas não há variabilidade de `k` dentro de uma rodada. Aleatorizar
  aumentaria a diversificação sem custo, ao preço de mais um parâmetro no espaço de busca, que
  hoje está em **9 parâmetros** (eram 8 até 04/09, quando `selecao_reativa_delta` voltou), o
  que levaria `maxExperiments = 2400` de 267 para 240 experimentos por parâmetro, ainda acima
  dos 200 da regra de bolso. **Decidir depois da campanha**, não antes: mexer no espaço de
  busca invalida a campanha em curso.
  *Origem: lista de julho do `alns.md`, migrada em 2026-09-03.*
- [ ] **[ALTA] Avaliação incremental da FO em `_custo_insercao_alns`.** **Medido em
  2026-09-05** com `tuning/irace/bin/profile_alns.py` na `VIX_20232`, 20 iterações, semente 42,
  `PYTHONHASHSEED=0`. O item anterior era "otimizar o `deepcopy`", a otimização mais citada nas
  notas antigas: **ela não tem efeito mensurável**, responde por **0,3%** do tempo (0,098 s em
  60.099 chamadas). O item fechou sem código, como previa, e o que a medição apontou está aqui.

  O reparo responde por **98,1%** do tempo da iteração, e o custo está na **reavaliação
  completa da grade**, não na cópia: são **12.839 chamadas de `avaliar_soft` em 20 iterações**,
  ou **642 avaliações completas da FO por iteração**. Tempo próprio, sobre 29,93 s totais:

  | Função | `tottime` | % | Chamadas |
  |---|---|---|---|
  | `sobrecarga_professor` (`evaluation/sobrecarga_professor.py:45`) | 6,64 s | **22,2%** | 12.839 |
  | `checar_hard` (`evaluation/avaliador.py:86`) | 2,76 s | 9,2% | 9.172 |
  | `compactacao_curriculo` | 2,58 s | 8,6% | 12.839 |
  | `janelas_professor_v3` | 2,58 s | 8,6% | 12.839 |
  | `estabilidade_horario` | 2,28 s | 7,6% | 12.839 |
  | `estabilidade_sala` | 1,30 s | 4,4% | 12.839 |

  As seis funções de avaliação somam **53%** do tempo. Dois caminhos, não excludentes: (a)
  cálculo de **delta** em vez de reavaliação completa em `_custo_insercao_alns` (`alns.py:608`),
  que é o ganho estrutural; (b) otimizar `sobrecarga_professor`, que sozinha vale 22% e é a
  função soft mais cara.

  **Por que subiu para `[ALTA]`:** a velocidade do solver é o teto de todo o resto. É ela que
  fixa o orçamento por avaliação, que por sua vez impede a seleção reativa de operar no regime
  sintonizado e faz a campanha custar 73 h. **Ressalva do método:** 20 iterações numa instância
  medem a **distribuição relativa** do tempo, que estabiliza rápido, não o custo absoluto;
  repetir na `ALG_20232` antes de otimizar, porque ela tem só o turno noturno e o perfil pode
  diferir.
  *Origem: item do `deepcopy`, medido e reclassificado em 2026-09-05.*
- [ ] **[BAIXA] Reparos soft-específicos restantes:** `estabilidade_horario_repair` e
  `estabilidade_sala_repair`.
  **Ressalva registrada:** são as softs de menor peso (na linha `PESOS:` da `ALG_20232` os
  dois menores valem 5, contra 50, 100 e 1000 dos demais) e a estabilidade de sala já é
  parcialmente coberta pelo estágio 2 dos reparos `2stage`. Decidir **depois** da análise de
  sensibilidade: adicionar o 12º e o 13º reparo antes de saber se os 11 atuais se pagam é
  aumentar o portfólio com operadores de peso baixo.

  **Argumento acrescentado em 2026-09-05, que reforça a espera.** O tamanho do portfólio não é
  só questão de parcimônia: a seleção reativa exige $I \ge S \cdot m \cdot P$ iterações com
  $P = \max(|D|, |R|)$, e hoje $P = 16$ pela destruição. Subir os reparos de 11 para 13 não
  muda o $P$ agora, mas **inverte a ordem se a triagem cortar a destruição**: com a destruição
  em 8 e os reparos em 13, o $P$ passaria a ser 13 pelos reparos, e a exigência de orçamento
  subiria de 200 para 325 iterações. Acrescentar reparo antes de cortar é comprar orçamento de
  campanha para operadores de peso 5.
  *Origem: CONTINUACAO §5 item 1; argumento do portfólio em 2026-09-05.*

## 4. Higiene e versionamento

