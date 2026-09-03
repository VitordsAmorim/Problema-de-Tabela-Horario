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

Fixado para evitar que as pendências abaixo sejam lidas fora de contexto:

- **Método único:** a versão-base roda **só** com `SELECAO_OPERADOR = "selecao_reativa"`.
  `roleta_pesos` e `uniforme` permanecem no código, mas **não são executados nem
  sintonizados**.
- **irace:** campanha de um único modo; `selecao_operador` está fora do espaço de busca.
- **Espaço de busca:** **8 parâmetros** (era 13 até 31/08). As features que a versão-base
  declara desligadas não são grau de liberdade do tuning: limite de destruição decrescente e
  penalidade adaptativa são fixados em 0 pelo `target-runner`; em 2026-09-01 saíram
  `selecao_reativa_b`, `selecao_reativa_delta`, `temperatura_inicial_modo` e
  `temperatura_inicial`; em 2026-09-02 (D9) saíram `taxa_resfriamento` e
  `temperatura_minima`, substituídos por `razao_declinio`, do qual os dois são derivados
  pelo orçamento. Nenhum parâmetro condicional: as 8 declarações são exercitadas em todas as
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

1. `medir_snr.py`, ~2,5 h. **É o item que pode invalidar o desenho da campanha**, então vem
   primeiro: se o SNR não crescer com o horizonte, as 200 iterações por avaliação respondem a
   pergunta errada e não há razão para disparar 73 h.
2. Vazão `parallel = 6` contra `parallel = 4`, com `medir_paralelismo.py`. Redimensiona a
   parede; não bloqueia o desenho.
3. **Resolver o conflito de `parallel` entre o `scenario.txt` e os launchers**, junto com o
   item 2. Sem isso a campanha roda com 4 processos mesmo com o cenário pedindo 6.
4. Solução inicial inviável na fase de teste: rodar as 10 sementes de `ALG_20241` com o
   `default` e conferir `hard_ok`, ~15 min. Pode encerrar a questão sem alterar a função de
   custo.

**Bloco 4: enxugar o portfólio.**

5. Triagem de sensibilidade, 0,7 h de parede, **só nas instâncias de treino**.

**Bloco 5: campanha.**

6. Campanha do irace com os parâmetros do §0. ~73 h, três dias de máquina. Depende de 1, 2,
   3 e 5.
7. Conferir o `avisos_orcamento.log` ao fim. Qualquer linha invalida a comparabilidade entre
   avaliações.
8. `aplicar_config.py` → `config/experimento_tuned_alns_proposto.toml`, que **não é
   versionado** (`.gitignore:79`) e deve ser regenerado após cada campanha.

**Bloco 6: resultado.**

9. Validação de transferência, `default` contra sintonizado. Depende de 6.
10. Medição definitiva de sensibilidade sobre a configuração sintonizada, 11,7 h de parede.
    Depende de 6.
11. Tabela final por instância (média, desvio, melhor, pior, gap). Teste agregado declarado
    como trabalho futuro, decisão D7.

## 1. Avaliação experimental

- [ ] **[ALTA] Medir o SNR real do ALNS, em dois horizontes.** Script pronto:
  `tuning/irace/bin/medir_snr.py`. **Rodar ANTES das ~73 h da campanha**, porque é ela que
  valida a hipótese sobre a qual o orçamento de 200 iterações foi decidido.

  ```
  python tuning/irace/bin/medir_snr.py --parallel 6
  ```

  Decompõe a FO em `configuração + semente + resíduo` e reporta
  `SNR = sigma_config / sigma_residuo`, que é a mesma razão do eixo do piloto sintético,
  portanto comparável à curva dele: SNR ≥ 0,5 o racing elimina, SNR = 0,25 ele colapsa.
  Protocolo idêntico ao do `target_runner`, com um único `rng` alimentando construtivo e ALNS,
  de modo que todas as configurações de uma semente partem da mesma solução inicial.

  Padrão: 3 configurações contrastantes, 5 sementes, 2 instâncias de treino, horizontes 100 e
  400. Custo estimado sobre os custos relativos medidos em 02/09 (frio 0,18x, default 1x,
  quente 2,33x): **~2,5 h com `parallel = 6`**. A variante `--horizontes 100,200` custa ~1,5 h
  mas dá contraste menor para detectar tendência. Não há teto de tempo aqui, de propósito:
  medição truncada não serve, e a avaliação mais cara (canto quente em 400 iterações) deve
  levar cerca de 50 min.

  **Como decidir com o resultado.** Se o SNR crescer com o horizonte, o orçamento de 200
  iterações está justificado e o gargalo passa a ser a velocidade do solver, ou seja o
  profiling. Se não crescer, as ~73 h respondem a pergunta errada e o problema está na função
  objetivo ou no portfólio de operadores.

  **Viés declarado no próprio script:** as 3 configurações são os dois cantos extremos mais o
  default, não uma amostra do espaço, o que superestima o sinal. SNR baixo é conclusão segura;
  SNR alto exige confirmar com amostra aleatória.

  *Origem: piloto de calibração, `CHANGELOG.md` de 2026-09-03. Script validado de ponta a
  ponta em 03/09 com horizonte curto.*
- [ ] **[ALTA] Resolver o conflito de `parallel` entre o `scenario.txt` e os launchers.**
  **Defeito encontrado em 2026-09-03, antes de a campanha rodar.** O
  `scenarios/alns_proposto/scenario.txt` declara `parallel = 6` na linha 323, mas os dois
  launchers passam `--parallel` **sempre** na linha de comando, com default **4**
  (`bin/run_irace.ps1` linha 54 e linha 285; `bin/run_irace.sh` linha 37 e linha 137), e no
  irace a linha de comando sobrepõe o arquivo de cenário. Consequência: o comando
  documentado, `.\tuning\irace\bin\run_irace.ps1 alns_proposto`, roda a campanha com
  **4 processos**, não 6, e o `manifesto.txt` registra 4, então o defeito não é silencioso,
  só não é visível antes de rodar. As 73 h de parede foram calculadas sobre 316 s por
  avaliação medidos num log com `parallel = 6`, portanto a parede com 4 é outra.
  Duas saídas: (a) **o launcher só passa `--parallel` quando o valor for informado**,
  deixando o `scenario.txt` como fonte de verdade, que é o mesmo princípio já adotado para o
  `maxExperiments` (sobreposição por linha de comando, arquivo intocado); (b) alinhar o
  default dos dois launchers em 6. **Recomendação: (a)**, porque (b) deixa dois lugares para
  manter em sincronia e o próximo ajuste de `parallel` volta a divergir. Resolver **antes**
  de disparar a campanha, e resolver junto com o item de vazão: é ele que diz se 6 é melhor
  que 4 nesta máquina, que tem 2 núcleos P e 8 E.
  *Origem: auditoria da documentação em 2026-09-03.*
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
  do que registrei em 02/09. **O que ainda falta medir, e o que já não depende disso.** `maxExperiments = 2400` e o teto
  de 2400 s já foram fixados em 03/09 sobre os 316 s medidos, então a medição não é mais
  pré-requisito deles. Ela decide duas coisas: se `parallel = 6` de fato entrega mais
  avaliações por hora do que `parallel = 4` nesta máquina, que tem **2 núcleos P e 8 E**, e
  qual é a parede real das 73 h. Script pronto: `tuning/irace/bin/medir_paralelismo.py`.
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
- [ ] **[ALTA] Rodar a triagem de sensibilidade e decidir os cortes.** O harness já existe
  (`scripts/sensibilidade_operadores.py`, criado em 26/08 e validado em smoke test). Falta
  executar e ler o resultado:

      python scripts/sensibilidade_operadores.py --modo triagem --processos 4

  60 s por rodada, 3 sementes, **só as 2 instâncias de treino**: 168 rodadas, 2,8 h de CPU,
  cerca de 0,7 h de parede em 4 processos. Sai um `resumo.csv` ordenado por contribuição,
  com delta pareado por operador. Critério de corte a aplicar: delta médio próximo de zero
  **e** número baixo de pares em que a remoção piorou.

  Depois disso: (a) campanha do irace sobre o portfólio enxuto; (b) medição definitiva com
  `--modo definitiva` sobre a configuração sintonizada (300 s, 5 sementes, as 4 instâncias:
  560 rodadas, 46,7 h de CPU, 11,7 h de parede), que é a que vai para a dissertação e
  responde PP1.

  **A triagem usa só o treino** porque ela *altera o algoritmo*: decidir a remoção olhando
  o desempenho no teste faria o conjunto de teste influenciar o desenho do método, a mesma
  contaminação que a regra "instâncias do tuning não entram na avaliação final" evita.

  Nota: o conjunto de operadores **não** faz parte do `parameters.txt`, então cortar
  operador não reduz os 8 parâmetros nem o `maxExperiments`; o ganho é o portfólio menos
  diluído para a seleção reativa.
  *Origem: sessão de 2026-08-25, decisão D8.*
- [ ] **[ALTA] Validar a transferência da configuração sintonizada.** O tuning roda a **200 iterações**
  por avaliação, com teto de 2400 s, e a avaliação final a 20 min. Ao fim da campanha, comparar `default` ×
  `sintonizado` **a 20 min**, 10 sementes, por Wilcoxon pareado, nas 2 instâncias de teste
  (40 rodadas, 13,3 h de CPU, 3,3 h de parede em 4 processos). Se o sintonizado não vencer,
  o resultado é reportável: significa que os parâmetros ótimos dependem do orçamento.
  *Origem: sessão de 2026-08-26, decisão D1.*
- [ ] **[ALTA] Definir a unidade de orçamento da validação de transferência, por causa da
  D9.** `razao_declinio` deriva `beta = rho^(1/I)` do orçamento em **iterações**. Se a
  validação rodar com orçamento de **tempo** (os 20 min do item acima), `I` é apenas o
  limite nominal `iters` da config e a rodada pode não cumpri-lo: β sairia de um horizonte
  que não se realiza e o declínio ficaria truncado, ou seja o cronograma medido não é o
  cronograma sintonizado. Duas saídas: (a) rodar a validação com orçamento em iterações,
  medindo antes quantas iterações caberiam em 20 min por instância, o que preserva a
  derivação e mantém a comparação pareada; (b) manter tempo e declarar que, nessa rodada, o
  declínio é parcial, o que enfraquece a leitura do resultado. **Recomendação: (a)**, porque
  a unidade em iterações já foi adotada em 2026-09-01 justamente para tirar o escalonador do
  meio da medição, e mudar de unidade entre sintonia e avaliação reintroduz o problema.
  Note que este item **não** é criado pela D9: a invariância ao horizonte do `rho` é o que
  torna a transferência possível de argumentar; com um β absoluto o descasamento existiria e
  seria pior, apenas invisível.
  *Origem: contrapartida declarada da decisão D9, `CHANGELOG.md` de 2026-09-02.*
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
- [ ] **[MÉDIA] Aposentar a `tuning/irace/PARAMETROS_IRACE.xlsx`.** A planilha existe no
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

  | Arquivo | Data | Regra que o ignora | Espaço que descreve |
  |---|---|---|---|
  | `tuning/irace/PARAMETROS_IRACE.xlsx` | 12/08 | `*.xlsx` (linha 82) | 13 parâmetros |
  | `docs/parametros_espaco_busca_alns_proposto_20260901.xlsx` | 01/09 | `*.xlsx` (linha 82) | 9 parâmetros, antes da D9 |
  | `docs/irace_fluxograma_parametros_2026-08-25*.pdf` (3 versões) | 25/08 | `*.pdf` (linha 84) | 13 parâmetros |

  Nenhuma descreve os 8 vigentes. As figuras em `docs/figuras_irace/` (8 PDFs) estão na mesma
  situação. **Recomendação:** manter o `parameters.txt` como fonte única, apagar as duas
  planilhas, e para as figuras decidir caso a caso: as que ilustram o **mecanismo** do irace
  (ciclo de iterações, matriz do racing, eliminação) não vencem e valem versionar com
  `git add -f`; as que listam **valores de parâmetros** vencem a cada mudança do espaço e
  devem ser regeradas no momento do uso.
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
