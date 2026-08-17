# Registro de Decisões do Projeto

Histórico de decisões metodológicas, escolhas de modelagem e resultados
relevantes para a dissertação (PPGI/UFES).

> **Convenção:** cada entrada registra o *porquê* da decisão, não apenas
> o *o quê*. Isso distingue este arquivo do git log e o torna material
> direto para a escrita da dissertação.

---

## Estado atual do projeto (maio 2025)

### Instâncias utilizadas

| Instância    | Cursos | Aulas | Salas | Profs | Currículos | Slots |
|---|---|---|---|---|---|---|
| toy\_UFES    | 5      | 16    | 3     | 5     | 2          | 60    |
| ALG\_20232   | 50     | 94    | 3     | 24    | 9          | 30    |
| ALG\_20241   | 43     | 79    | 2     | 21    | 8          | 30    |
| VIX\_20232   | 33     | 65    | 8     | 19    | 9          | 35    |
| VIX\_20241   | 38     | 79    | 8     | 23    | 8          | 35    |

ALG: campus Alegre, semestres 2023/2 e 2024/1 — turno noturno (5 dias × 6 períodos).
VIX: Centro Tecnológico em Vitória, semestres 2023/2 e 2024/1 — matutino + noturno (5 dias × 7 períodos).

### Pipeline implementado

```
Parsing → Construtivos (C1–C4 × V1–V3) → Reparo (cadeia de ejeção) → ALNS → Exportações
```

- **Construtivos:** 4 variantes × 3 formulações de janelas = 12 configurações por instância.
- **ALNS:** roda sobre o melhor par global (modo `"unico"`). Parâmetros em `solver/config.py`.
- **Exportações por instância:** `melhor_construtivo/` e `pos_alns/` com PDFs, XLSX e comparativo.

---

## Decisões metodológicas

### Heurísticas construtivas — quatro variantes

**Decisão (2025-03):** implementar quatro variantes do mesmo esqueleto MRV dinâmico,
diferindo apenas no critério de escolha de candidatos.

| ID | Nome       | Critério                                    | Tipo           |
|----|------------|---------------------------------------------|----------------|
| C1 | Guloso     | Menor impacto estimado nos vizinhos (LCV)   | Determinístico |
| C2 | Aleatório  | Sorteio uniforme entre candidatos viáveis   | Estocástico    |
| C3 | FO Gulosa  | Menor impacto real na FO (avaliação incremental + rollback) | Determinístico |
| C4 | FO Elite   | Sorteio uniforme dentro do top-α por FO     | Estocástico    |

**Justificativa:** a progressão C1→C3 permite isolar o efeito de usar avaliação
direta da FO vs. proxy LCV. C2 e C4 introduzem estocasticidade para análise de
variabilidade e uso futuro em multi-start.

**Resultado observado:** C3 domina em todas as instâncias. Maior ganho relativo:
−98,2 % em ALG\_20241 vs. C1. Custo: máx. ~2,7 s por instância (aceitável).
C4 fica próximo de C3 e é candidato para diversificação em multi-start.

---

### Janelas do professor — variantes V1, V2, V3

**Decisão (2025-04):** manter três formulações em paralelo para comparação experimental.

- **V1** (gap clássico): `penalidade = max(0, (e − s) − (n_aulas − 1))`.
  Penaliza buracos internos ao bloco de aulas do dia.
- **V2** (aulas isoladas — todos os dias): conta períodos sem vizinho imediato.
  Penaliza inclusive dias com aula única (intrinsecamente isolada).
- **V3** (aulas isoladas — isenta dia único): idêntica a V2, mas dias com
  exatamente uma aula recebem penalidade zero.

**Justificativa da V3:** um professor com uma única aula num dia não tem como
evitar o isolamento — penalizá-lo é injusto e distorce a FO. V3 é
semanticamente mais defensável e empiricamente competitiva.

**Resultado observado:** V2 produz FO sistematicamente maior que V1 e V3 em todas
as instâncias. V3 iguala ou supera V1 em 13 das 20 configurações avaliadas.
**Recomendação para trabalhos futuros:** usar V3 como formulação padrão.

---

### Reparo por cadeia de ejeção — profundidade ilimitada

**Decisão (2025-03):** usar `δ_max = ∞` (sem limite de profundidade) como padrão.

**Justificativa:** o custo por cadeia é baixo nas instâncias testadas (até 94 aulas).
Limitar arbitrariamente (ex.: δ_max = 20) piora a taxa de alocação sem ganho
mensurável de tempo. O parâmetro continua configurável em `solver/config.py`
para instâncias maiores no futuro.

**Resultado observado:** a cadeia de ejeção resolve 100 % das falhas do MRV em
toy\_UFES, ALG\_20232 e ALG\_20241. Em VIX\_20232 e VIX\_20241, 4 e 6 aulas
permanecem não alocadas em *todas* as configurações testadas — indicando
inviabilidade estrutural (aulas fixas + indisponibilidades criam subdomínios
mutuamente conflitantes que excedem reparos locais).

**Atualização (2026-07):** a inviabilidade das VIX foi diagnosticada como **erro
de dados**, não do algoritmo — ver entrada dedicada abaixo. Após correção nos
arquivos de instância, ambas ficaram viáveis (0 aulas não-alocadas).

---

### Correção da inviabilidade das instâncias VIX (2026-07)

**Contexto:** VIX_20232 e VIX_20241 permaneciam com 4 e 6 aulas não-alocadas em
toda configuração. A análise (`docs/analises.md (seção Conflito VIX)`) separou os 10
choques hard em dois grupos: **8 artefatos de modelagem** (professor de
departamento) e **2 erros de dado real** (sala duplicada). Nenhum indicava
limitação do método.

**Decisão (confirmada com os professores):**

1. **Professores sintéticos por disciplina.** Os placeholders de departamento
   (`DPTMAT`, `DPTELE`, `DPTFIS`, `DPTSTA`, `DPSEST`) representavam o
   *departamento*, não um docente específico — mas a RFt2 os tratava como um
   único professor, ligando disciplinas distintas. Cada disciplina passou a ter
   um docente **único e rastreável** (`DPTMAT_prof_01`, `DPTMAT_prof_02`, …),
   numerado por departamento na ordem do arquivo (11 disciplinas em VIX_20232, 16
   em VIX_20241). Alterado só o campo de professor na seção `CURSOS:`.
2. **Sala201 (VIX_20232).** `ALGLIN` e `CELE2` estavam fixadas na mesma sala e
   horário (dupla reserva real). Removida a **fixação de sala** das 4 entradas em
   conflito em `AULAS_FIXAS:` (mantido o horário); o solver escolhe a sala.

**Justificativa:** ambas as correções agem sobre os *dados*, preservando o
modelo e o algoritmo. A opção (1) remove um artefato que mascarava a qualidade do
método nessas instâncias; a (2) corrige um conflito genuíno de aula-fixa.
Alternativas descartadas: relaxar RFt2/RFt5 no solver (mudaria a formulação para
todas as instâncias) ou reportar como inviável (legítimo, mas perde-se avaliação
nessas duas instâncias).

**Resultado:** VIX_20232 → **65/65** aulas alocadas, `hard_ok=True`;
VIX_20241 → **79/79**, `hard_ok=True`. As instâncias ALG/toy não usam placeholders
e não foram tocadas. Instâncias corrigidas versionadas no repositório.

---

### ALNS — modo de execução "unico"

**Decisão (2025-05):** das três opções (`"todos"`, `"focado"`, `"unico"`), adotar
`"unico"` como padrão durante o desenvolvimento.

| Modo      | Rodadas ALNS por instância | Critério de seleção                          |
|-----------|---------------------------|----------------------------------------------|
| `todos`   | 12 (todos os pares C×V)   | —                                            |
| `focado`  | 3 (melhor C por variante)  | hard\_ok → menos não-alocadas → menor FO     |
| `unico`   | 1 (melhor par global)     | hard\_ok → menos não-alocadas → menor FO     |

**Justificativa:** com `tempo_max_s = 1200 s` por rodada ALNS, rodar no modo
`"todos"` levaria até 12 × 20 min = 4 h por instância — inviável em
desenvolvimento iterativo. O modo `"unico"` testa o ganho do ALNS sobre a
melhor solução disponível em tempo razoável. Migrar para `"focado"` ou `"todos"`
na fase de experimentos finais.

---

### ALNS — operadores e referência bibliográfica

**Decisão (2025-04):** implementar os operadores de Kiefer et al. (2017)
como referência, estendendo com operadores próprios.

- **Artigo base:** Kiefer, A., Hartl, R. F., Schnell, A. (2017). *Adaptive large
  neighborhood search for the curriculum-based course timetabling problem.*
  Annals of Operations Research, 252(2), 255–282.
- **Operadores do artigo:** 10 destroy + 8 repair.
- **Implementação atual:** 17 destroy + 9 repair (extensões próprias).
- **Critério de aceitação:** Simulated Annealing com resfriamento geométrico
  (temperatura inicial em modo `"auto"`: T₀ calculada para aceitar piora de 5 %
  com probabilidade 0,5).
- **Atualização de pesos:** esquema Ropke & Pisinger (2006) com segmentos de
  100 iterações.

---

### ALNS — reparos soft-específicos (nicho não coberto pelos genéricos)

**Decisão (2026-07):** adicionar reparos *dirigidos a uma única soft*, no
subpacote `timetable/solver/reparos/`, espelhando os destrutivos dedicados.

- **Motivo:** os 9 reparos genéricos (greedy / best_insertion / regret / 2-stage,
  com/sem ruído) escolhem a posição de reinserção pela **FO inteira**. Nenhum
  deles otimiza diretamente uma soft individual. Restrições soft de peso alto
  ficavam sem um operador de reparo dedicado — o oposto dos destrutivos, que já
  tinham operadores por soft.
- **Mecânica (compartilhada, `_repair_por_soft`):** entre as posições
  **hard-viáveis** de cada aula pendente, escolhe a de menor custo ponderado da
  soft-alvo; empate resolvido pela FO total. Aulas mais difíceis (menos posições
  viáveis) primeiro. Utilitários de candidatura/ordenação injetados por parâmetro
  para evitar dependência circular com `alns.py`.
- **Operadores (4 no total):** `sobrecarga_professor_repair` e
  `compactacao_curriculo_repair` (~2026-07, 1ª leva); `janelas_professor_repair`
  (soft `janelas_professor`, peso 50) e `optativas_turno_repair` (soft
  `optativas_turno`, peso 100) (~2026-07, 2ª leva). Portfólio de reparos: 9
  genéricos + 4 soft-específicos = **13 ativos**.
- **Parcimônia:** só se cria um reparo soft-específico quando *nenhum* outro
  reparo tem o mesmo objetivo (os genéricos são todos por-FO). As softs de menor
  peso (`estabilidade_horario`, `estabilidade_sala`, peso 5) ficam de fora por ora
  — a de sala já é parcialmente coberta pelo estágio 2 do 2-stage.

---

### ALNS — análise de sensibilidade arquivada (implementação paralela)

**Decisão (2026-07):** mover a análise de sensibilidade (`scripts/sensibilidade_alns.py`)
e o subpacote `timetable/solver/alns_kiefer/` para `legacy/analise_sensibilidade/`,
desplugando-os do código principal.

- **Motivo:** o `alns_kiefer` era uma implementação **paralela** do ALNS, distinta
  da de produção (`timetable/solver/alns.py`, 16 destrutivos + 13 reparos). A
  sensibilidade rodava sobre ela — mediria a contribuição de operadores/features de
  um algoritmo diferente do que gera os resultados principais (inconsistência
  metodológica), além de usar `variante_janelas="v1"` e pesos soft de *fallback*
  diferentes.
- **Efeito:** o pipeline de produção não muda (nunca importou `alns_kiefer`); só o
  script de sensibilidade dependia dele.
- **Retomada:** ao refazer a sensibilidade, rodar sobre `alns_search` de produção.
  Importância e protocolo em `docs/analises.md (seção análise de sensibilidade)`; mapa de tradução
  em `legacy/analise_sensibilidade/README.md`.

---

### ALNS — variante "atual" renomeada para "proposto"

**Decisão (2026-07):** renomear a variante de ALNS `"atual"` para `"proposto"`.

- **Motivo:** `"atual"` (e o rótulo "features Kiefer") superdimensionava a fidelidade
  ao artigo de Kiefer et al. (2017). A implementação de produção é fortemente
  **adaptada/estendida** (operadores dedicados a turnos e às softs próprias do
  CB-CTT, 16 destrutivos + 13 reparos, 3 modos de seleção). A réplica *fiel* ao
  método virou o `alns_kiefer` arquivado; então o de produção é o **ALNS proposto**.
- **Escopo:** `cli.py` (valor default + validação + print), `experiments/runner.py`
  (seletor, guarda `av=="proposto"`, colunas `proposto_*` do comparativo "ambos"),
  `utils/comparativo_alns_exporter.py` (colunas/rótulos/vencedor), `config.py` e docs.
- **Compatibilidade:** `"atual"` é aceito como **alias** e normalizado para
  `"proposto"` na entrada — configs/notebooks antigos não quebram.

---

### Terminologia — período / horário / timeslot (alinhamento com professores/artigo)

**Decisão (2026-07):** alinhar a nomenclatura do código à terminologia dos
professores da UFES e do artigo (ITC/ERI-ES):

- **horário** = índice do horário dentro do dia (0..N-1); antes chamado `periodo`.
- **período** = par `(dia, horário)` ("segunda às 10h"); é a classe antes chamada `Slot`.
- **timeslot** = período + sala; é a classe antes chamada `OpcaoAlocacao`.

Renomes no **modelo de domínio central**: `Slot`→`Periodo` (campo `.periodo`→`.horario`),
`OpcaoAlocacao`→`Timeslot` (campo `.slot`→`.periodo`), `Alocacao.slot`→`.periodo`,
`AulaFixa.periodo`/`Indisponibilidade.periodo`→`.horario`, `Problema.periodos_por_dia`→
`horarios_por_dia`. O rótulo dos arquivos de instância virou `Horarios_por_dia:`
(o parser aceita o antigo `Periodos_por_dia:` por compatibilidade).

- **Limpeza total concluída:** os aliases de compatibilidade foram **removidos** e
  todos os ~190 pontos de acesso migrados para os nomes canônicos, via codemod com
  regex de **fronteira de palavra** (não colide com `TimeSlot` nem `.periodo_inicio`)
  + ajustes pontuais. Os structs de visualização (`AlocacaoSnapshot`,
  `CandidatoEscolhido`) também passaram a usar `horario`.
- **Validação:** executado ponta a ponta no `toy_UFES` — construtivo (16 aulas,
  hard_ok=True) + ALNS + `python -m timetable.cli` completo, com resultado numérico
  **idêntico** ao pré-refatoração (FO 6→5). Nenhum nome antigo ou alias remanescente.
- **Passada cosmética concluída:** variáveis locais e parâmetros de função também
  foram migrados (`slot`→`periodo` para os que guardam um `Periodo`; `periodo`→`horario`
  para índices de horário), a chave do dump JSON de debug virou `"horario"`, e os
  docstrings/comentários de compatibilidade (agora obsoletos) foram removidos. Só resta
  rodar `black timetable` no Windows para normalizar linhas em branco (o sandbox não
  tem black). Validado de novo ponta a ponta (construtivo + ALNS + CLI completo, FO 6→5).

---

### Refatoração estrutural — modelos, configuração externa, interface de solver e testes

**Decisão (2026-07-15):** consolidar a arquitetura em uma passada única:
modelo de domínio próprio, configuração externalizada em TOML, interface comum
de solver e suíte de testes de regressão.

1. **Modelo de domínio extraído do parser.** As dataclasses `Problema`, `Curso`,
   `Sala`, `Laboratorio`, `Turno`, `Curriculo`, `AulaFixa` e `Indisponibilidade`
   agora vivem em `timetable/models/problema.py` (junto de `models/aula.py`).
   `timetable/parsing/parser_ctt.py` contém **apenas** o parser `load_ctt()` e
   faz re-export de compatibilidade das classes (imports antigos não quebram).
   `timetable/models/instance.py` (código morto) foi removido. Novos parsers de
   formato devem produzir um `Problema` de `timetable.models.problema`.
2. **Janelas v1/v2 arquivadas.** As variantes v1/v2 da soft `janelas_professor`
   foram movidas para `legacy/evaluation_janelas/`; só a **v3** existe em
   produção (`_VARIANTES_JANELAS` no avaliador contém só `"v3"`, default `"v3"`).
3. **Configuração externalizada.** `config/experimento.toml` (versionado)
   substitui as constantes hardcoded do topo do `cli.py`. Precedência:
   defaults do código < TOML < argumentos de CLI. Novos args:
   `--config PATH`, `--instancia PATH` (repetível), `--construtivos a,b`,
   `--alns-variante {proposto,sbpo,ambos,nenhum}`,
   `--alns-modo {todos,focado,unico}`; mantidos `--seed`, `--elite`,
   `--visualizar-construcao`, `--log-level` e a instância posicional. As tabelas
   `[parametros.alns]`, `[parametros.alns_sbpo]` e `[parametros.tabu]` fazem
   override **parcial** dos dicts de `timetable/solver/config.py`. Loader:
   `timetable/experiments/config_io.py` (tomllib/tomli; chave desconhecida =
   erro com a lista das válidas). Dependência condicional: `tomli>=2.0` para
   Python < 3.11.
4. **Interface comum de solver.** `timetable/solver/base.py` define
   `ResultadoSolver` e o registro `SOLVERS = {"alns_proposto", "alns_sbpo",
   "tabu"}` com adaptadores de assinatura uniforme
   `(sol, ctx, *, params, rng, **extras)`. `timetable/experiments/pipeline.py`
   define `ContextoPipeline` e `montar_contexto()` — a montagem canônica
   (parse → expandir_aulas → domínios → cache hard → Avaliador), com
   `PESOS_SOFT_PADRAO` centralizado. O runner usa o registro (sem branches por
   string); um n
---

### Operadores de reparo 2-stage — remoção das variantes *mean* e ativação do estágio 2

**Decisão (2026-07-15):** após auditoria do código contra Kiefer et al. (2017,
Ann Oper Res 252, Seções 3.3.1–3.3.2), corrigir os operadores 2-stage em duas
frentes:

1. **Operadores `2stage_mean_repair` e `2stage_mean_noise_repair` REMOVIDOS**
   (roleta passa de 13 para 11 reparos). *Motivo:* no CB-CTT do artigo, a
   diferença entre as variantes *best* e *mean* está exclusivamente na
   estimativa da **penalidade de capacidade de sala**, que lá é restrição
   *soft* (best: aula com x-ésimo maior nº de alunos recebe a x-ésima maior
   sala; mean: limite tolerante η·u·Σp por período). Na formulação COMP-UFES,
   capacidade é restrição **HARD** — a penalidade que diferencia os dois
   operadores não existe na FO. A implementação anterior aproximava o *mean*
   dividindo todos os custos por η=1,3, o que **não altera o argmin**: sem
   ruído, o operador era comportamentalmente idêntico ao *best* (dois
   operadores redundantes na roleta, diluindo as estatísticas de seleção
   adaptativa). Sem contraparte teórica, optou-se por remover em vez de
   inventar um "falso mean". O parâmetro `repair_eta` foi removido de
   `PARAMETROS_ALNS` e da assinatura de `alns_search`.

2. **Estágio 2 dos operadores 2-stage ATIVADO** (`2stage_best_repair` e
   `2stage_best_noise_repair`). O código calculava a melhor troca de sala
   pós-inserção (mesmo dia/horário) mas **não a aplicava** — dois bugs
   combinados: (a) a variável `melhor_alt` era descartada ao fim do loop;
   (b) a checagem hard das alternativas rodava com a própria aula ainda
   alocada, gerando autoconflito de professor/currículo que descartava toda
   alternativa. Corrigidos ambos: a checagem ocorre com a aula desalocada e a
   melhor troca é efetivada quando reduz a FO. É o análogo, nesta formulação,
   do segundo estágio de atribuição de salas do artigo (aqui período+sala são
   atribuídos juntos no estágio 1 por causa das hard de capacidade/sala).

**Impacto no oráculo de regressão:** toy_UFES, seed 42, PYTHONHASHSEED=0 —
FO best permanece **5.0** (ótimo da instância); convergência mais rápida:
**143 → 109 iterações**. Construtivo guloso inalterado (FO 26.0, seed 7).
Testes atualizados em `tests/test_regressao_fo.py` e
`tests/test_solver_interface.py`.

### Escopo da versão-base — método único, campanha única (2026-08-13)

**Decisão.** A **seleção reativa de operadores** é o método da versão-base da
dissertação, e a versão-base trabalha **só com ela**. `roleta_pesos` e
`uniforme` permanecem implementados e cobertos por testes, mas **não serão
executados nem sintonizados** por enquanto.

**Por quê.** A decisão técnica já tinha sido tomada em 2026-08-12
(`SELECAO_OPERADOR = "selecao_reativa"`), mas parte da documentação continuava
descrevendo `roleta_pesos` como padrão — `README.md`, `docs/alns.md`,
`docs/CONTINUACAO_PROJETO.md`, `docs/roteiro_dissertacao.md`,
`scripts/gerar_catalogo_alns.py` e o docstring de
`timetable/solver/selecao/__init__.py`. Uma contradição entre o código e o texto
é exatamente o tipo de coisa que reaparece como pergunta na banca; a passada de
hoje eliminou a divergência. **Nenhum comportamento do solver mudou** — as
alterações são de documentação, docstrings e comentários.

**Consequências registradas:**

1. **irace com um único modo.** `selecao_operador` fica fora do espaço de busca
   (já estava, via `target-runner`); a decisão passa de "a decidir" a fechada em
   `docs/divergencias_codigo_vs_pseudocodigo.md`. O irace sintoniza os
   parâmetros de um algoritmo fixo — não escolhe o método.
2. **Comparativo dos 3 modos: ADIADO.** O protocolo (mesmo tempo, mesmas
   sementes, `uniforme` como baseline, Friedman + pós-teste, uma campanha irace
   por modo se houver tuning) foi preservado em
   `docs/comparacao_modos_selecao.md` para poder ser retomado sem redesenho.
   Motivo do adiamento: escopo — não é falta de mérito do experimento.
3. **Orçamento de tempo ainda em aberto.** O `tempo_max_s` baixo em uso
   (60 s/rodada no irace) é **provisório**, só para validar o encanamento. O
   valor oficial será definido depois, ciente de que ALG_20232 bateu o teto de
   1200 s e ALG_20241 usou 740 s na rodada completa.
4. **CC_20262 fora do experimento** enquanto a instância estiver em construção
   (bloqueada pelo dado de salas/laboratórios). Experimentos sobre as 5
   instâncias do COMP-UFES.

### Higiene — PDF didático aposentado e fim de linha normalizado (2026-08-13)

**1. `scripts/gerar_pdf_alns.py` → `legacy/gerar_pdf_alns/`.** O documento tinha
tabelas digitadas à mão, sem vínculo com `DESTROY_OPS_DISPONIVEIS`, e
dessincronizou em silêncio: descrevia roleta ponderada como mecanismo de
seleção, os cinco mecanismos de Kiefer como ativos, "9 reparos" no texto com 7
na tabela e "17 destrutivos" com 16 listados. Antes de arquivar, os números
foram corrigidos (16 / 5 / 11) e a capa recebeu aviso de documento congelado,
para que uma geração futura não produza um PDF factualmente errado. A prosa das
seções 1, 3 e 4 **não** foi reescrita — era exatamente esse trabalho que
motivou a aposentadoria. Fontes canônicas: `docs/alns.md` (mecânica) e
`scripts/gerar_catalogo_alns.py` (catálogo gerado do código).

**2. `.gitattributes` criado.** Sem normalização, as duas máquinas Windows e as
ferramentas Linux reescreviam o fim de linha uma da outra: o `LICENSE` aparecia
com 21 linhas trocadas por 21 sem mudança de conteúdo, e o
`snapshots_construcao.json` com 151 mil. `* text=auto` faz o git guardar sempre
LF no repositório; `*.sh` e `tuning/irace/target-runner` ficam com `eol=lf`
explícito por serem executados via bash. Falta rodar `git add --renormalize .`
em commit isolado — o arquivo sozinho não afeta o que já está no índice.

### Terminologia — "Explosão" adotada como nome canônico (2026-08-13)

**Decisão.** O reparo por deslocamento em cascata chama-se **Explosão**, em
código **e** em texto. "Cadeia de ejeção" deixa de ser o termo formal do
trabalho.

**Por quê.** Havia dois nomes para a mesma coisa: o código sempre usou
"explosão" (`timetable/solver/explosao.py`, `PARAMETROS_EXPLOSAO`, ~50
ocorrências em `construtivo.py`), enquanto o artigo e os docs usavam "cadeia de
ejeção". Manter os dois é o tipo de divergência que vira pergunta na banca.
Entre unificar no termo do código ou no termo da literatura, optou-se pelo do
código: **nenhuma linha de código mudou** — a alteração é inteiramente textual,
sem risco de regressão, e sem tocar no `config_snapshot` (a chave
`PARAMETROS_EXPLOSAO` continua idêntica, então snapshots antigos seguem
comparáveis).

**Onde o texto mudou:** título, resumo, palavras-chave, `\section`, `\caption` e
prosa do A3 (`tabela_horario.tex`); resumo e palavras-chave da dissertação; A2
(`pseudocodigos_alns.tex`); `README.md`; `docs/analises.md`;
`docs/CONTINUACAO_PROJETO.md`; `docs/divergencias_codigo_vs_pseudocodigo.md`;
`Artigo_Dissertacao/pseudocodigos/README.md`; comentário de cabeçalho em
`timetable/solver/config.py`.

**O vínculo com a literatura foi preservado de propósito em três pontos** — a
técnica é conhecida como *ejection chain* e abandonar a expressão isolaria o
trabalho da sua própria bibliografia:

1. *Abstract* e *keywords* em inglês (A3 e dissertação) mantêm
   "ejection chain(s)" — é o termo internacional pelo qual o método é indexado.
2. A primeira menção no corpo do A3 e a definição na seção do reparo trazem
   "denominação adotada neste trabalho para a *cadeia de ejeção*
   \citep{rego:98,glover:96}".
3. As citações Glover (1996) e Rego (1998) permanecem intactas, inclusive no
   `.bib`.

**Nota:** entradas anteriores a esta data neste arquivo usam o termo antigo e
**não** foram reescritas — são registro datado, não documentação viva.

### Notação — colisão de símbolos resolvida nos pseudocódigos (2026-08-13)

**Decisão.** `δ` passa a designar **exclusivamente** o expoente de
intensificação da seleção reativa (`qᵢ=(1/Mᵢ)^δ`), em A1, A2 e A3.

**Por quê `δ` ficou com a seleção reativa e não com a cadeia de ejeção:** é o
mecanismo central da dissertação e o símbolo nomeia o parâmetro
`selecao_reativa_delta` no código — trocá-lo obrigaria a renomear código para
resolver um problema de texto. A profundidade da cadeia de ejeção só existe no
A3 e não tem contraparte de mesmo nome no código.

**Renomes aplicados em `Artigo_SBPO2026_LaTeX/tabela_horario.tex`:**

| Antes | Depois | Significado |
|---|---|---|
| `δ` | `d` | profundidade corrente da cadeia de ejeção |
| `δ_max` | `d_max` | profundidade máxima da cadeia |
| `λ` (fator da profundidade máxima) | `φ` | fator proporcional de `d_max` |

O terceiro renome resolve uma **segunda colisão** encontrada na mesma passada:
`λ` já designa a fração de destruição do ALNS (`fracao_destroy = 0,18`) em A2 e
A3 — dois significados para o mesmo símbolo no mesmo documento.

**Verificado na mesma passada (nenhuma ação necessária):**

- **Reheat:** A1 o omite de propósito e o A2 o lista entre as features de Kiefer
  *desligadas na versão-base* — coerente com `reheat_ativo=False`. A divergência
  apontada em `PENDENCIAS.md` §4 já tinha morrido na reescrita do A2 (12/08).
- **Tamanho da destruição `k`:** o A2 usa `k ← min(|s|, max(k_min, ⌊|s|·λ⌉))`,
  idêntico ao A1 e ao código (`destroy_limit_decrescente=False`). O sorteio em
  `[k_min, n_max(i)]` não consta mais do A2.
- **`runner.py.bkp_*`:** nada rastreado no git; a pendência era fantasma.

### ALNS — seleção reativa promovida a mecanismo padrão e `k` por fração (2026-08-12)

**Contexto:** continuação da auditoria código × pseudocódigo A1 (registro
completo em `docs/divergencias_codigo_vs_pseudocodigo.md`). Dois pontos
resolvidos, ambos no padrão "versão simples primeiro, melhoria preservada".

**1. Seleção reativa é o mecanismo padrão** (item 2; ponto P2 de
`docs/divergencias_pseudocodigos.md`).

O pseudocódigo aprovado monta o laço do ALNS inteiro em torno das distribuições
`P^D`/`P^R` da `SelecaoReativa`, tratando-a como *o* mecanismo — não como um modo
opcional. O código tinha `SELECAO_OPERADOR = "roleta_pesos"` (Ropke & Pisinger),
e a reativa só rodava sob `selecao_operador="selecao_reativa"`.

`SELECAO_OPERADOR` passou a `"selecao_reativa"`. Os modos `roleta_pesos` e
`uniforme` permanecem disponíveis como tratamentos experimentais para o
comparativo entre esquemas de seleção. Verificado por instrumentação: numa
rodada de 575 iterações, `SelecaoReativa.escolher()` foi chamada 1150 vezes
(2 por iteração) e `atualizar()` 10 vezes (2 × 5 segmentos de B=100).

**1g. Pesos Ropke & Pisinger só no modo "roleta_pesos"; exports corrigidos**
(item 6; ponto P3).

**A1:** um único mecanismo adaptativo — as distribuições `P^D`/`P^R`.

**Código antes:** mesmo com a seleção reativa no comando, o laço computava a
cada iteração recompensas σ₁/σ₂/σ₃, segmentos, hashes de ineditismo e
normalização de pesos por tempo. Os pesos resultantes **nunca eram
consultados** para escolher operador.

**Medido antes de decidir** (toy_UFES, 300 iterações fixas, mediana de 3):
6,770 s com a maquinaria ligada × 6,807 s desligada — diferença de 0,5%, dentro
do ruído, com trajetória idêntica. **Era inofensivo para a busca.**

**O problema real era o relatório.** Os pesos alimentavam a coluna `peso_final`
dos CSVs de análise — um número que já não influenciava nada, mas era o único
indicador por operador exportado. Enquanto isso,
`SelecaoReativa.snapshot_probabilidades()` existia e **nunca era chamado**: a
grandeza que de fato governa a busca (`P_i`) não aparecia em lugar nenhum.

**Decisão — BASE + MELHORIA.**

1. A maquinaria de pesos só roda quando `selecao_operador == "roleta_pesos"`
   (variável `pesos_rp_ativos`). Sem parâmetro novo: o acoplamento é automático
   e não há como ficar inconsistente.
2. **Exports corrigidos.** `SelecaoReativa` ganhou acumuladores do run inteiro e
   `snapshot_estatisticas()`. Novas colunas em `destrutivos_stats.py`,
   `reparos_stats.py` e `experiment_logger.py`:

| Coluna | Significado | Direção |
|---|---|---|
| `prob_selecao` | `P_i` final — probabilidade de sorteio | maior = melhor |
| `fo_media_selecao` | `M_i` acumulado — FO média com o operador | **menor = melhor** |
| `peso_final` | peso R&P — só significativo em `roleta_pesos` | (constante fora dele) |

`M_i` usa acumuladores próprios, não o histórico do segmento — este é zerado a
cada `B` iterações por `atualizar()`.

**Verificado:** `Σ P_i = 1,000000`, `M_i` preenchido, `peso_final = 1,0` para
todos (valor inicial) — os pesos não são mais atualizados. Oráculo inalterado
(151 iterações), como esperado.

**Efeito no irace.** Com os pesos inertes na configuração-base, **11 parâmetros**
(`reaction_factor`, `tamanho_segmento`, `peso_minimo`,
`normalizar_pesos_por_tempo`, `usar_scores_kiefer`, `sigma1..3`, `reward_*`)
passaram a ser condicionados a `selecao_operador == "roleta_pesos"` no
`parameters.txt`. Sem isso, o irace gastaria orçamento sintonizando ruído — para
qualquer valor desses parâmetros a FO seria idêntica, e o racing não teria como
distingui-los. A configuração-base tem agora **16 parâmetros ativos** (de 34).

**1f. Reheat desligado — não faz parte da versão-base** (ponto P4).

**Pseudocódigo:** omite o reheat **de propósito** e declara isso nas notas
("melhoria futura"). Não é divergência silenciosa: é escolha registrada.

**Código até aqui:** `reheat_ativo = True`.

**Constatação:** o reheat **nunca disparava**. `reheat_iters = 1500` exige 1500
iterações sem melhoria, mas `max_iters_sem_melhoria = 500` aborta a busca antes;
e `iters = 1500` faria o gatilho cair, no melhor caso, na última iteração.
Medido em toy_UFES: **830 iterações executadas, 0 reheats**. Ou seja, código e
pseudocódigo concordavam **por acidente**.

**Decisão — MELHORIA.** `reheat_ativo = False`. Agora concordam por decisão, e
o `Reheater` nem chega a ser instanciado (verificado). O mecanismo permanece
implementado em `alns_features.py::Reheater`.

**Para reativar:** `reheat_iters` precisa ser **menor** que
`max_iters_sem_melhoria` (ex.: 150–300 contra 500), senão o gatilho continua
inalcançável. Essa condição virou asserção no teste-guarda, que dispara se
alguém religar o reheat com valores incoerentes.

**Fecha o conjunto de features Kiefer opt-in.** As três que restavam ligadas
(`destroy_limit_decrescente`, `penalidade_adaptativa`, `reheat_ativo`) estão
agora desligadas por padrão, junto com o `resfriamento_modo="geometrico"`. A
versão-base passou a ser exatamente o pseudocódigo aprovado; todas as features
seguem implementadas e ativáveis para o capítulo de melhorias. Guarda única:
`test_features_kiefer_optin_desligadas_na_versao_base`.

**1e. Penalidade por aula não alocada volta a ser CONSTANTE** (item 5).

**Pseudocódigo:** trata `f = softs + penalidade não alocada` como função fixa.

**Código até aqui:** `penalidade_adaptativa = True` — a penalidade se
autorregulava a cada iteração aceita (`p·α` se inviável, `p/α` se viável),
conforme Kiefer (2017, Sec. 3.1.5).

**O motivo de desligar não é só fidelidade ao texto — a feature não funciona
neste orçamento, e produzia soluções finais incompletas.** Medido em ALG_20232
(`fo_gulosa_cpp`, seed 42):

1. **A penalidade não se move.** `p_inicial = f₀/n_aulas ≈ 17,4`; para chegar a
   `p_max = 550` com `α = 1,001` seriam necessários **~3.456 aceites inviáveis
   consecutivos**. Observado: após 40 iterações, `p` foi de 17,39 → **17,59**.
   O α é calibrado para as ~60.000 iterações do artigo; aqui rodamos dezenas a
   centenas. Na prática era uma penalidade constante baixa disfarçada de
   adaptativa.
2. **E o valor é baixo demais.** 17,4 é ~1% da FO soft (~1.600) — deixar uma
   aula fora quase sempre compensava.
3. **Consequência concreta:**

| | FO best | aulas não alocadas |
|---|---|---|
| Construtivo (entrada do ALNS) | 1635,0 | **0** |
| ALNS, penalidade adaptativa | 1405,0 | **3** ⚠️ |
| ALNS, penalidade constante = 1000 | 1475,0 | **0** |

O ALNS **recebia grade completa e devolvia incompleta** como "melhor solução".
A FO 1405 era ilusória — grade com 3 aulas a menos não é comparável com uma
completa. Após a mudança, verificado: ALG_20232 volta a **0 não alocadas**.

**Decisão — BASE + MELHORIA.** `penalidade_adaptativa = False`;
`penalidade_nao_alocada = 1000` passa a ser a penalidade efetiva, valor que
domina a FO soft das instâncias do projeto e garante ordenação lexicográfica
(grade completa sempre vence incompleta). A penalidade adaptativa permanece
implementada e ativável — com a ressalva documentada de que `p_inicial` e `α`
precisam ser recalibrados ao porte do projeto (α ≈ 1,05–1,10 daria movimento em
centenas de iterações).

**Interação com o item 4:** com multa de ~17, a FO penalizada era quase igual à
soft e a seleção reativa continuava praticamente cega a reparos que falham. Com
1000, a correção do item 4 passa a ter efeito real. Os dois se reforçam.

**Impacto no oráculo: nenhum (151 iterações, FO 5,0)** — na toy_UFES nenhuma
candidata tem aula fora, então a penalidade nunca entra na conta. Guarda
dedicada: `test_penalidade_constante_e_domina_a_fo_soft`.

**Resultados já salvos:** varridos os 5 run logs em `outputs/logs/runs/` —
**nenhum** registra aulas não alocadas pós-ALNS. As execuções arquivadas não
foram afetadas por este defeito.

**1d. Seleção reativa passa a registrar a FO PENALIZADA** (item 4 da auditoria).

**Pseudocódigo (Alg. 1, linha 15):** `P^D.Registrar(d, f(s'))`, com a nota de
parâmetros definindo `f` como *"softs + penalidade não alocada"*.

**Código até aqui:** registrava `aval_candidata.objetivo` — **somente os
softs**. Já a aceitação usava `score_candidata` = `objetivo + penalidade ×
não_alocadas`. Duas contas diferentes para a mesma solução.

**O defeito:** uma solução com aulas fora tem *menos* violações soft e,
portanto, FO soft *menor*. Um reparo que **falha** em reinserir aparecia como
bom para a seleção reativa e ganhava probabilidade — e essa distribuição é o
mecanismo de seleção da versão-base desde a decisão (a) acima, ou seja, o viés
atingia o coração do método.

**Decisão — BASE.** Passa a registrar `score_candidata`. O cálculo do score foi
movido para **antes** do bloco de registro (era feito depois).

**Evidência medida** (ALG_20232, `fo_gulosa_cpp`, seed 42):

- o problema é **real, não teórico**: 51 iterações geraram **35 candidatas
  incompletas**, 13 delas aceitas;
- a magnitude depende do item 5 (penalidade adaptativa):

| Configuração | gap máx. `M_i(penalizado) − M_i(soft)` | ranking dos reparos muda? |
|---|---|---|
| penalidade **adaptativa** (default) | 30,3 | não |
| penalidade **constante = 1000** | **800,0** | **sim** |

A penalidade adaptativa parte de `f(s₀)/n_aulas` ≈ 16, não de 1000 — por isso a
distorção **hoje** é pequena. Mas os itens 4 e 5 são **acoplados**: desligar a
penalidade adaptativa (direção natural do item 5, já que o pseudocódigo trata
`f` como fixa) levaria o gap a 800 e reordenaria os operadores. Corrigir o 4
antes fecha essa porta.

**Impacto no oráculo: NENHUM — 151 iterações, FO 5,0.** Motivo verificado: na
toy_UFES toda candidata é completa (`n_inviaveis_geradas = 0`), então
`f == FO soft` e a trajetória é idêntica. A mudança só se manifesta em
instâncias onde o reparo falha — em ALG_20232, 13 candidatas incompletas em 27
iterações.

Como o oráculo não cobre esta mudança, foi adicionada a guarda
`tests/test_solver_interface.py::test_selecao_reativa_registra_fo_penalizada`.

**1c. `pendentes` renomeado — e a premissa do ponto P8 corrigida.**

O ponto P8 de `docs/divergencias_pseudocodigos.md` pedia renomear `pendentes` →
`aulas_nao_alocadas` no código, para alinhar ao símbolo `𝒰` adotado no
pseudocódigo A1. A auditoria mostrou que **a premissa estava errada**:

- `_ids_nao_alocados()` **já era** o `𝒰` — nome correto desde sempre;
- a variável chamada `pendentes` no reparo é
  `ids_removidas + _ids_nao_alocados(...)`, ou seja **A ∪ 𝒰** (a linha
  `s' ← r(s', A ∪ 𝒰)` do Alg. 1). Renomeá-la para `aulas_nao_alocadas` teria
  trocado um nome vago por um nome **incorreto**, já que inclui A;
- havia ainda dois usos de `pendentes` que não são aulas nem `𝒰`: a fila de
  warm-up de **operadores** na `SelecaoReativa` (o `pend` do Alg. 2) e as aulas
  ainda não processadas pelo laço MRV do **construtivo**.

Renomes aplicados (somente no ALNS proposto):

| Antes | Depois | Semântica |
|---|---|---|
| `ids_pendentes` | `ids_aulas_a_reinserir` | A ∪ 𝒰 |
| `pendentes_unicos` | colapsado em `ids_aulas_a_reinserir` | idem, deduplicado |
| `total_pendentes_repair` | `total_aulas_a_reinserir` | \|A ∪ 𝒰\| |
| `aulas_pendentes` | `aulas_a_reinserir` | idem, objetos `Aula` |
| `pendentes` (dict do regret) | `a_reinserir` | idem |
| `pendentes` (destrutivos) | `aulas_nao_alocadas` | 𝒰 puro |
| `self._pendentes` | `self._operadores_pendentes` | fila `pend` — operadores |

Adicionei no ponto de montagem do conjunto um comentário explicitando
`s' ← r(s', A ∪ 𝒰)` e advertindo para não confundir com `𝒰` sozinho — foi
justamente essa confusão que gerou o P8.

*Fora do escopo por decisão:* `construtivo.py` mantém `ids_pendentes` (conceito
do algoritmo de construção, A3, não do laço do ALNS); `alns_sbpo.py` e
`tabu_search.py` não foram tocados por estarem desvinculados da produção.

*Efeito colateral em artefato:* a observação de métricas por operador passou de
`pendentes=N` para `a_reinserir=N`. Nenhum script consome essa string (verificado
em `experiments/` e `scripts/`).

*Verificação:* oráculo de regressão **inalterado em 151 iterações** — rename
puramente cosmético.

**1b. Nomenclatura padronizada — "seleção reativa de operadores"** (ponto P1).

O termo `grasp_reativo` foi **eliminado dos identificadores**. O método usado e
defendido na dissertação é a *seleção reativa de operadores*; o **GRASP com α
reativo** (Prais & Ribeiro, 2000; Souza, 2024) é a *fonte de inspiração* do
mecanismo — aplicava a mesma mecânica reativa ao parâmetro α de um construtivo,
não à escolha de operadores. A linhagem continua citada na prosa, nas docstrings
e em `docs/referencias/README.md`.

| Antes | Depois |
|---|---|
| `solver/selecao/grasp_reativo.py` | `solver/selecao/selecao_reativa.py` |
| classe `SelecaoGraspReativa` | `SelecaoReativa` |
| flag `SELECAO_OPERADOR="grasp_reativo"` | `"selecao_reativa"` |
| `grasp_reativo_b` / `grasp_reativo_delta` | `selecao_reativa_b` / `selecao_reativa_delta` |
| switches irace `--grasp-reativo-*` | `--selecao-reativa-*` |

*Não renomeado, de propósito:* `docs/guias/construtivos.md` (fala da heurística
construtiva GRASP-like, outro assunto) e as referências bibliográficas.

As equações também foram realinhadas: o código citava "Eqs. 3.19/3.20" (do TCC
do Souza) e passou a citar as **Eqs. 1/2 do pseudocódigo do projeto**, com a
referência original entre parênteses. A nota de "rename pendente" foi removida
do pseudocódigo A1, e o item correspondente em `docs/PENDENCIAS.md` foi marcado
como concluído.

*Verificação:* o nome antigo não resolve mais (`ImportError` /
`ModuleNotFoundError`), e o oráculo de regressão ficou **inalterado em 151
iterações** — confirmando que o rename não mudou comportamento.

*Pendente:* propagar o nome ao A2 (`Artigo_Dissertacao/pseudocodigos/
pseudocodigos_alns.tex`), desatualizado por outros motivos também.

**2. `k` volta a ser fração de |s| arredondada** (item 3; ponto P5).

O pseudocódigo define `k` como fração de |s|. O código usava o **destroy limit
decrescente** (Kiefer, Sec. 3.1.3) por padrão — `k` sorteado em
`[minimo_destroy, n_max(i)]` com `n_max` decaindo ao longo da busca — feature
que o A1 nem menciona. `destroy_limit_decrescente` passou a `False`; a fórmula
da versão-base é

```
k = min(|s|, max(minimo_destroy, round(|s| × fracao_destroy)))
```

com arredondamento ao inteiro mais próximo (não se remove fração de aula: com
|s|=9 e fração 0,18, `round(1,62) = 2`). O limite decrescente segue implementado
e ativável.

*Sobre o piso:* com `minimo_destroy = 3`, o piso domina a fração para |s| < 14.
Comportamento **mantido por decisão explícita** — em instâncias pequenas, remover
1–2 aulas gera vizinhança tão restrita que o ALNS degenera em busca local, e o
custo de uma iteração (destruir + reparar + avaliar) não se paga. O piso garante
perturbação mínima com significado; `minimo_destroy` segue no espaço de busca do
irace (1–10) para calibração.

**Correção nos testes de regressão:** `selecao_operador`, `selecao_reativa_b`,
`selecao_reativa_delta` e `resfriamento_modo` **não constavam** da lista de chaves
do modo regressão — o oráculo rodava com os defaults da assinatura de
`alns_search`, medindo um regime que a produção não usava. Foram incluídos; a
lista agora vem integralmente de `PARAMETROS_ALNS`, de modo que qualquer mudança
de default passe a acusar no teste.

**Impacto no oráculo** (toy_UFES, seed 42, `PYTHONHASHSEED=0`): FO best
permanece **5,0** (ótimo da instância); iterações **127 → 151**. Acumulado do
dia: 109 → 127 (resfriamento) → 151 (estes dois itens).

**Cenário do irace atualizado:** `default.txt` sincronizado com os novos
defaults (validado programaticamente contra `PARAMETROS_ALNS`, 34 colunas, zero
divergências) e `parameters.txt` com `fracao_destroy` condicionado a
`destroy_limit_decrescente == "0"` — os dois blocos de cálculo de `k` são
mutuamente exclusivos, e sem a condição o irace gastaria orçamento sintonizando
parâmetro morto.

### ALNS — resfriamento do SA volta ao geométrico (versão-base) (2026-08-12)

**Contexto:** auditoria do código contra o pseudocódigo aprovado com a
orientação (`Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex`,
jul/2026) revelou divergência no resfriamento do Simulated Annealing.

- **Pseudocódigo:** `T ← max(T_min, γ·T)`, com γ = 0,97 — geométrico.
- **Código até aqui:** cooling rate adaptativa
  `ρ_i = (T_end/T_i)^(1/μ_i)`, `μ_i = ν·(1 − t/t_end)` (Kiefer 2017,
  Sec. 3.1.2; Lewis & Thompson 2015), que faz T atingir T_min exatamente
  quando o orçamento se esgota. O γ existia apenas como *fallback* para o
  caso de `tempo_max_s` **e** `iters` serem ambos `None` — situação que
  **nunca ocorre em produção**. Verificado numericamente: com
  `tempo_max_s=120` e `iters=1500`, ρ_i = 0,9968 na iteração 10, não 0,97.

**Decisão:** adotar o esquema **geométrico como padrão**, seguindo a
orientação dos professores de "primeiro a versão simples, depois as
melhorias". A cooling rate adaptativa **não foi removida** — passou a ser
selecionável e fica reservada para a etapa de propostas de melhoria, onde
tem valor como contribuição (dispensa a calibração manual de γ e garante
convergência de T dentro do orçamento, o que é especialmente relevante
quando a parada é por tempo).

**Implementação:** novo parâmetro `resfriamento_modo` em `PARAMETROS_ALNS` e
na assinatura de `alns_search`:

| valor | comportamento | uso |
|---|---|---|
| `"geometrico"` (padrão) | `T ← max(T_min, γ·T)` | versão-base da dissertação |
| `"adaptativo"` | `ρ_i` de Kiefer/Lewis-Thompson | etapa de melhorias |

A função `_cooling_rate_iteracao` permanece intacta e testada; só deixou de
ser chamada por padrão. Guarda de regressão em
`tests/test_solver_interface.py::test_resfriamento_padrao_e_geometrico`.

**Impacto numérico** (toy_UFES, seed 42, `tempo_max_s=10`): γ efetivo passa
a ser exatamente 0,97 por iteração (medido: razões T[i+1]/T[i] = 0,97),
contra ≈0,9985 no adaptativo. FO best permanece **5,0** (ótimo da
instância) nos dois modos; iterações 292 → 353. **Resultados anteriores a
esta data foram gerados com o esquema adaptativo** — reexecutar antes de
comparar com os novos.

**Divergências restantes** entre pseudocódigo e código, levantadas na mesma
auditoria e ainda **em aberto** (decisão caso a caso, adiada): modo de
seleção padrão (`roleta_pesos` vs. seleção reativa); cálculo de `k` sob
`destroy_limit_decrescente`; FO registrada na seleção reativa sem a
penalidade de não alocadas; penalidade adaptativa ligada; maquinaria de
pesos Ropke & Pisinger em paralelo à seleção reativa; e a contagem de
reparos no texto (13 declarados vs. 11 implementados, resíduo da remoção
dos `2stage_mean*` em 2026-07-15).

**Registro completo da auditoria, item por item, com o estado de cada
decisão:** `docs/divergencias_codigo_vs_pseudocodigo.md`. Esse arquivo
também mantém o inventário das melhorias preservadas no código (desativadas
por padrão) que servirão de material ao capítulo de propostas.

### Limpeza de artefatos Excel — saídas não consumidas removidas (2026-07-15)

**Decisão:** diagnóstico completo dos 24 `.xlsx` do repositório mostrou que
nenhum código lia planilha alguma como *input* — todo Excel era saída pura, e
boa parte estava desatualizada em relação ao solver (ex.: `alns_metricas*.xlsx`
ainda listava os reparos `2stage_mean_*`, removidos em `c3aa67a`).

**Removidos (dados):** `experimento.xlsx` (5 instâncias),
`comparativo_instancias.xlsx`, `avaliacao_operadores.xlsx`,
`alns_metricas*.xlsx` (3), `sensibilidade_alns.xlsx`,
`comparativo_cpp_vs_python.xlsx` e a pasta `analise_alpha_fo_elite/`.

**Removidos (código gerador):** `utils/experiment_exporter.py`,
`utils/comparativo_exporter.py`, `utils/comparativo_alns_exporter.py`,
`utils/alns_metrics_exporter.py`, `experiments/avaliacao_operadores_xlsx.py`,
`scripts/gerar_xlsx_alns_metrics.py`,
`legacy/analise_sensibilidade/sensibilidade_alns.py`; blocos correspondentes
em `runner.py`/`cli.py` e a linha do `02_experimento.xlsx` em
`instance_readme.py`. Tudo recuperável no histórico do git.

**Mantidos:** `outputs/instancias/<inst>/{melhor_construtivo,pos_alns}/01_horarios.xlsx`
(avaliação visual das soluções), `docs/guias/catalogo_alns.xlsx`
(regenerado por `scripts/gerar_catalogo_alns.py`),
`scripts/comparativo_cpp_python.py` (regenera o comparativo quando necessário)
e o notebook `avaliacao_alpha_fo_elite.ipynb`.

**Fontes canônicas de resultados a partir de agora:** JSONs de
`outputs/logs/runs/` (resumo por run × instância) e CSVs de
`outputs/analises/{destrutivos,reparos}/` (eficiência por operador).
