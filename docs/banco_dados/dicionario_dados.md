# Dicionário de Dados

Detalhamento campo a campo das entidades descritas em
[modelo_conceitual.md](modelo_conceitual.md). Os tipos sugeridos são
neutros em relação ao SGBD (ver [decisoes_em_aberto.md](decisoes_em_aberto.md)
sobre SQLite vs PostgreSQL); ajuste para o dialeto escolhido na hora do DDL.

## instancia

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| codigo | varchar(50), único | não | Código curto da instância (ex.: `VIX_20232`) | nome do arquivo `.ctt` |
| nome | varchar(200) | sim | Nome descritivo do header | `Problema.nome` |
| dias | integer | não | Quantidade de dias letivos | `Problema.dias` |
| horarios_por_dia | integer | não | Quantidade de períodos por dia | `Problema.horarios_por_dia` |

## professor

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| nome | varchar(200) | não | Nome do professor | string em `Curso.professores` |

## curso

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| instancia_id | integer, FK → instancia | não | Instância a que pertence | — |
| codigo | varchar(50) | não | Código do curso (ex.: `TecCos`); único por instância | `Curso.codigo` |
| aulas | integer | não | Quantidade de aulas semanais (gera `aulas` linhas em `aula`) | `Curso.aulas` |
| min_dias_trabalho | integer | não | Mínimo de dias distintos exigido | `Curso.min_dias_trabalho` |
| alunos | integer | não | Número de alunos matriculados | `Curso.alunos` |
| tipo | varchar(4), CHECK IN ('SALA','LAB') | não | Tipo de recurso exigido | `Curso.tipo` ('S'/'L' no `.ctt`, mapear para 'SALA'/'LAB') |

## curso_professor

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| curso_id | integer, FK → curso | não | — | — |
| professor_id | integer, FK → professor | não | — | `Curso.professores[i]` |

Chave primária composta: `(curso_id, professor_id)`.

## recurso

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| instancia_id | integer, FK → instancia | não | — | — |
| codigo | varchar(50) | não | Código do recurso (ex.: `rA`, `lab1`); único por instância | `Sala.codigo` / `Laboratorio.codigo` |
| tipo | varchar(4), CHECK IN ('SALA','LAB') | não | Tipo do recurso | seção do `.ctt` de origem (`SALAS` / `LABS`) |
| capacidade | integer | não | Capacidade máxima de alunos | `Sala.capacidade` / `Laboratorio.capacidade` |

## turno

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| instancia_id | integer, FK → instancia | não | — | — |
| nome | varchar(50) | não | Nome do turno (ex.: Mat/Vesp/Not) | `Turno.nome` |
| periodo_inicio | integer | não | Índice do horário inicial (inclusive) | `Turno.periodo_inicio` |
| periodo_fim | integer | não | Índice do horário final (inclusive) | `Turno.periodo_fim` |

## curriculo

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| instancia_id | integer, FK → instancia | não | — | — |
| codigo | varchar(50) | não | Código do currículo; único por instância | `Curriculo.codigo` |

## curriculo_turno

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| curriculo_id | integer, FK → curriculo | não | — | — |
| turno_id | integer, FK → turno | não | — | `Curriculo.turnos[i]` |

Chave primária composta: `(curriculo_id, turno_id)`.

## curriculo_curso

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| curriculo_id | integer, FK → curriculo | não | — | — |
| curso_id | integer, FK → curso | não | — | — |
| obrigatorio | boolean | não | `true` se o curso é obrigatório neste currículo, `false` se optativo | `Curriculo.cursos_obrigatorios` / `cursos_optativos` |

Chave primária composta: `(curriculo_id, curso_id)`.

## indisponibilidade

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| curso_id | integer, FK → curso | não | Curso restrito | `Indisponibilidade.codigo_curso` |
| dia | integer | não | Índice do dia | `Indisponibilidade.dia` |
| horario | integer | não | Índice do horário no dia | `Indisponibilidade.horario` |

## aula_fixa

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| curso_id | integer, FK → curso | não | Curso fixado | `AulaFixa.codigo_curso` |
| dia | integer | não | Índice do dia | `AulaFixa.dia` |
| horario | integer | não | Índice do horário no dia | `AulaFixa.horario` |
| recurso_id | integer, FK → recurso | sim | Sala/laboratório fixo, se declarado | `AulaFixa.sala` |

Nota: a ordem de leitura destas linhas (por `curso_id`) determina a qual
`aula.indice` cada fixação se aplica — ver regra RFt5 em
[modelo_conceitual.md](modelo_conceitual.md). Se persistida em banco, essa
ordem deve ser preservada por uma coluna de ordenação explícita (ex.:
`ordem`), já que SQL não garante ordem de leitura sem `ORDER BY` explícito.

## aula

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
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

## periodo (opcional — ver decisões em aberto)

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| instancia_id | integer, FK → instancia | não | — | — |
| dia | integer | não | Índice do dia | `Periodo.dia` |
| horario | integer | não | Índice do horário no dia | `Periodo.horario` |
| id_global | integer | não | `dia * horarios_por_dia + horario`, calculável | `Periodo.id_global()` |

## execucao (opcional — ver decisões em aberto)

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| instancia_id | integer, FK → instancia | não | — | — |
| metodo | varchar(20), CHECK IN ('guloso','tabu_puro','tabu_hibrido','alns') | não | Método usado | prefixos de log `GULOSO`, `TABU_PURO`, `TABU+RR`, ALNS |
| seed | integer | não | Semente aleatória usada | CLI `--seed` |
| executado_em | timestamp | não | Data/hora da execução | `run_logger.py` |
| objetivo | float | não | Valor final da função objetivo | `avaliador.py` |
| hard_ok | boolean | não | Se a solução é hard-viável | `avaliador.py` |
| qtd_alocadas | integer | não | Quantidade de aulas alocadas | `ExperimentLogger` |
| qtd_nao_alocadas | integer | não | Quantidade de aulas não alocadas | `ExperimentLogger` |

## alocacao

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| execucao_id | integer, FK → execucao | não* | Execução que produziu esta alocação (*ou `instancia_id` direto, se não houver histórico — ver decisões em aberto) | — |
| aula_id | integer, FK → aula | não | Aula alocada | chave de `Solucao.alocacoes` |
| dia | integer | não | Dia da alocação | `Alocacao.periodo.dia` |
| horario | integer | não | Horário da alocação | `Alocacao.periodo.horario` |
| recurso_id | integer, FK → recurso | não | Recurso usado | `Alocacao.recurso` |
| professor_id | integer, FK → professor | não | Professor escolhido | `Alocacao.professor` |

Constraint recomendada: `UNIQUE(execucao_id, aula_id)` e
`UNIQUE(execucao_id, dia, horario, recurso_id)` (RFt3).

## soft_detalhe (opcional — ver decisões em aberto)

| Campo | Tipo sugerido | Nulo? | Descrição | Origem no código |
|---|---|---|---|---|
| id | integer, PK | não | Identificador interno | — |
| execucao_id | integer, FK → execucao | não | — | — |
| componente | varchar(50) | não | Nome da soft constraint (ex.: `estabilidade_sala`) | `SoftResult` |
| penalidade_bruta | float | não | Penalidade antes de aplicar peso | `soft_penalidades` |
| penalidade_ponderada | float | não | Penalidade após aplicar peso (`PESOS_SOFT_PADRAO` em `experiments/pipeline.py`) | `soft_custos` |
