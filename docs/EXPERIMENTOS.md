# Protocolo experimental

Referência operacional revisada em 17/09/2026. Comandos abaixo são exemplos para executar
na raiz do projeto, depois de definir o protocolo; a leitura deste guia não inicia uma campanha.
Instalação e conferência da máquina: [Windows](EXECUCAO_WINDOWS.md).

Saídas novas seguem [a hierarquia por estado/problema/algoritmo](../outputs/README.md).
Uma campanha começa em `outputs/ufes/alns/em_andamento/NOME` e, ao encerrar, vai para
`completas` ou `parciais`, conforme a matriz planejada. Para localizar seu caminho atual:
`python scripts/manutencao/organizar_outputs.py --localizar NOME`.
Os leitores de produção resolvem caminhos anteriores; fontes e manifestos congelados
não são editados. O perfil compacto é padrão; [retenção e leitura V2](OUTPUTS_COMPACTOS.md).

## Escopo e separação das amostras

| Papel | Instâncias |
|---|---|
| Treino e escolha dos parâmetros | ALG_20232, VIX_20232 |
| Teste temporal reservado | ALG_20241, VIX_20241 |
| Verificação funcional | toy_UFES |
| Fora da campanha vigente; dados preliminares ou confirmações pendentes | ALG_20261, VIX_20251, VIX_20252, VIX_20261, VIX_20262 |

O cenário vigente é `alns_reativo_740`, com dez parâmetros e 740 iterações por avaliação.
O teste automático de elites está desativado: `testNbElites=0` e `testIterationElites=0`.
Não usar o conjunto reservado para escolher intervalos, portfólio, orçamento ou configuração.
O algoritmo de produção mantém 16 destrutivos e 11 reparos com seleção reativa.
Os [intervalos e fundamentos](espaco_de_busca.md) não demonstram que o espaço seja ótimo.

## Teste curto do irace: uma rodada

Há dois testes diferentes. `-Check` verifica a integração do cenário atual de dez
parâmetros, sem realizar racing:

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 2 -Parallel 2 -Check
```

Para executar um racing pequeno com ALNS real, usar o cenário existente `smoke_toy`:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".venv/Scripts/python.exe").Path
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
.\tuning\irace\bin\run_irace.ps1 `
    -Cenario smoke_toy -Teste `
    -Rodadas 1 -Rodada 1 -Seed 2001 `
    -MaxExperiments 300 -Iters 20 -TempoMaxS 60 -Parallel 2
if ($LASTEXITCODE -ne 0) { throw "O teste do irace falhou; conferir os logs." }

$pastaRodadaTeste = "outputs/ufes/alns/testes/diagnostico/atual/campanha/rodada_01"
Get-Content "$pastaRodadaTeste/execucao.json" -Raw | ConvertFrom-Json | Format-List
Get-Content "$pastaRodadaTeste/resultado_irace.json" -Raw | ConvertFrom-Json |
    Format-List seed, avaliacoes, configuracoes, elites, avisos_orcamento
```

Conferir estado `concluida`, elites registradas e zero avisos de orçamento. São
300 avaliações como orçamento do irace, 20 iterações por chamada ALNS e teto de
60 segundos **por chamada**, não para toda a rodada. Este ensaio é substituível.
Para preservá-lo deliberadamente, substituir `-Teste` por `-Campanha NOME`.

`smoke_toy` utiliza a configuração histórica de **nove parâmetros** de
`alns_proposto`. É um teste funcional na Toy; não substitui a sintonia vigente de
dez parâmetros nem avalia a qualidade do método. Já `piloto_racing.ps1` usa um
runner sintético, sem executar ALNS, e serve apenas para estudar o racing.

## Piloto de comportamento

O piloto anterior à limpeza de 12/09 foi preservado no ZIP externo descrito no
[acervo](ACERVO_RESULTADOS.md). Em 13/09, o novo `piloto_atual` completou 120 avaliações;
esse registro era anterior à reorganização e foi removido por decisão do autor em
17/09/2026, junto com `reavaliacao_elites_750`. Os números editoriais daquela execução
permanecem no snapshot versionado do artigo; uma avaliação científica nova exige executar
um piloto com nome novo. Os comandos históricos abaixo não indicam que essas pastas existam.
Para outro piloto, preparar um nome novo com 12 configurações, cinco sementes pareadas e as duas instâncias
de treino: 120 avaliações a 740 iterações. A construção permanece em semente 42.

Após concluir as alterações e conferir as iniciais, preparar e executar:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$nomePiloto = "piloto_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --nome $nomePiloto --configs 12 --sementes 5 --parallel 4 --preparar
if ($LASTEXITCODE -ne 0) { throw "Falha na preparação do piloto." }
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --executar "outputs/ufes/alns/em_andamento/$nomePiloto"
if ($LASTEXITCODE -ne 0) { throw "Piloto incompleto; conferir os logs." }
$pastaPiloto = .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py --localizar $nomePiloto
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --resumir $pastaPiloto
```

O nome deve estar livre na preparação. Quatro processos são um ponto inicial conservador;
dimensionar na máquina que fará a campanha. As sementes padrão são 20260910 a 20260914,
registradas no plano; a data no nome de uma semente não vincula o piloto ao arquivo antigo.

O plano congela fontes, entradas, iniciais, parâmetros, sementes e dependências.
Não se reconstrói inicial durante a execução. Registros existentes são preservados; uma falha
deve ser investigada, sem tratá-la como observação completa ou apagá-la para ocultar o problema.
O modo `--teste` é um ensaio descartável na Toy, não o piloto científico.

## Reavaliação das elites do ensaio de racing

Em 13/09/2026, `piloto_atual` completou 120 avaliações válidas e
`ensaio_irace_750/rodada_01` concluiu 750 avaliações, com cinco elites finais.
Esses ensaios precedem a campanha oficial. O plano de reavaliação de 13/09 compara as cinco elites
com a referência do `default.txt`, usando dez sementes novas pareadas nas duas instâncias
de treino: 120 avaliações, 740 iterações e teto de 2.400 segundos por avaliação.

O executor lê as elites diretamente do Rdata e preserva a precisão dos valores. Confere
os hashes do racing, a identidade do código operacional atual, pesos, protocolo, entradas,
iniciais e dependências. Reutiliza as iniciais da campanha sem reconstrução. Recusa sementes
presentes no plano do piloto ou reservadas no Rdata; o conjunto de teste permanece excluído.

O exemplo abaixo documenta aquele plano histórico; não é um comando para preparar
a campanha antiga no checkout reorganizado. O executor exige identidade das fontes:
a compatibilidade das iniciais não libera a mistura de código anterior e atual.
Para reavaliar uma rodada nova, informar seu caminho e um nome livre, mantendo o código
compatível com a origem. Para reproduzir o plano histórico, usar seu ambiente e fontes
congelados, sem editar hashes ou planos para forçar aceitação.

Preparação histórica, sem iniciar ALNS:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
.\.venv\Scripts\python.exe tuning/irace/bin/reavaliar_elites.py --preparar `
    --rodada outputs/campanhas/ensaio_irace_750/rodada_01 `
    --piloto outputs/pilotos/piloto_atual `
    --nome reavaliacao_elites_750 --sementes 10 --semente-base 20261001 --parallel 4
```

Executar o plano já preparado e consultar o resumo:

```powershell
.\.venv\Scripts\python.exe tuning/irace/bin/reavaliar_elites.py `
    --executar outputs/pilotos/reavaliacao_elites_750
if ($LASTEXITCODE -ne 0) { throw "Reavaliação incompleta; conferir os logs." }
.\.venv\Scripts\python.exe tuning/irace/bin/reavaliar_elites.py `
    --resumir outputs/pilotos/reavaliacao_elites_750
$resumo = Get-Content outputs/pilotos/reavaliacao_elites_750/resumo.json -Raw |
    ConvertFrom-Json
$resumo | Select-Object previstas, registradas, completo
$resumo.comparacoes_pareadas | Format-Table config, instancia, n_pares, `
    diferenca_media, diferenca_desvio, vitorias, empates, derrotas -AutoSize
```

`diferenca_media` é FO da elite menos FO da referência, pareadas por instância e semente;
negativo favorece a elite. Somente pares com ambas as execuções válidas entram na comparação.
`n_pares` deve ser dez em cada grupo e `completo` deve ser verdadeiro. Examinar também
`grupos` (FO e tempo) e `execucoes` (componentes, factibilidade, orçamento e alterações).
O resumo é descritivo: dez sementes não garantem significância estatística nem suficiência
do orçamento de sintonia. Não combinar FO de instâncias diferentes em uma média única.

O diretório é preservado, com fontes, plano, cópia do Rdata de origem, metadados, iniciais,
logs e JSON canônico de cada avaliação. Repetir `--executar` só agenda tarefas sem registro;
execuções inválidas existentes exigem investigação. Após interrupção abrupta, verificar os
processos antes de tratar `em_uso.lock`; nunca remover o marcador de uma execução ativa.
Analisar a comparação correspondente ao protocolo adotado antes de fixar uma nova campanha.

Validação do executor em 13/09/2026: 17 testes pertinentes aprovados e duas execuções Toy
com semente 42, ambas factíveis e com 740 iterações completas. A referência reproduziu
FO 40 → 35, 11 aulas alteradas e custo 35 em estabilidade de horário (demais componentes
zerados), como no controle Toy; ALNS em aproximadamente 3 s. O ponto amostrado terminou
com FO 35, dez aulas alteradas e aproximadamente 10 s. Esses registros são descartáveis
em `outputs/ufes/alns/testes/diagnostico/atual/ensaio`, separados da reavaliação das elites.

## Racing e campanha oficial

Antes de uma nova campanha de dez rodadas: analisar o piloto correspondente, fazer um piloto
do racing no treino e fixar orçamento, paralelismo, referências e critério de seleção final.
O mínimo aceito pelo irace deve ser conferido na versão instalada; o valor histórico 750
não é garantia para qualquer cenário. O orçamento configurado de 2.400 avaliações é inicial,
sem garantia de convergência. Um `-Check` curto verifica a integração, não esse orçamento.

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 2 -Parallel 2 -Check
```

Preparar uma campanha nomeada, sem iniciar a busca:

```powershell
$nomeCampanha = "irace_oficial_2400_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Campanha $nomeCampanha `
    -Rodadas 10 -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 2400 -Preparar
if ($LASTEXITCODE -ne 0) { throw "Falha na preparação da campanha." }
```

No mesmo terminal, executar as dez rodadas sequencialmente, com sementes 2001 a 2010:

```powershell
foreach ($rodada in 1..10) {
    .\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Campanha $nomeCampanha `
        -Rodadas 10 -Rodada $rodada -Seed (2000 + $rodada) `
        -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 2400
    if ($LASTEXITCODE -ne 0) { throw "Falha na rodada $rodada. Preserve os logs." }
    $pastaCampanha = .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py `
        --localizar $nomeCampanha
    $pastaRodada = "$pastaCampanha/rodada_{0:D2}" -f $rodada
    $resultado = Get-Content "$pastaRodada/resultado_irace.json" -Raw | ConvertFrom-Json
    if ($null -eq $resultado.avisos_orcamento -or $resultado.avisos_orcamento -ne 0) {
        throw "Rodada $rodada com avisos ou resumo incompleto."
    }
}
```

Este roteiro usa quatro avaliações ALNS em paralelo, sobrepondo o padrão de seis
do cenário. `-Rodadas 10` declara o total; o laço inicia cada rodada. Se interromper,
preservar o nome da campanha e investigar antes de continuar; não reiniciar o laço inteiro.
Valores informados na preparação devem se repetir nas
rodadas; mudanças de código, ambiente ou protocolo exigem uma campanha nova. Não executar
as rodadas independentes simultaneamente sem dimensionar a concorrência total dos targets.
O executor congela código, tuning, pesos, entradas, lock e iniciais; o target roda nessa cópia.
As dez rodadas compartilham as iniciais e usam sementes distintas do configurador.
Não representam dez sementes ALNS da avaliação final.

Cada rodada guarda log, metadados, `irace.Rdata`, resumos compactos de todas as avaliações
e a melhor grade original elegível por instância. Não grava Excel nem todas as grades
do racing. O exportador usa a grade capturada; a avaliação final continua separada.
Uma pasta de rodada existente não é sobrescrita. Para retomar uma rodada marcada como falha:

```powershell
# Exemplo para a rodada 1 da campanha preparada acima; ajustar à rodada interrompida.
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Campanha $nomeCampanha `
    -Rodadas 10 -Rodada 1 -Seed 2001 -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 2400 `
    -Recuperar "$pastaCampanha/rodada_01/irace.Rdata"
```

A tentativa seguinte fica em `rodada_01/tentativa_02/`; outra retomada usa a última tentativa.
`-Recuperar auto` não é aceito nesse protocolo. Conferir processos após queda abrupta antes
de tratar marcadores de execução. Retomar não cria outra réplica independente.
Os launchers PowerShell e Bash usam `timetable.experiments.irace_campanha`; no Bash consultar
`TT_IRACE_CAMPANHA`, `TT_IRACE_RODADAS`, `TT_IRACE_RODADA`, `TT_IRACE_SEED`,
`TT_IRACE_PREPARAR`, `TT_IRACE_RECUPERAR` e `TT_RSCRIPT` em `run_irace.sh`.

## Escolha e avaliação final

Escolher a configuração usando somente treino/validação e um critério declarado antes de
consultar o teste. Usar `tuning/irace/bin/extrair_melhor.R` e `tuning/irace/aplicar_config.py`
conforme suas opções de ajuda para materializar a configuração; preservar CSV, TOML aplicado
e `.origem.json` junto às campanhas de sintonia e de avaliação. O conversor recusa sobrescrita.

Comparar a configuração sintonizada com referências identificadas: o `default.txt` do irace
usa `rho=0.0476`; o padrão de produção usa taxa 0,97 e piso 0,05. Não são a mesma configuração.
A construção fica fixa em semente 42. Comparar métodos com sementes ALNS novas e pareadas;
20–30 repetições são uma recomendação inicial, a ajustar à variância e ao efeito relevante.
Separar resultados por instância, com FO por componente, factibilidade, orçamento efetivo,
tempo, diferenças pareadas e incerteza. Cinco sementes são evidência preliminar.

740 iterações são a referência de uso e sintonia. Avaliar outro horizonte exige protocolo
de transferência explícito; manter rho conserva a interpretação da temperatura relativa,
não a trajetória nem a qualidade. Tempo por execução varia com configuração e hardware.
Medições paralelas incluem concorrência; não confundir com perfis sequenciais de desempenho.

O gerador das tabelas históricas de 200/740/1500 está no ZIP externo. Preparar o relatório
da campanha nova a partir dos seus próprios registros, sem reutilizar conclusões antigas.
Conferir cada tabela até os registros e manifestos que a sustentam.
Resultados anteriores à métrica `periodos_vagos` não são repetições do modelo atual.
Artigo e dissertação devem distinguir esses conjuntos e descrever as limitações.

## Estudos opcionais de operadores e orçamento

O fatorial compara pares fixos destrutivo × reparo e uma referência com portfólio completo.
São `(16*11+1)*2*5 = 1770` execuções com duas instâncias e cinco sementes.
O efeito de um destrutivo é a média de sua linha menos a média geral; para reparo, coluna
menos média geral; a interação desconta os dois efeitos do valor da célula, dentro de cada
bloco instância/semente. Blocos incompletos não entram nos efeitos como se estivessem completos.
Isso não estima diretamente a contribuição marginal de um operador no portfólio reativo.

Se o estudo for usado para escolher o portfólio, fazê-lo no treino antes da sintonia final.
Não é requisito para sintonizar o portfólio completo. Se esse estudo for aprovado,
criar um plano novo com o ambiente atual e as iniciais compatíveis.

```powershell
$saida = "outputs/ufes/alns/em_andamento/fatorial_treino_novo"
.\.venv\Scripts\python.exe scripts/experimentos/sensibilidade_operadores.py --modo triagem --iters 740 `
    --seeds 42 43 44 45 46 --processos 4 --saida $saida --somente-planejar
# Executar somente depois de revisar o manifesto preparado:
.\.venv\Scripts\python.exe "$saida/fontes/scripts/experimentos/sensibilidade_operadores.py" `
    --executar-manifesto "$saida/manifesto.json"
```

`--modo verificacao` usa Toy para validar o fluxo. `scripts/experimentos/estudo_reprodutivel.py` oferece
`--modo perfil` e `--modo orcamentos`; este aceita `--iters 200 740 1500` e `--workers`.
Esses scripts podem preparar construtivos próprios e exigem saída nova. Não confundir esse
planejamento explícito com reconstrução implícita no target do irace.
Fechamento e cópia: [acervo](ACERVO_RESULTADOS.md).

Modificar crédito, memória, reaquecimento ou alcance do reparo cria variantes do algoritmo.
Não são pré-requisitos da campanha atual. Não incluir ITC ou novas instâncias automaticamente:
comparabilidade de modelo e validação dos dados vêm antes. Probabilidades finais de seleção
não demonstram efeito causal; poucas instâncias e uma inicial fixa limitam a generalização.
