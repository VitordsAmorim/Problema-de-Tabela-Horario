# Changelog

Histórico de mudanças relevantes para a pesquisa — decisões metodológicas,
introdução/retirada de heurísticas, mudanças nos critérios de avaliação,
refatorações que afetam reprodutibilidade.

O formato segue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) e
o projeto adota versionamento por marco (não SemVer estrito).

## [Unreleased]

### Adicionado
- `timetable/utils/logging_setup.py` — configuração centralizada de logging.
- Flag `--log-level` no CLI (DEBUG/INFO/WARNING/ERROR, padrão INFO).
- Docstrings de topo nos módulos das pastas `constraints/`, `domain/`,
  `evaluation/`, `expansion/`, `models/`.
- `CHANGELOG.md` — este arquivo, registrando decisões de pesquisa.
- `.gitignore` reescrito com escopo amplo (IDE, outputs/, *.xlsx, *.pdf,
  artefatos LaTeX, etc.).
- `legacy/` (com `legacy/cpp/` e respectivos READMEs) para acolher o
  projeto C++ original (`construtor_ic`) usado como baseline experimental.
- `timetable/experiments/runner.py` — orquestrador do pipeline
  experimental extraído de `cli.py`. Expõe `run_instance()` e a
  dataclass `ExperimentConfig`.
- `pyproject.toml` na raiz — fonte de verdade para metadados do projeto,
  dependências runtime/dev, configuração de pytest/black/isort/mypy/ruff
  e build via hatchling. Cria o comando `timetable` no PATH apos
  instalacao editavel (`uv pip install -e ".[dev]"` ou equivalente pip).
- `.vscode/settings.json` e `.vscode/extensions.json` versionados —
  garantem formatação consistente (black + ruff fix-on-save) e
  recomendam as extensões certas para qualquer pessoa que abra o projeto.
- `timetable/utils/config_snapshot.py` — gera
  `outputs/experimentos/<run_id>/config_snapshot.json` em cada execução
  do CLI, contendo: argumentos, flags, parâmetros do solver, hash do
  commit git, branch, status do working tree (dirty/clean), versão do
  Python, plataforma e SHA-256 das instâncias usadas. Reprodutibilidade
  completa sem precisar de YAML configs externas.

### Mudado
- `outputs/comparativo_cpp_python.py` movido para `scripts/comparativo_cpp_python.py`
  e adaptado para usar caminhos relativos à raiz do projeto.
- `outputs/documentacao/` movido para `docs/` (saídas geradas saem de
  `outputs/`; documentação versionada fica em `docs/`).
- `print()` migrados para `logging` em `solver/tabu_search.py`,
  `solver/busca_local.py`, `solver/alns.py`, `solver/ruin_recriate.py`
  e `utils/metrics.py`.
- `Makefile` movido da raiz para `legacy/cpp/Makefile` (era do projeto
  C++ histórico, não fazia sentido na raiz do projeto Python).
- `cli.py` reduzido de 739 → 218 linhas. Lógica do pipeline agora vive em
  `timetable.experiments.runner.run_instance`. As constantes EXECUTAR_*,
  ENABLE_RUN_LOGS, GERAR_PDFS_HORARIOS e VARIANTES_JANELAS continuam em
  `cli.py` (são "manopla de operador") e são passadas ao runner via
  `ExperimentConfig`.

### Removido
- Arquivos vazios `timetable/models/{curriculum,curso,room,shift}.py`
  (não eram importados por ninguém).

### Pendente / a discutir
- `timetable/models/instance.py` é código órfão (importa módulos
  inexistentes); marcado com docstring de aviso, pendente de decisão.
- Migração completa de `print()` para `logging` em `cli.py` (29
  ocorrências) — adiada para próxima rodada por afetar a saída direta
  do CLI.
- ~~Empacotamento via `pyproject.toml` + `uv`~~ (concluido nesta rodada).
- Suíte de testes em `tests/` (decidido fazer).
- ~~`config_snapshot.json` por execução em `outputs/experimentos/<run_id>/`~~
  (concluído nesta rodada).
- Importação efetiva do `construtor_ic` para `legacy/cpp/` via robocopy
  (instruções em `legacy/cpp/README.md`).

---

## Histórico de decisões científicas

> Esta seção mantém o "porquê" das mudanças metodológicas. Sempre que
> uma soft constraint, um operador ou um critério for adicionado/alterado,
> registrar aqui — vira material direto para a dissertação.

### Janelas do professor — variantes v1, v2, v3

- **v1** (formulação original): mede o "span" do dia e desconta o número
  de aulas; penaliza buracos internos via `gaps = span − qtd_aulas`.
- **v2** (variante introduzida em 2025-04): conta aulas isoladas em
  qualquer dia, inclusive dias com aula única.
- **v3** (refinamento sobre v2, 2025-04): conta aulas isoladas mas
  isenta dias com exatamente uma aula (não há "isolamento" se não há
  outra aula como referência).

As três versões são mantidas em paralelo para permitir comparação direta
nos experimentos. A flag `VARIANTES_JANELAS` em `cli.py` controla quais
serão executadas.
