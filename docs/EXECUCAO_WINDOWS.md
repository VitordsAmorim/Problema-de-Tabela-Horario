# Executar e reproduzir no Windows

Revisado em 16/09/2026. Usar CPython **3.11.9**, `.venv` na raiz e
`requirements-lock.txt`. Para sintonia, o preparador exige R **4.6.1** e irace **4.4.3**.
As versões efetivamente usadas ficam registradas na campanha. O pacote aceitar Python >=3.11
não autoriza misturar versões na mesma análise experimental.

## Instalação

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
outputs/campanhas/iniciais_producao_20260909/construtivos/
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
# Teste ALNS; usa a inicial de teste se disponível e compatível:
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa alns --seed 42 --iters 30 --excel
```

Sem instância explícita, a CLI usa as cinco do TOML. O ALNS exige inicial salva; nunca a
reconstrói implicitamente. No modo descartável, procura a inicial de teste antes da padrão.
`--solucao-inicial` ou `--dir-construtivos` explicita a origem. Uma inicial incompatível causa
erro, sem fallback silencioso. A construção padrão grava em `outputs/testes/construtivo/atual`.

Para preservar uma avaliação e fixar a inicial científica:

```powershell
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa alns `
    --seed 99 --iters 740 --preservar avaliacao_toy_01 `
    --solucao-inicial outputs/campanhas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json
```

O nome deve ser novo. `--seed` controla o ALNS; `--seed-construcao` informa a semente esperada
da inicial, sem construí-la. `--preservar` conserva o registro e a inicial; campanhas científicas
usam também os executores que congelam os fontes. O TOML padrão tem 740 iterações e teto
de 1500 s; o protocolo de sintonia tem teto de 2400 s. Não confundir as configurações.

Ctrl+C preserva a incumbente como interrompida e encerra a CLI com código 130.
O teto de tempo é verificado entre iterações. Nenhuma dessas situações equivale a completar
o orçamento ou salvar o estado inteiro do ALNS para retomada.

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
A última validação integral registrada antes desta consolidação, em 11/09, teve 611 testes
aprovados. A Toy de regressão, com parâmetros controlados, fez FO 40 → 35 e reproduziu a
trajetória da referência. A CLI com outros parâmetros pode produzir outra FO; não usar só
o número final como teste de identidade. Evidências e limites: [acervo](ACERVO_RESULTADOS.md).
