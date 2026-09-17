# Tabela-horário universitária — UFES

Projeto de dissertação de mestrado sobre geração de horários universitários com
**ALNS e seleção reativa**. O algoritmo parte de uma solução construída e salva,
preserva a melhor solução factível e registra os resultados para análise.
O **irace** realiza a sintonia de dez parâmetros do ALNS.

Este guia prepara um computador Windows para executar o projeto. Os procedimentos
da campanha estão no [guia de experimentos](docs/EXPERIMENTOS.md).

## Organização do repositório

O modelo UFES está em `timetable/problems/ufes/`: leitura, expansão de aulas,
domínios, restrições, avaliação, solução e referência institucional. Os construtivos
estão em `timetable/solver/construtivos/ufes/`, e o ALNS em
`timetable/solver/alns/ufes/`. `alns/selecao/` contém a seleção dos operadores.

Configurações UFES ficam em `config/ufes/`, instâncias em `data/instances/ufes/`
e fontes institucionais em `data/pacotes_instancias/ufes/`. Os
[scripts](scripts/README.md) são organizados por finalidade; os testes estão
divididos entre UFES, solvers e experimentos. `core/` contém apenas caminhos e o
envelope de resultado compartilhado.

As áreas BRKGA, CPLEX e ITC-2007/CB-CTT estão reservadas para implementação posterior.
A CLI continua executando os construtivos e o ALNS-UFES. Consulte o
[registro da migração e validação](docs/MIGRACAO_UFES.md).

## Requisitos

Instalar os programas abaixo antes de abrir o terminal:

| Programa | Versão |
|---|---|
| [Git para Windows](https://git-scm.com/downloads/win) | Git |
| [Python — instalador Windows de 64 bits](https://www.python.org/downloads/release/python-3119/) | **3.11.9** |
| [R para Windows](https://stat.ethz.ch/CRAN/bin/windows/base/old/4.6.1/) | **4.6.1** |
| [PowerShell para Windows](https://learn.microsoft.com/en-us/powershell/scripting/install/installing-powershell-on-windows) | **7** |

A biblioteca R **irace 4.4.3** será instalada abaixo. Manter essas versões para
compatibilidade experimental. VS Code e RStudio são opcionais.

## 1. Obter o projeto

Abrir o PowerShell 7 e executar os comandos em ordem. Se já recebeu o repositório,
apenas entrar na pasta dele. Não copiar a `.venv` de outro computador.

```powershell
Set-Location "$env:USERPROFILE\Documents"
git clone https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git
Set-Location Problema-de-Tabela-Horario
git rev-parse HEAD
```

## 2. Criar o ambiente Python

O caminho abaixo corresponde à instalação padrão por usuário. Ajustá-lo se necessário;
para a Microsoft Store, consultar o [guia Windows](docs/EXECUCAO_WINDOWS.md).
Conferir que o primeiro comando informa **Python 3.11.9** antes de criar a `.venv`.
Se ela já existe com essa versão, pular apenas sua criação.

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" --version
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
```

Usar **`requirements-lock.txt`**, que fixa as versões das dependências.
A ativação da `.venv` é opcional: os comandos usam seu interpretador diretamente.
Se algum comando falhar, corrigir o erro antes de continuar.

## 3. Configurar o terminal e instalar o irace

Na raiz do projeto, executar o bloco abaixo **em cada terminal novo**.
Ajustar o caminho do R se ele foi instalado em outro local.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -Force
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".\.venv\Scripts\python.exe").Path
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
& $env:TT_RSCRIPT --version
```

Instalar a biblioteca R uma vez:

```powershell
Remove-Item Env:TT_PREPARAR_VERIFICAR -ErrorAction SilentlyContinue
& $env:TT_RSCRIPT --vanilla scripts/manutencao/preparar_irace.R
```

O preparador instala o binário do irace **4.4.3** e suas dependências, ou confere a
instalação existente. Se a versão exigida não estiver disponível, solicitar o pacote
compatível a Vitor; não substituir por outra versão.

## 4. Verificar a instalação

```powershell
.\scripts\manutencao\preparar_segundo_computador.ps1 -SomenteVerificar -RscriptExe $env:TT_RSCRIPT
```

A verificação confere versões, dependências, hashes e factibilidade das iniciais,
sem reconstruí-las. Elas já vêm pelo Git em
`outputs/campanhas/iniciais_producao_20260909/construtivos/`.
Se houver falha, resolver antes de iniciar uma campanha.

## 5. Executar a campanha completa do irace

Primeiro, desativar os temporizadores de suspensão, hibernação e desligamento da tela
**enquanto o computador estiver na tomada**, no plano de energia atual:

```powershell
powercfg /change standby-timeout-ac 0
if ($LASTEXITCODE -ne 0) { throw "Falha ao desativar a suspensao automatica." }
powercfg /change hibernate-timeout-ac 0
if ($LASTEXITCODE -ne 0) { throw "Falha ao desativar a hibernacao automatica." }
powercfg /change monitor-timeout-ac 0
if ($LASTEXITCODE -ne 0) { throw "Falha ao manter a tela ligada." }
```

O valor `0` significa nunca. As alterações permanecem após fechar o terminal;
ao terminar a campanha, restaurar os tempos desejados nas configurações de energia
do Windows. Se houver acesso negado, executar somente esse bloco em um PowerShell
como administrador. Manter o computador na tomada e com a tampa aberta: os comandos
não impedem suspensão manual, fechamento da tampa ou reinícios do Windows.

Após a verificação do tópico 4, executar o bloco inteiro no mesmo terminal, na raiz
do projeto. O bloco inicia **uma campanha nova com as dez corridas**, sem depender de
campanhas ou pilotos anteriores. O nome é gerado automaticamente pela data e hora.

```powershell
$ErrorActionPreference = "Stop"
$nomeCampanha = "irace_oficial_2400_$(Get-Date -Format yyyyMMdd_HHmmss)"
if (Test-Path "outputs/campanhas/$nomeCampanha") {
    throw "Destino ja existente. Aguarde um segundo e inicie novamente."
}
Write-Host "Campanha: $nomeCampanha"

foreach ($rodada in 1..10) {
    .\tuning\irace\bin\run_irace.ps1 `
        -Cenario alns_reativo_740 -Campanha $nomeCampanha `
        -Rodadas 10 -Rodada $rodada -Seed (2000 + $rodada) `
        -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 2400
    if ($LASTEXITCODE -ne 0) { throw "Falha na rodada $rodada. Preserve os logs." }

    $pastaRodada = "outputs/campanhas/$nomeCampanha/rodada_{0:D2}" -f $rodada
    $resultado = Get-Content "$pastaRodada/resultado_irace.json" -Raw | ConvertFrom-Json
    if ($null -eq $resultado.avisos_orcamento -or $resultado.avisos_orcamento -ne 0) {
        throw "Rodada $rodada com avisos ou resumo incompleto. Consulte Vitor."
    }
    Write-Host "Rodada $rodada de 10 concluida sem avisos de orcamento."
}
```

A primeira chamada prepara e congela a campanha. As corridas são **sequenciais**,
com sementes 2001 a 2010, e cada uma executa quatro avaliações em paralelo.
`-Rodadas 10` declara o total planejado; o `foreach` inicia cada corrida.
Os resultados ficam em `outputs/campanhas/<nome>/rodada_01/` até `rodada_10/`.
Reservar vários dias de processamento. Se houver erro ou interrupção, preservar os
arquivos e consultar Vitor antes de retomar; não executar novamente o bloco completo.

## Experimentos e resultados

A campanha completa prevê **dez corridas independentes**, sementes 2001 a 2010,
até **2.400 avaliações por corrida**, **740 iterações por avaliação**, teto de
2.400 segundos e quatro avaliações em paralelo. O cenário é `alns_reativo_740`:
treino em ALG_20232/VIX_20232 e teste reservado em ALG_20241/VIX_20241.

Usar a versão do projeto recebida, mantendo o mesmo código nas dez corridas.
Manter o computador na tomada,
sem suspensão, hibernação ou reinício durante as corridas. Não atualizar código nem
dependências nesse período. Avaliações interrompidas antes das 740 iterações exigem
investigação; o executor atual registra esses cortes como avisos. Conferir os resultados
de cada corrida antes de iniciar a próxima.

Os resultados ficam em `outputs/campanhas/<nome>/`. Testes descartáveis usam
`outputs/testes/`; campanhas preservam fontes, iniciais e manifestos.
O Git transfere as iniciais de produção, mas não os experimentos completos.
Para compartilhar resultados, enviar o pacote ZIP verificado e seu SHA-256.

| Assunto | Documentação |
|---|---|
| Executar pilotos e campanhas do irace | [Experimentos](docs/EXPERIMENTOS.md) |
| Parâmetros e intervalos de busca | [Espaço de busca](docs/espaco_de_busca.md) |
| Configuração e problemas no Windows | [Execução no Windows](docs/EXECUCAO_WINDOWS.md) |
| Preservar, verificar e transferir resultados | [Acervo](docs/ACERVO_RESULTADOS.md) |
| Restrições, pesos e algoritmo | [Modelo](docs/MODELO_E_ALGORITMO.md) |
| Demais documentos | [Índice](docs/README.md) |
