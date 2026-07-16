# Modelo Conceitual (Entidade-Relacionamento)

Este documento descreve as entidades do domínio, seus atributos essenciais,
os relacionamentos entre elas e as regras de negócio que o banco (ou a
camada de aplicação sobre o banco) precisa respeitar.

O diagrama visual correspondente está em [diagrama_er.md](diagrama_er.md).

## Visão geral

O domínio tem três blocos:

1. **Dados de instância** (o que hoje vem do arquivo `.ctt`): cursos,
   professores, salas/laboratórios, turnos, currículos, indisponibilidades
   e aulas fixas. É a "entrada" do problema.
2. **Aulas expandidas**: cada curso com `N` aulas semanais vira `N` aulas
   atômicas (`Curso#1`, `Curso#2`, ...), que são a unidade de decisão do
   solver.
3. **Execução e resultado**: uma rodada do solver (guloso, Tabu, ALNS)
   produz uma solução — um conjunto de alocações (aula → período + recurso
   + professor) — e métricas associadas.

Uma decisão importante de escopo, hoje em aberto, é se o banco vai
armazenar **apenas o estado atual de uma instância + sua melhor solução**
(caso de uso "aplicação para gerar/consultar horário") ou também o
**histórico de execuções experimentais** (caso de uso "banco de dados de
pesquisa"). Ver [decisoes_em_aberto.md](decisoes_em_aberto.md). O modelo
abaixo cobre os dois casos, mas a parte de execuções pode ser deixada de
fora de uma primeira versão do banco.

## Entidades

### Instancia

Representa um conjunto de dados de entrada — hoje, um arquivo `.ctt` (por
exemplo `VIX_20232`, `ALG_20241`). Tudo mais neste modelo pertence a uma
instância.

- `id` (PK)
- `codigo` — identificador curto (ex.: `VIX_20232`)
- `nome` — nome descritivo do header do `.ctt`
- `dias` — quantidade de dias letivos considerados
- `horarios_por_dia` — quantidade de períodos por dia

Fonte no código: `Problema` em `timetable/models/problema.py`.

### Professor

Hoje o professor **não é uma entidade própria** no `.ctt` — é apenas uma
string dentro da lista `professores` de `Curso`. Para banco de dados, faz
sentido promovê-lo a entidade (evita nomes duplicados/inconsistentes e
permite futuramente guardar e-mail, disponibilidade cadastrada, etc.).

- `id` (PK)
- `nome` (único dentro da instância, ou globalmente — ver decisões em aberto)

### Curso

Equivalente à seção `CURSOS` do `.ctt`. É a disciplina antes da expansão em
aulas.

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `codigo` — código do curso na instância (ex.: `TecCos`)
- `aulas` — número de aulas semanais (define quantas `Aula` serão geradas)
- `min_dias_trabalho` — mínimo de dias distintos em que o curso deve ocorrer
- `alunos` — número de alunos matriculados
- `tipo` — `SALA` ou `LAB` (define que tipo de recurso a aula exige)

Regra: `(instancia_id, codigo)` é único.

Fonte: `Curso` em `timetable/models/problema.py`.

### CursoProfessor (associativa N:N)

Um curso pode ter mais de um professor candidato (o `.ctt` permite múltiplos
tokens no campo de professores).

- `curso_id` (FK → Curso)
- `professor_id` (FK → Professor)

### Recurso

Unifica `Sala` e `Laboratorio` do `.ctt`, que têm exatamente a mesma forma
(código + capacidade) e hoje só se distinguem pelo campo `tipo` usado na
compatibilidade com `Curso.tipo`.

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `codigo` — identificador do recurso (ex.: `rA`, `lab1`)
- `tipo` — `SALA` ou `LAB`
- `capacidade` — número máximo de alunos

Regra: `(instancia_id, codigo)` é único.

Fonte: `Sala`, `Laboratorio` em `timetable/models/problema.py`; `Recurso` em
`domain/recursos.py` (já unificado no código de domínio, mesmo com origem
separada no modelo).

### Turno

Faixa de períodos que representa um turno (ex.: matutino, vespertino,
noturno).

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `nome`
- `periodo_inicio` — índice do horário inicial (inclusive)
- `periodo_fim` — índice do horário final (inclusive)

Fonte: `Turno` em `timetable/models/problema.py`.

### Curriculo

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `codigo`

Fonte: `Curriculo` em `timetable/models/problema.py`.

### CurriculoTurno (associativa N:N)

Um currículo pode ter mais de um turno associado (ex.: um currículo noturno
que também aceita vespertino).

- `curriculo_id` (FK → Curriculo)
- `turno_id` (FK → Turno)

### CurriculoCurso (associativa N:N, com atributo)

Associa cursos a currículos, distinguindo obrigatório de optativo — essa
distinção é usada pela regra de turno (RFt7, ver abaixo) e pela soft
constraint "optativas no turno".

- `curriculo_id` (FK → Curriculo)
- `curso_id` (FK → Curso)
- `obrigatorio` — booleano (`true` = curso obrigatório no currículo,
  `false` = optativo)

Fonte: `Curriculo.cursos_obrigatorios` / `cursos_optativos` em
`timetable/models/problema.py`.

### Indisponibilidade

Períodos em que um curso não pode ser alocado.

- `id` (PK)
- `curso_id` (FK → Curso)
- `dia`
- `horario`

Fonte: `Indisponibilidade` em `timetable/models/problema.py`.

### AulaFixa

Fixação de um curso (não de uma aula expandida específica — a associação a
`Curso#N` é feita por ordem de leitura, ver regra de negócio abaixo) em um
período, opcionalmente com sala fixa.

- `id` (PK)
- `curso_id` (FK → Curso)
- `dia`
- `horario`
- `recurso_id` (FK → Recurso, opcional/nulo)

Fonte: `AulaFixa` em `timetable/models/problema.py`.

### Aula

Ocorrência atômica de um curso (unidade de decisão do solver). Gerada pela
expansão de `Curso` (uma linha por aula semanal).

- `id` (PK)
- `id_aula` — identificador legível, ex. `TecCos#1` (único por instância)
- `curso_id` (FK → Curso)
- `indice` — posição da aula dentro do curso (1, 2, 3, ...)
- `eh_fixa` — booleano, derivado de haver ou não `AulaFixa` associada

Os campos `tipo`, `alunos`, `curriculos`, `turnos_curriculos` hoje ficam
duplicados em `Aula` (modelo em memória) mas **são deriváveis** de `Curso` e
de `CurriculoCurso` — no banco, o recomendado é não duplicá-los como
colunas, e sim obtê-los via `JOIN`/view. Isso evita inconsistência entre
`Curso` e suas `Aula`s.

Fonte: `Aula` em `models/aula.py`; expansão em
`timetable/expansion/expandir_aulas.py`.

### Periodo (tabela de apoio, opcional)

Representa o par `(dia, horário)`. Pode ser uma tabela real (uma linha por
combinação válida da instância) ou apenas um par de colunas inteiras em
`Alocacao`/`Indisponibilidade`/`AulaFixa`. Como tabela, facilita `JOIN`s e
relatórios (ex.: "todas as alocações de segunda-feira").

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `dia`
- `horario`
- `id_global` — `dia * horarios_por_dia + horario` (calculado)

Fonte: `Periodo` em `domain/slots.py`.

### Execucao

Uma rodada do solver sobre uma instância (guloso, Tabu pura, Tabu híbrida ou
ALNS). Só é necessária se o banco também guardar histórico experimental —
ver [decisoes_em_aberto.md](decisoes_em_aberto.md).

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `metodo` — `guloso` | `tabu_puro` | `tabu_hibrido` | `alns`
- `seed`
- `executado_em` — timestamp
- `objetivo` — valor final da função objetivo
- `hard_ok` — booleano
- `qtd_alocadas`
- `qtd_nao_alocadas`

Fonte: `ExperimentLogger`, `run_logger.py`, `experiment_exporter.py` em
`timetable/utils/`.

### Alocacao

O resultado principal: para uma aula, em uma execução, qual período,
recurso e professor foram escolhidos.

- `id` (PK)
- `execucao_id` (FK → Execucao) — ou, se não houver histórico de execuções,
  substituir por `instancia_id` direto (uma única "solução corrente" por
  instância)
- `aula_id` (FK → Aula)
- `dia`, `horario` (ou `periodo_id`, se a tabela `Periodo` existir)
- `recurso_id` (FK → Recurso)
- `professor_id` (FK → Professor)

Regra: `(execucao_id, aula_id)` é único (uma aula só pode ter uma alocação
por execução).

Fonte: `Alocacao` em `solution/solucao.py`.

### SoftDetalhe (opcional)

Detalhamento por componente soft (estabilidade de sala, janelas de
professor, etc.) de uma execução — hoje vira aba do XLSX
(`soft_constraints_detalhe`).

- `id` (PK)
- `execucao_id` (FK → Execucao)
- `componente` — ex.: `estabilidade_sala`, `janelas_professor`
- `penalidade_bruta`
- `penalidade_ponderada`

## Regras de negócio relevantes para o schema

Estas regras hoje são checadas em código (`parser_ctt.py`,
`constraints/hard_checks.py`, `evaluation/avaliador.py`). Elas devem virar
constraints de banco quando possível (unicidade, chave estrangeira,
`CHECK`), e validação de aplicação quando não derem para expressar em SQL
puro:

- **RFt1 — Conflito de curso**: duas aulas do mesmo curso não podem ocupar o
  mesmo período na mesma execução. → constraint de unicidade composta
  envolvendo `curso_id` (via `aula_id`) + período + `execucao_id`, ou
  validação de aplicação.
- **RFt2 — Conflito de professor/currículo**: um professor, ou um currículo,
  não pode ter duas aulas no mesmo período na mesma execução. → mesma
  observação acima (envolve `JOIN` com `CursoProfessor`/`CurriculoCurso`,
  difícil de expressar só com `UNIQUE`).
- **RFt3 — Conflito de recurso**: `UNIQUE(execucao_id, dia, horario,
  recurso_id)` em `Alocacao` cobre isso diretamente.
- **RFt4 — Indisponibilidades**: uma `Alocacao` não pode cair em
  `(dia, horario)` presente em `Indisponibilidade` para o curso da aula.
  Validação de aplicação.
- **RFt5 — Aulas fixas**: a associação de `AulaFixa` a `Curso#i` respeita a
  ordem de leitura do arquivo (a *i*-ésima fixa do curso vale para a
  *i*-ésima aula expandida). Se `AulaFixa` referenciar sala, a alocação
  daquela aula deve usar exatamente esse `recurso_id`.
- **RFt6 — Compatibilidade aula/recurso**: `Aula` do tipo `SALA` só pode ser
  alocada em `Recurso.tipo = 'SALA'` (idem para `LAB`). → `CHECK`/trigger ou
  validação de aplicação, já que envolve duas tabelas.
- **RFt7 — Turno**: se o curso é obrigatório em algum currículo, a aula só
  pode ser alocada dentro dos turnos desse(s) currículo(s); ver
  `docs/guias/arquitetura.md` seção 7.7 para a assimetria conhecida entre
  obrigatório/optativo.
- **RFt8 — Capacidade**: `Recurso.capacidade >= Curso.alunos`. → `CHECK`
  entre tabelas, também melhor tratado na aplicação.
- Uma `AulaFixa` não pode coincidir com uma `Indisponibilidade` do mesmo
  curso (já validado hoje no parser).
- Uma instância de currículo com múltiplas fixas para o mesmo curso não
  pode ter mais fixas do que o número de aulas declaradas em `Curso.aulas`.

## Relacionamentos (resumo de cardinalidade)

| De | Para | Cardinalidade |
|---|---|---|
| Instancia | Curso, Recurso, Turno, Curriculo, Execucao | 1:N |
| Curso | Aula | 1:N |
| Curso | Professor | N:N (via CursoProfessor) |
| Curriculo | Curso | N:N (via CurriculoCurso, com `obrigatorio`) |
| Curriculo | Turno | N:N (via CurriculoTurno) |
| Curso | Indisponibilidade | 1:N |
| Curso | AulaFixa | 1:N |
| Recurso | AulaFixa | 1:N (opcional) |
| Execucao | Alocacao | 1:N |
| Aula | Alocacao | 1:N (uma por execução) |
| Recurso | Alocacao | 1:N |
| Professor | Alocacao | 1:N |
| Execucao | SoftDetalhe | 1:N |
