# Configuração e execução no Windows

Verificação local realizada em 07/09/2026. Nenhuma lógica do solver foi alterada.
Foi utilizado o ambiente virtual existente; a instalação em um ambiente vazio
não foi repetida nesta verificação.

## Python e instalação

O `pyproject.toml` declara Python **>=3.10**. A versão efetivamente verificada
nesta máquina é **Python 3.11.9**, em `.venv\Scripts\python.exe`.
Para reproduzir o ambiente verificado, use a série 3.11.

No PowerShell, partindo da raiz do repositório, em uma instalação nova:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python --version
python -m pip check
$env:PYTHONHASHSEED = "0"
```

O primeiro comando pressupõe o Python 3.11 e o launcher `py` instalados.
Se a `.venv` já existe e funciona, não é necessário recriá-la. Caso a política
do PowerShell impeça `Activate.ps1`, use diretamente
`.\.venv\Scripts\python.exe` no lugar de `python`: ativação não é obrigatória.

Execute a partir de um checkout completo do repositório. O wheel empacota apenas
`timetable/`; a CLI também utiliza `config/experimento.toml` e as instâncias,
arquivos que não acompanham esse wheel. A instalação editável preserva esse fluxo.

## Dependências

Fonte principal: `pyproject.toml`. `requirements.txt` repete as dependências de
execução, mas não instala o pacote editável nem as ferramentas de desenvolvimento.

| Dependência | Requisito declarado | Versão local verificada |
| --- | --- | --- |
| matplotlib | >=3.10 | 3.10.8 |
| numpy | >=1.26 | 2.4.2 |
| openpyxl | >=3.1 | 3.1.5 |
| pandas | >=2.0 | 3.0.0 |
| pillow | >=10.0 | 12.1.0 |
| reportlab | >=4.0 | 4.5.0 |
| markdown | >=3.5 | 3.10.2 |
| tomli | >=2.0, somente Python <3.11 | dispensado no Python 3.11 |

O extra `[dev]` declara pytest, pytest-cov, mypy, black, isort e ruff.
O pytest usado foi 9.0.2. `python -m pip check` retornou
`No broken requirements found.` O pacote timetable 0.1.0 está instalado em modo
editável neste repositório.

Não foi encontrado arquivo de lock. Os limites mínimos permitem que uma
instalação futura resolva versões diferentes; as versões acima descrevem esta
verificação, sem garantir reprodução de outro ambiente.

## Entrada principal e dados

`timetable/cli.py`, função `main`, é o ponto de entrada:

```powershell
python -m timetable.cli --help
```

Após a instalação do pacote, o comando `timetable` também aponta para essa função.
Não há necessidade de executar um `main.py` separado.

A configuração padrão é `config/experimento.toml`. Ela seleciona cinco
instâncias, ALNS reativo, 740 iterações e teto de 1500 segundos por instância.
Sem indicar uma instância, a CLI processa a lista sequencialmente.

As entradas são arquivos `.ctt` ou `.txt` no formato aceito por
`timetable/parsing/parser_ctt.py:load_ctt`, com disciplinas/professores,
salas/laboratórios, dias/horários, turnos, currículos, fixações,
indisponibilidades e pesos conforme as seções da instância. Não é uma entrada
Excel. `data/instances/toy_UFES.ctt` fornece um exemplo pequeno: cinco
disciplinas, 16 aulas, três salas, um laboratório e dois turnos.

`timetable/experiments/pipeline.py:montar_contexto` faz a leitura, expande aulas,
cria domínios e cache de restrições, e prepara o avaliador.

## Comandos usuais

Preparar e executar apenas a instância pequena:

```powershell
$env:PYTHONHASHSEED = "0"
python -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42
python -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42 --iters 30 --tempo-max-s 60
```

Preparar e executar toda a lista da configuração:

```powershell
python -m timetable.cli --etapa construir --seed 42
python -m timetable.cli --etapa alns --seed 42
```

A construção executa os quatro métodos habilitados e salva o melhor. A etapa
ALNS exige essa inicial salva: não repete implicitamente os construtivos.
`carregar_inicial`, em `timetable/experiments/artefatos.py`, verifica assinaturas
da instância e do modelo, pesos, variante e consistência da solução.
Uma inicial ausente ou incompatível exige executar novamente a construção.

Opções úteis: `--config outro.toml`, `--instancia caminho` (repetível),
`--dir-construtivos pasta` e `--solucao-inicial arquivo.json` (para uma instância).

Para sintonia, separadamente, é necessário R com o pacote irace instalado:

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto
```

O launcher Windows usa `Rscript.exe` e `target-runner.bat`. O orçamento de
sintonia é independente do orçamento normal da CLI. Nenhuma campanha de irace
foi iniciada nesta verificação.

## Saídas

- `outputs/construtivos/<instância>/melhor.json`: melhor construção e resumo dos
  quatro métodos. Reexecutar a construção atualiza esse arquivo.
- `outputs/execucoes/<instância>/<run_id>.json`: registro exclusivo de cada
  execução ALNS, com solução antes/depois, FO e componentes, mudanças nas aulas
  e penalidades, configuração, orçamento efetivo, trajetória e tempos.

O runner atual grava o registro ALNS e imprime o resumo apenas depois da busca.
Ausência de mensagens durante uma execução longa não demonstra travamento.
Ctrl+C gera `KeyboardInterrupt`; não existe salvamento intermediário da rodada
nesse fluxo. O teto de tempo é conferido entre iterações.

## Execução realizada nesta verificação

Foi escolhido um diretório de construção separado para não substituir iniciais
que possam estar sendo usadas em experimentos.

Comandos efetivamente utilizados, na raiz do projeto:

```powershell
$env:PYTHONHASHSEED = "0"
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42 --dir-construtivos outputs/validacao_windows/20260907_233119/construtivos
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42 --iters 30 --tempo-max-s 60 --dir-construtivos outputs/validacao_windows/20260907_233119/construtivos
```

Resultado: ambos os processos terminaram com código zero. Melhor construtivo:
`fo_gulosa_cpp`. FO inicial/final: **6 → 6**. Foram concluídas **30/30 iterações**,
com **16/16 aulas alocadas**, **zero violações duras** e **zero aulas alteradas**.
O ALNS levou 0,844 s; o tempo registrado da etapa, sem a construção, foi 1,689 s.
A FO final provém de estabilidade de horário (6); os demais componentes são zero.
Este teste verifica funcionamento, sem demonstrar ótimo ou desempenho em
instâncias maiores.

Arquivos gerados:

- `outputs/validacao_windows/20260907_233119/comandos.txt`
- `outputs/validacao_windows/20260907_233119/construcao.log`
- `outputs/validacao_windows/20260907_233119/alns.log`
- `outputs/validacao_windows/20260907_233119/construtivos/toy_UFES/melhor.json`
- `outputs/execucoes/toy_UFES/20260907_233120_002980_seed42.json`

## Testes e problemas observados

Comando executado com `PYTHONHASHSEED=0`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Resultado: **82 passed, 1 xfailed in 11.90s**. Registro em
`outputs/validacao_windows/20260907_233119/pytest.log`.

| Arquivo | Cobertura principal |
| --- | --- |
| `tests/test_parser.py` | Leitura das instâncias, expansão e domínios |
| `tests/test_corretude.py` | Restrições, explosões, componentes da FO e operadores |
| `tests/test_solver_interface.py` | Interface, parâmetros, incumbente admissível e orçamento |
| `tests/test_regressao_fo.py` | FO conhecida e reprodução com semente |
| `tests/test_pipeline_e2e.py` | Construção, persistência, carregamento e registro ALNS |
| `tests/test_consistencia_docs.py` | Consistência entre documentação e código |
| `tests/test_irace_windows.py` | Wrapper Windows, stderr e código de falha do launcher |

A falha esperada é `CC_20262.txt`: faltam salas/laboratórios, conforme a marca
`xfail` já existente em `tests/test_parser.py`. A instância toy não apresentou
erro de leitura, construção ou execução.

Alguns acentos apareceram corrompidos na captura de texto do console. É um
problema de codificação da saída capturada; o JSON foi lido corretamente e os
processos terminaram com sucesso. Não foi necessário alterar o solver.

Há referências históricas a Tabu nos metadados do `pyproject.toml`; elas não
descrevem o fluxo atual de produção. O README atual e a CLI usam ALNS reativo.
