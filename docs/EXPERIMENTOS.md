# Protocolo experimental

Comandos para a raiz do projeto, depois de definir o protocolo; ler este guia não inicia
campanha. Instalação: [Windows](EXECUCAO_WINDOWS.md). Parâmetros e domínios:
[espaço de busca](espaco_de_busca.md). Onde os resultados ficam: [outputs](../outputs/README.md).
Fontes de verdade: `config/ufes/protocolo.toml`, `config/ufes/pesos_soft.toml`,
`config/ufes/experimento.toml`,
`tuning/irace/comparacao/alns_ufes_11_parameters.txt` e, no ITC,
`config/itc2007/cb_ctt/protocolo.toml`. O cenário
`tuning/irace/scenarios/alns_reativo_740_4inst/` permanece para reprodução.

O artigo apresenta ALNS para ITC-2007 UD2 e as adaptações UFES, com modelos e resultados
separados, controle uniforme e referências externas de qualidade. A Tabela 7 informa, por
instância e solver, a melhor FO das duas campanhas MILP e o tempo até a prova de ótimo.
O CPLEX e o HiGHS certificaram as 13 instâncias. O GLPK encerrou por tempo nas 13.
As Tabelas 8 e 9 apresentam as coletas das últimas configurações selecionadas na VIX.
O ALNS usa 20 sementes por instância e o BRKGA de uma chave usa cinco. A dissertação
apresenta essas mesmas coletas e detalha as duas campanhas MILP.

A sintonia BRKGA de uma chave a 600 s na VIX selecionou `r02_elite002` nas seis
instâncias de treino, três de cada campus. As duas rodadas ALNS e sua seleção
usaram o conjunto de origem, que incluía ALG_20252.
A avaliação posterior usa
20 sementes por instância, 180 s totais, uma thread e sequência na VIX.
Comparação de genes fica para etapa posterior; ablação é opcional de baixa prioridade.
Decisões e limites estão no [registro central](PENDENCIAS.md#prioridades-e-decisões-para-as-próximas-campanhas).

## Tempo, repetições e critérios de parada

O protocolo de avaliação temporal de ALNS e BRKGA usa teto de **180 s por execução**. Os lotes
temporais ALNS e as comparações temporais BRKGA encerram pelo tempo, sem limite
adicional de iterações, gerações ou ausência de melhoria. O horizonte térmico do
ALNS regula o resfriamento; no modo temporal, não encerra a busca.

| Protocolo | Repetições por instância e método/variante | Tempo |
|---|---:|---|
| ERI-ES 2024, seções 3.3 e 4, p. 8 | 5 | 180 s de execução do ALNS |
| Lote temporal ALNS UFES | 20 sementes | 180 s de busca |
| Comparação de uma e duas chaves BRKGA | 30 sementes pareadas | 180 s totais por braço |
| Piloto dos motores BRKGA | 10 sementes pareadas | 180 s totais por motor |
| [Referência MILP UFES](BRKGA_E_CPLEX.md#referências-exatas-nas-instâncias-ufes) | 1 por solver | Até 3.600 s de solver, com parada antecipada por prova de ótimo ou de inviabilidade |
| [Tempo até o ótimo MILP UFES](BRKGA_E_CPLEX.md#campanha-complementar-de-tempo-até-o-ótimo) | 1 por par selecionado | Até 10.800 s de solver, com medição da chegada ao ótimo e da prova |

O [artigo ERI-ES](referencias/ERI-ES-2024-ARTIGO.pdf) declara tempo máximo como
critério de parada; não relata teto de iterações nem parada por estagnação.
As cinco instâncias usadas naquele trabalho não são cinco sementes: foram cinco
execuções em cada instância, incluindo a Toy. As 20 repetições do lote UFES são
uma decisão deste projeto, não uma reprodução da quantidade do ERI-ES.

Há modos explícitos de controle por **iterações** (ALNS) ou **gerações** (BRKGA),
nos quais o primeiro limite atingido encerra a execução; 180 s é então um teto,
não a duração garantida. O perfil ALNS ITC base usa 360 iterações e o perfil BRKGA
base usa 30 gerações. Na CLI ALNS UFES, o padrão é temporal; a CLI ALNS ITC
usa o critério do perfil carregado. Para o BRKGA temporal, usar
`--criterio-parada tempo --tempo-max-s 180`. O ALNS UFES permite limite de
iterações sem melhoria somente no controle por iterações. Interrupção manual
preserva a melhor factível e registra execução incompleta; não substitui o orçamento.

A contagem do tempo deve permanecer explícita: o lote UFES mede apenas a busca,
enquanto o executor de comparação debita preparação e, no ALNS, construção creditada;
no BRKGA, debita também a população inicial. O ERI-ES não detalha essa contabilidade
para permitir equivalência exata com o executor atual. Validação final e persistência
podem aumentar o tempo de parede observado. Ensaios funcionais curtos e controles
congelados conservam seu orçamento próprio. Registros já coletados a 120 s ou por
iterações mantêm o orçamento efetivamente executado, sem serem rotulados como 180 s.

## Pendências para a próxima reunião

Tarefas reunidas no [registro central de pendências](PENDENCIAS.md).

### Pendências de escrita e melhoria do trabalho

Roteiro reunido no [registro central de pendências](PENDENCIAS.md#pendências-de-escrita-e-melhoria-do-trabalho).

## Percentuais das tabelas temporais UFES

Nas Tabelas 8 (ALNS) e 9 (BRKGA) do artigo, o desvio percentual da melhor FO em relação
à grade Manual é `gap_M = 100 * (FO_best - FO_manual) / FO_manual`. Como a FO é
minimizada, um valor negativo indica melhora, zero indica a mesma FO e um valor
positivo indica piora. O artigo e a dissertação compartilham as tabelas
[do ALNS de 20 sementes](../Artigo_Dissertacao/tabelas/alns_ufes_20_sementes_180s.tex)
e [do BRKGA de uma chave](../Artigo_Dissertacao/tabelas/brkga_ufes_uma_chave_180s.tex).
O percentual exige uma FO factível do método e uma referência Manual positiva.
A FO inicial da tabela do ALNS é a da grade construtiva. O BRKGA gera sua população inicial.

## Roteiro para novas rodadas ALNS

Executar os blocos abaixo em ordem. UFES e ITC usam o mesmo executor temporal, com
espaços e modelos separados. O planejamento não escolhe automaticamente tempo por
execução, chamadas do irace ou tamanho da amostra: essas decisões dependem do piloto.
Os comandos que executam algoritmos devem aguardar a conclusão da etapa anterior.
Conferir `$LASTEXITCODE` após cada comando Python/R; se diferente de zero, parar.

UFES usa `espaco_parametros="alns_ufes_11"`: os 11 parâmetros são explorados juntos,
com todos os reais lineares. `config/ufes/alns_irace_11.json` é o plano-base para
pilotos, com referência exploratória T0=50 e Tmin=0,05, 180 s e horizonte provisório
740. Cada campanha congela B, horizonte e orçamento de racing a partir de seu próprio piloto.
As quatro iniciais da amostra histórica já estão congeladas em
`outputs/ufes/solucoes_construtivas/iniciais_fo_gulosa_treino_100/construtivos/`.
São as melhores soluções factíveis de `fo_gulosa_cpp` no estudo de 100 sementes;
empates usam a menor semente. O plano registra caminho, hash e semente por instância:

| Instância | Semente de construção | FO inicial |
|---|---:|---:|
| ALG_20232 | 1035 | 1505 |
| ALG_20241 | 1086 | 195 |
| VIX_20232 | 1010 | 355 |
| VIX_20241 | 1035 | 155 |

O plano-base deixa em aberto as iniciais adicionais do treino corrente, ALG_20251
e VIX_20251, para preparação explícita compatível com a campanha. O acervo da sequência
VIX de cinco dias contém iniciais de ALG_20251 e ALG_20252 selecionadas por `fo_gulosa_cpp`,
com sementes 1052 e 1071, respectivamente. Seu `preparacao/selecao_novas.json` conserva
as duas grades e o conjunto de origem, sem transformar as testemunhas de factibilidade
em iniciais oficiais nem acrescentar VIX_20251 a uma preparação já concluída.

`manifesto.json` identifica as iniciais e `selecao.json` preserva a origem e o critério.
O custo creditado é o tempo da construção escolhida mais sua avaliação final, medidos
na Brisingr; não inclui a seleção das 100 sementes. Na sequência de cinco dias, a VIX
remediu o custo das quatro grades preservadas antes do piloto temporal. O carregador exige
tempo medido na máquina da campanha. As iniciais históricas de 20260909 ficam para reprodução.

### Sintonia do BRKGA de uma chave na VIX

A campanha a 600 s por avaliação selecionou `r02_elite002` após duas rodadas de
irace. Quatro elites e a referência foram reavaliadas com cinco sementes novas nas
seis instâncias de treino. A [ficha da configuração](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_irace_uma_chave_600s.json)
identifica os cinco valores escolhidos e as fontes da seleção na VIXNBK235659.

Com essa configuração, a coleta descritiva na VIX executou as sementes 2026120101 a
2026120105 em cada uma das 12 instâncias, com 180 s por execução. Onze instâncias
produziram grades factíveis nas cinco sementes. Em ALG_20262, as cinco buscas
esgotaram o prazo sem incumbente factível. O [recorte das 60 execuções](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_r02_5_sementes_180s.json)
documenta a Tabela 9 do artigo e a tabela de uma chave na dissertação. A Figura 3 do artigo
mostra a evolução da melhor FO nas mesmas cinco sementes. A avaliação comparativa prevista
usa 20 sementes por método na VIX.

O [perfil de 180 s](../config/ufes/irace_brkga_uma_chave_vix.json) também usa o treino corrente:
ALG_20232, ALG_20241, ALG_20251, VIX_20232, VIX_20241 e VIX_20251. A preparação
explícita preserva as quatro grades históricas aplicáveis e seleciona referências das
aulas fixas para ALG_20251 e VIX_20251: quatro construtivos × 100 sementes em cada
instância, 800 construções, com seleção por menor FO factível de `fo_gulosa_cpp` e
menor semente no empate. Não depende do plano ignorado da preparação VIX anterior.
Essas grades não integram a população. As pastas com sufixo `_treino_3x3` separam a
nova coleta das calibrações, caches e seleções anteriores. A chave de cada aula
determina sua prioridade e a escolha do candidato no decodificador. A calibração mede
na VIX o domínio de população adequado a essa representação. O orçamento é de 180 s
por execução, com duas rodadas independentes de até 900 avaliações. A seleção compara
as elites distintas e a referência em cinco sementes novas por instância de treino.
O [guia Windows](EXECUCAO_WINDOWS.md#nova-sintonia-brkga-com-uma-chave-na-vix) reúne
os comandos do BAT para conferir, executar e consultar o andamento.

Os perfis `6h`, `24h` e `semana` do terminal
`irace_brkga_api.ps1` preservam a amostra histórica de quatro instâncias e não devem
ser executados junto com a sequência atual como se fossem etapas complementares.
Um gene usa a mesma chave para prioridade e escolha do candidato; dois genes separam
essas decisões. O próximo trabalho comparativo deverá explicitar se conserva os
parâmetros ou se sintoniza cada representação separadamente.

### Sintonia de 14 dias no computador da UFES

O ALNS e o BRKGA da API C++ com uma chave por aula compartilham uma janela
de 336 h. Cada avaliação usa 180 s totais, com execução sequencial nas seis instâncias
de treino vigentes. As duas rodadas independentes de cada método permitem observar
se as configurações competitivas reaparecem com outra semente do irace.

| Método | Parâmetros sintonizados | Avaliações solicitadas por rodada | Iterações internas | Mínimo de sobreviventes | Referência reavaliada |
|---|---:|---:|---:|---:|---|
| ALNS reativo | 11 | 1.350 | 5 | 5 | `r02_elite004` da VIX, selecionada a 180 s |
| BRKGA de uma chave | 5 | 1.350 | 4 | 4 | `r02_elite002` da VIX, selecionada a 600 s |

Cada avaliação corresponde a uma configuração aplicada a uma instância com uma
semente. Com esse orçamento, o irace 4.4.3 começa a primeira iteração de cada rodada
com 38 configurações no ALNS e 28 no BRKGA, incluindo uma referência por método.
As demais iterações dependem das eliminações e do orçamento restante. Podem ocorrer
avaliações adicionais ao fechar blocos. O BRKGA explora população de 20 a 92, frações
de elite e mutantes, probabilidade de herdar da elite e tamanho da lista de candidatos
do decodificador.
O ALNS usa bloco reativo de 80 a 140 iterações e horizonte térmico de 4.757 iterações.
Essas faixas e o horizonte foram fixados antes da coleta. O computador do professor
mede somente o custo local de reproduzir as seis grades selecionadas antes de entrar
diretamente na sintonia.

A seleção de cada método reúne as elites distintas das duas rodadas e sua referência.
Cada candidata recebe as mesmas cinco sementes novas nas seis instâncias, totalizando
30 avaliações por candidata. Com 11 candidatas no ALNS e 9 no BRKGA, a projeção é de
270 h de sintonia e 30 h de seleção. Na VIX, o tempo de relógio da sintonia mais
seleção foi de 106,4 h em 2.054 avaliações do ALNS e 92,6 h em 546 do BRKGA.
Isso corresponde a 6,5 s e 10,4 s adicionais por avaliação sobre os respectivos
orçamentos de 180 s e 600 s. Se esses acréscimos se repetirem por chamada na UFES,
a projeção passa a aproximadamente 314 h (13 dias e 2 h), antes de empacotar.
A quantidade de elites, a máquina e as interrupções podem alterar o total.
O prazo acompanha a hora original de início, inclusive após interrupção. A admissão
de novas buscas termina 6 h antes do fim da janela. Uma entrega parcial identifica
as rodadas e os resultados disponíveis. A escolha de parâmetros usa dados de treino.
A avaliação final das configurações é uma etapa separada.
[Perfil e sementes](../config/ufes/irace_professor_14dias.json) ·
[Clonagem, instalação e execução no Ubuntu](IRACE_PROFESSOR.md).

### Sequência de cinco dias por método na VIX

Perfil: [`config/ufes/irace_sequencia_5dias.json`](../config/ufes/irace_sequencia_5dias.json).
Esta alternativa prepara e sintoniza os dois métodos no treino corrente.
Executar somente na **VIXNBK235659 dedicada**, em revisão commitada, com Python 3.11.9,
R 4.6.1, irace 4.4.3 e dependências do lock. O duplo clique em
[`iniciar_irace_ufes_5dias.bat`](../scripts/experimentos/iniciar_irace_ufes_5dias.bat)
é o ponto de entrada da preparação comum, do ALNS e do BRKGA API.
A preparação e a coleta científica ocorrem na VIX; desenvolvimento e testes podem ocorrer
na Brisingr. Nenhum resultado de calibração da Brisingr substitui a medição na VIX.

O treino contém ALG_20232, ALG_20241, ALG_20251, VIX_20232, VIX_20241 e VIX_20251.
As seis de teste ficam fora das buscas. O perfil usa nomes com `_treino_3x3` e sementes
próprias; não reutiliza as pastas nem a calibração da sequência preservada. A preparação
conserva as quatro iniciais selecionadas e remede seu custo exigindo a mesma grade e FO.
Em ALG_20251 e VIX_20251, executa os quatro construtivos com sementes 1001–1100 e seleciona
somente `fo_gulosa_cpp`: menor FO factível, menor semente no empate. Esse estudo
adicional precede a janela estimada de dez dias. O BRKGA usa as mesmas referências
de aulas fixas, **dois genes por aula**, sem inserir essas grades na população.

| Etapa por método | ALNS | BRKGA API |
|---|---:|---:|
| Calibração e confirmação | 36 + 12 avaliações | 48 avaliações |
| Check técnico do target | 3 avaliações | 3 avaliações |
| Duas rodadas independentes de irace | 2 × 900; 90 h nominais | 2 × 900; 90 h nominais |
| Seleção: cinco sementes novas por instância | Até 11 candidatas; 16h30 | Até 9 candidatas; 13h30 |
| Janela estimada, incluindo margem | 120 h | 120 h |

Cada chamada recebe **180 s totais contabilizados**, com uma execução por vez.
O máximo de candidatas é estimativa com os controles congelados: cinco sobreviventes
por rodada ALNS e quatro no BRKGA, mais a referência, deduplicadas. Todas as elites
finais são reavaliadas; não se descartam elites para cumprir a previsão.
`maxExperiments` limita avaliações, não tempo de relógio; o irace pode ultrapassar
o número solicitado ao completar blocos. Não há corte forçado às 120 horas.

ALNS: onze parâmetros conjuntos, B=80–140 condicionado à vazão medida e horizonte
térmico definido no piloto local, seguido de confirmação nas seis instâncias.
BRKGA API: cinco parâmetros; a calibração mede o teto admissível da população.
O racing ALNS usa `firstTest=6`, `blockSize=1`, `mu=6`, cinco iterações e cinco
sobreviventes; o BRKGA usa `firstTest=1`, `blockSize=6`, `mu=6`, quatro iterações
e quatro sobreviventes. Ambos usam `eachTest=1`, Friedman, confiança 0,95,
elitismo e `postselection=false`. As sementes de cada etapa estão no perfil,
com blocos disjuntos e verificação de colisões nos registros locais disponíveis.
Acervos não disponíveis na máquina não são certificados por essa verificação.

Na cópia recebida da VIX, o ALNS terminou as duas rodadas e selecionou
`r02_elite004` nas seis instâncias do seu treino original, incluindo ALG_20252.
As 330 reavaliações foram factíveis. A seleção permanece concluída nesse alcance.
O BRKGA concluiu as 48 execuções de calibração. A primeira rodada de racing foi
interrompida. O irace recusou a retomada porque a revisão daquela campanha usava
o mesmo arquivo para leitura e escrita. O autor encerrou essa coleta como parcial
e escolheu uma nova sintonia de uma chave. Os registros de cada etapa estão identificados
no [registro central de pendências](PENDENCIAS.md).

Uma falha técnica ou calibração insuficiente interrompe a sequência e registra o
motivo. O executor verifica rodadas completas e consulta os registros dos estudos e
matrizes ao retomar. O checkpoint e o cache da rodada BRKGA interrompida integram
o acervo da campanha de duas chaves. Pilotos ALNS completos são reutilizados por hash.
Um piloto ALNS incompleto fica preservado e ganha outra tentativa. O BRKGA só começa após a seleção ALNS
terminar. Empate fica registrado sem vencedora e não impede a sintonia independente
do BRKGA. As futuras 20/N execuções de avaliação **não são iniciadas** pelo BAT.

Pastas da nova sequência (as pastas sem sufixo pertencem ao acervo preservado):

- `outputs/ufes/alns/irace/irace_ufes_sequencia_5dias_treino_3x3/`: `fluxo.json`, `estado.json`,
  `execucao.log`, auditoria de sementes e preparação comum das iniciais.
- `outputs/ufes/alns/irace/alns_ufes_11_vix_5dias_treino_3x3/`: calibração, `sintonia/`,
  `selecao/` e `concluido.json` com a configuração escolhida ou decisão pendente.
- `outputs/ufes/brkga/irace/brkga_api_ufes_vix_5dias_treino_3x3/`: o mesmo conjunto para a API.

Em cada `selecao/`, `resumo.json` contém factibilidade, FO, tempo e ranking;
`eventos_melhoria.csv` conserva os pontos para curvas. Manifestos, coleções de registros,
Rdata, elites e logs permanecem junto aos resultados. Transferir **as três pastas inteiras**,
sem apagar os originais; campanhas são ignoradas pelo Git. Para retomar em vez de analisar,
preservar também o checkout, a `.venv` local e `.tmp/brkga_api/` na VIX.

### Primeira versão de 24 horas na VIX

Este plano conserva a amostra original de quatro instâncias. A sequência de cinco dias
usou piloto e calibração próprios para o treino ampliado de seis.

O fluxo autorizado está em `config/ufes/alns_irace_11_vix_24h.json`. Executar na
**VIXNBK235659 dedicada**, após sincronizar a revisão commitada e conferir a `.venv`
Python 3.11.9, R 4.6.1 e irace 4.4.3:

```powershell
git pull --ff-only origin main
.\scripts\experimentos\irace_ufes_vix_24h.ps1 -Etapa Conferir
.\scripts\experimentos\irace_ufes_vix_24h.ps1 -Etapa Executar -MaquinaOciosa
```

O primeiro comando de script apenas apresenta o plano. O segundo mede novamente
as quatro sementes construtivas escolhidas, exigindo exatamente as mesmas grades,
FO e componentes, e preserva os arquivos de origem. O tempo local vai para um novo
conjunto, com proveniência própria. Depois executa 24 pilotos (três perfis, quatro
instâncias, sementes 621001/621002), deriva H pela mediana local e confirma a referência
em oito execuções (621101/621102). H=3.667 serve somente ao piloto inicial da VIX.
Se a vazão não sustentar cinco segmentos com B=140, ou se a confirmação falhar,
o fluxo interrompe antes do racing; não altera automaticamente as faixas aprovadas.

O irace explora os onze parâmetros juntos e em escala linear: **360 avaliações**,
seed irace **731101**, 180 s totais por avaliação, paralelo 1 e B=80–140.
Todas as elites finais distintas e a referência são reavaliadas nas quatro instâncias
de treino com as mesmas sementes ALNS **741101, 741102 e 741103**. A coleta recusa
colisões dessas sementes com as usadas pelo racing. A seleção usa menor posto médio
por instância/semente e exige 100% de factibilidade; empate não gera novas execuções.
São dados preliminares para escolha operacional, sem avaliação das seis reservadas.

| Etapa | Avaliações | Tempo nominal |
|---|---:|---:|
| Piloto local e confirmação | 24 + 8 | 1h36 |
| Check técnico | 3 | 9 min |
| Racing | até 360 | 18 h |
| Elites e referência | até 72 | 3h36 |
| Total previsto | até 467 | 23h21 |

Restam **39 minutos de margem** para remedição das construções, processos, persistência
e demais custos. O orçamento limita chamadas; não há encerramento forçado às 24 horas.
Falhas, retomadas e suspensões podem exceder a previsão. Manter a máquina na tomada,
sem suspensão automática, sem outras cargas intensivas e sem atualizar código ou
dependências até terminar.

Todos os dados ficam em `outputs/ufes/alns/irace/alns_ufes_11_vix_24h/`:
`preparacao/` preserva iniciais, medições, pilotos completos e comprovantes;
`sintonia/` contém manifesto, checkpoints R, avaliações, elites e logs;
`selecao/` contém os registros por configuração/instância/semente, `resumo.json`
com factibilidade, FO, tempo e ranking, e `eventos_melhoria.csv`.
`fluxo.json` congela revisão, ambiente e plano. Repetir o mesmo comando retoma
na mesma revisão: etapas preparatórias concluídas são conferidas por hash e
reutilizadas; tentativas incompletas ficam preservadas em pastas separadas.
Os resultados são ignorados pelo Git: transferir a pasta completa para analisá-los
em outra máquina. Não copiar apenas ponteiros de registros.

### Evidência de calibração na Brisingr

O plano preservado é `config/ufes/alns_irace_11_brisingr.json`: **180 s totais
por avaliação, execução sequencial, B inteiro 80–140 e horizonte geométrico de 3.667
iterações**. O orçamento inclui preparação e o custo creditado da construção selecionada.
O horizonte controla a temperatura, não encerra a busca. Os onze parâmetros continuam
juntos, com reais lineares; T0=50 e Tmin=0,05 são somente a referência exploratória.

A calibração usou as quatro iniciais congeladas, sementes ALNS 611001/611002 e os perfis
referência, leve e amplo: 24 execuções, todas factíveis. A mediana foi 3.667 iterações
e o mínimo 914. O critério de cinco segmentos permite tecnicamente B até 182;
a faixa foi limitada aos 80–140 aprovados, sem ampliação automática. Nove execuções
ainda melhoraram depois dos 90 s, sustentando conservar os 180 s neste piloto.
Isso não demonstra que 180 s seja ótimo nem que orçamentos maiores sejam inúteis.

A referência com H=3.667 foi confirmada em oito execuções com sementes novas
611101/611102. Todas foram factíveis, com 2.808–3.988 iterações, mediana 3.517
e tempo contabilizado médio de 180,51 s. A referência isolada não substitui a
calibração dos três perfis. As 32 grades foram reavaliadas pelo avaliador canônico:
zero divergências de FO, componentes ou factibilidade, e alocações iniciais idênticas
às selecionadas. O carregador canônico acrescenta as referências dos professores fixos
sem modificar as alocações. Modelo, pesos, instâncias e código permaneceram constantes.

| Instância | FO inicial | FO na confirmação (mín.–máx.; 2 sementes) |
|---|---:|---:|
| ALG_20232 | 1505 | 1325–1325 |
| ALG_20241 | 195 | 120–125 |
| VIX_20232 | 355 | 130–135 |
| VIX_20241 | 155 | 30–30 |

As duas fases consumiram 95,14 minutos reais. Os registros completos, iniciais, curvas,
componentes, tempos, parâmetros, sementes e hashes estão preservados em
`outputs/ufes/alns/campanhas/piloto_calibracao_brisingr_20261115/`, nas pastas
`vazao_180s/` e `confirmacao_180s/`, cada qual com `resumo.json`, `auditoria.json`
e `preservacao.json`. Os arquivos originais dos slots foram copiados e conferidos por hash.
A revisão de código é `434dd49`; a confirmação executou o plano commitado em `56badfb`,
com a mesma assinatura de fontes. A calibração é específica da Brisingr e do paralelismo 1.
Ela não autoriza execução na revisão integrada atual nem substitui o piloto local da VIX.

O autor definiu **24 horas para a primeira versão** e **até duas semanas para a segunda**.
O dimensionamento está em `config/ufes/orcamentos_irace_11_brisingr.json`, incluindo
reavaliação de todas as elites finais e da referência no treino, checks e margem:

| Versão | Rodadas × avaliações | Racing | Seleção máxima | Checks | Margem no teto |
|---|---:|---:|---:|---:|---:|
| Primeira, 24 h | 1 × 360 | 18 h | 3,6 h | 0,15 h | 2,25 h |
| Segunda, 14 dias | 3 × 1600 | 240 h | 64 h | 0,45 h | 31,55 h |

A versão instalada do irace 4.4.3, com onze variáveis e o racing do plano, calcula
cinco iterações de racing, até cinco elites por rodada e mínimo de 300 avaliações.
A primeira proposta usa três sementes novas na seleção: até seis configurações
(cinco elites e referência) × quatro instâncias × três sementes = 72 avaliações.
Ela entrega dados preliminares, com amostra pequena e sem garantia de convergência.
A segunda usa vinte sementes novas: até dezesseis configurações × quatro × vinte
= 1.280 avaliações de seleção. A deduplicação pode reduzir o custo; não se descartam
elites para obter um vencedor conveniente. As sementes propostas constam no JSON;
conferir disjunção com o histórico antes de executar e com o racing antes da seleção.

São campanhas separadas, com sementes próprias. Não ampliar o manifesto congelado
da primeira nem reunir ambas como rodadas equivalentes. A referência calibrada comum
continua com `max_experiments` nulo e `seeds_irace` vazio: os valores pertencem ao
plano específico de cada versão, a preparar antes da execução. A calibração permanece
inalterada. A avaliação final nas seis reservadas e o estudo opcional de faixas não
entram nesses tetos. `maxExperiments` limita chamadas, não impõe um prazo rígido de relógio;
fixar e acompanhar a janela de execução. Os totais são estimativas com margem, não
garantias contra pausas ou custos extraordinários da máquina.

O piloto não executou irace nem ampliou as faixas dos operadores. O perfil `faixas`
continua disponível para perguntas específicas de sensibilidade, sem substituir o
espaço conjunto aprovado. Antes do racing, materializar a versão dimensionada, conferir
as sementes das rodadas e da seleção, e preparar o comprovante de reuso das iniciais
na revisão final conforme o roteiro abaixo.

### 1. Preparar a revisão e conferir a integração

Revisar as alterações de código e registrar a revisão científica em Git antes do piloto.
O piloto local autorizado usa a Brisingr e as quatro iniciais selecionadas; seus tempos
e sua calibração valem somente nessa máquina. Para usar a VIXNBK235659, sincronizar a
revisão e repetir as medições. Manter essa revisão e suas dependências durante
todo o fluxo. Não retomar a campanha de 740 com o código atual nem reutilizar seu
vencedor como resultado de sintonia temporal. Preservar resultados existentes.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_RSCRIPT = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
git status --short
git rev-parse HEAD
.\.venv\Scripts\python.exe --version
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Iters 2 -Parallel 2 -Check
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli auditar --problema ufes
```

O `-Check` usa três chamadas técnicas, sem racing. Seu log fica em
`.tmp/testes/ufes/alns/sanidade/atual/irace.stdout.log`; falha fica no slot `falha`.
Iniciais virtuais são resolvidas pelo manifesto local antes dos aliases de caminhos;
as verificações de referência e hash continuam obrigatórias.
Conferir exposição anterior nas duas máquinas; a auditoria alcança apenas o acervo local.

### 2. Conferir o espaço conjunto UFES

```powershell
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Conferir -Problema ufes -Metodo alns `
    -Plano config/ufes/alns_irace_11.json -LimitesTempoS 180 -Sementes 611001,611002 -Parallel 1
```

Conferir as seis instâncias de treino, sementes inéditas, configuração de referência
e custo previsto. Com `iniciais_fixas=true`, o piloto copia exatamente as iniciais do plano,
confere seus hashes e conserva sementes e custos. Arquivo ausente ou divergente é erro;
não há reconstrução automática. Os demais planos continuam com construção explícita de
diagnóstico. Pilotos de
custo, ruído e bordas confirmam as faixas; não são rodadas de irace por grupos.
O estudo de sensibilidade a 740/1480 descrito adiante pertence à configuração legada.

### 3. Medir o orçamento na máquina de execução

O exemplo usa 180 s como referência inicial, sujeita à confirmação no piloto.
O comando `Conferir` mostra o número de execuções e o custo antes de executar.
Medir com a máquina livre. Ajustar limites no treino se não houver busca suficiente,
domínio útil de B ou se as curvas ainda não permitirem escolher a duração.

```powershell
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Conferir -Problema ufes -Metodo alns `
    -Plano config/ufes/alns_irace_11.json -TempoTotalS 180 -Sementes 611001,611002 -Parallel 1 -Representativas
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Executar -Problema ufes -Metodo alns `
    -Plano config/ufes/alns_irace_11.json -TempoTotalS 180 -Sementes 611001,611002 -Parallel 1 -Representativas -MaquinaOciosa
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Resumir -Problema ufes -Metodo alns
```

Consultar `.tmp/testes/ufes/alns/desempenho/atual/resumo.json`: preparação, construção,
passos, factibilidade, curvas, custo real e recomendações por tempo/paralelismo.
No piloto isolado do novo ALNS, a pasta também conserva iniciais e registros completos;
preservar essa pasta inteira antes de reutilizar o slot quando ela fundamentar uma decisão.
O resumo identifica os arquivos e hashes. Na comparação temporal, os 180 s incluem
preparação e construção creditada; `limite_busca_s` registra o saldo destinado ao ALNS.
O resumo conserva a FO disponível no prazo e o tempo de encerramento. Uma operação
iniciada antes do limite pode terminar depois dele.
Escolher também quantidade de chamadas por rodada e sementes de seleção/final antes
de iniciar o racing e observar resultados de seleção ou teste. Três rodadas independentes
são ponto de partida; nem
10.000 chamadas nem uma razão de chamadas por parâmetro garantem suficiência.
Dimensionar a amostra final a partir da dispersão no treino; 20–30 sementes por
instância são um ponto de partida, sem promessa de significância entre instâncias.

O perfil `-Perfil Faixas` prepara os pontos de amostra 12/24/48, bordas de kappa e
regret, ruído e extremos térmicos combinados na revisão. Ele varia um fator por
configuração e mostra o custo em `Conferir`; não executa sintonia por blocos nem amplia
automaticamente os domínios do irace. Usar sementes inéditas e orçamento comum no treino.
`-Perfil Vazao` mede a referência e configurações de custo leve/amplo para calibrar
H e B. A prova de calibração confere espaço, parametrização, código, ambiente e hashes
do arquivo de parâmetros e da referência, além das instâncias e pesos.

### 4. Gerar o plano calibrado e vincular as iniciais de treino

As perguntas do terminal registram decisões baseadas no piloto; não precisam ser
respondidas antes da medição. Os exemplos reservam blocos diferentes para seleção
e final. Conferir que essas sementes não foram usadas em outros estudos nas duas
máquinas e acrescentá-las ao histórico quando necessário. Sementes de construção,
irace e ALNS são campos distintos.

```powershell
$nome = "ufes_alns_temporal_01"
$planos = "outputs/ufes/alns/irace/planos_$nome"
New-Item -ItemType Directory -Force -Path $planos | Out-Null
[double] $tempo = Read-Host "Tempo total escolhido no piloto, em segundos"
[int] $parallel = Read-Host "Paralelismo escolhido e medido no piloto"
[int] $chamadas = Read-Host "Máximo de chamadas por rodada irace"
[int] $nSelecao = Read-Host "Sementes por instância na reavaliação das elites"
[int] $nFinal = Read-Host "Sementes por instância no teste final (avaliar 20 a 30)"
if ($nSelecao -lt 2 -or $nFinal -lt 2) { throw "São necessárias várias sementes" }
$selecaoSeeds = @(641001..(641000 + $nSelecao))
$finalSeeds = @(651001..(651000 + $nFinal))
$decisao = Read-Host "Conclusão do treino e motivo para manter o espaço de parâmetros"
$justificativa = Read-Host "Justificativa do tempo, chamadas e tamanho das amostras pelo piloto"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.planejamento `
    --problema ufes --nome $nome `
    --piloto .tmp/testes/ufes/alns/desempenho/atual/resumo.json `
    --tempo-total-s $tempo --parallel $parallel --max-experiments $chamadas `
    --seeds-irace 811 821 823 --sementes-selecao $selecaoSeeds --sementes-final $finalSeeds `
    --sementes-utilizadas (20261001..20261030) (20261021..20261023) (20261101..20261103) `
    --decisao-treino $decisao --justificativa-orcamento $justificativa --saida "$planos/sintonia.json"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli iniciais "$planos/sintonia.json" `
    --pasta "outputs/ufes/solucoes_construtivas/campanhas/iniciais_$nome" `
    --saida "$planos/sintonia_iniciais.json"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli conferir "$planos/sintonia_iniciais.json"
```

O gerador conserva as iniciais fixas e os onze parâmetros UFES, substitui o domínio de B e o horizonte
térmico pela calibração e incorpora suas medições/hashes; não inventa medições.
O comando `iniciais` conserva as grades escolhidas byte a byte, publica o manifesto da
campanha e registra que houve reuso; não refaz a escolha nem executa o construtivo.
O histórico inclui o piloto e a semente técnica 1234567 do check. A coleta de elites
acrescenta todas as sementes efetivamente usadas pelo irace. A seleção usa o menor
posto médio por instância/semente, com 100% de factibilidade. **Empate no primeiro
posto interrompe a escolha**; outro bloco exige pergunta prévia de estabilidade,
sem ampliar a amostra para procurar significância. Planos gerados não são sobrescritos.

Antes do racing, repetir a referência calibrada com `-Plano` e confirmar factibilidade,
busca e trajetória. O plano já contém a medição anterior; o slot seguinte é substituível.

```powershell
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Executar -Problema ufes -Metodo alns `
    -Plano "$planos/sintonia_iniciais.json" -Sementes 611001,611002 -Parallel $parallel -MaquinaOciosa
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar "$planos/sintonia_iniciais.json"
```

Se a referência não sustentar o plano, voltar ao piloto e criar outro plano antes de
iniciar rodadas. Não modificar um manifesto congelado.

### 5. Conferir e executar as rodadas temporais

```powershell
$sintonia = "outputs/ufes/alns/irace/$nome"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli irace $sintonia --check
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli irace $sintonia --rodada 1
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli irace $sintonia --rodada 2
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli irace $sintonia --rodada 3
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli status $sintonia
```

O check temporal executa três targets reais com o orçamento escolhido; seus recibos
ficam em `verificacao_irace/`, separados das rodadas. Omitir `--rodada` executa todas
as rodadas previstas. Repetir o comando retoma a rodada interrompida na mesma revisão
e verifica hashes das concluídas. Logs ficam em `rodadas/r01/execucao.log`, etc.

### 6. Reavaliar todas as elites e congelar a escolha

```powershell
$selecaoNome = "${nome}_selecao"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli selecao $sintonia `
    --nome $selecaoNome --sementes $selecaoSeeds --saida "$planos/selecao.json"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar "$planos/selecao.json"
$selecao = "outputs/ufes/alns/irace/$selecaoNome"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli executar $selecao
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli resumir $selecao
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli final $selecao `
    --nome "${nome}_final" --sementes $finalSeeds --saida "$planos/final.json"
```

O executor exige todas as rodadas concluídas, reúne todas as elites finais e a referência
e deduplica parâmetros canônicos. O custo da seleção é configurações × quatro × sementes.
O resumo da seleção é descritivo: escolher uma configuração não demonstra superioridade.
O plano `final.json` congela a vencedora e sua origem; o arquivo de 740 iterações
`config/ufes/alns_selecionado.json` permanece separado.

### 7. Preparar o teste reservado

Concluir primeiro a auditoria de exposição descrita em
[Decisões em aberto](#decisões-em-aberto). A aprovação das entradas por hash não
substitui a declaração do autor sobre influência de resultados nas escolhas.

Criar iniciais das seis instâncias somente após congelar a escolha, medindo sua construção
na mesma máquina. Para avaliar o ganho da sintonia, gerar o controle contra a referência
**antes** de executar os dados finais. O controle usa as sementes finais predeclaradas,
ordem alternada e execução sequencial; substitui a execução isolada da vencedora.

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli iniciais "$planos/final.json" `
    --pasta "outputs/ufes/solucoes_construtivas/campanhas/iniciais_${nome}_final" `
    --saida "$planos/final_iniciais.json"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli controle-referencia "$planos/final_iniciais.json" `
    --nome "${nome}_controle" --saida "$planos/controle.json"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar "$planos/controle.json"
$controle = "outputs/ufes/alns/campanhas/${nome}_controle"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli executar $controle
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli resumir $controle
```

Relatar média, desvio, melhor/pior, factibilidade, diferenças por instância e inferência
pareada sobre as médias por instância. Não ajustar parâmetros, orçamento ou número de
sementes a partir desses resultados. Se vencedora e referência forem iguais, há uma
única configuração e nenhuma diferença a testar. A ablação reativa/uniforme é outra
pergunta; usar o fluxo próprio descrito adiante, com sementes reservadas para ela.

### 8. Repetir o fluxo para ITC

Fazer calibração própria com `-Problema itc -Metodo alns`; não reutilizar tempo, B ou
horizonte medidos para UFES. Pular apenas o estudo de sensibilidade específico da UFES.
O módulo `planejamento` recebe `--problema itc2007_cbctt` e o resumo de
`.tmp/testes/itc/alns/desempenho/atual/resumo.json`. Usar novo nome, sementes e pastas
sob `outputs/itc/`; confirmar aprovação dos dados com `--dados-aprovados` ao gerar
o plano destinado à avaliação final. O espaço padrão ITC tem seus próprios parâmetros.

Repetir iniciais, check e rodadas com o novo plano. Após gerar `selecao.json`, há uma
etapa adicional obrigatória: medir iniciais de **comp08–comp14** antes de preparar
a seleção; UFES reutiliza as do treino nesta etapa.

```powershell
# Neste bloco, $planos e $nome devem apontar para o estudo ITC.
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli iniciais "$planos/selecao.json" `
    --pasta "outputs/itc/solucoes_construtivas/campanhas/iniciais_${nome}_validacao" `
    --saida "$planos/selecao_iniciais.json"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar "$planos/selecao_iniciais.json"
```

Sintonia: comp01–comp07; seleção: comp08–comp14; final: comp15–comp21. O custo da
seleção é configurações × sete × sementes. Criar as iniciais finais só depois da
seleção. Relatar o conjunto final completo e a análise sem comp15, equivalente a comp03.
O piloto histórico ITC de 84 avaliações não substitui essa nova sintonia temporal.

## Estado e revisão científica

O protocolo é apropriado para desenvolvimento e sintonia; a evidência final ainda está
incompleta. Os registros locais da campanha `irace_ufes_4inst_10000_20260920_003026`
declaram três rodadas concluídas, com 10.000, 9.988 e 9.996 avaliações (29.984 no total)
e zero avisos de orçamento. São dados de treino, não desempenho no teste. A integridade
dos registros foi conferida junto à seleção: 960 avaliações completas e factíveis,
16 configurações × quatro instâncias × 15 sementes inéditas (20261001–20261015).
O menor posto médio é de `r03_c374` (7,35), seguido de `r02_c393` (7,4667).
`config/ufes/alns_selecionado.json` congela a primeira pelo critério predefinido;
a pequena diferença não demonstra superioridade estatística. Essa escolha vale para
740 iterações, não para um novo orçamento temporal.

| Aspecto | Avaliação e ação necessária |
|---|---|
| Modelo e factibilidade | Avaliadores canônicos, controle RNG UFES e validador oficial ITC são pontos fortes; manter validação completa de cada grade final |
| Rastreabilidade | Commit, hashes, ambiente, iniciais e sementes separados permitem reprodução sem copiar código em outputs |
| UFES | Seis instâncias de treino e seis de teste, três de cada campus em cada grupo. ALG_20252 já participou da sintonia ALNS; a auditoria das demais exposições continua pendente. |
| ITC | Partições explícitas; comp15 equivale a comp03. Relatar o conjunto completo e a análise sem comp15; só esta evita essa exposição específica |
| Sintonia UFES | ALNS selecionado a 740 iterações em quatro instâncias e a 180 s em seis na sequência VIX. A sequência BRKGA de duas chaves ficou parcial. A sintonia de uma chave a 600 s na VIX selecionou `r02_elite002` no treino corrente. |
| Contribuição reativa | Controle uniforme implementado; falta a campanha de ablação. Não atribuir ganhos à seleção reativa antes dela |
| Comparação | Registrar os custos de sintonia dos dois métodos e comparar sob tempo total comum e mesma máquina. |
| Estatística | Agregar sementes por instância para inferência entre métodos; publicar efeitos, dispersão e factibilidade, além de p-valores |
| Artigo | O texto é rascunho com resultados exploratórios. Não apresenta avaliação final nem comprovação de superioridade |

Para a comparação UFES, resta auditar as reservadas e executar a comparação e a
ablação sob protocolo congelado. A declaração
registrada no protocolo cobre as verificações históricas BRKGA e construções ali listadas.
O autor esclareceu que usou os lotes ALNS antigos para conferir dados e cálculos e que
as novas decisões seguem os protocolos atuais. ALG_20252 participou da seleção de
`r02_elite004`. Uma ou duas instâncias
sustentam estudo de caso, mas dão pouca potência para inferência entre instâncias.
Sementes adicionais não aumentam essa diversidade.

O ITC tem piloto de 84 avaliações irace e 28 de validação, sem conclusão competitiva.
O diagnóstico por iterações e sementes nas 21 instâncias, com Excel da melhor grade
por instância, usa o [executor próprio ITC](ITC2007.md#diagnóstico-de-orçamentos-com-as-iniciais-existentes).
Esse lote é exploratório e não escolhe parâmetros nas instâncias reservadas.
Na UFES, a comparação principal com o BRKGA usará o ALNS sintonizado por tempo.
A campanha de 740 iterações é desenvolvimento complementar. Pilotos de calibração e campanhas
usam a VIXNBK235659 sem MILP ou outras cargas intensivas; medições locais de brisingr
não calibram B nem população para aquela máquina. A comparação de chaves BRKGA tem
perfil local próprio autorizado, com amostra e tempos separados.

## Separação das instâncias

O conjunto corrente tem seis instâncias de treino e seis de teste: três de Alegre
e três de Vitória em cada grupo. A tabela abaixo vale para as próximas campanhas.
Cada seleção preservada conserva o conjunto, os hashes e o orçamento do seu plano;
não atualizar manifestos nem reclassificar retroativamente as avaliações.

O ALNS `r02_elite004` foi selecionado com ALG_20252 no treino. Sua avaliação nessa
instância não é independente da sintonia, mesmo com novas sementes. VIX_20251 integra
o treino corrente; a nova divisão, por si só, não elimina exposições anteriores.
As duas rodadas ALNS permanecem concluídas no seu alcance original; a troca não
exige automaticamente uma terceira rodada.

| Papel | UFES | ITC |
|---|---|---|
| Treino e escolha de parâmetros | ALG_20232, ALG_20241, ALG_20251, VIX_20232, VIX_20241, VIX_20251 | comp01 a comp07 |
| Validação | Reavaliação das elites no próprio treino | comp08 a comp14, sementes 31 e 47 |
| Teste | ALG_20252, ALG_20261, ALG_20262, VIX_20252, VIX_20261, VIX_20262 | comp15 a comp21 |
| Verificação funcional | toy_UFES | Não se aplica |

A coluna ITC coincide com `protocolo.toml`. Por decisão do autor, comp15 integra a
avaliação final mesmo sendo equivalente a comp03 sob UD2. Essa exposição ao treino fica
declarada; a comparação inclui o conjunto completo e uma análise de sensibilidade sem comp15.

As quatro instâncias da seleção a 740 iterações, ALG_20251 e VIX_20251 estão no treino.
Os hashes e a exposição conhecida de ALG_20252 estão identificados no protocolo e
no [guia de dados](../data/pacotes_instancias/README.md). Alterar bytes
invalida a aprovação e exige revisar protocolo e iniciais antes de uma campanha nova.
Não usar o conjunto reservado
para escolher intervalos, portfólio, horizonte ou configuração. `train.txt` e `test.txt`
pertencem ao cenário `alns_reativo_740` (duas instâncias); `confrontar_configuracoes.py` exige
`--instancias-de` explícito para não usá-los por engano. Repetir sementes nas mesmas
instâncias mede robustez à aleatoriedade, não generalização.

## Estudo dos construtivos UFES

Comparar os quatro construtivos com as mesmas 100 sementes (1001–1100) em cada
instância de treino. O padrão corrente abrange seis instâncias, totalizando 2.400 construções;
o estudo preservado na Brisingr com ALG_20232, ALG_20241, VIX_20232 e VIX_20241 tem
1.600 construções. A preparação preservada da sequência VIX registrou 800 construções
nas duas ALG de 2025 em `preparacao/estudo_novas/execucoes.csv`; esse acervo conserva
seu conjunto de origem. Uma coleta corrente usa nome próprio com `_treino_3x3`.
Não reunir tempos de máquinas diferentes nem apresentar esse acervo como coleta de VIX_20251.
O executor recusa instâncias
reservadas. A seed 42 só é acrescentada com `--referencia`, fica fora das estatísticas da amostra e soma quatro
construções por instância (24 no treino corrente).
Um intervalo diferente pode ser declarado com `--sementes INICIO FIM`, antes da execução.
Conferir uso anterior das sementes nas duas máquinas antes de congelar o protocolo.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe scripts/experimentos/estudo_construtivos_ufes.py --conferir
# Depois de revisar/commitar a revisão científica e preparar a máquina:
.\.venv\Scripts\python.exe scripts/experimentos/estudo_construtivos_ufes.py --executar construtivos_treino_100_treino_3x3
.\.venv\Scripts\python.exe scripts/experimentos/estudo_construtivos_ufes.py --resumir construtivos_treino_100_treino_3x3
```

`--conferir` apenas mostra a matriz, parâmetros e hashes, sem construir nem criar campanha.
A execução exige Python 3.11.9 e revisão limpa no escopo experimental. A coleta pode
rodar na Brisingr ou VIXNBK235659 livre de outras cargas, com campanhas separadas por
máquina e sem reunir seus tempos. Cada método recebe um novo `random.Random(semente)`;
isso controla a repetição, sem exigir que métodos diferentes consumam os mesmos sorteios.
A ordem dos quatro métodos gira por semente, com 25 passagens em cada posição na amostra
padrão. Elite 0,5 e explosão padrão permanecem fixas. O tempo de construção exclui a
montagem compartilhada do contexto e a persistência; a avaliação completa tem tempo separado.

As saídas ficam em `outputs/ufes/solucoes_construtivas/campanhas/<nome>/`.
`manifesto_estudo.json` congela sementes, instâncias, código, ambiente, modelo, protocolo,
pesos com conteúdo/hash e configurações. A coleção `resultados/colecao.sqlite3` conserva
grade, avaliação completa sem detalhes extensos e medidas de cada repetição; usar os
leitores canônicos de registros. `execucoes.csv` liga cada linha ao registro por identificador
relativo e hash. Retomar com o mesmo comando confere metadados e recupera linhas perdidas
a partir da coleção, sem repetir construções já salvas. Conservar a pasta inteira.

`resumo_construtivos.csv` e `resumo.md` apresentam taxa de factibilidade, faltantes,
FO média/mediana/desvio/melhor/pior entre factíveis, tempo e vitórias por semente.
`comparacoes_por_instancia.csv` usa pares da mesma semente: teste exato dos sinais para
a ordem factibilidade/faltantes/FO e Wilcoxon exato da FO somente nos pares ambos factíveis.
Holm corrige os seis pares dentro de cada instância, separadamente para cada teste.
Wilcoxon pressupõe simetria das diferenças; a análise condicional da FO não substitui
a taxa de factibilidade. Referências: [sinais](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/signtest.htm)
e [Wilcoxon](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/signrank.htm).

Postos são calculados entre os quatro métodos em cada semente, antes da média por instância.
Friedman usa instâncias como blocos; 100 sementes não viram 100 instâncias independentes.
Uma matriz incompleta produz resumo descritivo marcado como parcial, sem testes de escolha.
Ausência de evidência não demonstra equivalência. O relatório não escolhe automaticamente
um vencedor nem publica suas grades como iniciais oficiais; estas continuam na etapa de
construção canônica, após a decisão. Cem sementes estimam variabilidade, sem garantir
superioridade estatística ou bom desempenho posterior no ALNS.


## Execução UFES com a configuração do irace VIX

### Coleta provisória na Brisingr com `r02_elite004`

O [perfil da Brisingr](../config/ufes/alns_r02_brisingr.json) aplica a vencedora da
seleção de cinco dias às 12 instâncias reais. Cada instância recebe a mesma lista de
20 sementes ALNS e conserva uma inicial ao longo das 20 repetições. São 240 buscas
sequenciais, uma thread e 12 horas nominais de orçamento, além da preparação e gravação.
Os 180 s incluem a preparação de cada execução, o custo creditado da construção
na Brisingr e a busca. O horizonte de 4.757 iterações regula o resfriamento.

Abrir o PowerShell na raiz do repositório para conferir o perfil e o ambiente.

```powershell
$rodarAlns = ".\scripts\experimentos\rodar_alns_pos_irace.ps1"
& $rodarAlns -Perfil r02-brisingr -Etapa Conferir
```

Com a Brisingr livre, executar a preparação das 12 iniciais e aguardar sua conclusão.

```powershell
& $rodarAlns -Perfil r02-brisingr -Etapa Preparar -MaquinaOciosa
```

A preparação reproduz e remede localmente as seis grades do treino original da
seleção, incluindo ALG_20252. Para VIX_20251, hoje no treino, o estudo dos quatro
construtivos usa as sementes 1001–1100 e seleciona a menor FO factível de
`fo_gulosa_cpp`, com desempate pela menor semente. Nas outras cinco instâncias
reservadas, a semente de construção é 42 e a inicial é a melhor grade factível
do portfólio construtivo. A preparação registra origem, semente e custo por instância.

Iniciar as buscas somente após a preparação. O mesmo comando retoma tarefas
pendentes na mesma revisão. Manter a máquina ligada, sem suspensão e sem outra
carga intensiva durante a coleta.

```powershell
& $rodarAlns -Perfil r02-brisingr -Etapa Executar -MaquinaOciosa
```

Em outra janela do PowerShell na raiz, a etapa `Status` mostra a contagem de tarefas.

```powershell
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Perfil r02-brisingr -Etapa Status
```

A pasta `outputs/ufes/alns/campanhas/alns_r02_elite004_brisingr_20sementes/`
guarda manifesto, registros e, ao concluir, `resumo.csv` e `resumo.json`. A coleta
é descritiva. O relatório identifica o treino corrente e a exposição de ALG_20252
à seleção do ALNS. A futura comparação com o BRKGA exige nova medição de construção
e execução na VIX, com pasta e registros próprios.

O [recorte das 20 sementes](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/ufes_r02_20_sementes_180s.json)
fundamenta a Tabela 8 e a Figura 2 do artigo. As 240 buscas produziram grades
factíveis. As estatísticas de FO usam a incumbente observada até o prazo de cada
execução. Em VIX_20262, semente 184613006, a hibernação elevou o tempo contabilizado
a 25.715,09 s. O recorte registra 181,65 s como estimativa provisória para essa execução,
pela média dos tempos contabilizados das outras 19 sementes da instância. A FO
observada de 445 integra o cálculo das 20 sementes.

### Coleta de dez instâncias com `r01_elite004`

`config/ufes/alns_pos_irace.json` congela `r01_elite004`, escolhida na seleção do
irace VIX a 180 s, com procedência em
`outputs/acervo/ufes/derivados/alns_vix_24h/selecionados/`. O manifesto e o resumo da
seleção são cópias integrais verificadas por hash. O horizonte térmico de 4.943 iterações
é mantido como parâmetro da configuração, sem recalibrá-lo na Brisingr e sem usá-lo como
critério de parada. Essa aplicação local não é uma calibração temporal para outra máquina.

A coleta usa somente essa configuração: dez instâncias reais × 20 sementes ALNS inéditas
(2026113001–2026113020), 180 s totais por execução, uma thread e execução sequencial na
Brisingr. São 200 execuções, cerca de 10 h nominais mais preparação e persistência.
A Toy fica nos testes. Não compara com a configuração antiga nem executa novo irace.
O perfil opcional `5h` usa dez sementes próprias (2026113101–2026113110) nas mesmas dez
instâncias, totalizando 100 execuções e 5 h nominais, mais preparação e gravação. Não é
um prazo rígido de cinco horas. Mantém parâmetros, orçamento individual e construção;
salva em `alns_pos_irace_vix_180s_brisingr_5h/`, separado do perfil padrão `20sementes`.
Para a coleta menor, acrescentar `-Perfil 5h` em todas as etapas, inclusive `Status`:

```powershell
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Perfil 5h -Etapa Conferir
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Perfil 5h -Etapa Completo -MaquinaOciosa
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Perfil 5h -Etapa Status
```

As quatro instâncias de treino e as seis de avaliação permanecem identificadas; a etapa
`execucao_congelada` produz estatísticas descritivas, sem ranking de configurações.
A auditoria de influência das exposições antigas continua pendente: esta coleta não
declara independência das seis reservadas nem pode ser usada para escolher parâmetros.

`Preparar` remede as quatro sementes construtivas selecionadas no treino, exigindo as
mesmas grades e componentes; para as seis restantes, constrói uma inicial por instância
com o portfólio construtivo canônico (quatro métodos, semente 42), escolhendo a melhor
factível dessa execução, sem escolher entre sementes. O custo dos quatro métodos é somado.
Registra máquina,
revisão, tempo, hashes e manifestos. Inicial incompleta interrompe antes de qualquer ALNS;
não há reconstrução implícita no executor. O custo de construção e a preparação reduzem
o saldo disponível dos 180 s, como no target temporal. Iniciais históricas são preservadas.

No checkout preparado e commitado da Brisingr:

```powershell
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Etapa Conferir
# Quando a máquina estiver livre: prepara as iniciais e executa as 200 buscas.
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Etapa Completo -MaquinaOciosa
# Em outro terminal:
.\scripts\experimentos\rodar_alns_pos_irace.ps1 -Etapa Status
```

As etapas `Preparar` e `Executar` também podem ser chamadas separadamente, ambas com
`-MaquinaOciosa`. `Conferir` é o padrão e não executa construções ou ALNS. Repetir `Completo`
retoma a mesma revisão, iniciais e tarefas concluídas; tentativas interrompidas ficam
preservadas. Não atualizar código/dependências durante a coleta. A execução BRKGA na VIX
usa seu checkout e não deve receber atualizações enquanto estiver em andamento.

Saída: `outputs/ufes/alns/campanhas/alns_pos_irace_vix_180s_brisingr/`, com manifestos,
iniciais, registros por execução, logs e, após conclusão, `resumo.json` e `resumo.csv`
(média, desvio, melhor, pior e contagem de factíveis). `Resumir` exige a matriz completa.

A coleta histórica completa do perfil `5h` reúne 100 execuções factíveis,
dez sementes por instância, configuração `r01_elite004` e 180 s totais na Brisingr.
O recorte [ufes_10_sementes_180s.json](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/ufes_10_sementes_180s.json)
registra estatísticas, sementes, parâmetros, ambiente, hashes e os identificadores
dos 100 registros canônicos. A FO é a melhor factível disponível no prazo, DP é amostral
e o recorte registra `gap_C` em relação à inicial. Esse perfil preserva as quatro
instâncias da sintonia de 24 h e as seis adicionais da coleta.

### Resultados temporais apresentados nos dois textos

O protocolo da comparação principal prevê 20 execuções por instância e método na VIX.
As curvas do artigo usam os registros de melhoria até 180 s nas 12 instâncias. A Figura 2
usa as 20 sementes do ALNS da Tabela 8 na Brisingr. A Figura 3 usa as cinco sementes
do BRKGA da Tabela 9 na VIX. Cada painel identifica quantas execuções encontraram grade
factível. A média e a faixa mínimo–máximo usam as mesmas sementes desde a primeira FO
disponível para todas elas até o limite. A nota de cada tabela identifica a amostra.
A tabela de parâmetros BRKGA apresenta `r02_elite002`, de uma chave, selecionada
no treino a 600 s.
A tabela de parâmetros ALNS apresenta os onze domínios e os valores de
`r02_elite004`. O [perfil da coleta](../config/ufes/alns_r02_brisingr.json)
identifica a seleção na VIX por hash, o período reativo de 93 iterações,
as temperaturas absolutas e o horizonte térmico de 4.757 iterações.
O treino dessa seleção abrangeu as quatro instâncias de 2023/2 e 2024/1 dos
dois campi e os dois semestres de Alegre de 2025. No protocolo atual, o treino
inclui 2025/1 dos dois campi e o teste contém ALG_20252, com exposição prévia.
As diferenças de máquina, de esforço de sintonia e de número de sementes limitam a
comparação entre os métodos.

O artigo separa a evidência exploratória disponível da análise confirmatória, cujos campos
pendentes identificam a procedência da nova coleta, a ablação, a comparação dos métodos e
os componentes e diagnósticos efetivamente disponíveis. A ablação mede a retirada da
adaptação da configuração reativa congelada; a comparação com BRKGA avalia os métodos
completos após sintonia própria. Essas perguntas não são intercambiáveis. A dispersão do
ALNS é condicionada à inicial fixa, e os ganhos contra a referência institucional
reconstruída medem penalidades do modelo, sem comprovar aceitação dos coordenadores.

Antes de preencher esses campos, conferir revisão, máquina, entradas, pesos, iniciais,
representação BRKGA, sementes, orçamento e integridade da matriz. Resultados de irace e
reavaliação no treino permanecem seleção interna. A conclusão da avaliação final depende
da etapa executada e da auditoria de exposição; novas sementes não eliminam eventual
influência anterior das instâncias reservadas. O resumo e a conclusão só recebem direção,
magnitude e alcance dos contrastes depois de sua análise, sem pressupor vantagem reativa
ou superioridade de um método. As tabelas exploratórias conservam seus números e limites.

O inventário do pacote histórico `alns_legado_r03_c374.zip` registra os parâmetros
antigos, os 60 registros de `r03_c374` na seleção de 740 iterações, os 73 registros
disponíveis do lote de 1.480 e o recorte histórico de 68 execuções completas. Inclui registros
canônicos materializados e inventário de hashes; não depende de ponteiros externos e
não substitui os originais. A procedência está em
`outputs/acervo/ufes/derivados/alns_legado_r03_c374/origem.json`. A disponibilidade do
pacote deve ser conferida no checkout que o conserva antes de tentar reproduzir o recorte.

## Diagnóstico de estagnação no treino UFES

`config/ufes/diagnostico_alns.toml` fixa quatro instâncias, três sementes inéditas,
740 iterações e controles reativa/uniforme: 24 execuções sequenciais pareadas, com
ordem alternada. Usa `alns_selecionado.json` e as iniciais existentes, sem reconstrução.
É diagnóstico exploratório por iterações; a ablação confirmatória exige campanha própria
com tempo total comum. Não usar as seis instâncias reservadas nesse diagnóstico.

```powershell
$env:PYTHONHASHSEED = "0"; $env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m timetable.experiments.diagnostico_alns conferir
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria diagnostico_alns --finalidade diagnostico -- python -m timetable.experiments.diagnostico_alns executar --saida "{saida}"
.\.venv\Scripts\python.exe -m timetable.experiments.diagnostico_alns resumir --saida .tmp/testes/ufes/alns/diagnostico/atual
```

O único resultado é `resumo.json`: componentes da FO, melhorias, candidatas parciais,
aceitações, destruições sem remoção, estagnação, usos/probabilidades dos operadores,
parâmetros, ambiente e hashes. Faltantes das candidatas são conferidos contra os
contadores canônicos; uma incumbente completa não implica candidatas completas.
Interrupção mantém `completo=false`. O slot é substituível e não é evidência final.
Empates não provam defeito na vizinhança nem ausência de efeito da penalidade.
Só calcular distância a ótimo com referência certificada para os mesmos pesos e fixações.

### Lote legado UFES com 20 sementes

`scripts/experimentos/executar_alns_ufes.py` conserva o protocolo de `r03_c374`:
doze instâncias reais no protocolo corrente, 20 sementes por instância
(20261201–20261220 por padrão), totalizando 240 execuções, e
180 s de **busca**, sem teto de iterações ou parada por estagnação. O horizonte 740
serve somente para o cronograma térmico histórico, calculado com a FO da inicial.
O plano registra taxa e piso efetivos, `razao_declinio=None` na execução e a razão
original em `cronograma_original`. Atingir Tmin não encerra a busca.

Esse lote não é sintonia temporal nem o roteiro da próxima campanha científica.
Os conjuntos padrão de setembro e `iniciais_ufes_20261109` não correspondem aos
bytes das instâncias reais atuais e não incluem as duas ALG de 2025.
`--dir-iniciais CAMINHO` exige um conjunto
explícito, completo, factível, com manifesto, hashes e semente de construção 42;
não reconstrói nem aceita divergências. Auditar também o uso anterior das sementes.

```powershell
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --help
# Leitura de uma campanha existente, usando seu nome real:
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --resumir NOME_DA_CAMPANHA
```

As saídas e os leitores estão em [outputs](../outputs/README.md#consultar-um-resultado).
O plano exige revisão experimental limpa e a mesma máquina nas retomadas; o lote
legado foi previsto para Brisingr, sem reunir seus tempos aos da VIXNBK235659.
Tentativas incompletas são preservadas e refeitas desde a inicial com a mesma semente;
nunca escolher a melhor tentativa. O prazo é cooperativo, com excesso registrado.

Os lotes `ufes_20_sementes_1480`, `ufes_20_sementes_180s` e
`ufes_20_sementes_180s_20261109` conservam seus planos e versões de entrada. Consultar
ou reproduzir no checkout histórico; não retomá-los com código ou dados atuais.
Não converter resultados antigos em execuções do protocolo novo nem usar observações
das reservadas para escolher parâmetros ou orçamento.

### Referência Manual e comparação com ALNS

A reconstrução está concluída para as seis VIX atuais: 456 aulas, sem violações hard,
com valores e comandos em [referencia_ufes](../outputs/ufes/referencia_ufes/README.md).
Os dois textos acadêmicos consomem `resultados/valores_manual.tex` gerado nesse processo.
Não há confirmação individual de sala pendente: o autor autorizou escolher recursos
admissíveis pela factibilidade, priorizando os locais publicados.

Manual e ALNS usam as mesmas entradas, pesos e avaliador; a atribuição de salas não
relaxa restrições exclusivas do Manual. A coleta `alns_pos_irace_vix_180s_brisingr_5h`
tem entradas, pesos e assinatura do modelo compatíveis com esse Manual nas seis VIX,
conferidos no recorte da tabela de resultados temporais ALNS. Os resultados ALNS antigos têm outros hashes
e permanecem apenas como registro histórico. Manual é um valor fixo por
instância, não uma nova observação a cada semente do ALNS. Alegre continua sem
reconstrução completa por falta de grades institucionais.

### Consulta visual UFES em Excel

Para inspecionar uma grade de cada uma das doze instâncias reais atuais e da Toy,
dar dois cliques em `scripts/experimentos/iniciar_consulta_excel_ufes.bat`.
O script usa `r03_c374`, semente ALNS 42, 180 segundos de busca por instância e
o cronograma térmico original de 740, calculado com a FO da nova inicial. A busca
soma 39 minutos, além da construção, carga e exportação. É consulta exploratória
autorizada pelo autor, inclusive nas seis reservadas; não serve para selecionar
parâmetros, operadores ou orçamento, nem como avaliação final do artigo/dissertação.

Antes das buscas, o executor constrói e salva explicitamente novas iniciais com os
quatro construtivos e semente 42, registra seu manifesto e exige completude e
factibilidade canônicas ao carregá-las. Não reutiliza iniciais históricas incompatíveis
nem altera as de produção. Pode usar o checkout local com alterações pendentes,
registradas por assinatura; mudanças de fontes ou entradas durante o lote interrompem
a consulta. Não retoma nem cria campanha científica.

```powershell
$env:PYTHONHASHSEED = "0"; $env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe scripts/experimentos/consulta_excel_ufes.py --conferir
.\.venv\Scripts\python.exe scripts/experimentos/consulta_excel_ufes.py
```

Os treze Excel ficam em `outputs/ufes/alns/testes/atual/excel/`, um por instância.
O exportador canônico reconstrói e revalida cada solução antes de publicar a planilha.
`resumo.csv` registra FO inicial/final por componente, factibilidade, faltantes, aulas
alteradas, sementes, tempo e passos executados. A pasta contém também iniciais, hashes,
parâmetros efetivos e registros canônicos. Falhas ficam em `testes/falha/`; uma nova
execução substitui o slot de consulta. A entrega é local. Uma cópia no Drive depende
de autorização explícita do autor para os arquivos e o destino.

### Comparar orçamentos UFES com sementes pareadas

O executor `scripts/experimentos/avaliar_orcamentos.py` aceita o JSON selecionado
por irace com `--parametros-selecionados`. Nesse modo, admite somente instâncias
de treino e recusa sementes usadas na seleção. Ele valida as iniciais existentes
antes de abrir o slot; não reconstrói nem modifica o conjunto de produção.

O lote abaixo realiza 48 execuções sequenciais: quatro instâncias, três sementes e
quatro orçamentos. Mantém os parâmetros da seleção UFES, originalmente feita a 740
iterações, e varia o horizonte solicitado. `max_iters_sem_melhoria` é ajustado para
orçamento + 1, impedindo uma parada antecipada por estagnação. O resfriamento é
recalculado para cada horizonte, mantendo a razão final/inicial de temperatura;
as execuções maiores não são continuações nem prefixos idênticos das menores.
É uma comparação exploratória por iterações, sem igualdade de tempo entre orçamentos.
Executar depois de terminar outros lotes, sem modificar fontes durante a execução.

```powershell
$env:PYTHONHASHSEED = "0"; $env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe scripts/experimentos/avaliar_orcamentos.py `
    --instancias data/instances/ufes/ALG_20232.txt data/instances/ufes/ALG_20241.txt `
        data/instances/ufes/VIX_20232.txt data/instances/ufes/VIX_20241.txt `
    --parametros-selecionados config/ufes/alns_selecionado.json `
    --orcamentos 360 720 1440 2880 --sementes 101 211 307 --teto-s 2400 `
    --excel-melhores `
    --exportar-zip outputs/acervo/ufes/derivados/orcamentos_360_720_1440_2880_s101_211_307.zip
```

Acrescentar `--conferir` valida a matriz e as iniciais sem executar buscas.
As saídas ficam em `.tmp/testes/ufes/alns/desempenho/atual/`: `execucoes.csv` contém
cada repetição, componentes, factibilidade, orçamento e tempos; `resumo.csv` contém
média, desvio amostral (n−1), melhor e pior FO por instância/orçamento;
`comparacoes_pareadas.csv` contém as diferenças entre orçamentos, pareadas pela mesma
instância, inicial e semente. Diferença de FO é FO do orçamento maior menos FO do menor:
negativa significa melhora; o tempo adicional é calculado na mesma direção.
Não somar FOs brutas de instâncias com escalas diferentes para escolher orçamento.

Com `--excel-melhores`, o lote completo exporta somente uma planilha por instância,
selecionando a menor FO factível entre todos os orçamentos e sementes. Empates usam
o menor orçamento e, depois, a menor semente. Revalida a grade salva com o avaliador
canônico, sem executar novamente o ALNS. Em `excel/`, os nomes identificam orçamento
e semente (`ALNS_<instancia>_i<iteracoes>_s<semente>.xlsx`); as quatro abas UFES são
Salas, Curriculos, Professores e Análise FO. `melhores_por_instancia.csv` registra
FO, orçamento, semente, execução, tempo ALNS, hash da inicial e caminho/hash do Excel.
Essa escolha serve à inspeção visual; as comparações continuam usando todas as sementes.
O tempo de exportação não entra no tempo ALNS dos registros. Os Excel e o índice das
melhores também ficam no ZIP. Lotes parciais não exportam uma melhor de matriz incompleta.

O plano registra parâmetros, hashes, ambiente, iniciais e escopo exploratório.
Os CSVs resumidos só são publicados com a matriz completa, factível e com orçamento
cumprido. Três sementes são uma verificação preliminar, sem conclusão estatística.
O ZIP preserva a coleção completa e as tabelas fora do slot substituível; recusa nome
existente antes de executar. Interrupção conserva o último lote concluído em `atual/`
e arquiva o novo lote parcial de `falha/`, identificado como incompleto.

### Operadores nas execuções preservadas da seleção

`scripts/analises/analisar_operadores_ufes.py` lê as 960 execuções canônicas, confere
usos, aceites, crédito compartilhado e probabilidades, e descreve separadamente as
60 execuções de `r03_c374` e as 60 da referência. Não executa buscas. Gera relatório
HTML, figuras, dados e hashes em `derivadas/operadores/` da seleção:

```powershell
.\.venv\Scripts\python.exe scripts/analises/analisar_operadores_ufes.py
```

Por instância, a taxa é a soma das melhorias dividida pela soma dos usos nas 15 sementes;
o resumo dá peso igual às quatro instâncias. `melhorias` conta reduções aceitas da
pontuação corrente, e não novos melhores globais. O par recebe crédito nos dois
operadores. Probabilidade final descreve só a última janela completa (596–680 na
selecionada), não toda a execução. O ganho positivo acumulado não é ganho líquido.

Na selecionada, `greedy_repair` teve 1.708 usos, 61 aceitações e zero melhorias;
na referência, 1.649 usos, 54 aceitações e zero melhorias. Os demais 26 operadores
participaram de melhorias em cada instância, agregando as sementes. Isso prioriza
investigar greedy em ablação no treino; não autoriza inferir benefício de sua remoção.
As trajetórias e os tempos por operador não estão nos registros compactos históricos:
não atribuir novos melhores globais a pares nem calcular eficiência por segundo a
partir desses resumos. O perfil diagnóstico preserva as séries, mas a persistência
de tempos separados por operador exigiria instrumentação adicional e regressão.

### Ruído, penalidade e 1480 iterações

A seção `estudo` desse TOML define 96 execuções no treino: oito controles × quatro
instâncias × três sementes novas (20261101–20261103). A referência é `r03_c374` a 740;
alterar separadamente ruído para 0, 0,001 ou 0,005 e penalidade para 1000 ou 5000.
Não reduzir os dez parâmetros antes de examinar FO, candidatas parciais, aceitação,
distribuições dos operadores e trajetória. Três sementes são piloto de sensibilidade.

Dois controles ampliam o orçamento para 1480. O primeiro conserva a taxa e o piso
térmico de 740, isolando a duração; o segundo recalcula a taxa para 1480, alterando
também o resfriamento. Ambos partem da mesma inicial, sem continuação de arquivo
interrompido. A ordem dos oito controles é rotacionada por bloco instância/semente.
As diferenças pareadas são descritivas; não escolhem automaticamente uma configuração.

Executar na VIXNBK235659, depois de revisar e commitar o código, em janela sem outras
cargas intensivas. `--maquina-livre` registra essa condição; não detecta nem encerra
programas alheios. O executor recusa máquina diferente e mudanças em código ou entradas.

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.diagnostico_alns conferir-estudo
.\.venv\Scripts\python.exe -m timetable.experiments.diagnostico_alns estudar --maquina-livre --saida outputs/ufes/alns/campanhas/sensibilidade_ruido_penalidade_1480
```

Catálogo e estado controlam a matriz; `resumo.json` conserva os parâmetros comuns,
controles, hashes, componentes, métricas das candidatas e melhorias temporizadas.
Não copia código nem guarda grades ou trajetória integral. Uma execução incompleta
não permite concluir a comparação; não sobrescrever a saída existente.

Manter as quatro instâncias no racing. Uma amostra menor exige `instancias_sintonia`
igual às instâncias executadas e `justificativa_amostragem` declarada antes da execução;
o diagnóstico não retira VIX automaticamente.

## Reprodução do cenário UFES de 740 iterações

As seções de teste, piloto, campanha e reavaliação abaixo documentam o executor
histórico, não o fluxo dos onze parâmetros. A seleção já está concluída; esses
comandos não autorizam repeti-la com as entradas atuais.

O cenário de reprodução é `alns_reativo_740_4inst`, com dez parâmetros e 740 iterações
por avaliação, teto de segurança de 2.400 s e `max_iters_sem_melhoria=741` (desativado).
Não há parâmetros condicionais: as 10 declarações são exercitadas conforme os operadores escolhidos.
`selecao_reativa_b` fica em 80 a 140 (5 a 9 atualizações úteis). O custo devolvido ao
irace está em [modelo](MODELO_E_ALGORITMO.md#alns).

Racing: `train_4inst.txt` com seis blocos das quatro instâncias, `blockSize=4`,
`firstTest=3`, `mu=12` (primeiro teste após 12 avaliações por configuração),
`sampleInstances=1`, Friedman, elitismo e pós-seleção ligados, `deterministic=0`,
`capping=0`, `nbIterations`, `nbConfigurations` e `minNbSurvival` automáticos, teste
automático de elites desligado (`testNbElites=0`, `testIterationElites=0`), seis processos
por padrão. No irace 4.4.3, `elitist_init_instances` reordena avaliações antigas nas corridas
seguintes: não presumir três avaliações de cada instância nos 12 primeiros casos de toda
corrida, nem balanceamento por instância em cada eliminação.

Plano em `[campanha]` do `protocolo.toml`: três rodadas de 10.000 avaliações, reserva de
até 3.000 para seleção (não gasta automaticamente) e 15 sementes de reavaliação por
instância. São aproximadamente 1000 avaliações por parâmetro por rodada, por divisão
aritmética, sem garantia de suficiência. Pilotos têm orçamento separado.

Outros cenários: `alns_reativo_1480` (uso futuro explícito, B de 80 a 290),
`alns_reativo_740` (protocolo de `irace_final_vix_01`) e `alns_proposto` (nove parâmetros,
usado só por `smoke_toy`).

## Teste curto do irace

Integração com o cenário de reprodução, sem racing (deve terminar com `Check successful`):

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Iters 2 -Parallel 2 -Check
```

Racing pequeno com ALNS real na Toy, em cópia temporária com inicial compatível:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py `
    --categoria irace --finalidade diagnostico -- python -m pytest -q `
    tests/experiments/test_irace_colecao.py::test_racing_real_grava_tres_arquivos_e_resumos_verificaveis
```

O teste exige R/irace e confere conclusão, elites, zero cortes de orçamento e correspondência
entre Rdata e SQLite. Usa `smoke_toy`, orçamento de 300 avaliações, duas iterações ALNS por
chamada, quatro workers e semente irace 2001; não avalia qualidade. A preparação ocorre na
cópia de teste: a inicial histórica de produção não é substituída pela da Toy corrente.
`-TempoMaxS` é por chamada ALNS, não por rodada. `piloto_racing.ps1` usa runner sintético,
sem ALNS, só para estudar o racing. Para consultar uma tentativa existente, usar
`scripts/analises/consultar_irace.py PASTA_DA_TENTATIVA`.

## Piloto de parâmetros

12 configurações (referência mais 11 sorteadas), cinco sementes pareadas e as quatro
instâncias de treino: 240 avaliações a 740 iterações, construção em semente 42. As sementes
padrão são 20260910 a 20260914.

```powershell
$nomePiloto = "piloto_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --nome $nomePiloto --configs 12 --sementes 5 --parallel 4 --preparar
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --executar "outputs/ufes/alns/campanhas/$nomePiloto"
$pastaPiloto = .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py --localizar $nomePiloto
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --resumir $pastaPiloto
```

O plano registra commit, hashes das entradas/iniciais, parâmetros, sementes e ambiente. Falhas são
investigadas, nunca tratadas como observação completa. `--teste` é ensaio descartável na Toy.

## Piloto de racing

O mínimo medido no irace 4.4.3 com estes blocos é 960 avaliações; o piloto usa 1.200.

```powershell
# Técnico, descartável, 20 iterações (não escolhe parâmetros):
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Teste `
    -MaxExperiments 1200 -Iters 20 -Parallel 4 -Seed 6001
```

Para julgar qualidade: campanha nomeada com `-Rodadas 1 -MaxExperiments 1200 -Iters 740
-Seed 6001 -Preparar`; depois repetir sem `-Preparar`. Examinar eliminações, factibilidade,
orçamento e desempenho por instância antes da campanha. Mudanças posteriores exigem nome novo.

## Campanha

Preparar sem iniciar a busca:

```powershell
$nomeCampanha = "irace_740_4inst_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Campanha $nomeCampanha `
    -Rodadas 3 -Seed 2001 -Iters 740 -TempoMaxS 2400 -Parallel 4 `
    -MaxExperiments 10000 -Preparar
if ($LASTEXITCODE -ne 0) { throw "Falha na preparação da campanha." }
```

Executar as três rodadas em sequência:

```powershell
foreach ($rodada in 1..3) {
    .\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Campanha $nomeCampanha `
        -Rodadas 3 -Rodada $rodada -Seed (2000 + $rodada) `
        -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 10000
    if ($LASTEXITCODE -ne 0) { throw "Falha na rodada $rodada. Preserve os logs." }
    $pastaCampanha = .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py `
        --localizar $nomeCampanha
    $pastaRodada = "$pastaCampanha/rodada_{0:D2}" -f $rodada
    $resultado = .\.venv\Scripts\python.exe scripts/analises/consultar_irace.py $pastaRodada | ConvertFrom-Json
    if ($null -eq $resultado.avisos_orcamento -or $resultado.avisos_orcamento -ne 0) {
        throw "Rodada $rodada com avisos ou resumo incompleto."
    }
}
```

Os valores da preparação devem se repetir nas rodadas; mudar código, ambiente ou protocolo
exige campanha nova. O executor exige código, tuning, pesos, entradas e lock commitados e
usa o checkout limpo da revisão declarada; nenhum commit ou cópia de código é criado.
Não rodar rodadas simultâneas sem dimensionar a concorrência. As três rodadas compartilham
as quatro iniciais e diferem na semente do configurador: não são três sementes ALNS de
avaliação final. Cada rodada guarda log, metadados, `irace.Rdata`, resumos de todas as
avaliações e a melhor grade elegível por instância; uma pasta de rodada não é sobrescrita.

Retomar uma rodada que falhou (a tentativa seguinte fica em `rodada_01/tentativa_02/`):

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Campanha $nomeCampanha `
    -Rodadas 3 -Rodada 1 -Seed 2001 -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 10000 `
    -Recuperar "$pastaCampanha/rodada_01/irace.Rdata"
```

`-Recuperar auto` não é aceito. Conferir processos após queda abrupta antes de tratar
`em_uso.lock`. Retomar não cria réplica independente. No Bash, as variáveis equivalentes
(`TT_IRACE_CAMPANHA`, `TT_IRACE_RODADA`, `TT_IRACE_SEED`, `TT_IRACE_RECUPERAR` etc.)
estão em `run_irace.sh`.

## Reavaliação das elites e escolha

### Seleção conjunta das rodadas UFES

`tuning/irace/bin/selecionar_elites.py` reúne todas as elites finais das rodadas concluídas
do cenário `alns_reativo_740_4inst` e a referência histórica. Deduplica valores idênticos,
preservando todas as origens e identificadores como `r01_c336`. A finalidade é `sintonia`,
com alcance `validacao_no_treino`, em `outputs/ufes/alns/irace/<nome>/`.

O executor é congelado no commit da preparação; o solver, parâmetros fixos, pesos e entradas
vêm do commit do racing. Atualizações do checkout não mudam esses dois commits. As iniciais
compartilhadas são carregadas pelos hashes esperados, sem reconstrução ou cópias por campanha.
`--conferir` valida fontes, Rdata, ambiente, sementes e iniciais com o avaliador histórico,
sem criar campanha nem executar ALNS. A preparação exige o executor commitado e o checkout
limpo no escopo experimental. Python e dependências devem corresponder ao manifesto do racing.

Na raiz do outro computador, depois de sincronizar o código:

```powershell
git pull --ff-only
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_RSCRIPT = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
$campanha = "irace_ufes_4inst_10000_20260920_003026"
$nome = "selecao_irace_10000_bloco01"
$plano = "outputs/ufes/alns/irace/$nome"

.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --conferir $campanha
if ($LASTEXITCODE -ne 0) { throw "Corrigir a verificação antes de preparar." }
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --preparar $campanha `
    --nome $nome --sementes 15 --semente-base 20261001 --parallel 4
if ($LASTEXITCODE -ne 0) { throw "A preparação não foi concluída." }
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --executar $plano
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --resumir $plano
```

O nome da campanha é localizado tanto no layout atual quanto nos layouts históricos
conhecidos; também se aceita o caminho explícito. Campanhas ignoradas pelo Git não vêm com
`git pull`: manter a campanha original no computador de execução ou transferi-la inteira.
As iniciais de produção estão no Git. Preparar o checkout do solver histórico antes da execução.
A prévia calcula candidatas deduplicadas × instâncias × sementes; conferir o total
antes da execução, sem presumir um número fixo de elites. Sementes irace 3001–3003 são distintas das
sementes ALNS usadas nessa seleção. `--excluir-sementes PLANO` pode ser repetido para excluir
também sementes de pilotos anteriores. A reserva do segundo bloco passa pela mesma checagem.

Uma interrupção encerra os workers antes de liberar a campanha. Repetir `--executar` só
executa tarefas sem registro; não repete resultados válidos. Registros incompletos ou
infactíveis são preservados e impedem continuação automática até investigação. Após queda
abrupta, não remover `em_uso.lock` sem conferir os processos. Falhas deixam diagnóstico
em `falhas.log`; uma execução bem-sucedida não gera um log por avaliação.

`resumo.json` contém média, desvio, mediana, extremos, componentes e tempo por configuração
e instância, além das diferenças pareadas contra a referência. O ranking só aparece quando
toda a matriz está válida: ranks com empates por par instância-semente, agregados com peso
igual por instância. Não há média única de FOs brutas nem aplicação automática da vencedora.
A frequência de primeiro lugar em 1.000 reamostragens dos blocos de sementes mede estabilidade
descritiva no treino; não é p-valor, probabilidade de superioridade ou evidência de generalização.
Os testes confirmatórios pareados e a inspeção dos efeitos continuam necessários na análise.

A seleção atual está concluída; não executar outro bloco agora. A escolha de `r03_c374`
é operacional e condicionada aos dados que a selecionaram. Esses dados não demonstram
superioridade da vencedora; a confirmação usa configuração congelada e dados reservados
([Cawley e Talbot](https://www.jmlr.org/papers/v11/cawley10a.html)).

Um bloco adicional só responde a pergunta concreta de estabilidade, declarada em
`--pergunta-estabilidade` antes da execução, mantendo candidatas e protocolo. Rever
vizinhança, resfriamento ou regime temporal exige nova sintonia. Conferir também a
exposição das sementes reservadas a pilotos antes de reutilizá-las. Não alterar planos antigos.

### Retorno observado do orçamento UFES

`scripts/analises/analisar_orcamento_irace.py` cruza os Rdata, logs e registros canônicos
das três rodadas de 10.000 avaliações com a reavaliação conjunta das finalistas. Não
executa ALNS nem altera campanhas. Gera figuras, dados, relatório HTML e hashes em
`derivadas/retorno_orcamento/` da campanha preservada:

```powershell
.\.venv\Scripts\python.exe scripts/analises/analisar_orcamento_irace.py `
    --rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
```

As três rodadas consumiram 29.984 avaliações e 109,30 horas de parede. Os últimos novos
mínimos individuais surgiram até os lotes de avaliações 4.512, 8.178 e 6.272; as melhores
finalistas de cada rodada na reavaliação começaram a ser testadas depois, nos lotes
6.009, 8.919 e 6.430. Estagnação dos mínimos não determina estagnação da sintonia.
As horas dos lotes são aproximadas; contagens e horários de fechamento são verificáveis.

A terceira rodada acrescentou 35,25 horas e reduziu o posto médio de 7,4667 para 7,35.
Na reavaliação pareada, as médias de FO mudaram −0,333 nas três primeiras instâncias
e +0,667 em VIX_20241. O retorno marginal observado é pequeno e não uniforme; não
comprova saturação nem justifica ampliar automaticamente o orçamento. Postos mantêm
o mesmo conjunto de 16 concorrentes. A curva retrospectiva das finalistas usa qualidade
medida posteriormente e não estima o resultado de interromper o racing naquele ponto.
Também não se equiparam mais reinícios a prolongar uma rodada, nem um prefixo de 10.000
avaliações a uma corrida planejada com orçamento menor. O custo de reavaliação é separado.
Qualquer estudo adicional de orçamento usa o treino corrente de seis instâncias e não
usa as reservadas para decidir orçamento; o protocolo temporal exige sintonia própria.

### Reavaliação de uma rodada com checkout equivalente

`tuning/irace/bin/reavaliar_elites.py` reavalia as elites finais e a referência com
**15 sementes ALNS novas por instância de treino**, iguais para todas. Lê do Rdata as
instâncias usadas no racing, exclui sementes já reservadas e não usa instâncias de teste.
Custo: $(\text{elites}+1)\times\text{instâncias}\times 15$; com cinco elites, 360 execuções UFES
por rodada (630 no ITC, com sete instâncias).

```powershell
$rodada = "outputs/ufes/alns/irace/NOME_DA_CAMPANHA/rodada_01"
.\.venv\Scripts\python.exe tuning/irace/bin/reavaliar_elites.py --preparar `
    --rodada $rodada --nome reavaliacao_elites_15 --sementes 15 --parallel 4
```

Depois, `--executar CAMINHO_DO_PLANO` e `--resumir CAMINHO_DO_PLANO`. Com piloto anterior,
`--piloto CAMINHO` exclui suas sementes; colisão exige outra `--semente-base`. No resumo,
`diferenca_media` é FO da elite menos FO da referência, pareada por instância e semente
(negativo favorece a elite); `n_pares` deve ser 15 e `completo` verdadeiro. Não somar FOs de
instâncias diferentes numa média única.

Escolher a configuração só com treino e validação, por critério declarado antes de ver o
teste. `tuning/irace/bin/extrair_melhor.R` e `tuning/irace/aplicar_config.py` materializam a
escolha (CSV, TOML aplicado e `.origem.json`); o conversor recusa sobrescrita.

## Avaliação final

Comparar a configuração escolhida com referências identificadas: o `default.txt`
histórico usa $\rho=0{,}0476$; a CLI UFES atual usa T0=50 e Tmin=0,05 absolutos,
com taxa derivada do horizonte. O controle legado com taxa 0,97 é outra configuração.
Construção fixa em semente 42, sementes ALNS novas e pareadas, 20 a 30 repetições como ponto
de partida (ajustar à variância e ao efeito relevante), mesmo orçamento, hardware e instâncias.

Relatório por instância: média, desvio, melhor e pior, mediana, FO por componente,
factibilidade, orçamento efetivo e tempo. Declarar α=0,05 e famílias de comparações
antes do teste. Significância com teste pareado não paramétrico
(Wilcoxon signed-rank para dois métodos; Friedman com pós-teste para vários). Gap contra
limite inferior ou melhor valor conhecido quando existir: no ITC há valores publicados; na
UFES depende do bound do MILP (CPLEX ou HiGHS) ou de limitante próprio. Separar custo
de sintonia, de construção e de execução; não misturar tempos de máquinas diferentes.

## Estudos opcionais

Fatorial destrutivo × reparo: `(16*11+1)*2*5 = 1770` execuções com duas instâncias e cinco
sementes. Efeito de destrutivo é a média da linha menos a média geral, dentro de cada bloco
instância/semente; não estima a contribuição marginal no portfólio reativo. Se for usado
para escolher o portfólio, fazê-lo no treino antes da sintonia.

```powershell
$saida = "outputs/ufes/alns/campanhas/fatorial_treino_novo"
.\.venv\Scripts\python.exe scripts/experimentos/sensibilidade_operadores.py --modo triagem --iters 740 `
    --seeds 42 43 44 45 46 --processos 4 --saida $saida --somente-planejar
.\.venv\Scripts\python.exe scripts/experimentos/sensibilidade_operadores.py `
    --executar-manifesto "$saida/manifesto.json"
```

`scripts/experimentos/estudo_reprodutivel.py` oferece `--modo perfil` e `--modo orcamentos`
(`--iters 200 740 1500`, `--workers`). Esses scripts exigem saída nova e iniciais salvas.

## Decisões em aberto

Tarefas reunidas no [registro central de pendências](PENDENCIAS.md).

### BRKGA: coleta exploratória nas seis instâncias reservadas na Brisingr

O acervo histórico do BRKGA de duas chaves reúne o
[recorte de 180 s](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_ufes_180s.json)
nas quatro instâncias de treino da época e o
[recorte de 40 s](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_ufes_40s.json)
nas outras seis. Os oito resultados do primeiro recorte foram revalidados pelo avaliador
canônico. Os dois recortes conservam sementes, parâmetros, hashes e recibos.

O [perfil congelado](../config/ufes/brkga_pos_irace.json) aplica a primeira elite
`cfg3` do irace API às instâncias ALG_20261, ALG_20262, VIX_20251, VIX_20252,
VIX_20261 e VIX_20262. São duas sementes distintas (`2026123101` e `2026123102`)
por instância, 180 s totais por execução e paralelismo 1: **12 execuções e 36 minutos
nominais**, além de preparação e consolidação. A configuração conserva população 20,
elite 0,3061, mutantes 0,105, herança elite 0,6875 e lista de candidatos de tamanho 2,
com API C++, decodificador Python determinístico e dois genes por aula.

As referências de fixações vêm da preparação preservada da coleção
`outputs/ufes/alns/campanhas/alns_pos_irace_vix_180s_brisingr_5h/`.
Os caminhos, sementes construtivas e hashes estão congelados no perfil. O BRKGA
não recebe essas grades como população e não debita tempos históricos do ALNS;
seu executor mede a própria preparação dentro dos 180 s. Não há reconstrução
implícita nem reavaliação para escolher parâmetros nas seis instâncias.
As partições permanecem preservadas; a coleta é descritiva, sem declaração de
independência histórica, e não substitui a campanha completa abaixo.

Na raiz do checkout preparado, com `.venv` Python 3.11.9 e a DLL já compilada:

```powershell
.\scripts\experimentos\rodar_brkga_faltantes.ps1 -Etapa Conferir
.\scripts\experimentos\rodar_brkga_faltantes.ps1 -Etapa Completo -MaquinaOciosa
```

Para uma janela de aproximadamente dez minutos, usar o perfil `10min`:

```powershell
.\scripts\experimentos\rodar_brkga_faltantes.ps1 -Perfil 10min -Etapa Completo -MaquinaOciosa
```

Esse perfil mantém as seis instâncias, duas sementes e `cfg3`, mas limita cada
execução a **40 s totais**: oito minutos nominais e cerca de dois minutos de margem
para conferência, processos e consolidação; a duração de parede não é garantida.
Usa sementes `2026123201` e `2026123202` e a coleção separada
`brkga_api_cfg3_brisingr_faltantes_2sementes_40s`. Esse perfil concluiu 12 execuções.
Dez produziram solução factível, e as duas tentativas em ALG_20262 ficaram sem
incumbente factível. A [tabela exploratória](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_ufes_40s.json)
identifica essas linhas com seu orçamento de 40 s.
Acrescentar `-Perfil 10min` também em `Conferir`, `Status`, `Executar` e `Resumir`
para consultar ou retomar essa coleção. O perfil padrão continua sendo `180s`.

Para executar somente ALG_20262 com duas sementes adicionais a 40 s, mantendo
`cfg3`, API C++ e dois genes:

```powershell
.\scripts\experimentos\rodar_brkga_faltantes.ps1 -Perfil ALG_20262_40s -Etapa Completo -MaquinaOciosa
```

São duas execuções sequenciais (80 s nominais, além de conferência e consolidação),
com sementes `2026123301` e `2026123302`, na coleção separada
`brkga_api_cfg3_brisingr_alg_20262_adicional_40s`. Esse perfil registra no manifesto
e no resumo que o pedido ocorreu após as duas tentativas anteriores sem solução
factível. A análise deve preservar esses insucessos e distinguir a coleta adicional;
não substituir retrospectivamente as sementes anteriores nem repetir até sucesso
como se fosse uma amostra fixada de antemão. A factibilidade em 40 s não é garantida.

`Conferir` valida revisão commitada, máquina, entradas, pesos, referências,
compilação e sementes sem iniciar buscas. `Completo` prepara, executa e consolida.
`Status` consulta o progresso; `Resumir` regenera JSON/CSV após todas as tarefas.
Repetir `Completo` retoma somente pendências com a mesma revisão e manifesto.
Os dados ficam em
`outputs/ufes/brkga/campanhas/brkga_api_cfg3_brisingr_faltantes_2sementes/`,
separados da coleta das quatro instâncias de treino. Não alterar código ou
dependências durante a execução. Os resultados são consolidados pelo avaliador
canônico e apenas as execuções factíveis entram nas estatísticas da FO.

### Avaliação comparativa do BRKGA com 20 sementes

Na **VIXNBK235659**, o [perfil comparativo](../config/ufes/comparacao_vix_24h.json)
aplica o ALNS `r02_elite004` e o BRKGA `r02_elite002` (API C++, uma chave por aula).
O ALNS foi selecionado a 180 s e o BRKGA a 600 s. A comparação mede as duas configurações
congeladas a 180 s. As 20 sementes de busca comuns (314027001 a 314027020)
nas 12 instâncias geram 240 pares e 480 execuções
sequenciais. Cada método dispõe de **180 s totais por execução**. Isso soma 24 h nominais
de orçamento. Reserve tempo adicional de relógio para preparação, verificações e persistência.
Em cada instância, o ALNS começa dez pares e o BRKGA começa os outros dez.

Na VIX, use a revisão commitada da campanha, com Git, a `.venv` Python 3.11.9,
`requirements-lock.txt` instalado e g++ disponível. As entradas, receitas e as duas
configurações selecionadas acompanham o repositório. Mantenha a máquina ligada à tomada
e dedicada à coleta. O [BAT](../scripts/experimentos/comparacao_ufes_vix_24h.bat) chama
o Python do repositório diretamente. A partir da raiz, no Prompt ou no PowerShell:

```bat
.\scripts\experimentos\comparacao_ufes_vix_24h.bat conferir
.\scripts\experimentos\comparacao_ufes_vix_24h.bat executar
```

`conferir` é somente leitura. Na VIX confere o ambiente e, antes de preparar, procura
colisões de sementes nos históricos locais. `executar` prepara a campanha no primeiro uso
e, em uma retomada, confere a identidade dos registros já concluídos. Para medir as iniciais
e congelar o manifesto em momento separado, use `preparar`. As [receitas das 12 grades](../config/ufes/referencias_vix_24h.json)
identificam sementes e construtivos escolhidos previamente. A VIX reproduz cada grade,
confere o hash das alocações e mede o custo dos construtivos usados. O ALNS debita esse
custo local a cada busca. O BRKGA recebe a mesma referência das aulas fixas e gera a
população inicial dentro dos seus 180 s. A compilação da campanha usa `.tmp/brkga_api_vix_24h/`.

Em outra janela, consulte o progresso:

```bat
.\scripts\experimentos\comparacao_ufes_vix_24h.bat status
```

Uma interrupção se retoma repetindo `executar` na mesma revisão e ambiente. Guarde as
duas pastas `outputs/ufes/{alns,brkga}/campanhas/comparacao_alns_brkga_vix_24h/`.
A pasta ALNS reúne o manifesto conjunto, a preparação, a ordem dos pares e os
derivados `execucoes.csv`, `resumo.csv` e `resumo.json`. Cada braço conserva suas
tentativas e registros canônicos. A consolidação automática reavalia cada grade publicada
e calcula estatísticas a partir da FO factível disponível até 180 s. A taxa de
factibilidade considera as 20 tentativas por instância. Sem grade no prazo, a FO fica
vazia. O resumo compara as médias por instância nas seis reservadas e repete a análise
nas cinco que restam ao excluir ALG_20252, já exposta à seleção do ALNS. Aplica Wilcoxon
quando os dois métodos têm FO factível em todas as execuções do grupo. Para repetir a
consolidação ou gerar um ZIP local das duas pastas:

```bat
.\scripts\experimentos\comparacao_ufes_vix_24h.bat consolidar
.\scripts\experimentos\comparacao_ufes_vix_24h.bat empacotar
```

O arquivo de transferência é `outputs/ufes/alns/campanhas/comparacao_alns_brkga_vix_24h.zip`.
A sintonia de 14 dias do professor tem revisão publicada, comandos e destinos próprios.

## Campanhas comparáveis de ALNS e BRKGA

A sintonia UFES com brkgaAPI, dois genes e 180 s totais possui
[perfis de 6 horas, 24 horas e uma semana](BRKGA_E_CPLEX.md#sintonia-da-api-6-horas-24-horas-e-uma-semana).
O terminal faz calibração preservada no treino, congela motor/compilação e usa o executor
temporal comum. Os perfis limitam chamadas do target, não o relógio da campanha; a seleção
de elites é separada. Não iniciar na mesma máquina enquanto a campanha ALNS estiver ativa.

A comparação com API C++ possui [perfil próprio de uma e duas chaves](BRKGA_E_CPLEX.md#comparação-de-uma-e-duas-chaves-com-a-api):
20 sementes, 180 s totais, quatro instâncias de treino e `cfg3` fixa nos dois braços.
São 160 buscas (8 h nominais), com sementes e pastas separadas para Brisingr e VIX.
O executor reutiliza as quatro referências selecionadas de `iniciais_fo_gulosa_treino_100`
e não inicia buscas na etapa de conferência. A configuração foi selecionada com duas
chaves; o estudo isola a representação sob parâmetros fixos, sem nova sintonia.

A comparação de uma ou duas chaves com motor Python no BRKGA UFES tem
[protocolo e comandos próprios](BRKGA_E_CPLEX.md#comparação-ufes-de-uma-ou-duas-chaves-por-aula),
com os hashes atuais das quatro instâncias de treino, referências novas de semente 42,
30 sementes de busca e orçamento de 180 s por braço. O menu PowerShell seleciona um perfil
para a primeira coleta na Brisingr ou outro para a VIXNBK235659, com sementes e campanhas
separadas; os tempos das máquinas não são reunidos. A conferência é somente leitura;
construir referências, congelar a campanha e executar a matriz são etapas explícitas.
Esse estudo da representação não usa as seis instâncias reservadas nem substitui a sintonia
temporal ou a comparação entre ALNS e BRKGA.
O padrão operacional UFES é uma chave por aula, por escolha do autor. Os estudos e
planos congelados conservam suas representações explícitas. O
[resultado revisado do piloto local](BRKGA_E_CPLEX.md#resultado-revisado-e-escolha-da-representação)
permanece restrito às condições daquele estudo Python:
As duas variantes obtiveram 100% de factibilidade e duas chaves apresentaram menor FO
média nas quatro instâncias, com reduções de 4,46% a 16,87% aos 120 s.

A entrada `python -m timetable.experiments.comparacao.cli` atende UFES/ITC e
ALNS/BRKGA. Ela cria planos, executa matrizes, retoma tentativas, coordena rodadas irace,
coleta elites e gera resumos e curvas. A seleção UFES em iterações continua
usando `selecionar_elites.py`: seus resultados e o horizonte de 740 iterações não são
convertidos em uma campanha temporal.

### Protocolo antes da execução

1. **Auditar dados e definir partições.** `auditar` lê as entradas sem modificá-las.
   O plano ITC usa comp01–07 para treino, comp08–14 para validação e comp15–21
   para avaliação, conforme decisão do autor. A equivalência UD2 entre comp03 e comp15
   é conferida pelo parser, ignorando nomes de salas, e registrada em
   `equivalencias_declaradas`. O relatório principal conserva comp15 e informa a exposição
   ao treino; apresenta também uma análise sem ela. Outros pares equivalentes são recusados.
   Na UFES, seis instâncias são treino e seis são teste reservado aprovado por hash.
   Retirar uma instância já observada do treino não a transforma em teste independente.
2. **Preparar iniciais explícitas.** ALNS carrega a inicial salva e validada. BRKGA-UFES
   recebe a referência das fixações, que não vira indivíduo; BRKGA-ITC dispensa inicial.
   Informar a semente de construção separadamente das sementes do algoritmo e do irace.
3. **Medir piloto no treino.** Escolher o tempo por execução, o horizonte do resfriamento,
   os domínios e o paralelismo antes da sintonia. Um orçamento que não paga a preparação
   e a construção é recusado. Medir sem concorrer com outra campanha na mesma máquina.
   Os modelos JSON deixam o orçamento em aberto, em vez de pressupor uma medição.
4. **Sintonizar separadamente cada combinação.** `max_experiments` limita chamadas do
   target por rodada; `seeds_irace` determina as rodadas independentes. Não é obrigatório
   realizar dez rodadas: distinguir repetições da sintonia de sementes do solver.
   Declarar `firstTest`, `blockSize`, `eachTest`, `mu`, `confidence`, `elitist`,
   `postselection` e `testType` no plano. Capping e seleção posterior interna estão
   desativados; as avaliações têm limite de tempo individual.
5. **Reavaliar elites com sementes inéditas.** Todas as elites finais são deduplicadas pelos
   parâmetros efetivos e reunidas à referência. O comando `selecao` produz um novo plano
   com validação ITC ou treino UFES (`escopo_selecao="treino"`), preservando o teste final.
   Reavaliar no treino permanece seleção interna, sem inferência confirmatória.
6. **Congelar e avaliar.** `final` exige seleção completa e vencedor factível sem empate
   no primeiro posto. Produz um plano com uma configuração por método, novas sementes
   e instâncias reservadas. Aprovar os dados explicitamente; executar sequencialmente,
   com mesma máquina, revisão, orçamento, instâncias e sementes nos dois métodos.
   Não usar resultados finais para ajustar parâmetros.
7. **Comparar.** `comparar` exige matrizes completas. Publica factibilidade, média,
   mediana, desvio, extremos, IC bootstrap descritivo e curvas da melhor factível por
   tempo. Iterações ALNS e gerações BRKGA permanecem grandezas distintas.

### Orçamento temporal

O modo temporal mantém o resfriamento geométrico. Na UFES `alns_ufes_11`, a taxa
é `(Tmin/T0)^(1/H)`, com `H=horizonte_resfriamento_iteracoes`. O caminho legado
UFES e o modelo ITC mantêm sua parametrização relativa por `razao_declinio`;
atingir esse horizonte não encerra o modo temporal, que continua com o piso térmico.
Isso é diferente do protocolo histórico que encerra em 740 iterações.

O orçamento é `tempo_total_s`: preparação da execução + construção creditada + busca.
No ALNS, credita-se o tempo registrado da inicial; na UFES, a soma dos construtivos
executados para escolher a inicial, não só o vencedor. No BRKGA, a busca inclui a população
inicial. A referência das fixações é entrada do problema, não uma construção de população.
A avaliação final exige declarar que o tempo da construção foi medido na mesma máquina.
Iniciais antigas sem essa procedência precisam ser preparadas novamente para comparação
temporal final; não editar seus metadados para aceitação.

No ALNS UFES com orçamento total, o executor e a busca usam o mesmo prazo monotônico,
calculado a partir do início da execução e do custo creditado dos construtivos. A curva
inclui cada melhoria factível cuja avaliação e cópia terminaram antes desse prazo.
O número de iterações conta os registros completos da trajetória. Se o prazo interrompe
uma tentativa já iniciada, o registro identifica sua etapa e o crédito aos operadores.
[Leitura do registro do ALNS](MODELO_E_ALGORITMO.md#registro-e-interrupção)

A construção é creditada, não executada novamente a cada semente: os resultados do ALNS
são condicionados à inicial escolhida. O tempo de encerramento/validação e eventual
operação já iniciada pode exceder o limite; o tempo realizado é registrado. Não atribuir
qualidade obtida depois do limite à curva naquele limite. Persistência e inicialização
do interpretador não integram o orçamento algorítmico.

O target devolve a FO da melhor factível; sem incumbente factível, devolve custo de seleção
`1e12`, separado da FO publicada. Falha técnica ou interrupção aborta a avaliação e não
recebe esse custo. O ranking interno ordena factibilidade antes de FO. Médias de FO com
falhas são explicitamente condicionadas às execuções factíveis; a inferência entre métodos
é recusada se a matriz tiver execuções inviáveis.

### Comandos

Executar na revisão que contém esta infraestrutura, com o ambiente Python/R do projeto:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_RSCRIPT = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"

.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli auditar --problema itc2007_cbctt
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli auditar --problema ufes
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli modelo --problema itc2007_cbctt --metodo brkga --saida plano.json
# Preencher orçamento, entradas, partições, etapa e sementes em plano.json.
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli conferir plano.json
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar plano.json
```

`preparar` imprime a pasta congelada. Usar essa pasta nos comandos seguintes:

```powershell
# Exemplo de pasta; usar o nome efetivamente preparado.
$pasta = "outputs/itc/brkga/campanhas/piloto_itc2007_cbctt_brkga"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli executar $pasta
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli status $pasta
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli resumir $pasta

# Separadamente, preparar um plano com etapa="sintonia".
# Substituir pelo caminho impresso ao prepará-lo:
$pastaSintonia = "outputs/itc/brkga/irace/NOME_DA_SINTONIA"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli irace $pastaSintonia
# Após completar todas as rodadas, gerar o plano da seleção:
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli selecao $pastaSintonia --nome selecao_nova --sementes 4001 4002 4003 --saida selecao.json
```

Três sementes no comando são exemplo de sintaxe, não quantidade recomendada para conclusão.
O número final depende da dispersão e do custo medidos no piloto. Para acrescentar sementes
ou orçamento, criar outro plano; o manifesto congelado não é editável.

Campanhas preservadas exigem código e entradas commitados. O desenvolvimento e os testes
devem ser revisados antes de registrar a revisão científica; não criar commit apenas para
contornar a proteção de campanha. Retomadas importam a revisão original e conferem entradas
e ambiente. Cada tentativa ocupa diretório próprio; conclusão verificada é reutilizada e
tentativa falha permanece como diagnóstico.

### Espaço opcional uniforme/reativa UFES

Para uma sintonia nova, criar um plano com o espaço separado:

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli modelo --problema ufes --metodo alns --espaco-parametros alns_ufes_selecao --saida plano_alns.json
```

O plano declara `espaco_parametros="alns_ufes_selecao"`; δ e B só aparecem na variante
reativa. O irace usa `NA` nos campos inativos do CSV. Esse espaço é separado tanto
da reprodução de dez parâmetros quanto da sintonia conjunta `alns_ufes_11`.
Escolher a melhor variante não mede sua contribuição marginal:
a ablação mantém todos os demais fatores iguais. Probabilidades fixas não uniformes
exigem hipótese e distribuição definidas no treino; não integram o controle mínimo.

### Inferência e referências

A comparação agrega as sementes por instância antes dos testes entre métodos. Para dois
métodos, usa Wilcoxon pareado por troca de sinais dos postos, exato até 20 diferenças
não nulas; para amostras maiores, Monte Carlo com semente declarada. Para vários métodos,
usa a estatística de postos de Friedman com distribuição por permutação e comparações
pareadas com Holm. A validade do Wilcoxon pressupõe simetria das diferenças sob a hipótese
nula. Poucas instâncias limitam a potência; muitas sementes não resolvem essa limitação.

`config/itc2007/cb_ctt/referencias_publicadas.json` contém LB/UB históricos da Tabela 13 de
[Ceschia, Di Gaspero e Schaerf](https://doi.org/10.1016/j.ejor.2022.07.011).
Não certifica recordes atuais nem equivalência de hardware/tempo. Preserva a discrepância
publicada entre comp03/comp15, em vez de corrigir silenciosamente a fonte.
O comando `referencias RESUMO_JSON REGISTRO_JSON --saida GAP_JSON` calcula diferenças e
gaps; referência zero gera diferença absoluta, sem divisão por zero.
Fontes mais recentes devem ser acrescentadas com variante, data, tipo do valor e contexto
experimental verificados. Um melhor valor conhecido não é prova de ótimo.

`comparar PASTA_ALNS PASTA_BRKGA --saida DIRETORIO` produz JSON, CSV e gráficos SVG/PNG por
instância. A comparação entre métodos mede tempo na mesma máquina; comparação com a
literatura precisa também considerar o protocolo/calibrador de tempo da publicação.


### Piloto de orçamento na máquina de execução

`scripts/experimentos/pilotos_comparacao.ps1` mede os métodos escolhidos apenas no treino.
`-Metodo alns|brkga|ambos` seleciona a matriz; o padrão é `ambos`. `-Plano` repete a
referência calibrada e herda seu orçamento, horizonte e paralelismo quando não informados.
Usa o Python 3.11.9 da `.venv`; em um worktree, localiza a `.venv` no checkout principal.
R e irace não são necessários nesta etapa. A conferência é somente leitura.
Executar quando a máquina estiver livre da campanha anterior.

O padrão de uma semente e 180 s é inspeção preliminar. A calibração exige treino completo,
várias sementes e perfis representativos. Experimentar limites e paralelismo por matriz,
sem pressupor 10.000 avaliações nem converter estimativas em duração medida. O ALNS
credita construção e preparação; BRKGA inclui população inicial. Se não restar busca,
a execução para com diagnóstico.

```powershell
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Conferir

# Planejar limites/perfis e conferir o custo antes de executar na VIXNBK235659.
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Conferir -Problema ufes `
    -LimitesTempoS 180 -Sementes 101,211 -Representativas -Parallel 1,2
# Substituir Conferir por Executar e acrescentar -MaquinaOciosa na janela reservada.
# Repetir para -Problema itc; a comparação final continua sequencial.
```

`-Instancias` restringe a inspeção preliminar ao treino, mas um subconjunto não habilita
calibração. `-Horizonte` testa um horizonte térmico declarado. `-MaquinaOciosa` registra
ausência de outras cargas intensivas; não detecta nem encerra programas alheios.

Com `iniciais_fixas=true`, o script valida e copia as quatro iniciais do plano, conservando
hashes e sementes; nos demais planos, prepara iniciais de diagnóstico com semente 42.
Não altera as iniciais de produção. Os resultados ficam em
`.tmp/testes/<itc|ufes>/alns/desempenho/atual/`, com ambos os métodos na mesma pasta:
no modo agregado, `resumo.json` e metadados do gerenciador. O resumo conserva medidas
agregadas, eventos FO por tempo, memória e recomendações. O ALNS UFES isolado no
espaço `alns_ufes_11` conserva também iniciais e registros diagnósticos completos,
conforme [armazenamento](../outputs/README.md#registros); não descartar esses arquivos
quando sustentarem decisões. Nos demais perfis, auxiliares próprios são removidos após
conferência de hashes e leitura dos registros canônicos.
O gerenciador mantém a última conclusão e a última falha; uma nova conclusão substitui
o slot anterior. Os caminhos impressos durante a execução usam `em_execucao` e passam
a `atual` ao concluir.

Esse fluxo é diagnóstico descartável e admite código ainda em revisão. Não produz
campanha científica preservada nem seleciona parâmetros. Registra os hashes das fontes,
entradas e ambiente; uma mudança durante o piloto invalida a conclusão. Campanhas
preservadas continuam exigindo revisão commitada. Não editar código enquanto o piloto roda.

A leitura verifica factibilidade, preparação/construção, passos completos, avaliações
BRKGA e última melhoria. Marcos de 25%, 50% e 100% são prefixos da mesma execução.
O piloto mede decodificação, avaliação, população inicial e gerações completas; valores
censurados ou sem evolução suficiente não sustentam domínio de população.

Depois de escolher orçamento e paralelismo, congelar medições pertinentes no plano atual:

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.piloto calibrar --plano plano_alns.json --saida .tmp/testes/ufes/alns/desempenho/atual
# Repetir para plano_brkga.json antes de substituir o slot.
```

A calibração contém domínio, horizonte, critério, ambiente, hashes e medições-base;
resume as medições do piloto agregado; no novo ALNS UFES, conservar também a coleção
e as iniciais diagnósticas usadas como evidência. Mudanças de código, entradas, máquina,
orçamento ou paralelismo exigem nova medição. Confirmar a referência com o plano
calibrado (`--plano` no módulo do piloto) antes do racing. Regras e margens de B e
população estão no [espaço de busca](espaco_de_busca.md#11-domínios-para-campanhas-temporais-comparáveis).


Na VIXNBK235659, sincronizar o repositório antes do piloto e usar sua `.venv`.
Não copiar código ao iniciar execuções, nem editar código enquanto elas rodam.
Não misturar tempos de máquinas diferentes.

### Limites da inferência e do tempo

Com quatro diferenças não nulas, o menor p bilateral exato de Wilcoxon é 2/2⁴=0,125;
com cinco, 0,0625. Portanto não esperar significância a 5% entre instâncias nesses
tamanhos, mesmo com muitas sementes. Reportar diferenças por instância e magnitude
dos ganhos. Sem justificativa de simetria, considerar teste de sinais e manter seu
limite de potência. Sementes iguais identificam pares operacionais, mas não garantem
correlação entre algoritmos que consomem RNG de formas diferentes.

Congelar quantidade de sementes e regra de parada; adicionar blocos após observar um
p-valor não preserva automaticamente uma análise confirmatória. Várias comparações
pedem correção de Holm. As curvas em muitos marcos são descrição, não testes repetidos
sem correção. O IC bootstrap implementado descreve sementes da instância observada.

O orçamento temporal admite encerramento de operação já iniciada. Ranking e custo irace
usam a melhor FO factível disponível até o prazo, com preparação e construção incluídas.
Registram também FO ao encerrar, tempo realizado e excesso de tempo; componentes são
omitidos no resumo quando pertencem a uma melhoria posterior ao prazo. A grade final e
sua avaliação permanecem no registro canônico. Não antecipar melhorias nas curvas.

### Execução pareada e ablação

Cada método requer sintonia temporal própria e seleção com sementes inéditas antes de
gerar seu plano `final`. Na UFES, `escopo_selecao="treino"` reavalia elites nas
instâncias de treino do plano (seis na sequência VIX de cinco dias). As seis reservadas
permanecem excluídas da seleção. No ITC, selecionar na validação.
Construir iniciais na máquina da comparação e declarar esse custo; valores históricos de
outra máquina não servem para o tempo total. Congelar as quantidades de sementes antes de rodar.
`iniciais` constrói o conjunto explicitamente e grava um comprovante de ambiente, revisão,
hashes, sementes e custo. O plano resultante aponta para as iniciais e esse comprovante;
preencher somente `maquina_construcao` não autoriza crédito temporal do ALNS.

```powershell
# Repetir a medição para as instâncias da etapa, preservando o conjunto compartilhado.
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli iniciais plano_alns.json --pasta outputs/ufes/solucoes_construtivas/campanhas/iniciais_temporais --saida plano_alns_iniciais.json
# Pastas dos manifestos finais já preparados, com mesmo tempo, máquina e sementes.
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli executar-comparacao PASTA_ALNS PASTA_BRKGA
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli comparar PASTA_ALNS PASTA_BRKGA --saida comparacao

# final_alns.json é o plano gerado por "final"; usar sementes novas para a ablação.
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli ablacao final_alns.json --nome ablacao_ufes --sementes 7001 7002 7003 --saida ablacao.json
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli conferir ablacao.json
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar ablacao.json
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli executar PASTA_ABLACAO
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli resumir PASTA_ABLACAO
```

As três sementes exemplificam a sintaxe. `executar-comparacao` alterna a ordem dos métodos
por bloco instância/semente, sem concorrência, e conserva a ordem para retomadas. Não
certifica retroativamente resultados produzidos antes dessa ordem. A ablação usa uma
única matriz com dois controles, seleção congelada de origem e orçamento comum. Seu
resumo traz diferenças pareadas, dispersão e inferência agregada por instância; não
sintoniza novamente o controle, pois mede o efeito de retirar adaptação da configuração reativa.

A origem da ablação precisa ser reativa. Uma vencedora uniforme no espaço categórico
não define δ e B da reativa; selecionar uma configuração reativa no treino antes desse estudo.

Bases metodológicas: [Demšar](https://jmlr.org/papers/v7/demsar06a.html), para comparações
entre conjuntos; [irace](https://mlopez-ibanez.github.io/irace/), para configuração em
instâncias de treino. O survey de [Ceschia et al.](https://doi.org/10.1016/j.ejor.2022.07.011)
fundamenta variantes e contexto dos benchmarks, sem certificar recordes atuais.

Hashes do lock textual na CLI de comparação usam LF (`lock_serializacao=lf_v1`),
para coincidir no checkout Windows e no `git archive`. Os bytes do lock não mudam;
essa convenção não se aplica a instâncias, pesos, iniciais nem resultados.
