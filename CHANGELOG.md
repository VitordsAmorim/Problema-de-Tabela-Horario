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
toda configuração. A análise (`docs/analises/conflito_vix.md`) separou os 10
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
  Importância e protocolo em `docs/analises/nota_sensibilidade.md`; mapa de tradução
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
   string); `app/pages/3_Executar.py` foi consertado e usa
   `montar_contexto`+`SOLVERS`; os scripts `baseline_pre_unificacao.py`,
   `gerar_pdf_alns.py` e `gerar_xlsx_alns_metrics.py` usam `montar_contexto`.
   - **MUDANÇA DE COMPORTAMENTO (ALNS "proposto" via CLI).** O runner antigo
     **omitia** várias chaves de `PARAMETROS_ALNS` ao chamar `alns_search`
     (`reheat_*`, `usar_scores_kiefer`, `penalidade_adaptativa`,
     `destroy_limit_decrescente`, `normalizar_pesos_por_tempo`, `repair_*`) —
     rodava com defaults `False`. Agora **todas** as chaves do dict são
     honradas, então a trajetória numérica do ALNS "proposto" via CLI **muda**
     em relação a runs antigos. Para reproduzir um run antigo, desligar essas
     chaves via `[parametros.alns]` no TOML.
5. **Suíte de testes** nova em `tests/` (pytest, extra `[dev]`): parse de todas
   as instâncias, consistência do modelo, expansão/domínios, testes do registro
   `SOLVERS` e **regressão de FO** na `toy_UFES` — valores-oráculo: construtivo
   guloso seed 7 → **FO 26.0 exata**; ALNS seed 42 → **best 5.0 em 143
   iterações**, bit-a-bit somente sob `PYTHONHASHSEED=0` (senão o teste é
   *skipped* e valem os testes de propriedade). Comando: `pytest` ou
   `PYTHONHASHSEED=0 pytest` (Windows PowerShell:
   `$env:PYTHONHASHSEED="0"; pytest`).
6. **Higiene.** `dissertacao_mestrado.zip` removido da raiz; as soluções TXT
   geradas pelo runner agora vão para `outputs/solucoes/` (antes
   `data/solucoes_cpp/`, que volta a ser só insumo de comparação com o C++);
   `outputs/solucoes/` no `.gitignore`.
7. **Desacoplamentos.** `utils/` não importa mais internals de `solver/`
   (`DESCRICOES_DESTROY` é injetado pelo runner). O construtivo `fo_gulosa_cpp`
   ganhou o alias `fo_gulosa` (nome canônico mantido; é Python puro — "cpp"
   indica equivalência ao `construtor_ic` C++). App corrigido:
   `problema.periodos_por_dia` → `problema.horarios_por_dia` (4 páginas).

**Justificativa:** separar modelo, parsing, montagem de contexto e solvers
remove duplicação entre runner/app/scripts (uma única montagem canônica),
torna os experimentos reprodutíveis por arquivo de configuração versionado em
vez de edição de código, e a suíte de regressão fixa oráculos numéricos que
protegem refatorações futuras.

---

### ALNS — limite de tempo vs. limite de iterações

**Observação (2025-05):** o parâmetro `tempo_max_s` (padrão: 1200 s) é verificado
**apenas no início de cada iteração**, não durante a execução de um operador de
reparo. Em instâncias grandes (ex.: ALG\_20241, 79 aulas), uma única iteração
pode levar vários minutos — o ALNS pode ultrapassar o orçamento de tempo.

**Decisão:** manter o comportamento atual (verificação por iteração) por ser fiel
ao artigo de referência e evitar interrupções parciais. Documentar como limitação
conhecida para instâncias com operadores custosos.

---

### Instâncias VIX — falhas estruturais de alocação

**Observação (2025-03):** VIX\_20232 e VIX\_20241 apresentam consistentemente
4 e 6 aulas não alocadas, respectivamente, independentemente do construtivo
(C1–C4), da variante de janelas (V1–V3) e da cadeia de ejeção.

**Hipótese:** o conjunto de aulas fixas (21 e 35, respectivamente) combinado com
as restrições de currículo cria um subconjunto de aulas cujos domínios viáveis
são mutuamente exclusivos — não há solução completa alcançável por heurística
construtiva local. A recuperação requer reparação global (ex.: ALNS com operador
`unassigned_focused_destroy`).

**Impacto na análise:** nas tabelas de resultados, VIX sempre apresenta
`hard_ok = False`. A comparação de FO entre construtivos em VIX deve ser
interpretada com cautela — a FO inclui penalidade por aulas não alocadas.

---

### Seed e reprodutibilidade

**Decisão (2025-03):** seed padrão `42` para todos os construtivos estocásticos
(C2, C4) e para o ALNS. Cada execução grava `outputs/config_snapshot_ultimo.json`
com: commit hash Git, SHA-256 das instâncias, parâmetros completos, versão do
Python e plataforma. Isso permite reconstituir qualquer resultado sem depender
de arquivos de configuração externos.

---

## Pendências e decisões futuras

- [ ] Executar ALNS em modo `"focado"` ou `"todos"` para a comparação final
      da dissertação (hoje em `"unico"` por velocidade).
- [ ] Análise estatística para C2 e C4 (médias + IC sobre múltiplas sementes).
- [ ] Investigar recuperação das aulas não alocadas em VIX via ALNS com
      `unassigned_focused_destroy`.
- [x] ~~Suíte de testes automatizados em `tests/`~~ — criada em 2026-07-15
      (parser, modelo, regressão de FO, registro SOLVERS); ampliar cobertura.
- [ ] Migração completa de `print()` para `logging` em `cli.py`.
