# Problema de Tabela-Horario

Este repositorio implementa um solver para o problema de tabela-horario academico, inspirado no formato ITC/CCTT. O foco do projeto esta em modelagem explicita do dominio, separacao de responsabilidades e evolucao incremental de heuristicas.

Hoje o pipeline principal constroi uma solucao inicial gulosa, aplica busca local com Tabu Search e gera artefatos de analise como PDFs, logs e planilhas de experimento.

## Visao geral

O objetivo do problema e alocar cada aula em:

- um slot de tempo `(dia, periodo)`
- um recurso fisico `(sala ou laboratorio)`
- um professor

respeitando restricoes obrigatorias e buscando reduzir penalidades de restricoes suaves.

No modelo adotado:

- cursos sao expandidos em aulas individuais, como `Curso#1`, `Curso#2`
- a aula e a unidade atomica de decisao
- a solucao pode ser parcial ou completa

## Fluxo do algoritmo

O fluxo principal do solver segue estas etapas:

1. Leitura da instancia de entrada `.ctt` ou `.txt`
2. Parsing da instancia em um objeto `Problema`
3. Expansao de cursos em aulas individuais
4. Geracao do dominio de alocacao de cada aula
5. Pre-processamento de estruturas para checagens hard
6. Construcao de solucao inicial gulosa
7. Refinamento via Tabu Search
8. Exportacao de resultados em PDF, JSON e XLSX

## Estrutura do projeto

```text
timetable/
|-- cli.py
|-- constraints/
|   |-- hard_checks.py
|   `-- hard_preprocess.py
|-- domain/
|   |-- dominio.py
|   |-- recursos.py
|   `-- slots.py
|-- evaluation/
|-- expansion/
|   `-- expandir_aulas.py
|-- models/
|-- parsing/
|   `-- parser_ctt.py
|-- solution/
|   |-- operacoes.py
|   `-- solucao.py
|-- solver/
|   |-- busca_local.py
|   |-- construtivo.py
|   |-- ruin_recriate.py
|   `-- tabu_search.py
|-- utils/
`-- visualization/

data/
`-- instances/

outputs/
|-- experimentos/
|-- horarios_pdf/
`-- logs/
```

## Principais entidades

### Aula

Representa uma ocorrencia individual de um curso, identificada por `id_aula`, como `TecCos#1`.

### Slot

Representa um intervalo de tempo composto por dia e periodo.

### Recurso

Representa um ambiente fisico, como sala ou laboratorio, com tipo e capacidade.

### Opcao de alocacao

Combinacao de slot e recurso elegivel para uma aula.

### Solucao

Mapeia `id_aula -> Alocacao` e mantem indices auxiliares para checagens eficientes.

## Restricoes hard implementadas

- `RFt1`: aulas do mesmo curso nao podem ocorrer no mesmo slot
- `RFt2`: professor nao pode ministrar duas aulas simultaneamente
- `RFt2 (curriculo)`: curriculos nao podem ter conflitos de horario
- `RFt3`: um recurso nao pode ser usado por mais de uma aula no mesmo slot
- `RFt4`: indisponibilidades devem ser respeitadas
- `RFt5`: aulas fixas devem ser respeitadas
- `RFt6`: tipo da aula deve ser compativel com o tipo do recurso
- `RFt8`: a capacidade do recurso deve atender o numero de alunos

Algumas restricoes relacionadas a preferencias e organizacao de horarios estao sendo tratadas como soft constraints.

## Heuristicas e busca

O projeto usa um construtivo guloso como ponto de partida, com heuristicas como:

- `MRV` para priorizar aulas com menos opcoes
- ordenacao de candidatos por criterios de viabilidade e qualidade
- checagem hard incremental antes de cada alocacao

Depois da solucao inicial, o pipeline atual aplica Tabu Search e operadores auxiliares de melhora.

## Como executar

Com o ambiente virtual ativo ou chamando o Python do `.venv`:

```bash
python -m pip install -r requirements.txt
python -m timetable.cli
```

Para informar uma instancia especifica:

```bash
python -m timetable.cli data/instances/toy_UFES.ctt
python -m timetable.cli data/instances/ALG_20241.txt
```

Se nenhum caminho for informado, o CLI usa por padrao:

```text
data/instances/ALG_20241.txt
```

No Windows, a forma mais direta costuma ser:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m timetable.cli
```

## Saidas geradas

Durante a execucao, o projeto pode gerar arquivos em:

- `outputs/horarios_pdf/01_guloso`
- `outputs/horarios_pdf/02_final`
- `outputs/experimentos`
- `outputs/logs/runs`

## Estado atual

- parser de instancias funcional
- modelagem explicita de dominio
- restricoes hard implementadas
- construtivo guloso funcional
- avaliacao com componentes soft
- busca local e Tabu Search em desenvolvimento continuo
- exportacao de PDF, JSON e XLSX disponivel

## Observacoes

- o `README` descreve o fluxo principal atual, nao necessariamente todos os experimentos ou modulos antigos presentes no repositorio
- o arquivo de entrada aceito pelo CLI hoje pode ser `.ctt` ou `.txt`, desde que esteja no formato esperado pelo parser
- o projeto foi estruturado para facilitar extensao academica, comparacao de heuristicas e instrumentacao experimental
