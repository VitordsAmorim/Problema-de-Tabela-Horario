# Executar e reproduzir no Windows

Revisado em 17/09/2026. Usar CPython **3.11.9**, `.venv` na raiz e
`requirements-lock.txt`. Para sintonia, o preparador exige R **4.6.1** e irace **4.4.3**.
As versões efetivamente usadas ficam registradas na campanha. O pacote aceitar Python >=3.11
não autoriza misturar versões na mesma análise experimental.

## Instalação

Instalar Git e Python. Para sintonia, instalar também R e usar PowerShell 7.
Em uma máquina nova, obter o projeto:

```powershell
Set-Location "$env:USERPROFILE\Documents"
git clone https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git
Set-Location Problema-de-Tabela-Horario
git rev-parse HEAD
```

Se já existe um clone, entrar nele. O Python instalado pelo instalador tradicional
pode estar em `$env:LOCALAPPDATA\Programs\Python\Python311\python.exe`;
conferir a versão pelo caminho real antes de criar o ambiente.

PowerShell, na raiz do projeto. Não copiar `.venv` entre computadores nem instalar em `outputs`.
Nesta máquina o Python 3.11.9 é da Microsoft Store e não há launcher `py`:

```powershell
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 --version
# Somente se a .venv ainda não existir:
& $py311 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
```

Em outra instalação, informar o caminho real do executável 3.11.9. Não substituir uma
`.venv` existente sem investigar sua versão e os processos que a usam. As dependências
diretas ficam no `pyproject.toml`; o lock fixa também as transitivas e ferramentas de
desenvolvimento. O `requirements.txt` duplicado foi retirado. Chamar o executável dispensa
ativação do ambiente e mantém explícito qual Python está sendo usado.

O lock inclui `pdfplumber==0.11.9` e suas transitivas para ler as ofertas em PDF,
e `xlsxwriter==3.2.9` para exportar a comparação UFES/ALNS. Essa exportação usa
somente Python; não exige Node, Codex nem `@oai/artifact-tool`. `openpyxl` continua
usado nos demais exportadores e na leitura/conferência das planilhas.

Essas inclusões, em 16/09/2026, preservaram todas as versões já fixadas. Ainda assim,
mudam o lock e o registro do ambiente: campanhas novas devem congelar esse estado.
Para reproduzir uma campanha anterior, usar suas fontes e dependências congeladas;
não retomar uma campanha antiga substituindo seu lock pelo atual.

## Terminal e R/irace

Definir em cada terminal novo, na raiz do projeto, ajustando o caminho do R:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".venv/Scripts/python.exe").Path
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
& $env:TT_RSCRIPT --version
```

Para instalar ou conferir o irace 4.4.3 e suas dependências:

```powershell
Remove-Item Env:TT_PREPARAR_VERIFICAR -ErrorAction SilentlyContinue
& $env:TT_RSCRIPT --vanilla scripts/manutencao/preparar_irace.R
if ($LASTEXITCODE -ne 0) { throw "Falha na preparação do irace." }
```

Se o Windows bloquear os scripts PowerShell do projeto, a política pode ser ajustada
somente para a sessão com `Set-ExecutionPolicy -Scope Process RemoteSigned`.
Durante campanhas longas, configurar o Windows para não suspender ou hibernar quando
ligado à tomada. Registrar a configuração anterior para restaurá-la ao terminar.
Tela ligada não é requisito do solver; fechamento da tampa e reinícios também precisam
ser considerados. Execução e retomada estão em [experimentos](EXPERIMENTOS.md).

## Segundo computador

Com alterações locais preservadas, atualizar o clone e comparar o commit:

```powershell
git status --short
git pull --ff-only
git rev-parse HEAD
```

As cinco iniciais científicas e seu manifesto entram no Git. Primeiro verificar:

```powershell
.\scripts\manutencao\preparar_segundo_computador.ps1 -SomenteVerificar
```

Esse modo não instala, constrói nem executa a suíte. Confere Python/R/irace, dependências,
`pip check` e iniciais. Para preparar uma máquina nova após instalar Python e R:

```powershell
.\scripts\manutencao\preparar_segundo_computador.ps1
# Caminhos personalizados, se necessário:
.\scripts\manutencao\preparar_segundo_computador.ps1 -PythonExe 'C:\caminho\python.exe' `
    -RscriptExe 'C:\caminho\Rscript.exe'
```

O modo completo instala o lock e o projeto, pode construir iniciais ausentes e roda testes.
Antes dele, obter por Git ou cópia as iniciais existentes da campanha; não reconstruir só
porque um caminho antigo mudou. Se uma inicial existe mas é incompatível, o script falha.
Para o teste documental em um clone sem a planilha derivada, gerar a ficha de parâmetros
conforme a seção de testes antes de repetir a suíte.

As iniciais vigentes vêm pelo Git. Para importar uma cópia externa compatível,
substituir o caminho de exemplo abaixo; a antiga árvore de outputs não é necessária:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/verificar_iniciais_preparacao.py False `
    --origem-iniciais "D:/AcervoMestrado/iniciais/construtivos"
.\.venv\Scripts\python.exe scripts/manutencao/verificar_iniciais_preparacao.py True
```

`True` é somente leitura. `False` sem origem pode construir arquivos ausentes; não usá-lo
como tentativa automática de resolver uma falha de hash. `--origem-iniciais` valida e copia
apenas ausentes. O conjunto vigente vem de `[execucao].dir_construtivos` no TOML:

```text
outputs/iniciais/ufes/iniciais_producao_20260909/construtivos/
```

| Instância | FO inicial de referência, construção seed 42 |
|---|---:|
| ALG_20232 | 1685 |
| ALG_20241 | 400 |
| VIX_20232 | 565 |
| VIX_20241 | 285 |
| toy_UFES | 40 |

Igualdade da FO não comprova igualdade da grade: os hashes e a factibilidade são conferidos.
Nunca editar um manifesto para aceitar arquivos divergentes. Pacotes completos de resultados
ignorados pelo Git são transferidos separadamente, pelos comandos do [acervo](ACERVO_RESULTADOS.md).

## Executar a CLI

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m timetable.cli --help
# Teste de construção descartável:
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa construir --seed 42
if ($LASTEXITCODE -ne 0) { throw "Falha na construção." }
# Teste ALNS com origem explícita da inicial:
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt `
    --etapa alns --seed 42 --seed-construcao 42 --iters 740 --tempo-max-s 2400 `
    --solucao-inicial outputs/testes/ufes/construtivo/sanidade/atual/iniciais/toy_UFES/melhor.json --excel
if ($LASTEXITCODE -ne 0) { throw "Falha no ALNS ou na exportação." }
```

Sem instância explícita, a CLI usa as cinco do TOML. O ALNS exige inicial salva; nunca a
reconstrói implicitamente. No modo descartável, procura a inicial de teste antes da padrão.
`--solucao-inicial` ou `--dir-construtivos` explicita a origem. Uma inicial incompatível causa
erro, sem fallback silencioso. A construção padrão grava em `outputs/testes/ufes/construtivo/sanidade/atual`.

Para preservar uma avaliação e fixar a inicial científica:

```powershell
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa alns `
    --seed 99 --iters 740 --preservar avaliacao_toy_01 `
    --solucao-inicial outputs/iniciais/ufes/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json
```

O nome deve ser novo. `--seed` controla o ALNS; `--seed-construcao` informa a semente esperada
da inicial, sem construí-la. `--preservar` conserva plano, registro, inicial, fontes e ambiente;
matrizes com várias sementes usam os executores científicos. O TOML padrão tem 740 iterações e teto
de 1500 s; o protocolo de sintonia tem teto de 2400 s. Não confundir as configurações.

Ctrl+C preserva a incumbente como interrompida e encerra a CLI com código 130.
O teto de tempo é verificado entre iterações. Nenhuma dessas situações equivale a completar
o orçamento ou salvar o estado inteiro do ALNS para retomada.

## Conferir a Toy

Com Python 3.11.9, PYTHONHASHSEED=0, sementes de construção/ALNS 42 e orçamento
completo de 740 iterações:

| Execução | Resfriamento | FO inicial → final | Aulas alteradas |
|---|---|---|---:|
| CLI padrão, comando acima | `razao_declinio=None`, taxa 0,97, piso 0,05 | 40 → 25 | 12 |
| Regressão congelada | `razao_declinio=0.0476`, taxa e piso derivados | 40 → 35 | 11 |

São configurações diferentes no mesmo Python. Não alterar o baseline para fazê-lo
coincidir com a CLI. O controle compara a solução completa, os componentes da FO e
toda a trajetória, usando os parâmetros salvos na referência:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/validar_fluxo_acervo.py
if ($LASTEXITCODE -ne 0) { throw "Falha na regressão Toy." }
```

Esse comando grava em `outputs/testes/ufes/alns/diagnostico/atual/`. Para consultar o teste da CLI:

```powershell
$resultadoTeste = .\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py `
    outputs/testes/ufes/alns/sanidade/atual/resultados/toy_UFES/ultimo.json |
    ConvertFrom-Json
$resultadoTeste.depois.avaliacao | Format-List objetivo, hard_ok
$resultadoTeste.orcamento | Format-List iteracoes_executadas, orcamento_completo
Get-ChildItem outputs/testes/ufes/alns/sanidade/atual/excel | Format-Table Name, Length
```

Conferir `hard_ok=True`, `iteracoes_executadas=740`, `orcamento_completo=True` e a
presença da planilha. A FO esperada vale para os dados, pesos e parâmetros desta revisão.

## Testes e integração com irace

```powershell
.\.venv\Scripts\python.exe scripts/analises/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_consistencia_docs.py
.\.venv\Scripts\python.exe -m pytest -q
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 2 -Parallel 2 -Check
```

O gerador mantém uma ficha corrente em `docs` e arquiva versões anteriores em `docs/historico`.
Essa planilha é um derivado e não autoriza trocar parâmetros. Os testes exigem as dependências
do lock; testes de launcher podem depender do PowerShell 7. Conferir falhas e skips na máquina
real, sem presumir que a contagem de uma execução passada continua válida.
`-Check` realiza avaliações curtas e deve terminar com `Check successful`; não inicia o racing.
Configuração da campanha e retomada: [experimentos](EXPERIMENTOS.md).

O workflow está em `.github/workflows/windows.yml`; sua existência não comprova execução no GitHub.
A validação integral da reorganização registrou 654 testes aprovados, sem falhas ou
skips, além da igualdade da Toy e de quatro controles reais. Esse resultado é histórico;
não substitui a execução da suíte após uma alteração. Evidências e limites:
[migração UFES](MIGRACAO_UFES.md).
