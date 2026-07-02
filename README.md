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

## Como instalar

A fonte de verdade das dependencias e o `pyproject.toml`. Recomenda-se o
gerenciador `uv` (substituto rapido para pip+virtualenv).

### Instalacao com uv (recomendado)

Instale o uv uma unica vez (siga https://docs.astral.sh/uv/getting-started/installation/),
e depois, na raiz do projeto:

```bash
uv venv                              # cria .venv automaticamente
uv pip install -e ".[dev]"           # instala o pacote em modo editavel + ferramentas de dev
```

No Windows / PowerShell, a sequencia equivalente e:

```powershell
uv venv
uv pip install -e ".[dev]"
```

### Instalacao com pip (alternativa)

```bash
python -m venv .venv
. .venv/bin/activate                 # Linux/macOS
# .\.venv\Scripts\Activate.ps1       # Windows PowerShell
pip install -e ".[dev]"
```

## Como executar

Apos a instalacao em modo editavel, o comando `timetable` fica disponivel
no PATH do ambiente virtual. Os tres comandos abaixo sao equivalentes:

```bash
timetable                                          # comando instalado
python -m timetable.cli                            # via modulo
python -m timetable.cli data/instances/toy_UFES.ctt
```

Sem argumento posicional, o CLI executa para todas as instancias listadas
na constante `INSTANCIAS` em `timetable/cli.py`. Com argumento, executa
so a instancia informada (modo override, util para testes rapidos).

Flags uteis:

```bash
timetable --seed 123                  # muda a seed
timetable --log-level DEBUG           # mais verbosidade
timetable --elite 0.3                 # percentual de elite p/ fo_elite
timetable --visualizar-construcao     # gera HTML do construtivo fo_gulosa_cpp
```

### Configuracao do ALNS (no codigo)

Os parametros do ALNS nao sao passados por linha de comando — sao editados no codigo:

- `timetable/cli.py`: `ALNS_VARIANTE = "atual"` (variante Kiefer, com os 16 destrutivos —
  padrao atual; `"sbpo"` ou `"ambos"` sao alternativas), `ALNS_MODO`, `EXECUTAR_ALNS`.
- `timetable/solver/config.py`: `DESTROY_OPS_ATIVOS` (liga/desliga destrutivos; `None` =
  todos os 16), `SELECAO_OPERADOR` (`"roleta_pesos"` = roleta por peso, Ropke & Pisinger 2006 | `"uniforme"` =
  chance igual), e o dict `PARAMETROS_ALNS`.

Com `ALNS_VARIANTE="atual"`, cada instancia gera tambem
`outputs/analises/destrutivos/<instancia>__destrutivos.csv` (metricas por destrutivo:
chamadas, aceitos, melhorias, taxa de melhora, ganho de FO, peso final).
Detalhes em [`docs/alns.md`](docs/alns.md).

## Ferramentas de qualidade

Apos `uv pip install -e ".[dev]"`:

```bash
pytest                                # testes (quando existirem)
mypy timetable                        # verificacao de tipos
black timetable scripts               # formatacao automatica
isort timetable scripts               # ordena imports
ruff check timetable scripts          # linter rapido
```

## Saidas geradas

Durante a execucao, o projeto pode gerar arquivos 