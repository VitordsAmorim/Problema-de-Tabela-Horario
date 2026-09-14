# Tabela-horário universitária — UFES

Projeto de dissertação sobre geração de tabelas-horário com ALNS e seleção reativa.
A construção é uma etapa independente: o ALNS carrega uma inicial salva compatível,
preserva a melhor solução completa factível e registra resultados e procedência.

O **irace** escolhe valores para dez parâmetros do ALNS, avaliando configurações no
conjunto de treino. Este README orienta um colaborador a instalar o ambiente no Windows
e executar **dez corridas independentes completas**, preservando os resultados para análise.
Não é necessário instalar VS Code, RStudio, LaTeX ou Streamlit para executar a campanha.

## Protocolo da campanha completa

| Item | Valor |
|---|---|
| Cenário | `alns_reativo_740` |
| Corridas independentes do irace | 10 |
| Sementes do irace | 2001 a 2010, uma por corrida |
| Orçamento máximo por corrida | 2.400 avaliações do ALNS |
| Horizonte por avaliação | 740 iterações do ALNS |
| Teto de segurança por avaliação | 2.400 segundos (40 minutos) |
| Paralelismo dentro de cada corrida | 4 avaliações simultâneas |
| Instâncias de treino | `ALG_20232` e `VIX_20232` |
| Instâncias reservadas para teste final | `ALG_20241` e `VIX_20241` |
| Semente das construções já salvas | 42 |
| Pesos | `config/pesos_soft.toml`; variante `periodos_vagos` |

São até **24.000 avaliações** no conjunto das dez corridas. O irace pode terminar uma
corrida um pouco abaixo de 2.400 quando o saldo não permite outra etapa de racing.
Os 2.400 segundos são um teto por avaliação, não a duração da corrida inteira.
As sementes ALNS são administradas pelo irace; não confundir com as dez sementes acima.

Reservar vários dias de processamento. A estimativa preliminar na máquina de origem era
cerca de 18 horas por corrida, mas o custo varia com hardware e configurações exploradas.
A tentativa de 13–14/09/2026 sofreu suspensão do Windows e não serve como referência de
tempo sem ressalvas. Este guia inicia um **novo conjunto de dez corridas**, sem reutilizar
as tentativas afetadas. Confirmar com Vitor o nome da campanha e o commit antes de começar.
Não alterar parâmetros, pesos, sementes ou orçamento entre corridas.

## 1. Instalar os programas

Usar Windows 64 bits e **PowerShell 7**. Instalar:

| Programa | Versão / origem |
|---|---|
| Git | [Git para Windows](https://git-scm.com/downloads/win) |
| Python | **3.11.9**, opção Windows installer (64-bit) na [página oficial](https://www.python.org/downloads/release/python-3119/) |
| R | **4.6.1**, instalador Windows no [espelho CRAN](https://stat.ethz.ch/CRAN/bin/windows/base/old/4.6.1/) |
| PowerShell | [PowerShell 7 para Windows](https://learn.microsoft.com/en-us/powershell/scripting/install/installing-powershell-on-windows) |
| Biblioteca R `irace` | **4.4.3**, instalada no passo 4 abaixo |

As versões de Python, R e irace devem ser exatamente essas, mesmo que existam versões
mais novas. Usar o instalador completo de Python, não o pacote embutível. Os comandos
abaixo usam caminhos explícitos e não dependem de `py`, `python` ou `Rscript` no PATH.
Rtools não é necessário quando se instala o binário Windows do irace pelo preparador.

## 2. Obter o projeto

Em uma janela nova de **PowerShell 7**, clonar em uma pasta local. Se o repositório for
privado, Vitor precisa conceder acesso. Não trabalhar diretamente em uma pasta de rede
ou sincronizada enquanto a campanha executa.

```powershell
$ErrorActionPreference = "Stop"
$pastaTrabalho = Join-Path $env:USERPROFILE "Documents\ExperimentosUFES"
New-Item -ItemType Directory -Path $pastaTrabalho -Force | Out-Null
Set-Location $pastaTrabalho
git clone https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git
if ($LASTEXITCODE -ne 0) { throw "Falha ao clonar o projeto." }
Set-Location Problema-de-Tabela-Horario
git rev-parse HEAD
```

Se já recebeu o projeto completo, apenas entre na raiz dele; não clone por cima de outra
cópia. Envie a identificação do commit a Vitor. Não copiar a `.venv` de outro computador.
Não executar `git pull`, atualizar dependências ou editar código experimental durante as
dez corridas. Artigo e dissertação podem ser editados em outra cópia do projeto.

## 3. Criar a .venv e instalar os requirements

Execute os blocos em ordem, na mesma janela. O caminho abaixo é o usual para o instalador
Python por usuário; ajuste `$pythonBase` se escolheu outro destino. Instalações da Microsoft
Store usam outro caminho, descrito no [guia Windows](docs/EXECUCAO_WINDOWS.md).

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -Force
$pythonBase = Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"
if (-not (Test-Path $pythonBase)) { throw "Ajuste pythonBase para o Python 3.11.9 instalado." }
& $pythonBase -c "import sys; assert sys.version_info[:3] == (3,11,9), sys.version"
if ($LASTEXITCODE -ne 0) { throw "Python diferente de 3.11.9." }

if (-not (Test-Path ".venv")) {
    & $pythonBase -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Falha ao criar a .venv." }
}
.\.venv\Scripts\python.exe -c "import sys; assert sys.version_info[:3] == (3,11,9), sys.version"
if ($LASTEXITCODE -ne 0) { throw "A .venv existente usa outra versao; nao a sobrescreva." }
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw "Falha na instalacao do lock." }
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
if ($LASTEXITCODE -ne 0) { throw "Falha na instalacao do projeto." }
.\.venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw "Dependencias inconsistentes." }
```

Instalar por **`requirements-lock.txt`**, que fixa versões, e não por `requirements.txt`.
O modo editável (`-e .`) instala o próprio pacote `timetable`. A ativação com
`.\.venv\Scripts\Activate.ps1` é opcional: os comandos já apontam para o Python correto.

## 4. Configurar o terminal e instalar o irace

Repetir este primeiro bloco em cada terminal novo, após entrar na raiz do projeto.
Ajustar apenas o caminho do R se a instalação não estiver no local padrão.

```powershell
$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -Force
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".\.venv\Scripts\python.exe").Path
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
if (-not (Test-Path $env:TT_RSCRIPT)) { throw "Ajuste TT_RSCRIPT para o R 4.6.1 instalado." }
& $env:TT_RSCRIPT --vanilla -e "stopifnot(as.character(getRversion()) == '4.6.1')"
if ($LASTEXITCODE -ne 0) { throw "R diferente de 4.6.1." }
```

Instalar e conferir a biblioteca R:

```powershell
Remove-Item Env:TT_PREPARAR_VERIFICAR -ErrorAction SilentlyContinue
& $env:TT_RSCRIPT --vanilla scripts/preparar_irace.R
if ($LASTEXITCODE -ne 0) { throw "Nao foi possivel preparar irace 4.4.3." }
& $env:TT_RSCRIPT --vanilla -e "library(irace); print(packageVersion('irace')); print(getRversion())"
if ($LASTEXITCODE -ne 0) { throw "Falha ao carregar irace." }
```

O preparador usa o CRAN, instala o binário 4.4.3 e suas dependências se o irace estiver
ausente, e recusa outra versão já instalada. Se o binário exato deixar de estar disponível,
solicitar a Vitor o pacote de instalação compatível; não substituir pela versão mais nova
nem ignorar o erro. Referência: [instalação do irace](https://mlopez-ibanez.github.io/irace/).

## 5. Conferir iniciais e testar a integração

As cinco iniciais científicas e seu manifesto vêm pelo Git em
`outputs/campanhas/iniciais_producao_20260909/construtivos/`.
Não é preciso reconstruí-las nem repetir os pilotos já feitos por Vitor para iniciar uma
campanha nova. As cópias dos construtivos em outros experimentos são ignoradas pelo Git;
para transferir um experimento existente, levar seu pacote completo e conferir os hashes.
Clones antigos podem ter recebido pastas parciais contendo somente construtivos.

```powershell
.\scripts\preparar_segundo_computador.ps1 -SomenteVerificar -RscriptExe $env:TT_RSCRIPT
if ($LASTEXITCODE -ne 0) { throw "Falha na verificacao do ambiente ou das iniciais." }
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 2 -Parallel 2 -Check
if ($LASTEXITCODE -ne 0) { throw "Falha na integracao com irace." }
```

`-SomenteVerificar` confere versões, dependências, hashes e factibilidade; não reconstrói.
As FOs iniciais esperadas são ALG_20232=1685, ALG_20241=400, VIX_20232=565,
VIX_20241=285 e Toy=40. O `-Check` deve informar sucesso e não é uma corrida oficial.
Se faltar uma inicial ou houver divergência de hash, parar e solicitar a cópia correta;
não editar manifestos nem usar reconstrução automática para contornar o problema.

## 6. Preparar uma campanha nova

O exemplo usa `irace_oficial_2400_colega_01`. Combine esse nome com Vitor e use um
destino ainda inexistente, inclusive sem pastas parciais vindas do Git. Não use o nome
da tentativa anterior `irace_oficial_2400` para este novo conjunto.

```powershell
$nomeCampanha = "irace_oficial_2400_colega_01"
$opcoes = @{
    Cenario        = "alns_reativo_740"
    Campanha       = $nomeCampanha
    Rodadas        = 10
    Iters          = 740
    TempoMaxS      = 2400
    Parallel       = 4
    MaxExperiments = 2400
}
if (Test-Path "outputs/campanhas/$nomeCampanha") {
    throw "Destino existente: conferir se e campanha preparada, parcial ou concluida."
}
.\tuning\irace\bin\run_irace.ps1 @opcoes -Preparar
if ($LASTEXITCODE -ne 0) { throw "Falha na preparacao da campanha." }
```

Essa etapa congela código, entradas, pesos e iniciais, mas não inicia o racing.
`fontes/` é a cópia executada; `fontes.zip` é sua versão compactada; `construtivos/`
guarda as iniciais compartilhadas pelas dez corridas. Não editar nem apagar essas cópias.

## 7. Executar as dez corridas

Manter o computador **na tomada, ventilado e com a tampa aberta**, sem suspensão manual,
hibernação, reinício ou atualizações do sistema durante uma corrida. Em 14/09, a suspensão
do Windows fez seis avaliações da tentativa anterior terminarem antes das 740 iterações.
O teto mede tempo decorrido e inclui suspensão; aumentar o teto não corrige essa causa.

O bloco abaixo solicita que Windows mantenha o sistema e a tela ativos por inatividade
somente enquanto este bloco executa, sem alterar permanentemente o plano de energia.
A solicitação **não impede suspensão manual, fechamento da tampa ou falta de energia**.
Veja [SetThreadExecutionState](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate).

O executor atual registra cortes de orçamento como avisos, sem falhar imediatamente.
Por isso, este bloco também confere cada resultado e **não inicia a próxima rodada se
houver avisos**. Isso é uma verificação entre corridas; não torna válida uma corrida cortada.

```powershell
# Executar inteiro na mesma janela dos passos anteriores.
if (-not ("EnergiaIrace" -as [type])) {
    Add-Type @'
using System.Runtime.InteropServices;
public static class EnergiaIrace {
    [DllImport("kernel32.dll")]
    public static extern uint SetThreadExecutionState(uint flags);
}
'@
}
# ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
$estadoEnergiaAnterior = [EnergiaIrace]::SetThreadExecutionState([uint32]2147483651)
if ($estadoEnergiaAnterior -eq 0) { throw "Nao foi possivel solicitar protecao contra suspensao." }
try {
    foreach ($rodada in 1..10) {
        $seedIrace = 2000 + $rodada
        Write-Host "Iniciando rodada $rodada de 10; seed $seedIrace"
        .\tuning\irace\bin\run_irace.ps1 @opcoes -Rodada $rodada -Seed $seedIrace
        if ($LASTEXITCODE -ne 0) { throw "Falha na rodada $rodada. Envie os logs a Vitor." }

        $pastaRodada = "outputs/campanhas/$nomeCampanha/rodada_{0:D2}" -f $rodada
        $estado = Get-Content "$pastaRodada/execucao.json" -Raw | ConvertFrom-Json
        $resultado = Get-Content "$pastaRodada/resultado_irace.json" -Raw | ConvertFrom-Json
        if ($estado.estado -ne "concluida" -or [int]$resultado.seed -ne $seedIrace) {
            throw "Estado ou semente inesperados na rodada $rodada."
        }
        if ($null -eq $resultado.avisos_orcamento -or [int]$resultado.avisos_orcamento -ne 0) {
            throw "Rodada $rodada com avisos de orcamento: nao continuar nem apagar os dados."
        }
        $hashRdata = (Get-FileHash "$pastaRodada/irace.Rdata" -Algorithm SHA256).Hash
        if ($hashRdata -ne $resultado.rdata_sha256) { throw "Rdata divergente na rodada $rodada." }
        Write-Host "Rodada $rodada concluida: $($resultado.avaliacoes) avaliacoes, sem cortes."
    }
}
finally {
    [void][EnergiaIrace]::SetThreadExecutionState($estadoEnergiaAnterior)
}
```

As corridas são sequenciais; cada uma usa quatro avaliações em paralelo. Não abrir outro
loop simultâneo. Para executar só a primeira, trocar `1..10` por `1..1` no bloco inteiro.
Depois, usar `2..10`, mantendo opções e proteção de energia. Em outro terminal, entrar na
raiz, repetir a configuração do passo 4 e as atribuições de `$nomeCampanha`/`$opcoes` do
passo 6, sem repetir a criação da campanha. Não reinstalar dependências.

Em caso de erro ou interrupção, não executar novamente `1..10` sobre resultados existentes.
Guardar os logs e consultar Vitor antes de retomar. Ctrl+C pode deixar um marcador
`em_execucao` desatualizado se o encerramento for abrupto; nunca removê-lo enquanto ainda
houver processos ativos. Retomada é diferente de iniciar outra corrida independente.

## 8. Conferir os resultados e devolvê-los a Vitor

Os resultados ficam em `outputs/campanhas/<nome>/rodada_01/` até `rodada_10/`.
Cada rodada preserva `irace.Rdata`, log, semente, ambiente e resumo da execução.
Não são gerados JSONs de solução ou planilhas para cada avaliação interna do racing.
As elites serão reavaliadas depois, com registros detalhados; não alterar o teste reservado.

Depois de concluir as dez corridas e conferir ausência de avisos, fechar e verificar o pacote:

```powershell
.\.venv\Scripts\python.exe scripts/fechar_campanha.py "outputs/campanhas/$nomeCampanha" `
    --rscript $env:TT_RSCRIPT
if ($LASTEXITCODE -ne 0) { throw "Falha no fechamento. Preserve a pasta original." }
$pacote = "outputs/arquivo/$nomeCampanha.zip"
.\.venv\Scripts\python.exe scripts/fechar_campanha.py $pacote --conferir
if ($LASTEXITCODE -ne 0) { throw "Falha na verificacao do ZIP." }
Get-FileHash $pacote -Algorithm SHA256
```

Enviar **o ZIP e seu SHA-256**, junto com identificação do computador e eventuais incidentes.
Vitor deve conferir o hash após a transferência. Guardar os originais até ele confirmar o
recebimento. `git push` não transfere o pacote completo: resultados brutos e ZIPs são ignorados.
Não enviar só `melhor.json`, `resumo.json` ou a pasta `construtivos/`.

Para análise preliminar de uma corrida concluída, sem esperar as dez, extrair suas elites:

```powershell
$pastaRodada = "outputs/campanhas/$nomeCampanha/rodada_01"
& $env:TT_RSCRIPT --vanilla tuning/irace/bin/extrair_melhor.R `
    "$pastaRodada/irace.Rdata" "$pastaRodada/analise"
if ($LASTEXITCODE -ne 0) { throw "Falha na extracao das elites." }
Get-Content "$pastaRodada/analise/resumo.txt"
```

O aviso de ausência de resultados de teste é esperado: o teste automático está desativado.
O campo `timeUsed` do Rdata pode ser zero com orçamento em avaliações; consultar início/fim
em `execucao.json` para tempo de parede. Não apresentar uma única corrida como resultado
consolidado das dez. O fechamento completo só deve ocorrer depois de terminar as análises
que escrevem dentro da pasta, pois o pacote registra um inventário imutável.

## Problemas frequentes

| Mensagem ou situação | O que fazer |
|---|---|
| `plano.json` ausente em um piloto | O Git não trouxe o experimento completo. Não precisa desse piloto para a campanha nova deste guia. |
| Inicial ausente ou hash divergente | Obter os arquivos corretos com Vitor; não reconstruir ou editar hashes. |
| Pasta da campanha existe, mas só contém construtivos | É uma cópia parcial. Para o novo experimento, combinar outro nome livre; não apagar a pasta. |
| Python/R/irace com outra versão | Instalar a versão exata e conferir os caminhos usados. |
| `target-runner.bat precisa de finais de linha CRLF` | Preferir clone Git com os atributos do repositório; solicitar correção antes de congelar a campanha. |
| Avisos de orçamento | Preservar a rodada, não continuar a sequência e investigar suspensão, carga e limite de tempo. |
| Corrida interrompida ou `em_execucao` sem progresso | Conferir processos e logs; não apagar marcadores ou usar recuperação às cegas. |

## Documentação e desenvolvimento

Documentação atual: **[docs/README.md](docs/README.md)**.

| Assunto | Guia |
|---|---|
| Instalação, testes e segundo computador | [Windows](docs/EXECUCAO_WINDOWS.md) |
| Restrições, pesos, construção e ALNS | [Modelo](docs/MODELO_E_ALGORITMO.md) |
| Dez parâmetros e fundamentação dos intervalos | [Espaço de busca](docs/espaco_de_busca.md) |
| Pilotos, irace e avaliação oficial | [Experimentos](docs/EXPERIMENTOS.md) |
| Saídas descartáveis, preservação e cópia | [Acervo](docs/ACERVO_RESULTADOS.md) |
| Entradas institucionais e comparação UFES | [Dados](docs/DADOS_E_REFERENCIAS.md) |

## Fontes operacionais

- `config/experimento.toml`: instâncias, inicial, parâmetros e orçamento da CLI.
- `config/pesos_soft.toml`: seis pesos obrigatórios; produção usa `periodos_vagos`.
- `tuning/irace/scenarios/alns_reativo_740/`: cenário vigente, dez parâmetros e 740 iterações.
- `tests/`: contratos e regressões; `Artigo_Dissertacao/`: textos e pseudocódigos.
- `outputs/`: resultados por finalidade; `legacy/`: implementações e material histórico.

O piloto, o ensaio de racing e a reavaliação das elites foram concluídos. A tentativa oficial
afetada pela suspensão permanece preservada para diagnóstico. VIX_20262 e ALG_20261 têm
questões institucionais em aberto e não entram na campanha acima. As tabelas históricas
nos textos não são avaliação definitiva do modelo atual.

Para desenvolvimento, fora da campanha ativa:

```powershell
.\.venv\Scripts\python.exe scripts/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe -m pytest -q
```

Testes rápidos reutilizam `outputs/testes/`; `--preservar NOME` exige nome novo.
R/irace é necessário à sintonia, não ao solver. Não há aplicação Streamlit ativa.
