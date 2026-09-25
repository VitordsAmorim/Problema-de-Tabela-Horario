# Executar e reproduzir no Windows

Guia principal para preparar o ambiente, executar a CLI e validar o projeto. Para localizar,
ler, exportar ou transferir resultados, usar o [guia de armazenamento](../outputs/README.md).
Os exemplos abaixo são executados em PowerShell, na raiz do repositório.

Versões fixas: CPython **3.11.9**, `.venv` na raiz, `requirements-lock.txt`; para sintonia,
R **4.6.1** e irace **4.4.3**, com PowerShell 7. O pacote aceitar Python >= 3.11 não autoriza
misturar versões numa mesma análise experimental. As versões usadas ficam registradas em
cada campanha.

## Instalação

Instalar Git e Python (e R, para sintonia). Em uma máquina nova:

```powershell
Set-Location "$env:USERPROFILE\Documents"
git clone https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git
Set-Location Problema-de-Tabela-Horario
git rev-parse HEAD
```

Na raiz do projeto. Nesta máquina o Python 3.11.9 é da Microsoft Store e não há launcher `py`;
em outra instalação, informar o caminho real do executável 3.11.9.

```powershell
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 --version
# Somente se a .venv ainda não existir:
& $py311 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
```

Não copiar `.venv` entre computadores, não instalar em `outputs` e não substituir uma `.venv`
existente sem conferir sua versão e os processos que a usam. `pyproject.toml` declara as
dependências diretas; o lock fixa também as transitivas. A extensão opcional do CPLEX tem
lock próprio ([BRKGA e CPLEX](BRKGA_E_CPLEX.md#cplex-ufes)). Para reproduzir uma campanha
antiga, usar a revisão Git e o lock registrados nela, não o lock atual.

## Terminal e R/irace

Em cada terminal novo, na raiz, ajustando o caminho do R:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".venv/Scripts/python.exe").Path
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
& $env:TT_RSCRIPT --version
```

Instalar ou conferir o irace 4.4.3 e suas dependências:

```powershell
Remove-Item Env:TT_PREPARAR_VERIFICAR -ErrorAction SilentlyContinue
& $env:TT_RSCRIPT --vanilla scripts/manutencao/preparar_irace.R
if ($LASTEXITCODE -ne 0) { throw "Falha na preparação do irace." }
```

Se o Windows bloquear os scripts do projeto: `Set-ExecutionPolicy -Scope Process RemoteSigned`.
Em campanhas longas, desativar suspensão, hibernação e ação da tampa na tomada, registrando a
configuração anterior para restaurá-la.

## Segundo computador

Com alterações locais preservadas, atualizar e conferir o commit:

```powershell
git status --short
git pull --ff-only
git rev-parse HEAD
.\scripts\manutencao\preparar_segundo_computador.ps1 -SomenteVerificar
```

`-SomenteVerificar` não instala, não constrói e não roda a suíte: confere Python, R, irace,
dependências, `pip check` e iniciais. Sem a opção, o script instala o lock e o projeto,
pode construir iniciais ausentes e roda os testes; `-PythonExe` e `-RscriptExe` aceitam
caminhos personalizados. Obter antes as iniciais existentes pelo Git ou por cópia; não
reconstruí-las só porque um caminho mudou. Inicial existente e incompatível faz o script falhar.

Importar uma cópia externa compatível das iniciais:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/verificar_iniciais_preparacao.py False `
    --origem-iniciais "D:/AcervoMestrado/iniciais/construtivos"
.\.venv\Scripts\python.exe scripts/manutencao/verificar_iniciais_preparacao.py True
```

`True` é somente leitura. `False` sem origem pode construir arquivos ausentes; não usá-lo para
contornar falha de hash. O conjunto vigente vem de `[execucao].dir_construtivos` no
`config/ufes/experimento.toml`:
`outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/` (versionado no Git).

| Instância | FO inicial de referência, construção seed 42 |
|---|---:|
| ALG_20232 | 1685 |
| ALG_20241 | 400 |
| VIX_20232 | 565 |
| VIX_20241 | 285 |
| toy_UFES | 40 |

Igualdade de FO não comprova igualdade da grade: hashes e factibilidade são conferidos.
Nunca editar um manifesto para aceitar arquivos divergentes. Campanhas ignoradas pelo Git
são transferidas à parte ([outputs](../outputs/README.md#transferir-e-arquivar)).

## Executar a CLI

Com o ambiente e as variáveis de terminal preparados nas seções anteriores:

```powershell
.\.venv\Scripts\python.exe -m timetable.cli --help
# Construção descartável:
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa construir --seed 42
if ($LASTEXITCODE -ne 0) { throw "Falha na construção." }
# ALNS com origem explícita da inicial:
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt `
    --etapa alns --seed 42 --seed-construcao 42 --iters 740 --tempo-max-s 2400 `
    --solucao-inicial outputs/ufes/solucoes_construtivas/testes/atual/iniciais/toy_UFES/melhor.json --excel
if ($LASTEXITCODE -ne 0) { throw "Falha no ALNS ou na exportação." }
```

O resultado fica em `outputs/ufes/alns/testes/atual/`; o próximo lote ALNS substitui
esse slot. As soluções construtivas ficam em `outputs/ufes/solucoes_construtivas/`.

Sem instância explícita, a CLI usa as cinco do TOML. `--problema itc` e `--metodo brkga|cplex`
selecionam os outros fluxos. O ALNS exige inicial salva e nunca a reconstrói; no modo
descartável procura a inicial de teste antes da padrão. `--solucao-inicial` ou
`--dir-construtivos` tornam a origem explícita; inicial incompatível causa erro, sem fallback.

Para preservar o exemplo com a Toy atual, salvar primeiro um conjunto de iniciais citável:

```powershell
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa construir `
    --seed 42 --preservar iniciais_toy_01
if ($LASTEXITCODE -ne 0) { throw "Falha ao preservar as iniciais Toy." }
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa alns `
    --seed 99 --seed-construcao 42 --iters 740 --preservar avaliacao_toy_01 `
    --solucao-inicial outputs/ufes/solucoes_construtivas/campanhas/iniciais_toy_01/construtivos/toy_UFES/melhor.json
if ($LASTEXITCODE -ne 0) { throw "Falha na avaliação Toy preservada." }
```

Os dois nomes devem ser novos e o código precisa estar commitado. A inicial deve corresponder
aos bytes da entrada: a Toy atual não usa a inicial de produção da Toy histórica.
Os [conjuntos e regras de compatibilidade](../outputs/README.md#iniciais) ficam no guia de
armazenamento. `--seed` controla o ALNS;
`--seed-construcao` só confere a semente esperada da inicial. Matrizes com várias sementes
usam os executores de [experimentos](EXPERIMENTOS.md). O TOML padrão tem 740 iterações e
teto de 1500 s; o protocolo de sintonia usa teto de 2400 s. Ctrl+C preserva a incumbente
como interrompida e sai com código 130; isso não equivale a orçamento completo.

As opções específicas e os protocolos ficam em seus respectivos guias:

| Execução | Guia |
|---|---|
| Construção, avaliação e ALNS ITC | [ITC-2007](ITC2007.md#construção-inicial) |
| BRKGA UFES/ITC e CPLEX UFES | [Métodos de comparação](BRKGA_E_CPLEX.md) |
| Pilotos, sintonia e campanhas com várias sementes | [Experimentos](EXPERIMENTOS.md) |

## Conferir a Toy

Python 3.11.9, PYTHONHASHSEED=0, sementes de construção e ALNS 42, 740 iterações:

| Execução | Resfriamento | FO inicial → final | Aulas alteradas |
|---|---|---|---:|
| CLI padrão, comando acima | `razao_declinio=None`, taxa 0,97, piso 0,05 | 40 → 25 | 12 |
| Regressão congelada | `razao_declinio=0.0476`, taxa e piso derivados | 40 → 35 | 11 |

São configurações diferentes; não alterar a referência para coincidir com a CLI. A regressão
compara solução completa, componentes da FO e trajetória, com os parâmetros salvos na referência:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/validar_fluxo_acervo.py
if ($LASTEXITCODE -ne 0) { throw "Falha na regressão Toy." }
```

A leitura do registro, a conferência do orçamento e a localização do Excel estão em
[consultar um resultado](../outputs/README.md#consultar-um-resultado).

## Testes

Executar um grupo por vez, conforme a alteração:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q -m rapido
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q -m integracao
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q -m regressao
```

Antes de abrir uma campanha científica, executar a suíte completa, sem filtro:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q --durations=15 --junitxml "{saida}/junit.xml"
```

Os comandos usam o mesmo slot: executá-los em sequência. `{saida}` é substituído pelo
gerenciador; destino, retenção dos logs/XML e regras de substituição estão em
[armazenamento de testes](../outputs/README.md#testes). A alternativa direta
`python -m pytest -q` executa tudo usando os temporários padrão do pytest.

Verificações auxiliares:

```powershell
.\.venv\Scripts\python.exe scripts/analises/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_consistencia_docs.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_workflow.py
```

O gerador mantém uma única ficha de parâmetros em `docs/` e move as anteriores para
`docs/historico/`; a ficha é derivada e não autoriza trocar parâmetros. O verificador confere
contra o código os números declarados nos guias, no parágrafo de limitações do artigo e nos
comentários dos cenários, além dos links locais dos guias e READMEs ativos. Os testes ITC
exigem `g++` no PATH; os de CPLEX são pulados sem a extensão. A auditoria com irace exige
`Rscript` e irace 4.4.3 e é pulada quando indisponíveis. Skips aparecem no resumo e não
validam essas integrações. Para conferir o target antes da sintonia, seguir o
[teste curto do irace](EXPERIMENTOS.md#teste-curto-do-irace).

A CI roda os três grupos em jobs separados em todo push
e pull request, com Python 3.11.9 e `PYTHONHASHSEED=0`; confere os caminhos dos
scripts, instâncias e locks antes de executar. O job de integração instala g++ e
a extensão CPLEX. O job de regressão também executa construção e ALNS Toy, com
a inicial salva indicada explicitamente. Logs/XML e saídas Toy são anexados a
cada execução da CI a partir dos slots atuais de `outputs/ufes/`.
O workflow existir não comprova uma execução aprovada no GitHub.

Critérios de classificação dos testes, fixtures e auxiliares:
[organização dos testes](../tests/README.md).

## Qualidade do código

As ferramentas usam Python 3.11 e as versões já fixadas no lock. Executar antes de enviar:

```powershell
.\.venv\Scripts\python.exe -m ruff check timetable scripts tests tuning/irace
.\.venv\Scripts\python.exe -m mypy --follow-imports=skip `
    timetable/experiments/contratos.py timetable/experiments/persistencia.py `
    timetable/experiments/colecao.py timetable/experiments/runner.py `
    timetable/experiments/config_io.py timetable/experiments/brkga.py `
    timetable/experiments/cplex.py timetable/experiments/itc.py timetable/utils/config_snapshot.py
```

O job `qualidade` da CI executa esses mesmos comandos. A checagem de tipos cobre os
contratos e seus produtores; `--follow-imports=skip` delimita esse escopo, sem declarar
o restante do projeto integralmente tipado. Black, Ruff e mypy estão alinhados ao Python 3.11;
o gate de lint é o Ruff, sem acrescentar outro formatador obrigatório.

Os 18 arquivos protegidos pela assinatura do modelo UFES têm exceções de lint enumeradas
por arquivo e regra no `pyproject.toml`, sem ignorar pastas inteiras. `tests/test_qualidade.py` exige a assinatura congelada enquanto essas
exceções existirem: quando o modelo e as iniciais forem renovados, corrigir esses arquivos
e retirar suas exceções. Nos scripts, `noqa: E402` documenta imports que precisam ocorrer
depois de selecionar a raiz de execução. Fora disso não há exceções de lint; não aplicar
`ruff --fix` indiscriminadamente aos arquivos congelados.
