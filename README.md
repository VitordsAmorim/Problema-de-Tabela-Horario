# Problema de Tabela-Horário — COMP-UFES

Solver para o **Problema de Tabela-Horário Universitário** (PTHU), na formulação
**COMP-UFES** — uma adaptação do *Curriculum-Based Course Timetabling* (CB-CTT,
ITC-2007) à realidade dos cursos de computação da UFES. O pipeline constrói uma
solução inicial e a refina com **ALNS** (*Adaptive Large Neighborhood Search*),
gerando artefatos de análise (planilhas, PDFs, logs).

Projeto de mestrado (PPGI/UFES). A documentação de aprofundamento fica em `docs/`
(ver [Documentação](#documentação)); este README é a visão geral prática.

---

## Visão geral

Cada **aula** é alocada em um **timeslot** — a combinação de um **período**
`(dia, horário)` (ex.: segunda às 10h) com uma **sala** ou **laboratório** —,
respeitando as restrições **rígidas** (hard) e minimizando as penalidades das
**flexíveis** (soft). A cada aula é ainda associado um **professor** (dentre os da
disciplina), relevante para restrições como conflito de professor, janelas e
sobrecarga.

> Terminologia: **período** = `(dia, horário)`; **timeslot** = período + sala.
> No código, `Periodo(dia, horario)` é o período e `Timeslot(periodo, recurso)`
> é o timeslot; `horario` é o índice do horário dentro do dia.

- Cursos são **expandidos em aulas atômicas** (`Curso#1`, `Curso#2`, …); a aula é
  a unidade de decisão.
- Uma solução é **viável** se não viola nenhuma restrição hard; entre as viáveis,
  busca-se a de menor **função objetivo (FO)** = soma ponderada das softs violadas.

## Formulação (COMP-UFES)

**8 restrições fortes (hard):** RFt1 aulas em horários distintos · RFt2 sem
conflito de currículo/professor · RFt3 sala não pode ter duas aulas no mesmo
horário · RFt4 indisponibilidades · RFt5 horários fixos · RFt6 tipo de ambiente
(sala × laboratório) · RFt7 obrigatórias no turno do curso · RFt8 capacidade da
sala.

**6 restrições fracas (soft):** RFc1 compactação do currículo · RFc2 estabilidade
de sala · RFc3 optativas no turno · RFc4 estabilidade de horário · RFc5 janelas de
professor · RFc6 sobrecarga de professor. Os **pesos são ajustáveis por campus**
(ex.: sobrecarga tem peso alto em Alegre, que tem 3 turnos; zero onde não se aplica).

Detalhes e origem da formulação: artigo ERI-ES 2024 em `docs/referencias/`.

---

## Como o pipeline funciona hoje

Para cada instância, o `runner` executa:

1. **Parsing** da instância (`.ctt`/`.txt`) → objeto `Problema`.
2. **Expansão** dos cursos em aulas atômicas.
3. **Domínios**: para cada aula, os **timeslots** viáveis `(período + sala)` sob as
   restrições hard.
4. **Construção** (4 construtivos, todos com escolha da aula por *MRV*; diferem na
   escolha do candidato — ver `docs/guias/construtivos.md`):
   `guloso_restricao_mrv_lcv`, `aleatorio`, `fo_gulosa_cpp` (alias: `fo_gulosa`;
   é Python puro — o "cpp" indica equivalência ao `construtor_ic` C++), `fo_elite`.
   Aulas sem slot viável passam pelo **reparo por explosão**
   (denominação do projeto para a *cadeia de ejeção* — Glover 1996; Rego 1998),
   que desloca aulas em cascata para abrir espaço.
5. **Variante de janela**: só a **v3** da soft de janelas existe em produção
   (default do avaliador); as formulações v1/v2 foram arquivadas em
   `legacy/evaluation_janelas/`.
6. **Seleção do melhor**: com o modo `unico` (`--alns-modo` / TOML), o ALNS é
   aplicado apenas ao **melhor par global** da instância (critério: viável →
   menos aulas não-alocadas → menor FO), que costuma ser o `fo_gulosa_cpp`.
7. **Melhoria por ALNS** — o método principal. A variante é escolhida por
   `--alns-variante` (ou chave equivalente no TOML):
   - `"proposto"` (padrão) — ALNS do projeto: **16 destrutivos + 11 reparos**.
   - `"sbpo"` — réplica do ALNS do artigo SBPO 2024 (conjunto próprio de operadores).
   - `"ambos"` — roda os dois e gera um comparativo.
   - `"nenhum"` — pula a melhoria (só construtivos).
   Dentro do `"proposto"`, o **modo de seleção de operadores** (`SELECAO_OPERADOR`):
   `"selecao_reativa"` (**padrão e método defendido na dissertação** —
   probabilidades reativas recalculadas a cada B iterações; inspirado no GRASP
   com α reativo, Prais & Ribeiro 2000 / Souza 2024). Os modos `"roleta_pesos"`
   (roleta adaptativa, Ropke & Pisinger 2006) e `"uniforme"` continuam no código
   como **tratamentos de comparação adiados** — ver
   [`docs/comparacao_modos_selecao.md`](docs/comparacao_modos_selecao.md).
8. **Critério de parada** (híbrido — o que vier primeiro): número de iterações
   (`iters`), estagnação (`max_iters_sem_melhoria`) ou tempo (`tempo_max_s`).
9. **Exportações** (ver [Saídas geradas](#saídas-geradas)).

> Busca Tabu (pura e híbrida com *ruin-and-recreate*) existe no código como
> alternativa de melhoria, mas está **desligada por padrão** (chaves
> `executar_tabu_*` do TOML).

---

## Configuração (`config/experimento.toml` + CLI)

A configuração é **externa ao código** desde 2026-07: o arquivo versionado
**`config/experimento.toml`** substitui as constantes que ficavam hardcoded no
topo do `cli.py`. Precedência (da menor para a maior):

```
defaults do código  <  config/experimento.toml  <  argumentos de CLI
```

- **`config/experimento.toml`**: instâncias, variantes de janela, construtivos
  ativos, variante/modo do ALNS, geração de PDFs, execução das Tabus. As tabelas
  `[parametros.alns]`, `[parametros.alns_sbpo]` e `[parametros.tabu]` fazem
  **override parcial** dos dicts de `timetable/solver/config.py`. Chave
  desconhecida gera **erro** com a lista das chaves válidas (proteção contra
  typos). Loader: `timetable/experiments/config_io.py` (`tomllib`; em
  Python < 3.11, dependência condicional `tomli>=2.0`).
- **`timetable/solver/config.py`**: continua a fonte dos defaults do solver —
  `DESTROY_OPS_ATIVOS` (liga/desliga destrutivos), `SELECAO_OPERADOR`, e o dict
  `PARAMETROS_ALNS` (`iters`, `fracao_destroy`, `tempo_max_s`,
  `max_iters_sem_melhoria`, temperatura, etc.) — sobreponível via TOML.

Mecânica detalhada do ALNS: `docs/alns.md`.

## Instalação

Requer **Python ≥ 3.10**. A fonte de verdade das dependências é o `pyproject.toml`.

```bash
# Recomendado: uv (https://docs.astral.sh/uv/)
uv venv
uv pip install -e ".[dev]"

# Alternativa: pip
python -m venv .venv
. .venv/bin/activate                 # Linux/macOS
# .\.venv\Scripts\Activate.ps1       # Windows PowerShell
pip install -e ".[dev]"
```

## Execução

```bash
timetable                                          # instâncias do config/experimento.toml
python -m timetable.cli                            # idem (via módulo)
python -m timetable.cli data/instances/toy_UFES.ctt   # só essa instância (teste rápido)
```

Sem argumento, roda todas as instâncias do `config/experimento.toml` e gera o
comparativo cross-instância. Argumentos de CLI (sobrepõem o TOML):

- `--config PATH` — usa outro arquivo TOML de configuração.
- `--instancia PATH` — instância a executar (repetível).
- `--construtivos a,b` — construtivos ativos (lista separada por vírgula).
- `--alns-variante {proposto,sbpo,ambos,nenhum}` — variante do ALNS.
- `--alns-modo {todos,focado,unico}` — modo de execução do ALNS.
- Mantidos: `--seed 123`, `--elite 0.3` (elite do `fo_elite`),
  `--visualizar-construcao`, `--log-level DEBUG` e a instância posicional.

## Saídas geradas

Tudo em `outputs/` (ignorado pelo Git, exceto `outputs/results/`):

| Arquivo / pasta | Finalidade |
|---|---|
| `instancias/<inst>/horarios.xlsx` | Grades da solução + aba "Análise FO". |
| `instancias/<inst>/*.pdf` | Grade por sala, por currículo, por professor e análise da FO. |
| `analises/destrutivos/<inst>__destrutivos.csv` | Eficiência por **destrutivo** (chamadas, aceitos, melhorias, taxa, ganho de FO, peso final). |
| `analises/reparos/<inst>__reparos.csv` | Idem, por **reparo**. |
| `solucoes/` | Soluções em TXT geradas pelo runner (antes iam para `data/solucoes_cpp/`, que voltou a ser só insumo de comparação com o C++). |
| `config_snapshot_ultimo.json` | Snapshot de configuração (reprodutibilidade: flags, parâmetros, hash do commit, hashes das instâncias). |
| `logs/runs/` | 1 JSON por `(run × instância)`. |
| `visualizacao_construcao/` | HTML do construtivo (com `--visualizar-construcao`). |

## Estrutura do projeto

```text
timetable/
├── cli.py                  # ponto de entrada (args de CLI; config vem do TOML)
├── models/                 # modelo de domínio: problema.py (Problema, Curso,
│                           #   Sala, Laboratorio, Turno, Curriculo, AulaFixa,
│                           #   Indisponibilidade) e aula.py (Aula)
├── parsing/                # parser_ctt.py: só o load_ctt() (re-exporta models)
├── expansion/              # cursos → aulas atômicas
├── domain/                 # domínios de alocação
├── constraints/            # checagens hard (incrementais) + pré-processamento
├── solution/               # Solucao e operações incrementais (alocar/desalocar)
├── evaluation/             # função objetivo e softs
├── solver/
│   ├── base.py             # ResultadoSolver + registro SOLVERS (interface comum)
│   ├── construtivo.py      # os 4 construtivos
│   ├── explosao.py         # reparo por explosão
│   ├── alns.py             # ALNS "proposto" (laço, aceitação SA, pesos, reparos)
│   ├── alns_destroy_ops.py # os 16 destrutivos
│   ├── reparos/            # reparos soft-específicos
│   ├── selecao/            # modos de seleção (selecao_reativa)
│   ├── alns_sbpo.py        # ALNS variante SBPO
│   └── tabu_search.py      # busca tabu (alternativa, desligada por padrão)
├── experiments/            # runner, pipeline.py (montar_contexto), config_io.py
├── utils/                  # exportadores, logs, snapshot
└── visualization/          # PDFs e grades

config/           # experimento.toml (configuração versionada do pipeline)
data/instances/   # instâncias de entrada
docs/             # documentação (ver abaixo)
outputs/          # artefatos gerados (inclui solucoes/, ignorado pelo Git)
tests/            # suíte pytest (parser, modelo, regressão de FO, SOLVERS)
legacy/           # material arquivado (análise de sensibilidade,
                  #   evaluation_janelas: variantes v1/v2 da soft de janelas)
scripts/          # utilitários avulsos
```

> **Nota sobre as instâncias VIX (correção de dados).** As instâncias
> `VIX_20232` e `VIX_20241` eram **inviáveis** na versão original por dois motivos
> nos dados: (1) disciplinas com professor de **placeholder de departamento**
> (`DPTMAT`, `DPTELE`, `DPTFIS`, `DPTSTA`, `DPSEST`) eram tratadas como um único
> docente pela RFt2; (2) `ALGLIN` e `CELE2` estavam fixadas na **mesma Sala201 no
> mesmo horário** (só VIX_20232). Após consulta aos professores, os placeholders
> foram substituídos por **docentes sintéticos únicos por disciplina**
> (`DPTMAT_prof_01`, `DPTMAT_prof_02`, …) e a **fixação de sala** das 4 aulas em
> conflito foi removida (mantendo o horário). Com isso ambas ficaram viáveis
> (VIX_20232: 65/65; VIX_20241: 79/79, `hard_ok=True`). Detalhe e justificativa em
> [`docs/analises.md`, seção "Conflito das instâncias VIX"](docs/analises.md).

## Documentação

- **`docs/PENDENCIAS.md`** — **comece por aqui.** Fonte única do trabalho em aberto, com o
  escopo da versão-base (§0) e a ordem de execução com as dependências (§0.1).
- **`docs/decisoes.md`** — registro das decisões do projeto, abertas (D10 a D13) e fechadas
  (D1 a D9), com as alternativas descartadas e o ponteiro para o `CHANGELOG.md`.
- **`docs/CONTINUACAO_PROJETO.md`** — handoff e estado do código. As seções 0.1 em diante
  descrevem julho de 2026; para o estado corrente valem os dois arquivos acima.
- **`docs/roteiro_dissertacao.md`** — roteiro da dissertação: contribuição, perguntas de
  pesquisa, protocolo experimental e estrutura do texto.
- **`docs/alns.md`** — mecânica consolidada do ALNS (operadores, parâmetros, seleção).
- **`docs/guias/`** — explicações de componentes: `construtivos.md`, `arquitetura.md`, e o **`catalogo_alns.xlsx`** (referência dos 16 destrutivos, 11 reparos, softs e variantes de janela).
- **`docs/analises.md`** — avaliações pontuais, consolidadas num arquivo: auditoria do ALNS, conflito das instâncias VIX (inviabilidade, diagnóstico **e** correção aplicada) e a nota sobre a análise de sensibilidade. As três eram arquivos separados em `docs/analises/`, que não existe mais.
- **`docs/referencias/`** — artigos e trabalhos de base (Kiefer 2017, ERI-ES 2024, TCC Souza).
- **`CHANGELOG.md`** — registro histórico, com o porquê e os números de cada decisão.

## Testes

A suíte fica em `tests/` (pytest, instalado com o extra `[dev]`): parse de todas
as instâncias, consistência do modelo, expansão/domínios, testes do registro
`SOLVERS` e **regressão de FO** na `toy_UFES` (construtivo guloso seed 7 →
FO 26.0 exata; ALNS seed 42 → best 5.0 em 143 iterações). A regressão do ALNS é
bit-a-bit **somente sob `PYTHONHASHSEED=0`** — sem isso o teste é *skipped* e
valem os testes de propriedade.

```bash
pytest                        # suíte completa
PYTHONHASHSEED=0 pytest       # Linux/macOS: inclui a regressão exata do ALNS
```

```powershell
$env:PYTHONHASHSEED="0"; pytest   # Windows PowerShell
```

## Ferramentas de qualidade

Após `uv pip install -e ".[dev]"`:

```bash
pytest                 # testes (ver seção acima)
mypy timetable         # verificação de tipos
ruff check timetable   # linter
black timetable        # formatação
isort timetable        # ordena imports
```
