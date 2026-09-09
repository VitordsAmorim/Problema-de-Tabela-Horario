# Modelagem de Banco de Dados do Projeto

> **Retirado em 09/09/2026, movido de `docs/` para `to_delete/`, por decisão do
> autor.** Motivo: 809 linhas de preparação para uma persistência futura em banco
> que não entra na dissertação nem no artigo. O solver resolve tudo em memória e
> os registros canônicos são os JSON de `outputs/execucoes/`. O conteúdo fica
> preservado aqui, sem exclusão definitiva, conforme a regra do `AGENTS.md`.
> Nada no código referenciava este documento; verificado com `git grep` antes de
> mover.
>
> Se a persistência voltar à pauta, este é o ponto de partida, e vale reconferir o
> esquema contra o código: ele descreve a estrutura de julho de 2026.

> Documento consolidado em 2026-07-15 a partir de arquivos separados (historico completo no git).

## Visão geral

Esta pasta reúne a preparação para uma futura persistência em banco de dados
do Problema de Tabela-Horário, hoje resolvido inteiramente em memória
(estruturas Python lidas de arquivos `.ctt` e exportadas para XLSX/JSON/PDF).

O objetivo aqui **não é implementar** o banco, mas registrar o modelo
conceitual (entidade-relacionamento), o dicionário de dados e as decisões
que precisam ser tomadas antes da implementação, para que a pessoa (ou
equipe) que for construir o banco tenha uma base clara para trabalhar.

### Como este material foi construído

O modelo parte da leitura do código atual do projeto, não de teoria genérica
de timetabling. As entidades e regras aqui descritas foram extraídas de:

- `timetable/models/problema.py`, entidades `Problema`, `Curso`, `Sala`,
  `Laboratorio`, `Turno`, `Curriculo`, `AulaFixa`, `Indisponibilidade`
  (o parser `timetable/parsing/parser_ctt.py` apenas as popula);
- `timetable/models/aula.py`, entidade `Aula` (aula expandida);
- `timetable/domain/recursos.py` e `timetable/domain/slots.py`, `Recurso`
  e `Periodo`;
- `timetable/solution/solucao.py`, `Alocacao` e os índices de ocupação
  (`ocupado_recurso`, `ocupado_professor`, `ocupado_curriculo`,
  `ocupado_curso`);
- `timetable/utils/` (experiment logger/exporter): o que hoje vira XLSX/JSON
  de uma execução, candidato a virar tabelas de histórico de execuções.

Ver também [docs/guias/arquitetura.md](../docs/guias/arquitetura.md) para o fluxo
completo do pipeline atual (parsing → expansão → domínio → construtivo →
Tabu/ALNS → exportação), que é a referência de onde os dados hoje "vivem".

### Arquivos desta pasta

| Arquivo | Conteúdo |
|---|---|
| [modelo_conceitual.md](#modelo-conceitual) | Entidades, atributos, relacionamentos e regras de negócio (MER textual) |
| [diagrama_er.md](#diagrama-er) | Diagrama entidade-relacionamento em Mermaid (renderiza no GitHub/VS Code) |
| [dicionario_dados.md](#dicionário-de-dados) | Campo a campo, com tipo sugerido, obrigatoriedade e origem no código atual |
| [decisoes_em_aberto.md](#decisões-em-aberto) | Perguntas de arquitetura que precisam de decisão antes de implementar o schema |

### Status atual

- [x] Levantamento das entidades a partir do código existente
- [x] Modelo conceitual e diagrama ER de primeira versão
- [ ] Decisões de arquitetura (motor de banco, multi-instância, histórico de
      execuções, autenticação): ver [decisoes_em_aberto.md](#decisões-em-aberto)
- [ ] Script DDL (SQL de criação das tabelas)
- [ ] Camada de acesso a dados (ORM ou SQL direto) integrada ao projeto Python

Nada neste diretório afeta o código em execução hoje (`timetable/` continua
lendo `.ctt` e trabalhando em memória). E

## Modelo conceitual

Este documento descreve as entidades do domínio, seus atributos essenciais,
os relacionamentos entre elas e as regras de negócio que o banco (ou a
camada de aplicação sobre o banco) precisa respeitar.

O diagrama visual correspondente está em [diagrama_er.md](#diagrama-er).

### Visão geral

O domínio tem três blocos:

1. **Dados de instância** (o que hoje vem do arquivo `.ctt`): cursos,
   professores, salas/laboratórios, turnos, currículos, indisponibilidades
   e aulas fixas. É a "entrada" do problema.
2. **Aulas expandidas**: cada curso com `N` aulas semanais vira `N` aulas
   atômicas (`Curso#1`, `Curso#2`, ...), que são a unidade de decisão do
   solver.
3. **Execução e resultado**: uma rodada do solver (guloso, Tabu, ALNS)
   produz uma solução, um conjunto de alocações (aula → período + recurso
   + professor), e métricas associadas.

Uma decisão importante de escopo, hoje em aberto, é se o banco vai
armazenar **apenas o estado atual de uma instância + sua melhor solução**
(caso de uso "aplicação para gerar/consultar horário") ou também o
**histórico de execuções experimentais** (caso de uso "banco de dados de
pesquisa"). Ver [decisoes_em_aberto.md](#decisões-em-aberto). O modelo
abaixo cobre os dois casos, mas a parte de execuções pode ser deixada de
fora de uma primeira versão do banco.

### Entidades

#### Instancia

Representa um conjunto de dados de entrada: hoje, um arquivo `.ctt` (por
exemplo `VIX_20232`, `ALG_20241`). Tudo mais neste modelo pertence a uma
instância.

- `id` (PK)
- `codigo`, identificador curto (ex.: `VIX_20232`)
- `nome`, nome descritivo do header do `.ctt`
- `dias`, quantidade de dias letivos considerados
- `horarios_por_dia`, quantidade de períodos por dia

Fonte no código: `Problema` em `timetable/models/problema.py`.

#### Professor

Hoje o professor **não é uma entidade própria** no `.ctt`: é apenas uma
string dentro da lista `professores` de `Curso`. Para banco de dados, faz
sentido promovê-lo a entidade (evita nomes duplicados/inconsistentes e
permite futuramente guardar e-mail, disponibilidade cadastrada, etc.).

- `id` (PK)
- `nome` (único dentro da instância, ou globalmente, ver decisões em aberto)

#### Curso

Equivalente à seção `CURSOS` do `.ctt`. É a disciplina antes da expansão em
aulas.

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `codigo`, código do curso na instância (ex.: `TecCos`)
- `aulas`, número de aulas semanais (define quantas `Aula` serão geradas)
- `min_dias_trabalho`, mínimo de dias distintos em que o curso deve ocorrer
- `alunos`, número de alunos matriculados
- `tipo`, `SALA` ou `LAB` (define que tipo de recurso a aula exige)

Regra: `(instancia_id, codigo)` é único.

Fonte: `Curso` em `timetable/models/problema.py`.

#### CursoProfessor (associativa N:N)

Um curso pode ter mais de um professor candidato (o `.ctt` permite múltiplos
tokens no campo de professores).

- `curso_id` (FK → Curso)
- `professor_id` (FK → Professor)

#### Recurso

Unifica `Sala` e `Laboratorio` do `.ctt`, que têm exatamente a mesma forma
(código + capacidade) e hoje só se distinguem pelo campo `tipo` usado na
compatibilidade com `Curso.tipo`.

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `codigo`, identificador do recurso (ex.: `rA`, `lab1`)
- `tipo`, `SALA` ou `LAB`
- `capacidade`, número máximo de alunos

Regra: `(instancia_id, codigo)` é único.

Fonte: `Sala`, `Laboratorio` em `timetable/models/problema.py`; `Recurso` em
`domain/recursos.py` (já unificado no código de domínio, mesmo com origem
separada no modelo).

#### Turno

Faixa de períodos que representa um turno (ex.: matutino, vespertino,
noturno).

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `nome`
- `periodo_inicio`, índice do horário inicial (inclusive)
- `periodo_fim`: índice do horário final (inclusive)

Fonte: `Turno` em `timetable/models/problema.py`.

#### Curriculo

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `codigo`

Fonte: `Curriculo` em `timetable/models/problema.py`.

#### CurriculoTurno (associativa N:N)

Um currículo pode ter mais de um turno associado (ex.: um currículo noturno
que também aceita vespertino).

- `curriculo_id` (FK → Curriculo)
- `turno_id` (FK → Turno)

#### CurriculoCurso (associativa N:N, com atributo)

Associa cursos a currículos, distinguindo obrigatório de optativo: essa
distinção é usada pela regra de turno (RFt7, ver abaixo) e pela soft
constraint "optativas no turno".

- `curriculo_id` (FK → Curriculo)
- `curso_id` (FK → Curso)
- `obrigatorio`: booleano (`true` = curso obrigatório no currículo,
  `false` = optativo)

Fonte: `Curriculo.cursos_obrigatorios` / `cursos_optativos` em
`timetable/models/problema.py`.

#### Indisponibilidade

Períodos em que um curso não pode ser alocado.

- `id` (PK)
- `curso_id` (FK → Curso)
- `dia`
- `horario`

Fonte: `Indisponibilidade` em `timetable/models/problema.py`.

#### AulaFixa

Fixação de um curso (não de uma aula expandida específica, a associação a
`Curso#N` é feita por ordem de leitura, ver regra de negócio abaixo) em um
período, opcionalmente com sala fixa.

- `id` (PK)
- `curso_id` (FK → Curso)
- `dia`
- `horario`
- `recurso_id` (FK → Recurso, opcional/nulo)

Fonte: `AulaFixa` em `timetable/models/problema.py`.

#### Aula

Ocorrência atômica de um curso (unidade de decisão do solver). Gerada pela
expansão de `Curso` (uma linha por aula semanal).

- `id` (PK)
- `id_aula`: identificador legível, ex. `TecCos#1` (único por instância)
- `curso_id` (FK → Curso)
- `indice`, posição da aula dentro do curso (1, 2, 3, ...)
- `eh_fixa`: booleano, derivado de haver ou não `AulaFixa` associada

Os campos `tipo`, `alunos`, `curriculos`, `turnos_curriculos` hoje ficam
duplicados em `Aula` (modelo em memória) mas **são deriváveis** de `Curso` e
de `CurriculoCurso`: no banco, o recomendado é não duplicá-los como
colunas, e sim obtê-los via `JOIN`/view. Isso evita inconsistência entre
`Curso` e suas `Aula`s.

Fonte: `Aula` em `models/aula.py`; expansão em
`timetable/expansion/expandir_aulas.py`.

#### Periodo (tabela de apoio, opcional)

Representa o par `(dia, horário)`. Pode ser uma tabela real (uma linha por
combinação válida da instância) ou apenas um par de colunas inteiras em
`Alocacao`/`Indisponibilidade`/`AulaFixa`. Como tabela, facilita `JOIN`s e
relatórios (ex.: "todas as alocações de segunda-feira").

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `dia`
- `horario`
- `id_global`: `dia * horarios_por_dia + horario` (calculado)

Fonte: `Periodo` em `domain/slots.py`.

#### Execucao

Uma rodada do solver sobre uma instância (guloso, Tabu pura, Tabu híbrida ou
ALNS). Só é necessária se o banco também guardar histórico experimental:
ver [decisoes_em_aberto.md](#decisões-em-aberto).

- `id` (PK)
- `instancia_id` (FK → Instancia)
- `metodo`, `guloso` | `tabu_puro` | `tabu_hibrido` | `alns`
- `seed`
- `executado_em`, timestamp
- `objetivo`, valor final da função objetivo
- `hard_ok`: booleano
- `qtd_alocadas`
- `qtd_nao_alocadas`

Fonte: `ExperimentLogger` e `run_logger.py` em `timetable/utils/`.

#### Alocacao

O resultado principal: para uma aula, em uma execução, qual período,
recurso e professor foram escolhidos.

- `id` (PK)
- `execucao_id` (FK → Execucao): ou, se não houver histórico de execuções,
  substituir por `instancia_id` direto (uma única "solução corrente" por
  instância)
- `aula_id` (FK → Aula)
- `dia`, `horario` (ou `periodo_id`, se a tabela `Periodo` existir)
- `recurso_id` (FK → Recurso)
- `professor_id` (FK → Professor)

Regra: `(execucao_id, aula_id)` é único (uma aula só pode ter uma alocação
por execução).

Fonte: `Alocacao` em `solution/solucao.py`.

#### SoftDetalhe (opcional)

Detalhamento por componente soft (estabilidade de sala, janelas de
professor, etc.) de uma execução: hoje vira aba do XLSX
(`soft_constraints_detalhe`).

- `id` (PK)
- `execucao_id` (FK → Execucao)
- `componente`, ex.: `estabilidade_sala`, `janelas_professor`
- `penalidade_bruta`
- `penalidade_ponderada`

### Regras de negócio relevantes para o schema

Estas regras hoje são checadas em código (`parser_ctt.py`,
`constraints/hard_checks.py`, `evaluation/avaliador.py`). Elas devem virar
constraints de banco quando possível (unicidade, chave estrangeira,
`CHECK`), e validação de aplicação quando não derem para expressar em SQL
puro:

- **RFt1: Conflito de curso**: duas aulas do mesmo curso não podem ocupar o
  mesmo período na mesma execução. → constraint de unicidade composta
  envolvendo `curso_id` (via `aula_id`) + período + `execucao_id`, ou
  validação de aplicação.
- **RFt2: Conflito de professor/currículo**: um professor, ou um currículo,
  não pode ter duas aulas no mesmo período na mesma execução. → mesma
  observação acima (envolve `JOIN` com `CursoProfessor`/`CurriculoCurso`,
  difícil de expressar só com `UNIQUE`).
- **RFt3: Conflito de recurso**: `UNIQUE(execucao_id, dia, horario,
  recurso_id)` em `Alocacao` cobre isso diretamente.
- **RFt4: Indisponibilidades**: uma `Alocacao` não pode cair em
  `(dia, horario)` presente em `Indisponibilidade` para o curso da aula.
  Validação de aplicação.
- **RFt5: Aulas fixas**: a associação de `AulaFixa` a `Curso#i` respeita a
  ordem de leitura do arquivo (a *i*-ésima fixa do curso vale para a
  *i*-ésima aula expandida). Se `AulaFixa` referenciar sala, a alocação
  daquela aula deve usar exatamente esse `recurso_id`.
- **RFt6: Compatibilidade aula/recurso**: `Aula` do tipo `SALA` só pode ser
  alocada em `Recurso.tipo = 'SALA'` (idem para `LAB`). → `CHECK`/trigger ou
  validação de aplicação, já que envolve duas tabelas.
- **RFt7: Turno**: se o curso é obrigatório em algum currículo, a aula só
  pode ser alocada dentro dos turnos desse(s) currículo(s); ver
  `docs/guias/arquitetura.md` seção 7.7 para a assimetria conhecida entre
  obrigatório/optativo.
- **RFt8: Capacidade**: `Recurso.capacidade >= Curso.alunos`. → `CHECK`
  entre tabelas, também melhor tratado na aplicação.
- Uma `AulaFixa` não pode coincidir com uma `Indisponibilidade` do mesmo
  curso (já validado hoje no parser).
- Uma instância de currículo com múltiplas fixas para o mesmo curso não
  pode ter mais fixas do que o número de aulas declaradas em `Curso.aulas`.

### Relacionamentos (resumo de cardinalidade)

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
| Aula | Alocacao | 

## Diagrama ER

Diagrama em [Mermaid](https://mermaid.js.org/syntax/entityRelationshipDiagram.html),
renderizado automaticamente no GitHub e no preview de Markdown do VS Code.
A descrição textual completa de cada entidade está em
[modelo_conceitual.md](#modelo-conceitual).

As entidades `Execucao`, `SoftDetalhe` e `Periodo` são marcadas como
opcionais no texto acima delas: ver [decisoes_em_aberto.md](#decisões-em-aberto)
sobre guardar ou não histórico de execuções.

```mermaid
erDiagram
    INSTANCIA ||--o{ CURSO : possui
    INSTANCIA ||--o{ RECURSO : possui
    INSTANCIA ||--o{ TURNO : possui
    INSTANCIA ||--o{ CURRICULO : possui
    INSTANCIA ||--o{ EXECUCAO : possui

    CURSO ||--o{ AULA : "gera (expansao)"
    CURSO ||--o{ INDISPONIBILIDADE : tem
    CURSO ||--o{ AULA_FIXA : tem
    CURSO }o--o{ PROFESSOR : "e apto por (CURSO_PROFESSOR)"

    CURRICULO }o--o{ CURSO : "inclui (CURRICULO_CURSO, obrigatorio?)"
    CURRICULO }o--o{ TURNO : "aceita (CURRICULO_TURNO)"

    RECURSO ||--o{ AULA_FIXA : "sala fixa (opcional)"
    RECURSO ||--o{ ALOCACAO : "usado em"

    EXECUCAO ||--o{ ALOCACAO : produz
    EXECUCAO ||--o{ SOFT_DETALHE : detalha

    AULA ||--o{ ALOCACAO : "recebe (1 por execucao)"
    PROFESSOR ||--o{ ALOCACAO : leciona

    INSTANCIA {
        int id PK
        string codigo
        string nome
        int dias
        int horarios_por_dia
    }

    CURSO {
        int id PK
        int instancia_id FK
        string codigo
        int aulas
        int min_dias_trabalho
        int alunos
        string tipo "SALA ou LAB"
    }

    PROFESSOR {
        int id PK
        string nome
    }

    RECURSO {
        int id PK
        int instancia_id FK
        string codigo
        string tipo "SALA ou LAB"
        int capacidade
    }

    TURNO {
        int id PK
        int instancia_id FK
        string nome
        int periodo_inicio
        int periodo_fim
    }

    CURRICULO {
        int id PK
        int instancia_id FK
        string codigo
    }

    INDISPONIBILIDADE {
        int id PK
        int curso_id FK
        int dia
        int horario
    }

    AULA_FIXA {
        int id PK
        int curso_id FK
        int dia
        int horario
        int recurso_id FK "opcional"
    }

    AULA {
        int id PK
        string id_aula "ex: TecCos#1"
        int curso_id FK
        int indice
        boolean eh_fixa
    }

    EXECUCAO {
        int id PK
        int instancia_id FK
        string metodo "guloso/tabu_puro/tabu_hibrido/alns"
        int seed
        datetime executado_em
        float objetivo
        boolean hard_ok
        int qtd_alocadas
        int qtd_nao_alocadas
    }

    ALOCACAO {
        int id PK
        int execucao_id FK
        int aula_id FK
        int dia
        int horario
        int recurso_id FK
        int professor_id FK
    }

    SOFT_DETALHE {
        int id PK
        int execucao_id FK
        string componente
        float penalidade_bruta
        float penalidade_ponderada
    }
```

### Notas de leitura do diagrama

- `}o--o{` = muitos-para-muitos; `||--o{` = um-para-muitos (obrigatório do
  lado "um", opcional do lado "muitos").
- As tabelas associativas `CURSO_PROFESSOR`, `CURRICULO_CURSO` e
  `CURRICULO_TURNO` foram representadas como relacionamentos N:N diretos no
  diagrama para simplicidade visual, mas são tabelas físicas próprias (ver
  [modelo_conceitual.md](#modelo-conceitual)), `CURRICULO_CURSO` carrega
  o atributo `obrigatorio`.
- A tabela `PERIODO` (apoio para `(dia, horário)`) foi omitida do diagrama
  por ser opcional/normalizável; se adotada, substitui os pares de colunas
  `dia`/`horario` em `INDISPONIBILIDADE`, `AULA_FIXA` e `ALOCACAO` por uma
  FK única `periodo_id`.

## Dicionário de dados

Detalhamento campo a campo das entidades descritas em
[modelo_conceitual.md](#modelo-conceitual). Os tipos sugeridos são
neutros em relação ao SGBD (ver [decisoes_em_aberto.md](#decisões-em-aberto)
sobre SQLite vs PostgreSQL); ajuste para o dialeto escolhido na hora do DDL.

### instancia

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| codigo | varchar(50), único | não | Código curto da instância (ex.: `VIX_20232`) | nome do arquivo `.ctt` |
| nome | varchar(200) | sim | Nome descritivo do header | `Problema.nome` |
| dias | integer | não | Quantidade de dias letivos | `Problema.dias` |
| horarios_por_dia | integer | não | Quantidade de períodos por dia | `Problema.horarios_por_dia` |

### professor

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| nome | varchar(200) | não | Nome do professor | string em `Curso.professores` |

### curso

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| instancia_id | integer, FK → instancia | não | Instância a que pertence | - |
| codigo | varchar(50) | não | Código do curso (ex.: `TecCos`); único por instância | `Curso.codigo` |
| aulas | integer | não | Quantidade de aulas semanais (gera `aulas` linhas em `aula`) | `Curso.aulas` |
| min_dias_trabalho | integer | não | Mínimo de dias distintos exigido | `Curso.min_dias_trabalho` |
| alunos | integer | não | Número de alunos matriculados | `Curso.alunos` |
| tipo | varchar(4), CHECK IN ('SALA','LAB') | não | Tipo de recurso exigido | `Curso.tipo` ('S'/'L' no `.ctt`, mapear para 'SALA'/'LAB') |

### curso_professor

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| curso_id | integer, FK → curso | não | - | - |
| professor_id | integer, FK → professor | não | - | `Curso.professores[i]` |

Chave primária composta: `(curso_id, professor_id)`.

### recurso

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| instancia_id | integer, FK → instancia | não | - | - |
| codigo | varchar(50) | não | Código do recurso (ex.: `rA`, `lab1`); único por instância | `Sala.codigo` / `Laboratorio.codigo` |
| tipo | varchar(4), CHECK IN ('SALA','LAB') | não | Tipo do recurso | seção do `.ctt` de origem (`SALAS` / `LABS`) |
| capacidade | integer | não | Capacidade máxima de alunos | `Sala.capacidade` / `Laboratorio.capacidade` |

### turno

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| instancia_id | integer, FK → instancia | não | - | - |
| nome | varchar(50) | não | Nome do turno (ex.: Mat/Vesp/Not) | `Turno.nome` |
| periodo_inicio | integer | não | Índice do horário inicial (inclusive) | `Turno.periodo_inicio` |
| periodo_fim | integer | não | Índice do horário final (inclusive) | `Turno.periodo_fim` |

### curriculo

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| instancia_id | integer, FK → instancia | não | - | - |
| codigo | varchar(50) | não | Código do currículo; único por instância | `Curriculo.codigo` |

### curriculo_turno

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| curriculo_id | integer, FK → curriculo | não | - | - |
| turno_id | integer, FK → turno | não | - | `Curriculo.turnos[i]` |

Chave primária composta: `(curriculo_id, turno_id)`.

### curriculo_curso

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| curriculo_id | integer, FK → curriculo | não | - | - |
| curso_id | integer, FK → curso | não | - | - |
| obrigatorio | boolean | não | `true` se o curso é obrigatório neste currículo, `false` se optativo | `Curriculo.cursos_obrigatorios` / `cursos_optativos` |

Chave primária composta: `(curriculo_id, curso_id)`.

### indisponibilidade

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| curso_id | integer, FK → curso | não | Curso restrito | `Indisponibilidade.codigo_curso` |
| dia | integer | não | Índice do dia | `Indisponibilidade.dia` |
| horario | integer | não | Índice do horário no dia | `Indisponibilidade.horario` |

### aula_fixa

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| curso_id | integer, FK → curso | não | Curso fixado | `AulaFixa.codigo_curso` |
| dia | integer | não | Índice do dia | `AulaFixa.dia` |
| horario | integer | não | Índice do horário no dia | `AulaFixa.horario` |
| recurso_id | integer, FK → recurso | sim | Sala/laboratório fixo, se declarado | `AulaFixa.sala` |

Nota: a ordem de leitura destas linhas (por `curso_id`) determina a qual
`aula.indice` cada fixação se aplica, ver regra RFt5 em
[modelo_conceitual.md](#modelo-conceitual). Se persistida em banco, essa
ordem deve ser preservada por uma coluna de ordenação explícita (ex.:
`ordem`), já que SQL não garante ordem de leitura sem `ORDER BY` explícito.

### aula

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| id_aula | varchar(60), único por instância | não | Identificador legível (ex.: `TecCos#1`) | `Aula.id_aula` |
| curso_id | integer, FK → curso | não | Curso de origem | `Aula.codigo_curso` |
| indice | integer | não | Posição da aula no curso (1, 2, ...) | `Aula.indice` |
| eh_fixa | boolean | não | Se há `aula_fixa` associada a este `(curso_id, indice)` | `Aula.eh_fixa` |

Campos **não** persistidos aqui por serem deriváveis via `JOIN`
(evita duplicidade/inconsistência com `curso`/`curriculo_curso`):
`tipo`, `alunos`, `curriculos`, `turnos_curriculos`,
`curriculos_obrigatorios`, `curriculos_optativos`, `periodo_inicio`,
`periodo_fim` (todos presentes no dataclass `Aula` em memória, mas
copiados de `Curso`/`Curriculo` na expansão).

### periodo (opcional, ver decisões em aberto)

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| instancia_id | integer, FK → instancia | não | - | - |
| dia | integer | não | Índice do dia | `Periodo.dia` |
| horario | integer | não | Índice do horário no dia | `Periodo.horario` |
| id_global | integer | não | `dia * horarios_por_dia + horario`, calculável | `Periodo.id_global()` |

### execucao (opcional, ver decisões em aberto)

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| instancia_id | integer, FK → instancia | não | - | - |
| metodo | varchar(20), CHECK IN ('guloso','tabu_puro','tabu_hibrido','alns') | não | Método usado | prefixos de log `GULOSO`, `TABU_PURO`, `TABU+RR`, ALNS |
| seed | integer | não | Semente aleatória usada | CLI `--seed` |
| executado_em | timestamp | não | Data/hora da execução | `run_logger.py` |
| objetivo | float | não | Valor final da função objetivo | `avaliador.py` |
| hard_ok | boolean | não | Se a solução é hard-viável | `avaliador.py` |
| qtd_alocadas | integer | não | Quantidade de aulas alocadas | `ExperimentLogger` |
| qtd_nao_alocadas | integer | não | Quantidade de aulas não alocadas | `ExperimentLogger` |

### alocacao

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| execucao_id | integer, FK → execucao | não* | Execução que produziu esta alocação (*ou `instancia_id` direto, se não houver histórico, ver decisões em aberto) | - |
| aula_id | integer, FK → aula | não | Aula alocada | chave de `Solucao.alocacoes` |
| dia | integer | não | Dia da alocação | `Alocacao.periodo.dia` |
| horario | integer | não | Horário da alocação | `Alocacao.periodo.horario` |
| recurso_id | integer, FK → recurso | não | Recurso usado | `Alocacao.recurso` |
| professor_id | integer, FK → professor | não | Professor escolhido | `Alocacao.professor` |

Constraint recomendada: `UNIQUE(execucao_id, aula_id)` e
`UNIQUE(execucao_id, dia, horario, recurso_id)` (RFt3).

### soft_detalhe (opcional, ver decisões em aberto)

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | - |
| execucao_id | integer, FK → execucao | não | - | - |
| componente | varchar(50) | não | Nome da soft constraint (ex.: `estabilidade_sala`) | `SoftResult` |
| penalidade_bruta | float | não | Penalidade antes de aplicar peso | `soft_penalidades` |
| penalidade_ponderada | float | não | Penalidade após aplicar peso (`PESOS_SOFT_PADRAO` em `exper

## Decisões em aberto

Estas são escolhas de arquitetura que mudam o schema e que dependem do que
a aplicação futura precisa fazer: não dá para decidir só olhando o código
atual do solver, que hoje é 100% em memória. Registrar aqui para a pessoa
que for implementar o banco decidir conscientemente, em vez de herdar uma
suposição implícita.

### 1. Escopo: só o estado corrente, ou também histórico de execuções?

- **Opção A: só estado corrente**: o banco guarda uma instância e a
  "solução vigente" dela (a última/melhor gerada). Mais simples: dispensa
  `execucao` e `soft_detalhe`; `alocacao` referencia `instancia_id`
  diretamente.
- **Opção B: histórico completo**: o banco guarda toda execução (guloso,
  Tabu puro, Tabu híbrido, ALNS) com suas métricas, reproduzindo o que hoje
  vai para o XLSX/JSON em `outputs/`. Necessário se o banco também vai
  servir para análise experimental da dissertação.

Isso muda diretamente as tabelas `execucao`, `alocacao` e `soft_detalhe`
descritas em [modelo_conceitual.md](#modelo-conceitual).

### 2. Motor de banco de dados

- **SQLite**: simples, sem servidor, arquivo único, bom para protótipo,
  para uso local/desktop, ou se a "aplicação" for uma ferramenta acadêmica
  de uso individual.
- **PostgreSQL**: mais robusto, suporta acesso concorrente e múltiplos
  usuários, melhor se a ideia é uma aplicação web real (ex.: coordenação
  de curso acessando via navegador).

A escolha influencia detalhes de tipo (ex.: `BOOLEAN` nativo no Postgres vs
`INTEGER 0/1` no SQLite) mas não muda o modelo conceitual.

### 3. Camada de acesso a dados

Se o banco vai ser consumido a partir do próprio código Python do projeto
(reaproveitando `timetable/parsing`, `timetable/models`, etc.), faz sentido
usar um ORM como **SQLAlchemy**, que já é comum no ecossistema Python e
permitiria mapear `Curso`, `Aula`, `Alocacao` diretamente. Se o banco for
consumido por uma aplicação separada (ex.: front-end web + API), a escolha
de ORM/driver depende da stack dessa aplicação.

### 4. Multi-instância e multi-instituição

Hoje cada `.ctt` é um mundo isolado (uma instância = um semestre de um
curso). Perguntas a decidir:

- O banco vai guardar várias instâncias ao mesmo tempo (histórico de
  semestres) ou só a instância corrente?
- Existe a necessidade de suportar múltiplas instituições/departamentos no
  mesmo banco (ex.: DI e outro departamento), ou é sempre um único
  contexto (UFES/departamento específico)?

Se multi-instituição for necessário, provavelmente entra uma entidade
`Instituicao` acima de `Instancia`.

### 5. Autenticação e permissões

Se a "aplicação" mencionada for algo que outras pessoas vão acessar (não só
scripts), é preciso decidir se existe:

- cadastro de usuários (coordenador, professor, administrador);
- controle de quem pode editar `curso`/`recurso`/`indisponibilidade` versus
  quem só visualiza o horário gerado.

Isso adicionaria uma entidade `Usuario` (e possivelmente `Papel`/`Permissao`)
fora do escopo core do timetabling, que não foi incluída no modelo
conceitual por não haver ainda indicação de que a aplicação terá múltiplos
perfis de acesso.

### 6. Professor como entidade própria

O `.ctt` trata professor como texto livre (`Curso.professores`), sem
cadastro central. Ao promover `Professor` a entidade (como proposto no
modelo), é preciso decidir a política de correspondência: nomes iguais
(string exata) são o mesmo professor? Isso importa porque hoje pequenas
variações de grafia no `.ctt` já causariam professores duplicados no banco.
Recomenda-se, na importação, normalizar (trim, capitalização) e no mínimo
logar candidatos a duplicata para revisão manual.

### 7. Tabela `periodo` normalizada ou colunas soltas

`(dia, horario)` pode ser:

- colunas inteiras repetidas em `indisponibilidade`, `aula_fixa` e
  `alocacao` (mais simples, é o que o código em memória já faz); ou
- uma tabela `periodo` própria, referenciada por FK (mais normalizado,
  facilita relatórios e valida que `dia`/`horario` estão dentro do range da
  instância via FK em vez de `CHECK` duplicado em três tabelas).

Recomendação: começar com colunas soltas (mais simples, menos joins) e só
normalizar para `periodo` se surgir necessidade real de relatório cruzando
períodos.

### 8. Versionamento de edições na instância

Quando um `.ctt` for reimportado (ex.: coordenação corrigiu a grade), o
banco deve:

- sobrescrever a instância existente (perde histórico de edição); ou
- criar uma nova versão da instância, mantendo a anterior para auditoria?

Isso é relevante sobretudo se o banco também vai armazenar `execucao`
(decisão 1): execuções antigas ficam órfãs ou inválidas se a instância for
sobrescrita.

### Como usar esta lista

Sugestão de fluxo: decidir os itens 1, 2 e 4 primeiro (eles têm maior
impacto estrutural no schema), documentar a decisão tomada substituindo o
texto desta seção por "Decidido: ..." com a data, e só então escrever o
script DDL definitivo a partir de
[modelo_conceitual.md](#modelo-conceitual) e
[dicionario_dados.md](#dicionário-de-dados).
