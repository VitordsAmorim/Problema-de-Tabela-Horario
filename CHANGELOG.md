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
| C3 | FO Gulosa  | Menor impacto real na FO (avaliação incremental + rollback) | **Estocástico no desempate** |
| C4 | FO Elite   | Sorteio uniforme dentro do top-α por FO     | Estocástico    |

> **Correção de 2026-09-03:** C3 estava classificado como **determinístico** nesta
> tabela, e não é. O critério de escolha é determinístico, mas o **desempate** entre
> candidatos de mesmo impacto na FO (tolerância de 1e-9) é `rng.choice`, em
> `timetable/solver/construtivo.py:498`, função `_selecionar_candidato_menor_fo`. Empate
> numérico é frequente em tabela-horário, então isto não é caso de borda: em `ALG_20241`
> a FO de C3 varia de 250 a 2435 entre dez sementes. Verificado por bisseção que a causa
> **não** é a explosão: a variação persiste com `explosao_config=None`. C1 foi conferido
> e é determinístico de fato (desvio nulo em dez sementes nas cinco instâncias).

**Justificativa:** a progressão C1→C3 permite isolar o efeito de usar avaliação
direta da FO vs. proxy LCV. C2 e C4 introduzem estocasticidade para análise de
variabilidade e uso futuro em multi-start.

**Resultado observado:** C3 domina em todas as instâncias. Medido sobre dez sementes
(42 a 51) em 2026-09-03, o ganho médio sobre C1 vai de 65,4 % (toy\_UFES) a 97,0 %
(ALG\_20241); o maior ganho em uma execução isolada é 98,85 %, e o menor, em qualquer
semente de qualquer instância, é 46,2 %. Custo: máx. ~2,7 s por instância (aceitável).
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

### Consolidação da documentação: um backlog, um registro de decisões (2026-09-03)

**Diagnóstico.** O repositório tinha **quatro** listas de trabalho em aberto, somando 59
caixas: `docs/PENDENCIAS.md` (26), o checklist de fases do `docs/roteiro_dissertacao.md` (22),
os "próximos passos (jul/2026)" do `docs/alns.md` (11) e a "ordem de execução sugerida" do
`docs/decisoes_abertas.md`. As quatro discordavam sobre números já medidos. O caso pior:

| Item | `PENDENCIAS.md` | `decisoes_abertas.md` | `roteiro` |
|---|---|---|---|
| `maxExperiments` | 2400 | 3600 | não informa |
| `parallel` | 6 | 4 | 4 |
| Orçamento por avaliação | 200 iterações, teto 2400 s | 60 s | 60 s |
| Parede da campanha | ~73 h | 16,3 h | 15 h |

Quem abrisse o `decisoes_abertas.md` dimensionaria a campanha em 16 h e erraria por um fator
de 4,5.

**Decisão.** `PENDENCIAS.md` é a **fonte única** de trabalho em aberto. Os outros três perdem
o backlog e ganham um ponteiro, no mesmo padrão que o
`docs/guias/selecao_reativa_operadores.md` já usava desde agosto. Cada arquivo mantém o papel
próprio: o `roteiro` fica com contribuição, perguntas de pesquisa, protocolo e estrutura do
texto; o `alns.md`, com a mecânica do ALNS.

**Criado `docs/decisoes.md`**, que substitui o `decisoes_abertas.md`: índice das decisões por
identificador, abertas e fechadas, com as alternativas descartadas e o ponteiro para a entrada
deste arquivo. A "ordem de execução" migrou para a seção 0.1 do `PENDENCIAS.md`, corrigida.

**Rastreabilidade dos identificadores, com a ressalva honesta.** Só a **D9** carrega o
identificador no título da entrada deste arquivo. D1, D5, D6, D7 e D8 foram atestadas pelas
citações no `PENDENCIAS.md`. **D2 e D3 são inferência por posição** na lista em prosa da versão
de 26/08 do `decisoes_abertas.md`, que nomeia sete temas para oito identificadores. **D4 não
tem registro localizável.** Regra a partir da D10: a entrada que fecha uma decisão leva o
identificador no título.

**Quatro decisões estavam abertas e fora do registro.** O `decisoes_abertas.md` declarava
"nenhuma decisão em aberto", o que era **falso**: a seção 5 do `roteiro_dissertacao.md` tinha
quatro perguntas de método sem identificador desde julho. Registradas agora como **D10**
(benchmark ITC-2007), **D11** (escopo da contribuição), **D12** (GRASP-α no construtivo) e
**D13** (número de sementes), cada uma com opções, trade-off e recomendação. A quinta pergunta
de lá, manter ou descontinuar o `unassigned_focused_destroy`, não é decisão por argumento: a
triagem de sensibilidade responde.

**Defeito encontrado no caminho, e é o mais grave desta entrada.** O `scenario.txt` declara
`parallel = 6`, mas os dois launchers passam `--parallel` **sempre**, com default **4**
(`run_irace.ps1` linhas 54 e 285; `run_irace.sh` linhas 37 e 137), e no irace a linha de
comando sobrepõe o arquivo de cenário. O comando documentado da campanha roda com **4
processos**, não 6, e as 73 h de parede foram calculadas sobre um log com `parallel = 6`. Item
`[ALTA]` aberto no `PENDENCIAS.md`, a resolver antes de disparar a campanha. Recomendação
registrada lá: o launcher só passa `--parallel` quando o valor for informado, deixando o
cenário como fonte de verdade, mesmo princípio já adotado para o `maxExperiments`.

**Itens fechados por já estarem feitos.** "Rodar o piloto do irace e conferir a saída": o
encanamento R → `target-runner.bat` → Python → JSON, que o item dizia nunca ter rodado de ponta
a ponta, rodou 932 experimentos na campanha de 01/09 e mais quatro execuções de teste em 03/09.
"Corrigir a contagem de reparos no `CONTINUACAO_PROJETO.md`": corrigida, 11 reparos (7
genéricos mais 4 soft-específicos), conferido contra `REPAIR_OPERATOR_STATES`.

**Itens da lista de julho que já estavam entregues**, conferidos contra o código: `regret-k
repair` (hoje o parâmetro `repair_k_regret`), ruído no repair (`repair_noise_insercao` e
`repair_noise_prioridade`), `Shaw/related destroy` (`related_destroy`, na lista dos 16
destrutivos). O item de tuning por Plackett-Burman ou Latin Hypercube foi superado pela
sintonia por irace. Migrados para o `PENDENCIAS.md`: aleatorização de `k` por iteração,
restart ao best global, otimização do `deepcopy`. Estacionado com justificativa: zerar o
`reward_reject`, que pertence ao esquema de pesos de Ropke e Pisinger e portanto ao modo
`roleta_pesos`, desligado na versão-base.

**Três descrições do espaço de busca fora do controle de versão.** `PARAMETROS_IRACE.xlsx`
(12/08, 13 parâmetros), `docs/parametros_espaco_busca_alns_proposto_20260901.xlsx` (01/09, 9
parâmetros) e os três PDFs de fluxograma de 25/08 (13 parâmetros). Todas capturadas por
`*.xlsx` e `*.pdf` no `.gitignore`, logo invisíveis em diff e revisão, e **nenhuma descreve os
8 vigentes**. Item no `PENDENCIAS.md` com a recomendação de apagar as planilhas e manter o
`parameters.txt` como fonte única.

**Correções de referência.** `tuning/irace/README.md` e `tuning/irace/instances/test.txt`
apontavam para `docs/decisoes_abertas_2026-08-25.md`, arquivo que nunca existiu. O `README.md`
da raiz apontava para `docs/analises/conflito_vix.md` e outros dois de uma pasta
`docs/analises/` que não existe mais: o conteúdo está consolidado em `docs/analises.md`.

**Lacunas do registro histórico, agora com item próprio.** As decisões de 2026-09-01
(orçamento em iterações, saída de quatro parâmetros do espaço de busca) seguem documentadas
apenas nos comentários de `parameters.txt`, `scenario.txt` e `target_runner.py`; a queda de
`maxExperiments` de 3600 para 1200 não tem entrada nenhuma; e a D4 não tem registro. As três
estão listadas no `PENDENCIAS.md` e no `decisoes.md`.

**Nota sobre o `docs/alns.md`.** O arquivo estava **truncado** no meio da última linha da
seção antiga ("Latin Hype"), o que sugere edição interrompida em algum momento. O conteúdo
perdido, se havia algum além do nome do desenho experimental, não foi recuperado.

**Arquivo a apagar:** `docs/decisoes_abertas.md`, substituído pelo `decisoes.md`. Removê-lo
com `git rm`, para o histórico do arquivo ficar preservado.

---

### `medir_snr.py`: o teste que valida ou derruba o orçamento de 200 iterações (2026-09-03)

**Criado** `tuning/irace/bin/medir_snr.py`. Mede a razão sinal/ruído do ALNS sem usar o irace,
decompondo a FO em `média + efeito de configuração + efeito de semente + resíduo` e reportando

$$\text{SNR} = \frac{\sigma_{\text{config}}}{\sigma_{\text{resíduo}}}$$

O denominador é a **interação configuração x semente**, que é o único ruído capaz de mudar
posto dentro de um bloco e portanto o único que o Friedman enxerga. O efeito de semente puro
entra em $\sigma_{\text{semente}}$ e é reportado à parte, porque o ranqueamento o remove. É a
mesma decomposição do runner sintético, então o número medido é comparável à curva do piloto:
SNR $\ge 0{,}5$ o racing elimina, SNR $= 0{,}25$ ele colapsa.

**Por que ele existe.** O orçamento subiu para 200 iterações sobre a **hipótese** de que
horizonte maior faz o sinal acumular mais rápido que o ruído. São 39 h de campanha apostadas
em algo não medido. Este script custa ~2,5 h e decide: se o SNR crescer com o horizonte, o
gargalo passa a ser a velocidade do solver; se não crescer, o problema está na função objetivo
ou no portfólio de operadores, e as 39 h respondem a pergunta errada.

**Protocolo.** Idêntico ao do `target_runner`: um único `random.Random(semente)` alimenta o
construtivo e o ALNS, e o construtivo roda antes, então todas as configurações de uma mesma
semente partem da **mesma solução inicial**, que é o que preserva o pareamento. Construtivo
fixo em `fo_gulosa_cpp`, variante V3, `selecao_reativa`. Sem teto de tempo, de propósito:
medição truncada não serve.

**Viés declarado dentro do próprio script.** As 3 configurações são os dois cantos extremos do
espaço mais o default, escolhidas em 02/09 por darem FO 11, 13 e 14 em `VIX_20232`. Não são
amostra do espaço, então $\sigma_{\text{config}}$ mede algo mais próximo da amplitude que do
desvio típico, e **superestima** o sinal. SNR baixo é conclusão segura; SNR alto exige
confirmação com amostra aleatória.

**Validado de ponta a ponta** com horizonte curto (`--horizontes 10 --sementes 3`, uma
instância): 9 de 9 avaliações, decomposição e Kendall W calculados. O resultado daquele teste
não vale como medição, mas é sugestivo na mesma direção: em `VIX_20232` com 10 iterações e 3
sementes, $\sigma_{\text{config}} = 0{,}38$ contra $\sigma_{\text{resíduo}} = 1{,}13$, ou seja
SNR $= 0{,}34$, e $W = 0{,}19$ contra os $0{,}16$ da campanha real.

### Piso de orçamento do irace, e o efeito colateral de `firstTest = 10` sobre o piloto (2026-09-03)

**Descoberto ao testar a retomada.** O procedimento de teste que eu propus usava
`-MaxExperiments 200`, e o irace recusou na largada:

> `Error: == irace == Insufficient budget: With the current settings, irace will require a
> value of 'maxExperiments' of at least '750'.`

**O irace impõe um piso a `maxExperiments`, função de `mu` e `firstTest`.** Dois pontos
observados, e a mensagem de erro sempre informa o valor exato exigido:

| cenário | `mu` | `firstTest` | piso |
|---|---|---|---|
| `alns_proposto` | 20 | 10 | **750** |
| `smoke_toy` | 5 | 5 | **300** |

Não tento aqui derivar a fórmula: são dois pontos e a conta é interna ao irace. A regra
operacional é a que a própria mensagem entrega, use o número que ela informa.

**Defeito latente encontrado de tabela: o `smoke_toy` declarava `maxExperiments = 120`,
abaixo do próprio piso de 300**, e portanto nunca rodava de fato pelo irace. Passou
despercebido porque o smoke test do dia a dia é o `bin/smoke_test.py`, que exercita o
encanamento em Python e não chama o irace. Corrigido para 300. Não é problema da
configuração: `maxExperiments = 2400` está muito acima. É problema dos **exemplos de piloto**
espalhados pelo projeto, que sugeriam 200 ou 600 e agora falham na largada. Corrigidos em
`run_irace.ps1`, `piloto_racing.ps1`, `scenario.txt`, `docs/decisoes_abertas.md` e
`docs/PENDENCIAS.md`.

**Efeito colateral mais sério, que eu não previ ao declarar `firstTest = 10`.** O
`piloto_racing.ps1` copia as atribuições do `scenario.txt` e sobrepõe só o que precisa, então
passou a **herdar** `firstTest = 10`. Isso quebraria o braço `mu = 5` do piloto: com 40
configurações e orçamento de iteração de 240, um primeiro teste em 10 instâncias exigiria 400
avaliações, acima do orçamento, e o irace recusaria. As passadas 1 a 4 do piloto rodaram com
`firstTest = 5`, então herdar 10 também destruiria a comparabilidade com aqueles resultados.
**Corrigido:** `piloto_racing.ps1` agora fixa `firstTest` explicitamente, com default 5, em vez
de herdar.

**Lição de mecanismo, que vale para as próximas mudanças:** o piloto herda o cenário base por
cópia das atribuições, então **qualquer** opção nova no `scenario.txt` passa a valer nele
também, em silêncio. Opção que o piloto precisa controlar deve ser sobreposta explicitamente
no gerador, e não deixada para herança.

### Retomada de campanha interrompida: `-Recuperar` no launcher (2026-09-03)

**Contexto.** Com `maxExperiments = 2400` a parede vai a ~73 h. A campanha de 01/09 morreu em
13,6 h, na iteração 5 de 5, e foi descartada inteira porque não havia como retomar. Perder três
dias pela mesma razão não é aceitável.

**A opção existe no irace, e foi confirmada na saída do `--help`:**

> `--recovery-file`  Previously saved log file to recover the execution of `irace`, either
> absolute path or relative to the current directory. If empty or `NULL`, recovery is not
> performed.

Ou seja ela recebe o **log salvo** da corrida morta, que é o `irace.Rdata`.

**Implementado** em `bin/run_irace.ps1` como `-Recuperar`:

    .\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar auto
    .\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar outputs/tuning/irace/alns_proposto/20260901_114053

`auto` pega a corrida mais recente do cenário que tenha `irace.Rdata`.

**Uma decisão de implementação que merece registro: o arquivo é COPIADO, não referenciado.**
O irace grava o log novo em `--log-file` enquanto lê o antigo em `--recovery-file`; apontar os
dois para o mesmo arquivo é pedir para sobrescrever a fonte durante a leitura. Copiando para
`irace_recuperacao.Rdata` dentro do execDir novo, a corrida morta fica intacta para auditoria
e a retomada trabalha sobre a cópia. O manifesto da corrida nova registra
`retomada_de = <caminho de origem>`.

**Limite a declarar:** a retomada só é válida se o cenário **não mudou** desde a corrida
interrompida, em parâmetros, domínios, instâncias e orçamento. O launcher avisa isso em
amarelo e o manifesto guarda o commit das duas corridas, mas não há verificação automática.

**Defeito corrigido no primeiro teste (03/09).** O `-Recuperar` passava o caminho com **barra
invertida** do Windows, e o argumento inteiro vai para dentro de uma string R em
`irace_cmdline('...')`, onde a barra invertida é escape: o R abortou com `'\i' is an
unrecognized escape in character string`. Os outros caminhos do script não sofriam disso
porque já eram escritos com barra para a frente. Corrigido com normalização explícita.

**Confirmado no mesmo teste, do lado que funcionou:** `nbConfigurations = 10` com
`mu = 5` e orçamento de iteração de 60, ou seja $\lfloor 60/(5+1) \rfloor = 10$. Terceira
confirmação independente da fórmula $N_1 = \lfloor B_1/(\mu+1) \rfloor$, agora em outro
cenário e outro orçamento. O log também mostrou `minNbSurvival: 5` explicitamente.

**TESTE PASSOU (03/09).** Exercitado no `smoke_toy`: primeira corrida interrompida com Ctrl+C
no meio da iteração 1, com 20 experimentos feitos, e a segunda corrida retomou corretamente.

**Como se reconhece uma retomada bem-sucedida no log, e não é pelo `experimentsUsed`:**

    # Recovering from file: '...'
    # Iteration 1 of 5
    # experimentsUsed: 0
    |x|  1|  10|  1|  5.000000000|  10| 00:00:00 |   <- reaproveitada
    # Recovery completed.
    |x|  2|  10|  1|  5.000000000|  20| 00:00:00 |   <- reaproveitada
    |x|  3|  10|  1|  5.000000000|  30| 00:01:08 |   <- calculada agora

O sinal é a coluna **`W time` em `00:00:00`** nas avaliações replayadas, mais a linha
`Recovery completed.` marcando a transição. O `experimentsUsed` volta a zero porque a
iteração interrompida é reiniciada; o que não se repete é o **cálculo**. A orientação anterior,
de procurar `experimentsUsed` diferente de zero, estava errada e foi corrigida aqui.

**Saída do terminal filtrada por padrão (03/09).** O irace em `debugLevel >= 1` imprime o dump
do cenário, a estrutura dos 8 parâmetros, a tabela de configurações e, em `debugLevel 2`, o
modelo completo a cada iteração, o que soterra a tabela do racing. O launcher passou a exibir
só o essencial: tabelas do racing, orçamento por iteração, elites, `Best-so-far`, eventos de
retomada e erros. O `Tee-Object` grava **tudo** em disco antes do filtro, então o
`irace.stdout.log` continua completo e auditável; `-Verboso` desliga o filtro. O regex do
filtro foi validado contra 18 linhas reais de log.

### `maxExperiments` dobrado para 2400: 300 experimentos por parâmetro (2026-09-03)

**Decisão.** `maxExperiments` de 1200 para 2400. Com 8 parâmetros, isso dá **300 experimentos
por parâmetro**, acima dos 200 da regra de bolso pela primeira vez no projeto; eram 150.

**Para onde vai o orçamento extra: largura, não profundidade.** $B_1 = $
`maxExperiments`/`nbIterations` dobra de 240 para 480, e o teto de blocos por configuração é
$B_1/N_1 \approx \mu+1$, que **não depende** de `maxExperiments`. O efeito é dobrar o número de
configurações mantendo os mesmos ~21 blocos cada:

| `maxExperiments` | $B_1$ | $N_1$ | blocos | exp/param | racing | total |
|---|---|---|---|---|---|---|
| 1200 | 240 | 11 | 21 | 150 | 34,6 h | 38,9 h |
| 1600 | 320 | 15 | 21 | 200 | 46,1 h | 50,4 h |
| **2400** | 480 | **22** | 21 | **300** | **69,1 h** | **73,4 h** |

`mu` e `maxExperiments` são alavancas ortogonais: `mu` fixa a profundidade de medição de cada
configuração, `maxExperiments` fixa quantas configurações cabem.

**Custo declarado: ~73 h, três dias de máquina**, sobre o custo medido de 622 s por avaliação.
A campanha de 01/09 morreu em 13,6 h e foi descartada inteira. Com 73 h, disparar sem
recuperação configurada é contar com sorte: o irace expõe `recoveryFile`, hoje vazia neste
cenário, e o uso exato deve ser conferido com `irace_cmdline('--help')` antes de disparar.

**Alternativa descartada:** 1600 experimentos dariam exatamente os 200 da regra de bolso em
50,4 h, 23 h menos.

### Orçamento por avaliação de 100 para 200 iterações, e o teto de 600 para 2400 s (2026-09-03)

**Decisão.** `TT_IRACE_ITERS` de 100 para 200 e `TT_IRACE_TEMPO_MAX_S` de 600 para 2400 s, nos
quatro lançadores: `target-runner`, `target-runner.bat`, `bin/run_irace.ps1` e
`bin/run_irace.sh`. `maxExperiments` fica em 1200.

**Motivo.** `mu = 20` corrigiu a forma da tabela do Friedman, mas não o sinal. O piloto
estimou a razão sinal/ruído do ALNS em torno de 0,25, e é ela o gargalo. A hipótese que este
orçamento testa: horizonte maior faz o efeito dos parâmetros acumular enquanto o ruído não
cresce na mesma proporção. **É hipótese, não medição**, e a medição direta continua aberta na
`PENDENCIAS`.

**Custo, calculado sobre a base medida de 316 s por avaliação** (log de 01/09, `iters = 100`,
`parallel = 6`, média ponderada de 4 iterações), da qual cerca de 10 s são overhead:

| | valor |
|---|---|
| custo por avaliação | $10 + 306 \times 2 = 622$ s |
| racing | $1200 \times 622/6 = 34{,}6$ h |
| fase de teste | ~4,3 h |
| **parede total** | **~39 h**, a campanha atravessa dois dias |

**Por que o teto foi para 2400 s e não para 1200.** Na campanha de 01/09 o teto de 600 s
cortou **31 avaliações** antes das 100 iterações, com mediana de 55 e mínimo de 9, quebrando a
igualdade de orçamento em 2,6% das avaliações. Aquele teto era 1,9x a média de 316 s. O novo é
3,9x a média de 622 s. **Verificação obrigatória depois da campanha:** se
`avisos_orcamento.log` no execDir tiver linhas, os resultados não são comparáveis entre si.

**O `default.txt` não muda, e isso é o retorno da decisão D9.** `razao_declinio` é invariante
ao horizonte: com $\rho = 0{,}0476$, $\beta$ passa de 0,970010 em $I = 100$ para 0,98489 em
$I = 200$ automaticamente, e o declínio continua terminando exatamente no fim do orçamento.
Com o esquema antigo de `taxa_resfriamento` absoluta, dobrar o horizonte exigiria recalibrar
$\beta$ à mão, e quem esquecesse rodaria um SA que não esfria.

**Alternativa descartada:** subir `maxExperiments` para 1800, o que daria 225 experimentos por
parâmetro em 26,3 h e cruzaria a regra de bolso de 200 pela primeira vez. Melhoraria o poder
do teste sem atacar o sinal. Ficam declarados os 150 experimentos por parâmetro que o
orçamento atual entrega, abaixo da regra.

### `mu = 20` e `firstTest = 10`: a forma da tabela do Friedman (2026-09-03)

**Decisão.** Entram no `scenario.txt` duas opções que nunca estiveram lá:

    mu        = 20
    firstTest = 10

**O mecanismo, que é aritmético.** `mu` controla o **teto de blocos por configuração**. O
orçamento de uma iteração é $B_1 = \text{maxExperiments}/\text{nbIterations} = 240$, o irace
deriva $N_1 = \lfloor B_1/(\mu+1) \rfloor$ configurações, e cada teste de instância custa uma
avaliação por configuração viva. Como no regime desta campanha quase nada é eliminado, o
número vivo permanece $N_1$ e o teto de blocos é $B_1/N_1 \approx \mu+1$. Com `mu = 5` isso dá
40 tratamentos em 6 blocos, que é uma tabela sem poder, e era exatamente o que a campanha de
01/09 fazia: 2 eventos de eliminação em cerca de 36 testes.

**Medido, no SNR estimado como o real (0,25), com 1200 experimentos e 12 linhas de treino:**

| `mu` | configurações | blocos | eliminações | sobreviventes |
|---|---|---|---|---|
| 5 | 40 | 10 | **2** | 13 |
| 10 | 21 | 18 | 3 | 2 |
| 15 | 15 | 20 | 4 | 6 |
| **20** | 11 | 22 | **11** | 4 |

`mu = 20` leva o racing de 2 para 11 eliminações e de 13 para 4 sobreviventes, no mesmo
orçamento. A coluna de blocos subiu de 10 para 22, confirmando o mecanismo previsto.
**Ressalva:** é uma corrida por célula, então `elim` é estatística ruidosa; o que sustenta a
decisão é a monotonicidade nos quatro pontos (2, 3, 4, 11) mais a aritmética do teto, e não o
valor isolado de 11.

**`firstTest = 10` segue recomendação explícita da documentação do pacote**, que manda
aumentar este valor em cenários heterogêneos, com o exemplo `--first-test 10`. O cenário é
literalmente heterogêneo: as FO iniciais das duas instâncias de treino diferem por duas ordens
de grandeza, 19 em `VIX_20232` contra 1790 em `ALG_20232`. É a única das mudanças desta
campanha com respaldo direto no guia; para `mu` o guia não recomenda valor algum, apenas
descreve a opção e sugere manter os defaults do `nbConfigurations`.

**Dependência a declarar:** os dois são acoplados. `firstTest = 10` com `mu = 5` seria
**inoperante**, porque o teto de blocos é 6 e o primeiro teste nunca ocorreria. `mu` vem
primeiro, e nenhum dos dois deve ser alterado sem conferir o outro.

**O que isso não resolve.** Com SNR 0,25 o racing passa a eliminar, mas elimina sobre um sinal
que continua sendo um quarto do ruído. Melhora a **forma do teste**, não a **qualidade da
configuração escolhida**, que segue limitada pelo horizonte de 100 iterações por avaliação.

### Piloto de calibração do racing, e o diagnóstico que o motivou (2026-09-03)

**O diagnóstico.** Ao responder a pergunta de quem define o quê na configuração do irace,
extraíram-se as tabelas de racing dos logs das duas corridas. O resultado é o achado mais
importante do dia:

| Corrida | nbConf iteração 1 | Eventos de eliminação | Vivas ao final | Kendall W mediano | Experimentos |
|---|---|---|---|---|---|
| Piloto 25/08 (600 exp) | 20 | 6 | 8 | 0,06 | 592 |
| Campanha 01/09 (1200 exp) | 40 | **2** | 31 | 0,16 | 932 |

**O racing praticamente não elimina.** Na campanha de 01/09 foram dois eventos de eliminação
em cerca de 36 testes de Friedman: as iterações 1, 3 e 5 não descartaram nada. O orçamento
inteiro foi gasto reavaliando configurações que nunca caem, que é o oposto do que iterated
racing existe para fazer.

A causa aparece nas colunas de diagnóstico do próprio log: o Kendall W cai de 0,65 para 0,21
dentro de uma iteração e o Spearman entre instâncias fica entre -0,12 e +0,15. **A ordenação
das configurações em um bloco não prevê a ordenação no bloco seguinte.** O ruído entre
execuções domina o efeito dos parâmetros, o que é coerente com os três custos idênticos de
11,0 que o `--check` de 02/09 devolveu em `VIX_20232`.

**Quem define o quê, apurado nos logs.** Ficam por conta do projeto `maxExperiments`,
`parallel`, `seed`, `testType`, `firstTest`, `eachTest`, `confidence`, `elitist`,
`testNbElites` e os arquivos de instâncias. Ficam por conta do irace, porque estão em 0:
`nbIterations`, derivado como $\lfloor 2 + \log_2 N_{param} \rfloor$, o que dá 5 e explica
por que reduzir de 13 para 8 parâmetros não mudou esse número; `nbExperimentsPerIteration`,
que deu 240 por iteração; `nbConfigurations`, que deu 40 na primeira iteração da campanha e
20 na do piloto, em ambos os casos igual ao orçamento da iteração dividido por 6, com
`mu = 5`; e `minNbSurvival`, derivado em 5. A fórmula das iterações está confirmada no guia
do pacote; a de `nbConfigurations` o guia remete ao artigo do irace, e com dois pontos ambos
em $j=1$ não dá para distinguir se o divisor é $(\mu+1)$ ou $(\mu + \min(5,j))$.

**Decisão: calibrar antes de relançar.** Criado `tuning/irace/bin/piloto_racing.ps1`, com o
target-runner sintético `bin/piloto/runner_sintetico.py` e o resumidor
`bin/resumir_piloto.py`.

**Por que sintético, e não um piloto com o solver real.** O piloto precisa responder duas
perguntas, e só a segunda depende do solver. Quantas configurações o irace deriva por `mu` é
contabilidade interna: não depende do custo devolvido, e com o solver real custaria horas.
Se o racing elimina depende da razão entre efeito e ruído, e com um runner sintético essa
razão é um botão, então descobre-se de quanto ela precisa ser para o racing funcionar, e
depois mede-se se o solver alcança. Com o solver real as duas coisas vêm misturadas e não se
sabe qual está falhando. O custo sintético é
`base(instância) × (1 + efeito × g(config) + ruído × Z)`, com `g` a distância normalizada a um
ótimo fixo, monótona e sem empates, que é o cenário mais favorável possível ao racing: se ele
não elimina ali, não vai eliminar no solver real. `Z` depende só da semente, de modo que
todas as configurações de um mesmo bloco recebem o mesmo ruído, preservando o pareamento que
o Friedman exige.

**O que o piloto não responde.** Nada sobre a qualidade do ALNS: o solver não roda. Medir o
efeito real dos parâmetros contra o ruído entre sementes é um passo separado, e não precisa
do irace.

**Validado.** O `resumir_piloto.py` foi testado contra as duas corridas reais e reproduz os
números da tabela acima; é o mesmo formato de log.

**Três defeitos corrigidos na primeira execução do piloto** (log em
`outputs/tuning/piloto_racing/20260902_222246_FALHOU_bom`), todos do lado Windows e todos da
mesma família dos que já morderam este projeto:

| Defeito | Efeito | Correção |
|---|---|---|
| `Set-Content -Encoding UTF8` grava **BOM** | a primeira linha do `train.txt` gerado deixava de começar por `#`, e o irace a lia como **caminho de instância** em vez de comentário | escrita por `System.IO.File.WriteAllText` com `UTF8Encoding($false)` |
| `Get-Content -Raw` lê como ANSI no PowerShell 5.1 | os comentários acentuados do `scenario.txt` viravam mojibake no arquivo gerado | leitura explícita em UTF-8, e o cenário gerado passa a conter **só as atribuições**, sem comentário nenhum, o que o deixa ASCII puro |
| `$ErrorActionPreference = "Stop"` com comando nativo | a primeira linha de stderr do Rscript virava erro terminante e matava o script na primeira corrida, com o log cortado no meio e sem mensagem | preferência baixada para `Continue` em volta da chamada, decisão pelo `$LASTEXITCODE`, e as 15 últimas linhas do log impressas na falha |

O `resumir_piloto.py` também passou a localizar a pasta mais recente sozinho quando chamado
sem argumento, porque o `<carimbo>` do exemplo de uso foi colado literalmente.

#### Primeira passada do piloto (02/09, 22:42): 16 corridas, 45 min

**Resolvido, e com fórmula confirmada.** `nbConfigurations` da primeira iteração é
$N_1 = \lfloor B_1/(\mu+1) \rfloor$, com $B_1 = \text{maxExperiments}/\text{nbIterations}$.
Quatro pontos, todos batendo exatamente, com $B_1 = 1200/5 = 240$:

| `mu` | $\lfloor 240/(\mu+1) \rfloor$ | observado |
|---|---|---|
| 5 | 40 | 40 |
| 10 | 21 | 21 |
| 15 | 15 | 15 |
| 20 | 11 | 11 |

Isso fecha a dúvida que restava: o divisor é $(\mu+1)$, e não $(\mu + \min(5,j))$. `mu` é,
portanto, o botão direto para o número de configurações, e não é preciso mais varrer.

**Não resolvido, por defeito meu no runner sintético.** As 16 corridas saíram **idênticas**
entre ruído 0,05 e 0,30, com Kendall W = 1,00 e Spearman = +1,00 em todas. O botão de ruído
não estava ligado em nada.

A causa é conceitual e vale registrar, porque é o tipo de erro que passaria despercebido em
um experimento real. A primeira versão do runner tinha só um termo de ruído, comum a todas as
configurações de um mesmo bloco, com o argumento de "preservar o pareamento do Friedman".
**Isso está errado:** o Friedman opera sobre postos DENTRO do bloco, então um termo comum ao
bloco inteiro é uma transformação monótona que não altera posto nenhum, e o teste não o
enxerga. O que derruba o teste é a **interação configuração x bloco**, que é exatamente o que
uma metaheurística estocástica produz: a mesma configuração com sementes diferentes dá
resultados diferentes, e as diferenças não são um deslocamento comum.

O modelo passou a ser
`custo = base × (1 + efeito × g(config) + bloco × Zb + ruído × Zi)`, com `Zb` dependendo só da
semente (dificuldade da linha, que o Friedman remove de propósito) e `Zi` de (semente,
configuração), semeado por digest SHA-256 porque `hash()` de string é randomizado por
`PYTHONHASHSEED` e cada avaliação do irace é um processo novo.

**Achado que a passada limpa entregou de graça:** no regime sem ruído de interação, o racing
funciona perfeitamente, eliminando de 11 a 22 vezes por corrida e convergindo para **uma**
configuração viva. A máquina do racing está boa; o que falta medir é quanto ruído ela tolera.

**Segunda passada:** `mu` fixo em 5, blocos em {12, 20}, ruído de interação em
{0,05; 0,15; 0,30; 0,60}. Oito corridas, cerca de 23 min.

#### Segunda passada (02/09, 23:56): 8 corridas, 22 min, escala errada

Com o ruído de interação ligado, o Kendall W desabou para 0,08 a 0,15 em **todas** as
corridas, inclusive na de menor ruído, e a eliminação virou ruído puro (5, 1, 3, 3, 2, 0, 3).
Nenhum efeito de `blocos` distinguível. A varredura não cobriu o regime que importa, e a
causa é minha, de novo.

**Concentração de medida.** `g` é a distância normalizada ao ótimo, uma média sobre 8
dimensões, e por isso concentra: medido por Monte Carlo com 200 mil amostras (semente 7),
`g` tem média 0,5698 e desvio de apenas **0,0937**. Com `efeito = 0,20`, o desvio do termo de
sinal era $0{,}20 \times 0{,}0937 = 0{,}0187$, enquanto o menor ruído da varredura tinha
desvio 0,05. A razão sinal/ruído das oito corridas ficou entre **0,37 e 0,03**: todas
dominadas por ruído.

**Correção.** O sinal passou a ser padronizado, $s = (g - 0{,}5698)/0{,}0937$, com média 0 e
desvio 1 sobre o espaço (verificado: média $-0{,}001$, desvio $0{,}996$ em 20 mil amostras).
Com isso `efeito` **é** o desvio-padrão do sinal e a razão `efeito/ruido` **é** a razão
sinal/ruído, diretamente. A varredura passa a ser em SNR: `efeito = 0,10` fixo, ordem de
grandeza medida em `VIX_20232` em 02/09, e ruído em {0,025; 0,05; 0,10; 0,20; 0,40}, dando
SNR de 4 a 0,25. Dez corridas com {12, 20} blocos.

#### Terceira passada (03/09, 08:55): 10 corridas, 28 min, e a resposta

Com o sinal padronizado, a varredura cobriu SNR de 4 a 0,25 e a curva apareceu.

| SNR | `elim` (12 blocos) | `elim` (20 blocos) | vivas (12) | vivas (20) |
|---|---|---|---|---|
| 4,00 | 14 | 13 | 6 | 3 |
| 2,00 | 13 | 17 | 7 | 2 |
| 1,00 | 12 | 11 | 6 | 6 |
| 0,50 | 9 | 9 | 8 | 5 |
| 0,25 | **2** | 5 | 13 | 10 |

**Resultado 1: existe um penhasco, e ele está entre SNR 0,5 e 0,25.** A eliminação fica num
patamar de 9 a 17 eventos enquanto SNR $\ge 0{,}5$ e desaba para 2 a 5 em SNR $= 0{,}25$.

**Resultado 2: a campanha real de 01/09 cai exatamente no ponto de colapso.** Ela usou 12
blocos e fez **2** eliminações; o sintético com 12 blocos faz 2 eliminações em SNR $= 0{,}25$
e 9 em SNR $= 0{,}5$. A estimativa de trabalho, portanto, é que o efeito dos parâmetros no
ALNS é da ordem de **um quarto** do ruído entre execuções. A ressalva: `elim` é estatística
de uma corrida só, e no próprio SNR 0,25 ela deu 2 e 5 nas duas contagens de bloco, então o
número é ordem de grandeza, não medida.

**Resultado 3, RETRATADO no mesmo dia.** A leitura original era: comparando 12 com 20 blocos
no mesmo SNR, as sobreviventes ao final caem em 4 dos 5 níveis e empatam no quinto, média de
8,0 contra 5,2 vivas, e daí a decisão de levar o `train.txt` de 12 para 20 pares.

> **RETRATAÇÃO.** A decisão foi fundada em mecanismo errado, e **o número de linhas do
> `train.txt` não é um teto de blocos**. Verificado nos logs do próprio piloto: com 12 linhas
> declaradas e o dump do cenário confirmando 12 entradas, o racing usou IDs de instância de
> **1 a 19**; com 20 linhas, de 1 a 21. Com `deterministic = FALSE` e
> `sampleInstances = TRUE`, o irace **estende a sequência** além do arquivo, criando pares
> (instância, semente) novos conforme o orçamento permite. Como os dois arquivos têm a mesma
> proporção 50/50 entre `ALG_20232` e `VIX_20232`, ir de 6 para 10 repetições de cada é quase
> um no-op: muda a permutação inicial e as sementes sorteadas, não a composição.
>
> A evidência também era mais fraca do que apresentei: quatro vitórias em quatro comparações
> não empatadas, com **uma corrida por célula**, dá $p \approx 0{,}06$ em teste de sinais. Sem
> mecanismo que a explique, a leitura honesta é **ruído**.
>
> **O `train.txt` fica com 12 linhas.** O que é decisão do projeto no conjunto de treino é
> quais instâncias existem e em que proporção; quantos pares (instância, semente) o racing
> usa é decisão do irace, derivada do orçamento. A limitação real continua sendo **duas
> instâncias distintas**, já declarada nos documentos, e repetição no arquivo não a resolve.

**Resultado 4, e corrige o que eu disse na passada anterior: o Kendall W não serve como
instrumento de inversão.** A sequência medida por SNR decrescente foi 0,32, 0,16, 0,50, 0,20,
0,13, 0,11, 0,11, 0,09, 0,16, 0,09: não é monótona. SNR 2 com 12 blocos deu W = 0,50, acima
do SNR 4, e SNR 0,25 com 12 blocos deu 0,16, acima de SNR 1 e de SNR 0,5. É esperado: W sai
como mediana de cinco valores, cada um medido sobre um conjunto de configurações que encolhe
ao longo da corrida. A ideia de ler o SNR real invertendo $W(\text{SNR})$, que eu propus na
passada 2, **não funciona**. Quem serve é `elim`.

**O que isso decide, e o que não decide.** Depois da retratação do resultado 3 e da medição
de 03/09 sobre `mu`, o que esta passada decidiu de fato foi **nada** sobre o `train.txt`, que
fica com 12 linhas, e a afirmação de que `mu` podia ficar em 5 também caiu: ela não tinha
suporte, porque as dez corridas mantiveram `mu = 5` fixo. A varredura de `mu` no regime real,
feita em 03/09, levou `mu` a 20. **Não** salva o racing: em SNR 0,25 nenhuma contagem de bloco recupera a
eliminação, então a via é elevar o SNR do solver, e não reconfigurar o irace. As duas
hipóteses testáveis para isso são horizonte maior por avaliação, que é a que remete ao
profiling do ALNS, e média sobre múltiplas sementes por avaliação, que eleva o SNR por
$\sqrt{m}$ ao custo de multiplicar o orçamento por $m$, troca ruim.

**Achado que a passada errada entregou mesmo assim, e é relevante.** O W mediano da campanha
**real** de 01/09 foi **0,16**, e o das corridas sintéticas dominadas por ruído ficou em 0,08
a 0,15. O piso de W para 40 configurações é da ordem de 0,1, e a campanha real está
praticamente nele. É evidência, ainda que indireta, de que a campanha real opera em regime
dominado por ruído. A terceira passada produz a curva $W(\text{SNR})$, e daí dá para
**inverter**: ler no gráfico qual SNR corresponde a $W = 0{,}16$ e estimar a razão
sinal/ruído do solver real sem rodar mais nada.

### Medição do custo por avaliação: script novo, e por que a estimativa antiga não podia funcionar (2026-09-03)

**Decisão.** O dimensionamento da campanha deixa de sair de observações avulsas do `--check`
e passa a sair de uma medição da **distribuição** do custo sobre o espaço de busca. Criado
`tuning/irace/bin/medir_custo_avaliacao.py`.

**Por que.** O custo por avaliação depende fortemente da configuração, com **fator de 13**
entre os extremos do espaço (13 s a 168 s, medido em 02/09). Não existe "o custo por
avaliação"; existe uma distribuição, e o modelo do `scenario.txt` foi construído sobre três
observações de uma configuração em uma instância.

> **RETIFICAÇÃO DE 2026-09-03.** A versão original desta entrada afirmava que o modelo "não
> se reproduz", citando 306 s, 90 s e 72 s para a configuração `default`. **A comparação era
> inválida e o erro foi meu:** o `--check` roda 3 jobs em 6 slots e a execução em Linux rodou
> um processo sozinho, enquanto a campanha roda 6 processos disputando a mesma CPU. Medido no
> log da campanha real de 01/09, com `parallel = 6`, o custo por avaliação foi de 447, 426,
> 187 e 192 s nas iterações 1 a 4, com média ponderada de **316 s**. O modelo de 190 a 200 s
> está correto para as iterações 3 e 4; o que está errado é a **parede**, porque foram 13,6 h
> para 932 dos 1200 experimentos, o que extrapola para 17,5 h só de racing. Corrigido também
> o sentido da deriva: o custo **cai** ao longo da campanha, porque o racing concentra nas
> elites, que são mais baratas, então a média sobre amostra uniforme é um teto da parede e
> não um piso.

**O que o script faz.** Sorteia N configurações uniformemente dos domínios do
`parameters.txt`, log-uniforme onde o tipo é `r,log`, descartando as que violam a seção
`[forbidden]`, que é a distribuição da primeira iteração do irace; roda uma avaliação de cada
em cada instância de treino pelo wrapper real, com o orçamento em iterações da campanha e
`--parallel` processos simultâneos, para incluir a contenção; e reporta média, mediana,
quartis, mínimo e máximo por instância, mais o dimensionamento de `maxExperiments` para uma
parede-alvo.

Três decisões de implementação que merecem registro:

| Decisão | Motivo |
|---|---|
| No Windows o padrão é o `target-runner.bat` | o `escolher_runner` do `smoke_test` prefere bash quando há bash no PATH, e com Git Bash instalado isso mediria um wrapper diferente do que o `run_irace.ps1` usa na campanha |
| `TT_IRACE_ITERS` e `TT_IRACE_TEMPO_MAX_S` são sempre definidos, nunca herdados | mesma correção do `run_irace.ps1` de 31/08, quando um teto de 10 s herdado da sessão cortou uma campanha em silêncio |
| Reporta correlação de Spearman entre cada parâmetro e o tempo | a média sobre amostra uniforme vale para a iteração 1; o irace concentra nas elites depois, e se `fracao_destroy` tiver correlação alta, a média é um **piso** da parede, não uma previsão |

**Estado.** Encanamento validado em Linux com `-n 4 --iters 8 --parallel 4`: 8 de 8
avaliações bem-sucedidas, relatório e CSV gerados, e `fracao_destroy` já apareceu com
$\rho = +0{,}80$ contra o tempo, na direção esperada. **A medição de verdade não foi feita**:
precisa rodar na máquina do experimento, com `-n 12 --iters 100 --parallel 6`, e é dela que
sai o `maxExperiments` da campanha. O CSV do teste ficou em
`outputs/tuning/custo/SMOKE_iters8_NAO_E_MEDICAO.csv`.

### Construtivo C3 é estocástico no desempate, e a Tabela 3 do artigo passa a dez sementes (2026-09-03)

**Origem.** Ao medir a FO inicial das instâncias de treino para corrigir a base numérica da
D9, notou-se que a FO do construtivo variava com a semente. O `fo_gulosa_cpp` (C3) estava
documentado como determinístico.

**Causa, localizada.** `timetable/solver/construtivo.py:498`, função
`_selecionar_candidato_menor_fo`: quando dois candidatos empatam na FO dentro de 1e-9, o
desempate é `rng.choice(empatados)`. O docstring da função sempre disse isso; a tabela das
quatro variantes neste arquivo é que estava errada. Verificado por bisseção que a explosão
**não** é a causa: a variação persiste com `explosao_config=None`. C1 foi conferido e é
determinístico de fato.

**Decisão: manter o desempate aleatório e reportar sobre sementes.** Um desempate
determinístico não seria neutro: herdaria a ordem de enumeração do domínio, que é artefato
do parser e da indexação de salas e períodos, não propriedade do problema. Além disso,
tornar C3 determinístico invalidaria todo resultado já produzido, incluindo o oráculo de
regressão e as soluções iniciais do ALNS. O que muda é a **forma de reportar**.

**Medição (2026-09-03).** 5 instâncias x 4 construtivos x 10 sementes (42 a 51), formulação
V3, com explosão. Estatísticas sobre as execuções **viáveis**, porque solução incompleta tem
FO soft artificialmente menor (aula fora não viola restrição flexível). Redução de C3 sobre
C1, por execução:

| Instância | n | média | desvio | mínimo | máximo |
|---|---|---|---|---|---|
| ALG_20232 | 10 | 88,81 % | 2,08 p.p. | 83,11 % | 90,71 % |
| ALG_20241 |  9 | 96,98 % | 3,12 p.p. | 88,82 % | 98,85 % |
| VIX_20232 | 10 | 66,19 % | 5,13 p.p. | 58,73 % | 74,60 % |
| VIX_20241 | 10 | 66,32 % | 5,41 p.p. | 56,14 % | 73,68 % |
| toy_UFES  | 10 | 65,38 % | 9,76 p.p. | 46,15 % | 76,92 % |

A conclusão do artigo não muda de sinal: C3 domina em toda semente de toda instância. O que
muda é que a afirmação deixa de ser um sorteio apresentado como propriedade. Os 98,2 % que o
artigo reportava eram a semente 42 em `ALG_20241`, um valor acima da média (96,98 %) e
abaixo do melhor caso (98,85 %).

**Achado colateral, e mais sério: a alocação nem sempre é completa.** O artigo afirmava
completude idêntica para C1 a C4 nas cinco instâncias, a partir da semente 42. Sobre dez
sementes:

| Instância | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| toy_UFES  | 10/10 | 10/10 | 10/10 | 10/10 |
| ALG_20232 | 10/10 |  9/10 | 10/10 |  9/10 |
| ALG_20241 | 10/10 |  9/10 |  9/10 |  **3/10** |
| VIX_20232 | 10/10 | 10/10 | 10/10 | 10/10 |
| VIX_20241 | 10/10 | 10/10 | 10/10 | 10/10 |

A falha é sempre de uma ou duas aulas. Verificado que `hard_ok = False` decorre
**exclusivamente de RF1** (aula não alocada) e nunca de conflito entre as aulas já alocadas:
em `ALG_20232` com C4 e semente 45, as violações são `RF1: Aula não alocada: SOPER#1` e
`SOPER#2`, e nada mais. **Não afeta a campanha do irace**, que usa só C3, e C3 completa
10/10 nas duas instâncias de treino. Afeta a avaliação final, porque C3 falha em 1 de 10
sementes em `ALG_20241`, que é instância de teste, e o `target_runner` devolve
`CUSTO_INVIAVEL = 1e12` quando `hard_ok` é falso. Se o ALNS não recuperar a aula, a
configuração é eliminada por motivo alheio aos seus parâmetros. Item aberto em
`PENDENCIAS.md`.

**Alterações no artigo (`tabela_horario.tex`).**

| Onde | O que |
|---|---|
| Tabela 3 | passa a média, desvio, melhor, pior e `n` viável sobre 10 sementes; C1 em execução única; coluna de tempo removida da tabela e reduzida a uma frase, para não misturar ambientes |
| Tabela 4 | deixa de ser "idêntica para C1--C4" e passa a taxa de completude por instância e construtivo |
| Instâncias e Configuração | "Semente padrão: 42" vira "Sementes: 42 a 51" |
| Discussão, qualidade | os cinco percentuais viram média com desvio, mais o pior caso observado |
| Discussão, trade-off | "redução de até 98 %" vira "reduções médias de 65 % a 97 %" |
| Discussão, limites | a completude passa a ser afirmada por construtivo, não em bloco |
| Conclusão (i) e (iii) | mesma correção, com a exceção de C4 em ALG_20241 declarada |
| Trabalhos futuros | a análise sobre múltiplas sementes deixa de ser trabalho futuro para C2/C3/C4, porque foi feita; o que fica é estendê-la às soluções refinadas, com teste pareado |

**Verificação.** As duas tabelas novas foram compiladas isoladamente com `booktabs` e
`multirow` na largura de texto real do template SBPO (433,12 pt, medida carregando
`sbpo-template.sty`): sem `Overfull` após fixar `\tabcolsep` em 4 pt na Tabela 3. A
compilação completa do artigo não roda nesta máquina (faltam `algorithm.sty` e
`babel-portuguese`) e precisa ser conferida no ambiente do autor.

### D9: cronograma de resfriamento parametrizado pela razão de declínio (2026-09-02)

**Decisão.** `taxa_resfriamento` e `temperatura_minima` **saem do espaço de busca do irace**
e passam a ser **derivados** de um único parâmetro sintonizado, a **razão de declínio**
`rho = T_final / T_0`, e do orçamento em iterações `I`:

    T_min = rho * T_0                beta = rho^(1/I)

`rho` é declarado ao irace como `r,log (0.0001, 0.1)`. O espaço cai de **9 para 8
parâmetros**, e a razão experimentos por parâmetro sobe de 1200/9 = 133 para 1200/8 = 150,
sem alterar `maxExperiments` (a parede de 12 h é o limite da máquina).

**A recorrência do resfriamento NÃO muda:** segue `T ← max(T_min, β·T)`, geométrica, idêntica
ao pseudocódigo aprovado. Muda apenas **como β e T_min são obtidos**, o que é derivação de
calibração e não esquema novo. Não confundir com `resfriamento_modo="adaptativo"`, que
recalcula a taxa a cada iteração e segue fora da versão-base.

**Origem.** Revisão dos tipos do espaço de busca pedida na reunião com os professores (ver a
entrada abaixo). A revisão de tipo não encontrou nada a corrigir; encontrou dois defeitos de
**domínio**, com a mesma causa raiz: os dois parâmetros estavam declarados em termos
absolutos, enquanto `T_0` passou a ser derivada da FO inicial em 2026-09-01. Cronograma com
ponto de partida relativo e trajetória absoluta não fecha.

**Os números.** `T_0 = -X·f(s_0)/ln(0,5)` (`alns.py`, modo auto) com `X = 0,05`, sob
`I = 100`. As FO iniciais foram **medidas** em 2026-09-02 com `fo_gulosa_cpp` e semente
1234567, sob o protocolo do `target_runner`, e os `T_0` conferidos no `cronograma_efetivo` da
execução:

| Instância | f(s_0) medido | T_0 medido | β máximo que completa o declínio (T_min = 0,05) |
|---|---|---|---|
| VIX_20232 | 19   | 1,3706 | 0,967 |
| ALG_20232 | 1790 | 129,12 | 0,924 |

- **Defeito 1.** Alcançar `T_min = 1` em ALG dentro de 100 iterações exige
  `beta <= exp(-ln(129,12)/100) = 0,953`. Acima disso, 46,9% da amplitude do domínio
  (0,900 a 0,999), o SA operava a temperatura quase constante: com `beta = 0,999`,
  `T_100 = 0,905·T_0`, ou 116,9 em ALG. Passeio aleatório do início ao fim da avaliação.
- **Defeito 2.** `T_min = 1,0`, topo do domínio antigo, valia 73% de `T_0` em VIX e 0,77% em
  ALG. O teto conjunto de β na tabela acima (0,924) **exclui o default do projeto**, 0,97.

**CORREÇÃO DE BASE, e ela é minha.** A primeira versão desta entrada usava `f(s_0)` ~15 e
~1400, tirados da nota de 2026-09-01 no `parameters.txt`. Aquelas faixas ("VIX de 11 a 19",
"ALG de 1300 a 1445") são de custo **final**, pós-ALNS, e `T_0` sai da FO **inicial**, que é
maior. Os números acima são a base correta. Nenhuma conclusão mudou de sinal e todas ficaram
um pouco mais fortes (a faixa inoperante passou de 44,5% para 46,9% da amplitude). A nota de
01/09 no `parameters.txt` recebeu a ressalva, porque ela também sustenta a decisão de fixar
`temperatura_inicial_modo = "auto"`, cuja conclusão continua válida: as duas instâncias estão
separadas por um fator de 94 em FO inicial, ainda cerca de duas ordens de grandeza.

**Por que derivar e não reduzir os domínios (opção B, descartada).** Um domínio fixo de β só
é válido para um par `(T_0, I)`. Como `T_0` é derivada **por instância**, o intervalo
operante muda de instância para instância (0,970 contra 0,927), e qualquer alteração futura
do orçamento por avaliação invalidaria o domínio outra vez, em silêncio. Com `rho` o
parâmetro sintonizado é **invariante ao horizonte**: um `rho` calibrado em `I = 100` conserva
o significado sob outro `I`, o que importa porque a avaliação final não roda no mesmo
orçamento da sintonia.

**Por que não ligar o resfriamento adaptativo (opção C, descartada).** `_cooling_rate_iteracao`
(`alns.py`) já implementa `rho_i = (T_end/T_i)^(1/mu_i)`, `mu_i = nu·(1 - t_i/t_end)`, de
Kiefer (2017, Sec. 3.1.2) sobre Lewis e Thompson (2015), e resolve o mesmo problema. É um
**esquema de resfriamento diferente** do pseudocódigo aprovado e foi declarado fora da
versão-base em 2026-08-12 e 2026-08-25. Ligá-lo reabriria decisão fechada e faria a
dissertação reportar resultado de um método que o texto não descreve. Fica para a etapa de
melhorias, onde ganha um confronto natural sob orçamento igual: taxa derivada uma vez
(esta decisão) contra taxa recalculada por iteração.

**Nomenclatura.** "Razão de declínio", não "de descenso" (preferência de redação, 2026-09-02).
Identificador no código e no switch do irace: `razao_declinio` / `--razao-declinio`.

**O que mudou, arquivo por arquivo.**

| Arquivo | Mudança |
|---|---|
| `timetable/solver/alns.py` | parâmetro `razao_declinio: Optional[float] = None`; derivação após o cálculo de `T_0`, com validação de domínio (0,1) e de `iters > 0`; novo campo `cronograma_efetivo` em `ResultadoALNS` |
| `timetable/solver/config.py` | `"razao_declinio": None` em `PARAMETROS_ALNS` |
| `scenarios/alns_proposto/parameters.txt` | saíram `taxa_resfriamento` e `temperatura_minima`; entrou `razao_declinio "--razao-declinio " r,log (0.0001, 0.1)` |
| `scenarios/alns_proposto/default.txt` | duas colunas viraram uma, valor `0.0476` |
| `scenarios/alns_proposto/scenario.txt` | contagem 9 → 8 parâmetros e aritmética do orçamento |
| `tests/test_solver_interface.py` | 4 guardas novas (aritmética da derivação, `None` preserva o esquema absoluto, rejeição de domínio inválido, e guarda estrutural de que os dois parâmetros não voltem ao `parameters.txt`) |

**PADRÃO `None` DE PROPÓSITO, e é a contrapartida a declarar.** A derivação pressupõe que a
rodada termine pelo orçamento em **iterações**, o que vale na campanha (`--iters` com
`max_iters_sem_melhoria` desativado e `tempo_max_s` só como teto). Em produção o corte pode
vir de `tempo_max_s` antes de `iters`, e aí β sairia de um horizonte nominal que a rodada não
cumpre: o declínio ficaria truncado. Por isso `PARAMETROS_ALNS` mantém `None` (esquema
absoluto) e a derivação é acionada explicitamente pelo target-runner do irace. Consequência
direta: **a validação de transferência (`default` × `sintonizado`) precisa rodar com
orçamento em iterações**, ou o `rho` sintonizado não descreve o cronograma da rodada de
avaliação. Item aberto em `PENDENCIAS.md`.

**Default `0.0476`: preserva o comportamento, não o número nominal.** É `0,97^100`, o
declínio que o default do projeto (`beta = 0,97`) produz em `I = 100`, então a linha de base
do racing executa a mesma trajetória de temperatura de antes. O `T_min` efetivo do default
passa a **0,0652** em VIX e **6,146** em ALG (contra 0,05 absoluto nas duas), que é a
correção pretendida. Conferido em execução, não por conta: β derivado = 0,0476^(1/100) =
0,970010, e o `cronograma_efetivo` registrou `Tmin = 0,065239` em VIX e `6,14617` em ALG, com
`T_I` coincidindo com `T_min` ao fim das 100 iterações nas duas. Mesmo critério da nota histórica de 2026-09-01 sobre
`selecao_reativa_b`.

**Verificação executada.** Suíte completa verde com `PYTHONHASHSEED=0`: 31 testes, 1 xfail
esperado (`CC_20262`), e o **oráculo de regressão da toy_UFES permanece em FO best 5,0**, ou
seja a refatoração do bloco de `T_0` não alterou a trajetória do solver. `smoke_test.py` no
cenário `alns_proposto`: 8 parâmetros lidos, `default.txt` coerente com `parameters.txt`, e
4/4 avaliações do `target-runner` bem-sucedidas enviando 8 switches.

**`--check` do irace 4.4.3 na máquina do experimento (2026-09-02): passou.** O irace leu
`razao_declinio` como `type "r"`, `domain [1e-04, 1e-01]`, `transform "log"` com
`lower = -9,2103` e `upper = -2,3026`, que são `ln(1e-4)` e `ln(1e-1)`; o `default.txt` de 8
colunas entrou como candidata inicial com `razao_declinio = 0.0476`; e as três avaliações do
`target-runner.bat` enviaram os 8 switches e retornaram custo.

**Suspeita levantada pelo `--check`, e descartada por medição.** As três configurações
devolveram custo **idêntico**, 11,0 em `VIX_20232`, o que sugeriria que a instância satura em
100 iterações e não discriminaria configurações no racing. Não satura. Medido com a mesma
semente (1234567), 100 iterações, variando a configuração:

| Configuração | FO best | tempo |
|---|---|---|
| `default` (rho = 0,0476) | 19 → **11** | 72 s |
| canto frio, destruição mínima | 19 → **13** | 13 s |
| canto quente, destruição máxima | 19 → **14** | 168 s |

O empate do `--check` é artefato da amostra inicial do irace, que caiu na região central do
espaço. O que separa as configurações é o tamanho da destruição, não o cronograma.

**Efeito colateral quantificado na mesma medição:** o custo por avaliação varia por um
**fator de 13** (13 s a 168 s) entre os extremos do espaço. O orçamento em iterações iguala
iterações, não trabalho. Isso já constava do cabeçalho de `target_runner.py` como
contrapartida qualitativa da mudança de unidade de 2026-09-01; agora tem número, e vai
declarado no texto.

### Precedente bibliográfico para o espaço de busca do irace, e o defeito de domínio que ele revelou (2026-09-02)

**Origem.** Reunião com os professores da UFES. Pedido: avaliar se o **tipo** declarado de
cada parâmetro entregue ao irace (inteiro, real, categórico) é o adequado, tomando como
referência Ribeiro, Kampke e Mauri (2025), DOI 10.59254/sbpo-2025-212456, que sintoniza por
irace um híbrido ILS + SA para o Problema de Tabela-Horário de Jogos da Superliga
Brasileira de Voleibol e publica tipo, intervalo e valor calibrado dos seis parâmetros.

**Decisão 1: o trabalho entra como precedente bibliográfico, não como fonte de critério.**
Adicionado às referências da dissertação e do artigo (`ribeiro:25`), junto com o artigo do
próprio irace (`lopez-ibanez:16`), que ainda não constava de nenhuma das duas bibliografias.
Redação incluída em três lugares:

| Onde | O que |
|---|---|
| `ch2-literatura.tex` | seção "Sintonia automática de parâmetros": o que o trabalho faz, o que dele se reaproveita, e as duas ressalvas |
| `ch4-avaliacao.tex` | seção "Calibração dos parâmetros": o domínio de beta, o precedente e a verificação própria |
| `tabela_horario.tex` | uma frase no parágrafo dos parâmetros padrão do ALNS |

**Por que precedente e não fonte.** O artigo não justifica nenhum dos seis intervalos: a
Seção 5.1 informa que "são definidos os intervalos possíveis" e exibe a tabela, sem análise
de sensibilidade nem medição do que o domínio produz. Citar o intervalo como argumento
("adotamos o intervalo de X") terceiriza uma justificativa que o texto citado não tem. A
forma adotada na redação é **precedente mais verificação própria**: registra-se a
coincidência com a literatura e mede-se, no orçamento desta campanha, o que o domínio faz.

**Decisão 2: os tipos declarados no `parameters.txt` ficam como estão.** Revisão dos nove
parâmetros do espaço: `i` para contagens (`minimo_destroy`, `repair_k_regret`,
`repair_noise_prioridade`), `r` para grandezas contínuas, `r,log` para
`penalidade_nao_alocada`, que atravessa duas ordens de magnitude. Nenhum ajuste necessário.

Duas escolhas do trabalho citado **não** são replicadas, e o motivo vai declarado em
`ch2-literatura.tex`: `N_v` e `T_inicial` estão declarados como **categóricos** sobre grades
finitas, embora sejam grandezas numéricas ordenadas de efeito monotônico. O irace amostra
parâmetro categórico de uma distribuição discreta por nível, sem noção de vizinhança, ao
contrário de real e inteiro, cuja amostragem se concentra em torno das configurações elite
(López-Ibáñez et al., 2016). Declarar grandeza ordenada como categórica descarta a ordem
que o procedimento usaria para refinar o domínio. Se o motivo da grade era cobrir ordens de
magnitude, o recurso correto é escala logarítmica sobre domínio contínuo, que é o que o
projeto já faz em `penalidade_nao_alocada`.

**O que a revisão encontrou de fato, e não era o tipo.** Dois defeitos de **domínio**, com a
mesma causa raiz: `taxa_resfriamento` e `temperatura_minima` estão declaradas em termos
absolutos, enquanto T0 passou a ser derivada da FO em 2026-09-01 e o orçamento por avaliação
é de 100 iterações. Com `T0 = -X f(s0)/ln(0,5)` (`alns.py:1770`), `X = 0,05` e as FO de
referência do treino (VIX_20232 ~15, ALG_20232 ~1400), T0 vale 1,08 e 101. Daí:

- **beta:** completar o declínio até `T_min = 1` em ALG dentro de 100 iterações exige
  `beta <= 0,955`; acima disso (44,5% da amplitude do domínio atual) o SA opera a
  temperatura quase constante. Com `beta = 0,999`, `T_100 = 0,905 T0`.
- **T_min:** o valor 1,0 do domínio é 93% de T0 em VIX e 1% de T0 em ALG. Mantido
  `T_min = 0,05`, o teto de beta que permite completar o declínio é 0,970 em VIX e 0,927 em
  ALG, e o teto conjunto exclui o default do projeto (`taxa_resfriamento = 0,97`).

**Registrado como decisão D9 e fechado no mesmo dia**, com a reparametrização do cronograma
pela razão de declínio. A entrada da D9 está acima, com as alternativas descartadas, os
números e o que foi alterado no código.

**Nota de rastreabilidade.** As decisões de 2026-09-01 (orçamento por iterações, saída de
`selecao_reativa_b`, `selecao_reativa_delta`, `temperatura_inicial_modo` e
`temperatura_inicial` do espaço de busca) estão documentadas **apenas** nos comentários de
`parameters.txt`, `scenario.txt` e `target_runner.py`, e não têm entrada neste arquivo. As
justificativas ali são completas e com números medidos; falta a entrada no registro
histórico.

### Migração do cenário para o irace 4.x, e cinco defeitos que ela revelou (2026-08-26)

**Contexto.** O cenário do irace foi escrito para a série 3.x e nunca havia sido lido pelo
R: o `smoke_test.py` cobre o encanamento Python, não a leitura do cenário. Ao instalar
**irace 4.4.3 sobre R 4.6.1** e rodar `--check`, apareceram cinco defeitos em sequência.
Nenhum deles era detectável do lado do Python, e **três abortariam a campanha de 16 h**.

| # | Sintoma no `--check` | Causa | Correção |
|---|---|---|---|
| 1 | `unknown variables: digits, forbiddenFile` | as duas opções saíram do `scenario.txt` na v4.0 | `digits` foi para a seção `[global]` e as restrições para `[forbidden]`, ambas dentro do `parameters.txt` |
| 2 | `Expected '\|' before condition ... ',log'` | na v4 a escala log é do **tipo**, não do domínio | `r,log (100, 10000)` em vez de `r (100, 10000, log)`; as três linhas idênticas em `_futuro/alns_sbpo/parameters.txt` também |
| 3 | `execution directory 'execDir' does not exist` | o `execDir` do cenário é resolvido a partir do diretório **do arquivo de cenário**, não do diretório de trabalho | os launchers passam `--exec-dir` sempre |
| 4 | `cannot create 'logFile'` | o `logFile` é resolvido relativo ao `execDir`, então passar o caminho completo o duplica | `--log-file irace.Rdata`, só o nome |
| 5 | `token inesperado (esperava --switch): '1001'` | `parse_known_args` empurra o primeiro posicional para `extras` quando um switch desconhecido antecede o bloco posicional | as duas chaves fixas foram para **depois** de `"$@"` / `%*` nos wrappers |

O defeito 4 existia **igual** no `run_irace.sh`, que passava `"${EXECDIR}/irace.Rdata"`. A
campanha real teria abortado na largada.

**Correção de uma avaliação minha.** Eu havia classificado o risco da incompatibilidade
3.x para 4.x como baixo, com o argumento de que o `smoke_test.py` cobria o caminho. Cinco
defeitos depois, o argumento estava errado no mérito: o smoke test cobre o wrapper e o
solver, e a leitura do cenário pelo R era justamente o trecho não exercitado. Fica a regra:
**mudança de versão maior de dependência externa não tem risco estimado, tem risco
medido**, e a medição é rodar `--check`.

**`targetRunnerRetries = 2`.** Uma avaliação que falhe por motivo transitório (lock de
arquivo no Windows, processo morto pelo SO) não deve derrubar campanha de 16 h. Com o
default 0, o irace aborta na primeira falha. O nome da opção foi confirmado na saída do
`--check`, não suposto.

**Custo medido, e o orçamento revisto.** 65 s por avaliação com `tempo_max_s = 60`, medido
no Windows do experimento (os 5 s de folga são carga da instância mais escrita do JSON).
Logo `3600 × 65 s = 65 h` de CPU e **~16,3 h de parede** com `parallel = 4`, não as 15 h
que o cenário declarava. O comentário de orçamento do `scenario.txt` também justificava os
3600 experimentos por **18** parâmetros, número anterior à redução para 13; foi reescrito.
Mantivemos 3600 (piso da regra prática é `200 × 13 = 2600`): 277 experimentos por parâmetro
em vez de 200 custa 1000 avaliações e evita eliminar candidata boa por falta de replicação.

**`run_irace.ps1`.** Equivalente PowerShell do launcher, para a máquina do experimento, que
é Windows. Diferenças todas por causa do sistema: `TT_PYTHON = python` (o `python3` do
Windows é o stub da Microsoft Store), `target-runner.bat` em vez do wrapper bash, e o irace
chamado por `Rscript -e "irace_cmdline(...)"` porque o executável `irace` não entra no PATH
no Windows. Tem também `-MaxExperiments`, que sobrepõe o `maxExperiments` **por linha de
comando**: editar o `scenario.txt` para um piloto e esquecer de reverter é como se roda a
campanha final com orçamento de piloto sem perceber.

**Resolução do `Rscript` independente de PATH.** O instalador do R no Windows não adiciona
`R-x.y.z\bin` ao PATH, e alterar o PATH de usuário **não afeta terminal já aberto**: o
VSCode captura o ambiente ao iniciar e repassa aos terminais filhos, então terminal novo em
janela antiga continua sem ver o R. Diagnosticado na prática, com o PATH de usuário já
gravado corretamente e o `Rscript` ainda irreconhecível. O launcher passou a resolver o
caminho por conta própria, com precedência `TT_RSCRIPT` > PATH > instalações padrão (versão
mais nova primeiro, ordenada por número e não alfabeticamente, senão `R-4.10.0` perderia de
`R-4.6.1`). Ganho colateral que motivou preferir isso a só arrumar o PATH: **o caminho
resolvido vai para o manifesto**, então o registro passa a dizer qual R rodou a campanha,
o que hoje era lacuna quando há mais de uma instalação.

**Dois defeitos a mais, achados na mesma revisão.** (a) O modo `--check` do `run_irace.sh`
chamava `irace --scenario ... --check` sem `--exec-dir`, `--log-file` nem `--target-runner`,
ou seja, falharia com o mesmo erro 3 da tabela; (b) a invocação principal do `.sh` também
não passava `--target-runner`, dependendo do que o `scenario.txt` declara. Ambas corrigidas,
com `TT_TARGET_RUNNER` como escape e verificação de existência do wrapper antes de chamar o
R.

**Estado.** `--check` passa (`Check successful`). Falta rodar o piloto.

---

### Harness de sensibilidade, teste de ponta a ponta e suíte de volta ao verde (2026-08-26)

**1. `repair_ops_ativos` no `alns_search`.** Parâmetro novo, simétrico ao
`destroy_ops_ativos` que já existia, com a mesma validação de nomes e a mesma
semântica: `None` = todos os reparos, lista = subconjunto. Existe para permitir a
remoção um-a-um dos reparos na análise de sensibilidade. `None` é o default, então
**nenhum comportamento mudou**: a regressão bit-a-bit do ALNS na `toy_UFES` sob
`PYTHONHASHSEED=0` continua idêntica. Como o adaptador em `solver/base.py` usa
`_filtrar_params(alns_search, params)`, a chave passou a ser aceita automaticamente pela
via de configuração, sem tocar no `PARAMETROS_ALNS`.

**2. `scripts/sensibilidade_operadores.py`.** Roda o ALNS de produção em 1 + 16 + 11 = 28
configurações: a linha de base e cada portfólio menos um operador. Substitui a análise
arquivada em `legacy/analise_sensibilidade/`, que rodava sobre o `alns_kiefer`, uma
implementação paralela e não a de produção.

Decisões embutidas no script:

- **Comparação pareada.** A linha de base e cada configuração reduzida compartilham o par
  (instância, semente). O efeito de remover um operador é a diferença de custo **dentro do
  mesmo par**, não a diferença entre médias de amostras independentes. Delta positivo
  significa que remover o operador piorou a solução, ou seja, que ele contribui.
- **Mesma função de custo do tuning:** `FO + 1e6 × não alocadas`, e `1e12` se violar hard.
  As constantes são as de `tuning/irace/target_runner.py`, com comentário avisando que
  divergir faz sensibilidade e tuning ranquearem por funções diferentes.
- **Dois modos.** `--modo triagem`: 60 s, 3 sementes, **só as 2 instâncias de treino**.
  `--modo definitiva`: 300 s, 5 sementes, as 4 instâncias. A triagem usa só o treino porque
  ela *altera o algoritmo*; a definitiva mede um algoritmo já fechado.
- **Manifesto por execução** com commit, host, plataforma, Python, sementes e orçamento, no
  mesmo espírito do `run_irace.sh`. Saídas em
  `outputs/analises/sensibilidade/<carimbo>_<modo>/`: `rodadas.csv` (uma linha por rodada)
  e `resumo.csv` (uma linha por operador).
- Uma rodada que estoure exceção é registrada e **não derruba a campanha**.

Validado com um smoke test na `toy_UFES` (1 semente, 0,6 s por rodada, 2 processos):
28 rodadas, os dois CSVs escritos, estatística pareada calculada. Os números de um smoke
test desse porte não têm significado, e o próprio relatório deixa isso evidente.

**3. `tests/test_pipeline_e2e.py`.** Quatro testes que exercitam `run_instance` de ponta a
ponta na `toy_UFES`, com ALNS desligado e saídas em diretório temporário: o pipeline
completa, o JSON de run é escrito, os quatro construtivos produzem solução viável e a FO do
`fo_gulosa_cpp` em v3 é 6,0. É o teste que faltava: os que existiam exercitavam os
componentes e passavam todos, enquanto o orquestrador estava quebrado desde 21/07.

**4. A suíte estava vermelha, e não era por causa disso.**
`test_parser.py::test_parse_instancia[CC_20262.txt]` falhava no assert
`problema.salas or problema.laboratorios`, porque a instância não tem nem sala nem
laboratório. A falha existe desde que a `CC_20262` entrou no repositório, em 03/08. Uma
suíte vermelha por um dado que a coordenação ainda não forneceu treina a equipe a ignorar
falha de teste, que é como o `NameError` de julho passou cinco semanas invisível.

Correção: a parametrização passou a marcar instâncias sabidamente incompletas com
`xfail(strict=False)`, num dicionário `INCOMPLETAS` que registra o **motivo** de cada uma.
No dia em que a `CC_20262` for regenerada, o pytest reporta `XPASS`, que é o aviso de que a
marca pode sair. Resultado atual: **27 passed, 1 xfailed**.

---

### Pipeline destravado: `NameError` que abortava toda execução (2026-08-25)

**Defeito.** Toda chamada de `run_instance` abortava no fim, ao montar o dicionário
`summary`, com `NameError: name 'path_xlsx' is not defined`
(`timetable/experiments/runner.py:981`).

**Causa.** O commit `e3ec4de` (2026-07-21, "refactor(export): remove exportadores
Excel/PDF nao consumidos") removeu a definição da variável e deixou a referência.
Confirmado por `git log -S "path_xlsx" -- timetable/experiments/runner.py`.

**Impacto, medido e não estimado.** O log mais recente em `outputs/logs/runs/` era de
**2026-07-16**, cinco dias antes do commit. Nenhuma execução completou entre 21/07 e
25/08: as exportações eram gravadas, o trabalho era feito, e o processo morria antes de
escrever o JSON de run, encerrando com código de erro. Numa execução multi-instância a
primeira instância derrubava a corrida inteira.

**Correção.** Três linhas: `path_xlsx: Optional[Path] = None` antes do bloco de
exportação, atribuição após exportar o melhor construtivo, e guarda no `summary`. Validado
com `python -m timetable.cli data/instances/toy_UFES.ctt --alns-variante nenhum --seed 42`:
roda ponta a ponta, FO 26,0 / 45,0 / 6,0 / 18,0 em v3, e o JSON volta a ser escrito.

**Lacuna que permitiu o silêncio.** A suíte `tests/` não tem teste de ponta a ponta de
`run_instance`. O teste mais barato imaginável, rodar a `toy_UFES` e verificar que o JSON
existe, teria pego isso em 21/07. Registrado como pendência ALTA.

---

### Aritmética das estimativas corrigida: o experimento roda sobre 4 instâncias (2026-08-26)

**Correção.** As estimativas de custo registradas nas decisões D1 e D8 falavam em "5
instâncias", contando a `toy_UFES`. Ela é resolvida trivialmente (FO ótima 5,0 em segundos)
e serve **apenas ao smoke test**, então não entra em campanha nem na análise de
sensibilidade. O experimento
roda sobre **4 instâncias reais**: `ALG_20232` e `VIX_20232` no treino, `ALG_20241` e
`VIX_20241` no teste.

**Instâncias fora do experimento, com o motivo medido:**

| Instância | Aulas | Alocadas | Situação |
|---|---|---|---|
| `CC_20262` | 76 | **0** | seções `SALAS:` e `LABS:` contêm apenas comentários `PENDENTE UFES`. Sem sala, nada é alocável. Depende de a coordenação informar as salas. |
| `ALG_20261` | 91 | **90** | inviável para o pipeline: 1e12 em 3 sementes de 20 min. Ver entrada dedicada. |

Ambas medidas em 2026-08-26, semente 42, formulação v3.

**Números corrigidos:**

| Etapa | Antes (5 instâncias) | Agora | Parede @4 |
|---|---|---|---|
| Triagem de sensibilidade (60 s, 3 sementes) | 420 rodadas | **168** (só as 2 de treino) | 0,7 h |
| Análise de sensibilidade definitiva (5 min, 5 sementes) | 700 rodadas | **560** (as 4) | 11,7 h |
| Validação de transferência (20 min, 10 sementes) | 3 instâncias de teste | **2** | 3,3 h |

**Ponto metodológico que apareceu junto.** A **triagem de sensibilidade** usa apenas as 2
instâncias de **treino**, e não as 4. A razão: a triagem *altera o algoritmo*, removendo
operadores. Decidir essa remoção olhando o desempenho nas instâncias de teste faria o
conjunto de teste influenciar o desenho do método, que é a mesma contaminação que a regra
"instâncias do tuning não entram na avaliação final" existe para evitar. A análise de
sensibilidade definitiva é diferente: ela **mede** um algoritmo já fechado e é reportada
por instância, então cobre as 4.

---

### `ALG_20261` retirada do conjunto de teste por inviabilidade medida (2026-08-26)

**Decisão.** `ALG_20261` sai do `test.txt`, como se fez com `CC_20262`. O conjunto de teste
fica com `VIX_20241` e `ALG_20241`, uma instância por campus.

**Evidência.** Caracterização feita em 2026-08-25, semente 42: dos 4 construtivos, três
param em 90 das 91 aulas e o `fo_elite` em 89. A aula que falha é sempre a mesma,
`REDESCOMP#2`, com motivo `RFt3 Recurso ocupado: lab1/lab3 no período (2,4)`. A explosão,
com profundidade ilimitada, não resolve. Em 2026-08-26 o ALNS foi executado com o orçamento
final de **20 min em três sementes** (42, 7 e 123), na máquina do autor: as três devolveram
custo **1e12**, ou seja restrição rígida violada. A semente 42 encerrou em 694 s, antes do
teto, por estagnação (`max_iters_sem_melhoria`).

**Por que isso inviabiliza o uso como instância de teste.** O `target_runner` devolve 1e12
quando a solução final viola hard. Com todas as configurações empatando no teto, a
instância não discrimina nada e ainda desloca a média do conjunto de teste. É o mesmo
critério que excluiu a `CC_20262`.

**Diagnóstico estrutural: o problema está no dado.** O turno noturno tem 10 períodos
(horários 4 e 5, cinco dias). Contando sobre `data/instances/ALG_20261.txt`:

| Recurso ou currículo | Demanda | Oferta | Ocupação |
|---|---|---|---|
| Currículo SI_2 | 10 aulas | 10 períodos | **100%** |
| Currículo SI_4 | 10 aulas | 10 períodos | **100%** |
| Currículo SI_6 | 10 aulas | 10 períodos | **100%** |
| Laboratórios com capacidade ≥ 40 (`lab1`, `lab3`) | 18 aulas noturnas | 20 slots | 90% |
| Sala com capacidade ≥ 70 (`S4`), demanda só do SI_2 | 8 aulas | 10 períodos | 80% |

Três currículos saturam **100%** dos períodos do turno: os alunos teriam aula em todos os
horários de todos os dias, sem uma única janela. Isso é implausível para uma grade real e
aponta para o noturno estar modelado com horários de menos, não para uma limitação do
solver. Some-se a isso que `PROG1MAT`, que exige laboratório para 40 alunos, está fixada em
(2,4) e (4,4), consumindo um dos dois laboratórios grandes justamente no período em que o
`REDESCOMP#2` falha.

**Perguntas a levar à coordenação, antes de qualquer tentativa de reativar a instância:**
(1) o turno noturno tem mesmo apenas 2 horários por dia? (2) `REDESCOMP` tem mesmo 40
alunos, ou caberia em `lab2` (30), o que soltaria a restrição mais apertada? (3) as aulas
fixas de `PROG1MAT` em (2,4) e (4,4) são imutáveis?

**Precedente.** É a terceira instância em que uma falha sistemática de alocação se revelou
inconsistência no dado, e não limitação do método: `VIX_20232`, `VIX_20241` (corrigidas em
julho) e agora `ALG_20261`. O padrão vale como observação metodológica na dissertação.

**Consequência sobre D7.** Com o teste em 2 instâncias, a decisão de reportar por instância
e adiar o teste agregado, tomada em 26/08, fica ainda mais necessária.

---

### Reporte do confronto final: descritivo agora, teste agregado adiado (2026-08-26)

**Decisão.** A campanha roda no cronograma atual. A tabela final da dissertação reporta,
**por instância**: média, desvio, melhor, pior sobre as sementes, e gap para o melhor valor
conhecido. O **teste de significância agregado** entre instâncias fica adiado para quando
houver mais instâncias reais de teste, e isso é declarado no texto como trabalho futuro.

**Por quê.** O conjunto de teste tinha 3 instâncias quando esta decisão foi tomada, e
ficou com **2** horas depois, quando a `ALG_20261` se mostrou inviável (entrada acima). Um
teste de Friedman com 2 ou 3 blocos tem poder baixo e o p-valor é frágil. Adiar o teste é
mais honesto do que publicá-lo fraco, e adiar **o teste** não é adiar **o trabalho**: a
campanha e o reporte descritivo seguem normalmente. A retirada da `ALG_20261` só reforça a
decisão.

**O que isso NÃO afeta.** O `testType = "friedman"` do `scenario.txt` governa o **racing**,
onde os blocos são os 12 pares (instância, semente) do treino e há amostra suficiente. A
decisão acima é sobre a tabela final, que é outra coisa.

**Alternativa considerada e descartada.** Segurar a campanha até existirem mais instâncias
reais. Descartada porque a `CC_20262` depende de a coordenação da UFES responder sobre as
seções `SALAS:`/`LABS:` vazias, pendência aberta desde 13/08 e sem prazo, e a `ALG_20261`
pode ser inviável. Amarrar o cronograma a um evento de terceiros sem data custaria mais do
que o rigor adicional entregaria.

**Compromisso registrado.** Quando o conjunto de teste crescer, aplicar Friedman com
pós-teste sobre as instâncias, ou Wilcoxon pareado sobre as sementes dentro de cada
instância, o que a amostra sustentar.

---

### Instâncias de treino: limitação aceita, e uma afirmação falsa corrigida (2026-08-26)

**Decisão.** O treino do irace fica com as **2 instâncias reais** de 2023/2
(`ALG_20232`, `VIX_20232`), repetidas 6 vezes. Nenhuma instância nova será construída para
a campanha. A limitação vai declarada na dissertação.

**Por quê.** As duas alternativas custam mais do que parecia, e uma delas se apoiava numa
premissa falsa.

**A premissa falsa.** O `README.md` do irace e o `train.txt` afirmavam que "o `parser_ctt`
já lê as instâncias `comp01..comp21` do ITC-2007". **É falso**, verificado lendo
`timetable/parsing/parser_ctt.py`: o parser reconhece apenas as seções do formato
COMP-UFES (`CURSOS:`, `SALAS:`, `LABS:`, `TURNOS:`, `CURRICULA:`, `AULAS_FIXAS:`,
`INDISPONIBILIDADES:`, `PESOS:`). O CB-CTT do ITC-2007 usa `COURSES:`, `ROOMS:`,
`CURRICULA:`, `UNAVAILABILITY_CONSTRAINTS:` e `END.`, e não tem laboratório, turno, aula
fixa nem pesos por campus. Os dois arquivos foram corrigidos. O
`docs/roteiro_dissertacao.md` já tratava o assunto corretamente, listando o mapeamento como
custo.

**Por que o ITC não entra, além do conversor.** As quatro softs do CB-CTT (capacidade de
sala, dias mínimos de trabalho, compactação de currículo, estabilidade de sala) não são as
seis do COMP-UFES. Sintonizar sobre as softs do ITC é sintonizar para outra função
objetivo; aplicar as softs do COMP-UFES a instâncias sem turno e sem laboratório produz
um objeto que não corresponde a nenhum dos dois problemas. O ITC continua fazendo sentido
como **validação externa** ao fim do trabalho, com os operadores genéricos, conforme já
registrado no roteiro, mas não como conjunto de treino da sintonia.

**Por que as sintéticas também não.** Exigiria escrever um gerador paramétrico. O
`scripts/gerar_instancia_cc_20262.py` constrói **uma** instância a partir de dados reais da
UFES, não é um gerador. Some a isso a objeção previsível de sintonizar em instâncias
geradas pelo próprio autor.

**O que compensa a limitação, e deve ser dito junto com ela.** A separação treino/teste é
**temporal**: sintoniza em 2023/2, um par por campus, e mede em 2024/1 e 2026/1. Isso já é
uma afirmação de generalização, e é a que se sustenta com dado real. O que **não** se pode
afirmar é generalização entre instâncias arbitrárias, e o texto não deve sugerir isso.

---

### Orçamento de tuning fixado em 60 s, com validação de transferência (2026-08-26)

**Decisão.** A campanha do irace roda com `tempo_max_s = 60` por avaliação, que já é o
default do `target-runner`. O `maxExperiments` **permanece em 3600**. O orçamento final da
avaliação continua em até 20 min por rodada.

**Custo.** 3600 × 60 s = 60 h de CPU, 15 h de parede com `parallel = 4`. As alternativas
eram 300 s (75 h de parede) e 1200 s (300 h, 12,5 dias), ambas inviáveis para uma campanha
que ainda vai ser repetida se algo estiver errado.

**Por que manter 3600 e não 2600.** Com 13 parâmetros a regra de bolso 200 × parâmetros
daria 2600 avaliações. A regra é um piso, não um teto: as 1000 avaliações extras custam
4 h de parede e dão mais material ao racing. Não há razão para cortar.

**O risco assumido, e como ele será medido.** `taxa_resfriamento` e `temperatura_minima`
são acopladas ao orçamento: a 60 s a busca executa poucas centenas de iterações nas
instâncias grandes, e a taxa ótima nesse regime não é necessariamente a de 20 min, onde
cabem milhares. Isso não se resolve por argumento, se mede. Protocolo: ao fim da campanha,
comparar `default` × `sintonizado` **no orçamento final de 20 min**, com 10 sementes, por
Wilcoxon pareado, sobre o conjunto de teste (2 instâncias: 40 rodadas, 13,3 h de CPU, 3,3 h
de parede em 4 processos). Se o sintonizado não vencer, o resultado é
reportável e informativo: significa que os parâmetros ótimos dependem do orçamento, o que é
uma observação legítima sobre o método e não um fracasso da campanha.

**Dependência.** O conjunto sobre o qual essa validação roda depende de D5 e D6, ainda em
aberto (composição do treino e destino da `ALG_20261`).

---

### Orçamento contado em tempo, com iterações registradas (2026-08-26)

**Decisão.** O orçamento por avaliação é contado em **tempo** (`tempo_max_s`), tanto na
campanha do irace quanto na avaliação final. O número de iterações passa a ser **medido e
registrado**, não controlado.

**Por quê.** Dois argumentos decidiram, e um deles contraria a recomendação anterior desta
mesma sessão, registrada em `docs/decisoes_abertas_2026-08-25.md`.

1. **Orçamento por iterações favorece configuração cara.** Os parâmetros sintonizados
   mudam o custo de cada iteração: `repair_k_regret = 8` avalia mais posições que
   `= 2`, e `fracao_destroy = 0,40` destrói e reinsere mais aulas que `= 0,05`. Com
   orçamento em iterações, essas configurações ganham mais tempo de CPU de graça, e o
   irace passa a premiar quem gasta mais por movimento. Com orçamento em tempo, quem é
   lento por iteração executa menos iterações e é penalizado, que é o comportamento
   correto para um solver que vai rodar em prazo fixo.
2. **A taxa de iterações varia demais entre instâncias para um valor único fazer
   sentido.** Medido nesta sessão, na mesma VM: `toy_UFES` executa 214 iterações em
   5,09 s (42,0 it/s) e `ALG_20261` executa 74 iterações em 30 s (2,5 it/s), uma razão de
   cerca de 17×. Um `iters` fixo daria orçamentos efetivos incomparáveis entre instâncias.

**O que a decisão custa, e como fica coberto.** Tempo não é reprodutível entre máquinas, e
com `parallel = 4` a contenção de CPU adiciona ruído. Mitigação adotada: rodar a campanha
inteira no mesmo hardware, com a máquina ociosa, e declarar o ambiente no `manifesto.txt`
que o `run_irace.sh` já grava (host, commit, versões). O ruído restante é variância, não
viés sistemático a favor de nenhuma configuração.

**Mudança de código.** O `summary` de `timetable/experiments/runner.py` ganhou o bloco
`"alns"`, com `iteracoes`, `aceitos`, `melhorias_best`, `tempo_s` e `iters_por_s` por par
(variante, construtivo). Antes esses números só apareciam no console e se perdiam.
Registrá-los é o que permite reportar na dissertação quantas iterações cabem no orçamento
em cada instância, que é a informação que o leitor precisa para reproduzir o experimento em
outro hardware. Validado em `toy_UFES` com `tempo_max_s = 5`: 214 iterações, 140 aceitos,
FO 6,0 → 5,0, que é o ótimo conhecido da instância.

---

### Artigo A3 reduzido à formulação V3 de janelas (2026-08-25)

**Decisão.** O artigo `Artigo_SBPO2026_LaTeX/tabela_horario.tex` passa a reportar
**somente a V3**. A tabela que comparava V1, V2 e V3 por construtivo e instância foi
removida, e a seção de janelas passou a sustentar a escolha por argumento semântico.

**Por quê.** As variantes V1 e V2 foram arquivadas em `legacy/evaluation_janelas/` em
julho, por decisão com o orientador, e a produção roda só com a V3. Manter uma tabela
empírica das três exigiria reativá-las, o que reabriria a porta para alguém rodar
experimento com V1 sem perceber. Entre preservar a evidência empírica e preservar a
coerência entre texto e código, optou-se pela segunda.

**Custo assumido, a declarar se questionado:** a escolha da V3 passa a se apoiar apenas
no argumento semântico, que é o de não penalizar o isolamento inevitável do dia de aula
única, e no contraste conceitual com V1, que confunde bloco compacto com aula solta ao
medir apenas o vão. Os números da comparação empírica das três variantes continuam
registrados neste arquivo, na entrada "Janelas do professor — variantes V1, V2, V3", e a
tabela pode ser reconstruída se a banca pedir.

**Números regerados** (semente 42, formulação V3, ALNS desligado, todas as instâncias
numa única execução):

| Instância | C1 | C2 | C3 | C4 | alocadas | hard_ok |
|---|---|---|---|---|---|---|
| ALG_20232 | 15775 | 14415 | **1635** | 2945 | 94/94 | sim |
| ALG_20241 | 21785 | 14975 | **400** | 1615 | 79/79 | sim |
| VIX_20232 | 63 | 105 | **18** | 77 | 65/65 | sim |
| VIX_20241 | 57 | 141 | **22** | 92 | 79/79 | sim |
| toy_UFES | 26 | 45 | **6** | 18 | 16/16 | sim |

C3 = `fo_gulosa_cpp` domina em todas. Reduções sobre o C1: 89,6% (ALG_20232), 98,2%
(ALG_20241), 71,4% (VIX_20232), 61,4% (VIX_20241) e 76,9% (toy_UFES).

**As cinco instâncias agora são resolvidas integralmente.** A tabela de completude
passou de "3 de 5" para "5 de 5", e o parágrafo que atribuía a falha das VIX a uma
característica estrutural foi reescrito: o texto agora relata o diagnóstico real, oito
choques por artefato de modelagem e dois por erro de dado, e extrai dele o ponto
metodológico de que falha sistemática de alocação em instância real é hipótese de
inconsistência no dado antes de ser evidência de limitação do método.

**Ambiente da medição.** Processador Intel Core i5-1334U, VM Linux com 2 vCPU e 3 GB de
RAM, Python 3.10.12. FO e completude são determinísticas com semente fixa e independem
do ambiente; apenas a coluna de tempo depende. O parágrafo de ambiente do artigo foi
atualizado para descrever o que de fato foi medido, e há um comentário no `.tex`
explicando como voltar ao ambiente Windows declarado antes, reexecutando e trocando
somente a coluna de tempo.

---

### Espaço de busca do irace — features desligadas saem do tuning (2026-08-25)

**Decisão.** Os 5 parâmetros que ativavam o **limite de destruição decrescente**
(`destroy_limit_decrescente`, `destroy_pct_inicial`, `destroy_delta`) e a
**penalidade adaptativa** (`penalidade_adaptativa`, `penalidade_alpha`) saíram do
`parameters.txt`. Os dois interruptores passaram a ser fixados em 0 pelo
`target-runner` e pelo `target-runner.bat`, como já se fazia com
`selecao_operador`. Espaço de busca: **18 → 13 parâmetros**.

**Por quê.** A versão-base declara desligadas as features adaptativas de Kiefer
et al. (2017) que não constam do pseudocódigo de referência, e nomeia quatro:
reheat, taxa de resfriamento adaptativa, limite de destruição decrescente e
penalidade adaptativa (`docs/PENDENCIAS.md` §4; entrada do A2 neste arquivo). As
duas primeiras já estavam fora do espaço de busca; as duas últimas continuavam
dentro. Com isso, o irace podia devolver `destroy_limit_decrescente = 1` ou
`penalidade_adaptativa = 1` e a configuração vencedora **não seria o algoritmo
descrito nos pseudocódigos A1/A2**: o tamanho da destruição passaria a decair ao
longo da busca em vez de ser a fração fixa arredondada, ou a penalidade por aula
não alocada passaria a crescer a cada iteração, mudando a função de aceitação. A
dissertação reportaria resultado de um método que o texto não descreve. É o mesmo
argumento que tirou o mecanismo de seleção do espaço: o irace sintoniza os
parâmetros de um algoritmo fixo, não decide qual algoritmo.

**Efeitos colaterais bem-vindos.** (1) `fracao_destroy` e
`penalidade_nao_alocada` deixaram de ser condicionais e passaram a ser
sintonizadas em todas as avaliações, o que aumenta a informação por experimento:
das 13, só o par do ramo da temperatura inicial é condicional, então cada
avaliação exercita 12 parâmetros. (2) A regra de bolso 200 × parâmetros cai de
3.600 para 2.600 avaliações. O `maxExperiments` **não** foi alterado: o valor
definitivo depende da decisão de orçamento, ainda aberta.

**O que NÃO se perdeu.** As duas features seguem implementadas e testadas. Podem
virar experimento próprio na etapa de melhorias, comparadas contra a versão-base
sob orçamento igual — a mesma decisão já tomada para o reheat e para o
resfriamento adaptativo. Reativá-las no tuning exige reativá-las antes no
pseudocódigo e no texto.

**Limpeza obrigatória que veio junto.** O `forbidden.txt` continha duas
expressões R citando `peso_minimo`, `reaction_factor`, `reheat_ativo`,
`reheat_iters` e `tamanho_segmento`, todos removidos do espaço em 12/08. O irace
avalia essas expressões contra a configuração amostrada, então nome inexistente
vira erro em R: a campanha teria falhado no `--check`. Sobrou a única regra cujos
dois parâmetros seguem ativos, `(minimo_destroy > 8) & (fracao_destroy < 0.10)`,
com o comentário corrigido (dizia "toy_UFES tem ~40 aulas"; são 16).

**Defeito de argparse encontrado na validação.** Passar os dois switches fixos
*antes* do bloco de posicionais faz o `parse_known_args` do `target_runner.py`
jogar o primeiro posicional em `extras`, com o erro
`token inesperado (esperava --switch): '1001'`. Os switches fixos vão depois de
`"$@"` / `%*`, e assim a fixação também tem a última palavra sobre qualquer valor
que o irace envie. Registrado em comentário no próprio wrapper.

**Validação.** `python tuning/irace/bin/smoke_test.py --tempo-max-s 3 -n 4`:
13 parâmetros lidos com sintaxe OK, `default.txt` coerente, 4/4 avaliações
bem-sucedidas com 12 switches ativos por configuração. Falta a validação do lado
do R: `run_irace.sh alns_proposto --check`.

---

### Conjuntos de treino e teste do irace — separação temporal (2026-08-25)

**Decisão.** `train.txt` passa a ter **ALG_20232 e VIX_20232** (6 repetições cada,
12 pares instância-semente). `ALG_20241` saiu do treino e foi para o `test.txt`,
que passa a ter **VIX_20241, ALG_20241 e ALG_20261**.

**Por quê.** O treino anterior tinha as três instâncias de 2023/2 e 2024/1
misturadas, e o teste tinha duas. A nova divisão é **temporal**: sintoniza-se em
2023/2, um par por campus (Alegre e Vitória), e mede-se em semestres posteriores
(2024/1 e 2026/1). Isso é uma afirmação de generalização mais forte e mais fácil
de defender do que um sorteio arbitrário de instâncias, e leva o conjunto de
teste de 2 para 3 instâncias.

**Contrapartida.** O treino cai de 18 para 12 pares. Como cada iteração do racing
divide o orçamento entre as avaliações, menos pares por corrida significa que a
mesma iteração cobre **mais configurações**. A limitação de fundo continua: 2
instâncias de treino medem robustez a semente, não generalização entre
instâncias. A saída registrada é migrar o treino para `comp01..comp21`
(ITC-2007), liberando as 5 da UFES para o teste.

**Pendência que isso não resolve.** `ALG_20261` está no teste sem nunca ter sido
caracterizada: não está em `config/experimento.toml`, não aparece na tabela de
instâncias deste arquivo nem do artigo, e não tem log em `outputs/logs/runs/`.
Rodar os construtivos nela antes da campanha.

---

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
