# Plano de sintonia automática: ALNS UFES e ITC na segunda máquina

Plano elaborado em 20/09/2026. Define etapas, entregas e critérios para uma campanha
de configuração automática com irace em cada problema. A escrita deste plano não
inicia execuções nem altera os protocolos operacionais.

O escopo é o ALNS da UFES e o ALNS ITC-2007 Track 3, CB-CTT/UD2. Os dois usam
campanhas independentes. O procedimento experimental pode ser comum, mas os modelos,
operadores, espaços de parâmetros e configurações escolhidas permanecem separados.

Este documento coordena o trabalho entre os dois problemas e a segunda máquina.
Os comandos completos UFES estão em [Experimentos](EXPERIMENTOS.md), a instalação em
[Execução no Windows](EXECUCAO_WINDOWS.md) e o fluxo ITC no [guia ITC](ITC2007.md).

## 1. O que significa configuração automática

O irace recebe parâmetros com seus domínios, instâncias de treino, um executor do
ALNS e um orçamento. Propõe configurações, avalia cada uma em pares instância/semente,
elimina candidatas com evidência de desempenho inferior e concentra novas avaliações
em regiões promissoras. Ao terminar, conserva configurações de elite e o histórico.

Uma avaliação corresponde a **configuração + instância + semente ALNS**. Dez mil
avaliações não significam dez mil configurações distintas. Uma rodada de irace tem
sua própria semente e contém muitas avaliações do ALNS.

O irace escolhe valores dentro dos domínios declarados; a justificativa dos domínios
é parte do desenho experimental. Encontrar elites não comprova ótimo global nem uma
faixa universalmente boa. A estabilidade é examinada por reavaliação e sensibilidade.

Referência: [documentação oficial do irace](https://mlopez-ibanez.github.io/irace/).
Na escrita do artigo, citar também López-Ibáñez et al. (2016),
[The irace package](https://doi.org/10.1016/j.orp.2016.09.002).

## 2. Estado atual e decisões antes da campanha completa

| Item | UFES | ITC |
|---|---|---|
| Executor | Campanhas e recuperação disponíveis | Piloto integrado disponível |
| Espaço | Dez parâmetros | Oito parâmetros |
| Horizonte atual por avaliação | 740 iterações | 360 iterações, provisório do piloto |
| Teto de segurança por avaliação | 2.400 s | 120 s |
| Treino | ALG_20232, ALG_20241, VIX_20232, VIX_20241 | comp01–comp07 |
| Validação | Seleção/reavaliação no treino; separação adicional a declarar se usada | comp08–comp14 |
| Teste reservado | Lista ainda a declarar, excluindo as quatro de treino | comp15–comp21 |
| Sintonia completa | Três rodadas de 10.000 avaliações previstas | Mesmo volume é proposta deste plano |
| Reserva para seleção | Até 3.000 avaliações, gasto não automático | Até 3.000 é proposta deste plano |
| Paralelismo | Quatro processos no piloto medido; cenário tem padrão seis | Um processo no executor atual |

Fontes operacionais:

- [Cenário UFES](../tuning/irace/scenarios/alns_reativo_740_4inst/scenario.txt),
  [protocolo UFES](../tuning/irace/scenarios/alns_reativo_740_4inst/protocolo.toml) e
  [espaço UFES](../tuning/irace/scenarios/alns_reativo_740_4inst/parameters.txt).
- [Protocolo ITC](../config/itc2007/cb_ctt/protocolo.toml),
  [espaço ITC](../tuning/irace/itc2007/parameters.txt) e
  [executor R ITC](../tuning/irace/itc2007/executar.R).

Antes de iniciar a campanha completa, registrar no protocolo: instâncias por papel,
configuração de referência, critérios de seleção, sementes, orçamento por execução,
orçamento total, paralelismo, máquina e revisão Git. Na UFES, distinguir a referência
do irace (`rho=0.0476`) do perfil padrão da CLI; eles não são a mesma configuração.

Os pesos UFES vêm de `config/ufes/pesos_soft.toml` e ficam congelados por campanha.
Os pesos oficiais ITC são fixos em 1/5/2/1. Sintonizar parâmetros de busca não autoriza
alterar esses objetivos. A penalidade interna por faltantes é separada da FO publicada.

Não usar o teste reservado para definir intervalos, portfólio, horizonte ou configuração.
Repetições com outras sementes nas mesmas instâncias medem robustez à aleatoriedade;
não equivalem a testar generalização para instâncias novas.

## 3. Etapas e critérios de conclusão

### Etapa 0 — Fechar o desenho experimental

**Entrada:** protocolos existentes, objetivo do artigo e instâncias disponíveis.

Definir os campos pendentes da seção anterior. Selecionar o orçamento por execução
com evidências do treino antes da sintonia completa. Declarar a segunda máquina como
ambiente da nova campanha, com hardware, versões e concorrência registrados.
Preparar a matriz de tarefas e a identificação das campanhas dos dois problemas.

**Entrega:** protocolo executável e matriz de execuções. Cada proposta deve estar
identificada como tal até ser incorporada ao protocolo. A avaliação final exige
lista reservada e regra de seleção já fixadas.

### Etapa 1 — Preparar a segunda máquina

Usar clone próprio, CPython 3.11.9, R 4.6.1, irace 4.4.3, PowerShell 7 e as
dependências de `requirements-lock.txt`. Criar `.venv` na raiz da segunda máquina;
não copiar o ambiente virtual de outra instalação. Instalar `g++` no PATH para os
testes de concordância com o validador oficial ITC.

Conferir a revisão com `git rev-parse HEAD`, preservar alterações locais e transferir
as mudanças necessárias antes de congelar a campanha. Campanhas científicas executam
revisão commitada; não criar commits automaticamente para contornar essa exigência.
O cache temporário de revisões fica fora de outputs, sem novas cópias de `fontes/`.

Com o computador conectado à energia, configurar suspensão, hibernação e fechamento
da tampa para permitir a execução contínua. Registrar a configuração anterior.
Evitar cargas concorrentes não registradas. Fixar o paralelismo após medição local.

**Entrega:** conferência de ambiente e identificação da máquina. Uma instalação válida
na primeira máquina não substitui esta verificação na segunda.

### Etapa 2 — Conferir e disponibilizar as iniciais

UFES: verificar o conjunto de produção em
`outputs/ufes/iniciais/iniciais_producao_20260909/construtivos/`, incluindo manifesto,
hashes e factibilidade. Não reconstruir iniciais existentes usadas por campanhas.

ITC: disponibilizar o manifesto e os objetos do depósito compartilhado referenciados
por ele. O manifesto isolado não contém necessariamente as grades. Usar iniciais
científicas produzidas por revisão commitada; o manifesto do slot de testes não é
substituto automático. Se faltarem iniciais, planejar uma construção explícita e
preservada, conforme o guia ITC, antes de chamar o ALNS ou o irace.

A construção usa seed 42 no protocolo atual. As sementes ALNS e irace são campos
distintos. Validar todas as aulas e restrições pelo avaliador completo.

**Entrega:** manifesto carregável na segunda máquina, objetos disponíveis e hashes
conferidos. Divergência de hash ou incompatibilidade causa falha, sem reconstrução
implícita e sem edição dos manifestos históricos.

### Etapa 3 — Verificar a integração

Executar os testes pertinentes, a regressão UFES e a concordância ITC com o validador
oficial. O controle congelado UFES inclui solução, trajetória, componentes da FO e
ordem dos sorteios; não alterar expectativas para acomodar falhas.

Na UFES, `run_irace.ps1 -Check` verifica a integração com avaliações curtas, sem
racing. Um teste técnico com horizonte reduzido verifica execução e persistência;
seus resultados não escolhem os parâmetros científicos.

**Entrega:** testes aprovados, chamadas válidas aos targets e resultados legíveis.
Falhas e orçamento truncado precisam ser investigados antes das etapas dependentes.

### Etapa 4 — Executar pilotos e medir custo na segunda máquina

UFES: o piloto de qualidade previsto usa 1.200 avaliações, 740 iterações e uma rodada.
O piloto de 19/09/2026 já concluído é evidência de custo na máquina registrada; sua
reutilização científica depende da identidade do protocolo e da revisão. Um piloto
novo usa nome próprio e não sobrescreve o anterior.

ITC: o fluxo atual realiza 14 execuções de orçamento no treino, 84 avaliações irace
e 28 execuções de validação, totalizando 126. Isso é um piloto, não a campanha final.
Para escolher novos horizontes ou domínios, usar o treino; não consumir repetidamente
a validação como se fosse uma nova amostra independente.

Medir o tempo total do lote e a distribuição por instância/configuração, com o
paralelismo pretendido. Verificar duração dos reparos, atualizações reativas,
factibilidade, limites atingidos e avisos do racing. Usar múltiplas configurações;
o tempo do perfil padrão sozinho pode subestimar o custo da sintonia.

**Entrega:** relatório de piloto, previsão local de duração e protocolo definitivo.
Se for necessário mudar o desenho, registrar uma nova revisão e campanha antes da
execução completa. O orçamento do piloto é separado das 30.000 avaliações e da reserva.

### Etapa 5 — Executar a configuração automática com irace

Congelar entradas, iniciais, pesos, espaço de parâmetros, orçamento e ambiente.
Executar três rodadas independentes com sementes irace registradas. Na UFES, o roteiro
vigente usa 2001, 2002 e 2003; as sementes da campanha ITC completa ainda serão definidas.
Cada rodada recebe 10.000 avaliações no cenário de planejamento deste documento.

Executar as rodadas sequencialmente, com paralelismo dentro de cada rodada, para não
multiplicar a concorrência sem medição. Não modificar o solver durante a campanha.
Conservar o `irace.Rdata` original, logs, configurações e custos observados.

**Entrega:** três rodadas concluídas por problema, avaliações contabilizadas, elites
identificadas e nenhuma falha tratada silenciosamente como resultado válido.
Uma retomada continua a mesma rodada; não conta como réplica independente adicional.

### Etapa 6 — Reavaliar as elites e selecionar a configuração

Reavaliar configurações completas com sementes ALNS novas, iguais entre candidatas
e referência. Excluir sementes já usadas no racing e nas etapas anteriores aplicáveis.
UFES prevê 15 sementes por instância de treino. Para ITC, 15 é uma proposta a congelar
no protocolo completo; o piloto atual usa apenas duas sementes na validação.

O custo é `(elites + referência) × instâncias × sementes`. Como exemplo, cinco elites
e uma referência, com 15 sementes, custam 360 execuções UFES por rodada ou 630 ITC
por rodada sobre suas sete instâncias de treino. Para três rodadas, seriam 1.080 e
1.890 execuções, antes de eventual deduplicação de configurações idênticas.

A reserva de até 3.000 avaliações não é gasta automaticamente. Declarar quanto cabe
à reavaliação no treino, à validação e à eventual seleção entre rodadas, sem contar
os mesmos ensaios duas vezes. Registrar a regra para desempates e resultados inválidos.

Selecionar usando o critério previamente definido, sem consultar o teste. No piloto
ITC, a elite supera a base se a média das razões FO_elite/max(1, FO_base) for menor
que 1; essa regra não prova significância estatística. Qualquer regra da campanha
completa precisa ser fixada antes de observar seus resultados de validação.

**Entrega:** configuração escolhida por problema, relatório de seleção e arquivo de
configuração com procedência. Preservar também as demais elites para auditoria.

### Etapa opcional — Investigar uma família de parâmetros

Se a contribuição pretendida incluir sensibilidade, declarar uma matriz adicional
de configurações, instâncias de treino e sementes. Examinar estabilidade entre
rodadas, variação de desempenho e interações entre parâmetros.

Não transformar mínimos e máximos das elites em um produto cartesiano supostamente
validado: boas configurações podem depender de combinações específicas. Se a análise
alterar o espaço ou o algoritmo, concluir essa decisão no treino antes de congelar
a configuração final. Se for apenas descritiva, não usá-la para reescolher pelo teste.

**Entrega:** evidência de robustez ou sensibilidade, com custo separado. Essa matriz
ainda não está definida e não está incluída nos 12–16 dias estimados.

### Etapa 7 — Avaliar no conjunto reservado

Após congelar a seleção, comparar a configuração escolhida com a referência no
conjunto reservado. Usar iniciais compatíveis e sementes novas pareadas. Definir
previamente as repetições; 20–30 é uma faixa inicial de planejamento, não garantia
de poder estatístico. Registrar eventuais limites de generalização.

ITC: comp15–comp21 permanecem reservadas. Duas configurações, sete instâncias e
30 sementes produziriam 420 execuções. Na UFES, falta declarar o conjunto reservado;
as quatro instâncias de treino não podem ser renomeadas como teste independente.

**Entrega:** matriz final completa ou falhas explicitadas, FO por componente,
factibilidade, orçamento efetivo, tempo e grades validadas. Não escolher novamente
parâmetros depois de observar esses resultados e manter a mesma alegação de teste.

### Etapa 8 — Analisar e escrever os resultados

Apresentar resultados por problema e instância: média, mediana, dispersão, melhor
valor, factibilidade, diferenças pareadas e incerteza. Explicitar o número de
repetições, os critérios estatísticos e as limitações do orçamento. Não comparar
diretamente a escala da FO UFES com a FO ITC.

Separar custo de sintonia, custo de construção e custo de uma execução do algoritmo
configurado. Comparações de tempo exigem condições de máquina e concorrência
comparáveis; não reunir os tempos dos dois computadores como uma única amostra.

**Entrega:** tabelas e gráficos rastreáveis aos registros, descrição do uso do irace
e conclusão compatível com o conjunto realmente reservado e avaliado.

### Etapa 9 — Fechar, transferir e conferir os resultados

Usar o catálogo e os procedimentos de [armazenamento](OUTPUTS_COMPACTOS.md) e
[acervo](ACERVO_RESULTADOS.md). Conferir a matriz planejada antes de marcar completa.
Campanhas interrompidas permanecem classificadas como parciais, sem simular conclusão.

Transferir o conjunto necessário à leitura: manifestos, registros, Rdata, configurações,
coleções e objetos das iniciais referenciados. Para SQLite, usar cópia consistente,
com escritores encerrados ou procedimento de backup adequado. Conferir SHA-256 na
origem e no destino. Não transportar apenas um identificador lógico `.json`.

Git transfere código e os artefatos explicitamente versionados; a maior parte das
campanhas fica ignorada e exige transferência separada. As fontes das novas campanhas
são recuperadas pela revisão Git registrada, não por novos diretórios `fontes/`.

**Entrega:** resultados legíveis na máquina de análise, integridade verificada e
originais preservados. Leitura usa `listar_registros`, `ler_registro` e `registro_existe`.

## 4. Duração e hipóteses de planejamento

Medições consultadas em 20/09/2026, sem iniciar nova sintonia:

| Medição | Condições | Tempo observado |
|---|---|---:|
| Piloto UFES | 1.200 avaliações, 740 iterações, quatro processos | 4h32 |
| Racing ITC | 84 avaliações, 360 iterações, um processo | 26min07s |
| Pilotos ITC | 14 execuções de 60/360 iterações | 48,98 s de ALNS |
| Validação ITC | 28 execuções, um processo | 413,15 s de ALNS |

A UFES foi medida no host `VIXNBK235659`; o ITC, no ambiente BRISINGR. Os 26min07s
vêm do log original do racing ITC, não do replay usado para recuperar seu histórico.
Essa recuperação está documentada no [registro ITC](ITC2007_VALIDACAO_ALNS_20260919.md).
Tempos somados de ALNS não incluem necessariamente todo o custo do executor.

Evidências locais: `outputs/ufes/alns/completas/sintonia/piloto_740_4inst_20260919_000406/`,
arquivos `rodada_01/execucao.json`, `rodada_01/rodada.json` e
`rodada_01/resultado_irace.json`; e `outputs/itc/alns/testes/desempenho/atual/`,
arquivos `irace.log` e `resultados/colecao.sqlite3`. O slot ITC é substituível; antes
de citar a medição em trabalho científico, preservar evidência e procedência.

| Etapa | UFES | ITC |
|---|---:|---:|
| Preparação de protocolo/ambiente já próximo do necessário | 30–60min de trabalho | 2–4h de trabalho |
| Verificação curta | 5–15min | 5–15min |
| Piloto descrito acima | 4–6h | 35–45min, incluindo validação |
| Uma rodada de 10.000 avaliações | Aproximadamente 38h | Aproximadamente 52h |
| Três rodadas de 10.000 avaliações | Aproximadamente 113h | Aproximadamente 155h |
| Reserva de até 3.000 avaliações, se toda usada | Aproximadamente 11h | Aproximadamente 16h |
| Análise e documentação inicial | 2–4h de trabalho | 2–4h de trabalho |

As linhas de uma e três rodadas são alternativas de leitura, não parcelas a somar.
Os 38h UFES já incluem quatro processos. A projeção é
`4,534h × 10.000 / 1.200 = 37,8h`; ITC usa
`1.566,67s × 10.000 / 84 / 3.600 = 51,8h`, sequencialmente.

Reservar 5–7 dias de execução UFES e 7–9 dias ITC nas condições acima, ou 12–16 dias
se rodarem em sequência. Acrescentar aproximadamente 1–2 dias de trabalho para
preparação e análise, sem tratar essa reserva como garantia de instalação ou correções.
A implementação do orquestrador completo precisa ser dimensionada separadamente.

A avaliação final e a sensibilidade dependem de suas matrizes e ficam fora desse
total. Para o exemplo ITC de 420 execuções, reservar inicialmente 2–4h se o custo
for semelhante ao da validação; as instâncias finais ainda não foram medidas para
essa projeção. Na UFES, o custo depende da lista reservada ainda não definida.

O limite ideal para as 155h ITC com quatro processos seria cerca de 39h. Uma reserva
exploratória de 2–4 dias para a campanha ITC paralela depende de implementação e
medição; não é capacidade existente demonstrada. Não iniciar ambos os problemas
simultaneamente contando duas vezes os mesmos recursos da segunda máquina.

Recalcular pela vazão local: `tempo projetado = avaliações previstas / avaliações por hora`.
Essa vazão já contém o paralelismo usado no lote. Configurações selecionadas podem
ser mais caras que as iniciais; aquecimento, concorrência e limites de tempo também
afetam o prazo. Aumentar o horizonte pode aumentar aproximadamente o custo na mesma
proporção, mas essa relação precisa ser medida. Teto de segurança não é tempo garantido
nem orçamento total da campanha.

## 5. Recomendação para executar na segunda máquina

Recomenda-se um **script PowerShell de orquestração**, chamado pelo terminal, que
reutilize os executores Python/R existentes. O ganho é registrar progresso, verificar
pré-condições e retomar etapas, em vez de manter manualmente uma sequência de comandos
durante vários dias. O terminal continua sendo a interface de execução.

O orquestrador completo ainda não existe. A interface proposta deve oferecer:

| Operação | Comportamento esperado |
|---|---|
| Verificar | Conferir ambiente, revisão, protocolo e iniciais sem iniciar racing |
| Preparar | Declarar matriz, campanhas e hashes, sem executar o ALNS |
| Piloto | Executar o piloto previsto, registrar custo e critérios de avanço |
| Executar | Rodar somente etapas pendentes cujo protocolo esteja completo |
| Status | Mostrar etapa, avaliações válidas, falhas, tempo e previsão atualizada |
| Retomar | Continuar a campanha compatível sem refazer etapas concluídas |
| Relatar | Conferir completude e gerar resumos rastreáveis |

Com critérios e matrizes definidos antecipadamente, as etapas computacionais podem
avançar automaticamente. Se houver decisão científica ainda ausente, o executor deve
informar o campo pendente; não escolher silenciosamente instâncias de teste, sementes,
orçamento ou critério de seleção depois de observar resultados.

Requisitos de implementação:

1. Reutilizar catálogo, armazenamento e leitores canônicos, sem uma segunda hierarquia
   de resultados ou reconstrução implícita de iniciais.
2. Separar sementes de construção, ALNS e irace; manter parâmetros e revisão por campanha.
3. Guardar estado por etapa/rodada, logs e código de saída. Conferir os resultados antes
   de concluir uma etapa. Não interpretar arquivo existente como execução bem-sucedida.
4. Impedir duas execuções simultâneas da mesma campanha; investigar marcadores após queda
   sem remover o bloqueio de um processo ativo.
5. Manter recuperação UFES via Rdata, identificando a tentativa correta. Não prometer
   recuperação exata de execução ALNS interrompida: incumbente salva não é estado do RNG.
6. Implementar e testar campanha/recuperação ITC. O piloto atual limita internamente o
   racing a duas iterações e seis configurações iniciais; aumentar somente
   `max_experiments` não define uma campanha completa.
7. Se paralelizar ITC, usar identificadores exclusivos de execução, logs separados e
   persistência concorrente validada. O contador e o arquivo de stderr atuais não podem
   ser compartilhados ingenuamente entre workers. Medir a vazão após a adaptação.
8. Adaptar a reavaliação/avaliação final ITC à matriz congelada e conferir elegibilidade,
   factibilidade e orçamento; usar o validador completo antes de publicar resultados.
9. Não instalar dependências, atualizar Git, criar commits ou alterar parâmetros no meio
   da campanha. Preparar a máquina e congelar a revisão antes de iniciar o lote longo.

Esses requisitos são trabalho futuro, não funcionalidades adicionadas por este plano.
Os algoritmos de busca não precisam ser alterados para criar o orquestrador.

## 6. Comandos já disponíveis para começar

Executar na raiz do clone da segunda máquina. Os caminhos abaixo são relativos ao
clone para permitir outro usuário e outro diretório. Depois da instalação descrita
no guia Windows, definir o ambiente:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_PYTHON = (Resolve-Path ".venv/Scripts/python.exe").Path
$env:TT_RSCRIPT = "C:\Program Files\R\R-4.6.1\bin\Rscript.exe"
git rev-parse HEAD
```

Conferir o ambiente e as iniciais UFES existentes:

```powershell
.\scripts\manutencao\preparar_segundo_computador.ps1 -SomenteVerificar
if ($LASTEXITCODE -ne 0) { throw "Falha na conferência da segunda máquina." }
```

O modo somente verificar não instala nem constrói. O modo completo do preparador
pode construir iniciais UFES ausentes; transferir primeiro as iniciais científicas
que devem ser preservadas. A conferência do preparador não substitui a validação
específica das iniciais ITC nem os testes oficiais ITC.

Conferir a integração UFES:

```powershell
.\tuning\irace\bin\run_irace.ps1 `
    -Cenario alns_reativo_740_4inst -Iters 2 -Parallel 2 -Check
if ($LASTEXITCODE -ne 0) { throw "Falha na integração irace UFES." }
```

Para a preparação e as três rodadas UFES, seguir a seção “Racing e campanha oficial”
de [Experimentos](EXPERIMENTOS.md), inclusive `-Preparar`, nome novo e recuperação
explícita. Esse executor já permite automatizar as rodadas UFES após fixar o plano.

O executor de piloto ITC aceita manifesto explícito, `--rscript` e `--preservar`.
Usar o roteiro de [ITC2007](ITC2007.md) com iniciais compatíveis; `--preservar` exige
iniciais científicas e código commitado. Sem essa opção, usa slot substituível.
Não há, nesta entrega, um comando único implementado para a campanha completa dos
dois problemas. A próxima implementação é a orquestração descrita na seção 5,
após preencher o protocolo completo e validar o executor ITC.
