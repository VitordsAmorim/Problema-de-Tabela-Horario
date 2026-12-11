# Executar no Windows

PowerShell na raiz. Python **3.11.9** na `.venv`, com `requirements-lock.txt`.
Para sintonia: R **4.6.1**, irace **4.4.3** e PowerShell 7.
[Protocolos](EXPERIMENTOS.md); [resultados](../outputs/README.md).

## Instalação

Nesta máquina não há launcher `py`; Python vem da Microsoft Store.

```powershell
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 --version
if (-not (Test-Path -LiteralPath '.venv')) {
    & $py311 -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
```

Não substituir uma `.venv` em uso nem copiá-la entre máquinas.
Extensão MILP opcional: [BRKGA e MILP](BRKGA_E_CPLEX.md#cplex-ufes).
Reprodução exige versões e revisão registradas na campanha.

Conferir Python 3.11.9, `pip check` e versões do lock no ambiente que executará o piloto;
a conferência de outro checkout não certifica esse ambiente. O executável da
Microsoft Store pode ser bloqueado dentro do sandbox do agente, produzindo
`Unable to create process` mesmo com o ambiente válido. Nesse caso, executar a
mesma `.venv` fora do sandbox, em PowerShell normal ou pela execução autorizada do
agente. Não recriar o ambiente nem trocar a versão do Python para contornar essa
restrição. Conferir `python.exe --version` e `python.exe -m pip check` usando sempre
o caminho `.venv/Scripts/python.exe` antes dos pilotos.

Na VIXNBK235659, instalar a extensão antes das campanhas:

```powershell
.\.venv\Scripts\python.exe -m pip install -r config/ufes/requirements-cplex-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

HiGHS e GLPK dispensam licença comercial; CPLEX exige licença que comporte o modelo.
Calibração de tempo e campanhas principais usam a VIXNBK235659, sem outras cargas intensivas.
Brisingr atende desenvolvimento, testes e o perfil local autorizado da
[comparação de chaves BRKGA](BRKGA_E_CPLEX.md#comparação-ufes-de-uma-ou-duas-chaves-por-aula).
Não há acesso remoto configurado; não reunir tempos de máquinas diferentes.

## Terminal e R/irace

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".venv/Scripts/python.exe").Path
$env:TT_RSCRIPT = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
& $env:TT_RSCRIPT --version
& $env:TT_RSCRIPT --vanilla scripts/manutencao/preparar_irace.R
```

Se um script `.ps1` for recusado pela política de execução, conferir a política permitida
pela organização. Bloqueio de **programa** por política de grupo é outra restrição:
`Set-ExecutionPolicy` e `-ExecutionPolicy Bypass` não liberam um executável bloqueado.
Em campanha longa, impedir suspensão na tomada e registrar ambiente e concorrência.

## Segundo computador

Na VIX, o repositório está em
`C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario`.
Na Brisingr, está em `C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario`.
O BAT da sequência resolve a raiz pelo próprio arquivo, independente da pasta aberta no terminal.

Para os pilotos ICCSA, seguir a [sincronização e execução em uma chamada](campanha_iccsa/01-preparacao.md#ordem-de-execução-na-vix).
O comando `scripts\experimentos\pilotos_iccsa_vix.bat conferir` valida o ambiente da VIX;
`executar` inicia ou retoma exclusivamente os pilotos UFES e ITC.

### Nova sintonia BRKGA com uma chave na VIX

Depois da promoção à `main`, use o PowerShell da VIX. Primeiro confira se a campanha
anterior já encerrou e se o checkout está limpo. As pastas locais em `outputs/`
guardam as grades de referência e as evidências da VIX. Preserve-as durante a atualização.

```powershell
Set-Location "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario"
git status --short --branch
```

Com os arquivos de trabalho limpos, sincronize com a revisão publicada. Se o Git
indicar divergência, pare e guarde a saída para conferência.

```powershell
git fetch origin
if ($LASTEXITCODE -ne 0) { throw "Falha ao consultar origin." }
git switch main
if ($LASTEXITCODE -ne 0) { throw "Falha ao selecionar main." }
git merge --ff-only origin/main
if ($LASTEXITCODE -ne 0) { throw "A main local exige conferência." }
if ((git rev-parse HEAD) -ne (git rev-parse origin/main)) { throw "A revisão local diverge da publicada." }
git rev-parse HEAD
.\scripts\experimentos\iniciar_irace_brkga_uma_chave.bat conferir
```

Confira o hash informado na entrega. Depois que `conferir` passar, reserve a máquina,
mantenha-a na tomada e execute o BAT. O fluxo usa o treino corrente com três
instâncias de cada campus, prepara explicitamente as referências compatíveis das
seis entradas, calibra a população com uma chave e realiza a sintonia e a seleção.
O preparo inclui 800 construções em ALG_20251 e VIX_20251 (quatro métodos e 100 sementes
por instância), além da conferência das quatro grades preservadas. A estimativa de
cinco dias da sintonia é acrescida desse preparo; não é prazo rígido.
A sintonia usa a partição de treino corrente e exige cache e calibração próprios.

```powershell
.\scripts\experimentos\iniciar_irace_brkga_uma_chave.bat executar
```

Em outro terminal, na mesma raiz, consulte o andamento com
`.\scripts\experimentos\iniciar_irace_brkga_uma_chave.bat status`. Em caso de interrupção,
retome com `executar` na mesma revisão e ambiente. Os arquivos da nova campanha ficam em
`outputs/ufes/brkga/irace/brkga_api_uma_chave_vix_treino_3x3/`.

### Sequência opcional de dois métodos

**Sequência ALNS → BRKGA API, cinco dias estimados por método:** esta alternativa
usa o treino corrente com três instâncias de cada campus e pastas `_treino_3x3`.
Não é etapa obrigatória depois das duas rodadas ALNS concluídas; para o próximo BRKGA,
usar o fluxo de uma chave acima. A retomada da coleta preservada exige a revisão
original registrada no manifesto. Para uma nova sequência, preparar a VIX com
a revisão commitada que contém
[`iniciar_irace_ufes_5dias.bat`](../scripts/experimentos/iniciar_irace_ufes_5dias.bat),
a `.venv` local e R/irace nas versões acima. Não copiar a `.venv` da Brisingr.
Abrir esse BAT por duplo clique inicia a preparação e as duas sintonias automaticamente.
Ele chama diretamente o Python da `.venv` e prepara as variáveis de ambiente, sem exigir
ativação manual nem abrir `powershell.exe`, cuja chamada apresentou bloqueio na VIX.
O mesmo coordenador Python mantém as verificações e proteções da campanha. O BAT não
altera políticas do Windows; se Python, R ou `g++` forem bloqueados, é necessária liberação
do administrador.
O [protocolo](EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix) descreve as etapas,
sementes, limites e as três pastas completas que devem ser coletadas ao final.

Opções no terminal do VS Code da VIX, sem iniciar buscas:

```powershell
& "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario\scripts\experimentos\iniciar_irace_ufes_5dias.bat" conferir
& "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario\scripts\experimentos\iniciar_irace_ufes_5dias.bat" status
```

Sem argumento, ou com `executar`, o BAT inicia/retoma a sequência. O segundo argumento
opcional é o caminho entre aspas do `Rscript.exe`; o padrão é
`%ProgramFiles%\R\R-4.6.1\bin\Rscript.exe`. Chamadas com argumento retornam ao terminal
sem pausa e preservam o código de erro. O wrapper `irace_ufes_5dias.ps1` permanece
opcional para terminais PowerShell autorizados.

O BAT não atualiza Git nem instala pacotes. Confere a revisão, o lock instalado e R/irace;
confere ou compila a API com `g++` **antes** da coleta e congela sua identidade.
O computador deve permanecer na tomada, com a janela aberta e sem outras campanhas.
A suspensão automática é impedida durante a execução, sem mudar o plano de energia;
ao encerrar, essa solicitação é liberada. Isso não bloqueia desligamento, reinicialização
ou suspensão manual/por fechamento da tampa. Fechar a janela encerra também os processos
filhos. Abrir novamente o mesmo BAT retoma na revisão original; nunca atualizar código
ou dependências entre uma interrupção e a retomada.

Para a primeira sintonia UFES de 24 horas, sincronizar os commits na VIX e usar:

```powershell
git status --short
git pull --ff-only origin main
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
.\scripts\experimentos\irace_ufes_vix_24h.ps1 -Etapa Conferir
.\scripts\experimentos\irace_ufes_vix_24h.ps1 -Etapa Executar -MaquinaOciosa
```

Usar Python 3.11.9, R 4.6.1 e irace 4.4.3 conforme a instalação acima; não copiar a
`.venv` da Brisingr. O launcher define as variáveis de ambiente, recusa executar em
outra máquina e conduz a calibração local antes das 360 avaliações e da seleção das
elites. Não exige copiar campanhas ignoradas: as quatro iniciais necessárias estão
versionadas. Retomar pelo mesmo comando, sem atualizar a revisão durante o estudo.
O [protocolo da VIX](EXPERIMENTOS.md#primeira-versão-de-24-horas-na-vix) descreve
sementes, orçamento, limites e arquivos de saída.

```powershell
git status --short
git pull --ff-only
.\scripts\manutencao\preparar_segundo_computador.ps1 -SomenteVerificar
```

Conferir alterações locais antes do pull. `-SomenteVerificar` não instala nem constrói;
sem essa opção, instala e testa, podendo construir iniciais ausentes. Obter primeiro
as iniciais existentes. Caminhos personalizados: `-PythonExe`, `-RscriptExe`.

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/verificar_iniciais_preparacao.py True
# Para importar os bytes de um conjunto existente:
.\.venv\Scripts\python.exe scripts/manutencao/verificar_iniciais_preparacao.py False --origem-iniciais "D:/AcervoMestrado/iniciais/construtivos"
```

`False` sem origem pode construir ausentes. Nunca usar para contornar incompatibilidade.
Conjunto histórico preservado:
`outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/`.
Ele não corresponde às entradas reais UFES atuais. Novas campanhas precisam de
construção explícita e medida na máquina de execução, conforme o protocolo do estudo.


As iniciais de produção antigas das quatro instâncias de treino pertencem às versões
históricas das entradas. O leitor resolve seus hashes exatos nas pastas versionadas
`data/instances_historicas/ufes/v20261111_alegre_labs/` (ALG) e
`data/instances_historicas/ufes/v20261111_lab2_20/` (VIX). Isso permite ler os registros
originais; não torna essas iniciais compatíveis com as entradas atuais. Novos pilotos
exigem referências próprias para os hashes declarados em seus protocolos.
Campanhas ignoradas pelo Git e objetos compartilhados são transferidos à parte.
Campanhas novas executam no checkout limpo do commit registrado, sem copiar código.
Para retomar revisão antiga, preparar seu checkout antes e apontar
`TIMETABLE_CHECKOUT_REVISAO` para ele. Nunca trocar a revisão durante a execução.

## Executar a CLI

```powershell
.\.venv\Scripts\python.exe -m timetable.cli --help
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa construir --seed 42
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt `
    --etapa alns --seed 42 --seed-construcao 42 --tempo-max-s 180 `
    --solucao-inicial outputs/ufes/solucoes_construtivas/testes/atual/iniciais/toy_UFES/melhor.json
```

Conferir `$LASTEXITCODE` entre etapas. ALNS exige inicial salva e compatível.
`--excel` exporta sob demanda; `--preservar NOME` exige revisão limpa commitada.
Para preservar a Toy corrente, construir primeiro com `--preservar iniciais_toy_01`
e apontar ao `construtivos/toy_UFES/melhor.json` daquela campanha. Os nomes devem ser novos.
Sem instância, a CLI usa o TOML. `--problema itc`, `--metodo brkga|milp` selecionam
os outros fluxos. `--metodo cplex` equivale a MILP com CPLEX.

O perfil padrão encerra somente por tempo, após 180 s de busca por instância.
Não há limite de iterações nem parada por falta de melhoria. `--iters` ajusta apenas
o horizonte de resfriamento nesse modo; atingir esse horizonte ou Tmin não encerra a busca.
As entradas térmicas ativas são temperatura inicial e mínima absolutas, com referências
exploratórias 50 e 0,05. A taxa geométrica é calculada a partir desses extremos e de
`iters`, e aplicada após cada iteração. Os cinco campos térmicos legados são aceitos
somente para compatibilidade de configurações explícitas, conforme o
[guia do algoritmo](MODELO_E_ALGORITMO.md#dinâmica-da-busca); não entram no cenário dos 11.
O limite temporal é cooperativo, com possível ultrapassagem por operações em andamento.
Controles explícitos podem usar `--criterio-parada iteracoes --iters 740`;
esse modo não é o padrão da CLI. A sintonia conserva seu protocolo próprio.
Ctrl+C preserva a incumbente como interrompida e retorna 130, não orçamento completo.
[ITC](ITC2007.md); [BRKGA/MILP](BRKGA_E_CPLEX.md); [matrizes](EXPERIMENTOS.md).

## Transferir a campanha ALNS da VIX

Após o terminal do fluxo `irace_ufes_vix_24h.ps1` encerrar, e antes de atualizar o código,
compactar a pasta completa. Ela inclui preparação, remedição das iniciais, coleções SQLite,
logs, Rdata, sintonia e seleção. Não exportar apenas os resumos ou ponteiros de registros.
Executar na raiz do repositório que recebeu a campanha:

```powershell
$pastaAlns = "outputs/ufes/alns/irace/alns_ufes_11_vix_24h"
if (!(Test-Path -LiteralPath $pastaAlns -PathType Container)) {
    throw "Pasta da campanha não encontrada; confira o checkout usado na execução."
}
$zipAlns = Join-Path (Get-Location) ("alns_vix_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".zip")
.\.venv\Scripts\python.exe -m zipfile -c $zipAlns $pastaAlns
if ($LASTEXITCODE -ne 0) { throw "Falha ao criar o ZIP; não atualizar ainda." }
.\.venv\Scripts\python.exe -m zipfile -t $zipAlns
Get-Item -LiteralPath $zipAlns | Select-Object FullName, @{Name="MB";Expression={[math]::Round($_.Length / 1MB, 2)}}
Get-FileHash -LiteralPath $zipAlns -Algorithm SHA256
Test-Path -LiteralPath "$pastaAlns/concluido.json"
```

O ZIP contém a pasta `alns_ufes_11_vix_24h` inteira, sem `.venv` ou binários. A checagem
do ZIP verifica sua integridade; `concluido.json` indica que o fluxo chegou ao fim, não
substitui a auditoria científica dos registros. Se retornar `False`, preservar o pacote
mesmo assim e examinar o log antes de considerar a campanha concluída.
O tamanho depende dos registros: usar e-mail se couber no limite do provedor, ou pendrive.
Comparar o SHA-256 na máquina de destino e conservar os originais na VIX até validar a
importação. Git não transporta esses resultados. Não executar a campanha durante a cópia.

Depois de preservar o ZIP, atualizar o repositório somente com a campanha encerrada.
Para o próximo BRKGA, usar os comandos do
[perfil exploratório de seis horas](BRKGA_E_CPLEX.md#sintonia-da-api-24-horas-e-uma-semana)
com `-Maquina VIX`; sua calibração será medida nessa máquina.

## Conferir a Toy

Controles explícitos da parametrização térmica legada, a 740 iterações,
Python 3.11.9, PYTHONHASHSEED=0 e sementes 42:

| Configuração | FO inicial → final | Aulas alteradas |
|---|---|---:|
| Compatibilidade: modo auto, fração de piora 0,05, taxa 0,97 e piso 0,05 | 40 → 25 | 12 |
| Controle, `razao_declinio=0.0476` | 40 → 35 | 11 |

São configurações explícitas distintas da temperatura absoluta padrão. Seus resultados
não são referências de FO para o novo cenário. O controle congelado confere grade,
componentes, trajetória e RNG:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/validar_fluxo_acervo.py
```

## Testes

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q -m rapido
# Trocar rapido por integracao ou regressao para os outros grupos.
# Suíte completa:
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q --junitxml "{saida}/junit.xml"
.\.venv\Scripts\python.exe scripts/analises/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_consistencia_docs.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_workflow.py
```

Executar em sequência: comandos usam o mesmo slot. A ficha gerada tem nome estável
`docs/parametros_espaco_busca_alns_proposto_atual.xlsx`; versões derivadas anteriores
na mesma pasta são removidas. Não há arquivamento automático de fichas.
O verificador confere números, domínios e links. Cada teste tem um grupo exclusivo;
[organização](../tests/README.md). ITC exige `g++`; MILP exige extensão; auditoria irace
exige R/irace. Skip não valida integração. A CI roda os três grupos em Python 3.11.9.
A integração instala R 4.6.1, Rtools45 e irace 4.4.3 a partir do fonte preservado no
[CRAN Archive](https://cran.r-project.org/src/contrib/Archive/irace/).
As versões são conferidas antes dos testes; falha na instalação interrompe o job.
O teste da CLI Toy usa `--criterio-parada iteracoes --iters 740`; o controle científico
congelado continua nos testes de regressão, com sua própria configuração térmica.

## Qualidade do código

```powershell
.\.venv\Scripts\python.exe -m ruff check timetable scripts tests tuning/irace
.\.venv\Scripts\python.exe -m ruff format --check --force-exclude `
    timetable/cli.py timetable/problems/ufes/contexto.py `
    timetable/experiments/execucao_ufes.py timetable/experiments/referencia_ufes `
    timetable/experiments/contratos.py tests/test_qualidade.py
.\.venv\Scripts\python.exe -m mypy --follow-imports=skip `
    timetable/experiments/contratos.py timetable/experiments/persistencia.py `
    timetable/experiments/colecao.py timetable/experiments/runner.py `
    timetable/experiments/config_io.py timetable/experiments/brkga.py `
    timetable/experiments/cplex.py timetable/experiments/itc.py timetable/utils/config_snapshot.py
.\.venv\Scripts\python.exe -m mypy --follow-imports=silent --disallow-untyped-defs `
    --disallow-any-unimported timetable/problems/ufes/contexto.py
.\.venv\Scripts\python.exe -m mypy --follow-imports=silent timetable/solver/base.py `
    timetable/solver/alns timetable/solver/brkga timetable/solver/cplex
```

Tipagem e formatação cobrem esses escopos, não o projeto inteiro. O contexto UFES
resolve as anotações dos módulos importados; o diagnóstico desses módulos é silenciado,
sem tratá-los como `Any` por ignorar os imports. A formatação usa o Ruff já fixado no lock;
o escopo cresce conforme os módulos são mantidos. Black e isort não são etapas da CI.
Exceções de lint dos 18 arquivos protegidos e exclusões do formatador são enumeradas em
`pyproject.toml`. Não aplicar correções automáticas nos arquivos da assinatura: qualquer
byte muda o hash do modelo e invalida as iniciais de produção. As exclusões específicas
do formatador preservam as checagens de lint.
