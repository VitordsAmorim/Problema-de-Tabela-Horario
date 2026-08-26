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
