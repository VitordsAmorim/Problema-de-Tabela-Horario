# Registro de Decisões do Projeto

Histórico de decisões metodológicas, escolhas de modelagem e resultados
relevantes para a dissertação (PPGI/UFES).

As entradas preservam o estado de cada data, inclusive caminhos removidos, regras
substituídas e medições antigas. Para executar o projeto atual, usar o
[README](README.md), seção [Guias](README.md#guias).

> **Convenção:** cada entrada registra o *porquê* da decisão, não apenas
> o *o quê*. Isso distingue este arquivo do git log e o torna material
> direto para a escrita da dissertação.

---

## 18/12/2026 — Ablação do ALNS na VIX após a fila do ICCSA

O autor destinou a VIXNBK235659 à ablação depois do treino e da seleção revisados
do ITC, dos dois lotes de treino UFES e da certificação das 330 buscas oficiais.
A reserva docente permanece independente no servidor da UFES. O pacote da ablação
mede o benchmark do ITC duas vezes na VIX antes do piloto. Se ambas as medições
repetirem os 78 s históricos, as 36 buscas do piloto e as 1.200 do estudo somarão
68 h 59 min 24 s nominais. [Protocolo de ablação](PTH_ABLACAO/README.md).

## 18/12/2026 — Campanha UFES com reserva docente concentrada em ALNS e BRKGA

O autor dispensou novas execuções de CPLEX e HiGHS no computador da UFES em razão
dos certificados já obtidos. A campanha de reserva docente passa da avaliação pareada
diretamente à publicação. O preparo, o diagnóstico e as tabelas dessa coleta passam
a depender apenas dos resultados das metaheurísticas e das referências manuais.
O planejamento detalha as horas de busca para cada um dos três tempos finais.
[Protocolo e estimativa](campanha_ufes_reserva_docente/README.md#estimativa-de-duração).

## 18/12/2026 — Escolha da campanha e do prazo antes dos testes oficiais

O autor aprovou comparar quatro elites no treino UFES a 480 s. A fila exige que
ALNS e BRKGA favoreçam a mesma campanha antes de avaliar o prazo de 480, 720 ou
960 s em um lote independente. A avaliação ITC passa a conferir as seleções
originais de ALNS e duas chaves e a seleção revisada de uma chave pelos recibos.
As 330 buscas oficiais usam os cinco planos congelados após essas decisões.
[Protocolo e execução](docs/campanha_iccsa/04-avaliacao.md#continuação-na-vix).

## 17/12/2026 — Artigo do ICCSA 2027 no COA

O autor escolheu o workshop [Computational Optimization and Applications](https://iccsa.org/workshops)
para apresentar a contribuição em otimização combinatória e a aplicação universitária.
O prazo continua em 23 de março de 2027. A pasta do artigo conserva o nome histórico.
O piloto de 480 s permanece documentado. O limite comum da UFES será reavaliado
no treino antes da comparação oficial. [Pendências](docs/PENDENCIAS.md).

## 17/12/2026 — Referências manuais de Alegre em 2023/2 e 2024/1

O autor adotou duas grades reconstruídas a partir dos TXT enviados por Edmar. Em 2023/2,
atribuiu os quatro encontros de `INTROINFO` e `PROG1SI` conservando a grade recebida.
Em 2024/1, adotou os ajustes de sala e horário e atribuiu `FPW` a Gio na segunda e
Simone na quarta. O avaliador da UFES confirmou 94 e 79 aulas factíveis, com FO de
12.685 e 9.175, respectivamente. A origem de cada ajuste fica registrada para confronto
com a oferta histórica. [Referência Manual](outputs/ufes/referencia_ufes/README.md#grades-recebidas-de-alegre).

Na revisão seguinte, Edmar esclareceu que a reconstrução pode adotar um único docente
por disciplina. O autor escolheu o primeiro nome da instância para todos os encontros.
Em 2023/2, Larice assume `INTROINFO` e Dayan assume `PROG1SI`. Três janelas docentes
adicionais elevam a FO de 12.685 para 12.835. Em 2024/1, Gio assume as duas aulas de
`FPW` e a FO permanece em 9.175. As duas grades continuam factíveis.
[Diagnóstico anterior por encontro](outputs/ufes/referencia_ufes/historico/diagnostico_manual_alegre_por_encontro.json).

## 17/12/2026 — Revisão do treino do BRKGA de uma chave no ITC

O autor aprovou restringir a RCL de 2–8 para 3–8 somente neste braço.
Em `comp05`, nenhum dos 26 prefixos possíveis com chave compartilhada e RCL 2
reserva os dois períodos obrigatórios de `Bibgra`. As oito elites falharam nas
40 buscas dessa instância. A primeira colocada atingiu 65/70 no treino e a
seleção de `b61c3076` permanece inconclusiva. A revisão mantém o decodificador,
o prazo de 78 s e a regra de seleção. As duas novas rodadas e a nova seleção
usam sementes e pastas próprias. Relatar separadamente esse esforço adicional.
O autor manteve o racing e a seleção originais de duas chaves com RCL 2–8.
As chaves independentes permitiram obter grades factíveis em todas as 15 buscas
com RCL 2 em `comp05` no racing. O estudo controlado sobre o número de chaves ficou
como pendência complementar da dissertação.
[Diagnóstico e protocolo](docs/campanha_iccsa/03-sintonia-itc.md#revisão-de-uma-chave-após-comp05).

## 14/12/2026 — Escolha do horizonte UFES e candidatas do ALNS ITC

A coleta da VIX em `b61c3076` manteve H = 4.757 na UFES. Dobrar o horizonte adiou
o piso térmico, com ganho mediano de 0% entre as seis instâncias. No ITC, as duas
rodadas do ALNS consumiram 591 das 600 chamadas solicitadas, com grade factível em
todas. A referência sobreviveu nas duas rodadas e segue com oito outras candidatas
para a seleção. A próxima janela cabe aos racings dos dois BRKGAs na mesma revisão.
[Decisão UFES](docs/campanha_iccsa/02-piloto-ufes.md#resultado-do-estudo-térmico) ·
[Elites do ALNS ITC](docs/campanha_iccsa/03-sintonia-itc.md#resultado-do-racing-do-alns).

## 11/12/2026 — Protocolo ICCSA após os pilotos da VIX

As 288 buscas de treino em `2477d81` sustentam um prazo comum de 480 s na UFES
e a calibração dos três cenários ITC a 78 s. Na UFES, 18/18 ALNS chegaram ao piso
térmico antes de 201 s. Um estudo pareado com 36 buscas decide o horizonte por regra
registrada antes da execução. As três ausências de grade do ITC ocorreram em comp05
com o BRKGA de população três. O racing usa duas rodadas por cenário e 300 chamadas
solicitadas em cada. A avaliação depende do congelamento das três vencedoras e do
horizonte UFES. [Protocolo e janelas](docs/campanha_iccsa/README.md).

## 11/12/2026 — Preparação da avaliação prospectiva e dos pilotos ICCSA

Alegre 2025/2 integra as seis instâncias da avaliação prospectiva UFES por aprovação
do autor e hash da entrada. O prazo da comparação será decidido no treino. A procedência
das elites acompanha cada plano. O ALNS UFES registra o primeiro instante no piso
térmico para que o piloto possa mostrar quanto do prazo decorreu após o resfriamento.
A VIX tem disponibilidade confirmada em janelas de até 60 h. O início da campanha aguarda
a conferência local e a liberação do autor. [Preparação da campanha](docs/campanha_iccsa/README.md).

## 10/12/2026 — Duas partições e pilotos ICCSA em uma chamada na VIX

A campanha ICCSA reúne `comp01`–`comp14` no treino e reserva `comp15`–`comp21`
para o teste. As elites são reavaliadas no treino com novas sementes. A UFES mantém
seis instâncias por partição. O comando de pilotos encadeia 36 buscas na UFES e 252
no ITC e distingue cada representação do BRKGA. O inventário identifica as fontes
necessárias na Brisingr e as lacunas do acervo histórico.
[Preparação e comandos](docs/campanha_iccsa/01-preparacao.md).

## 10/12/2026 — Orçamentos UFES e ITC para o ICCSA 2027

O autor informou dois resultados de 78 s no benchmark ITC da VIXNBK235659. Esse limite
vale para cada execução dos três métodos ou versões na sintonia, na validação e na
avaliação ITC. As três sintonias são próprias para o ALNS reativo e para o BRKGA com
uma e duas chaves. A recomendação de 480 s do professor Edmar aplica-se à UFES, em
especial à exploração do BRKGA. O piloto usa o mesmo prazo para o ALNS e o BRKGA e
quantifica o ganho entre 180, 360 e 480 s. [Plano da campanha](docs/campanha_iccsa/README.md).

## 10/12/2026 — Submissão do artigo ao ICCSA 2027

O autor definiu o AAMDA 2027 como destino do artigo de tabela-horário. A submissão
usa o template LNCS da Springer e o prazo do workshop é 23 de março de 2027.
A versão SBPO 2026 passa a integrar o acervo. As instruções editoriais e o template
estão na [pasta do artigo ICCSA](Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).

## 08/12/2026 — Dez sementes oficiais e orçamento do ITC na VIX

O autor fixou dez execuções pareadas por instância e método nas novas avaliações oficiais
de ALNS e BRKGA, com a amostra do ITC alinhada à de Walace de Souza Rocha. Para a
comparação sob o protocolo da competição, o tempo vem do benchmark oficial medido na VIX.
A definição do limite numérico dependia da medição na máquina da coleta.
[Orçamento do ITC na VIX](docs/ITC2007.md#orçamento-do-itc-na-vix).

## 03/12/2026 — Comparação explícita de chaves no BRKGA ITC

Para medir o efeito de usar chaves independentes no desempate das aulas e na escolha
da inserção, o BRKGA ITC admite duas chaves por opção explícita. Uma chave por aula
continua sendo o padrão. O comparador usa o mesmo motor C++, o mesmo decodificador
de prioridades e custos em Python, a mesma semente e o mesmo orçamento por versão.
Para observar a variação entre sementes nas 21 instâncias, o lote pareia as seis sementes
de 1001 a 1006 nas duas representações e alterna a ordem das buscas. Os 126 pares
correspondem a 252 execuções de 180 s, com orçamento total de 12 h 36 min. O comando
`todas` inicia ou retoma a campanha `chaves_21_6sementes_180s` com consolidação parcial.
No diagnóstico de 42 execuções apresentado no artigo e na dissertação, as 21 execuções
do BRKGA usaram uma chave. [Comando e resultados do comparador](docs/ITC2007.md#comparação-de-uma-e-duas-chaves-no-brkga-itc).

## 02/12/2026 — Métodos correntes do ITC e seleção reativa do ALNS

O diagnóstico descritivo nas 21 instâncias registra o primeiro instante em que a
melhor grade factível ficou disponível, sob orçamento total comum aos dois métodos.
A FO da grade só entra na tabela após conferência com o validador oficial.
As colunas de ótimo e melhor valor conhecido distinguem prova de referência factível.

Por orientação do autor, o BRKGA ITC usa uma chave por aula e prioriza a aula com menos
posições admissíveis. A API C++ evolui a população e o Python decodifica e avalia em UD2.
A variante inativa usa uma segunda chave para a inserção e compartilha a regra de
prioridade vigente. O decodificador por folga usado nas coletas antigas continua
disponível na revisão Git de cada coleta.

O ALNS ITC usa 180 s por padrão e resfriamento com temperaturas absolutas. O horizonte
térmico define a chegada ao piso. UFES e ITC usam apenas seleção reativa. Os históricos
conservam os parâmetros e o orçamento originais. A avaliação dos operadores exclusivos
da UFES fica no [guia ITC](docs/ITC2007.md#operadores-ufes-que-ficaram-fora-do-itc).

## 01/12/2026 — Coletas ITC como histórico

Por decisão do autor, as coletas anteriores do ITC ficam exclusivamente para consulta
histórica antes da revisão dos métodos. O acervo local da Brisingr conserva os bytes
disponíveis, o inventário por SHA-256 e as lacunas de origem. A leitura dos registros
ALNS resolve pelo hash as iniciais que saíram do slot de teste.
O [guia ITC](docs/ITC2007.md#diferenças-entre-os-métodos-da-ufes-e-do-itc) descreve
as diferenças implementadas no ALNS e no BRKGA dos dois problemas.

## 01/12/2026 — Comparação pareada do ALNS e do BRKGA na VIX

O autor destinou 24 horas nominais à avaliação das configurações já selecionadas na VIX.
As 20 sementes comuns, a alternância de ordem e a medição local das iniciais permitem
comparar os métodos sob o mesmo orçamento nas 12 instâncias. A sintonia de 14 dias
do professor fica como plano alternativo independente.
[Protocolo e comandos](docs/EXPERIMENTOS.md#avaliação-comparativa-do-brkga-com-20-sementes).

## 01/12/2026 — Tempo até a prova de ótimo dos três solvers na Tabela 7

A Tabela 7 usa o tempo até a certificação pelo próprio solver. O CPLEX fornece a referência
exata da Tabela 6. O HiGHS também certificou os 13 ótimos, dois deles na campanha
complementar. O GLPK encerrou por tempo nas 13 instâncias. Suas melhores FOs permanecem
na tabela e o travessão identifica a ausência de prova no prazo.

## 01/12/2026 — Sintonia direta no treino em uma janela compartilhada na UFES

O novo protocolo destina os 14 dias a ampliar a exploração do ALNS e do BRKGA de
uma chave a 180 s por avaliação. As configurações selecionadas nas duas campanhas
VIX em foco entram na seleção como referências. A execução parte das seis grades
identificadas por hash, remede seu custo local e reúne código, binário e evidências dos
dois métodos em um ZIP. O [protocolo](docs/EXPERIMENTOS.md#sintonia-de-14-dias-no-computador-da-ufes)
registra as faixas predefinidas, as sementes e a margem para entrega.
A revisão para o professor está identificada pela tag `irace-ufes-14dias-ubuntu`.
O guia orienta a clonagem via HTTPS e o preparo do ambiente no Ubuntu antes das medições.

Em 02/12/2026, o professor informou que a execução ocorre em um container Docker.
A revisão `irace-ufes-14dias-docker` usa Tini para encaminhar sinais ao grupo de
processos da campanha. O Ubuntu Desktop continua com a unidade de usuário do systemd.

O professor pode iniciar a mesma campanha no terminal do Ubuntu com
`python3 scripts/experimentos/rodar_irace.py`. O lançador seleciona a `.venv` do projeto
e usa o Tini do Ubuntu para encaminhar as interrupções ao grupo de processos.

## 01/12/2026 — Última sintonia de cada método UFES nos dois textos

O artigo e a dissertação usam a mesma seleção temporal por método UFES. Para o ALNS,
a avaliação de `r02_elite004` abrange 20 sementes por instância na Brisingr, a 180 s.
Para o BRKGA de uma chave, `r02_elite002` foi selecionada a 600 s e avaliada a 180 s
com cinco sementes na VIX. As duas tabelas de resultados identificam a partição,
o orçamento e o desvio percentual da melhor FO em relação à grade Manual.
Os lotes anteriores continuam identificados no acervo e nos protocolos de reprodução.

## 01/12/2026 — Resultados consolidados do MILP e trajetórias das metaheurísticas no artigo

A comparação MILP por instância usa a melhor FO observada nas campanhas de uma e três
horas e o primeiro instante documentado de chegada a essa FO em uma das execuções.
Assim, o tempo até a prova do CPLEX continua identificado à parte. Três das 39 FOs
têm instante de chegada desconhecido.

As Tabelas 8 e 9 do artigo expressam o desvio percentual em relação ao Manual com
sinal negativo para melhora. A nota da Tabela 8 identifica o treino específico da
configuração de 24 horas. O artigo concentra o BRKGA na representação de uma chave
por aula. A dissertação apresenta a coleta de duas chaves e a de uma chave, com os
orçamentos e sementes correspondentes. As figuras das duas coletas mais recentes usam os eventos
de cada execução até 180 s, com 20 sementes do ALNS e cinco do BRKGA por instância.
As cinco buscas BRKGA sem grade factível em Alegre 2026/2 permanecem identificadas.

## 01/12/2026 — Resultados do BRKGA de uma chave em 180 s na VIX

O artigo apresenta as cinco sementes de `r02_elite002` nas doze instâncias.
Houve 55 grades factíveis em 60 execuções. As cinco sementes de ALG_20262
esgotaram o prazo sem incumbente factível, por isso a tabela informa a contagem
e deixa a FO sem valor. A comparação com o ALNS de 20 sementes na Brisingr é descritiva.

## 01/12/2026 — Configuração BRKGA de uma chave no artigo

A sintonia a 600 s por avaliação na VIXNBK235659 selecionou `r02_elite002` nas
seis instâncias de treino. O artigo registra a configuração e a procedência para
distinguir sua seleção da coleta exploratória de desempenho com dois genes e
configuração 3. Os registros completos da campanha ficam na pasta recebida da VIX.

## 01/12/2026 — Resultados das 20 sementes do ALNS na Brisingr

O artigo apresenta as FOs da configuração `r02_elite004` nas 12 instâncias.
Na semente 184613006 de VIX_20262, o tempo contabilizado incluiu a hibernação.
Por decisão do autor, o artigo apresenta também a média das outras 19 sementes
como estimativa provisória de tempo. O recorte identifica os dois valores e
preserva a FO observada para a análise das 20 sementes.

## 30/11/2026 — Coleta provisória do ALNS na Brisingr

O autor manteve 20 sementes por instância para aplicar `r02_elite004` nas doze
entradas reais. A coleta local conserva o horizonte térmico de 4.757 e mede a
construção na Brisingr para contabilizá-la nos 180 s totais. A comparação com
o BRKGA usará uma repetição própria na VIX. O autor esclareceu que os experimentos
anteriores serviram à conferência dos dados e cálculos. A seleção e a avaliação
mantêm as instâncias documentadas nos seus respectivos manifestos.

## 29/11/2026 — Resultados do tempo até o ótimo na UFES

O artigo e a dissertação registram os tempos da campanha complementar
`tempo_ate_otimo_milp_ufes_10800s`, Brisingr, revisão `873fb76`, em uma tabela comum.
As resoluções partiram do zero, por isso seus tempos são apresentados em uma tabela
própria em relação à campanha de uma hora. O HiGHS certificou ALG_20261 e ALG_20262.
O GLPK igualou a FO ótima em quatro das doze instâncias reais e parou por tempo nas
doze. Registrar o instante da primeira chegada ao alvo distingue esses quatro casos
dos certificados próprios e torna visível o progresso das execuções acima do alvo.

## 26/11/2026 — Tempo até o ótimo nas resoluções complementares

O estudo complementar mede a primeira chegada à FO certificada pelo CPLEX e o tempo
até a prova própria do solver. Repete os 14 pares que ainda tinham FO acima da referência,
com limite de três horas por par na Brisingr. Os anúncios de incumbente do GLPK permitem
medir a descoberta. Um relógio externo supervisiona a resolução devido ao excesso de
tempo observado no HiGHS em ALG_20261. A campanha de uma hora é a fonte dos alvos.

## 26/11/2026 — Ótimos de referência para a UFES

O artigo usa o CPLEX como referência porque ele certificou o ótimo da Toy e das doze
instâncias reais. A dissertação apresenta as 39 resoluções da mesma formulação e
separa o valor da melhor grade factível da prova obtida por cada solver. Essa distinção
é observável na Toy, em que o GLPK encontrou a FO ótima de 25 e encerrou por tempo.
As tabelas usam a campanha `referencia_milp_ufes_3600s` da Brisingr (revisão
`b045f9a`). Os certificados valem para as fixações e os pesos registrados nessa campanha.

## 25/11/2026 — Prazo único e registro da tentativa final do ALNS UFES

Para identificar a grade factível disponível antes do limite, o executor e a busca
passam a usar o mesmo prazo monotônico. No orçamento total, a preparação e a construção
creditada consomem parte desse limite. A melhoria conta quando termina a cópia da grade
avaliada, ainda que o encerramento e a gravação ocorram depois. A trajetória conta as
iterações concluídas. Quando o tempo se esgota durante uma tentativa, um registro próprio
informa a etapa e se os operadores receberam crédito. Isso permite explicar o uso dos
operadores inclusive quando a tentativa final termina tarde.

## 24/11/2026 — Equilibrar os campi no treino e no teste futuros

Por decisão do autor, ALG_20252 passa ao teste e VIX_20251 ao treino. As doze entradas
permanecem com os mesmos bytes e hashes; cada grupo tem seis instâncias, três de cada
campus. Protocolos e planos futuros identificam a divisão, com pastas próprias para
não retomar caches ou calibrações antigos como se tivessem usado o novo conjunto.

As duas rodadas e a seleção ALNS foram concluídas no conjunto dos manifestos originais.
A auditoria metodológica considera o histórico de cada configuração nas duas máquinas.
O BRKGA de uma chave recebe referências compatíveis com o treino corrente em uma
etapa explícita. Nenhuma campanha é iniciada pela atualização do protocolo.

## 24/11/2026 — Uma hora por solver para a referência MILP UFES

A campanha de referência dispõe de 3.600 s por solver e instância para buscar a prova
de otimalidade. Cada solver encerra a resolução ao obter um certificado ou atingir
o prazo. O ALNS reativo e o BRKGA conservam os 180 s da comparação temporal UFES.
Essa diferença permite avaliar a qualidade das grades heurísticas contra o ótimo
comprovado ou os limites disponíveis.

## 24/11/2026 — Referência MILP para as tabelas UFES

O protocolo da Toy e das doze instâncias reais separa valores ótimos comprovados,
soluções factíveis e limites inferiores para permitir a comparação futura com ALNS
reativo e BRKGA sob as mesmas fixações e pesos. O lançador destina os registros a
uma campanha preservada e distingue tempo de solver e tempo total. O orçamento
padrão é de 180 s por solver e instância. O resultado das reservadas serve como
referência após o congelamento das decisões experimentais.

## 24/11/2026 — Separar a execução dos experimentos e a consulta à referência UFES

A CLI UFES delega a execução ao pacote de experimentos. A referência institucional
mantém a projeção e a validação da grade no domínio. A descoberta dos registros
e a preparação do relatório têm um subpacote próprio, para que mudanças no acervo
não exijam alterar a representação da grade.

O contexto UFES explicita os tipos usados por construtivos e avaliadores. Nos registros,
os hashes identificam as fontes executadas e o estado do checkout distingue uma árvore
limpa, suja ou indeterminada. Essa distinção preserva a decisão da auditoria de 28
registros em setembro, quando falhas na consulta ao Git e dependências fora do lock
dificultavam identificar o ambiente das execuções.

## 23/11/2026 — Validar os três solvers exatos na Toy completa

O teste funcional na Brisingr usa a Toy corrente, a mesma referência de fixações de
semente 42, uma thread, sem início MIP e teto de 180 s de solver por execução.
CPLEX e HiGHS provam FO 25, com gap zero, em 2,485 s e 19,551 s de solver.
GLPK obtém FO 30 e para por tempo em 180,024 s; seu gap de 116,071% usa o limite
conservador da relaxação LP, não o melhor limite da árvore MIP.

Os três recebem a mesma matriz, com 1.200 variáveis e 3.088 restrições, e suas grades
são factíveis na validação canônica. O runtime CPLEX aceita e resolve esse modelo
completo, acima do limite Community; isso confirma a capacidade para esta Toy,
sem inferir a modalidade da licença nem a resolução das instâncias reais.

O BAT `scripts/experimentos/executar_exatos_ufes.bat` chama o controlador Python na
`.venv` da raiz e registra ambiente, referência, matriz, FO, tempos, limites e gaps
no slot substituível de testes MILP. A formulação, os algoritmos e suas configurações
permanecem intactos. Este teste não constitui comparação estatística de desempenho.

## 23/11/2026 — Prioridades VIX e seleção explícita dos genes no terminal irace

O autor confirma a VIX para os próximos experimentos, com 20 sementes por instância,
180 s totais, uma thread e execução sequencial. As duas rodadas ALNS e a seleção
`r02_elite004` estão concluídas; nova sintonia ALNS não é requisito imediato.
A auditoria das reservadas recebe baixa prioridade operacional, sem dispensar a
condição para declarar independência. A ablação reativa–uniforme passa a opcional de
baixa prioridade e a comparação entre genes fica para trabalho futuro.

O terminal dos perfis históricos de quatro instâncias passa a usar um gene por padrão
e aceita dois explicitamente. Uma chave tem configuração complementar, nomes com
`_1gene` e sementes deslocadas em 100.000; duas conservam nomes e sementes legados.
O espaço de uma chave já disponível é reutilizado, mantendo os cinco parâmetros e
RCL 2–8. Manifestos e calibrações não são reinterpretados entre representações.
O fluxo recomendado na VIX continua sendo o BAT próprio de uma chave nas seis
instâncias atuais, com duas rodadas de até 900 avaliações; os perfis históricos não
são etapas adicionais desse fluxo. Nenhuma campanha é iniciada por esta preparação.

## 23/11/2026 — Nova sintonia BRKGA de uma chave na VIX

O autor escolheu iniciar outra sintonia para a representação corrente da UFES.
A sequência de duas chaves permanece como evidência parcial. A nova campanha usa
as seis referências de aulas fixas do treino, com calibração, sementes, cache e saída
próprios. O BAT exclusivo usa o Python local da VIX. O orçamento de duas rodadas
de até 900 avaliações, com 180 s por execução, conserva a escala do protocolo anterior.

## 23/11/2026 — Organizar o recorte local de análise ALNS VIX

Por autorização do autor, preparação, seleção e arquivos finais das duas rodadas ALNS
foram movidos da entrega VIX para `outputs/ufes/alns/irace/alns_ufes_11_vix_5dias/`.
São aproximadamente 56,21 MiB incluindo cópias das iniciais e dos metadados comuns,
cuja origem foi preservada para o BRKGA. Todas as cópias tiveram SHA256 conferido
antes da remoção dos arquivos selecionados da origem; recibos das rodadas conferem.
O índice de transferência e a indicação de recorte não retomável permanecem junto
aos resultados, todos ignorados pelo Git. Registros intermediários do racing e BRKGA
não foram movidos. Manifestos científicos mantêm seus bytes e caminhos originais.

## 23/11/2026 — Centralizar pendências e registrar o alcance da sintonia VIX

Por solicitação explícita do autor, `docs/PENDENCIAS.md` reúne as pendências de reunião,
escrita, decisões experimentais e coleta BRKGA antes dispersas no guia de experimentos.
Os pontos anteriores mantêm links para o registro central. A comparação do protocolo
irace com trabalhos publicados preserva fontes, diferenças de orçamento, distinção
entre repetições do configurador e do algoritmo, e limites de estabilidade e generalização.

Os arquivos recebidos da VIX confirmam duas rodadas ALNS concluídas, com 889 e 835
avaliações, e 330 execuções de seleção registradas como factíveis. O BRKGA ainda exige
recuperação da primeira rodada, segunda rodada e seleção; o checkpoint e a revisão
original devem ser preservados. A proposta de recuperação não foi aplicada nem validada
em integração. Registrar essas tarefas não autoriza novas coletas nem mover os resultados.

## 23/11/2026 — Entrega local e revisão da escrita por etapas

O autor determina que artefatos sejam entregues localmente. Qualquer escrita no Google
Drive depende de permissão explícita prévia para a operação e o destino; pedir um arquivo
não autoriza sua publicação. A regra substitui o envio automático para evitar novas
gravações sem consentimento. As instruções dos agentes, o guia de saídas e o guia local
de prompts refletem essa preferência.

A revisão da dissertação fica registrada como pendência de escrita e melhoria no guia
de experimentos: diagnóstico geral, literatura, modelos e métodos, protocolo e resultados,
linguagem e conferência final. Cada rodada cobre uma seção ou cerca de 5 a 10 páginas,
com diagnóstico antes da aplicação das correções aceitas. Registrar o roteiro não conclui
a revisão científica nem autoriza novas campanhas ou publicação no Drive.

## 23/11/2026 — Preparar o artigo para incorporar a avaliação experimental

O autor solicitou adiantar a redação enquanto os experimentos executam na outra máquina.
O artigo distingue as coletas exploratórias preservadas dos campos confirmatórios ainda
pendentes, para incorporar os dados sem antecipar direção, magnitude ou significância dos
efeitos. O contraste entre crédito convencional e média das candidatas, a referência de
Pei et al. (2025), o catálogo e o pseudocódigo próprios tornam a contribuição mais explícita;
os pseudocódigos de referência do repositório são preservados.

A análise separa a ablação da configuração reativa congelada, a comparação entre métodos
com sintonia própria e a interpretação por componentes e trajetórias. A conclusão é neutra
até que os contrastes sejam analisados. As tabelas exploratórias UFES, ITC e BRKGA conservam
seus números e orçamentos; o ERI-ES fica como contexto bibliográfico em prosa para concentrar
a apresentação na pergunta do artigo. A procedência, a etapa das novas coletas e a auditoria
das reservadas continuam necessárias: resultados de sintonia não viram avaliação final por
estarem concluídos. A preparação editorial não altera código, dados ou campanhas.

## 23/11/2026 — Relacionar a literatura às comparações da dissertação

A revisão explicita o critério de inserção usado pelos construtivos, a origem
do crédito por custo médio no ALNS e as decisões controladas pelas chaves do
BRKGA. A Tabela 4 de Kiefer, Hartl e Schnell recebe atenção porque as
probabilidades fixas foram estimadas em execuções adaptativas e o limite de
reaquecimento também mudou. O contraste proposto na UFES usa sorteio uniforme,
o que dá à ablação uma interpretação própria. A discussão usa as coletas já
apresentadas na dissertação.

## 19/11/2026: Consolidar os textos e aprofundar a fundamentação da pesquisa

O autor solicitou atualizar artigo e dissertação a partir da revisão transversal,
sem alterar resultados ou executar novas campanhas. A revisão bibliográfica passa
a comparar formulações, operadores, adaptação, decodificação e validade experimental,
relacionando as fontes às perguntas do estudo. A dissertação explicita o MILP UFES
com domínios, fixações, exclusões e linearizações exatas das seis penalidades,
incluindo a extensão da FO para os estados parciais usados na busca.

Os textos distinguem a seleção histórica de 740 iterações da seleção temporal já
realizada, incorporam o estudo revisado de chaves BRKGA e declaram os tamanhos de
amostra e orçamentos das coletas. A auditoria de exposição, a comparação sob condições
comuns e a ablação permanecem pendentes; a atualização editorial não as converte
em evidência confirmatória. Fontes, entradas, pesos, campanhas e código dos métodos
são preservados. Os PDFs de consulta são derivados dos textos LaTeX atualizados.

## 18/11/2026: Desenvolvimento na `development` e promoção para a `main`

O autor definiu duas branches permanentes: `development`, para alterações e validação,
e `main`, para a versão aprovada. Codex e Claude precisam de autorização explícita
antes de criar qualquer outra branch ou worktree. A consolidação conserva no histórico
a revisão da sequência VIX e os protocolos originais das coletas exploratórias.
O autor confirmou uma chave por aula nas novas execuções BRKGA UFES, duas na sequência
VIX já congelada, e a inclusão da seção e da tabela exploratórias do BRKGA no artigo.

## 18/11/2026: Iniciar a sequência VIX diretamente pelo Python local

O BAT passa a chamar o coordenador Python da `.venv` sem abrir `powershell.exe`,
etapa em que o autor encontrou bloqueio por política de grupo na VIX. A chamada
preserva hash seed, limite de threads, verificação da revisão, proteção dos processos
e prevenção de suspensão, sem alterar políticas corporativas ou o protocolo científico.
Os modos `conferir` e `status` também usam o BAT. Os caminhos das duas máquinas e a
restrição ficam registrados no `AGENTS.md` e no guia Windows para orientar novas sessões.
A execução efetiva na VIX continua dependendo da conferência feita naquela máquina.

## 17/11/2026: Remover ZIPs locais com uma exceção ITC

O autor determinou apagar todos os ZIPs do projeto, preservando somente
`outputs/acervo/itc/derivados/orcamentos_360_720_1440_2880_s101_211_307_anterior.zip`.
A autorização abrange os pacotes de evidência e os três ZIPs versionados; nenhum
novo pacote foi criado para substituir os removidos. O arquivo excepcional conserva
seus bytes e hash. Os inventários históricos não foram reescritos para simular
disponibilidade das fontes. Os guias indicam os acervos ausentes, sem prometer
reprodução ou retomada dos resultados que dependiam deles.

## 17/11/2026: Sequência irace UFES de cinco dias por método na VIX

O autor aprovou duas rodadas independentes de 900 avaliações por método, com 180 s
totais sequenciais e cinco sementes novas por instância para selecionar todas as elites
distintas e a referência. O treino inclui as duas ALG de 2025; as seis reservadas ficam
fora das buscas. O coordenador prepara as iniciais, calibra na VIX, executa ALNS e só
então BRKGA API com dois genes e as mesmas referências de fixas. Cada janela de cinco
dias é estimativa, não prazo rígido. A revisão e o binário são congelados; falhas
preservam evidências e interrompem o fluxo; empate não força vencedora. O BAT permite
retomada e impede suspensão automática enquanto executa. As futuras 20/N repetições
de avaliação permanecem separadas. A implementação não constitui medição na VIX.

## 17/11/2026: Remover temporários e extrações exploratórias autorizadas

O autor autorizou remover dez pastas: três slots de logs ALNS UFES, as duas pastas
de renderização de PDFs, as fixtures antigas de pytest, os lotes exploratórios cfg3
de Brisingr e VIX, a cópia expandida do diagnóstico ITC e a sintonia BRKGA de seis horas.

Antes da remoção, os 29 arquivos do slot ITC foram conferidos contra seu ZIP existente.
Os 454 arquivos da importação BRKGA conferiram com o ZIP original, mantido também em
`outputs/acervo/ufes/derivados/brkga_6h_vix.zip`. Os dois lotes cfg3 e os três arquivos
adicionais de análise estão em `outputs/acervo/ufes/derivados/brkga_cfg3_e_analises.zip`,
com hashes internos e conferência dos bytes. Nenhum ZIP foi apagado nesta limpeza.
A pasta ALNS de 24 horas fora de outputs não fazia parte dos dez alvos autorizados.
O guia BRKGA passa a apontar para os pacotes, sem comandos de retomada das pastas removidas.

## 17/11/2026: Salvar a melhor grade de cada execução ALNS-ITC em TXT oficial

Por decisão do autor, novas execuções ALNS-ITC guardam a melhor grade factível no
TXT aceito pelo validador oficial, com metadados em JSON ao lado, sem SQLite.
Isso permite validar diretamente a solução salva, preservando sementes, parâmetros,
FO por componente, orçamento, tempos e referências verificadas por hash. Os leitores
continuam consultando as coleções históricas sem conversão. A mudança é de persistência,
sem alteração no algoritmo, nos operadores ou na função objetivo.

A campanha após a nova sintonia fica pendente em `docs/EXPERIMENTOS.md`: N execuções
por instância, inicialmente 20, e exportações da melhor factível de cada execução,
com os formatos disponíveis no respectivo modelo. Não se conserva apenas a campeã
global e não se inicia a coleta antes de selecionar e congelar os parâmetros.

## 17/11/2026: Unificar os tetos experimentais vigentes em 180 segundos

Após conversar com os professores, o autor determinou elevar a 180 s os
experimentos ainda configurados com 120 s. Perfis BRKGA UFES/ITC, ALNS ITC,
comparação de chaves, piloto de motores, defaults e scripts passam a esse teto.
O piloto temporal comum também adota 180 s como padrão de inspeção. Os modos
explícitos por iterações ou gerações continuam controles distintos; no temporal,
esses contadores não encerram a busca. Não se alteraram modelo, FO ou sorteios.

O ERI-ES 2024 declara na página 8, seções 3.3 e 4, 180 s por execução do ALNS
e cinco execuções por instância, incluindo a Toy. Não são 20 repetições.
O lote ALNS UFES mantém 20 sementes; o estudo de chaves mantém 30 e o piloto
de motores mantém dez. Nenhuma nova campanha foi executada por esta alteração.
Novas campanhas dos menus usam sufixo `_180s`; registros e fontes históricas
continuam com os orçamentos reais de coleta. O perfil ITC sintonizado registra
o teto original de 120 s em sua proveniência, sem atribuir os resultados antigos
ao teto novo. Artigo, dissertação e guias distinguem esses regimes.

Validação desta alteração: 113 testes rápidos e 135 testes de integração/regressão
pertinentes aprovados, além da consistência documental. A Toy congelada manteve
FO 40 → 35, factibilidade, seis componentes, 11 aulas alteradas e as 740 iterações;
o controle do RNG também passou. Artigo, dissertação e guia didático BRKGA foram
compilados e suas páginas alteradas inspecionadas. A suíte completa não foi executada.

## 17/11/2026 — Cadastro das duas instâncias de Alegre de 2025

O autor acrescentou as duas entradas de Alegre após conversar com os professores,
totalizando doze instâncias reais. Os manifestos identificam as partições usadas em
cada campanha, seleção e calibração. O plano-base de onze parâmetros exige iniciais
e calibração para o treino ampliado.

Correções autorizadas pelo autor: em ALG_20251, nome `ALG-2025-1`, `lab2` com 35
lugares e campo explícito de zero optativas em `OC_N`; em ALG_20252, exclusão da
fixação duplicada `TOPESPOC 1 5` (27 fixações) e remoção do vínculo de `CC_7` com
`TOPOC2`, ausente em CURSOS. Não foi criada uma disciplina substituta. O `lab2`
de ALG_20252 conserva os 30 lugares recebidos. As duas entradas registram os seis
pesos do perfil obrigatório vigente, sem alterar a ponderação efetiva do modelo.

Os bytes recebidos estão em `data/instances_historicas/ufes/v20261117_recebidas/`:
ALG_20251 SHA-256 `b66a71f4c61b2bd073859a8dfb99911664d45ce17f85da73a91bddb3f419a25f`;
ALG_20252 SHA-256 `e417d389653bc4a3e30360b63be2ee1830e2e39aad23dd7efa83e6286ae01b7d`.
Hashes corrigidos em `config/ufes/protocolo.toml`. A leitura original falhava em
CURRICULA e na contagem de fixações, respectivamente; não era prova de inviabilidade.

`scripts/dados/verificar_factibilidade_ufes.py` encontrou testemunhas completas
para as 91 e 99 aulas, com `fo_gulosa_cpp`, Python 3.11.9 e `PYTHONHASHSEED=0`.
Cada grade foi reconstruída e reavaliada integralmente, sem violações hard.
ALG_20251 deixou uma aula faltante na semente 42 e encontrou uma testemunha na
semente 43 (FO 2025); ALG_20252 foi completa na semente 42 (FO 4240). A tentativa
parcial é preservada, sem tratá-la como solução factível.
As evidências estão nos pacotes das duas instâncias, em `dados_derivados/factibilidade.json`.
Não são iniciais oficiais nem resultados comparativos de ALNS.

Artigo e dissertação compartilham a caracterização das doze entradas. A tabela
de resultados do artigo inclui as duas linhas de Alegre de 2025 com resultados
ausentes identificados, sem alterar as estatísticas da campanha histórica.

Validação: 960 testes rápidos aprovados; 35 testes pertinentes de regressão/integração
aprovados e a integração real R/irace/API aprovada isoladamente após uma primeira
falha por esgotamento do orçamento de teste de 5 s. A regressão Toy conservou FO
40 → 35, os seis componentes, 11 aulas alteradas e 740 iterações completas,
sem divergência da referência congelada. A consistência documental e a tabela
compartilhada foram conferidas; os dois PDFs foram compilados e inspecionados.

## 17/11/2026: Executar a reavaliação da configuração 3 na Brisingr

O autor alterou o destino do lote de duas sementes por instância para a Brisingr e pediu
execução a partir da raiz principal do repositório. Essa raiz foi atualizada em fast-forward
para a revisão commitada 54c8cf7, com preservação das alterações locais de documentação.
A API foi compilada nessa raiz. O plano usa sementes próprias 2026123001 e 2026123002,
a configuração 3, quatro instâncias de treino e 180 s por execução: oito execuções,
24 minutos nominais. A compilação, a máquina e os resultados locais ficam separados da
campanha VIX; sua calibração não é reutilizada. A configuração 7 permanece pendente.
A preparação e os testes curtos não iniciam o lote exploratório autorizado para o terminal.

## 17/11/2026: Reduzir a reavaliação BRKGA para duas sementes por instância

O autor confirmou manter as quatro instâncias de treino e reduzir o lote da configuração 3
para duas sementes novas (2026113001 e 2026113002). São oito execuções com o BRKGA API,
180 s cada, totalizando 24 minutos nominais. O pacote e o lançador foram atualizados antes
de iniciar qualquer execução local. A comparação com a configuração 7 permanece pendente.
O lote mantém caráter exploratório; duas repetições não sustentam conclusão de estabilidade.

## 17/11/2026: Preparar vinte repetições da configuração 3 do BRKGA

O autor solicitou reavaliar somente a configuração 3, primeira elite da sintonia
exploratória de seis horas na VIX. Planejadas vinte sementes novas por instância de treino,
80 execuções de 180 s com a API e os parâmetros preservados: quatro horas nominais.
A comparação com a configuração 7 fica pendente por decisão do autor; a referência também
não integra este lote individual. Um plano e um lançador de preparação utilizam o executor
já commitado da revisão da campanha, sem alterar o algoritmo ou atualizar a VIX.
A preparação não inicia buscas nem transforma os resultados do treino em avaliação final.

## 17/11/2026: Uma chave como padrão operacional UFES

Por escolha explícita do autor, novas execuções BRKGA UFES usam uma chave compartilhada
por aula, inclusive com a API C++. Duas chaves ficam disponíveis por opção explícita;
ITC conserva dois genes. A preferência operacional não altera os resultados anteriores
nem equivale a uma conclusão de superioridade. Planos legados sem indicação de genes,
perfis de irace e coletas congeladas preservam dois; novos planos registram um gene.
O estudo pareado mantém ambos os braços explicitamente, sem modificar seu plano salvo.

## 17/11/2026: Estudo de uma chave com a API BRKGA

Por solicitação dos orientadores, o executor UFES passa a aceitar a chave compartilhada
também com `api_cpp`, preservando duas chaves como padrão. O estudo separado compara
os dois braços no treino com `cfg3` fixa, 20 sementes e 180 s totais por busca.
A escolha de `cfg3` com duas chaves delimita a conclusão à sensibilidade sob parâmetros
fixos. Perfis Brisingr e VIX congelam referências existentes, sementes distintas,
compilação e revisão; a preparação não inicia campanha. Registros e análise conferem
explicitamente a identidade do motor e da representação.

## 17/11/2026: Coleção única de material explicativo

Os materiais didáticos de consulta são consolidados em três volumes: BRKGA/API,
ALNS/modelo exato e experimentos/irace/resultados. A seleção conserva os exemplos
detalhados, substitui orientações superadas e reúne os dez PDFs originais em um ZIP
verificado. Os guias vigentes continuam como fonte textual canônica. Gráficos têm
uma pasta de consulta com índice de origem e hashes; campanhas, figuras consumidas
pelo artigo, dissertação e referências não são movidas nem alteradas.

## 17/11/2026: Referência Manual nos gaps das tabelas temporais

Por solicitação do autor, os percentuais do ALNS e do BRKGA passam a usar
a FO Manual como denominador e referência, preservando o sinal de redução.
Sem Manual disponível, o gap não é calculado. A tabela BRKGA deixa de exibir
o construtivo, pois ele não inicializa sua população. Artigo e dissertação
compartilham as tabelas corrigidas; registros e recortes históricos não mudam.

## 17/11/2026: Coleta BRKGA das seis instâncias pendentes

Após os dois insucessos de ALG_20262 a 40 s, o autor solicita duas execuções
adicionais somente nessa instância, sem alterar `cfg3` ou o orçamento. O perfil
`ALG_20262_40s` usa sementes novas e coleção separada, com a motivação registrada
no manifesto e no resumo para preservar a procedência e os insucessos anteriores.

A coleta curta concluída fornece dez grades factíveis em cinco instâncias; as duas
execuções de ALG_20262 terminam sem incumbente factível. A Tabela 7 recebe melhor FO,
média, DP amostral e gap contra a referência construtiva, com coluna explícita de
orçamento para distinguir 40 s de 180 s. ALG_20262 conserva traços, identificados como
ausência de solução factível no prazo. O recorte rastreável preserva os 12 recibos
conferidos e a revalidação canônica das dez grades, sem alterar as evidências brutas.

Para atender à janela de dez minutos solicitada pelo autor, o perfil `10min`
mantém 12 tarefas e `cfg3`, com 40 s por tarefa (oito minutos nominais), sementes
próprias e coleção separada. Manifesto e resumo identificam o orçamento reduzido;
esses resultados não equivalem ao perfil de 180 s, que permanece disponível.

O autor solicita duas sementes nas seis instâncias ainda sem resultados na Tabela 7.
O perfil congela a primeira elite `cfg3` do irace API, dois genes por aula e 180 s
totais, na Brisingr, com 12 tarefas sequenciais. As referências de fixações já
validadas da campanha ALNS são reutilizadas sem incorporá-las à população BRKGA.
O fluxo descritivo preserva as partições e recusa alterações de parâmetros,
entradas ou revisão. Scripts preparados não iniciam a campanha automaticamente.
A matriz de 20 sementes por instância continua como trabalho futuro.

## 17/11/2026: Raiz única para saídas e documentos

Os materiais didáticos introduzidos em `output/pdf` passam para
`outputs/documentacao/brkga`, preservando PDFs, exemplo verificado e manifesto.
`outputs` já era a raiz canônica dos experimentos; a pasta singular havia sido
criada para documentos, sem necessidade funcional de uma segunda raiz.
Os geradores passam a resolver o checkout local e o destino unificado, sem caminho
absoluto da Brisingr. O migrador confere SHA-256, recusa colisões divergentes e só
remove originais após conferir a cópia. Campanhas e suas evidências não são movidas.

## 17/11/2026: Artigo com sintonia temporal ALNS e BRKGA API

A Tabela 7 recebe os resultados disponíveis de `cfg3` nas quatro instâncias de treino,
derivados dos registros canônicos e revalidados integralmente. A legenda deixa de
descrever resultados pendentes ou uma amostra planejada; as contagens efetivas,
sementes e hashes permanecem no recorte rastreável. As seis instâncias sem resultados
mantêm os traços. Os valores da Tabela 6 e as notas comentadas permanecem preservados.

O autor adia a campanha BRKGA para a Tabela 7 e solicita registrar suas pendências,
com 20 sementes por instância e 180 s totais. O roteiro permanece na seção de decisões
em aberto de `docs/EXPERIMENTOS.md`. As notas abaixo das tabelas do artigo e seus
marcadores são comentados no LaTeX, preservando o conteúdo sem exibi-lo no PDF.

O autor solicita restaurar o cabeçalho “Faixa”, simplificar os intervalos e explicar
a lista restrita de candidatos nas tabelas de parâmetros. Os resultados BRKGA recebem
estrutura própria na nova Tabela 7, abaixo da Tabela 6, com valores pendentes até a
coleta. A referência histórica ERI-ES passa à Tabela 8. O construtivo permanece apenas
como referência de qualidade para o BRKGA, sem representar sua população inicial.

Por solicitação do autor, o artigo passa a incluir o BRKGA API como método de
comparação, com dois genes por aula e decodificador Python. A Tabela 3 registra a
configuração 3 do racing de seis horas, ainda sem reavaliação independente; a Tabela 4
registra os onze parâmetros temporais e a seleção ALNS `r01_elite004`. O protocolo
completo é de 20 execuções por instância e método, mantendo os resultados observados
como preliminares com dez sementes. O nome da máquina de avaliação é omitido na prosa,
mas hardware, sementes, hashes e distinção entre máquinas permanecem na procedência.
As curvas e a descrição térmica passam a representar a campanha atual; os dados
históricos não são reutilizados como resultados atuais nem alterados no acervo.

## 17/11/2026: Tabela 6 com a campanha temporal concluída

O autor encerra a comparação com instâncias antigas e mantém o legado apenas como
registro. A Tabela 6 do artigo passa a usar as 100 execuções factíveis do perfil `5h`,
com dez sementes por instância, `r01_elite004` e 180 s totais na Brisingr. O recorte
JSON preserva procedência e estatísticas da campanha sem substituir manifestos antigos.
As quatro instâncias de treino ficam identificadas; a independência histórica das
outras seis não é declarada. Entradas, pesos e assinatura do modelo das seis VIX
coincidem com a referência Manual vigente. Não se atribui superioridade à configuração
por comparação com versões anteriores das entradas.

## 17/11/2026: Coleta ALNS reduzida a dez sementes

Antes de iniciar a coleta, o autor solicita uma versão menor para aproximadamente cinco
horas. O perfil `5h` usa dez sementes próprias por instância (100 execuções), com os
mesmos parâmetros selecionados e 180 s totais por execução. Os resultados e a preparação
ficam separados da versão de 20 sementes. Cinco horas são nominais, sem corte global.

## 17/11/2026: Preservar legado e preparar coleta ALNS com a seleção VIX

O autor adia a comparação antiga/nova e solicita preservar parâmetros e resultados
históricos e preparar a execução da configuração nova em toda a base real UFES na Brisingr.
`r01_elite004` e H=4.943 ficam congelados pela seleção VIX, com 20 sementes novas nas dez
reais e 180 s totais por execução. A coleta não retuna parâmetros, não escolhe configurações
nas reservadas e não declara independência histórica do teste. As iniciais do treino são
remedidas sem mudar grades; as seis restantes usam o portfólio construtivo canônico com
seed 42 explícita e custo conjunto. `fo_gulosa_cpp` isolado deixou ALG_20262 incompleta
na verificação de factibilidade, por isso a preparação usa o portfólio padrão do projeto.
O legado foi reunido em pacote autossuficiente, mantendo também o recorte tabelado e
registros incompletos. Nenhuma campanha ALNS de 200 execuções é iniciada na preparação do código.

## 17/11/2026: Exploração BRKGA de seis horas também na VIX

Após informar a conclusão do ALNS na VIX, o autor solicita executar o BRKGA API no
perfil exploratório de seis horas nessa máquina. O mesmo orçamento de 80 avaliações
é habilitado na VIX, com calibração, sementes e resultados separados da Brisingr.
O roteiro preserva a pasta integral do ALNS em ZIP antes de atualizar o repositório;
transferir dados não significa validar a conclusão ou selecionar uma configuração.

## 16/11/2026: Exploração BRKGA de aproximadamente seis horas na Brisingr

O autor solicitou preparar uma sintonia exploratória local para executar pelo terminal.
O perfil `6h` mantém API C++, cinco parâmetros lineares, dois genes, 180 s por avaliação
e as quatro instâncias de treino. Preserva a calibração de 32 execuções, três checks e
solicita 80 avaliações ao irace: 5h45 nominais, sem corte rígido no relógio. Para viabilizar
esse orçamento, declara duas iterações internas e mínimo de duas elites no irace; os
controles automáticos do cenário maior exigem pelo menos 400 avaliações. A calibração,
as sementes e os resultados exploratórios ficam separados dos perfis maiores e da VIX.
Reavaliar elites continua sendo uma etapa posterior, fora das seis horas. Preparar e
validar o perfil não inicia a campanha nem congela uma configuração vencedora.

## 16/11/2026: Sintonia BRKGA independente na Brisingr

Por solicitação do autor, os perfis de 24 horas e uma semana também podem ser executados
na Brisingr. O terminal detecta a máquina ou aceita seleção explícita, preservando a
verificação do ambiente real. Pastas e sementes próprias separam calibração, racing e
seleção dos dados da VIX; a calibração não é reutilizada entre máquinas. Os caminhos e
sementes da VIX permanecem iguais. A comparação final dos métodos continua exigindo
a mesma máquina e o mesmo orçamento. Preparar esse suporte não inicia campanhas.

## 15/11/2026: Sintonia temporal UFES com brkgaAPI

Por decisão do autor, a sintonia BRKGA usa a API adaptada, dois genes e 180 segundos
totais por avaliação. Os perfis de aproximadamente 24 horas (400 chamadas solicitadas)
e uma semana (três rodadas de 1.000) compartilham calibração preservada no treino, com
sementes e manifestos separados. O irace pode completar blocos além do orçamento;
as chamadas realizadas são registradas e protegidas por hash. RCL começa em 2 para
manter influência do segundo gene; população é limitada por medição na VIX. As fixações
vêm das mesmas quatro iniciais selecionadas para o ALNS, já versionadas. Motor e compilação
integram a identidade do protocolo, sem mudar campanhas Python existentes. Seleção de
elites usa 15 sementes novas por instância; avaliação final permanece uma etapa posterior.

## 15/11/2026: Publicar a revisão e encaminhar a execução de 24 horas à VIX

O autor informa ter mandado executar o estudo na outra máquina, a VIXNBK235659,
após a publicação da revisão `44d799bacf4c5d60ac7c20cef935374d4d2af685` na
`main`. O início é informado pelo autor; a fase efetivamente alcançada, o commit
usado na VIX e os resultados ainda dependem da leitura dos registros dessa máquina.
Este registro não declara calibração, racing ou seleção concluídos.

A sequência de decisões que fundamenta essa execução está nas entradas anteriores
deste histórico: revisar os parâmetros do ALNS UFES; adotar onze parâmetros juntos,
com exploração linear e temperaturas inicial/mínima absolutas; comparar os quatro
construtivos com as mesmas 100 sementes nas quatro instâncias de treino; escolher
as melhores grades factíveis de `fo_gulosa_cpp`, com menor seed no empate; realizar
o piloto na Brisingr; e priorizar uma primeira sintonia de aproximadamente 24 horas
para obter dados preliminares, deixando a versão de até duas semanas para depois.

Os trabalhos pendentes foram commitados e integrados às mudanças já publicadas.
A validação local da revisão reuniu 910 testes rápidos, 93 testes direcionados do
fluxo e da regressão, e um teste adicional que reproduziu as quatro grades
selecionadas. Lint, consistência documental e dependências também passaram.
Essas verificações locais não substituem a calibração de tempo na VIX.

O plano executável é `config/ufes/alns_irace_11_vix_24h.json`, pelo comando
`scripts/experimentos/irace_ufes_vix_24h.ps1 -Etapa Executar -MaquinaOciosa`.
Ele prevê remedição local das mesmas iniciais, piloto e confirmação, check do target,
até 360 avaliações do irace e reavaliação de todas as elites distintas e da referência
com três sementes por instância de treino. As seis instâncias reservadas permanecem
fora desta execução. Os tempos da Brisingr não são usados como medições da VIX.

As evidências esperadas ficam em
`outputs/ufes/alns/irace/alns_ufes_11_vix_24h/`: `fluxo.json`, preparação local,
manifestos, logs e checkpoints da sintonia, registros e resumo da seleção.
O próximo marco é conferir esse conjunto, incluindo revisão, ambiente, completude,
factibilidade, FO e tempo, antes de declarar uma configuração selecionada.
Durante a execução e eventual retomada, conservar a revisão e as dependências
originais da campanha; atualizações documentais posteriores não exigem atualizar
o checkout em execução.

## 15/11/2026: Autorizar a primeira sintonia de 24 horas na VIX

O autor autoriza registrar os trabalhos pendentes e publicar a revisão para executar
na VIX dedicada: uma rodada com 360 avaliações, onze parâmetros juntos e lineares,
seguida de todas as elites distintas e da referência em três sementes nas quatro
instâncias de treino. A avaliação final reservada não faz parte desta versão.

O fluxo `irace_ufes_vix_24h.ps1` exige a mesma revisão durante toda a execução. Mede
localmente as quatro sementes de construção selecionadas, sem aceitar outra grade,
e calibra/ confirma na VIX antes do racing. Os tempos da Brisingr não são transferidos.
B permanece 80–140; vazão insuficiente interrompe o fluxo antes da sintonia. Piloto,
confirmação, check, racing e seleção somam 23h21 nominais, com 39 minutos de margem
para os demais custos. O teto por chamadas não promete término rígido em 24 horas.
Todas as evidências e tentativas são preservadas; a retomada verifica hashes,
revisão e ambiente. O plano e os blocos de sementes estão em
`config/ufes/alns_irace_11_vix_24h.json`.

## 15/11/2026: Dimensionar duas versões do próximo irace

O autor define 24 horas para a primeira versão, por precisar dos dados, e até duas
semanas para a segunda. Mantêm-se Brisingr, execução sequencial, 180 s por avaliação,
H=3.667, B=80–140 e os onze parâmetros conjuntos e lineares.

A proposta inicial é uma rodada de 360 avaliações (18 h), seguida da reavaliação de
todas as elites e da referência em três sementes nas quatro instâncias (até 3,6 h),
com 0,15 h para check e 2,25 h de margem. O resultado é preliminar.
A proposta ampliada usa três rodadas de 1.600 avaliações (240 h), vinte sementes
para selecionar entre todas as elites e a referência (até 64 h), checks de 0,45 h
e margem de 31,55 h. O irace 4.4.3 instalado confirmou mínimo de 300 avaliações
e até cinco elites por rodada com o cenário atual. Não se executou o ALNS nem o irace
para dimensionar esses limites. Os valores e sementes propostas ficam em
`config/ufes/orcamentos_irace_11_brisingr.json`.

As versões terão campanhas e sementes próprias, sem modificar manifestos antigos.
Os tetos abrangem sintonia e seleção no treino; avaliação final fica separada.
O limite de chamadas não é prazo rígido de relógio: a janela deve ser acompanhada.

## 15/11/2026: Calibrar e confirmar o ALNS temporal na Brisingr

A revisão `434dd49` executou 24 ensaios nas quatro iniciais selecionadas, com sementes
611001/611002 e perfis referência, leve e amplo. O mínimo de 914 iterações sustenta
B até 182 pelo critério declarado; mantém-se o intervalo aprovado 80–140. O horizonte
fixado é a mediana de 3.667 iterações, com 180 s totais por avaliação e paralelismo 1.
Nove ensaios melhoraram após 90 s; não se afirma optimalidade desse orçamento.

O plano foi registrado em `56badfb` e confirmado em oito ensaios com sementes
611101/611102: mediana de 3.517 iterações e média contabilizada de 180,51 s.
As 32 soluções foram factíveis e reavaliadas sem divergências; as alocações das
iniciais são idênticas às escolhidas. O vínculo de professores fixos acrescentado
pelo carregador canônico foi conferido, sem editar iniciais ou registros.
Código, entradas e dependências permaneceram constantes durante as medições.

O conjunto completo fica em
`outputs/ufes/alns/campanhas/piloto_calibracao_brisingr_20261115/`, com cópias integrais
conferidas por hash, auditorias, curvas e estimativas de custo. As fases consumiram
95,14 minutos reais. A calibração vale somente na Brisingr; os onze parâmetros e
suas faixas continuam conjuntos e lineares. O orçamento por avaliação está fechado;
quantidade de avaliações e rodadas fica pendente do teto total de tempo do autor.
Nenhuma rodada de irace foi iniciada.

## 15/11/2026: Autorizar revisão científica e piloto ALNS na Brisingr

O autor autoriza registrar a revisão dos onze parâmetros e executar o piloto local
na Brisingr com as quatro iniciais selecionadas. O checkout preparado conserva os
trabalhos independentes do desenvolvimento. A medição começa com 180 s, duas sementes
pareadas e configurações de referência, leve e ampla, em execução sequencial.
Orçamento, B e horizonte dependem da medição e da repetição da referência calibrada.
Os registros completos devem ser preservados fora do slot substituível; a calibração
vale para a Brisingr. Esta autorização não inicia o racing do próximo irace.

Validação do checkout preparado: 143 testes direcionados passaram, além das 23
declarações documentais e `pip check`. A Toy congelada reproduziu FO 40→35,
factibilidade, componentes, 11 aulas alteradas e as 740 iterações. Nenhum byte do
modelo protegido, das instâncias ou dos pesos foi modificado. O ambiente registra
21 distribuições adicionais ao lock, preservadas no snapshot; as dependências do
lock e o Python 3.11.9 permanecem iguais aos do estudo das iniciais.

## 15/11/2026: Fixar as iniciais do próximo irace UFES pelo estudo construtivo

O autor escolhe `fo_gulosa_cpp`, menor FO factível e menor semente no empate, a partir
do estudo completo `construtivos_treino_100_brisingr_20261115` (revisão
`4621f47d05d79b8a584b03460cfc7e1336d07b4d`). As iniciais são ALG_20232/1035/1505,
ALG_20241/1086/195, VIX_20232/1010/355 e VIX_20241/1035/155 (instância/seed/FO).
As grades são promovidas dos registros salvos após reavaliação canônica, sem nova busca.

O plano dos onze parâmetros e os pilotos reutilizam esse conjunto e conservam a escolha
ao gerar o planejamento calibrado. O tempo creditado vem da construção escolhida e sua
avaliação, na Brisingr; outra máquina exige medição explícita. Os hashes, a revisão e
o ambiente de origem ficam registrados. A coleção completa do estudo e as iniciais
históricas/Toy são preservadas para auditoria e reprodução; somente quatro iniciais são
ativas no novo plano. O racing continua dependente dos pilotos e da revisão commitada.

## 15/11/2026: Manter duas chaves por aula no BRKGA UFES

O autor decide manter prioridade e escolha da alocação em genes separados após o piloto
pareado `chaves_ufes_treino_brisingr`. Uma chave compartilhada é válida e reduz o vetor,
mas acopla duas decisões do decodificador. A escolha de duas chaves se apoia no desempenho
medido, sem alegar que o BRKGA exige essa representação ou que a causa foi isolada.

Foram quatro instâncias de treino, 30 sementes por instância e variante e 120 s por
execução na Brisingr, com parâmetros iguais. Revisão experimental
`bbec0c93a0dd4085b0d12e91c67fe9c288fd1c45`, Python 3.11.9 e plano SHA-256
`87588bd3cf5415648042edb5b17c133a20aea7ee3ef813088fe86063e3142d1e`.
Coleta encerrada às 14h18 e repetições às 14h26 (UTC−03).

Os pares ALG_20241/2026111523 e VIX_20232/2026111526 foram repetidos integralmente por
suspensão do Windows. A tentativa 2 substitui a 1 independentemente da FO, conforme pedido
prévio. As quatro execuções originais permanecem com hashes íntegros: 244 registros
preservados, 240 selecionados, 120 pares completos. A análise oficial desta decisão é
`analise_repeticao_suspensao/`, dentro da campanha no checkout isolado `brkga-coleta`.
A pasta `analise/` conserva o resumo da seleção original e não sustenta esta decisão.

Ambas as variantes tiveram 100% de factibilidade. As médias de FO de uma/duas chaves
foram 1.711,33/1.635,00 (ALG_20232), 278,83/255,67 (ALG_20241), 372,50/309,67
(VIX_20232) e 260,83/226,67 (VIX_20241). Duas chaves reduziram a média em 4,46%,
8,31%, 16,87% e 13,10%, com 108 vitórias, 11 derrotas e um empate nos pares.
Wilcoxon bilateral exato com Holm nas quatro instâncias teve todos os p ajustados abaixo
de 0,003. O teste dos sinais confirmou a direção após Holm (todos p ≤ 0,0162).
Tempo até a primeira factível e avaliações por segundo não apresentaram diferença
estatisticamente detectável, sem concluir equivalência.

Tabela, gráfico e justificativa ficam no
[guia do BRKGA](docs/BRKGA_E_CPLEX.md#resultado-revisado-e-escolha-da-representação).
O PDF de até duas páginas para os professores é um derivado em
`docs/gerados/brkga_duas_chaves_ufes.pdf`. A documentação é atualizada no desenvolvimento,
preservando código, dependências e registros do checkout experimental.
O piloto não mede frequência de desempates, não prova superioridade fora do treino
e não substitui a calibração temporal ou a avaliação final. O solver permanece inalterado.

## 15/11/2026: Base de conhecimento consolidada nos guias existentes

A revisão das conversas de parâmetros, construtivos, chaves BRKGA, Manual e Drive
identificou orientações incompatíveis entre os índices e os guias. O roteiro paralelo
`RETOMADA_CAMPANHA_UFES.md` foi removido: previa repetir `r03_c374` como próxima campanha
e mantinha recálculos já concluídos como pendências. O guia de experimentos concentra
o fluxo temporal dos onze parâmetros, o alcance do executor legado e a comparação Manual.

README e AGENTS distinguem o espaço implementado da calibração ainda pendente,
iniciais históricas de conjuntos compatíveis e aprovação de dados de auditoria de
exposição. A ausência de influência não foi declarada para os lotes ALNS de novembro:
essa confirmação continua com o autor. O lançador BRKGA aponta para a coleta isolada;
não se alteram suas fontes nem se reúnem tempos entre máquinas.

Cadastro atual e reconstrução Manual deixam de repetir valores de versões substituídas.
Detalhes históricos únicos foram transferidos para a entrada correspondente deste
CHANGELOG, mantendo evidências e fontes. Os PDFs do Drive são derivados dos guias;
não se cria outra base Markdown para mantê-los. Esta consolidação não muda modelo,
algoritmos, dados, parâmetros, iniciais ou resultados experimentais.

Validação: 19 testes de documentação/workflow aprovados, 23 declarações conferidas
contra o código e 137 links locais/seções válidos em 24 documentos ativos.
Nenhuma busca ou teste de solver foi executado durante a coleta BRKGA em andamento.

## 15/11/2026: Estudo dos construtivos com 100 sementes compartilhadas

O autor escolheu 100 sementes iguais nos quatro construtivos e somente as quatro
instâncias de treino. O padrão 1001–1100 gera 1.600 construções, sem seed extra de
referência e sem ALNS. Instâncias reservadas são recusadas para essa escolha.
`--conferir` mostra a matriz antes da execução; a campanha exige revisão limpa e Python 3.11.9.
O autor autorizou registrar esta revisão isolada em commit próprio e executar na Brisingr,
mantendo seus tempos separados dos coletados na VIXNBK235659.

O estudo conserva grades e avaliações na coleção SQLite, confere hashes do CSV e do
manifesto e recupera resultados já salvos ao retomar. Congela também pesos e protocolo.
A análise passa a parear pela semente: sinais exatos para a ordem de qualidade e Wilcoxon
da FO nos pares factíveis, com Holm por instância. Postos são calculados dentro da semente;
Friedman mantém instâncias como blocos. Matrizes incompletas não produzem testes de escolha.
Esse estudo não altera o algoritmo construtivo nem renova iniciais de produção.
Validação: 20 testes direcionados aprovados, incluindo execução na Toy, equivalência
com a construção canônica, retomada, persistência, análise pareada e proteção congelada
do ALNS. Ruff aprovado. O verificador documental do checkout isolado acusa apenas a ficha
de parâmetros ausente (derivado ignorado pelo Git); passou no checkout de desenvolvimento.


## 15/11/2026: Consulta visual UFES e organização no Drive

O autor solicita uma grade Excel por instância UFES, incluindo Toy, com `r03_c374`,
somente para inspeção visual. O executor de consulta constrói iniciais novas em etapa
explícita, conserva o resfriamento histórico e usa 180 s de busca por instância. Marca
as seis reservadas como consulta sem seleção ou avaliação final, registra os hashes e
usa o avaliador/exportador canônicos. Não renova as iniciais de produção nem retoma
campanhas históricas. Os artefatos de consulta são entregues no Drive, nas pastas por
assunto; a evidência canônica permanece no armazenamento local do projeto.

## 15/11/2026: Implementação térmica absoluta e preparação do espaço conjunto

O ALNS UFES passa a receber somente temperatura inicial e mínima na configuração
ativa. Deriva a taxa geométrica de `(Tmin/T0)^(1/H)`, com horizonte inteiro do protocolo,
resfriamento por iteração e piso após H. Os 46 campos ativos não incluem os cinco
campos térmicos retirados. A representação legada explícita preserva os 51 nomes e
os cálculos dos controles, sem alterar ITC nem as fixtures científicas.

O novo espaço `alns_ufes_11` explora conjuntamente os onze domínios aprovados, todos
os reais lineares. A referência 50/0,05 é exploratória. O plano-base de 180 s e H=740
é preparatório, com iniciais pendentes; a calibração temporal continua obrigatória.
O perfil de piloto `faixas` contém 21 configurações com um fator variando por vez,
incluindo os pontos de amostra, ruído e bordas combinados. Ele não gera H/B nem
amplia os domínios automaticamente. O perfil de vazão calibra esses fatores.

As avaliações do novo cenário conservam trajetória, tempos de operadores, parâmetros
nominais/efetivos, FO por componente, factibilidade, faltantes, orçamento, sementes
distintas e identificação do código. O piloto ALNS isolado mantém seus registros e
iniciais; a prova de calibração confere também espaço, temperaturas e hashes dos
arquivos de referência/domínios. Registros e iniciais devem acompanhar o resumo ao
preservar evidência fora do slot descartável.

A `.venv` existente funciona com Python 3.11.9 fora da restrição do sandbox à Store.
`pip check` passou e todas as versões do lock coincidem. Não foi necessário recriar
o ambiente; o snapshot registra 21 distribuições adicionais, a conferir antes da
campanha. R 4.6.1 e irace 4.4.3 foram confirmados.

Validação: 852 testes rápidos passaram; quatro falhas preexistentes continuam
expondo a divergência entre as instâncias reais atuais e suas iniciais de setembro.
Os testes térmicos e controles congelados passaram, inclusive trajetória e RNG;
o fluxo do acervo reproduziu exatamente FO 40→35, componentes e 11 aulas alteradas.
A nova configuração, nos mesmos bytes Toy e sementes 42, também produziu FO 35,
factível, em 740 passos, mas com 12 aulas alteradas desde a inicial e grade diferente.
Isso verifica execução e registro, sem conclusão de desempenho. A integração R,
target/cache, persistência e calibração foi exercitada em testes próprios.

Nenhum modelo protegido, entrada, inicial ou controle congelado foi reescrito.
Não foi iniciada campanha científica nem feito commit para contornar a exigência
de revisão limpa. A execução científica exige nova revisão preparada, iniciais
compatíveis e pilotos na máquina de campanhas.

---

## 15/11/2026: Decisão de sintonia conjunta dos 11 parâmetros ALNS UFES

O autor decidiu sintonizar os 11 parâmetros juntos, sem rodadas separadas para
controle geral e operadores. Os mecanismos interagem: os operadores alteram as
candidatas avaliadas pelo SA e pela seleção reativa, e seu custo muda a quantidade
de iterações disponível sob limite de tempo. Os pilotos permanecem como validação
das faixas e do protocolo, sem constituir sintonia por blocos.

As faixas exploratórias aprovadas são: `fracao_destroy` real 0,05–0,40;
`worst_sample_size` inteiro 12–48; `destroy_kappa` real 1–10; `repair_k_regret`
inteiro 2–8; `repair_noise_insercao` real 0–0,20; `repair_noise_prioridade` inteiro
0–12; `selecao_reativa_b` inteiro 80–140 como referência a confirmar no piloto
temporal; `selecao_reativa_delta` real 0,5–12; `temperatura_inicial` real 10–500;
`temperatura_minima` real 0,001–5; e `penalidade_nao_alocada` real 100–10000.
Todos os reais usarão exploração linear, sem escala logarítmica. Os pilotos
combinados confirmam custo e limites; as ampliações de kappa e regret não estão
aprovadas automaticamente.

A nova configuração térmica terá somente temperatura inicial e mínima absolutas,
com resfriamento geométrico por iteração. A taxa será derivada de
`(Tmin/T0)^(1/H)`, com H fixado pelo protocolo. Modos térmicos, fração de piora
inicial, razão de declínio e taxa como entrada deixam a configuração ativa.
A escolha simplifica a configuração e substitui as duas dimensões térmicas
relativas, mantendo duas dimensões de temperatura; seu efeito precisa ser validado.

O piso de destruição fica em 3, beta em 1 e os portfólios completos. A proposta
anterior de sensibilidade de beta foi encerrada pela decisão de mantê-lo fixo.
A escala de ruído mantém `None`, com estimativa atual 550. Destruição decrescente,
penalidade adaptativa e reaquecimento permanecem desligados. A remoção do código
da destruição decrescente e de seus dois dependentes fica para depois.

O guia e a ficha de revisão consolidam as decisões; o solver, os cenários
executáveis e as campanhas permanecem sem alteração nesta consolidação. A
implementação térmica, o novo cenário e os pilotos continuam pendentes. Nenhuma
busca ou sintonia foi executada para registrar a decisão.

---

## 14/11/2026: Matriz de parâmetros ALNS UFES para revisão do autor

O inventário dos 51 parâmetros passa a apresentar efeito, referência selecionada a
740 iterações, faixa de exploração, recomendação e justificativa no guia do espaço
de busca e na ficha corrente. A matriz distingue domínios vigentes, a proposta
histórica de amostras 12/24/48 e hipóteses novas de sensibilidade. Nenhuma nova faixa
ou alteração do método foi aprovada ou executada nesta revisão.

A aba de revisão oferece campos vazios para decisão, faixa aprovada e observação
do autor, preservados quando as abas técnicas são regeradas. A conferência do código
identificou `checar_regras_de_dominio` como compatibilidade sem efeito: as verificações
são incondicionais. A classificação documental fica em nove fixos ativos e 27
inertes/sem sobreposição, mantendo os 51 nomes e os dez parâmetros do cenário.

O parecer técnico recomenda onze dimensões na próxima sintonia temporal: manter as
dez e acrescentar `worst_sample_size`, com faixa inteira proposta 12–48 e piloto de
custo prévio. `destroy_beta` fica para sensibilidade e `repair_p_max_noise` permanece
na estimativa atual nesta proposta. O Excel distingue explicitamente inclusão e
exclusão da próxima rodada; a decisão do autor permanece em aberto.

A consulta aos chats confirmou, em “Avaliar parâmetros do irace”
(`01a08bf9-f7ce-75d0-8408-775a20eff49e`), a aprovação de 10/09 da entrada de kappa e B
e da saída do piso da sintonia. Não foi localizado o pedido de três inclusões
adicionais lembrado pelo autor. “Organizar planilha reunião” depende de 12 imagens
não disponibilizadas pelo leitor de histórico; esse limite está indicado na ficha.

---

## 15/11/2026: Leitura das iniciais históricas e revisão para publicação

A revisão de publicação identificou quatro falhas preexistentes: as iniciais de produção
de treino exigiam hashes antigos, mas o leitor procurava somente as entradas atuais.
As quatro fontes exatas já estavam versionadas; o consumidor agora as localiza por hash,
sem alterar dados, modelos ou manifestos. Os testes conferem a identidade dos bytes e a
recusa de cópias adulteradas. Avisos de lint em imports também foram corrigidos.

## 15/11/2026: Piloto pareado dos motores BRKGA no treino

O piloto na VIXNBK235659 compara Python e brkgaAPI adaptada com o mesmo decoder e duas chaves,
sem substituir a campanha de representação. Dez sementes novas por instância, 120 s
por braço e ordem balanceada permitem investigar FO factível e vazão com custo menor
que uma avaliação competitiva. Código, entradas e compilação ficam congelados; pares
interrompidos são repetidos integralmente. A coleta é explícita e exige revisão limpa.
Um guia PDF reproduz uma decodificação da Toy para explicar representação e integração.

## 15/11/2026: Integração híbrida experimental com brkgaAPI

Por solicitação do autor, a API C++ de Toso e Resende foi integrada em checkout e
ambiente separados, mantendo duas chaves por aula e o decodificador UFES Python.
A finalidade é dar procedência externa ao motor evolutivo e permitir avaliar a
integração sem substituir a campanha Python. A API recebe adaptação explícita para
classificação lexicográfica e interrupção segura, com fontes upstream preservadas,
hashes, compilador e patch rastreáveis. Ganho de velocidade não é presumido.

## 14/11/2026: Protocolo da comparação de chaves BRKGA no treino atual

Por solicitação do autor, a comparação de uma e duas chaves foi preparada sem executar
construtivos nem buscas. O protocolo fixa os hashes das quatro entradas atuais de treino,
30 sementes propostas distintas do piloto histórico, 120 s por braço e os mesmos parâmetros
BRKGA. A pergunta principal é a qualidade factível sob orçamento comum; tempo até alvos
pré-especificados e avaliações por segundo complementam a análise, sem presumir equivalência.

O autor também autorizou preparar uma primeira coleta na Brisingr. Há perfis separados
para Brisingr e VIXNBK235659, com sementes, referências e campanhas distintas, mantendo
o mesmo desenho. Os resultados e tempos não são agrupados entre máquinas. Um menu PowerShell
permite selecionar conferência, referências, preparação, execução, análise ou fluxo completo;
abrir o menu não inicia buscas.

O fluxo separa conferência somente leitura, congelamento do plano, execução e análise.
Exige referências novas e compatíveis com semente 42, revisão commitada e ambiente
preservado; nenhum conjunto antigo é modificado. Blocos sorteados e balanceados mantêm os
braços adjacentes, em processos distintos. Na retomada, um par incompleto é repetido por
inteiro e as tentativas anteriores ficam preservadas. A análise usa somente pares integrais,
registra insucessos e censura, e não produz testes inferenciais antes de completar a matriz.
As sementes ainda exigem conferência nas duas máquinas; não houve campanha neste preparo.

---

## 14/11/2026: Salas da referência escolhidas pela factibilidade

O autor autorizou resolver as ambiguidades de sala/laboratório pela factibilidade da
reconstrução, sem exigir confirmação do local histórico de cada encontro. O fluxo existente
de alocação de salas foi executado no Python 3.11.9 com as entradas vigentes, preservando
dia, horário e professor da referência. Os seis TXT passaram pela validação completa.
Nas quatro VIX de 2025/1 a 2026/2, a FO é 1560, 1325, 1295 e 1555. Dos 312 encontros,
210 usam um local publicado, 69 foram reatribuídos e 33 receberam um recurso do cadastro
por ausência de local publicado nele. As escolhas e suas fontes estão em
`outputs/ufes/referencia_ufes/salas/`; os hashes estão no manifesto da mesma pasta.

Esses resultados usam a turma regular já adotada nas entradas, e não o antigo recorte de
exclusão de todas as subturmas decimais. A escolha automática é uma simplificação declarada,
não evidência da ocupação histórica. Nenhuma entrada, capacidade, restrição ou peso foi
alterado nesta execução. Os CSV, TXT, Excel e PDF do artigo e da dissertação foram atualizados.
O cálculo agora gera `resultados/valores_manual.tex`, consumido pelos dois documentos, e
recusa publicar valores de grades incompletas ou infactíveis. A reavaliação de TXT verifica
os hashes de suas fontes e saídas. `verificar_resultados.py`, na mesma pasta isolada, confere
sem escrever os hashes, as alocações e as parcelas. A tabela Manual foi incluída na dissertação
com explicitação das simplificações. O fechamento desse processo é independente da comparação
futura com campanhas dos algoritmos na mesma versão das entradas.

---

## 11/11/2026: LabGrad3 com 45, LabGrad4 desde 2024/1 e docentes padronizados

Por decisão do autor, para resolver as grades UFES que ficaram infactíveis com o cadastro novo:
`LabGrad3` passou a 45 lugares em todas as VIX, e `LabGrad4` (45) passou a existir também em
VIX_20241 (de 2024/1 em diante; VIX_20232 não o tem). Teste numa cópia: as seis grades UFES de
Vitória ficam factíveis (VIX_20232 1170, VIX_20241 945, VIX_20251 1560, VIX_20252 1325, VIX_20261
1295, VIX_20262 1555) e o construtivo (semente 42) gera inicial factível nas dez instâncias.

Padronização cosmética, também pedida pelo autor:
- ALG_20262: cabeçalho `Periodos_por_dia` trocado por `Horarios_por_dia`, como nas demais.
- Docentes de Vitória com o mesmo identificador em todos os semestres: `PRIMEIRO_ÚLTIMO` nome
  (`professor_token` do gerador comum). VIX_20251 usava nomes completos porque o gerador trocava
  todos os nomes quando dois docentes colidiam (`VINICIUS FERNANDES SOARES MOTA` e `VINICIUS CANDIDO
  MOTA`); agora só os homônimos da constante `HOMONIMOS` usam `PRIMEIRO_PENÚLTIMO_ÚLTIMO`, em todos os
  semestres (VIX_20262 passou de `VINICIUS_MOTA` a `VINICIUS_SOARES_MOTA`), e uma colisão nova
  interrompe a geração. Nas VIX do ERI-ES, o primeiro nome foi trocado pelo identificador das VIX
  novas quando nome e disciplina apontam um único docente do DI nas ofertas de 2025/1 a 2026/2:
  ANDRE (PROG2) `ANDRE_PACHECO`; BERILHES `BERILHES_GARCIA`; BOERES e CLAUDIA (MP) `MARIA_BOERES`;
  FILIPE `FILIPE_MUTZ`; FLAVIO (IA) `FLAVIO_VAREJAO`; GIOVANNI `GIOVANNI_COMARELA`; JADIR e JADIr
  `JADIR_LUCAS`; MAGNOS `MAGNOS_MARTINELLO`; MONALESSA `MONALESSA_BARCELLOS`; PATRICIA
  `PATRICIA_COSTA`; ROBERTA `ROBERTA_GOMES`; RODOLFO `RODOLFO_VILLACA`; RODRIGO `RODRIGO_GUIMARAES`;
  ROSANE `ROSANE_OLIVEIRA`; THIAGO (PROG1) `THIAGO_SANTOS`; VINICIUS (PROG1) `VINICIUS_SOARES_MOTA`;
  VITOR `VITOR_SOUZA`; ZAMBOM `EDUARDO_ZAMBON` (único docente do DI com esse sobrenome, grafado com N).
  Ficaram como estão, por falta de evidência: `JOAOPAULO` (dois docentes do DI com esse nome) e `JOSE`
  e `VERUSKA` (nenhum docente do DI com esse nome nas ofertas de 2025/1 a 2026/2). Genéricos
  `DPT<DEP>_prof_NN` viraram `PROF_<DEP>_NN` (DPSEST e DPTSTA como STA). Em nenhuma instância dois
  docentes passaram a ter o mesmo identificador, então o problema de otimização é o mesmo. Alegre já
  usava o mesmo primeiro nome entre semestres.

| Instância | SHA-256 anterior | SHA-256 novo |
|---|---|---|
| ALG_20262 | `0e49b9c37371b5a4db693bf72fc82a20a93967c20f33c6cb9b9eaaf2f3c905c5` | `ad866a7b08b72d3414870564aaf4fc9632c1584a90a5d07ac77417a280ad00f2` |
| VIX_20232 | `81f920fd5db4ad74f4018ba98630a9c79c34983d4c5ae0c63ccbaff127498b62` | `7c06bc087ef73d70b2c32dd9e5630809961aa3e89a0ddce42d187f6a89121287` |
| VIX_20241 | `e85ad5c066d048b50549ec25a46c7e1a0f35886745174f62b32162f4b16849bf` | `46c51e135aa50db399527bd8e7e3b3f1981df905acdc416df7e66f82032393a1` |
| VIX_20251 | `1075571a81c22c4484f0699de6659c0046bf674f134e97b2176542352172a34b` | `d2e9a57cad0dd6bda50fa48b80cc21eeb481f993cbb346abbc465eccb7c274be` |
| VIX_20252 | `a19a7efac4b567d8341d4aa0f212558b68ae97d0e312ae8e91a62a84eb408194` | `23a5517c0ab032c77e6cf4e9e602dc26ff92e7d39062a2913465d99590aab900` |
| VIX_20261 | `4a358d0d2e098e2138d65d72022af84472866cc84fc6d3b23a39c55d6410291e` | `34385326dc805b60164f224ff7b0b11eae2d39e240f42cc36f04c55c6e7d84e2` |
| VIX_20262 | `53847a55b662095cacce035b2002b3166173d001dac602f5db171cba522cdd17` | `2f89a2010249ffd7cd37939dd2a19ac1531ad4d09747c09bd5e5c64de1bf3de6` |

As quatro VIX novas e suas referências foram regeradas pelo gerador; VIX_20232 e VIX_20241 editadas e
suas referências regeradas por `referencia_vix_antigas.py`. Versões anteriores em
`data/instances_historicas/ufes/v20261111_professores_labs`; protocolo, manifestos, README dos dados e
teste de recursos atualizados. FO UFES, planilhas e artigo ainda não foram recalculados.

---

## 11/11/2026: Laboratórios de Alegre padronizados e LabGrad2 confirmado com 30

O autor informou o cadastro dos laboratórios de Alegre: `lab2` com 35 lugares e `lab3` com 40, em
todas as instâncias (antes `lab2` 35, 35, 30 e 30 e `lab3` 35, 35, 40 e 40 em 2023/2, 2024/1, 2026/1
e 2026/2). Em ALG_20241, `Lab7` foi renomeado para `lab7`, erro de digitação: o padrão de Alegre é
`lab<n>` em minúsculas. `lab1` (40), `lab6` (20) e `lab7` (20) não mudam. O autor também confirmou
`LabGrad2` (Vitória) com 30 lugares como valor final, encerrando a divergência com a informação de
09/11/2026 (40).

| Instância | SHA-256 anterior | SHA-256 novo |
|---|---|---|
| ALG_20232 | `91a5fd640d51d3ea1c3227dfcf88b195461e721121844e31ab1e66cf658e9e9b` | `78d7c0e4a7057abe072a2e46213db5670d6cf1c07bca7380c4cd025d0ccf4c7b` |
| ALG_20241 | `ba9474d58b5f0ba0947fb5d9a12c63fd99056e7ee5362f7846a89e18779c596d` | `190c74af316636bda3415b713a41e49bb230ffa6cf24bea872943851406b9877` |
| ALG_20261 | `10a963d04e50a563a420b7dbd55f6caded0c1c6768c01131add26b86b2966a7a` | `987fb1fca21e818172e2de25fb1a2073d5ac40926f816793bac23be1896807ab` |
| ALG_20262 | `ddc6755588f78a4d69e95573f0134078ec9c403f9a857c345ed6baba75c672b2` | `0e49b9c37371b5a4db693bf72fc82a20a93967c20f33c6cb9b9eaaf2f3c905c5` |

Versões anteriores em `data/instances_historicas/ufes/v20261111_alegre_labs`; protocolo com os novos
hashes de ALG_20261 e ALG_20262 (teste).

---

## 11/11/2026: Cadastro de salas de Vitória padronizado e S9 de Alegre corrigido

A professora da UFES informou o cadastro de Vitória, aplicado por decisão do autor a todas as VIX,
de treino e de teste: `Sala104`, `Sala108`, `Sala201`, `Sala204`, `Sala207` e `Sala208` com 55
lugares; `Sala202` e `Sala206` com 40; `LabGrad1` 44, `LabGrad2` 30, `LabGrad3` 40. `LabGrad4` (45),
`CT13_Sala2` (30) e `CT13_Sala10` (40) só existem nas instâncias de 2025/1 a 2026/2. Nas VIX de treino
(ERI-ES) os laboratórios `Lab1`, `Lab2` e `Lab3` foram renomeados para `LabGrad1`, `LabGrad2` e
`LabGrad3`, inclusive na sala fixada de FISEX em VIX_20232; nenhum dado de entrada usa mais o nome
`Lab1..3`. Motivo: a auditoria de 11/11 encontrou a mesma sala com capacidades diferentes entre
instâncias (ex.: `Sala104` com 40 em 2023/2, 20 em 2024/1 e 55 nas novas), e a sintonia do irace será
refeita; treino e teste passam a ter o mesmo cadastro físico.

Mudanças de valor: nas VIX de treino, todas as salas exceto `Sala206`, `LabGrad1` (40 para 44) e
`LabGrad2` (40 para 30, revertendo a correção do mesmo dia); nas VIX novas, só `LabGrad1` (45 para 44)
e `LabGrad2` (40 para 30, revertendo a correção de 09/11/2026, que se baseara em outra informação de
professores). Gerador comum (`LABS` em `scripts/dados/gerar_instancia_cc_20262.py`) atualizado e
conferido: regenera as quatro VIX novas e as referências byte a byte iguais (a menos do fim de linha).
Em Alegre, `S9` passou de 35 para 40 em ALG_20262, como já estava em ALG_20261; em 2023/2 e 2024/1 a
capacidade era menor (35) e foi mantida. `S4` foi confirmada como está.

| Instância | SHA-256 anterior | SHA-256 novo |
|---|---|---|
| ALG_20262 | `ffc11bffc23f2084b5eac3954eb49478acf5a9180946c6fbbe9ecb9b361f7733` | `ddc6755588f78a4d69e95573f0134078ec9c403f9a857c345ed6baba75c672b2` |
| VIX_20232 | `75b9c61d5f5b96af3f106350cec9e70970281d992033259f98df9149c9c414a1` | `81f920fd5db4ad74f4018ba98630a9c79c34983d4c5ae0c63ccbaff127498b62` |
| VIX_20241 | `958e77c44beeba1f7f28aceedc9170c19f20baeb2bb0d9eea5dc44c09b05fab7` | `e85ad5c066d048b50549ec25a46c7e1a0f35886745174f62b32162f4b16849bf` |
| VIX_20251 | `6bc31815e3ab31ccedf239e74c759d7d7288fd2d1d915674af14f929b46b0ef0` | `1075571a81c22c4484f0699de6659c0046bf674f134e97b2176542352172a34b` |
| VIX_20252 | `deeda0a2cad189ded91a17eafd7d0320b55b735bd954b07a19b04627f49a7c97` | `a19a7efac4b567d8341d4aa0f212558b68ae97d0e312ae8e91a62a84eb408194` |
| VIX_20261 | `41be4c4d7b4cd9a5b73d3eb6113ad59e3f257b72659c2cd99fd490cc0069fbd4` | `4a358d0d2e098e2138d65d72022af84472866cc84fc6d3b23a39c55d6410291e` |
| VIX_20262 | `067ab9226f68a5fe200e12b47583e63458366ff7697252a24a9e28e117459284` | `53847a55b662095cacce035b2002b3166173d001dac602f5db171cba522cdd17` |

Versões anteriores em `data/instances_historicas/ufes/v20261111_pre_padronizacao`; protocolo com os
novos hashes de ALG_20262 e das quatro VIX de teste. Manifestos dos pacotes VIX atualizados. Teste numa
cópia (nada gravado em `outputs/`): o construtivo gera inicial factível nas dez instâncias; a grade UFES
de VIX_20241 volta a ter 1 RFt6 e a de VIX_20251 passa a ter 2 RFt6 (turmas L de 45 alunos
disputando o `LabGrad4`). FO UFES, planilhas e artigo ainda não foram recalculados.

---

## 11/11/2026: Lab2 com 40 lugares nas VIX de treino (VIX_20232 e VIX_20241)

A grade UFES de 2024/1 tinha 1 violação RFt6 inevitável na VIX_20241: na segunda 11h-13h há três
aulas tipo L de 40 alunos (PIC2 no LabGrad3, Programação Básica Lab no laboratório do CT2, fora do
cadastro, e Estrutura de Dados de EC na Sala 208) e a instância do ERI-ES só tinha dois
laboratórios com 40 lugares (`Lab1` e `Lab3`; o `Lab2` tinha 20). Os professores da UFES já haviam
confirmado em 09/11/2026 que o LabGrad2 do CT9 comporta 40 alunos, correção aplicada só às VIX
novas. Por decisão do autor, a mesma correção vale agora para VIX_20232 e VIX_20241 (única linha
alterada em cada TXT); as demais capacidades do ERI-ES não mudam. Com isso a grade de 2024/1 fica
factível, FO 945 (antes 950 com a violação; só a estabilidade de sala muda), e a de 2023/2 segue
1170. Teste prévio com todas as capacidades alinhadas às VIX novas deu a mesma FO.

| Instância | SHA-256 anterior | SHA-256 novo |
|---|---|---|
| VIX_20232 | `1d76852b9f91b8d48222a74c46bc2787042663518dac848549ca9693c20be834` | `75b9c61d5f5b96af3f106350cec9e70970281d992033259f98df9149c9c414a1` |
| VIX_20241 | `fbb27b6a5917d75477717789eb9a42927931c427b9dca598e1bb68b1c815bd22` | `958e77c44beeba1f7f28aceedc9170c19f20baeb2bb0d9eea5dc44c09b05fab7` |

São instâncias de treino: a sintonia do irace e as campanhas anteriores usaram a versão com 20
lugares, preservada em `data/instances_historicas/ufes/v20261111_lab2_20`. Os parâmetros
selecionados continuam válidos como registro da sintonia; a campanha nova usa a versão atual.

---

## 11/11/2026: VIX novas só com a turma regular do semestre

Por decisão do autor, as quatro instâncias de teste de Vitória (VIX_20251, VIX_20252, VIX_20261
e VIX_20262) passaram a representar só a turma regular do semestre, o mesmo recorte das VIX de
treino do ERI-ES: períodos da paridade do semestre (ímpares em 2025/1 e 2026/1, pares em 2025/2 e
2026/2), a primeira turma de cada curso CC/EC (subgrupo 1 nos laboratórios), sem optativas e com
um perfil por período. Motivo: os perfis A/B eram partições sintéticas sem observação (premissa
registrada como pendência desde 16/09/2026) e as optativas e turmas não regulares misturavam
alunos que a instância não sabe agrupar. Turmas conjuntas mantêm o total de alunos da sala física
(ex.: `AOC_T01_02` com 55 em 2026/1).

Implementação: `selecionar_turma_regular` em `scripts/dados/gerar_instancia_cc_20262.py` (gerador
comum), ativada por `VERSAO_TURMA_REGULAR = True`; com `False`, o gerador reproduz a versão
anterior (conferido: diferença só na linha de comentário do caminho dos pesos). A escolha da
turma é a primeira combinação de alternativas, em ordem de código, sem conflito no perfil. Em
2026/2 o 4º período de EC não tinha combinação sem conflito: no relatório de Física, `FIS13737`
T05.1 (terça 09h-11h) e T05.2 (quinta 09h-11h) chocavam com AOC turma 01 (terça e quinta 09h-11h).
O autor escolheu o horário da grade do DI para T05.1 (sexta 07h-09h), constante `HORARIOS_DA_GRADE`; foi a única divergência relatório/grade entre as 91
aulas externas das quatro instâncias. ALNS, construtivo, BRKGA, MILP e avaliador não interpretam
nomes de currículo: nenhum código do solver mudou.

Tamanhos (cursos/currículos/aulas fixas): VIX_20251 79/37/79 para 45/9/43; VIX_20252 73/33/65 para
36/9/30; VIX_20261 78/32/74 para 42/9/39; VIX_20262 69/31/53 para 37/9/30. Validadores aprovam a
grade praticada como solução viável nas quatro. Nova aprovação por hash em
`config/ufes/protocolo.toml`:

| Instância | SHA-256 anterior (09/11/2026) | SHA-256 novo |
|---|---|---|
| VIX_20251 | `533e7ba8a01f05103fda9ef6ef68e950b59e90d7f0993d6e4384feb79a282523` | `6bc31815e3ab31ccedf239e74c759d7d7288fd2d1d915674af14f929b46b0ef0` |
| VIX_20252 | `b1d0dafa71bd73c650de45d9295f50b5a197f52f911ae2b2a5252ab0fd5ff56d` | `deeda0a2cad189ded91a17eafd7d0320b55b735bd954b07a19b04627f49a7c97` |
| VIX_20261 | `3664e3ad4bff37f02a6bdc0d8d58caf59d7698a1242c32a7bfa6b50cf7773229` | `41be4c4d7b4cd9a5b73d3eb6113ad59e3f257b72659c2cd99fd490cc0069fbd4` |
| VIX_20262 | `0295c7bbd367f8bf1b2e37219b7aa688f377800e4ad0731001933483acdc178e` | `067ab9226f68a5fe200e12b47583e63458366ff7697252a24a9e28e117459284` |

A versão anterior (TXT e referências projetadas) está em `data/instances_historicas/ufes/v20261109`.
Consequência: a campanha `ufes_20_sementes_180s_20261109` e as soluções iniciais
`iniciais_ufes_20261109` usam a versão anterior e não se comparam às novas instâncias; uma nova
campanha completa será executada. Testes de contagem e da referência projetada da VIX_20262
(FO 1535, 72 aulas) foram atualizados; manifestos e READMEs dos pacotes também.

---

## 10/11/2026: FO das grades UFES de 2023/2 e 2024/1 (VIX_20232 e VIX_20241)

Para completar a coluna Manual nas VIX, a grade que a UFES ofertou em 2023/2 e 2024/1 foi
avaliada com a FO atual, nas instâncias de treino do ERI-ES, que continuam com os mesmos bytes.
As planilhas "Horários e Locais" de CC e EC desses semestres, da página Oferta de Disciplinas do
DI, foram guardadas em novos pacotes `data/pacotes_instancias/ufes/VIX_20232` e `VIX_20241`
(fontes, referência derivada e manifesto de procedência). Como as instâncias simplificam a oferta
(uma turma por disciplina), `outputs/ufes/referencia_ufes/referencia_vix_antigas.py` registra a
correspondência curso da instância para código e turma: turma única, turno do currículo quando há
duas turmas, ou docente do PDF de oferta do DI. Todas as aulas fixas das instâncias coincidem
com a grade publicada.

`calcular_fo_ufes.py` passou a tratar seis instâncias: malha de sete horários, sala fixada na
instância como obrigatória (RFt5) e `LabGrad1`/`LabGrad3` da grade como `Lab1`/`Lab3`. As quatro
VIX novas saíram byte a byte iguais. Resultado: VIX_20232 = 1170 (factível); VIX_20241 = 950 com
1 violação RFt6 inevitável (três aulas de laboratório na segunda 11h-13h para dois laboratórios
de 40 lugares; a grade real põe ED em sala comum e PLab no CT2). São instâncias de treino: o valor
é descritivo. Detalhes em `outputs/ufes/referencia_ufes/README.md`.

---

## 09/11/2026: Capacidade do LabGrad2 corrigida para 40 nas VIX novas

Professores da UFES confirmaram que o `LabGrad2` comporta 40 alunos, não 30. A correção vale
para as quatro instâncias de teste de Vitória (VIX_20251, VIX_20252, VIX_20261 e VIX_20262),
porque é o mesmo laboratório e o gerador usa uma constante única (`LABS` em
`scripts/dados/gerar_instancia_cc_20262.py`, importada pelos demais geradores VIX). Motivo
imediato: com 30 lugares, a grade publicada de 2026/1 não cabia no modelo na quarta 15h-17h
(quatro aulas de laboratório com 40 alunos para três laboratórios com 40 lugares ou mais), o que
tornava a solução manual infactível por um dado de capacidade, não pela grade.

Alteração: uma linha em cada TXT (`LabGrad2 30` para `LabGrad2 40`), a constante do gerador, a
capacidade esperada em `tests/ufes/test_pesos_unificados.py`, os hashes em
`config/ufes/protocolo.toml` (reaprovação do autor) e os manifestos dos quatro pacotes. Com a
constante nova, `assemble()` do gerador de 2026/2 reproduz o TXT corrigido, exceto o comentário
do caminho dos pesos (`config/pesos_soft.toml` no TXT, `config/ufes/pesos_soft.toml` no gerador),
divergência anterior a esta alteração e sem efeito na leitura.

| Instância | sha256 anterior | sha256 novo |
|---|---|---|
| VIX_20251 | `f2c28e23d46c0e1679ca98c0149140a089b4495a648a015e49cd94861be33b4a` | `533e7ba8a01f05103fda9ef6ef68e950b59e90d7f0993d6e4384feb79a282523` |
| VIX_20252 | `2f6903ed81cc7b326dbdc4d1c5987e4464bf06fb07be4f03e134fada36744893` | `b1d0dafa71bd73c650de45d9295f50b5a197f52f911ae2b2a5252ab0fd5ff56d` |
| VIX_20261 | `6df4b7ae3949cce58d621013a625b07686bb6f4e73eade96219938f1e0ee6fdd` | `3664e3ad4bff37f02a6bdc0d8d58caf59d7698a1242c32a7bfa6b50cf7773229` |
| VIX_20262 | `4843bf89c296aa1b58bfca86f48a340c3ed627c74b1c32901026be1222c9d1fa` | `0295c7bbd367f8bf1b2e37219b7aa688f377800e4ad0731001933483acdc178e` |

Consequências: as campanhas ALNS `ufes_20_sementes_1480` e `ufes_20_sementes_180s` (ambas
parciais), as iniciais `iniciais_brkga_20260922` e as campanhas BRKGA registram os hashes
anteriores. Ler esses resultados exige o checkout histórico; retomá-los neste checkout falha por
entrada alterada. Construtivo, iniciais e ALNS precisam rodar na versão nova antes de comparar com
a solução manual. Treino (VIX_20232, VIX_20241, ALG) e pesos não mudam.

## 09/11/2026: FO das grades institucionais UFES publicadas no portal

A coluna Manual passa a avaliar a grade efetivamente ofertada (dia, horário e professor de
`referencia_ufes.csv`) com salas reais quando possível, em vez da sala estável inventada por
`construir_solucao_referencia`. Salas sempre no cadastro da instância, o mesmo universo do ALNS,
inclusive para disciplinas de outros departamentos. Escolha por MILP lexicográfico (HiGHS):
menos aulas incompatíveis, mais aulas no local publicado nas matrizes CC/EC, menor estabilidade
de sala, menor capacidade. Nenhum código do avaliador foi alterado.

Tudo fica em `outputs/ufes/referencia_ufes/` (script, soluções TXT, sala por aula com evidência,
FO e manifesto). FO na versão de 09/11 das instâncias: 9895, 8170, 7645 e 6640, todas factíveis;
as parcelas de tempo coincidem com a projeção anterior e só a estabilidade de sala muda
(+20, 0, +10, +25).

### Detalhes históricos preservados na consolidação documental

Saídas preservadas em `outputs/ufes/referencia_ufes/historico/v20261109/` (TXT, salas, resultados; planilhas locais), sobre as
instâncias de `data/instances_historicas/ufes/v20261109`, com `LabGrad2` em 40 lugares.

| Instância | FO | Factível | Janelas | Estab. horário | Compactação | Estab. sala | Projeção antiga |
|---|---:|---|---:|---:|---:|---:|---:|
| VIX_20251 | 9895 | sim | 1400 | 75 | 8400 | 20 | 9875 |
| VIX_20252 | 8170 | sim | 600 | 70 | 7500 | 0 | 8170 |
| VIX_20261 | 7645 | sim | 1050 | 85 | 6500 | 10 | IF |
| VIX_20262 | 6640 | sim | 850 | 65 | 5700 | 25 | 6615 |

"Projeção antiga" é o valor de `construir_solucao_referencia`, que inventa uma sala estável por
curso, na versão com LabGrad2 de 30 lugares. As parcelas de tempo são idênticas; só a
estabilidade de sala muda.

Teste de 10/11/2026 na campanha antiga `ufes_20_sementes_1480` (7 execuções por instância,
instâncias antigas com SHA-256 conferido, nenhuma FO divergente). Reproduz a análise manual
anterior. Razão entre a FO da UFES e a média do ALNS, calculada pelo script:

| Instância | oficial | media | uma_vez | sem_artef | combinada |
|---|---:|---:|---:|---:|---:|
| VIX_20251 | 3,63 | 4,10 | 3,59 | 2,75 | 2,74 |
| VIX_20252 | 4,07 | 4,01 | 4,03 | 3,04 | 2,75 |
| VIX_20261 | 4,29 | 4,29 | 3,71 | 3,82 | 3,63 |
| VIX_20262 | 4,03 | 3,87 | 3,79 | 4,50 | 4,26 |

O ALNS fica abaixo da UFES nas 7 execuções, em todas as variantes. A direção é robusta; a
magnitude varia de 2,7 a 4,5 vezes, e a maior queda vem de retirar partição e optativas em
2025/1 e 2025/2. Esses números são da campanha antiga e servem só como teste do script; a
comparação do artigo usa a campanha nova.

## 03/11/2026 — Parada temporal de 180 segundos no ALNS UFES

O autor definiu 180 segundos por execução como único critério automático para a CLI
UFES e os novos lotes de 20 sementes por instância. A parada por ausência de melhoria
fica desativada nesses fluxos; o horizonte de 740 serve somente ao resfriamento.
O lote usa a configuração selecionada `r03_c374` sem alegar sintonia para tempo.
O modo temporal já existente do motor é reutilizado, preservando os controles de RNG
e os protocolos de sintonia. A CLI oferece modo explícito por iterações para controles.

Planos temporais recebem versão 2 e pasta própria; planos e resultados da campanha
de 1480 iterações permanecem na revisão original. Conclusão por tempo é válida para
o novo protocolo, enquanto interrupção continua parcial. O script auxiliar da Toy
com teto de 180 s e limite de 1480 foi removido a pedido do autor.

## 03/11/2026 — Máquina do lote UFES de 20 sementes

O autor escolheu o BRISINGR para preparar e executar as 200 buscas do lote UFES,
mantendo 1480 iterações e o resfriamento de 740. O plano registra a máquina local;
as retomadas exigem o mesmo ambiente. Os tempos desse lote não serão agregados
aos das campanhas na VIXNBK235659. A escolha não inicia a campanha nem dispensa
a revisão científica commitada.

## 02/11/2026 — Lote UFES com duração ampliada e resfriamento preservado

O autor definiu 20 sementes ALNS por instância nas dez entradas reais UFES, com
1480 iterações e o resfriamento original de 740 da configuração `r03_c374`.
O executor próprio congela taxa e piso pelo mecanismo canônico, preserva as iniciais,
registra eventos de melhoria com tempo e separa treino de avaliação. A decisão amplia
a duração sem recalcular o horizonte térmico; não escolhe novos parâmetros usando
as instâncias reservadas nem converte a escolha de 740 em sintonia temporal.

O lote preserva todas as repetições, tentativas interrompidas e sua origem. A retomada
reutiliza apenas conclusões compatíveis e reinicia pendências com a mesma semente,
sem sobrescrever resultados. Preparação exige revisão commitada; nenhum lote real
é iniciado pela conferência. O motor, o modelo e os controles congelados não mudam.

## 07/10/2026 — Diagnóstico de orçamentos ITC

O autor corrigiu o problema pretendido para ITC. O executor próprio combina
comp01--comp21, sementes 101/211/307 e 360/720/1.440/2.880 iterações, mantendo o
perfil do piloto sintonizado e as iniciais por hash. A saída separada registra
252 repetições, médias e diferenças pareadas; exporta só uma grade vencedora
por instância, com avaliação canônica e identificação da origem. Estatísticas e
seleção visual compartilham utilitários neutros com UFES, sem compartilhar modelos,
parâmetros ou operadores. O lote anterior do slot é arquivado antes da substituição.
É diagnóstico exploratório nas 21, sem seleção nem avaliação confirmatória.

## 07/10/2026 — Comparação exploratória de orçamentos UFES

O executor de orçamentos admite o perfil UFES selecionado, restringe o estudo ao
treino e preserva as mesmas iniciais por hash. A matriz solicitada combina 360,
720, 1.440 e 2.880 iterações com sementes 101, 211 e 307, mantendo os demais parâmetros.
O resfriamento acompanha cada horizonte e o limite de estagnação fica acima do
orçamento, para evitar truncamento involuntário. A escolha congelada a 740 não é alterada.

As tabelas usam média e desvio amostral por instância e diferenças pareadas por
semente, incluindo tempo adicional. Matriz parcial ou infactível não produz resumo
comparativo. O ZIP opcional guarda registros e derivados do teste exploratório,
inclusive em caso de interrupção, sem certificá-lo como campanha científica.

A exportação opcional produz um Excel por instância para a menor FO factível de
todo o lote. Empates usam menor orçamento e menor semente, com a origem registrada
em CSV e no nome do arquivo. Reutiliza a grade salva e a validação canônica, sem nova
busca; a escolha visual não substitui as médias e diferenças pareadas de todas as sementes.

## 06/10/2026 — Excel ITC e Toy didática

ALNS e BRKGA ITC passam a exportar as quatro abas de horários e análise da FO,
com validação canônica e os componentes UD2. A opção também atende registros salvos,
sem nova busca. O fluxo UFES já exporta ALNS, BRKGA e MILP; neste último há a aba
adicional de certificados do solver. Nenhum modelo ou operador foi alterado.

A Toy foi obtida de uma revisão fixa do espelho e confrontada com os tokens da
documentação oficial. Seus bytes e hash ficam registrados no manifesto de entradas.
É material didático, sem inclusão no protocolo de treino, validação ou avaliação.

## 06/10/2026 — Diagnóstico dos operadores UFES na seleção preservada

As 960 execuções preservam estatísticas dos 27 operadores, sem trajetória completa.
O diagnóstico separa 60 execuções da configuração escolhida e 60 da referência;
agrega taxas dentro de cada instância e depois com peso igual entre instâncias.
Greedy teve zero melhorias correntes em ambas, com 1.708 e 1.649 aplicações,
respectivamente. Os reparos em duas etapas tiveram as maiores taxas na selecionada.

O achado prioriza uma investigação de greedy, sem alterar portfólio nem iniciar
campanha. Melhoria corrente, crédito compartilhado do par e probabilidade da última
janela não são contribuição marginal. A ausência de trajetórias e tempos por operador
impede recuperar pares, atribuir novos melhores globais ou medir ganho por segundo.

## 06/10/2026 — Diagnóstico do retorno do orçamento irace UFES

Análise retrospectiva das três rodadas preservadas e da seleção conjunta, sem novas
buscas: 29.984 avaliações em 109,30 horas. Os mínimos individuais estabilizaram antes
de aparecerem as melhores finalistas de cada rodada na reavaliação, impedindo usar
essa estabilização como regra automática de parada. A terceira rodada acrescentou
35,25 horas para diferenças médias de FO −0,333/−0,333/−0,333/+0,667 contra a melhor
finalista da segunda, nas instâncias ALG_20232/ALG_20241/VIX_20232/VIX_20241.

O diagnóstico recomenda não duplicar automaticamente o orçamento de 740 iterações;
não declara saturação, ótimo nem superioridade. Preserva a escolha congelada e separa
o estudo futuro por tempo. O gerador rastreia fontes e derivados por hash, confronta
cada avaliação com o Rdata e explicita o viés retrospectivo das curvas de finalistas.

## 06/10/2026 — Modelos, métodos e seleção de parâmetros na dissertação

A dissertação separa modelos UFES e ITC, métodos de solução e metodologia
experimental. A organização foi confrontada com a dissertação de Walace de Souza
Rocha e a tese de Edmar Hell Kampke presentes no acervo. Cada combinação de ALNS ou
BRKGA com UFES ou ITC tem seção própria, mantendo as regras dos modelos independentes.

A explicação do irace distingue melhor FO de uma execução, adaptação reativa,
corridas e seleção posterior. A releitura dos 960 registros canônicos confirmou
`r03_c374`, com posto médio 7,35: média por instância das médias de postos entre
sementes. O piloto ITC usa média de razões elite/base e permanece exploratório.
Foram incluídos fórmulas, exemplos, parâmetros e limites de interpretação, sem
alterar algoritmos, entradas, iniciais ou evidências das campanhas.

## 01/10/2026 — Diagnóstico e controle uniforme

O autor confirmou a regra para a nova sintonia temporal: empate no menor posto médio
interrompe a escolha e exige planejar uma pergunta de estabilidade antes de outro bloco.
Planos novos predeclaram sementes de seleção e final; o executor recusa ampliá-las após
o racing. A calibração pode medir apenas ALNS, separadamente para UFES e ITC, e as
rodadas irace têm verificação técnica e retomada individual. O controle temporal contra
a referência usa a configuração congelada e as mesmas sementes finais, para medir
ganho da sintonia sem reutilizar a seleção como confirmação.

Removida a cópia expandida `data/instances_historicas`: nenhum resultado local depende
dos cinco objetos, cujos bytes foram conferidos no pacote íntegro `apoio_tmp.zip`.
O leitor usa entradas locais compatíveis; escopos dos manifestos antigos continuam válidos
somente na verificação do checkout correspondente.

O artigo contempla somente ALNS UFES e ITC; BRKGA e MILP permanecem no projeto da
dissertação. As tabelas separam resultados descritivos no treino de referências externas
UD2. A consulta ao OptHub inclui comp05=283 e comp12=289, com soluções e hashes identificados;
limites históricos e recursos heterogêneos não sustentam superioridade temporal.

Por orientação do autor, a seção 3 se chama **Modelagem do Problema** e apresenta
ITC-2007 UD2 antes das diferenças UFES, usando a organização dos artigos SBPO do acervo.
A redução para 15 páginas concentra-se após a revisão da literatura, preservando a
redação inicial. Essa ordem de exposição não declara que a implementação nasceu no benchmark.

A comparação principal usará sintonia temporal própria de ALNS e BRKGA na VIXNBK235659.
Sem acesso remoto, executores são preparados e testes de correção ocorrem em brisingr;
vazão, B, população e campanhas científicas continuam pendentes naquela máquina.
O piloto de sensibilidade mantém ruído e penalidade livres e compara 740 com 1480,
separando extensão com cronograma térmico fixo de recálculo do resfriamento.
Não abrir segundo bloco de seleção sem pergunta concreta de estabilidade.

GLPK é verificação auxiliar da mesma formulação, junto de CPLEX e HiGHS. Comparar
FO/certificados, pois ótimos podem ter grades diferentes. Referência MILP declara seus
recursos; benchmark de solvers exige igualdade de modelo, início, máquina, threads e limite.
Execuções novas usam checkout preparado e commit/hash, sem extração automática de código.

Manter as quatro instâncias de treino, inclusive VIX; muitos empates não justificam
remoção nem provam limitação da vizinhança. Diagnosticar com a configuração selecionada,
sementes novas e controles pareados. O diagnóstico é descartável e não substitui a
ablação confirmatória sob tempo comum. Ótimos alegados exigem pesos e fixações equivalentes.

A seleção UFES reavalia elites no treino, sem exigir validação separada. O espaço
categórico uniforme/reativa é optativo, com δ e B condicionais; a campanha histórica
fica intacta. Probabilidades fixas não uniformes não são necessárias para o controle mínimo.
Uma redução futura do racing exige amostra e justificativa declaradas antes da execução.

## 30/09/2026 — Evidência mínima e alcance experimental

O autor confirmou as seis entradas UFES atuais e declarou que verificações anteriores,
nas duas máquinas, não influenciaram parâmetros, operadores, métodos ou orçamento.
O teste foi reservado com hashes e evidências de uso em `config/ufes/protocolo.toml`.
Alterar uma entrada exige renovar sua aprovação antes da execução.

A seleção disponível tem 960 avaliações válidas, 16 configurações e 15 sementes por
instância. A escolha pelo menor posto médio é `r03_c374` (7,35); a proximidade da segunda
(7,4667) não comprova superioridade. Essa configuração pertence ao orçamento de 740
iterações. O regime temporal exige sintonia própria. A ablação retira somente a adaptação,
mantendo o aquecimento e os demais parâmetros. Comparações temporais usam FO no prazo e
alternam a ordem dos métodos por bloco, contabilizando preparação e construção.

Guardar todas as repetições finais, grades mínimas certificadas, componentes da FO,
eventos temporizados, protocolo, ambiente, sementes e hashes. Código é recuperado do Git;
campanhas novas não copiam o projeto. Excel, figuras e trajetória integral são derivados
sob demanda; fichas e exportações editoriais mantêm somente a versão corrente.

As quatro instâncias UFES congeladas participaram do treino. A sintonia concluída não
constitui teste independente nem demonstra vantagem específica da seleção reativa.
Comparação final exige dados confirmados, auditoria de exposição, configurações congeladas,
igual tempo total e ablação. Repetições por semente não ampliam o número de instâncias.

O hash do lock na CLI de comparação usa serialização LF para coincidir entre checkout
Windows e revisão Git; o arquivo permanece intacto. Essa convenção não altera hashes de
entradas, pesos, iniciais ou resultados. Curvas conservam os instantes reais das melhorias
e excluem eventos posteriores ao prazo consultado.

## 23/09/2026 — Separação das responsabilidades do ALNS UFES

Para reduzir o acoplamento da busca, `alns_search` passou de 60 para seis argumentos
e de 1.001 para 38 linhas; `algoritmo.py`, de 2.404 para 286 linhas. `ParametrosALNS`
agrupa a configuração imutável por responsabilidade. Preparação, estado, catálogo,
reparação, acompanhamento e resultado têm módulos próprios. O adaptador mantém as
51 chaves planas usadas pela CLI, irace, TOMLs e registros; os defaults da API direta
e os defaults operacionais permanecem distintos e preservados. Campos R&P históricos
continuam registráveis, sem ativar modos de seleção recusados pela produção.

O controle congelado Toy reproduziu a mesma solução, trajetória, seis componentes,
factibilidade e sequência dos 46.098 sorteios primitivos, incluindo estado final do RNG:
740 iterações, FO 40 → 35. Nove cenários adicionais foram capturados antes da extração,
com hash do fonte anterior, abrangendo opções adaptativas, portfólio restrito, inicial
parcial, orçamento, métricas e callbacks. Um relógio artificial protege a ordem das
medições e a parada por tempo. Os controles anteriores e as assinaturas do modelo
não foram modificados para acomodar a refatoração.

Na CLI corrente, sementes 42 e orçamento integral de 740 iterações reproduziram
FO 40 → 25, com solução admissível e cerca de 2,34 s no ALNS. Apenas
`estabilidade_horario` teve custo diferente de zero nos dois controles; as demais
cinco parcelas permaneceram zeradas. O controle congelado usa `razao_declinio=0.0476`;
a CLI usa `None`, taxa 0,97 e piso 0,05. Tempos observados não são comparação de
desempenho; orçamento por tempo de parede continua sujeito à variação de execução.

Validação: suíte completa com 1.075 aprovações, sem falhas ou skips (489,91 s);
16 verificações direcionadas passaram novamente após os ajustes finais de tipagem.
Ruff passou nos módulos refatorados; mypy aprovou os seis módulos de configuração,
estado, preparação, acompanhamento, algoritmo e adaptador, além da compatibilidade
com `ContextoPipeline`. A conferência documental e o gerador de planilha de parâmetros
também passaram. Esta é uma validação de checkout, não uma nova campanha científica.

## 17/09/2026 — Estrutura UFES validada e documentação consolidada

O modelo UFES foi isolado em `timetable/problems/ufes/`; construtivos e ALNS estão
agrupados por problema. Scripts, configurações, instâncias e testes foram organizados
por finalidade. BRKGA, CPLEX-UFES e ITC continuam reservados, sem novas implementações.
O registro da [migração](docs/MIGRACAO_UFES.md) detalha compatibilidade e evidências:
654 testes aprovados, equivalência de solução e trajetória da Toy, quatro controles
reais, comparação institucional e verificação de integridade dos artefatos.

Na revisão documental, o README passou a apresentar estrutura, estado dos algoritmos
e teste Toy; instalação ficou no guia Windows e campanhas no guia de experimentos.
Foram corrigidos caminhos antigos, estados de execução apresentados fora de sua data
e descrições de dados já gerados. Manifestos, controles e pareceres científicos
foram preservados; registros datados foram diferenciados dos guias operacionais.

A Toy da CLI em Python 3.11.9 produz FO 40 → 25, enquanto o controle congelado faz
40 → 35. A diferença é o resfriamento (`razao_declinio=None` versus `0.0476`), com
sementes 42 e 740 iterações nos dois casos. Nenhuma expectativa foi alterada para
igualar esses resultados. Esta revisão modifica documentação, sem alterar os algoritmos.

Validação documental: cinco testes aprovados, 31 declarações coerentes com o código,
113 links locais conferidos nos 33 Markdown e 34 blocos PowerShell sem erros de
sintaxe. Hashes das quatro referências institucionais conferidos sem divergência.
Não foi executada uma nova campanha científica nesta revisão.

## 16/09/2026 — Módulos sem uso e ambiente de PDF/Excel

Após autorização complementar, foram removidos os doze módulos listados em
`docs/ACERVO_RESULTADOS.md` e o `requirements.txt` duplicado. `pyproject.toml`
declara as dependências diretas e `requirements-lock.txt` fixa o ambiente completo.
O lock passou a incluir pdfplumber, suas transitivas e XlsxWriter, preservando as
versões que já estavam fixadas; instalação e `pip check` concluídos na `.venv`.

A comparação UFES/ALNS agora exporta em Python, sem Node ou runtime do Codex.
Mantém nove abas, fórmulas com resultados em cache, gráfico e rastreabilidade.
Os diagnósticos opcionais são prévias tabulares das abas, com sua limitação
documentada. A ausência de pdfplumber que impedia a coleta dos testes foi resolvida.

A assinatura do modelo e os 17 arquivos conferidos de iniciais/configurações/dados
permaneceram iguais. A regressão Toy reproduziu solução, FO e trajetória da referência
(740 iterações; FO 40 → 35). A suíte completa registrou 641 aprovações, quatro falhas
antigas de ignore e um skip; após os ajustes finais, os 19 testes direcionados passaram.
Fontes e dependências congeladas de campanhas anteriores foram preservadas.

## 16/09/2026 — Remoção autorizada de código histórico e auxiliares

O autor autorizou apagar `legacy/`, as saídas C++ antigas, o notebook de alpha,
o baseline anterior à unificação, o cenário futuro ALNS-SBPO, validadores pontuais
de `tmp/`, exemplos de template e auxiliares/builds antigos de LaTeX. A limpeza
também remove os caches do código de trabalho. `tmp/node_modules` era uma junção
para o runtime externo do Codex: somente o link foi removido.

O teste que importava aliases históricos passou a conferir diretamente a métrica
vigente de períodos vagos, mantendo a expectativa de duas lacunas entre blocos de
aulas consecutivas. Permanecem os testes de rejeição de v3 e de identificação das
unidades nos relatórios históricos. Os fontes de `timetable/`, os pesos, as instâncias,
as iniciais e as campanhas existentes não foram alterados por esta limpeza.

PDFs atuais, figuras utilizadas e anotações da orientação foram preservados. Não
foi criada nova quarentena nem ZIP; arquivos antes versionados permanecem no
histórico Git. Escopo e preservação em `docs/ACERVO_RESULTADOS.md`.

Validação: 622 testes passaram; quatro expectativas antigas do `.gitignore`
falharam e a coleta de um módulo foi impedida pela ausência de `pdfplumber`.
As divergências de ignore foram reproduzidas com a versão commitada em HEAD.
A Toy de 740 iterações coincidiu integralmente com a referência (FO 40 → 35,
factível, 11 aulas alteradas). Quatro documentos LaTeX compilaram; os hashes de
227 arquivos protegidos permaneceram iguais. A suíte completa não está aprovada.

## 10/09/2026 — Iniciais descartáveis e citáveis, com identidade e versionamento

Novas construções citáveis da CLI e dos scripts usam `construtivos/<instancia>/melhor.json`
e um manifesto com SHA-256 e semente da construção. O modo descartável continua
substituindo a área de testes. A execução ALNS preservada copia sua inicial uma
única vez. Os pilotos novos usam plano versão 2; planos históricos são mantidos.
Os estudos fatorial e de orçamento passaram a conferir explicitamente a identidade
da inicial, separada da semente ALNS. O estudo de orçamento aceita Toy por opção
explícita para verificar o fluxo, sem alterar as instâncias padrão do protocolo.

As cinco iniciais de produção, 1,61 MiB, foram copiadas byte a byte para
`outputs/campanhas/iniciais_producao_20260909/construtivos`, sem recalcular construções.
O TOML aponta para esse conjunto, exige manifesto e semente 42. Hash ou semente
divergente impedem a busca. A CLI aceita `--seed-construcao` como expectativa da
inicial, independente de `--seed` do ALNS. A preparação da segunda máquina continua
validando arquivos existentes e detecta os dois caminhos históricos para reaproveitamento.

As regras do Git incluem somente iniciais e seus manifestos nos novos conjuntos
citáveis e preservam bytes via `-text`; resultados brutos e testes permanecem
ignorados. As rodadas nomeadas do irace compartilham um conjunto de iniciais:
na primeira ele é congelado, nas demais é conferido sem regravar. Cada rodada
registra o hash do manifesto, conferido pelo target antes de carregar a inicial.
O código/ambiente ainda deve ser congelado na preparação da campanha final.

Validação: 600 testes aprovados. Verificações reais: piloto Toy (2 avaliações),
fatorial Toy (base + um par, semente ALNS 99, construção 42) com fechamento validado,
estudo de orçamento Toy e irace --check. Duas execuções Toy de 740 iterações
reproduziram solução, componentes e trajetória da referência: FO 40→35, onze aulas
alteradas, factibilidade e orçamento completos; tempos de aproximadamente 2,9 e
3,1 s, sem inferência de desempenho. O piloto histórico mantém 120 resultados e
109 fontes conferidas; as cinco iniciais versionáveis são idênticas às originais.
O PowerShell de somente verificação passou no novo caminho. Comandos e limites
em `docs/INICIAIS_CITAVEIS.md`.

## 10/09/2026 — Correção da preparação de iniciais na segunda máquina

O diagnóstico externo identificou uma regressão real: o preparador chamava a CLI
sem destino explícito, que passou a escrever na área de testes, e depois tentava
ler a inicial no diretório científico do TOML. A chamada agora informa o TOML,
`--dir-construtivos` e os quatro construtivos, mantendo a semente 42.

O modo `True` continua somente verificação. `False --origem-iniciais` valida e
copia as iniciais ausentes sem reconstruir, alterar bytes ou sobrescrever arquivos.
O caminho antigo de produção é detectado antes de construir; a mensagem orienta
o reaproveitamento. Fontes e iniciais existentes são verificadas antes de qualquer
gravação. A opção também está disponível no PowerShell como `-OrigemIniciais`.
O carregador passou a orientar o destino explícito quando uma inicial está ausente.

Validação: 28 testes pertinentes aprovados, incluindo oito casos novos com Toy,
cópia byte a byte, detecção do layout antigo e proteção de iniciais incompatíveis.
O PowerShell `-SomenteVerificar` passou com Python 3.11.9, R 4.6.1 e irace 4.4.3,
lock conferido e as cinco iniciais válidas. Duas execuções Toy a 740 iterações
reproduziram solução, avaliação por componente e trajetória da referência:
FO 40→35, onze aulas alteradas, factibilidade e orçamento completo; ALNS em cerca
de 2,4 e 3,6 s, sem inferência de desempenho. Nenhuma inicial científica foi refeita.
O estado físico do segundo computador depende do relato recebido; os testes foram
executados no computador de desenvolvimento e em diretórios temporários isolados.

## 10/09/2026 — Migração dos resultados existentes para sete categorias

Para reduzir pastas soltas sem refazer experimentos, 20 conjuntos foram movidos
e sete históricos foram compactados em `outputs/arquivo/historicos`. Cada arquivo
foi inventariado e conferido por SHA-256 antes de retirar a origem. Nos conjuntos
migrados: 2.699→1.485 arquivos físicos, 435,08→224,45 MiB. O plano e o manifesto
registram todos os caminhos e hashes. A raiz agora usa testes, pilotos, campanhas,
construtivos, referencias, results e arquivo.

O piloto de 120 avaliações passou para `outputs/pilotos/irace_740_20260910`; iniciais
vigentes para `outputs/construtivos/periodos_vagos_20260909`. Configurações, scripts,
comparação UFES, CI e guias operacionais foram adaptados. Registros e fontes
congeladas conservam seus bytes e caminhos históricos. As regras do Git mantêm os
artefatos antes versionados e impedem normalização de fim de linha nos conjuntos
científicos migrados. Referência: `docs/MIGRACAO_OUTPUTS_20260910.md`.

Validação: 27 destinos íntegros, 109 fontes do piloto conferidas, 120 resultados
lidos e resumo recalculado idêntico. A suíte teve 575 aprovações e uma falha de
atualidade da ficha XLSX após alterar o caminho do cenário; a ficha foi regenerada
e os dois testes de consistência passaram. O check real do irace passou com duas
iterações e dois processos (avisos de locale do R sem falha). Duas execuções Toy
de 740 iterações reproduziram solução, avaliação e trajetória da referência:
FO 40→35, onze aulas alteradas, factibilidade e orçamento completos. Tempos ALNS
aproximados de 4,0 e 4,3 s, com outras verificações concorrentes, contra 2,22 s
na referência; não se infere alteração de desempenho desse ensaio.

## 10/09/2026 — Retenção por finalidade: testes substituíveis e campanhas preservadas

Testes rápidos passam a reutilizar áreas identificadas em `outputs/testes/`.
A CLI e `irace --check` usam essa política por padrão. Uma tentativa nova só
substitui a conclusão anterior quando termina; falhas preservam a última conclusão
e apenas o diagnóstico mais recente. Slots antigos são removidos sem gerar novas
quarentenas, por autorização do autor. A regra correspondente foi registrada no AGENTS.md.
Há bloqueio de concorrência por categoria, recusa de pastas não identificadas e
de links/junctions, recuperação da troca de diretório e retentativa limitada
para bloqueios temporários de arquivos no Windows.

Construção de teste é separada das iniciais científicas. Destinos explícitos de
construção recusam sobrescrita, inclusive na abertura final do arquivo. A CLI
aceita `--preservar NOME` e `--excel`; o piloto aceita `--teste` (Toy curto) e
`--nome NOME` (preservado). O launcher irace aceita campanha/rodada/semente com
pasta exclusiva. Scripts de estudos científicos mantêm preservação e fechamento.
`scripts/teste_rapido.py` permite relatórios reutilizáveis de pytest e diagnósticos.
Ambientes virtuais ficam fora de outputs, na `.venv` da raiz.

Validação: suíte completa com 574 testes aprovados; depois do ajuste de bloqueios
Windows e da proteção de escrita de iniciais, 24 testes relevantes aprovados,
incluindo duas novas regressões de publicação. Duas execuções Toy a 740 iterações
reproduziram exatamente solução, avaliação e trajetória da referência salva:
FO 40→35, onze aulas alteradas, factibilidade e orçamento completo. O ensaio Toy
do piloto e o check real do irace foram repetidos na mesma pasta, sem acúmulo.
O piloto científico completo de 120 avaliações e as iniciais vigentes são preservados.
Política e comandos em `docs/ARMAZENAMENTO_RESULTADOS.md`.

## 10/09/2026 — D15: cenário de dez parâmetros e piloto a 740 iterações

Criado `alns_reativo_740`, preservando `alns_proposto`. O piso de destruição
passa a fixo em 3; entram `destroy_kappa` (1–10) e `selecao_reativa_b` (80–140).
A piora inicial usa escala logarítmica e o ruído de prioridade admite zero.
Os dois wrappers deixam de sobrescrever B; os demais domínios são preservados.
A justificativa matemática e os precedentes bibliográficos estão no parecer
`docs/AVALIACAO_PARAMETROS_IRACE_20260910.md` e foram incorporados à dissertação,
com síntese no artigo. Os limites próprios do estudo não são atribuídos aos autores.

O piloto inclui a referência e 11 configurações sorteadas, cinco sementes pareadas
e as duas instâncias de treino: 120 avaliações a 740 iterações. Código, entradas,
iniciais, pesos e parâmetros são copiados e identificados por hash. O plano exige
Python 3.11.9 e PYTHONHASHSEED=0, preserva registros existentes e separa execuções
truncadas. Não reconstrói iniciais e não consulta o teste temporal.

Plano preparado em `outputs/piloto_irace_740_20260910`, sem iniciar suas avaliações.
O `irace --check` passou; a referência Toy reproduziu solução, FO 35 e trajetória
em 740 iterações. A única falha da suíte inicial foi uma âncora textual do verificador
após a reescrita documental; corrigida e revalidada. Evidências e limitações em
`docs/VALIDACAO_CENARIO_IRACE_20260910.md`. Não há conclusão de qualidade ou custo
do piloto de treino antes de sua execução pelo autor.

## Estado atual do projeto (maio 2025)

### Instâncias utilizadas

| Instância    | Cursos | Aulas | Salas | Profs | Currículos | Slots |
|---|---|---|---|---|---|---|
| toy\_UFES    | 5      | 16    | 3     | 5     | 2          | 60    |
| ALG\_20232   | 50     | 94    | 3     | 24    | 9          | 30    |
| ALG\_20241   | 43     | 79    | 2     | 21    | 8          | 30    |
| VIX\_20232   | 33     | 65    | 8     | 19    | 9          | 35    |
| VIX\_20241   | 38     | 79    | 8     | 23    | 8          | 35    |

ALG: campus Alegre, semestres 2023/2 e 2024/1, turno noturno (5 dias × 6 períodos).
VIX: Centro Tecnológico em Vitória, semestres 2023/2 e 2024/1, matutino + noturno (5 dias × 7 períodos).

### Pipeline implementado

```
Parsing → Construtivos (C1-C4 × V1-V3) → Reparo (cadeia de ejeção) → ALNS → Exportações
```

- **Construtivos:** 4 variantes × 3 formulações de janelas = 12 configurações por instância.
- **ALNS:** roda sobre o melhor par global (modo `"unico"`). Parâmetros em `solver/config.py`.
- **Exportações por instância:** `melhor_construtivo/` e `pos_alns/` com PDFs, XLSX e comparativo.

---

## Decisões metodológicas

### Heurísticas construtivas: quatro variantes

**Decisão (2025-03):** implementar quatro variantes do mesmo esqueleto MRV dinâmico,
diferindo apenas no critério de escolha de candidatos.

| ID | Nome       | Critério                                    | Tipo           |
|----|------------|---------------------------------------------|----------------|
| C1 | Guloso     | Menor impacto estimado nos vizinhos (LCV)   | Determinístico |
| C2 | Aleatório  | Sorteio uniforme entre candidatos viáveis   | Estocástico    |
| C3 | FO Gulosa  | Menor impacto real na FO (avaliação incremental + rollback) | **Estocástico no desempate** |
| C4 | FO Elite   | Sorteio uniforme dentro do top-α por FO     | Estocástico    |

> **Correção de 2026-09-03:** C3 estava classificado como **determinístico** nesta
> tabela, e não é. O critério de escolha é determinístico, mas o **desempate** entre
> candidatos de mesmo impacto na FO (tolerância de 1e-9) é `rng.choice`, em
> `timetable/solver/construtivo.py:498`, função `_selecionar_candidato_menor_fo`. Empate
> numérico é frequente em tabela-horário, então isto não é caso de borda: em `ALG_20241`
> a FO de C3 varia de 250 a 2435 entre dez sementes. Verificado por bisseção que a causa
> **não** é a explosão: a variação persiste com `explosao_config=None`. C1 foi conferido
> e é determinístico de fato (desvio nulo em dez sementes nas cinco instâncias).

**Justificativa:** a progressão C1→C3 permite isolar o efeito de usar avaliação
direta da FO vs. proxy LCV. C2 e C4 introduzem estocasticidade para análise de
variabilidade e uso futuro em multi-start.

**Resultado observado:** C3 domina em todas as instâncias. Medido sobre dez sementes
(42 a 51) em 2026-09-03, o ganho médio sobre C1 vai de 65,4 % (toy\_UFES) a 97,0 %
(ALG\_20241); o maior ganho em uma execução isolada é 98,85 %, e o menor, em qualquer
semente de qualquer instância, é 46,2 %. Custo: máx. ~2,7 s por instância (aceitável).
C4 fica próximo de C3 e é candidato para diversificação em multi-start.

---

### Janelas do professor: variantes V1, V2, V3

**Decisão (2025-04):** manter três formulações em paralelo para comparação experimental.

- **V1** (gap clássico): `penalidade = max(0, (e − s) − (n_aulas − 1))`.
  Penaliza buracos internos ao bloco de aulas do dia.
- **V2** (aulas isoladas, todos os dias): conta períodos sem vizinho imediato.
  Penaliza inclusive dias com aula única (intrinsecamente isolada).
- **V3** (aulas isoladas, isenta dia único): idêntica a V2, mas dias com
  exatamente uma aula recebem penalidade zero.

**Justificativa da V3:** um professor com uma única aula num dia não tem como
evitar o isolamento, penalizá-lo é injusto e distorce a FO. V3 é
semanticamente mais defensável e empiricamente competitiva.

**Resultado observado:** V2 produz FO sistematicamente maior que V1 e V3 em todas
as instâncias. V3 iguala ou supera V1 em 13 das 20 configurações avaliadas.
**Recomendação para trabalhos futuros:** usar V3 como formulação padrão.

---

### Reparo por cadeia de ejeção: profundidade ilimitada

**Decisão (2025-03):** usar `δ_max = ∞` (sem limite de profundidade) como padrão.

**Justificativa:** o custo por cadeia é baixo nas instâncias testadas (até 94 aulas).
Limitar arbitrariamente (ex.: δ_max = 20) piora a taxa de alocação sem ganho
mensurável de tempo. O parâmetro continua configurável em `solver/config.py`
para instâncias maiores no futuro.

**Resultado observado:** a cadeia de ejeção resolve 100 % das falhas do MRV em
toy\_UFES, ALG\_20232 e ALG\_20241. Em VIX\_20232 e VIX\_20241, 4 e 6 aulas
permanecem não alocadas em *todas* as configurações testadas: indicando
inviabilidade estrutural (aulas fixas + indisponibilidades criam subdomínios
mutuamente conflitantes que excedem reparos locais).

**Atualização (2026-07):** a inviabilidade das VIX foi diagnosticada como **erro
de dados**, não do algoritmo, ver entrada dedicada abaixo. Após correção nos
arquivos de instância, ambas ficaram viáveis (0 aulas não-alocadas).

---

### Correção da inviabilidade das instâncias VIX (2026-07)

**Contexto:** VIX_20232 e VIX_20241 permaneciam com 4 e 6 aulas não-alocadas em
toda configuração. A análise (`docs/analises.md (seção Conflito VIX)`) separou os 10
choques hard em dois grupos: **8 artefatos de modelagem** (professor de
departamento) e **2 erros de dado real** (sala duplicada). Nenhum indicava
limitação do método.

**Decisão (confirmada com os professores):**

1. **Professores sintéticos por disciplina.** Os placeholders de departamento
   (`DPTMAT`, `DPTELE`, `DPTFIS`, `DPTSTA`, `DPSEST`) representavam o
   *departamento*, não um docente específico, mas a RFt2 os tratava como um
   único professor, ligando disciplinas distintas. Cada disciplina passou a ter
   um docente **único e rastreável** (`DPTMAT_prof_01`, `DPTMAT_prof_02`, …),
   numerado por departamento na ordem do arquivo (11 disciplinas em VIX_20232, 16
   em VIX_20241). Alterado só o campo de professor na seção `CURSOS:`.
2. **Sala201 (VIX_20232).** `ALGLIN` e `CELE2` estavam fixadas na mesma sala e
   horário (dupla reserva real). Removida a **fixação de sala** das 4 entradas em
   conflito em `AULAS_FIXAS:` (mantido o horário); o solver escolhe a sala.

**Justificativa:** ambas as correções agem sobre os *dados*, preservando o
modelo e o algoritmo. A opção (1) remove um artefato que mascarava a qualidade do
método nessas instâncias; a (2) corrige um conflito genuíno de aula-fixa.
Alternativas descartadas: relaxar RFt2/RFt5 no solver (mudaria a formulação para
todas as instâncias) ou reportar como inviável (legítimo, mas perde-se avaliação
nessas duas instâncias).

**Resultado:** VIX_20232 → **65/65** aulas alocadas, `hard_ok=True`;
VIX_20241 → **79/79**, `hard_ok=True`. As instâncias ALG/toy não usam placeholders
e não foram tocadas. Instâncias corrigidas versionadas no repositório.

---

### ALNS: modo de execução "unico"

**Decisão (2025-05):** das três opções (`"todos"`, `"focado"`, `"unico"`), adotar
`"unico"` como padrão durante o desenvolvimento.

| Modo      | Rodadas ALNS por instância | Critério de seleção                          |
|-----------|---------------------------|----------------------------------------------|
| `todos`   | 12 (todos os pares C×V)   | - |
| `focado`  | 3 (melhor C por variante)  | hard\_ok → menos não-alocadas → menor FO     |
| `unico`   | 1 (melhor par global)     | hard\_ok → menos não-alocadas → menor FO     |

**Justificativa:** com `tempo_max_s = 1200 s` por rodada ALNS, rodar no modo
`"todos"` levaria até 12 × 20 min = 4 h por instância, inviável em
desenvolvimento iterativo. O modo `"unico"` testa o ganho do ALNS sobre a
melhor solução disponível em tempo razoável. Migrar para `"focado"` ou `"todos"`
na fase de experimentos finais.

---

### ALNS: operadores e referência bibliográfica

**Decisão (2025-04):** implementar os operadores de Kiefer et al. (2017)
como referência, estendendo com operadores próprios.

- **Artigo base:** Kiefer, A., Hartl, R. F., Schnell, A. (2017). *Adaptive large
  neighborhood search for the curriculum-based course timetabling problem.*
  Annals of Operations Research, 252(2), 255-282.
- **Operadores do artigo:** 10 destroy + 8 repair.
- **Implementação atual:** 17 destroy + 9 repair (extensões próprias).
- **Critério de aceitação:** Simulated Annealing com resfriamento geométrico
  (temperatura inicial em modo `"auto"`: T₀ calculada para aceitar piora de 5 %
  com probabilidade 0,5).
- **Atualização de pesos:** esquema Ropke & Pisinger (2006) com segmentos de
  100 iterações.

---

### ALNS: reparos soft-específicos (nicho não coberto pelos genéricos)

**Decisão (2026-07):** adicionar reparos *dirigidos a uma única soft*, no
subpacote `timetable/solver/reparos/`, espelhando os destrutivos dedicados.

- **Motivo:** os 9 reparos genéricos (greedy / best_insertion / regret / 2-stage,
  com/sem ruído) escolhem a posição de reinserção pela **FO inteira**. Nenhum
  deles otimiza diretamente uma soft individual. Restrições soft de peso alto
  ficavam sem um operador de reparo dedicado: o oposto dos destrutivos, que já
  tinham operadores por soft.
- **Mecânica (compartilhada, `_repair_por_soft`):** entre as posições
  **hard-viáveis** de cada aula pendente, escolhe a de menor custo ponderado da
  soft-alvo; empate resolvido pela FO total. Aulas mais difíceis (menos posições
  viáveis) primeiro. Utilitários de candidatura/ordenação injetados por parâmetro
  para evitar dependência circular com `alns.py`.
- **Operadores (4 no total):** `sobrecarga_professor_repair` e
  `compactacao_curriculo_repair` (~2026-07, 1ª leva); `janelas_professor_repair`
  (soft `janelas_professor`, peso 50) e `optativas_turno_repair` (soft
  `optativas_turno`, peso 100) (~2026-07, 2ª leva). Portfólio de reparos: 9
  genéricos + 4 soft-específicos = **13 ativos**.
- **Parcimônia:** só se cria um reparo soft-específico quando *nenhum* outro
  reparo tem o mesmo objetivo (os genéricos são todos por-FO). As softs de menor
  peso (`estabilidade_horario`, `estabilidade_sala`, peso 5) ficam de fora por ora,
  a de sala já é parcialmente coberta pelo estágio 2 do 2-stage.

---

### ALNS: análise de sensibilidade arquivada (implementação paralela)

**Decisão (2026-07):** mover a análise de sensibilidade (`scripts/sensibilidade_alns.py`)
e o subpacote `timetable/solver/alns_kiefer/` para `legacy/analise_sensibilidade/`,
desplugando-os do código principal.

- **Motivo:** o `alns_kiefer` era uma implementação **paralela** do ALNS, distinta
  da de produção (`timetable/solver/alns.py`, 16 destrutivos + 13 reparos). A
  sensibilidade rodava sobre ela: mediria a contribuição de operadores/features de
  um algoritmo diferente do que gera os resultados principais (inconsistência
  metodológica), além de usar `variante_janelas="v1"` e pesos soft de *fallback*
  diferentes.
- **Efeito:** o pipeline de produção não muda (nunca importou `alns_kiefer`); só o
  script de sensibilidade dependia dele.
- **Retomada:** ao refazer a sensibilidade, rodar sobre `alns_search` de produção.
  Importância e protocolo em `docs/analises.md (seção análise de sensibilidade)`; mapa de tradução
  em `legacy/analise_sensibilidade/README.md`.

---

### ALNS: variante "atual" renomeada para "proposto"

**Decisão (2026-07):** renomear a variante de ALNS `"atual"` para `"proposto"`.

- **Motivo:** `"atual"` (e o rótulo "features Kiefer") superdimensionava a fidelidade
  ao artigo de Kiefer et al. (2017). A implementação de produção é fortemente
  **adaptada/estendida** (operadores dedicados a turnos e às softs próprias do
  CB-CTT, 16 destrutivos + 13 reparos, 3 modos de seleção). A réplica *fiel* ao
  método virou o `alns_kiefer` arquivado; então o de produção é o **ALNS proposto**.
- **Escopo:** `cli.py` (valor default + validação + print), `experiments/runner.py`
  (seletor, guarda `av=="proposto"`, colunas `proposto_*` do comparativo "ambos"),
  `utils/comparativo_alns_exporter.py` (colunas/rótulos/vencedor), `config.py` e docs.
- **Compatibilidade:** `"atual"` é aceito como **alias** e normalizado para
  `"proposto"` na entrada, configs/notebooks antigos não quebram.

---

### Terminologia: período / horário / timeslot (alinhamento com professores/artigo)

**Decisão (2026-07):** alinhar a nomenclatura do código à terminologia dos
professores da UFES e do artigo (ITC/ERI-ES):

- **horário** = índice do horário dentro do dia (0..N-1); antes chamado `periodo`.
- **período** = par `(dia, horário)` ("segunda às 10h"); é a classe antes chamada `Slot`.
- **timeslot** = período + sala; é a classe antes chamada `OpcaoAlocacao`.

Renomes no **modelo de domínio central**: `Slot`→`Periodo` (campo `.periodo`→`.horario`),
`OpcaoAlocacao`→`Timeslot` (campo `.slot`→`.periodo`), `Alocacao.slot`→`.periodo`,
`AulaFixa.periodo`/`Indisponibilidade.periodo`→`.horario`, `Problema.periodos_por_dia`→
`horarios_por_dia`. O rótulo dos arquivos de instância virou `Horarios_por_dia:`
(o parser aceita o antigo `Periodos_por_dia:` por compatibilidade).

- **Limpeza total concluída:** os aliases de compatibilidade foram **removidos** e
  todos os ~190 pontos de acesso migrados para os nomes canônicos, via codemod com
  regex de **fronteira de palavra** (não colide com `TimeSlot` nem `.periodo_inicio`)
  + ajustes pontuais. Os structs de visualização (`AlocacaoSnapshot`,
  `CandidatoEscolhido`) também passaram a usar `horario`.
- **Validação:** executado ponta a ponta no `toy_UFES`, construtivo (16 aulas,
  hard_ok=True) + ALNS + `python -m timetable.cli` completo, com resultado numérico
  **idêntico** ao pré-refatoração (FO 6→5). Nenhum nome antigo ou alias remanescente.
- **Passada cosmética concluída:** variáveis locais e parâmetros de função também
  foram migrados (`slot`→`periodo` para os que guardam um `Periodo`; `periodo`→`horario`
  para índices de horário), a chave do dump JSON de debug virou `"horario"`, e os
  docstrings/comentários de compatibilidade (agora obsoletos) foram removidos. Só resta
  rodar `black timetable` no Windows para normalizar linhas em branco (o sandbox não
  tem black). Validado de novo ponta a ponta (construtivo + ALNS + CLI completo, FO 6→5).

---

### Refatoração estrutural: modelos, configuração externa, interface de solver e testes

**Decisão (2026-07-15):** consolidar a arquitetura em uma passada única:
modelo de domínio próprio, configuração externalizada em TOML, interface comum
de solver e suíte de testes de regressão.

1. **Modelo de domínio extraído do parser.** As dataclasses `Problema`, `Curso`,
   `Sala`, `Laboratorio`, `Turno`, `Curriculo`, `AulaFixa` e `Indisponibilidade`
   agora vivem em `timetable/models/problema.py` (junto de `models/aula.py`).
   `timetable/parsing/parser_ctt.py` contém **apenas** o parser `load_ctt()` e
   faz re-export de compatibilidade das classes (imports antigos não quebram).
   `timetable/models/instance.py` (código morto) foi removido. Novos parsers de
   formato devem produzir um `Problema` de `timetable.models.problema`.
2. **Janelas v1/v2 arquivadas.** As variantes v1/v2 da soft `janelas_professor`
   foram movidas para `legacy/evaluation_janelas/`; só a **v3** existe em
   produção (`_VARIANTES_JANELAS` no avaliador contém só `"v3"`, default `"v3"`).
3. **Configuração externalizada.** `config/experimento.toml` (versionado)
   substitui as constantes hardcoded do topo do `cli.py`. Precedência:
   defaults do código < TOML < argumentos de CLI. Novos args:
   `--config PATH`, `--instancia PATH` (repetível), `--construtivos a,b`,
   `--alns-variante {proposto,sbpo,ambos,nenhum}`,
   `--alns-modo {todos,focado,unico}`; mantidos `--seed`, `--elite`,
   `--visualizar-construcao`, `--log-level` e a instância posicional. As tabelas
   `[parametros.alns]`, `[parametros.alns_sbpo]` e `[parametros.tabu]` fazem
   override **parcial** dos dicts de `timetable/solver/config.py`. Loader:
   `timetable/experiments/config_io.py` (tomllib/tomli; chave desconhecida =
   erro com a lista das válidas). Dependência condicional: `tomli>=2.0` para
   Python < 3.11.
4. **Interface comum de solver.** `timetable/solver/base.py` define
   `ResultadoSolver` e o registro `SOLVERS = {"alns_proposto", "alns_sbpo",
   "tabu"}` com adaptadores de assinatura uniforme
   `(sol, ctx, *, params, rng, **extras)`. `timetable/experiments/pipeline.py`
   define `ContextoPipeline` e `montar_contexto()`: a montagem canônica
   (parse → expandir_aulas → domínios → cache hard → Avaliador), com
   `PESOS_SOFT_PADRAO` centralizado. O runner usa o registro (sem branches por
   string); um n
---

### Operadores de reparo 2-stage: remoção das variantes *mean* e ativação do estágio 2

**Decisão (2026-07-15):** após auditoria do código contra Kiefer et al. (2017,
Ann Oper Res 252, Seções 3.3.1-3.3.2), corrigir os operadores 2-stage em duas
frentes:

1. **Operadores `2stage_mean_repair` e `2stage_mean_noise_repair` REMOVIDOS**
   (roleta passa de 13 para 11 reparos). *Motivo:* no CB-CTT do artigo, a
   diferença entre as variantes *best* e *mean* está exclusivamente na
   estimativa da **penalidade de capacidade de sala**, que lá é restrição
   *soft* (best: aula com x-ésimo maior nº de alunos recebe a x-ésima maior
   sala; mean: limite tolerante η·u·Σp por período). Na formulação COMP-UFES,
   capacidade é restrição **HARD**: a penalidade que diferencia os dois
   operadores não existe na FO. A implementação anterior aproximava o *mean*
   dividindo todos os custos por η=1,3, o que **não altera o argmin**: sem
   ruído, o operador era comportamentalmente idêntico ao *best* (dois
   operadores redundantes na roleta, diluindo as estatísticas de seleção
   adaptativa). Sem contraparte teórica, optou-se por remover em vez de
   inventar um "falso mean". O parâmetro `repair_eta` foi removido de
   `PARAMETROS_ALNS` e da assinatura de `alns_search`.

2. **Estágio 2 dos operadores 2-stage ATIVADO** (`2stage_best_repair` e
   `2stage_best_noise_repair`). O código calculava a melhor troca de sala
   pós-inserção (mesmo dia/horário) mas **não a aplicava**, dois bugs
   combinados: (a) a variável `melhor_alt` era descartada ao fim do loop;
   (b) a checagem hard das alternativas rodava com a própria aula ainda
   alocada, gerando autoconflito de professor/currículo que descartava toda
   alternativa. Corrigidos ambos: a checagem ocorre com a aula desalocada e a
   melhor troca é efetivada quando reduz a FO. É o análogo, nesta formulação,
   do segundo estágio de atribuição de salas do artigo (aqui período+sala são
   atribuídos juntos no estágio 1 por causa das hard de capacidade/sala).

**Impacto no oráculo de regressão:** toy_UFES, seed 42, PYTHONHASHSEED=0:
FO best permanece **5.0** (ótimo da instância); convergência mais rápida:
**143 → 109 iterações**. Construtivo guloso inalterado (FO 26.0, seed 7).
Testes atualizados em `tests/test_regressao_fo.py` e
`tests/test_solver_interface.py`.

### Rótulo de máquina no nome do arquivo, porque agora há duas máquinas e só uma conta (2026-09-07)

**Contexto:** a partir de agora os experimentos rodam em duas máquinas, uma para desenvolver e
outra só para queimar CPU, e **só os números da primeira entram na dissertação**. Duas classes de
número e nada no arquivo dizendo qual é qual é média calculada por cima das duas sem ninguém
perceber. O risco não vem da separação de máquinas, vem de ela ser invisível no arquivo.

**Mudança, três linhas por script.** `medir_snr.py` e `confrontar_configuracoes.py` ganharam
`--rotulo NOME`, e o `run_irace.ps1` ganhou `-Rotulo NOME`. O rótulo entra no **nome** do arquivo
de saída e da pasta da campanha:

| Onde | Antes | Depois |
|---|---|---|
| `medir_snr.py` | `snr_20260907_143000.jsonl` | `snr_20260907_143000_brisingr.jsonl` |
| `confrontar_configuracoes.py` | `confronto_<carimbo>.jsonl` | `confronto_<carimbo>_exp.jsonl` |
| `run_irace.ps1` | `.../alns_proposto/20260907_143000` | `.../alns_proposto/20260907_143000_exp` |

**O padrão é o nome da máquina, não vazio, e essa é a decisão que importa.** Rótulo que precisa
ser lembrado é rótulo que será esquecido, e o arquivo resultante ficaria com a cara de quem veio da
máquina principal, que é exatamente a confusão que se quer evitar. Com o hostname como padrão
**não existe estado "sem rótulo"**: o nome está sempre certo, e a flag serve só para trocar por
algo curto. O `run_irace.ps1` também grava o rótulo no `manifesto.txt`, ao lado do `host` que já
estava lá.

Rótulo é normalizado: minúsculas, não alfanumérico vira hífen, 24 caracteres no máximo, e
`desconhecido` se sobrar vazio. Conferido que `Computador 2` sai como `computador-2` e `!!!` como
`desconhecido`.

**Verificado que a retomada não quebrou.** O `-Recuperar auto` escolhe a corrida por
`Sort-Object Name -Descending`, e como o carimbo de tempo é prefixo de largura fixa o rótulo não
altera a ordenação: o mais recente continua vindo primeiro. **Ressalva a declarar:** o `auto`
escolhe a corrida mais recente **sem olhar a máquina**. Enquanto as pastas viverem em discos
separados isso é inócuo; se um dia as duas máquinas compartilharem a pasta por nuvem, use o
caminho explícito em vez de `auto`.

**Como ler os números da máquina de experimentos**, registrado aqui porque é decisão de método e
não de nomenclatura: servem para **direção e triagem**, ordenação de configurações, qual carteira
de operadores se paga, se um parâmetro tem efeito, se uma instância satura. **Não servem** para
número absoluto que vá para tabela: custo por iteração, parede, tempo médio. A divergência medida
de `iteracoes` entre interpretadores (130 contra 151, item aberto) é em contagem de iterações
efetivas, então qualquer número por iteração medido na segunda máquina não transfere.

### O comando que o `run_irace.ps1` imprime ao fim da campanha estava errado, e dois instrumentos entram para o confronto (2026-09-07)

**Achado, e ele custaria tempo a quem seguisse a instrução.** A mensagem final do
`run_irace.ps1` mandava rodar:

    python tuning/irace/aplicar_config.py <execDir>/irace.Rdata --solver ... --saida ...

O `aplicar_config.py` **não aceita `.Rdata`**: o primeiro argumento posicional é
`melhores_configuracoes.csv`, gerado pelo `extrair_melhor.R`, como a própria docstring dele
declara na seção "Fluxo completo apos a campanha". A mensagem **omitia um passo do fluxo e passava
o arquivo errado**. Rodada como estava, a linha morre em `UnicodeDecodeError`, porque o `.Rdata` é
binário e o script abre com `encoding="utf-8"`. Falha ruidosa, então não havia risco de resultado
silenciosamente errado, mas havia o de perder tempo procurando defeito no script certo.

Corrigido: a mensagem agora imprime os quatro passos, com os dois instrumentos novos descritos
abaixo. O `execDir` de `20260904_201625` confirma o diagnóstico por ausência: tem
`irace.Rdata`, `irace.stdout.log`, `manifesto.txt` e `avisos_selecao_reativa.log`, e **nenhum
`melhores_configuracoes.csv`**: o passo do `extrair_melhor.R` nunca correu.

---

#### `conferir_config_tuned.py`: confere o TOML contra o log, que não passa pela cadeia

**Por que existe.** Da configuração vencedora até o TOML há três saltos, `irace.Rdata` para CSV
para TOML, e cada um tem índice de elite (`--linha`), nome de coluna e formatação de número. Um
índice trocado produz um TOML **sintaticamente perfeito com a configuração errada**, e nada
acusa: o solver roda, os números saem, e o resultado de 57,7 h fica atribuído a parâmetros que
não venceram.

O script confere contra o `irace.stdout.log`, e a escolha da fonte é o ponto: **o log não passa
por nenhum dos três saltos**, é a saída direta do irace. Concordância entre log e TOML valida a
cadeia inteira de uma vez.

Confere três coisas: os nove valores contra o bloco `Best configurations as commandlines`; o
`iters` do TOML contra o do `manifesto.txt`, porque os parâmetros de trajetória foram sintonizados
para um horizonte (D9) e aplicar noutro é transferência, não aplicação, e tem de ser declarada
como tal; e vazamento treino/teste na lista de instâncias, checagem repetida de propósito, porque
esse é o tipo de erro que não deve depender de um único guarda.

Detalhe de implementação que não era óbvio: **o log do irace no Windows sai em UTF-16 com BOM**
(`ff fe`), e o script detecta a codificação em vez de supor UTF-8.

**Verificado nos dois sentidos, contra o log real da campanha:**

- extrai as **5 elites** do bloco de commandlines, com os 9 parâmetros de cada, e lê
  `iters = 200` do manifesto;
- TOML correto da 137: **9 de 9 parâmetros ok**, `iters` conferido, nenhuma instância de treino,
  código de saída 0;
- TOML da elite errada, simulando `--linha 1`, mais uma instância de treino plantada na lista:
  **acusa as 9 divergências uma a uma, nomeando parâmetro, valor do log e valor do TOML**, mais o
  vazamento, e sai com código 1.

---

#### `confrontar_configuracoes.py`: o confronto `default` × `sintonizado`

Implementa a validação de transferência da decisão D1. Protocolo idêntico ao do `target_runner`:
um único `random.Random(semente)` alimentando construtivo e ALNS na ordem certa, `fo_gulosa_cpp`,
variante V3, custo `FO_best + 10^6 x nao_alocadas` e `10^{12}` se a solução final violar hard.

**Decisão de desenho, e é a que mais importa: rodar em DOIS orçamentos, não só no da avaliação
final.** Um orçamento só confunde duas causas de empate, que aparecem como o mesmo valor-$p$:

| Resultado | Leitura |
|---|---|
| empate nos dois orçamentos | a sintonia não encontrou nada |
| vence no da sintonia, empata no da avaliação | encontrou algo que **não transfere**, e isso é resultado publicável sobre o método |
| vence nos dois | transferência confirmada |

Por isso `--iters` é **obrigatório e sem valor padrão**. Um padrão silencioso aqui produziria
cronograma de resfriamento truncado sem aviso, que é justamente o defeito que a D9 corrigiu.

**Estatística, sem dependência de scipy.** Wilcoxon dos postos sinalizados, pareado por
(instância, semente), **exato por enumeração dos $2^n$ padrões de sinal** quando há 20 pares ou
menos. Acompanham o valor-$p$, porque $p$ sozinho não mede tamanho de efeito: **Hodges-Lehmann**
(mediana das médias de Walsh), que é o estimador pontual que acompanha o signed-rank; o **$r$ de
postos**, $(W^+ - W^-)/(W^+ + W^-)$; e a contagem de vitórias, derrotas e empates.

**Divergência conhecida contra o scipy, declarada na docstring.** Sem empates de posto, esta
implementação reproduz `scipy.stats.wilcoxon(method="exact")` dígito por dígito, conferido em seis
amostras aleatórias de 10 pares. **Com** empates de posto os dois divergem (0,3438 aqui contra
0,3223 no scipy numa amostra de teste), e a documentação do scipy avisa que o método exato não
deve ser usado nesse caso, porque constrói a nula sobre postos inteiros. A enumeração de sinais
sobre os postos **médios** observados continua sendo teste exato condicionado aos postos
absolutos. Empate de posto é frequente nestas instâncias, então a diferença importa.

**Dois guardas que valem mais que o teste em si:**

1. **Guarda do pareamento.** As duas configurações têm de partir da **mesma** solução inicial para
   a mesma semente, e é isso que autoriza o teste pareado. O script **confere** em vez de supor:
   se a FO inicial divergir entre as duas configurações numa semente, ele nomeia as sementes e
   **recusa interpretar** o teste daquela instância.
2. **Guarda da degenerescência.** Se todas as diferenças pareadas são zero, o script declara
   `DEGENERADO` e explica que a instância não distingue configuração naquele horizonte, em vez de
   devolver `NaN` ou, pior, um número. É a lição do `inf` da `VIX_20232` aplicada antes do erro
   acontecer, e não é hipótese remota: a `VIX_20232` já é degenerada a 400 iterações, e a
   `VIX_20241` pode saturar no orçamento da avaliação final.

Rodadas inviáveis (`10^{12}`) são listadas nominalmente antes de qualquer média, com o aviso de
que uma célula assim domina qualquer média.

**Verificado**, com a ressalva de que a verificação é da estatística e do carregamento, não de
ponta a ponta: os seis casos contra o scipy; empates de valor (8 de 10 diferenças nulas) reduzindo
$n$ efetivo para 2 e mudando o método impresso; o caso degenerado devolvendo a bandeira em vez de
exceção; o sinal do Hodges-Lehmann e do $r$ de postos batendo com $-10$ e $-1{,}00$ num caso
construído em que o sintonizado ganha por 10 em todas as sementes; e `postos_medios` com empates.
**A execução do solver não foi testada aqui**, porque a VM Linux desta sessão não subiu: por isso
o teste de fumaça de `--iters 25 --sementes 2` está documentado no cabeçalho, para rodar antes de
comprometer horas.

---

#### O que fica para o autor rodar

Os quatro passos que o `run_irace.ps1` agora imprime. E uma expectativa registrada **antes** de
rodar, para não virar racionalização depois: o Friedman sobre as dez linhas da fase de teste deu
$p = 0{,}94$, ou seja as dez elites são indistinguíveis entre si, então empate contra o `default`
é o resultado provável. Empate **é** resultado: significa que, neste orçamento e neste conjunto, o
espaço de parâmetros não tem gradiente que o irace possa explorar, e a conclusão aponta para o
conjunto de treino, que é onde a varredura de SNR já apontava.

### A campanha do irace rodou 57,7 h e quase não eliminou, e a varredura de SNR explica por quê: o gargalo é o conjunto de treino (2026-09-07)

**Duas campanhas concluídas, nenhuma registrada até aqui. Este é o registro.** A leitura conjunta
das duas responde a decisão **D14** e explica o comportamento do racing, e a resposta contraria a
hipótese que motivou o aumento do orçamento em 03/09.

---

#### 1. Campanha do irace: `20260904_201625`

Início 2026-09-04 20:16, fim 2026-09-07 07:22, **57,7 h de parede** (207.771 s), contra as ~73 h
previstas sobre 316 s por avaliação. Ambiente: `PYTHONHASHSEED = 0`, Python 3.11.9, irace 4.4.3,
R 4.6.1, host BRISINGR, 12 CPUs lógicos, `iters = 200`, teto de 2400 s,
`maxExperiments = 2400`, `mu = 20`, `firstTest = 10`.

**Configuração vencedora, a 137**, filha da 133:

| Parâmetro | Valor |
|---|---|
| `minimo_destroy` | 6 |
| `fracao_destroy` | 0,173004 |
| `fracao_piora_inicial` | 0,157685 |
| `razao_declinio` | 0,000568 |
| `penalidade_nao_alocada` | 781,594172 |
| `repair_k_regret` | 4 |
| `repair_noise_insercao` | 0,100103 |
| `repair_noise_prioridade` | 7 |
| `selecao_reativa_delta` | 5,209776 |

As cinco elites finais são 137, 85, 59, 134 e 58. Vale notar que quatro das cinco têm
`selecao_reativa_delta` entre 4,09 e 8,15, bem acima do default 2,0: **o irace preferiu
concentração forte na seleção reativa**, ainda que o mecanismo estivesse inerte, o que é um
resultado curioso e a registrar, não a interpretar sem mais dado.

**O racing quase não eliminou.** Sete iterações, e em quatro delas **zero eliminações**:

| Iteração | Configurações no início | No fim | Eventos de eliminação |
|---|---|---|---|
| 1 | 22 | 22 | 0 |
| 2 | 27 | 17 | 1 |
| 3 | 29 | 21 | 1 |
| 4 | 34 | 34 | 0 |
| 5 | 42 | 42 | 0 |
| 6 | 12 | 8 | 1 |
| 7 | 8 | 8 | 0 |

**Três eventos de eliminação em sete iterações.** Toda iteração terminou por
`tests without elimination (2) >= elitistLimit (2)`, o W de Kendall caiu para 0,01 a 0,02 no fim,
e o próprio irace imprimiu `You may either increase the budget or set 'minNbSurvival' to a lower
value.` Isso é o regime de colapso que o piloto sintético de 03/09 previu, e a campanha o
confirma em vez de escapar dele.

**`avisos_orcamento.log`: o item `[ALTA]` passa, e passa limpo.** O arquivo **não existe** no
execDir de `20260904_201625`. O mecanismo é de criação preguiçosa, e a prova é o contraste: a
campanha de 01/09 tem o arquivo com 4.182 bytes, as 31 linhas registradas na época. Ausência,
portanto, significa **zero avaliações truncadas pelo teto de 2400 s**, e o orçamento foi igual
entre configurações. O teto de 2400 s, que subiu de 600 em 03/09, foi suficiente.

A varredura de SNR permite dizer por que foi suficiente: a 200 iterações na `ALG_20232`, de 12
configurações amostradas, **só uma** estoura o teto, a `s10`, com `fracao_destroy = 0,370`, em 3
de 5 sementes. As cinco elites da campanha têm `fracao_destroy` entre 0,130 e 0,180, região
tranquila. Sorte de amostragem ou consequência do racing preferir destruição moderada, não se
sabe; o fato é que o teto não foi tocado.

**`avisos_selecao_reativa.log`: o harness declarou a inércia por escrito, no início da corrida.**
O arquivo está lá, com o diagnóstico completo: `B = 100`, `P = 16`, `I = 200`, portanto
$m = B/P = 6{,}25$ amostras por operador por segmento e $S = I/B = 2$ recálculos, contra o mínimo
recomendado de 5 para os dois, mais 16 iterações de aquecimento. É a confirmação empírica do item
que declarava a seleção reativa inerte no orçamento sintonizado: **a campanha sintonizou um ALNS
de seleção praticamente uniforme**, e o instrumento avisou antes de gastar 58 h.

**Fase de teste: 10 configurações, 10 linhas, e nenhuma diferença detectável.** Médias por
instância e soma de postos:

| Config | `VIX_20241` média | `ALG_20241` média | Soma de postos |
|---|---|---|---|
| 137 | 12,8 | 153,0 | **46,5** |
| 59 | 13,4 | 145,0 | 49,5 |
| 85 | 13,2 | 148,0 | 49,5 |
| 133 | 12,8 | 160,0 | 52,0 |
| 7 | 13,2 | 152,0 | 53,5 |
| 3 | 12,6 | 163,0 | 56,0 |
| 56 | 13,0 | 179,0 | 59,5 |
| 134 | 13,0 | 159,0 | 60,0 |
| 4 | 13,4 | 171,0 | 61,5 |
| 37 | 13,2 | 176,0 | 62,0 |

A 137 tem a menor soma de postos, coerente com o que o irace declarou. Mas o **Friedman sobre as
dez linhas dá $\chi^2 = 3{,}55$, 9 graus de liberdade, $p = 0{,}94$**: as dez elites são
**indistinguíveis** no conjunto de teste. A escolha da 137 é a melhor disponível, não uma
diferença demonstrada.

**Um número do log que NÃO deve ser reportado como custo:** `Total CPU user time: 45,45`. É o
tempo de CPU do processo R. O trabalho todo acontece em subprocessos Python, que o R não
contabiliza. O custo da campanha é a parede, 57,7 h.

---

#### 2. Varredura de SNR: `snr_20260906_162254`

360 avaliações, **13,0 h de parede** (779,1 min), 12 configurações sorteadas com semente 42, 5
sementes de execução, 2 instâncias, 3 horizontes. Higiene do dado: **zero erros, zero
`hard_ok = False`, e `iteracoes == iters` nas 360 linhas**, ou seja nenhuma avaliação terminou
por tempo.

| Instância | $I$ | $\sigma_{config}$ | $\sigma_{residuo}$ | SNR | Jackknife (deixa-uma-fora) |
|---|---|---|---|---|---|
| `ALG_20232` | 100 | 32,13 | 95,01 | 0,34 | 0,27 a 0,76 |
| `ALG_20232` | 200 | 42,04 | 66,20 | **0,64** | 0,56 a 0,74 |
| `ALG_20232` | 400 | 34,57 | 54,20 | **0,64** | 0,58 a 0,74 |
| `VIX_20232` | 100 | 0,49 | 1,25 | 0,39 | 0,35 a 0,52 |
| `VIX_20232` | 200 | 0,12 | 0,28 | 0,45 | 0,50 a 0,50 |
| `VIX_20232` | 400 | **0,00** | **0,00** | **degenerado** | não se aplica |

**A `VIX_20232` é degenerada a 400 iterações, no sentido literal:** as 60 células deram FO 11,0.
A 200 iterações, o orçamento da campanha, **58 de 60 células deram 11,0**, e a instância
discrimina em duas. Na prática, **o treino da campanha teve uma instância, não duas.**

---

#### 3. A leitura conjunta, que é o resultado

O teste que decide não é o SNR, é o Friedman direto sobre as 12 configurações amostradas, porque
é exatamente a estatística que o racing usa:

| Instância | $I = 100$ | $I = 200$ (o da campanha) | $I = 400$ |
|---|---|---|---|
| `ALG_20232` | $p = 0{,}56$ | $p = 0{,}19$ | $p = 0{,}036$, **detecta** |
| `VIX_20232` | $p = 0{,}63$ | $p = 0{,}44$ | degenerado, teste impossível |

**No orçamento em que a campanha rodou, nenhuma das duas instâncias de treino produz um Friedman
que detecte diferença entre configurações.** As três eliminações em sete iterações não são
anomalia: são o que este conjunto de treino, neste horizonte, permite.

**A hipótese do horizonte se confirma pela metade e depois morre.** De 100 para 200 iterações o
SNR da `ALG_20232` quase dobrou, 0,34 para 0,64, e o Friedman melhorou de $p = 0{,}56$ para
$p = 0{,}19$. De 200 para 400 o SNR **não mudou**, 0,64 para 0,64, embora o Friedman passe a
detectar ($p = 0{,}036$), ao custo de aproximadamente dobrar a parede. E na `VIX_20232` o mesmo
aumento a leva de quase degenerada a degenerada. Ou seja: **aumentar o horizonte ajuda uma
instância e destrói a outra.**

**Por que 0,64 não bastou, mesmo acima do limiar de 0,5 do piloto.** Três razões, e as três são
medidas: metade dos blocos do racing vem da `VIX_20232`, que não discrimina; o SNR de 0,64 é o da
**amostra uniforme**, isto é o início da corrida, e o irace concentra nas elites nas iterações
seguintes, reduzindo a dispersão entre configurações; e o Friedman direto a $I = 200$ não detecta
nem na `ALG_20232`.

**Conclusão para a D14: o gargalo é o conjunto de treino, não o horizonte.** Subir `iters` para
400 compraria detecção numa instância, perderia a outra por completo, dobraria a parede e
reintroduziria o problema que esta campanha evitou, porque a 400 iterações **12 de 60 células da
`ALG_20232` estouram o teto de 2400 s**. A ação que resta é sobre as instâncias.

**Correção de um número já publicado internamente:** a razão entre o custo da avaliação mais cara
e da mais barata era registrada como **fator 13**, medido em 02/09 sobre três configurações. Sobre
12 configurações amostradas o fator é **25,9** a $I = 200$ e **26,4** a $I = 400$. O número antigo
subestimava por metade, e a razão é a de sempre: três configurações não descrevem um espaço.

---

#### 4. Defeito corrigido no instrumento, encontrado por esta varredura

A tabela imprimiu **`SNR = inf`** para a `VIX_20232` a 400 iterações, e a linha da curva disse
`maximo inf em I=400`. **É defeito meu, do código escrito em 06/09.** Com $\sigma_{config} = 0$ e
$\sigma_{residuo} = 0$ o quociente é $0/0$, e o `decompor` devolvia `float("inf")` sempre que o
denominador fosse zero. Lido rápido, "inf" sugere sinal infinito; o que houve foi o oposto, sinal
nenhum sobre ruído nenhum.

Corrigido: `decompor` devolve `NaN` para $0/0$ e uma bandeira `degenerado`; a tabela imprime
`DEGEN`; e a curva separa os horizontes degenerados em vez de propagá-los para o máximo, com a
explicação de que a instância não contribui ao racing naquele horizonte. Verificado reprocessando
o JSONL de 360 linhas da própria varredura: a linha agora sai como `DEGEN` e a razão max/min da
`VIX_20232` passa a ser 1,15, calculada sobre os dois horizontes válidos, em vez de infinita.

**Lição do método, não do código:** o `inf` não era só cosmético. Ele apareceria numa tabela de
dissertação como sinal excelente onde há instância inútil, e o veredicto de tendência que foi
removido em 06/09 por comparar dois pontos teria dito "CRESCE, fator infinito".

---

#### 5. Achado de protocolo, e é desconfortável

O `manifesto.txt` registra `git_sujo = 21 arquivo(s) modificado(s)`. Pior que isso: **dois
arquivos sob `timetable/` foram editados durante as 57,7 h de corrida**, e como cada avaliação do
irace abre um processo Python novo, ela importou o que estava no disco naquele instante.

| Quando | Arquivo | Mudança |
|---|---|---|
| 2026-09-05 | `timetable/solver/selecao/selecao_reativa.py` | `self.nomes` renomeado para `self.operadores` |
| 2026-09-06 | `timetable/solver/config.py` | `destroy_kappa` e `destroy_beta` entraram no `PARAMETROS_ALNS` |

As duas foram verificadas como neutras em comportamento no dia em que entraram, pelos testes de
regressão bit-a-bit, e a segunda entrou com os mesmos valores que a assinatura já usava. É o que
sustenta manter a campanha em vez de refazer 58 h. Mas a verificação foi feita **fora** da
campanha, e o protocolo do projeto declara que semente, commit, parâmetros e ambiente bastam para
regenerar um resultado: com árvore suja, o hash `0314166` não identifica o código que rodou. Fica
como item aberto, com recomendação de declarar em vez de refazer, e com a regra que faltava:
**não editar `timetable/` com campanha em curso.**

---

#### 6. Efeito no backlog

Fecham: rodar a campanha; conferir o `avisos_orcamento.log`, limpo. Encolhe para `[BAIXA]` o item
da solução inicial inviável na fase de teste, porque **as 100 avaliações de teste não têm um único
`1e12`** e a alteração da função de custo sai de pauta. Ganham dado novo e ficam abertos: a
saturação da `VIX_20232`, agora com degenerescência medida; a validação da transferência, agora
desbloqueada e com a expectativa de empate registrada por escrito antes de rodar. Entram dois:
gerar e conferir o TOML da 137, e declarar a árvore suja. Backlog de 21 para 20 itens, com
`[ALTA]` de 9 para 8.

### `medir_snr.py` ganha amostra aleatória do espaço de busca, e o instrumento deixa de ser cego ao $\delta$ (2026-09-06)

**Item `[ALTA]` resolvido: o `medir_snr.py` agora sorteia configurações do próprio
`parameters.txt`.** O gargalo da D14 nunca foi o número de sementes, era o de configurações: com
as três fixas, $\sigma_{config}$ tem **2 graus de liberdade**, e por isso saltava entre execuções
com as mesmas sementes (66,29 para 48,21 a 50 iterações, 45,46 para 82,99 a 100). Dobrar sementes
melhora apenas $\sigma_{residuo}$, que já tinha 18.

**Como foi feito, e o que NÃO foi feito.** Não há amostrador novo: o modo amostrado reaproveita
`smoke_test.sortear_config` e o leitor de `[forbidden]` de `medir_custo_avaliacao.py`, que é o
mesmo par que o script de custo já usava. Dois sorteadores do mesmo espaço seriam uma divergência
esperando para acontecer.

| Flag | Efeito |
|---|---|
| `--configs N` | sorteia N configurações; `0`, o padrão, preserva o modo contrastante histórico |
| `--semente-configs S` | semente do sorteio, eixo independente das sementes de execução |
| `--cenario` | de qual cenário sai o `parameters.txt` |
| `--config-file` | reusa um sorteio gravado, e é como o worker recebe as configurações |

**Uma decisão de desenho que não era óbvia: o arquivo de configurações é necessário, não é
conveniência.** Os workers rodam em **processos separados**, e portanto não herdam o sorteio feito
no processo pai. Sem gravar o sorteio e passá-lo por `--config-file`, cada worker sortearia o seu,
e a tabela configuração × semente mediria coisas diferentes em cada célula, em silêncio. O arquivo
vai para `<saida>.configs.json`, e serve de registro do que foi medido, que o protocolo do projeto
exige junto de semente, versão e ambiente.

**Cada linha do JSONL passou a carregar os próprios parâmetros**, no campo `params`. Assim o
arquivo é auditável sozinho e o `--resumir` de uma medição antiga não depende do que está no
código hoje. Junto veio a correção que isso exigiu: o `resumir` tirava os nomes das configurações
do dicionário `CONFIGS` do módulo, e no modo amostrado elas se chamam `s01..sNN` e não existem no
código. Agora os nomes saem do dado, com as fixas primeiro quando presentes, para a tabela não
mudar de ordem entre execuções.

**Tipagem, que era um erro esperando acontecer.** O `sortear_config` devolve tudo como string,
porque é o que o irace passa na linha de comando, e o `PARAMETROS_ALNS` é tipado. Passar `"5"`
onde se espera `5` muda comparação e aritmética em silêncio. O valor é convertido pelo tipo
declarado no `parameters.txt`: `i` para int, `r` para float. Conferido: as configurações sorteadas
saem com 3 inteiros e 6 floats.

**O achado que o trabalho produziu, e que o item não previa: no modo contrastante o instrumento é
cego ao parâmetro do mecanismo que é a contribuição central do trabalho.** As três configurações
fixas têm **8 chaves**, e o espaço de busca tem **9** desde 04/09, quando `selecao_reativa_delta`
entrou. Elas não variam o $\delta$. Ou seja, todas as medições de SNR feitas até aqui mediram um
espaço em que o expoente da seleção reativa era constante. O modo amostrado inclui o $\delta$
automaticamente, porque lê o `parameters.txt`. A declaração de viés do resumo foi reescrita para
dizer isso no modo contrastante.

**O resumo agora imprime os graus de liberdade antes do viés**, com aviso quando o numerador tem
menos de 9: o SNR é razão entre dois desvios estimados, e sem essa linha quem lê a tabela não tem
como saber que a segunda casa decimal é ficção. O aviso diz explicitamente que acrescentar
sementes não resolve.

**Verificado, em quatro frentes:**

- **Amostrador isolado:** 9 chaves por configuração, incluindo `selecao_reativa_delta`; tipos
  corretos; sorteio idêntico com a mesma semente e diferente com outra; **zero violações da seção
  `[forbidden]` em 200 sorteios** (a regra `minimo_destroy > 8 & fracao_destroy < 0,10`).
- **Ponta a ponta, modo amostrado:** 4 configurações × 3 sementes na `VIX_20232` a 25 iterações,
  12 avaliações, todas com sucesso. O $\delta$ chega ao solver: a linha do JSONL da `s01` traz
  `selecao_reativa_delta = 0,659119`.
- **`--resumir`** do arquivo produzido devolve o mesmo SNR da execução ao vivo (0,53), o que prova
  que a leitura não depende do estado do módulo.
- **Modo histórico preservado:** sem `--configs`, o script roda as três fixas e imprime a
  declaração de viés contrastante, incluindo o aviso novo sobre o $\delta$. Exclusão mútua entre
  `--configs` e `--config-file` recusa com mensagem, em vez de escolher por conta própria.
- Suíte completa com `PYTHONHASHSEED=0`: 33 passam, 1 `xfail`, idêntico a antes. `py_compile` no
  arquivo alterado, e varredura de travessões em `tuning` reportando zero arquivos a alterar.

**Ressalva de ambiente, e ela importa para o que vem depois:** as 12 avaliações de teste rodaram
na VM Linux desta sessão, com 2 núcleos, e a média foi de 12 s por avaliação a 25 iterações. **Não
são número de dissertação**, servem só para provar que o caminho funciona. A varredura de verdade
tem de rodar na máquina do experimento, com `PYTHONHASHSEED=0`, e o comando sugerido é
`--configs 12 --sementes 5`, que dá 11 graus de liberdade no numerador.

**O que isto destrava:** a D14. Com o nível de SNR medido sobre uma amostra do espaço, e não sobre
os dois cantos mais o default, o número passa a ser comparável ao 0,16 da campanha real e à curva
do piloto sintético, que é a leitura que a decisão precisa.

### Varredura dos `[ALTA]`: a Tabela 3 nunca esteve exposta ao `PYTHONHASHSEED`, e dois itens de redação já estavam escritos (2026-09-06)

**Passagem de verificação sobre os onze itens `[ALTA]`, antes de gastar esforço executando
qualquer um.** O padrão que apareceu na varredura dos `[MÉDIA]` se repetiu: três itens
descreviam trabalho que já estava feito ou que partia de premissa falsa. **A lista cai de 11 para
10 itens, e dois dos dez encolhem:** um item saiu inteiro, e dois perderam metade do escopo.

**1. A premissa de exposição da Tabela 3 era falsa, e a medição prova.** O item do
`PYTHONHASHSEED` afirmava, na ação (c), que a `tab:construtivo` do artigo (dez sementes, refeita
em 03/09) não seria reproduzível sem a variável fixada. **A tabela reporta a solução construtiva,
e o construtivo é invariante ao hash.** Medido com `--alns-variante nenhum --construtivos
fo_gulosa_cpp` e quatro valores de `PYTHONHASHSEED` (0, 1, 2 e 7), em quatro casos escolhidos por
serem os mais expostos a ordem de iteração:

| Caso | FO com hash 0 / 1 / 2 / 7 |
|---|---|
| `VIX_20232`, semente 42 | 18 / 18 / 18 / 18 |
| `ALG_20232`, semente 42 | 1635 / 1635 / 1635 / 1635 |
| `ALG_20241`, semente 51, a que deixa aula fora e exerce o reparo por explosão | 400 / 400 / 400 / 400 |
| `ALG_20241`, semente 44, o "pior" da tabela | 2435 / 2435 / 2435 / 2435 |

A escolha dos casos não foi por conveniência: a semente 51 é justamente a que dispara o caminho
de reparo por explosão, e a 44 é a de pior FO. Se houvesse dependência de ordem no construtivo,
seria ali.

**E as duas tabelas de resultado do ALNS estão inteiramente em `\pendente{}`.** Conferido no
`tabela_horario.tex`: `tab:resultados` e `tab:comparacao` não têm um único número publicado.
Somando as duas conferências, **nada do que hoje está no artigo depende da trajetória do ALNS**.

**Consequência para o item, e ela não é "está tudo bem":** a ação (c) fecha sem trabalho, porque
não havia exposição a corrigir. A ação (b), ordenar antes de iterar sobre `set`/`dict`, continua
obrigatória, mas muda de natureza: deixa de ser conserto de resultado divulgado e passa a ser
**pré-requisito da campanha**, a fazer antes que a `tab:resultados` seja preenchida. O prazo é
melhor do que se pensava; a obrigação é a mesma.

**2. A separação dos dois esquemas de adaptação já estava escrita.** O item pedia distinguir na
redação o esquema em uso (média da FO por operador, estilo GRASP reativo) do esquema clássico de
pesos (recompensa por evento discreto com média móvel exponencial, estilo Ropke e Pisinger),
"sem misturar terminologia". A seção de seleção reativa do artigo faz exatamente isso, nomeando
os dois eixos de diferença: **o sinal** (média da função objetivo contra pontuação por evento
discreto) e **a memória** (reiniciada a cada bloco de $B$ iterações contra decaimento exponencial
com fator de reação). E o parágrafo seguinte declara que a implementação disponibiliza os dois e
só o reativo opera na versão avaliada, com comentário no fonte apontando a condição exata
(`alns.py:1894` e o ramo inerte em `alns.py:2294`).

**O terceiro eixo que o item pedia, o viés, está no texto em substância e não por rótulo:** a
seção diz que reiniciar a memória torna a distribuição "mais sensível ao regime recente da busca
e menos dependente do histórico distante", e a nota de invariância de escala diz que o que governa
a concentração é a dispersão relativa dos $M_i$. **Não foi acrescentado parágrafo para nomear o
eixo**, e a razão é explícita: o artigo está com 14 páginas contra o limite de 12, e gastar espaço
rotulando o que já está dito seria trabalhar contra a outra restrição.

**3. A declaração de inércia da seleção reativa também já estava escrita**, no parágrafo de
limitações, com os números conferidos e agora protegidos pela trava do verificador. O item foi
reescrito para o que de fato sobra dele: a **decisão D14**, que não é redação e que depende do
instrumento, porque sem amostra aleatória de configurações no `medir_snr.py` a decisão não se
sustenta com o que se mede hoje.

**Higiene:** removido o `_patch_trav_tmp.py` da raiz do repositório, script descartável que eu
deixei para trás na limpeza dos travessões. Não estava rastreado pelo git, então era lixo local
puro.

**O que a varredura NÃO fez, e é o ponto:** nenhum dos dez itens restantes foi executado. A
verificação custou minutos, tirou um item da lista e cortou metade de outros dois; executar sem
verificar teria custado horas escrevendo o que já estava escrito. Dos dez que ficam, sete dependem
da campanha, de terceiros ou de decisão do autor, e três são trabalho de código que cabe fazer
aqui: a amostra aleatória de configurações no `medir_snr.py`, o modo de carteira no harness de
triagem, e a avaliação incremental da FO, que é o teto de velocidade de todo o resto.

### Varredura dos seis itens `[MÉDIA]`: um estava resolvido há um dia, dois eram decisão disfarçada de tarefa (2026-09-06)

**Resultado da varredura: dos seis itens `[MÉDIA]`, nenhum era uma tarefa técnica em aberto.**
Um já estava resolvido, dois eram decisões já tomadas que o arquivo continuava apresentando como
trabalho pendente, dois dependem de terceiros e um depende da campanha. O trabalho útil da
passagem não foi executar seis itens, foi descobrir que o backlog estava classificando errado, e
instalar uma trava no único deles que podia apodrecer em silêncio.

**1. O veredicto de tendência do `medir_snr.py` já estava corrigido, e o item ficou no arquivo.**
A correção entrou em 2026-09-06 e está registrada neste arquivo, na entrada dos três itens de
redação e instrumento. O item do `PENDENCIAS.md` não foi removido junto. **É falha de processo,
minha:** a política acordada é que o item sai do `PENDENCIAS.md` quando entra no `CHANGELOG.md`,
e aqui a segunda metade aconteceu sem a primeira. Conferido no código antes de remover: o bloco
`vals[-1] > vals[0]` não existe mais, e no lugar dele está a curva descritiva com o aviso
explícito de ausência de veredicto (`medir_snr.py`, linhas 221 a 252).

**2. `iters` da avaliação final: a parte que podia apodrecer em silêncio foi travada.** O item
tem duas metades. A primeira, medir o custo por iteração da configuração **sintonizada** para
recalibrar as 740 iterações, depende da campanha e continua aberta. A segunda era um risco de
outra natureza: o parágrafo de limitações do artigo cita **740 iterações**, **sete atualizações**
da distribuição e **14%** de horizonte em regime uniforme, e os três saem de `iters` e de
`selecao_reativa_b`. No dia em que o `iters` fosse recalibrado, os três números do artigo ficariam
errados, e a maneira de descobrir isso seria reler o parágrafo por acaso.

**Cinco declarações novas no `scripts/verificar_consistencia_docs.py`** conferem os três números
mais o período $B$ nos dois lugares em que o parágrafo o declara, contra
`config/experimento.toml` (`[parametros.alns].iters`) e o `PARAMETROS_ALNS`. Os derivados são
calculados, não copiados: `atualizacoes_final = iters // B` e
`pct_uniforme_final = round(100 * B / iters)`, com o raciocínio de cada um documentado na
propriedade. O verificador vai de 31 para **36 declarações**, e roda em
`tests/test_consistencia_docs.py`, então a suíte acusa junto.

**Verificado por teste destrutivo**, porque trava que nunca falhou não é trava: trocando `iters`
para 900 em cópia do `experimento.toml`, o verificador sai com código 1 e nomeia as três linhas
do artigo, dizendo em cada uma o que o código diz e o que o texto diz (900 contra 740, 9 contra 7,
11 contra 14). Arquivo restaurado em seguida, `iters` confirmado de volta em 740.

**Extensão de mecanismo, e por que ela era necessária.** O verificador convertia o grupo
capturado com `int()`, o que só aceita dígito. O artigo escreve "sete atualizações" por extenso,
como é de praxe em texto acadêmico em português para número pequeno. A alternativa seria reescrever
a prosa para caber no verificador, o que é o rabo abanando o cachorro. Em vez disso, a `Checagem`
ganhou um campo `converter`, com `int` como padrão, e o script ganhou um mapa `NUM_PT` mais a
função `por_extenso`. Serve para qualquer declaração futura escrita em palavra.

**3. Teste de significância agregado e limitação do treino: eram dois itens para o mesmo
trabalho.** O primeiro pedia "declarar como trabalho futuro no texto", e a conferência mostrou que
**isso já está no artigo**, em dois lugares: o parágrafo de limitações diz que o conjunto de
avaliação de duas instâncias é insuficiente para teste agregado entre instâncias, razão do reporte
por instância; e a conclusão prevê, como trabalho futuro, estender o conjunto para substituir o
reporte por instância pelo teste agregado. O segundo item pedia transportar a limitação do treino
para a dissertação. Os dois têm o mesmo resíduo, transportar para os capítulos 4 e 5 da
dissertação, que seguem esqueletos. **Consolidados em um item `[BAIXA]`** que lista as três
limitações e o trabalho futuro numerados, para que o transporte seja uma passagem só e não três.

**4 e 5. As duas mensagens às coordenações: assinatura preenchida, para que só reste o envio.**
Os dois itens dependem de resposta de terceiros e o gargalo declarado era "o que falta é o envio".
A mensagem, porém, ainda tinha lacunas de autoria que o autor teria que preencher à mão. Foram
preenchidas a partir da folha de aprovação da dissertação: autor, orientadora
(Prof.ª Dr.ª Maria Claudia Boeres), coorientador (Prof. Dr. Edmar Hell Kampke) e programa.

**Três lacunas ficaram, e ficaram de propósito**, porque nenhuma está no repositório: o
destinatário; o nome oficial do curso do noturno de Alegre, que a instância não registra (ela traz
só os códigos das disciplinas, `ED1CC`, `CIRCDIG`, `LOGCOMP1` e outros); e o contato de retorno,
deixado como `[e-mail institucional / telefone]` porque mensagem a coordenação convém sair de
endereço institucional, e o endereço que o projeto conhece não é institucional. Inventar qualquer
um dos três seria pior que deixar em branco. Os dois itens foram marcados
`[MÉDIA, AGUARDA ENVIO]`, para que o backlog distinga o que espera terceiro do que espera
trabalho.

**6. `percentual_elite` reativo: era decisão tomada apresentada como tarefa.** O texto do próprio
item já dizia que o mecanismo reativo precisa de média sobre várias construções e que o construtivo
roda uma vez por instância, ou seja, com uma observação não há média a reagir, e concluía que é
"candidato natural a trabalho futuro, não a escopo atual". Um item que conclui contra a própria
execução não é item de média importância. **Reclassificado para adiado, com critério explícito de
retomada:** existir multi-start no construtivo, isto é, mais de uma construção por instância na
mesma execução.

**Estado do backlog depois da varredura:** 22 itens, sendo 11 `[ALTA]`, 1 `[MÉDIA]` de trabalho,
2 `[MÉDIA, AGUARDA ENVIO]`, 6 `[BAIXA]` e 2 adiados. Verificador com 36 declarações,
`tests/test_consistencia_docs.py` com 2 testes passando.

### Compactação do artigo do SBPO: adiada por decisão, com o material da análise preservado (2026-09-06)

**Decisão:** o artigo fica com 14 páginas por agora. A compactação sai do `PENDENCIAS.md` e passa
para a revisão de conteúdo que o autor fará, na qual o que entra e o que sai será decidido junto,
e não como corte de espaço isolado. **A restrição não deixou de existir**, e é por isso que o
material da análise fica registrado aqui em vez de ser descartado com o item.

**A restrição, com fonte.** Normas de submissão do SBPO 2026: no máximo **12 páginas A4** para
artigo completo, **incluindo tabelas, gráficos, referências e agradecimentos** (resumo estendido:
4). Fonte: <https://proceedings.science/cfp/sbpo-2026>, conferida em 2026-09-06. Submeter com 14
páginas é motivo de recusa administrativa, antes de qualquer avaliação de mérito.

**O que foi medido.** Compilação com `latexmk` e MiKTeX 25.4 na máquina do experimento: **14
páginas**, 630 KB, sem erro de LaTeX. A estimativa anterior, de 13 mais 1 de crescimento, se
confirmou. Faltam duas páginas.

**A contagem está inflada, e a medição correta ainda não foi feita.** As 14 páginas incluem os
**29 marcadores `\pendente{}`**, que renderizam em vermelho com o texto "[PENDENTE: ...]" e
alguns ocupam frases inteiras. A versão a submeter não os terá. O preâmbulo já traz a macro vazia
comentada, logo abaixo da versão colorida: trocar as duas linhas e recompilar dá o número real.
**Esse é o primeiro passo de qualquer corte**, porque parte do estouro pode ser só marcador, e
cortar conteúdo antes de saber quanto é marcador é cortar no escuro.

**Onde cortar sem perder informação, se o estouro persistir:** fundir as colunas `melhor` e
`pior` da `tab:construtivo` em uma só (`melhor / pior`) e mover as notas da tabela para o texto.
**Não cortar as colunas $n$, $s$ nem $\bar{t}$**: são elas que sustentam a passagem de execução
única para dez sementes, e a coluna de tempo entrou em 06/09 justamente porque o teto publicado
estava subdeclarado (3,2 s contra os 4,99 s medidos).

**Os três `Overfull \hbox` seguem no backlog, e por quê.** Eles não são problema de contagem de
páginas: são texto saindo da margem, defeito visível no PDF submetido independentemente de o
artigo ter 12 ou 14 páginas. Ficaram como item próprio, reclassificado para `[BAIXA]`, com as
medidas de 06/09: 56,4 pt no parágrafo da fórmula de $k$ (linhas 484 a 491) e 24,1 pt em cada uma
das duas tabelas de resultados (linhas 798 a 806 e 826 a 835).

### Dissertação compilada: as quatro citações não resolvidas eram `.aux` obsoletos no diretório de fonte (2026-09-06)

**Item encerrado:** compilar a dissertação e conferir as duas seções inseridas em 02/09. O PDF
sai com 30 páginas, sem erro de LaTeX, com as duas seções numeradas como 2.1 e 4.1, no sumário
e nas páginas 22 e 25.

**O sintoma.** `latexmk` reportava `Latex failed to resolve 4 citation(s)`, todas de
`ribeiro:25` e `lopez-ibanez:16`, as duas entradas novas do `bibliografia.bib`. O item
suspeitava do `\textordmasculine{}` no `booktitle`. **A suspeita estava errada.**

**A causa, provada.** O `bibtex` estava lendo `.aux` de 27/05, obsoletos, deixados no
diretório de FONTE. O `latexmk` roda com `-outdir=build`, então o `bibtex` é invocado como
`bibtex build/dissertacao-vitor_amorim`, com o diretório do projeto como diretório corrente. O
`.aux` de topo traz `\@input{capitulos/ch2-literatura.aux}`, caminho RELATIVO, e o `bibtex`
resolve esse caminho a partir do diretório corrente, não a partir do diretório do `.aux` de
topo. Havia cinco `.aux` de 27/05 em `capitulos/`, anteriores às seções de 02/09 e portanto sem
nenhum `\citation`. O `bibtex` os leu em vez dos de `build/capitulos/`, e as quatro citações
simplesmente não existiam para ele.

**O que tornava isso difícil de ver: o `bibtex` não avisa.** Ele avisa quando uma chave citada
não está na base (`Warning--I didn't find a database entry for ...`), não quando a citação não
chega até ele. O `.blg` fechava com `warning$ -- 0` e `You've used 5 entries`, tudo aparentando
normalidade, e as quatro citações do capítulo 1, que ficam no `.aux` de topo e não em `.aux` de
nível 1, resolviam corretamente. A bibliografia era gerada, aparecia no PDF e estava
incompleta.

**Reproduzido em experimento mínimo**, para não ficar em hipótese: documento com `\include` de
um subdiretório, uma referência, compilação com `-output-directory=build`. Com um `.aux`
obsoleto plantado no diretório de fonte, o `bibtex` lê o obsoleto, reporta `You've used 0
entries`, escreve `.bbl` vazio e **não emite aviso algum**. Removido o obsoleto, o mesmo comando
reporta `You've used 1 entry` e a referência entra.

**Correção.** Removidos os cinco `.aux` de 27/05 em `capitulos/` e o `tabela_horario.aux` de
27/05 na raiz do artigo (este último inofensivo, porque o artigo não usa `\include`, mas é o
mesmo resíduo). Os `.aux` já estavam cobertos por `*.aux` no `.gitignore`, então eram resíduo
local puro e nada se perdeu. Depois disso, `bibtex` usa 7 entradas, o `.bbl` traz os dois
`\bibitem` novos e o `latexmk` fecha sem aviso de citação ou referência pendente.

**A origem do resíduo é mistura de modos de compilação.** Quem compila uma vez sem
`-outdir=build`, por exemplo abrindo o `.tex` num editor que chama `pdflatex` direto, deixa
`.aux` no diretório de fonte, e a partir daí toda compilação com `-outdir` passa a ler a
bibliografia pelo `.aux` errado, em silêncio. **A recomendação é não misturar:** ou sempre
`-outdir=build`, ou `latexmk -C` antes de trocar de modo.

**O `\textordmasculine{}` funciona.** A referência sai como
`Anais do 57º Simpósio Brasileiro de Pesquisa Operacional`, e o `\citeonline{ribeiro:25}`
renderiza `Ribeiro, Kampke e Mauri (2025)`. Verificado no texto extraído do PDF, não só no
`.bbl`.

**Achado secundário: o `abntex2-alf.bst` v1.9.7 ignora o campo `doi`.** A entrada `ribeiro:25`
traz `doi = {10.59254/sbpo-2025-212456}` e o campo não aparece na referência formatada, que
mostra apenas o `url`. Não é erro de compilação e não foi alterado: se o DOI precisar aparecer,
a via é colocá-lo como `url = {https://doi.org/...}` ou em `note`, e isso é decisão de
formatação da bibliografia, não desta correção.

**Erro de conteúdo encontrado na conferência das seções, e corrigido.** A seção 4.1 fechava com
"o espaço de busca passa de nove para oito parâmetros, elevando de 133 para 150 o número de
experimentos por parâmetro sob o mesmo orçamento de 1200 avaliações". A frase estava correta em
02/09 e ficou desatualizada duas vezes desde então: em 03/09 `maxExperiments` passou de 1200
para 2400, e em 04/09 o expoente $\delta$ da seleção reativa entrou no espaço, que voltou a
nove parâmetros. Os números 133 e 150 descreviam uma campanha que não é a executada. A frase
agora registra o efeito da D9 (nove para oito) e, em parágrafo próprio, o estado da campanha:
nove parâmetros, 2400 avaliações, 267 experimentos por parâmetro, acima do piso de 200 da regra
de bolso. Conferido contra `parameters.txt` (nove linhas de parâmetro) e `scenario.txt`
(`maxExperiments = 2400`).

**Os demais números das duas seções foram conferidos um a um** contra o cabeçalho do
`parameters.txt`, que é a fonte deles, e todos batem: $f(s_0) = 19$ e $1790$; $T_0 = 1{,}371$ e
$129{,}1$; $T_{100} = 0{,}905\,T_0$ para $\beta = 0{,}999$; o teto
$\beta \le \exp(-\ln(129{,}1)/100) = 0{,}953$; os $47\%$ de amplitude inoperante (46,9% na
fonte); $T_{\min} = 1$ como $73\%$ de $T_0$ em VIX e $0{,}77\%$ em ALG; os tetos $0{,}967$ e
$0{,}924$ com $T_{\min} = 0{,}05$. A conta de 140 níveis do trabalho citado,
$\ln(10^{-4})/\ln(0{,}9362)$, fecha em 139,7.

**Não verificado, e declarado como tal:** os valores atribuídos a Ribeiro, Kampke e Mauri (2025)
no texto ($T_0 = 100$, $\beta = 0{,}9362$, $N_v = 500$, $T_{final} = 0{,}01$, seis parâmetros
calibrados) não foram conferidos contra o PDF dos anais nesta passagem. O comentário do
`bibliografia.bib` registra que foram extraídos de lá em 02/09. **Conferir antes da defesa**,
porque atribuição de número a trabalho de terceiro é o tipo de afirmação que não se sustenta em
memória.

**Ruído herdado do template, registrado para não ser confundido com problema das seções novas:**
`\settocpreprocessor` está marcado como obsoleto pelo `memoir` e será removido em 2026; o
`todonotes` avisa que `marginparwidth` está abaixo de 2 cm; há `destination with the same
identifier (name{page.1})` do `hyperref`; e os `Overfull`/`Underfull \hbox` se concentram na
ficha catalográfica do template e nas listagens do `ch1-introducao.tex`. Os capítulos 3 e 5
seguem esqueletos de oito linhas e não produzem página de conteúdo.

**Verificação executada em ambiente independente.** A compilação foi refeita com TeX Live 2023 e
`abntex2` sobre uma cópia da fonte, fora da máquina do experimento, para separar a causa de
qualquer particularidade da instalação MiKTeX: mesmo resultado, 30 páginas, `rc = 0`, sem
citação pendente.

### `destroy_kappa` e `destroy_beta` saem da invisibilidade, e o artigo estoura o limite do SBPO (2026-09-06)

**1. O artigo compila sem erro, e tem 14 páginas contra um limite de 12.** Primeira compilação
depois das edições de 05 e 06/09, com `latexmk` e MiKTeX 25.4 na máquina do experimento: zero
erros de LaTeX, nenhum `Extra alignment tab` nas duas tabelas alteradas, citações e referências
resolvidas na terceira passada.

O limite do SBPO 2026 foi confirmado nas normas de submissão: **12 páginas** A4 para artigo
completo, incluindo tabelas, gráficos, referências e agradecimentos
(<https://proceedings.science/cfp/sbpo-2026>). A estimativa que estava no backlog, 13 páginas
mais uma de crescimento, se confirmou exatamente. O item foi promovido de `[MÉDIA]` para
`[ALTA]`, porque deixou de ser "conferir contra o limite" e passou a ser "cortar duas páginas",
com prazo externo.

**Ressalva registrada no item, e ela pode mudar a conta:** as 14 páginas incluem os 29
marcadores `\pendente{}`, que renderizam em vermelho e alguns ocupam frases inteiras. A versão
a submeter não os terá, e o preâmbulo já traz a macro vazia comentada. Medir sem eles **antes**
de planejar cortes.

Três `Overfull \hbox` também ficaram registrados: 56,4 pt no parágrafo da fórmula de $k$, que é
quase 2 cm fora da margem e se resolve levando a expressão para display, e 24,1 pt em cada uma
das duas tabelas de resultados.

**2. `destroy_kappa` e `destroy_beta` foram expostos no `PARAMETROS_ALNS`.** Os dois existiam
apenas na assinatura de `alns_search`, com o default declarado lá. A consequência é que não
eram configuráveis pelo `experimento.toml` e não apareciam em nenhuma tabela de parâmetros
gerada a partir do dicionário.

O que estava invisível é relevante: `destroy_kappa = 5,0` é o $\kappa$ de Kiefer (Algoritmo 3,
Seção 3.2.3), que governa a roleta interna dos operadores por
`idx = floor(n \cdot U(0,1)^{\kappa})`, é usado por pelo menos quatro destrutivos, e $\kappa = 5$
é intensificação forte. **É plausível que pese mais no desempenho do que
`repair_noise_prioridade`, que está no espaço de busca.** Enquanto o parâmetro não constava do
dicionário, essa hipótese não podia nem ser formulada a partir da configuração.

Entram **fixados**, com o valor que a assinatura já usava, então o comportamento não muda. Se
entram no espaço de busca é decisão para depois da triagem de sensibilidade: acrescentar
parâmetro ao espaço antes de saber quais operadores se pagam é gastar orçamento de campanha.

**As duas travas funcionaram, e vale registrar porque foi o primeiro teste real delas.** O
gerador da ficha acusou a mudança de 48 para 50 chaves e reclassificou sozinho; o
`verificar_consistencia_docs.py` apontou **cinco divergências** no `espaco_de_busca.md`, com
arquivo e linha: fixos ativos de 8 para 10, total de 48 para 50, só-da-assinatura de 3 para 1,
e as duas contagens do fecho. Nenhuma delas teria sido notada à mão.

**Verificado:** suíte completa com `PYTHONHASHSEED=0` em 33 passam e 1 `xfail`, idêntico a
antes, e `smoke_test.py` do irace com os mesmos custos de sempre (9,0 e 11,0 na `toy_UFES`). É
a prova de que expor as chaves com os mesmos valores não altera trajetória.

**3. As mensagens para as duas coordenações foram redigidas**, em
`docs/mensagens_coordenacao_20260906.md`: as três perguntas da `ALG_20261` e o pedido de salas
e laboratórios da `CC_20262`, com os três pontos bloqueantes separados dos quatro que podem
seguir com suposição declarada. Cada pergunta diz o que se pretende fazer com a resposta e o
que acontece sem ela, porque pergunta sem contexto volta sem resposta ou com resposta genérica.

Os dois itens continuam abertos, porque o que falta é o **envio**, mas deixaram de estar
parados por falta de redação, o que é o estado deles desde 13 e 26/08. São os únicos itens do
backlog cuja resposta não depende do projeto, e portanto os únicos que rendem em paralelo com
todo o resto.

### Três itens de redação e instrumento: SNR sem veredicto, registro histórico completo, orçamento declarado (2026-09-06)

**1. O `medir_snr.py` emitia veredicto de tendência a partir de dois pontos.** O bloco "O SNR
CRESCE COM O HORIZONTE?" decidia por `vals[-1] > vals[0]`, comparando o primeiro com o último
horizonte e **descartando os do meio**. Na varredura de cinco pontos ele imprimiu "CRESCE,
fator 1,11" para a `ALG_20232`, cuja sequência é 0,60 / 0,74 / 0,49 / 0,50 / 0,67. O máximo
está em $I = 100$ e o mínimo em $I = 200$, ou seja o máximo vem **antes** do mínimo: não há
tendência monotônica, e o veredicto saía em letras maiúsculas.

O veredicto foi **removido em vez de melhorado**, e a escolha é deliberada: com uma observação
por célula e poucos horizontes, nenhuma estatística de tendência calculada ali teria poder para
sustentar afirmação, e número com intervalo largo apresentado como veredicto é pior que número
nenhum. Ficam a curva, o mínimo e o máximo com os horizontes em que ocorrem, a razão entre eles
e uma linha dizendo o que faltaria para afirmar: intervalo por reamostragem das sementes, que
este script não produz. Verificado reexecutando a função com a sequência real de 03/09.

Isso importa além da estética porque o script está no caminho crítico da **decisão D14**, e a
decisão que ele informa é o orçamento por avaliação de uma campanha de 73 horas.

**2. As três lacunas do registro histórico foram fechadas** por uma entrada retroativa na
posição cronológica de 01/09, que documenta a mudança de unidade do orçamento, a saída dos
quatro parâmetros do espaço de busca, a queda de `maxExperiments` de 3600 para 1200 em duas
etapas no mesmo dia, e a decisão D4. Todo número vem dos comentários de `scenario.txt`,
`parameters.txt` e `default.txt`, que são a fonte que sobreviveu; a data da D4 segue não
atestável e isso ficou declarado em vez de arbitrado. O `decisoes.md` foi atualizado nos dois
lugares que classificavam as lacunas como abertas.

O motivo de isso vir antes de outros itens: a política adotada em 05/09, de que item só sai do
`PENDENCIAS.md` depois de registrado no `CHANGELOG.md`, **depende de o registro ser confiável**.
Com três lacunas conhecidas, ele não era.

**3. O artigo passou a declarar que orçamento em iterações não é orçamento em trabalho.** O
parágrafo novo explica por que a unidade é iteração e não tempo, que é a não uniformidade da
degradação sob limite de tempo, e traz o número que quantifica a contrapartida: medido na
`VIX_20232` com a mesma semente e 100 iterações, o custo por avaliação vai de **13 s** no
extremo de destruição mínima com $k = 2$ a **168 s** no extremo de destruição máxima com
$k = 8$, um **fator de 13**. Configurações caras não são penalizadas por isso na comparação.

O item também pedia decidir o destino da unidade ideal, o número de avaliações da função
objetivo. **Decidido: fica declarado como trabalho futuro no próprio artigo**, porque exigiria
instrumentar o avaliador, e o profiling de 05/09 mostrou que são 642 avaliações completas da
função objetivo por iteração, então o contador teria custo próprio no caminho quente.

### Travessões: item encerrado, e a ferramenta do projeto se autodestruía (2026-09-06)

**Encerrado o item de varredura de travessões.** De **872 linhas** com travessão (`U+2014`) ou
meia-risca (`U+2013`) para **18**, e as 18 que restam são deliberadas:

| Onde | Linhas | Por quê |
|---|---|---|
| `scripts/manutencao/limpar_travessoes.py` | 13 | é a ferramenta: documenta as regras e declara os dois caracteres como constantes |
| `CHANGELOG.md` | 2 | registro que **cita** os caracteres ao relatar a contagem; reescrever apagaria o registro |
| `alns_destroy_ops.py` e `legacy/gerar_pdf_alns.py` | 2 | "Constraint Programming" mais travessão mais "CP98": nome publicado da conferência, já previsto nas exceções da ferramenta |
| `data/oferta_di_20262.json` | 1 | campo `fonte`, procedência do documento que originou a oferta |

**O achado que travava o item: a ferramenta já existia, e se incluía na própria varredura.**
`scripts/manutencao/limpar_travessoes.py`, de 26/08, tem 11 regras ordenadas, relatório por
regra, modo seco, balde manual para o que precisa de decisão humana, detecção de pontuação
suspeita introduzida e a flag `--somente` para restringir caminhos. É boa. O defeito era outro:
sendo um arquivo versionado com extensão `.py`, ela varria a si mesma, e o modo seco mostrava a
linha que define os dois caracteres sendo reescrita, junto com a tabela de regras da docstring.
Rodar `--aplicar` no repositório inteiro teria quebrado a própria ferramenta.

Corrigido com um conjunto `AUTOEXCLUIDOS`, hoje com duas entradas: a ferramenta e o JSON de
dados. O segundo entrou por princípio, não por acidente: `data/` é área de dados, o campo
`fonte` registra a procedência do documento que originou a oferta, e reescrever procedência é
alterar rastreabilidade, não estilo. É o mesmo critério que trata as instâncias como somente
leitura.

**Segundo achado, e este é sobre método: eu havia reinventado a ferramenta.** Em 05/09 a
varredura de `tests`, `tuning` e `Artigo_Dissertacao` foi feita com uma heurística escrita na
hora, sem procurar antes o que o projeto já tinha. A heurística acertava a maior parte, mas
divergia da política em pelo menos um ponto: preservava a meia-risca em faixa (intervalo de
páginas de referência bibliográfica), enquanto a regra **R1** da ferramenta converte faixa para
hífen ASCII. Os três diretórios foram **reprocessados com a ferramenta oficial**, e o que vale
agora é a política do projeto, não a preferência de quem passou por lá.

**Terceiro: o registro escrito ontem sobre travessões continha exemplos com os caracteres
literais**, e a varredura os mutilaria, transformando o exemplo do intervalo de páginas e o do
`# noqa` em texto sem sentido. Os dois foram reescritos para nomear os caracteres em vez de
exibi-los. Documento que fala sobre um caractere não deve conter o caractere.

**Aplicação, por diretório e com diff revisado**, como o item pedia: `scripts` (5 arquivos),
`docs` (14), `timetable` (32) e o restante do repositório (23), incluindo `legacy`, `config`,
`pyproject.toml`, `.gitignore`, `.gitattributes` e os arquivos de configuração do LaTeX. Ao
fim, o modo seco reporta zero arquivos a alterar.

**Verificado, porque a varredura tocou 54 arquivos `.py` e dois formatos estruturados:**

- `py_compile` nos 54 arquivos `.py` alterados: sem erro;
- `pyproject.toml` e `config/experimento.toml` carregam; `data/oferta_di_20262.json` continua
  JSON válido;
- suíte completa com `PYTHONHASHSEED=0`: 33 passam, 1 `xfail`, idêntico a antes;
- `smoke_test.py` do irace pelo caminho de produção: 2 de 2 avaliações;
- `bash -n` no `target-runner` e no `run_irace.sh`;
- `scripts/verificar_consistencia_docs.py`: 31 declarações conferidas.

**O que fica para quem retomar.** A ferramenta usa vírgula onde dois-pontos leria melhor, em
rótulo curto seguido de descrição (`ABA 3` mais travessão mais `Algoritmos` virou `ABA 3,
Algoritmos`). Não é erro e não foi alterado: mexer na regra **R3b** para tratar rótulo curto é
melhoria da política, e política é decisão do projeto, não de uma passada de limpeza.

### Tempos do construtivo medidos, e a Tabela 3 se reproduziu casa por casa (2026-09-06)

**O item pedia o tempo médio sobre dez sementes e não foi preciso escrever nada para obter.**
A CLI já isola a medição: `--alns-variante nenhum` desliga o ALNS, `--construtivos` restringe a
um, e o JSON de run quebra o tempo por etapa. Na `ALG_20232` com a semente 42: parse 0,0068 s,
expansão 0,0004 s, domínios 0,0092 s, **construtivo 3,1014 s**, exportação 0,4126 s. O campo
`comparacao_metodos[0].tempo_total_s` é o construtivo puro, sem parse nem exportação, que é
exatamente o que a tabela do artigo promete.

**Reprodutibilidade: as quatro instâncias conferem com a Tabela 3 publicada.** Dez sementes por
instância, quarenta execuções, e média, desvio, melhor e pior de função objetivo batem casa por
casa com o que está no artigo, inclusive o $n = 9$ da `ALG_20241`. Vale como registro: o
construtivo é determinístico dada a semente, ao contrário do ALNS, cuja trajetória depende da
ordem de iteração de `set`/`dict`.

**A semente que falha na `ALG_20241` é a 51**, com uma aula não alocada mesmo após o reparo por
explosão. O artigo dizia "em uma das dez sementes" sem identificar; agora identifica.

**Tempo do construtivo, em segundos:**

| Instância | média | desvio | mín | máx | CV |
|---|---|---|---|---|---|
| `ALG_20232` | 3.055 | 0.535 | 2.213 | 3.963 | 17.5\% |
| `VIX_20232` | 2.578 | 0.421 | 2.143 | 3.392 | 16.3\% |
| `ALG_20241` | 2.764 | 1.115 | 1.726 | 4.990 | 40.3\% |
| `VIX_20241` | 2.879 | 0.806 | 2.214 | 4.834 | 28.0\% |

**O artigo subdeclarava o teto, e por um fator de 1,56.** A nota de rodapé dizia que o tempo
"ficou abaixo de 3,2 s por instância". O máximo real é **4,99 s**, na `ALG_20241`. O 3,19 s
publicado vinha de uma execução única com a semente 42, que por acaso foi uma das mais rápidas
daquela instância (2,229 s). Não era erro de conta, era amostra de tamanho um apresentada como
teto.

**O que mudou no artigo:** a `tab:construtivo` ganhou a coluna $\bar{t}$ (s) com média mais
desvio por instância, a nota passa a declarar o protocolo (dez sementes, incluindo a
incompleta, cujo custo de reparo é parte do custo do método) e o máximo observado, e o
parágrafo identifica a semente 51.

**Ponto de método que fica registrado:** o desvio do tempo é alto, com CV de 16% a 40%, e a
`ALG_20241` tem o maior justamente por causa da tentativa de reparo por explosão. Medir tempo
com uma execução, como estava, não sustenta afirmação de teto. É o mesmo erro que a varredura
de custo por avaliação do irace já havia corrigido em 03/09, quando a comparação inválida entre
`--check` e execução direta foi substituída pela medição sobre a campanha real.

**Dados brutos** em `outputs/results/tempo_construtivo_fo_gulosa_cpp_20260906.csv`, quarenta
linhas com instância, semente, tempo, função objetivo e número de aulas não alocadas. É o
primeiro arquivo em `outputs/results/`, o caminho que o `.gitignore` reserva para resultado
destinado à dissertação, com `git add -f`.

### Restart ao best global fica fora da versão-base, e travessões em `tests` e `tuning` (2026-09-05)

**1. Restart decidido, não implementado.** O item estava aberto desde julho sem decisão. Ele
fica **fora da versão-base**, pelo mesmo critério que já excluiu o reheat, o limite de
destruição decrescente e a penalidade adaptativa: **não consta dos pseudocódigos A1 e A2**
aprovados com a orientação. A diferença é que os outros três existem no código e estão
desligados por flag, enquanto o restart nunca foi implementado, então não há o que desligar.

O argumento técnico que o item já trazia fica registrado para a etapa de melhorias, porque ele
não é trivial: um restart interage com a **decisão D9**. Reiniciar a solução sem reiniciar a
temperatura é uma coisa; reiniciar as duas muda o significado de $\beta = \rho^{1/I}$, porque
$I$ deixa de ser um horizonte único e o declínio passa a terminar antes do fim do orçamento em
cada ciclo. Quem retomar precisa declarar qual das duas escolheu.

Com isso o projeto fica coerente: quatro features adaptativas declaradas fora da versão-base,
nenhuma pendurada sem decisão.

**2. Travessões: `tests` e `tuning` limpos**, somados ao `Artigo_Dissertacao` de mais cedo. São
três dos seis diretórios; restam `docs` (420 linhas), `timetable` (277) e `scripts` (102).

O método, que fica registrado para repetir: script com **regra**, não substituição cega.
Dois-pontos quando o trecho antes do travessão é rótulo (code span, negrito, título, célula de
tabela), vírgula nos demais, e **meia-risca entre dígitos preservada**, porque intervalo de
páginas em referência bibliográfica (meia-risca, `U+2013`, entre dois números) é faixa,
não pausa. Das 73 linhas, a regra acertou 68 e cinco
foram corrigidas à mão.

**Uma delas era armadilha real:** um `# noqa: BLE001` seguido de travessão e da explicação
viraria `# noqa: BLE001, falha deve ser visivel`, e o ruff lê a vírgula depois de `noqa:` como
separador de códigos, o que teria transformado um comentário em diretiva quebrada. Ficou entre
parênteses. É o argumento concreto contra rodar a varredura em massa nos três diretórios que
faltam sem revisar o diff.

**Verificado:** suíte completa com `PYTHONHASHSEED=0` antes e depois, 33 passam e 1 `xfail`
nos dois casos; `bash -n` no `target-runner`; `smoke_test.py` do irace com os mesmos custos de
antes (9,0 e 11,0 na `toy_UFES`).

**3. Correção de rota.** O item de aleatorizar o `k` afirmava que o espaço de busca "hoje está
em 8". São **9** desde 04/09. É a mesma classe de divergência auditada no dia anterior, e
escapou porque o verificador não tinha âncora nessa frase. Corrigido, com o efeito no
orçamento explicitado (267 experimentos por parâmetro passariam a 240, ainda acima dos 200 da
regra de bolso), e a frase **ganhou âncora** em `scripts/verificar_consistencia_docs.py`.

### `deepcopy` medido e descartado: o gargalo é reavaliar a FO inteira (2026-09-05)

**A otimização mais citada nas notas antigas do projeto não tem efeito.** O item de otimizar o
`deepcopy` com backup preguiçoso vinha da lista de julho e nunca havia sido medido. Ele próprio
previa o critério de encerramento: *"se o `deepcopy` não aparecer no topo do perfil, o item se
fecha sem código"*. Medido com `tuning/irace/bin/profile_alns.py` na `VIX_20232`, 20 iterações,
semente 42 e `PYTHONHASHSEED=0`: **0,3% do tempo**, 0,098 s em 60.099 chamadas. Fecha.

**O que a medição apontou no lugar.** O reparo consome **98,1%** do tempo da iteração, número
consistente com os 98,5% do profiling de 01/09, e o custo está na **reavaliação completa da
grade**: 12.839 chamadas de `avaliar_soft` em 20 iterações, ou **642 avaliações completas da FO
por iteração**. Tempo próprio sobre 29,93 s totais:

| Função | `tottime` | % | Chamadas |
|---|---|---|---|
| `sobrecarga_professor` | 6,64 s | **22,2%** | 12.839 |
| `checar_hard` | 2,76 s | 9,2% | 9.172 |
| `compactacao_curriculo` | 2,58 s | 8,6% | 12.839 |
| `janelas_professor_v3` | 2,58 s | 8,6% | 12.839 |
| `estabilidade_horario` | 2,28 s | 7,6% | 12.839 |
| `estabilidade_sala` | 1,30 s | 4,4% | 12.839 |

As seis funções de avaliação somam **53%** do tempo total. O item foi substituído por
"avaliação incremental da FO em `_custo_insercao_alns`", **reclassificado de `[BAIXA]` para
`[ALTA]`**: a velocidade do solver é o teto de todo o resto, é ela que fixa o orçamento por
avaliação, que impede a seleção reativa de operar no regime sintonizado e que faz a campanha
custar 73 h.

**Ressalva do método, declarada:** 20 iterações numa instância medem a distribuição relativa do
tempo, que estabiliza rápido, e não o custo absoluto. Repetir na `ALG_20232` antes de otimizar,
porque ela tem só o turno noturno e o perfil pode diferir.

**Travessões: `Artigo_Dissertacao` limpo, e o levantamento do resto.** São 872 linhas com `—`
ou `–` no repositório, em `docs` (420), `timetable` (277), `scripts` (102), `tuning` (49),
`tests` (24) e `Artigo_Dissertacao` (10). As 10 do artigo foram corrigidas, e o achado é que
estavam **todas** em comentário LaTeX e no `README.md` dos pseudocódigos: nenhuma no texto
compilado. O material que sai do projeto já estava correto. O restante fica para varredura por
diretório, com diff revisado, porque cada ocorrência pede uma escolha diferente e substituição
cega quebra travessão dentro de string e em citação de fonte externa.

### Higiene: artefatos gerados saem do índice, e `self.nomes` vira `self.operadores` (2026-09-05)

**1. Treze arquivos gerados estavam versionados sem que ninguém os tivesse editado.** Doze CSV
de eficiência por operador (`outputs/analises/{destrutivos,reparos}/`, seis instâncias × dois
tipos) e o `outputs/config_snapshot_ultimo.json` estavam no índice do git apesar das regras do
`.gitignore`, porque **ignore não desrastreia arquivo que já está no índice**. O efeito prático
era ruído permanente: apareciam como "modificados" em todo `git status` depois de qualquer
execução do pipeline, e entravam em commits por arrasto. Aconteceu neste mesmo dia, no commit
da triagem de sensibilidade.

Retirados do índice com `git rm --cached`; **os arquivos seguem no disco**. O `.gitignore`
ganhou `outputs/analises/` e `outputs/config_snapshot_ultimo.json`, com o motivo registrado no
próprio arquivo. Os dois `.gitkeep` que dão o esqueleto de `outputs/tuning/irace/` continuam
rastreados.

**O que NÃO muda:** os caminhos seguem sendo a fonte canônica de consulta local, como declaram
`docs/alns.md` e `docs/roteiro_dissertacao.md`. O que deixou de existir é a versão congelada de
cada arquivo no git, que ninguém consultava e que mudava a cada rodada. Resultado que vá para a
dissertação entra por `outputs/results/` com `git add -f`, princípio já declarado no topo do
`.gitignore`.

**2. `self.nomes` renomeado para `self.operadores`** em
`timetable/solver/selecao/selecao_reativa.py`, alinhando o código ao $\mathcal{O}$ do texto e
dos pseudocódigos. O item original suspeitava de colisão com o nome do conjunto de aulas
removidas; a conferência mostrou que a colisão não existe, e sobrou só o alinhamento de
notação. Dezessete ocorrências do atributo, mais a assinatura, a guarda de lista vazia e a
construção.

**Verificado, e o ponto aqui é que renomeação em solver estocástico exige prova, não
confiança:**

- suíte completa com `PYTHONHASHSEED=0` antes e depois, resultado idêntico: 33 passam, 1
  `xfail`. Inclui os dois testes de regressão **bit-a-bit**, que comparam FO e número de
  iterações contra oráculo fixo, então a trajetória da busca não mudou;
- `smoke_test.py` do irace pelo caminho de produção, com os mesmos custos das duas
  configurações de antes da mudança (9,0 e 11,0 na `toy_UFES`);
- nenhuma referência a `.nomes` fora do arquivo, em `timetable`, `scripts`, `tuning`, `tests`,
  `legacy` e `notebooks`; a instanciação em `alns.py` é posicional, então a troca do nome do
  parâmetro não alcança o chamador.

### Auditoria de consistência: 25 divergências entre documentação e código (2026-09-05)

**O que motivou.** Um pedido simples, atualizar a planilha de parâmetros, revelou que a ficha
de 01/09 descrevia um espaço de busca que já não existia: `taxa_resfriamento` e
`temperatura_minima` como sintonizados (saíram na D9, em 02/09) e `selecao_reativa_delta` como
fixado (entrou no espaço em 04/09). A auditoria que veio a seguir encontrou **25 divergências
em 8 arquivos**, e três delas eram contradição dentro do **mesmo** documento: "9 parâmetros"
num parágrafo e "as 8 declarações" no seguinte.

**A causa é estrutural, não descuido.** O espaço de busca mudou duas vezes em três dias e a
contagem estava repetida em oito lugares. Quem edita o `parameters.txt` não tem como lembrar
dos outros sete.

**As cinco classes de divergência, todas conferidas contra o código:**

1. **Contagem do espaço de busca**, 8 onde são 9, em `PENDENCIAS.md`, `decisoes.md`,
   `roteiro_dissertacao.md`, `tuning/irace/README.md` (três lugares) e `scenario.txt`. Com 9
   parâmetros, `maxExperiments = 2400` dá **267 experimentos por parâmetro**, não 300, e segue
   acima dos 200 da regra de bolso.
2. **Contagem do `PARAMETROS_ALNS`**, 47 onde são **48**. `repair_ops_ativos` entrou no
   dicionário em 04/09 e o `espaco_de_busca.md` ainda o listava como existente só na assinatura
   do `alns_search`. Corrigido: fixos e ativos passam de 7 para 8, e os só-da-assinatura de 4
   para 3 (`destroy_kappa`, `destroy_beta`, `operator_metrics`).
3. **`PYTHONHASHSEED` descrito como "não é fixado nem registrado"**, quando está fixado nos
   dois wrappers e nos dois launchers desde 04/09, gravado no `manifesto.txt` e no JSON de run
   (`runner.py:1032`).
4. **Bloco 3 do `PENDENCIAS.md`** ainda pedia fixar a variável e prometia "ganho medido de 1,6x
   a 2x no SNR", previsão refutada pela medição do mesmo 04/09 e já retratada na seção 1 do
   próprio arquivo.
5. **D14 em `decisoes.md`** ainda prescrevia "fixar a variável, refazer a medição, e só então
   decidir". As duas etapas foram cumpridas e **não destravaram nada**: a segunda varredura,
   com 180 avaliações já sob `PYTHONHASHSEED=0`, manteve todos os intervalos de bootstrap
   sobrepostos. O bloqueio migrou de instrumento para desenho, e hoje é o número de
   configurações do `medir_snr.py`, cujo $\sigma_{config}$ tem 2 graus de liberdade.

**Critério aplicado, e vale registrar porque metade do problema era confundi-los.** Afirmação
no presente que contradiz o código foi corrigida; registro histórico datado foi preservado.
"44,5% do domínio de beta não completava o declínio em I = 100" é medição de 02/09, continua
correta depois de o orçamento virar 200, e não foi tocada. Nos arquivos do irace, que são
feitos de blocos datados, entrou um bloco novo de 05/09 em vez de reescrever o da D9: corrigir
o bloco antigo falsificaria o registro da decisão.

**A trava, que é o que impede a repetição.** Repetir a contagem em oito lugares é decisão já
tomada, e transformar os documentos em ponteiros para uma fonte única pioraria a leitura. A
alternativa adotada foi manter a repetição e automatizar a conferência:

- `scripts/verificar_consistencia_docs.py` extrai a verdade do código (`parameters.txt`,
  `default.txt`, `scenario.txt`, `PARAMETROS_ALNS`, assinatura de `alns_search`) e confere
  **30 declarações** nos `.md` e nos comentários dos `.txt`, por âncora textual. Falha
  apontando arquivo, linha, o que o código diz e o que o texto diz. Âncora ausente também é
  falha: parágrafo reescrito precisa de reconferência, não de silêncio.
- `tests/test_consistencia_docs.py` roda isso na suíte. Falha ali não é bug de código, é
  documento desatualizado.
- `scripts/gerar_planilha_parametros.py` gera a ficha `.xlsx` a partir das mesmas fontes, e
  aborta se a classificação não cobrir todas as chaves do `PARAMETROS_ALNS`. Foi essa trava que
  detectou a divergência 2 acima.

**A planilha deixou de ser fonte de verdade e virou saída.** O `.gitignore` continua ignorando
`*.xlsx`; o que passa a ser versionado é o **gerador**. Era esse o defeito de fundo apontado no
`PENDENCIAS.md`: três descrições do espaço de busca fora do controle de versão, invisíveis em
diff e em revisão.

**Artefatos vencidos, resolvidos.** Apagados: `tuning/irace/PARAMETROS_IRACE.xlsx` (12/08, 13
parâmetros; a aba ALNS-SBPO era redundante com `scenarios/_futuro/alns_sbpo/parameters.txt`,
que é versionado) e os três PDFs de fluxograma de parâmetros de 25/08. Movidos para
`docs/historico/`: a ficha de 01/09 e cinco figuras de `docs/figuras_irace/` que listam valores
vencidos (`anatomia_campanha`, `fig1`, `fig2`, `fig3`, `matriz_do_racing`). **Não foram
apagadas de propósito:** não existe gerador delas no repositório, então a premissa de "regerar
no momento do uso" não se sustenta. As três que ilustram o **mecanismo** do irace não vencem e
passaram a ser versionadas com `git add -f`: `fig4_racing_eliminacao`, `fig5_treino_teste` e
`custo_de_uma_configuracao_irace`.

**Erro cometido e corrigido no mesmo dia, que vale como nota de método.** A primeira ficha saiu
carimbada como `20260906` porque foi gerada numa máquina em UTC às 01h, quando em Brasília eram
22h de 05/09. Vinte carimbos de data tiveram de ser corrigidos, e por alguns minutos existiram
duas fichas em `docs/`, que é exatamente o defeito que o verificador existe para impedir e que
ele **não** acusou: escolhia a ficha por ordem alfabética do nome. Passou a escolher por data
de modificação e a falhar quando há mais de uma ficha na pasta. O gerador ganhou aviso de que a
data vem do relógio de quem o executa.

**O que a trava não cobre.** Ela confere números, não prosa. As divergências 4 e 5 acima eram
texto, e nenhum verificador as pegaria. Para essas, o que existe é revisão.

**Fica em aberto, e é conteúdo, não número:** a leitura conjunta de "64% da variância residual
é artefato de `PYTHONHASHSEED`" com "fixar o hash não reduz $\sigma_{res}$" não está escrita em
lugar nenhum. As duas são compatíveis, uma é sobre a origem da variação e a outra sobre o
efeito de congelá-la, mas quem lê em sequência conclui que uma delas está errada. Também segue
aberto o domínio de `repair_noise_prioridade`, que começa em 1 enquanto `alns.py:858` trata 0
como ausência de ruído: a campanha nunca avalia a ordem determinista SD ou LD pura.

### Dois consertos antes da campanha: `parallel` e `PYTHONHASHSEED` (2026-09-04)

**1. `parallel` deixa de ser sobreposto sempre.** Os dois launchers passavam `--parallel` em
toda chamada, com default 4, e no irace a linha de comando vence o arquivo de cenário: o comando
documentado da campanha rodava com **4 processos** com o `scenario.txt` declarando **6**, e o
manifesto registrava 4. As ~73 h de parede foram calculadas sobre um log com `parallel = 6`.

Corrigido pelo mesmo princípio já adotado para o `maxExperiments`: **o arquivo de cenário é a
fonte de verdade, e a linha de comando só sobrepõe quando alguém pede**. No `run_irace.ps1` o
default de `-Parallel` passou de 4 para **0**, que significa "não informado", e o
`--parallel` só entra no comando quando o valor for maior que zero. No `run_irace.sh`,
`PARALLEL="${3:-4}"` virou `PARALLEL="${3:-}"`, com o argumento montado em um array e expandido
na forma `${EXTRA[@]+"${EXTRA[@]}"}`, segura sob `set -u` com array vazio. O manifesto passou a
registrar `parallel = do scenario.txt` ou `= N (sobreposto na linha de comando)`, conforme o
caso, em vez de um número que podia não corresponder ao que rodou.

**2. `PYTHONHASHSEED=0` fixado nos wrappers e registrado no manifesto.** A variável é definida
em `target-runner` e `target-runner.bat`, que é onde precisa estar, porque tem de valer **antes**
de o interpretador arrancar; e também nos dois launchers, para que o manifesto grave o valor
efetivo. Em todos os quatro a forma é "só define se ainda não estiver definida", de modo que
uma escolha explícita do usuário não é sobrescrita.

O cabeçalho gravado nos wrappers deixa registradas as duas metades da história: a medição que
justifica fixar (FO best **13,0** com `PYTHONHASHSEED=0` nas duas repetições, **16,0** com 1 e
**14,0** com 2, na mesma célula, com FO inicial idêntica nos quatro casos) e a previsão que foi
**refutada** (fixar não reduz o $\sigma_{residuo}$: variou +38%, +8%, -20%, +26%, -20% e -10%
nas seis células). A razão de fixar é reprodutibilidade, e só.

**Verificado:** sintaxe dos dois scripts bash conferida com `bash -n`; o wrapper bash executado
de ponta a ponta na `toy_UFES`, devolvendo a linha `<custo> <tempo>` esperada e o mesmo custo em
duas execuções seguidas com a variável desativada no ambiente do chamador, o que confirma que é
o wrapper que a está fixando. O `.bat` continua com CRLF. O `run_irace.ps1` não pôde ser
executado aqui, porque R e PowerShell só existem do lado do autor.

---

### `selecao_reativa_delta` entra no espaço de busca: 9 parâmetros (2026-09-04)

**Decisão.** O expoente $\delta$ de $q_i = (1/M_i)^{\delta}$, que governa o quanto a seleção
reativa concentra nos bons operadores, passa a ser sintonizado. Domínio **log-uniforme em
(0,5; 12,0)**, default 2,0. O período $B$ **continua fixado** em 100 pelos wrappers.

**Por que o $\delta$ e não o $B$.** Dado o portfólio $P$ e o orçamento $I$, o $B$ útil está
preso pela aritmética ($B = m \cdot P$ com $m \ge 5$ amostras por operador e $S = I/B \ge 5$
recálculos): sintonizá-lo é gastar orçamento de campanha para redescobrir uma conta. O
$\delta$ não tem conta que o determine.

**Por que o domínio vai até 12.** Medido em 04/09 na `toy_UFES`, com os $M_i$ reais da rodada
(amplitude relativa de 33% entre os 16 destrutivos), a razão entre a probabilidade do melhor e
a do pior operador é 1,18 com $\delta = 0{,}5$; **1,91 com o default de 2,0**; 5,06 com 5,0; e
25,62 com 10,0. Com o default, o melhor operador tem menos que o dobro da chance do pior, o que
é adaptação tímida. O regime de concentração forte nunca foi testado. A escala é log porque o
efeito é multiplicativo.

**O que mudou nos arquivos.** Declaração nova no `parameters.txt`; coluna acrescentada ao
`default.txt`, que é posicional; e a **fixação removida dos dois wrappers**, `target-runner` e
`target-runner.bat`, sem a qual o irace sortearia valores que o wrapper sobreporia em silêncio,
exatamente o defeito do piloto de 25/08. O `.bat` continua com CRLF.

**Verificado:** `target_runner.py` aceita o switch e o valor chega ao solver, comprovado por
duas execuções na `toy_UFES` com 400 iterações, mesma semente, `PYTHONHASHSEED=0`, variando só
o $\delta$: a FO best é a mesma (5,0, que é o ótimo da instância), e o tempo difere (7,95 s
contra 9,66 s), ou seja a trajetória mudou. Suíte verde, 31 passed e 1 xfailed.

**Orçamento:** com 9 parâmetros a regra de bolso de 200 por parâmetro pede 1800 avaliações, e
`maxExperiments = 2400` cobre.

**Ressalva registrada no próprio `parameters.txt`:** com $P = 16$ e $B = 100$ em 200 iterações
há 2 recálculos, e o primeiro cai na iteração 100, então o $\delta$ governa apenas a **segunda
metade** da busca. O parâmetro tem efeito, mas menor do que teria com o portfólio enxuto.

---

### Triagem de sensibilidade rodada: não sustenta corte nenhum, e diz por quê (2026-09-04)

**Execução.** 168 rodadas, 28 configurações (base mais 27 remoções individuais), 3 sementes
(42, 7, 123), 2 instâncias de treino, 200 iterações por rodada, `PYTHONHASHSEED=0`, 157 min de
parede e 15,5 h de CPU. Todas as 168 rodadas viáveis, todas com exatamente 200 iterações.
Concorrência efetiva de 5,9x com 6 processos, coerente com os 5,77x medidos. Saída em
`outputs/analises/sensibilidade/20260904_165345_triagem/`.

**Resultado: a triagem não identifica operador nenhum.** Dos 27 operadores, **26 têm intervalo
de confiança de 95% cobrindo zero** na `ALG_20232`. O único que não cobre é o
`curriculum_destroy` (delta médio -11,7, IC95 [-20,3; -3,0]), e com 27 testes simultâneos
esperar-se-ia por acaso 1,35 "significativo" a 95%: não é achado, é o que a chance produz.

**Três defeitos do desenho, todos mensuráveis no dado:**

1. **A `VIX_20232` não contribuiu com informação nenhuma.** A base deu FO 11,0 nas três
   sementes, e **26 dos 27 operadores produziram delta exatamente 0,00**. A instância satura em
   11 com 200 iterações, o que já havia sido medido em 03/09; agora está confirmado com o
   portfólio inteiro. Metade do experimento, 84 rodadas e cerca de 7,7 h de CPU, mediu zero.
2. **O ruído é do tamanho do sinal.** Na `ALG_20232`, o desvio dos deltas é **105,73** e o
   desvio da própria base entre as três sementes é **96,52**. Com n = 3, o erro padrão da média
   por operador vai de 4 a 110. Os deltas médios se espalham de -93 a +43, faixa mais estreita
   que o próprio erro padrão da maioria.
3. **Há um deslocamento sistemático negativo:** o delta médio na `ALG_20232` é **-43,27**, e
   **25 dos 27 operadores são negativos**, ou seja remover quase qualquer operador melhorou a
   solução. Não é plausível como 25 contribuições negativas independentes.

**O que o deslocamento sistemático significa, e este é o achado que se aproveita.** Ele é
consistente com o diagnóstico do mesmo dia sobre a seleção reativa: com $P = 16$ operadores e
$B = 100$ em 200 iterações, o portfólio é grande demais para o orçamento, e **qualquer** redução
melhora, por três vias somadas: menos diluição da seleção, aquecimento mais curto (uma iteração
a menos por operador removido) e mais amostras por operador em cada bloco. A triagem, do jeito
que foi desenhada, mede a soma disso com a contribuição do operador, e as duas não se separam.
É evidência a favor de cortar o portfólio, mas **não diz quais** cortar.

**Correção de desenho recomendada: comparar GRUPOS, não operadores um a um.** Em vez de 27
remoções com efeito minúsculo cada e 27 testes simultâneos, comparar poucas carteiras
(portfólio completo, só genéricos, só dirigidos, sem os reparos dirigidos) com muitas sementes.
Os efeitos ficam maiores, os testes caem de 27 para 3, e a pergunta respondida passa a ser
exatamente a da dissertação, que é se o portfólio dirigido se paga. Custo estimado sobre os
332 s por rodada medidos: 4 carteiras x 20 sementes x 1 instância = 80 rodadas, **1,2 h de
parede**, contra as 2,6 h que a triagem um-a-um consumiu para não concluir nada.

**Um número que a rodada entregou de graça, e é o primeiro do gênero no projeto.** Na
`ALG_20232`, semente 42, o ALNS com 200 iterações levou a FO de **1635**, que era a solução do
construtivo medida em 03/09, para **1310**: ganho de **19,9%**. É a primeira medição de ganho do
ALNS sobre a solução inicial, ainda que em instância de treino e em uma semente.

---

### Artigo do SBPO reestruturado: o objeto passa a ser o ALNS (2026-09-04)

**Motivo.** O artigo tinha as quatro variantes construtivas como objeto e o ALNS apenas como
"Perspectiva" na última seção, ou seja, não apresentava a contribuição central da dissertação.
A estrutura de seções passou a espelhar Ribeiro, Kampke e Mauri (SBPO 2025), artigo indicado
pela orientação: Introdução, Revisão de Literatura, Modelagem do Problema, Método Proposto,
Resultados Obtidos, Conclusão.

**O que mudou.** Título e resumo reescritos para o ALNS com seleção reativa. Os quatro
construtivos encolheram para **um**, o C3, que é o que alimenta o ALNS, dentro da subseção
"Construção da solução inicial"; C1, C2 e C4 saíram, e com eles a tabela comparativa entre
construtivos, que virou uma tabela de qualidade da solução inicial. Das três formulações de
janelas ficou só a V3, adotada, dentro da modelagem. A Busca Tabu saiu inteira: não é a
versão-base. Entraram como seções novas a revisão de literatura, as duas tabelas de operadores
(16 de destruição e 11 de reparo, com a divisão entre genéricos e dirigidos), a seleção reativa
com as equações, o critério de aceitação com a razão de declínio (D9), e o esqueleto de
resultados no formato do artigo de referência: calibração por irace com tipo, intervalo e
melhor valor, resultados com $f_{best}$, $f_{avg}$, desvio, coeficiente de variação e tempo, e
comparação contra a solução construtiva e a manual.

**Lacunas marcadas, não escondidas.** Todo número que ainda não existe está em
`\pendente{...}`, comando que imprime em vermelho e negrito. São **46 chamadas**. O rodapé do
arquivo traz a lista consolidada, e uma linha comentada no preâmbulo desliga o destaque para o
PDF final. Nenhum número foi inventado: os únicos valores no texto são os do construtivo sobre
10 sementes, que já estavam medidos, e a caracterização das instâncias.

**Bibliografia.** Acrescentadas `kiefer:17` e `kirkpatrick:83`. A primeira foi transcrita da
lista de referências do `docs/roteiro_dissertacao.md`, **não** da publicação, e está marcada
para conferência contra a fonte primária antes da submissão; a segunda veio da lista de
referências do artigo do SBPO 2025.

**Não foi possível compilar aqui.** O LaTeX do ambiente Linux não tem `algorithm.sty` nem o
babel português, e o proxy não permitiu instalar. As verificações feitas foram estáticas:
ambientes balanceados, chaves balanceadas, colunas por linha de tabela conferidas contra o
`\begin{tabular}`, todas as referências cruzadas com `\label` correspondente, e todas as
chaves citadas presentes no `.bib`. **A compilação tem de ser feita na máquina do autor**, e o
número de páginas conferido contra o limite da chamada.

**Versão anterior preservada** no commit `5eaae42`.

---

### Regra de dono para os orçamentos, e o `experimento.toml` corrigido (2026-09-04)

**O problema.** Três lugares podiam definir o orçamento do ALNS e os três discordavam, sem que
nenhum deles dissesse qual era o operativo:

| Onde | `iters` | `tempo_max_s` | Papel |
|---|---|---|---|
| `config.py`, `PARAMETROS_ALNS` | 1500 | **300** | default de último recurso |
| `config/experimento.toml` | **100** | 600 | pipeline de produção, o CLI |
| Wrappers do irace | 200 | 2400 | campanha de sintonia |
| Protocolo da avaliação final (D1) | não existia em arquivo | 1200 (20 min) | |

**Decisão: uma regra, não um número.** Cada orçamento tem exatamente um dono, e os outros
arquivos não podem contradizê-lo. Igualar os três seria errado: sintonizar em orçamento curto e
avaliar em orçamento longo é a decisão D1, e a validação de transferência existe para testá-la.

**1. `config.py`: teto de 300 para 3600 s, por coerência interna.** O default declarava
`iters = 1500` com teto de 300 s, e as 1500 nunca aconteciam: medido em 04/09, a configuração
default gasta 1,62 s por iteração na `ALG_20232` e 1,39 s na `VIX_20232`, então 300 s paravam a
busca em torno da iteração **185**. O número declarado era fantasma. Novo teto:
1500 x 2,15 s (média medida sobre as 3 configurações e 2 instâncias) = 3225 s, arredondado para
3600. Contrapartida registrada no arquivo: uma configuração patológica chamada **sem** orçamento
explícito agora pode rodar até 1 h antes de ser cortada. Este valor nunca é o operativo.

**2. `config/experimento.toml`: passa a carregar o orçamento da avaliação final.** Estava com
`iters = 100`, que era o orçamento da **sintonia** em 01/09, e o comentário mandava acompanhar o
`scenario.txt`. Errado para o papel deste arquivo: toda execução do `python -m timetable.cli`
rodava o ALNS por cerca de 3,6 min em vez dos 20 min da D1. Agora:

    iters                  = 740
    max_iters_sem_melhoria = 741   # desativa a parada por estagnacao
    tempo_max_s            = 1500  # teto de 25 min, nao o orcamento

**De onde sai o 740, e por que é provisório.** Os 20 min da D1 dão 1200/1,62 = **740 iterações
na `ALG_20232`** e 863 na `VIX_20232`; fica o menor, para que nenhuma instância estoure. **Tem
de ser recalibrado depois da campanha**, porque a avaliação final roda a configuração
**sintonizada**, cujo custo por iteração ainda não existe, e entre os cantos do espaço o custo
varia por um fator de 13 (medido em 02/09). O teto de 1500 s está 25% acima do alvo justamente
para esse caso aparecer no log em vez de rodar em silêncio. Quem precisa **reproduzir** o regime
da sintonia usa o TOML gerado pelo `aplicar_config.py`, que já escreve o `iters` do manifesto da
campanha.

A unidade é iterações por causa da D9: `taxa_resfriamento` e `temperatura_minima` são derivadas
por $\beta = \rho^{1/I}$, e com orçamento em tempo o $I$ é só um limite nominal que a rodada
pode não cumprir, o que trunca o declínio do SA e faz o cronograma medido deixar de ser o
cronograma sintonizado.

**3. Wrappers: sem mudança.** Continuam donos do orçamento da sintonia.

**4. Registro do orçamento efetivo no JSON de run.** `runner.py` passou a gravar um bloco
`orcamento_alns` com `iters`, `tempo_max_s`, `max_iters_sem_melhoria`, a unidade e o
**`PYTHONHASHSEED`**. Sem isso, meses depois não se sabe sob qual dos três orçamentos um
resultado foi obtido, e a regra do projeto é que todo resultado vem com semente, versão do
código, parâmetros e ambiente. O `PYTHONHASHSEED` entra junto porque, medido em 04/09, a
trajetória do ALNS depende da ordem de iteração de `set`/`dict`: **sem a variável fixada, a
semente não identifica a execução**. O harness de sensibilidade já grava desde 04/09; falta
gravar no `manifesto.txt` dos wrappers.

**Validado de ponta a ponta:** `PYTHONHASHSEED=0 python -m timetable.cli
data/instances/toy_UFES.ctt --seed 42` executou **exatamente 740 iterações** (não foi cortado
pelo teto) e gravou o bloco novo com `pythonhashseed = "0"`. Suíte verde: 31 passed, 1 xfailed.

---

### Previsão refutada: `PYTHONHASHSEED=0` dá reprodutibilidade, não reduz ruído (2026-09-04)

**Eu errei, e o teste que propus foi o que mostrou.** Na entrada anterior previ que fixar
`PYTHONHASHSEED=0` faria o $\sigma_{residuo}$ da `ALG_20232` a 100 iterações cair de 92,92
para perto de 56, elevando o SNR de 0,49 para ~0,81, ganho de 1,6x a 2x a custo zero. A
medição (180 avaliações, horizontes 50, 100 e 200, 10 sementes,
`outputs/tuning/snr/snr_20260904_115807.jsonl`) **não confirma**:

| Instância | `iters` | $\sigma_{res}$ hash aleatório | $\sigma_{res}$ com HASHSEED=0 | Variação |
|---|---|---|---|---|
| `ALG_20232` | 50 | 89,66 | 123,32 | **+38%** |
| `ALG_20232` | 100 | 92,92 | 100,00 | **+8%** |
| `ALG_20232` | 200 | 94,27 | 75,51 | −20% |
| `VIX_20232` | 50 | 1,31 | 1,65 | +26% |
| `VIX_20232` | 100 | 1,58 | 1,26 | −20% |
| `VIX_20232` | 200 | 0,93 | 0,84 | −10% |

Nenhuma redução sistemática. O SNR da `ALG_20232` a 100 iterações **subiu** para 0,83, quase o
valor previsto, mas pelo motivo errado: não foi o resíduo que caiu, foi o
$\sigma_{config}$ que saltou de 45,46 para 82,99.

**Onde estava o erro de raciocínio.** Eu tratei o ruído de re-execução como uma componente
aditiva sobre a interação, $\sigma_{res}^2 = \sigma_{int}^2 + \sigma_{reexec}^2$, e concluí que
fixar a semente de hash removeria a segunda parcela. **Reprodutibilidade não é redução de
ruído.** Numa execução há uma única observação por célula, e o resíduo mede o quanto ela se
afasta do modelo aditivo. Fixar o hash faz esse afastamento ser sempre o mesmo; não faz ele ser
menor. Para reduzir o resíduo seria preciso **replicar dentro da célula** e usar a média de
várias trajetórias, não tornar uma trajetória repetível. O que reduz o erro padrão da média por
configuração continua sendo o número de blocos, que é o `mu`.

**O que segue valendo.** A não determinação é real e está provada (FO 13,0 com
`PYTHONHASHSEED=0` nas duas repetições, 16,0 com 1, 14,0 com 2), e fixar a variável continua
sendo **obrigatório por reprodutibilidade**: sem ela, semente, commit, parâmetros e ambiente
não bastam para regenerar um resultado, e a Tabela 3 do artigo não é reproduzível. O que cai é
a promessa de ganho estatístico de graça.

**O problema real do estimador, agora visível.** O $\sigma_{config}$ tem **2 graus de
liberdade**, porque são 3 configurações, e por isso ele salta entre execuções: 66,29 para 48,21
a 50 iterações, 45,46 para 82,99 a 100. Os intervalos de bootstrap do run novo continuam todos
sobrepostos (ALG: 0,39 [0,18; 0,99], 0,83 [0,62; 1,58], 0,46 [0,25; 0,99]; VIX: 1,16
[0,75; 2,31], 0,91 [0,62; 1,59], 0,89 [0,64; 1,69]). **Mais sementes não resolvem**: o gargalo
é o número de configurações. O item da amostra aleatória de configurações no `medir_snr.py`
sobe de `[MÉDIA]` para `[ALTA]`, porque sem ele a D14 não se decide com este instrumento.

---

### Seleção reativa: as quatro etapas para o mecanismo operar (2026-09-04)

Implementado o que não depende do resultado da triagem. O diagnóstico está em
`docs/espaco_de_busca.md`, seções 7 e 7b: com $P = \max(|D|,|R|)$ operadores, o mecanismo
exige $B = m \cdot P$ e $I \ge S \cdot B$, com $m \ge 5$ amostras por operador e $S \ge 5$
recálculos. Hoje $P = 16$, o que exigiria $I \ge 400$ e 146 h de campanha.

**Etapa 1, feita: orçamento da triagem em iterações.** `scripts/sensibilidade_operadores.py`
ganhou `--iters`, que passa `iters` e `max_iters_sem_melhoria = iters + 1`, mesmo tratamento do
`target_runner.py`; `--tempo-max-s` virou teto de segurança (default 2400 s). Sem `--iters`, o
script tenta `TT_IRACE_ITERS`, a mesma fonte de verdade dos wrappers, e se não houver cai no
modo legado por tempo **com aviso na tela**. O manifesto passou a registrar a unidade, o
`iters` e o `PYTHONHASHSEED`. Motivo: sob tempo, um operador caro entrega menos iterações e
aparece pior por custo, não por qualidade, e a campanha, contada em iterações, não penaliza
esse custo. Com o fator de 13 medido entre os cantos do espaço, a triagem podia cortar quem era
competitivo. Validado de ponta a ponta na `toy_UFES` com `--iters 3`.

**Etapa 2, encanamento feito, corte pendente.** `REPAIR_OPS_ATIVOS` passou a existir em
`timetable/solver/config.py` e a chave `repair_ops_ativos` entrou no `PARAMETROS_ALNS`, que
agora tem 48 chaves. O parâmetro já existia na assinatura do `alns_search` e era usado pelo
harness de sensibilidade, mas **não estava no dicionário**, então a campanha do irace nunca
conseguia reduzir o portfólio de reparos. As duas listas ficam `None` até a triagem dizer quem
sobrevive. Suíte verde: 31 passed, 1 xfailed com `PYTHONHASHSEED=0`, incluindo a regressão
bit-a-bit, o que confirma que a chave nova não mudou comportamento.

**Etapa 3, guarda feito, valores pendentes.** `target_runner.py` passou a verificar, quando a
seleção é reativa e o orçamento é em iterações, se $m = B/P \ge 5$ e $S = I/B \ge 5$. Violado,
escreve `avisos_selecao_reativa.log` no execDir, com os números, o warm-up de $P$ iterações e o
$B$ e $I$ que satisfariam as condições no portfólio atual. **Vai para arquivo, nunca para stdout
ou stderr**, pelo mesmo motivo do aviso de orçamento: o irace aborta a campanha se o
targetRunner imprimir mais de dois números. Testado: a linha de saída seguiu sendo
`6.000000 0.555` e o aviso apareceu no arquivo. Até 04/09 a campanha rodava com $B = 100$,
$I = 200$ e $P = 16$, ou seja 2 recálculos e metade da busca em regime uniforme, e **nada no
pipeline avisava**.

**Etapa 4, preparada e desarmada.** O `parameters.txt` recebeu o bloco de reativação de
`selecao_reativa_b` e `selecao_reativa_delta`, comentado, com os pré-requisitos, a tabela de
$P$ contra $B$, $I$ e parede, e os limites a preencher a partir do $P$ enxuto. O aviso central
está lá: as sobreposições dos **dois** wrappers vêm depois do `"$@"` e do `%*`, portanto vencem o que
o irace mandar, e o sintoma é silencioso, como no piloto de 25/08, em que as cinco elites
trouxeram `B` entre 45 e 381 sem um único recálculo ter acontecido.

**`.gitignore`:** `outputs/analises/sensibilidade/` entrou, é 100% gerado por execução.

---

### O ruído que o racing combate é artefato de implementação: `PYTHONHASHSEED` (2026-09-04)

**Retratação primeiro.** A entrada anterior, de 03/09, concluiu que "o SNR cai com o
horizonte". **Isso não sobrevive a n = 10.** A varredura da noite (300 avaliações, 5
horizontes, 10 sementes, 4,9 h de parede, zero erros,
`outputs/tuning/snr/snr_20260903_192602.jsonl`) dá, para a `ALG_20232`, SNR **0,49** em 100
iterações contra **1,01** medido no dia anterior com n = 5, e **0,67** em 400 contra 0,57.
As duas medições usam as mesmas sementes 42 a 46 no subconjunto comum. O estimador é que é
instável.

**Intervalos por bootstrap sobre as sementes (2000 reamostras), que faltavam:**

| Instância | 25 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|
| `ALG_20232` | 0,60 [0,34; 1,29] | 0,74 [0,31; 1,53] | 0,49 [0,14; 1,22] | 0,50 [0,21; 1,13] | 0,67 [0,54; 2,15] |
| `VIX_20232` | 0,94 [0,73; 1,65] | 1,15 [0,90; 2,27] | 0,87 [0,65; 1,73] | 0,87 [0,59; 1,51] | 0,52 [0,32; 1,24] |

**Todos os intervalos se sobrepõem.** Com 3 configurações e 10 sementes, o desenho **não
resolve** o efeito do horizonte, em nenhuma direção. O veredicto que o próprio script imprime
("CRESCE, fator 1,11" para a `ALG_20232`) compara **apenas o primeiro e o último** ponto e
descarta os três do meio: é ruído promovido a conclusão. O script precisa mudar essa saída.

**A causa raiz, medida e provada.** Rodando a MESMA célula (`frio_destroymin`, semente 42,
`VIX_20232`, 25 iterações) quatro vezes, variando só a variável de ambiente:

| `PYTHONHASHSEED` | FO inicial | FO best |
|---|---|---|
| 0 | 18,0 | **13,0** |
| 0 (repetição) | 18,0 | **13,0** |
| 1 | 18,0 | **16,0** |
| 2 | 18,0 | **14,0** |

A FO inicial é idêntica nos quatro casos, então **o construtivo é determinístico**; é o ALNS
que não é. A trajetória depende da ordem de iteração de `set`/`dict`, que o Python randomiza
por processo. A suíte de testes já sabia disso (a regressão do ALNS só é bit-a-bit sob
`PYTHONHASHSEED=0`), mas o custo nunca havia sido quantificado.

**Quanto do ruído é isso.** Das 60 células medidas duas vezes (03/09 às 14:12 e às 19:26, sem
mudança de código entre as duas), 41 de 60 deram resultado diferente. Decompondo
$\sigma_{residuo}^2 = \sigma_{interacao}^2 + \sigma_{reexec}^2$:

| Instância | `iters` | sigma_conf | sigma_res | sigma_reexec | sigma_interacao | SNR | SNR sem o artefato |
|---|---|---|---|---|---|---|---|
| `ALG_20232` | 100 | 45,46 | 92,92 | **74,09** | 56,08 | 0,49 | **0,81** |
| `ALG_20232` | 400 | 40,97 | 61,38 | **59,05** | 16,75 | 0,67 | 2,45 |
| `VIX_20232` | 100 | 1,37 | 1,58 | **1,36** | 0,79 | 0,87 | **1,72** |
| `VIX_20232` | 400 | 0,40 | 0,77 | **0,53** | 0,56 | 0,52 | 0,72 |

Na `ALG_20232` a 100 iterações, **64% da variância residual é artefato de hash**, não
interação entre configuração e semente. As linhas de 400 iterações são instáveis, porque são
diferença de quadrados próximos, e não devem ser citadas; as de 100 são as robustas.

**Consequência prática.** Fixar `PYTHONHASHSEED=0` deve elevar o SNR em torno de **1,6x a
2x**, a custo computacional **zero**. É a alavanca mais barata já identificada no projeto, e
vale mais do que qualquer ajuste de orçamento: nenhuma das mudanças de `mu`, `firstTest` ou
`maxExperiments` de 03/09 chega perto disso.

**E é também um defeito de reprodutibilidade que atinge material já escrito.** Nada no
pipeline de sintonia define ou registra `PYTHONHASHSEED`: nem o `target-runner`, nem os
launchers, nem o `manifesto.txt` (que grava commit, host, SO, versão do Python e CPUs, mas não
isso). Só o `scripts/baseline_pre_unificacao.py` e a suíte de testes conhecem a variável. Isso
significa que **semente, commit, parâmetros e ambiente não bastam para regenerar um resultado**,
ao contrário do que o protocolo do projeto declara, e que a Tabela 3 do artigo, refeita em
03/09 sobre 10 sementes, não é reproduzível exatamente. Item `[ALTA]` aberto.

**A `VIX_20232` satura, e isso contamina o treino nos horizontes longos.** Com a configuração
`default`, a FO best chega a 11 e para:

| `iters` | 25 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|
| Sementes no mínimo (11) | 2/10 | 7/10 | 9/10 | **10/10** | **10/10** |
| sigma_config da instância | 1,91 | 1,50 | 1,37 | 0,81 | 0,40 |

A partir de 200 iterações **todas as sementes** batem no mesmo valor com o `default`, e o sinal
da instância desaba. Metade dos blocos do racing passa a não discriminar nada. Não se sabe se
11 é o ótimo: a instância não tem limite inferior nem melhor valor conhecido calculado. Item
aberto.

**Correção sobre o `parallel`, que retifica a leitura preliminar de 03/09.** Nesta rodada, com
a máquina dedicada: soma dos workers **28,1 h** contra **4,86 h** de parede, ou **concorrência
efetiva de 5,77x** com `--parallel 6`. A leitura de 2,18x da entrada anterior era artefato de a
máquina estar rodando o piloto do racing ao mesmo tempo. **`parallel = 6` entrega o que
promete nesta máquina**, e a base das ~73 h da campanha continua válida.

**Custo por iteração, agora medido em cinco pontos e linear:** 2,06 s em 25 iterações, 2,02 em
50, 2,16 em 100, 2,29 em 200 e 2,15 em 400, por avaliação, média sobre as 3 configurações e as
2 instâncias. A linearidade justifica escalar a parede da campanha pelo horizonte: 2400
avaliações custam ~73 h a 200 iterações, ~37 h a 100 e ~18 h a 50, sobre a base de 316 s por
avaliação medida na campanha real de 01/09 com `iters = 100`.

---

### SNR medido: cai com o horizonte, e a premissa das 200 iterações cai com ele (2026-09-03)

**A medição existia e não tinha sido lida.** O `medir_snr.py` rodou em 03/09 das 14:12 às
19:07 e gravou `outputs/tuning/snr/snr_20260903_141248.jsonl`: 60 avaliações, zero erros, 3
configurações × 5 sementes (42 a 46) × 2 instâncias de treino, horizontes 100 e 400. O resumo
só foi extraído em 03/09 à noite, com `--resumir`.

**Resultado.**

| Instância | `iters` | sigma_config | sigma_semente | sigma_residuo | SNR | W |
|---|---|---|---|---|---|---|
| `ALG_20232` | 100 | 47,26 | 88,26 | 46,82 | **1,01** | 0,75 |
| `ALG_20232` | 400 | 35,54 | 18,84 | 62,32 | **0,57** | 0,52 |
| `VIX_20232` | 100 | 1,89 | 0,61 | 0,84 | **2,26** | 0,84 |
| `VIX_20232` | 400 | 0,64 | 0,30 | 0,75 | **0,85** | 0,21 |

**O SNR cai nas duas instâncias**, por fator 0,56 e 0,38, e o Kendall W cai junto. Isso
**refuta a premissa** com que o orçamento por avaliação subiu de 100 para 200 iterações no
mesmo dia, e com ela a justificativa das ~73 h de campanha.

**Mecanismo, pela decomposição.** Na `ALG_20232` o sinal cai 25% **e** o resíduo sobe 33%; na
`VIX_20232` o sinal cai 66% e o resíduo cai só 11%. A leitura direta das FO médias diz o
mesmo: a amplitude relativa entre as três configurações encolhe de 6,0% para 4,7% na
`ALG_20232` e de 28,9% para 10,5% na `VIX_20232`. **Horizonte longo iguala as
configurações.** É resultado sobre o método, não defeito do experimento, e enfraquece
qualquer afirmação de que a sintonia é decisiva no orçamento final de 20 min. Precisa de uma
linha na dissertação.

**Ressalvas, que impedem tratar como definitivo.** São n = 5 sementes por célula e **dois**
pontos de horizonte, então a tendência descansa em duas razões, uma por instância. E as 3
configurações são os dois cantos extremos mais o default, não uma amostra do espaço, o que
**superestima o sinal**: o nível medido (1,01 e 2,26) não é comparável ao 0,16 estimado da
campanha real de 01/09, e essa diferença é exatamente o viés. A tendência é mais robusta que o
nível, porque o viés atua nos dois horizontes.

**Aberta a decisão D14:** orçamento por avaliação, com as opções voltar a 100, descer abaixo
de 100 ou manter 200 com outra justificativa. Recomendação registrada: decidir com a varredura
de confirmação (25, 50, 100, 200 e 400 iterações, 10 sementes) na mão. **A campanha não parte
antes da D14.**

**Custo real medido, que também corrige uma estimativa minha.** Média de 234 s por avaliação a
100 iterações e 1050 s a 400, ou cerca de **2,5 s de serial por iteração por avaliação**. A
estimativa que eu havia registrado para a rodada base era de 2,5 h de parede; a real foi de
**4,9 h**, com a ressalva de que a máquina estava simultaneamente rodando o piloto do racing e
os testes de retomada. Disso sai também uma leitura preliminar sobre o `parallel`: a soma dos
tempos dos workers foi de 10,7 h contra 4,9 h de parede, ou **concorrência efetiva de 2,18x
com `--parallel 6`**, num i5-1334U de 2 núcleos P e 8 E. Não é medição limpa, porque havia
outra carga na máquina, mas é evidência na direção de que 6 processos não entregam 6x e
reforça o item de vazão.

---

### Consolidação da documentação: um backlog, um registro de decisões (2026-09-03)

**Diagnóstico.** O repositório tinha **quatro** listas de trabalho em aberto, somando 59
caixas: `docs/PENDENCIAS.md` (26), o checklist de fases do `docs/roteiro_dissertacao.md` (22),
os "próximos passos (jul/2026)" do `docs/alns.md` (11) e a "ordem de execução sugerida" do
`docs/decisoes_abertas.md`. As quatro discordavam sobre números já medidos. O caso pior:

| Item | `PENDENCIAS.md` | `decisoes_abertas.md` | `roteiro` |
|---|---|---|---|
| `maxExperiments` | 2400 | 3600 | não informa |
| `parallel` | 6 | 4 | 4 |
| Orçamento por avaliação | 200 iterações, teto 2400 s | 60 s | 60 s |
| Parede da campanha | ~73 h | 16,3 h | 15 h |

Quem abrisse o `decisoes_abertas.md` dimensionaria a campanha em 16 h e erraria por um fator
de 4,5.

**Decisão.** `PENDENCIAS.md` é a **fonte única** de trabalho em aberto. Os outros três perdem
o backlog e ganham um ponteiro, no mesmo padrão que o
`docs/guias/selecao_reativa_operadores.md` já usava desde agosto. Cada arquivo mantém o papel
próprio: o `roteiro` fica com contribuição, perguntas de pesquisa, protocolo e estrutura do
texto; o `alns.md`, com a mecânica do ALNS.

**Criado `docs/decisoes.md`**, que substitui o `decisoes_abertas.md`: índice das decisões por
identificador, abertas e fechadas, com as alternativas descartadas e o ponteiro para a entrada
deste arquivo. A "ordem de execução" migrou para a seção 0.1 do `PENDENCIAS.md`, corrigida.

**Rastreabilidade dos identificadores, com a ressalva honesta.** Só a **D9** carrega o
identificador no título da entrada deste arquivo. D1, D5, D6, D7 e D8 foram atestadas pelas
citações no `PENDENCIAS.md`. **D2 e D3 são inferência por posição** na lista em prosa da versão
de 26/08 do `decisoes_abertas.md`, que nomeia sete temas para oito identificadores. **D4 não
tem registro localizável.** Regra a partir da D10: a entrada que fecha uma decisão leva o
identificador no título.

**Quatro decisões estavam abertas e fora do registro.** O `decisoes_abertas.md` declarava
"nenhuma decisão em aberto", o que era **falso**: a seção 5 do `roteiro_dissertacao.md` tinha
quatro perguntas de método sem identificador desde julho. Registradas agora como **D10**
(benchmark ITC-2007), **D11** (escopo da contribuição), **D12** (GRASP-α no construtivo) e
**D13** (número de sementes), cada uma com opções, trade-off e recomendação. A quinta pergunta
de lá, manter ou descontinuar o `unassigned_focused_destroy`, não é decisão por argumento: a
triagem de sensibilidade responde.

**Defeito encontrado no caminho, e é o mais grave desta entrada.** O `scenario.txt` declara
`parallel = 6`, mas os dois launchers passam `--parallel` **sempre**, com default **4**
(`run_irace.ps1` linhas 54 e 285; `run_irace.sh` linhas 37 e 137), e no irace a linha de
comando sobrepõe o arquivo de cenário. O comando documentado da campanha roda com **4
processos**, não 6, e as 73 h de parede foram calculadas sobre um log com `parallel = 6`. Item
`[ALTA]` aberto no `PENDENCIAS.md`, a resolver antes de disparar a campanha. Recomendação
registrada lá: o launcher só passa `--parallel` quando o valor for informado, deixando o
cenário como fonte de verdade, mesmo princípio já adotado para o `maxExperiments`.

**Itens fechados por já estarem feitos.** "Rodar o piloto do irace e conferir a saída": o
encanamento R → `target-runner.bat` → Python → JSON, que o item dizia nunca ter rodado de ponta
a ponta, rodou 932 experimentos na campanha de 01/09 e mais quatro execuções de teste em 03/09.
"Corrigir a contagem de reparos no `CONTINUACAO_PROJETO.md`": corrigida, 11 reparos (7
genéricos mais 4 soft-específicos), conferido contra `REPAIR_OPERATOR_STATES`.

**Itens da lista de julho que já estavam entregues**, conferidos contra o código: `regret-k
repair` (hoje o parâmetro `repair_k_regret`), ruído no repair (`repair_noise_insercao` e
`repair_noise_prioridade`), `Shaw/related destroy` (`related_destroy`, na lista dos 16
destrutivos). O item de tuning por Plackett-Burman ou Latin Hypercube foi superado pela
sintonia por irace. Migrados para o `PENDENCIAS.md`: aleatorização de `k` por iteração,
restart ao best global, otimização do `deepcopy`. Estacionado com justificativa: zerar o
`reward_reject`, que pertence ao esquema de pesos de Ropke e Pisinger e portanto ao modo
`roleta_pesos`, desligado na versão-base.

**Três descrições do espaço de busca fora do controle de versão.** `PARAMETROS_IRACE.xlsx`
(12/08, 13 parâmetros), `docs/parametros_espaco_busca_alns_proposto_20260901.xlsx` (01/09, 9
parâmetros) e os três PDFs de fluxograma de 25/08 (13 parâmetros). Todas capturadas por
`*.xlsx` e `*.pdf` no `.gitignore`, logo invisíveis em diff e revisão, e **nenhuma descreve os
8 vigentes**. Item no `PENDENCIAS.md` com a recomendação de apagar as planilhas e manter o
`parameters.txt` como fonte única.

**Correções de referência.** `tuning/irace/README.md` e `tuning/irace/instances/test.txt`
apontavam para `docs/decisoes_abertas_2026-08-25.md`, arquivo que nunca existiu. O `README.md`
da raiz apontava para `docs/analises/conflito_vix.md` e outros dois de uma pasta
`docs/analises/` que não existe mais: o conteúdo está consolidado em `docs/analises.md`.

**Lacunas do registro histórico, agora com item próprio.** As decisões de 2026-09-01
(orçamento em iterações, saída de quatro parâmetros do espaço de busca) seguem documentadas
apenas nos comentários de `parameters.txt`, `scenario.txt` e `target_runner.py`; a queda de
`maxExperiments` de 3600 para 1200 não tem entrada nenhuma; e a D4 não tem registro. As três
estão listadas no `PENDENCIAS.md` e no `decisoes.md`.

**Nota sobre o `docs/alns.md`.** O arquivo estava **truncado** no meio da última linha da
seção antiga ("Latin Hype"), o que sugere edição interrompida em algum momento. O conteúdo
perdido, se havia algum além do nome do desenho experimental, não foi recuperado.

**Arquivo a apagar:** `docs/decisoes_abertas.md`, substituído pelo `decisoes.md`. Removê-lo
com `git rm`, para o histórico do arquivo ficar preservado.

---

### `medir_snr.py`: o teste que valida ou derruba o orçamento de 200 iterações (2026-09-03)

**Criado** `tuning/irace/bin/medir_snr.py`. Mede a razão sinal/ruído do ALNS sem usar o irace,
decompondo a FO em `média + efeito de configuração + efeito de semente + resíduo` e reportando

$$\text{SNR} = \frac{\sigma_{\text{config}}}{\sigma_{\text{resíduo}}}$$

O denominador é a **interação configuração x semente**, que é o único ruído capaz de mudar
posto dentro de um bloco e portanto o único que o Friedman enxerga. O efeito de semente puro
entra em $\sigma_{\text{semente}}$ e é reportado à parte, porque o ranqueamento o remove. É a
mesma decomposição do runner sintético, então o número medido é comparável à curva do piloto:
SNR $\ge 0{,}5$ o racing elimina, SNR $= 0{,}25$ ele colapsa.

**Por que ele existe.** O orçamento subiu para 200 iterações sobre a **hipótese** de que
horizonte maior faz o sinal acumular mais rápido que o ruído. São 39 h de campanha apostadas
em algo não medido. Este script custa ~2,5 h e decide: se o SNR crescer com o horizonte, o
gargalo passa a ser a velocidade do solver; se não crescer, o problema está na função objetivo
ou no portfólio de operadores, e as 39 h respondem a pergunta errada.

**Protocolo.** Idêntico ao do `target_runner`: um único `random.Random(semente)` alimenta o
construtivo e o ALNS, e o construtivo roda antes, então todas as configurações de uma mesma
semente partem da **mesma solução inicial**, que é o que preserva o pareamento. Construtivo
fixo em `fo_gulosa_cpp`, variante V3, `selecao_reativa`. Sem teto de tempo, de propósito:
medição truncada não serve.

**Viés declarado dentro do próprio script.** As 3 configurações são os dois cantos extremos do
espaço mais o default, escolhidas em 02/09 por darem FO 11, 13 e 14 em `VIX_20232`. Não são
amostra do espaço, então $\sigma_{\text{config}}$ mede algo mais próximo da amplitude que do
desvio típico, e **superestima** o sinal. SNR baixo é conclusão segura; SNR alto exige
confirmação com amostra aleatória.

**Validado de ponta a ponta** com horizonte curto (`--horizontes 10 --sementes 3`, uma
instância): 9 de 9 avaliações, decomposição e Kendall W calculados. O resultado daquele teste
não vale como medição, mas é sugestivo na mesma direção: em `VIX_20232` com 10 iterações e 3
sementes, $\sigma_{\text{config}} = 0{,}38$ contra $\sigma_{\text{resíduo}} = 1{,}13$, ou seja
SNR $= 0{,}34$, e $W = 0{,}19$ contra os $0{,}16$ da campanha real.

### Piso de orçamento do irace, e o efeito colateral de `firstTest = 10` sobre o piloto (2026-09-03)

**Descoberto ao testar a retomada.** O procedimento de teste que eu propus usava
`-MaxExperiments 200`, e o irace recusou na largada:

> `Error: == irace == Insufficient budget: With the current settings, irace will require a
> value of 'maxExperiments' of at least '750'.`

**O irace impõe um piso a `maxExperiments`, função de `mu` e `firstTest`.** Dois pontos
observados, e a mensagem de erro sempre informa o valor exato exigido:

| cenário | `mu` | `firstTest` | piso |
|---|---|---|---|
| `alns_proposto` | 20 | 10 | **750** |
| `smoke_toy` | 5 | 5 | **300** |

Não tento aqui derivar a fórmula: são dois pontos e a conta é interna ao irace. A regra
operacional é a que a própria mensagem entrega, use o número que ela informa.

**Defeito latente encontrado de tabela: o `smoke_toy` declarava `maxExperiments = 120`,
abaixo do próprio piso de 300**, e portanto nunca rodava de fato pelo irace. Passou
despercebido porque o smoke test do dia a dia é o `bin/smoke_test.py`, que exercita o
encanamento em Python e não chama o irace. Corrigido para 300. Não é problema da
configuração: `maxExperiments = 2400` está muito acima. É problema dos **exemplos de piloto**
espalhados pelo projeto, que sugeriam 200 ou 600 e agora falham na largada. Corrigidos em
`run_irace.ps1`, `piloto_racing.ps1`, `scenario.txt`, `docs/decisoes_abertas.md` e
`docs/PENDENCIAS.md`.

**Efeito colateral mais sério, que eu não previ ao declarar `firstTest = 10`.** O
`piloto_racing.ps1` copia as atribuições do `scenario.txt` e sobrepõe só o que precisa, então
passou a **herdar** `firstTest = 10`. Isso quebraria o braço `mu = 5` do piloto: com 40
configurações e orçamento de iteração de 240, um primeiro teste em 10 instâncias exigiria 400
avaliações, acima do orçamento, e o irace recusaria. As passadas 1 a 4 do piloto rodaram com
`firstTest = 5`, então herdar 10 também destruiria a comparabilidade com aqueles resultados.
**Corrigido:** `piloto_racing.ps1` agora fixa `firstTest` explicitamente, com default 5, em vez
de herdar.

**Lição de mecanismo, que vale para as próximas mudanças:** o piloto herda o cenário base por
cópia das atribuições, então **qualquer** opção nova no `scenario.txt` passa a valer nele
também, em silêncio. Opção que o piloto precisa controlar deve ser sobreposta explicitamente
no gerador, e não deixada para herança.

### Retomada de campanha interrompida: `-Recuperar` no launcher (2026-09-03)

**Contexto.** Com `maxExperiments = 2400` a parede vai a ~73 h. A campanha de 01/09 morreu em
13,6 h, na iteração 5 de 5, e foi descartada inteira porque não havia como retomar. Perder três
dias pela mesma razão não é aceitável.

**A opção existe no irace, e foi confirmada na saída do `--help`:**

> `--recovery-file`  Previously saved log file to recover the execution of `irace`, either
> absolute path or relative to the current directory. If empty or `NULL`, recovery is not
> performed.

Ou seja ela recebe o **log salvo** da corrida morta, que é o `irace.Rdata`.

**Implementado** em `bin/run_irace.ps1` como `-Recuperar`:

    .\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar auto
    .\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar outputs/tuning/irace/alns_proposto/20260901_114053

`auto` pega a corrida mais recente do cenário que tenha `irace.Rdata`.

**Uma decisão de implementação que merece registro: o arquivo é COPIADO, não referenciado.**
O irace grava o log novo em `--log-file` enquanto lê o antigo em `--recovery-file`; apontar os
dois para o mesmo arquivo é pedir para sobrescrever a fonte durante a leitura. Copiando para
`irace_recuperacao.Rdata` dentro do execDir novo, a corrida morta fica intacta para auditoria
e a retomada trabalha sobre a cópia. O manifesto da corrida nova registra
`retomada_de = <caminho de origem>`.

**Limite a declarar:** a retomada só é válida se o cenário **não mudou** desde a corrida
interrompida, em parâmetros, domínios, instâncias e orçamento. O launcher avisa isso em
amarelo e o manifesto guarda o commit das duas corridas, mas não há verificação automática.

**Defeito corrigido no primeiro teste (03/09).** O `-Recuperar` passava o caminho com **barra
invertida** do Windows, e o argumento inteiro vai para dentro de uma string R em
`irace_cmdline('...')`, onde a barra invertida é escape: o R abortou com `'\i' is an
unrecognized escape in character string`. Os outros caminhos do script não sofriam disso
porque já eram escritos com barra para a frente. Corrigido com normalização explícita.

**Confirmado no mesmo teste, do lado que funcionou:** `nbConfigurations = 10` com
`mu = 5` e orçamento de iteração de 60, ou seja $\lfloor 60/(5+1) \rfloor = 10$. Terceira
confirmação independente da fórmula $N_1 = \lfloor B_1/(\mu+1) \rfloor$, agora em outro
cenário e outro orçamento. O log também mostrou `minNbSurvival: 5` explicitamente.

**TESTE PASSOU (03/09).** Exercitado no `smoke_toy`: primeira corrida interrompida com Ctrl+C
no meio da iteração 1, com 20 experimentos feitos, e a segunda corrida retomou corretamente.

**Como se reconhece uma retomada bem-sucedida no log, e não é pelo `experimentsUsed`:**

    # Recovering from file: '...'
    # Iteration 1 of 5
    # experimentsUsed: 0
    |x|  1|  10|  1|  5.000000000|  10| 00:00:00 |   <- reaproveitada
    # Recovery completed.
    |x|  2|  10|  1|  5.000000000|  20| 00:00:00 |   <- reaproveitada
    |x|  3|  10|  1|  5.000000000|  30| 00:01:08 |   <- calculada agora

O sinal é a coluna **`W time` em `00:00:00`** nas avaliações replayadas, mais a linha
`Recovery completed.` marcando a transição. O `experimentsUsed` volta a zero porque a
iteração interrompida é reiniciada; o que não se repete é o **cálculo**. A orientação anterior,
de procurar `experimentsUsed` diferente de zero, estava errada e foi corrigida aqui.

**Saída do terminal filtrada por padrão (03/09).** O irace em `debugLevel >= 1` imprime o dump
do cenário, a estrutura dos 8 parâmetros, a tabela de configurações e, em `debugLevel 2`, o
modelo completo a cada iteração, o que soterra a tabela do racing. O launcher passou a exibir
só o essencial: tabelas do racing, orçamento por iteração, elites, `Best-so-far`, eventos de
retomada e erros. O `Tee-Object` grava **tudo** em disco antes do filtro, então o
`irace.stdout.log` continua completo e auditável; `-Verboso` desliga o filtro. O regex do
filtro foi validado contra 18 linhas reais de log.

### `maxExperiments` dobrado para 2400: 300 experimentos por parâmetro (2026-09-03)

**Decisão.** `maxExperiments` de 1200 para 2400. Com 8 parâmetros, isso dá **300 experimentos
por parâmetro**, acima dos 200 da regra de bolso pela primeira vez no projeto; eram 150.

**Para onde vai o orçamento extra: largura, não profundidade.** $B_1 = $
`maxExperiments`/`nbIterations` dobra de 240 para 480, e o teto de blocos por configuração é
$B_1/N_1 \approx \mu+1$, que **não depende** de `maxExperiments`. O efeito é dobrar o número de
configurações mantendo os mesmos ~21 blocos cada:

| `maxExperiments` | $B_1$ | $N_1$ | blocos | exp/param | racing | total |
|---|---|---|---|---|---|---|
| 1200 | 240 | 11 | 21 | 150 | 34,6 h | 38,9 h |
| 1600 | 320 | 15 | 21 | 200 | 46,1 h | 50,4 h |
| **2400** | 480 | **22** | 21 | **300** | **69,1 h** | **73,4 h** |

`mu` e `maxExperiments` são alavancas ortogonais: `mu` fixa a profundidade de medição de cada
configuração, `maxExperiments` fixa quantas configurações cabem.

**Custo declarado: ~73 h, três dias de máquina**, sobre o custo medido de 622 s por avaliação.
A campanha de 01/09 morreu em 13,6 h e foi descartada inteira. Com 73 h, disparar sem
recuperação configurada é contar com sorte: o irace expõe `recoveryFile`, hoje vazia neste
cenário, e o uso exato deve ser conferido com `irace_cmdline('--help')` antes de disparar.

**Alternativa descartada:** 1600 experimentos dariam exatamente os 200 da regra de bolso em
50,4 h, 23 h menos.

### Orçamento por avaliação de 100 para 200 iterações, e o teto de 600 para 2400 s (2026-09-03)

**Decisão.** `TT_IRACE_ITERS` de 100 para 200 e `TT_IRACE_TEMPO_MAX_S` de 600 para 2400 s, nos
quatro lançadores: `target-runner`, `target-runner.bat`, `bin/run_irace.ps1` e
`bin/run_irace.sh`. `maxExperiments` fica em 1200.

**Motivo.** `mu = 20` corrigiu a forma da tabela do Friedman, mas não o sinal. O piloto
estimou a razão sinal/ruído do ALNS em torno de 0,25, e é ela o gargalo. A hipótese que este
orçamento testa: horizonte maior faz o efeito dos parâmetros acumular enquanto o ruído não
cresce na mesma proporção. **É hipótese, não medição**, e a medição direta continua aberta na
`PENDENCIAS`.

**Custo, calculado sobre a base medida de 316 s por avaliação** (log de 01/09, `iters = 100`,
`parallel = 6`, média ponderada de 4 iterações), da qual cerca de 10 s são overhead:

| | valor |
|---|---|
| custo por avaliação | $10 + 306 \times 2 = 622$ s |
| racing | $1200 \times 622/6 = 34{,}6$ h |
| fase de teste | ~4,3 h |
| **parede total** | **~39 h**, a campanha atravessa dois dias |

**Por que o teto foi para 2400 s e não para 1200.** Na campanha de 01/09 o teto de 600 s
cortou **31 avaliações** antes das 100 iterações, com mediana de 55 e mínimo de 9, quebrando a
igualdade de orçamento em 2,6% das avaliações. Aquele teto era 1,9x a média de 316 s. O novo é
3,9x a média de 622 s. **Verificação obrigatória depois da campanha:** se
`avisos_orcamento.log` no execDir tiver linhas, os resultados não são comparáveis entre si.

**O `default.txt` não muda, e isso é o retorno da decisão D9.** `razao_declinio` é invariante
ao horizonte: com $\rho = 0{,}0476$, $\beta$ passa de 0,970010 em $I = 100$ para 0,98489 em
$I = 200$ automaticamente, e o declínio continua terminando exatamente no fim do orçamento.
Com o esquema antigo de `taxa_resfriamento` absoluta, dobrar o horizonte exigiria recalibrar
$\beta$ à mão, e quem esquecesse rodaria um SA que não esfria.

**Alternativa descartada:** subir `maxExperiments` para 1800, o que daria 225 experimentos por
parâmetro em 26,3 h e cruzaria a regra de bolso de 200 pela primeira vez. Melhoraria o poder
do teste sem atacar o sinal. Ficam declarados os 150 experimentos por parâmetro que o
orçamento atual entrega, abaixo da regra.

### `mu = 20` e `firstTest = 10`: a forma da tabela do Friedman (2026-09-03)

**Decisão.** Entram no `scenario.txt` duas opções que nunca estiveram lá:

    mu        = 20
    firstTest = 10

**O mecanismo, que é aritmético.** `mu` controla o **teto de blocos por configuração**. O
orçamento de uma iteração é $B_1 = \text{maxExperiments}/\text{nbIterations} = 240$, o irace
deriva $N_1 = \lfloor B_1/(\mu+1) \rfloor$ configurações, e cada teste de instância custa uma
avaliação por configuração viva. Como no regime desta campanha quase nada é eliminado, o
número vivo permanece $N_1$ e o teto de blocos é $B_1/N_1 \approx \mu+1$. Com `mu = 5` isso dá
40 tratamentos em 6 blocos, que é uma tabela sem poder, e era exatamente o que a campanha de
01/09 fazia: 2 eventos de eliminação em cerca de 36 testes.

**Medido, no SNR estimado como o real (0,25), com 1200 experimentos e 12 linhas de treino:**

| `mu` | configurações | blocos | eliminações | sobreviventes |
|---|---|---|---|---|
| 5 | 40 | 10 | **2** | 13 |
| 10 | 21 | 18 | 3 | 2 |
| 15 | 15 | 20 | 4 | 6 |
| **20** | 11 | 22 | **11** | 4 |

`mu = 20` leva o racing de 2 para 11 eliminações e de 13 para 4 sobreviventes, no mesmo
orçamento. A coluna de blocos subiu de 10 para 22, confirmando o mecanismo previsto.
**Ressalva:** é uma corrida por célula, então `elim` é estatística ruidosa; o que sustenta a
decisão é a monotonicidade nos quatro pontos (2, 3, 4, 11) mais a aritmética do teto, e não o
valor isolado de 11.

**`firstTest = 10` segue recomendação explícita da documentação do pacote**, que manda
aumentar este valor em cenários heterogêneos, com o exemplo `--first-test 10`. O cenário é
literalmente heterogêneo: as FO iniciais das duas instâncias de treino diferem por duas ordens
de grandeza, 19 em `VIX_20232` contra 1790 em `ALG_20232`. É a única das mudanças desta
campanha com respaldo direto no guia; para `mu` o guia não recomenda valor algum, apenas
descreve a opção e sugere manter os defaults do `nbConfigurations`.

**Dependência a declarar:** os dois são acoplados. `firstTest = 10` com `mu = 5` seria
**inoperante**, porque o teto de blocos é 6 e o primeiro teste nunca ocorreria. `mu` vem
primeiro, e nenhum dos dois deve ser alterado sem conferir o outro.

**O que isso não resolve.** Com SNR 0,25 o racing passa a eliminar, mas elimina sobre um sinal
que continua sendo um quarto do ruído. Melhora a **forma do teste**, não a **qualidade da
configuração escolhida**, que segue limitada pelo horizonte de 100 iterações por avaliação.

### Piloto de calibração do racing, e o diagnóstico que o motivou (2026-09-03)

**O diagnóstico.** Ao responder a pergunta de quem define o quê na configuração do irace,
extraíram-se as tabelas de racing dos logs das duas corridas. O resultado é o achado mais
importante do dia:

| Corrida | nbConf iteração 1 | Eventos de eliminação | Vivas ao final | Kendall W mediano | Experimentos |
|---|---|---|---|---|---|
| Piloto 25/08 (600 exp) | 20 | 6 | 8 | 0,06 | 592 |
| Campanha 01/09 (1200 exp) | 40 | **2** | 31 | 0,16 | 932 |

**O racing praticamente não elimina.** Na campanha de 01/09 foram dois eventos de eliminação
em cerca de 36 testes de Friedman: as iterações 1, 3 e 5 não descartaram nada. O orçamento
inteiro foi gasto reavaliando configurações que nunca caem, que é o oposto do que iterated
racing existe para fazer.

A causa aparece nas colunas de diagnóstico do próprio log: o Kendall W cai de 0,65 para 0,21
dentro de uma iteração e o Spearman entre instâncias fica entre -0,12 e +0,15. **A ordenação
das configurações em um bloco não prevê a ordenação no bloco seguinte.** O ruído entre
execuções domina o efeito dos parâmetros, o que é coerente com os três custos idênticos de
11,0 que o `--check` de 02/09 devolveu em `VIX_20232`.

**Quem define o quê, apurado nos logs.** Ficam por conta do projeto `maxExperiments`,
`parallel`, `seed`, `testType`, `firstTest`, `eachTest`, `confidence`, `elitist`,
`testNbElites` e os arquivos de instâncias. Ficam por conta do irace, porque estão em 0:
`nbIterations`, derivado como $\lfloor 2 + \log_2 N_{param} \rfloor$, o que dá 5 e explica
por que reduzir de 13 para 8 parâmetros não mudou esse número; `nbExperimentsPerIteration`,
que deu 240 por iteração; `nbConfigurations`, que deu 40 na primeira iteração da campanha e
20 na do piloto, em ambos os casos igual ao orçamento da iteração dividido por 6, com
`mu = 5`; e `minNbSurvival`, derivado em 5. A fórmula das iterações está confirmada no guia
do pacote; a de `nbConfigurations` o guia remete ao artigo do irace, e com dois pontos ambos
em $j=1$ não dá para distinguir se o divisor é $(\mu+1)$ ou $(\mu + \min(5,j))$.

**Decisão: calibrar antes de relançar.** Criado `tuning/irace/bin/piloto_racing.ps1`, com o
target-runner sintético `bin/piloto/runner_sintetico.py` e o resumidor
`bin/resumir_piloto.py`.

**Por que sintético, e não um piloto com o solver real.** O piloto precisa responder duas
perguntas, e só a segunda depende do solver. Quantas configurações o irace deriva por `mu` é
contabilidade interna: não depende do custo devolvido, e com o solver real custaria horas.
Se o racing elimina depende da razão entre efeito e ruído, e com um runner sintético essa
razão é um botão, então descobre-se de quanto ela precisa ser para o racing funcionar, e
depois mede-se se o solver alcança. Com o solver real as duas coisas vêm misturadas e não se
sabe qual está falhando. O custo sintético é
`base(instância) × (1 + efeito × g(config) + ruído × Z)`, com `g` a distância normalizada a um
ótimo fixo, monótona e sem empates, que é o cenário mais favorável possível ao racing: se ele
não elimina ali, não vai eliminar no solver real. `Z` depende só da semente, de modo que
todas as configurações de um mesmo bloco recebem o mesmo ruído, preservando o pareamento que
o Friedman exige.

**O que o piloto não responde.** Nada sobre a qualidade do ALNS: o solver não roda. Medir o
efeito real dos parâmetros contra o ruído entre sementes é um passo separado, e não precisa
do irace.

**Validado.** O `resumir_piloto.py` foi testado contra as duas corridas reais e reproduz os
números da tabela acima; é o mesmo formato de log.

**Três defeitos corrigidos na primeira execução do piloto** (log em
`outputs/tuning/piloto_racing/20260902_222246_FALHOU_bom`), todos do lado Windows e todos da
mesma família dos que já morderam este projeto:

| Defeito | Efeito | Correção |
|---|---|---|
| `Set-Content -Encoding UTF8` grava **BOM** | a primeira linha do `train.txt` gerado deixava de começar por `#`, e o irace a lia como **caminho de instância** em vez de comentário | escrita por `System.IO.File.WriteAllText` com `UTF8Encoding($false)` |
| `Get-Content -Raw` lê como ANSI no PowerShell 5.1 | os comentários acentuados do `scenario.txt` viravam mojibake no arquivo gerado | leitura explícita em UTF-8, e o cenário gerado passa a conter **só as atribuições**, sem comentário nenhum, o que o deixa ASCII puro |
| `$ErrorActionPreference = "Stop"` com comando nativo | a primeira linha de stderr do Rscript virava erro terminante e matava o script na primeira corrida, com o log cortado no meio e sem mensagem | preferência baixada para `Continue` em volta da chamada, decisão pelo `$LASTEXITCODE`, e as 15 últimas linhas do log impressas na falha |

O `resumir_piloto.py` também passou a localizar a pasta mais recente sozinho quando chamado
sem argumento, porque o `<carimbo>` do exemplo de uso foi colado literalmente.

#### Primeira passada do piloto (02/09, 22:42): 16 corridas, 45 min

**Resolvido, e com fórmula confirmada.** `nbConfigurations` da primeira iteração é
$N_1 = \lfloor B_1/(\mu+1) \rfloor$, com $B_1 = \text{maxExperiments}/\text{nbIterations}$.
Quatro pontos, todos batendo exatamente, com $B_1 = 1200/5 = 240$:

| `mu` | $\lfloor 240/(\mu+1) \rfloor$ | observado |
|---|---|---|
| 5 | 40 | 40 |
| 10 | 21 | 21 |
| 15 | 15 | 15 |
| 20 | 11 | 11 |

Isso fecha a dúvida que restava: o divisor é $(\mu+1)$, e não $(\mu + \min(5,j))$. `mu` é,
portanto, o botão direto para o número de configurações, e não é preciso mais varrer.

**Não resolvido, por defeito meu no runner sintético.** As 16 corridas saíram **idênticas**
entre ruído 0,05 e 0,30, com Kendall W = 1,00 e Spearman = +1,00 em todas. O botão de ruído
não estava ligado em nada.

A causa é conceitual e vale registrar, porque é o tipo de erro que passaria despercebido em
um experimento real. A primeira versão do runner tinha só um termo de ruído, comum a todas as
configurações de um mesmo bloco, com o argumento de "preservar o pareamento do Friedman".
**Isso está errado:** o Friedman opera sobre postos DENTRO do bloco, então um termo comum ao
bloco inteiro é uma transformação monótona que não altera posto nenhum, e o teste não o
enxerga. O que derruba o teste é a **interação configuração x bloco**, que é exatamente o que
uma metaheurística estocástica produz: a mesma configuração com sementes diferentes dá
resultados diferentes, e as diferenças não são um deslocamento comum.

O modelo passou a ser
`custo = base × (1 + efeito × g(config) + bloco × Zb + ruído × Zi)`, com `Zb` dependendo só da
semente (dificuldade da linha, que o Friedman remove de propósito) e `Zi` de (semente,
configuração), semeado por digest SHA-256 porque `hash()` de string é randomizado por
`PYTHONHASHSEED` e cada avaliação do irace é um processo novo.

**Achado que a passada limpa entregou de graça:** no regime sem ruído de interação, o racing
funciona perfeitamente, eliminando de 11 a 22 vezes por corrida e convergindo para **uma**
configuração viva. A máquina do racing está boa; o que falta medir é quanto ruído ela tolera.

**Segunda passada:** `mu` fixo em 5, blocos em {12, 20}, ruído de interação em
{0,05; 0,15; 0,30; 0,60}. Oito corridas, cerca de 23 min.

#### Segunda passada (02/09, 23:56): 8 corridas, 22 min, escala errada

Com o ruído de interação ligado, o Kendall W desabou para 0,08 a 0,15 em **todas** as
corridas, inclusive na de menor ruído, e a eliminação virou ruído puro (5, 1, 3, 3, 2, 0, 3).
Nenhum efeito de `blocos` distinguível. A varredura não cobriu o regime que importa, e a
causa é minha, de novo.

**Concentração de medida.** `g` é a distância normalizada ao ótimo, uma média sobre 8
dimensões, e por isso concentra: medido por Monte Carlo com 200 mil amostras (semente 7),
`g` tem média 0,5698 e desvio de apenas **0,0937**. Com `efeito = 0,20`, o desvio do termo de
sinal era $0{,}20 \times 0{,}0937 = 0{,}0187$, enquanto o menor ruído da varredura tinha
desvio 0,05. A razão sinal/ruído das oito corridas ficou entre **0,37 e 0,03**: todas
dominadas por ruído.

**Correção.** O sinal passou a ser padronizado, $s = (g - 0{,}5698)/0{,}0937$, com média 0 e
desvio 1 sobre o espaço (verificado: média $-0{,}001$, desvio $0{,}996$ em 20 mil amostras).
Com isso `efeito` **é** o desvio-padrão do sinal e a razão `efeito/ruido` **é** a razão
sinal/ruído, diretamente. A varredura passa a ser em SNR: `efeito = 0,10` fixo, ordem de
grandeza medida em `VIX_20232` em 02/09, e ruído em {0,025; 0,05; 0,10; 0,20; 0,40}, dando
SNR de 4 a 0,25. Dez corridas com {12, 20} blocos.

#### Terceira passada (03/09, 08:55): 10 corridas, 28 min, e a resposta

Com o sinal padronizado, a varredura cobriu SNR de 4 a 0,25 e a curva apareceu.

| SNR | `elim` (12 blocos) | `elim` (20 blocos) | vivas (12) | vivas (20) |
|---|---|---|---|---|
| 4,00 | 14 | 13 | 6 | 3 |
| 2,00 | 13 | 17 | 7 | 2 |
| 1,00 | 12 | 11 | 6 | 6 |
| 0,50 | 9 | 9 | 8 | 5 |
| 0,25 | **2** | 5 | 13 | 10 |

**Resultado 1: existe um penhasco, e ele está entre SNR 0,5 e 0,25.** A eliminação fica num
patamar de 9 a 17 eventos enquanto SNR $\ge 0{,}5$ e desaba para 2 a 5 em SNR $= 0{,}25$.

**Resultado 2: a campanha real de 01/09 cai exatamente no ponto de colapso.** Ela usou 12
blocos e fez **2** eliminações; o sintético com 12 blocos faz 2 eliminações em SNR $= 0{,}25$
e 9 em SNR $= 0{,}5$. A estimativa de trabalho, portanto, é que o efeito dos parâmetros no
ALNS é da ordem de **um quarto** do ruído entre execuções. A ressalva: `elim` é estatística
de uma corrida só, e no próprio SNR 0,25 ela deu 2 e 5 nas duas contagens de bloco, então o
número é ordem de grandeza, não medida.

**Resultado 3, RETRATADO no mesmo dia.** A leitura original era: comparando 12 com 20 blocos
no mesmo SNR, as sobreviventes ao final caem em 4 dos 5 níveis e empatam no quinto, média de
8,0 contra 5,2 vivas, e daí a decisão de levar o `train.txt` de 12 para 20 pares.

> **RETRATAÇÃO.** A decisão foi fundada em mecanismo errado, e **o número de linhas do
> `train.txt` não é um teto de blocos**. Verificado nos logs do próprio piloto: com 12 linhas
> declaradas e o dump do cenário confirmando 12 entradas, o racing usou IDs de instância de
> **1 a 19**; com 20 linhas, de 1 a 21. Com `deterministic = FALSE` e
> `sampleInstances = TRUE`, o irace **estende a sequência** além do arquivo, criando pares
> (instância, semente) novos conforme o orçamento permite. Como os dois arquivos têm a mesma
> proporção 50/50 entre `ALG_20232` e `VIX_20232`, ir de 6 para 10 repetições de cada é quase
> um no-op: muda a permutação inicial e as sementes sorteadas, não a composição.
>
> A evidência também era mais fraca do que apresentei: quatro vitórias em quatro comparações
> não empatadas, com **uma corrida por célula**, dá $p \approx 0{,}06$ em teste de sinais. Sem
> mecanismo que a explique, a leitura honesta é **ruído**.
>
> **O `train.txt` fica com 12 linhas.** O que é decisão do projeto no conjunto de treino é
> quais instâncias existem e em que proporção; quantos pares (instância, semente) o racing
> usa é decisão do irace, derivada do orçamento. A limitação real continua sendo **duas
> instâncias distintas**, já declarada nos documentos, e repetição no arquivo não a resolve.

**Resultado 4, e corrige o que eu disse na passada anterior: o Kendall W não serve como
instrumento de inversão.** A sequência medida por SNR decrescente foi 0,32, 0,16, 0,50, 0,20,
0,13, 0,11, 0,11, 0,09, 0,16, 0,09: não é monótona. SNR 2 com 12 blocos deu W = 0,50, acima
do SNR 4, e SNR 0,25 com 12 blocos deu 0,16, acima de SNR 1 e de SNR 0,5. É esperado: W sai
como mediana de cinco valores, cada um medido sobre um conjunto de configurações que encolhe
ao longo da corrida. A ideia de ler o SNR real invertendo $W(\text{SNR})$, que eu propus na
passada 2, **não funciona**. Quem serve é `elim`.

**O que isso decide, e o que não decide.** Depois da retratação do resultado 3 e da medição
de 03/09 sobre `mu`, o que esta passada decidiu de fato foi **nada** sobre o `train.txt`, que
fica com 12 linhas, e a afirmação de que `mu` podia ficar em 5 também caiu: ela não tinha
suporte, porque as dez corridas mantiveram `mu = 5` fixo. A varredura de `mu` no regime real,
feita em 03/09, levou `mu` a 20. **Não** salva o racing: em SNR 0,25 nenhuma contagem de bloco recupera a
eliminação, então a via é elevar o SNR do solver, e não reconfigurar o irace. As duas
hipóteses testáveis para isso são horizonte maior por avaliação, que é a que remete ao
profiling do ALNS, e média sobre múltiplas sementes por avaliação, que eleva o SNR por
$\sqrt{m}$ ao custo de multiplicar o orçamento por $m$, troca ruim.

**Achado que a passada errada entregou mesmo assim, e é relevante.** O W mediano da campanha
**real** de 01/09 foi **0,16**, e o das corridas sintéticas dominadas por ruído ficou em 0,08
a 0,15. O piso de W para 40 configurações é da ordem de 0,1, e a campanha real está
praticamente nele. É evidência, ainda que indireta, de que a campanha real opera em regime
dominado por ruído. A terceira passada produz a curva $W(\text{SNR})$, e daí dá para
**inverter**: ler no gráfico qual SNR corresponde a $W = 0{,}16$ e estimar a razão
sinal/ruído do solver real sem rodar mais nada.

### Medição do custo por avaliação: script novo, e por que a estimativa antiga não podia funcionar (2026-09-03)

**Decisão.** O dimensionamento da campanha deixa de sair de observações avulsas do `--check`
e passa a sair de uma medição da **distribuição** do custo sobre o espaço de busca. Criado
`tuning/irace/bin/medir_custo_avaliacao.py`.

**Por que.** O custo por avaliação depende fortemente da configuração, com **fator de 13**
entre os extremos do espaço (13 s a 168 s, medido em 02/09). Não existe "o custo por
avaliação"; existe uma distribuição, e o modelo do `scenario.txt` foi construído sobre três
observações de uma configuração em uma instância.

> **RETIFICAÇÃO DE 2026-09-03.** A versão original desta entrada afirmava que o modelo "não
> se reproduz", citando 306 s, 90 s e 72 s para a configuração `default`. **A comparação era
> inválida e o erro foi meu:** o `--check` roda 3 jobs em 6 slots e a execução em Linux rodou
> um processo sozinho, enquanto a campanha roda 6 processos disputando a mesma CPU. Medido no
> log da campanha real de 01/09, com `parallel = 6`, o custo por avaliação foi de 447, 426,
> 187 e 192 s nas iterações 1 a 4, com média ponderada de **316 s**. O modelo de 190 a 200 s
> está correto para as iterações 3 e 4; o que está errado é a **parede**, porque foram 13,6 h
> para 932 dos 1200 experimentos, o que extrapola para 17,5 h só de racing. Corrigido também
> o sentido da deriva: o custo **cai** ao longo da campanha, porque o racing concentra nas
> elites, que são mais baratas, então a média sobre amostra uniforme é um teto da parede e
> não um piso.

**O que o script faz.** Sorteia N configurações uniformemente dos domínios do
`parameters.txt`, log-uniforme onde o tipo é `r,log`, descartando as que violam a seção
`[forbidden]`, que é a distribuição da primeira iteração do irace; roda uma avaliação de cada
em cada instância de treino pelo wrapper real, com o orçamento em iterações da campanha e
`--parallel` processos simultâneos, para incluir a contenção; e reporta média, mediana,
quartis, mínimo e máximo por instância, mais o dimensionamento de `maxExperiments` para uma
parede-alvo.

Três decisões de implementação que merecem registro:

| Decisão | Motivo |
|---|---|
| No Windows o padrão é o `target-runner.bat` | o `escolher_runner` do `smoke_test` prefere bash quando há bash no PATH, e com Git Bash instalado isso mediria um wrapper diferente do que o `run_irace.ps1` usa na campanha |
| `TT_IRACE_ITERS` e `TT_IRACE_TEMPO_MAX_S` são sempre definidos, nunca herdados | mesma correção do `run_irace.ps1` de 31/08, quando um teto de 10 s herdado da sessão cortou uma campanha em silêncio |
| Reporta correlação de Spearman entre cada parâmetro e o tempo | a média sobre amostra uniforme vale para a iteração 1; o irace concentra nas elites depois, e se `fracao_destroy` tiver correlação alta, a média é um **piso** da parede, não uma previsão |

**Estado.** Encanamento validado em Linux com `-n 4 --iters 8 --parallel 4`: 8 de 8
avaliações bem-sucedidas, relatório e CSV gerados, e `fracao_destroy` já apareceu com
$\rho = +0{,}80$ contra o tempo, na direção esperada. **A medição de verdade não foi feita**:
precisa rodar na máquina do experimento, com `-n 12 --iters 100 --parallel 6`, e é dela que
sai o `maxExperiments` da campanha. O CSV do teste ficou em
`outputs/tuning/custo/SMOKE_iters8_NAO_E_MEDICAO.csv`.

### Construtivo C3 é estocástico no desempate, e a Tabela 3 do artigo passa a dez sementes (2026-09-03)

**Origem.** Ao medir a FO inicial das instâncias de treino para corrigir a base numérica da
D9, notou-se que a FO do construtivo variava com a semente. O `fo_gulosa_cpp` (C3) estava
documentado como determinístico.

**Causa, localizada.** `timetable/solver/construtivo.py:498`, função
`_selecionar_candidato_menor_fo`: quando dois candidatos empatam na FO dentro de 1e-9, o
desempate é `rng.choice(empatados)`. O docstring da função sempre disse isso; a tabela das
quatro variantes neste arquivo é que estava errada. Verificado por bisseção que a explosão
**não** é a causa: a variação persiste com `explosao_config=None`. C1 foi conferido e é
determinístico de fato.

**Decisão: manter o desempate aleatório e reportar sobre sementes.** Um desempate
determinístico não seria neutro: herdaria a ordem de enumeração do domínio, que é artefato
do parser e da indexação de salas e períodos, não propriedade do problema. Além disso,
tornar C3 determinístico invalidaria todo resultado já produzido, incluindo o oráculo de
regressão e as soluções iniciais do ALNS. O que muda é a **forma de reportar**.

**Medição (2026-09-03).** 5 instâncias x 4 construtivos x 10 sementes (42 a 51), formulação
V3, com explosão. Estatísticas sobre as execuções **viáveis**, porque solução incompleta tem
FO soft artificialmente menor (aula fora não viola restrição flexível). Redução de C3 sobre
C1, por execução:

| Instância | n | média | desvio | mínimo | máximo |
|---|---|---|---|---|---|
| ALG_20232 | 10 | 88,81 % | 2,08 p.p. | 83,11 % | 90,71 % |
| ALG_20241 |  9 | 96,98 % | 3,12 p.p. | 88,82 % | 98,85 % |
| VIX_20232 | 10 | 66,19 % | 5,13 p.p. | 58,73 % | 74,60 % |
| VIX_20241 | 10 | 66,32 % | 5,41 p.p. | 56,14 % | 73,68 % |
| toy_UFES  | 10 | 65,38 % | 9,76 p.p. | 46,15 % | 76,92 % |

A conclusão do artigo não muda de sinal: C3 domina em toda semente de toda instância. O que
muda é que a afirmação deixa de ser um sorteio apresentado como propriedade. Os 98,2 % que o
artigo reportava eram a semente 42 em `ALG_20241`, um valor acima da média (96,98 %) e
abaixo do melhor caso (98,85 %).

**Achado colateral, e mais sério: a alocação nem sempre é completa.** O artigo afirmava
completude idêntica para C1 a C4 nas cinco instâncias, a partir da semente 42. Sobre dez
sementes:

| Instância | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| toy_UFES  | 10/10 | 10/10 | 10/10 | 10/10 |
| ALG_20232 | 10/10 |  9/10 | 10/10 |  9/10 |
| ALG_20241 | 10/10 |  9/10 |  9/10 |  **3/10** |
| VIX_20232 | 10/10 | 10/10 | 10/10 | 10/10 |
| VIX_20241 | 10/10 | 10/10 | 10/10 | 10/10 |

A falha é sempre de uma ou duas aulas. Verificado que `hard_ok = False` decorre
**exclusivamente de RF1** (aula não alocada) e nunca de conflito entre as aulas já alocadas:
em `ALG_20232` com C4 e semente 45, as violações são `RF1: Aula não alocada: SOPER#1` e
`SOPER#2`, e nada mais. **Não afeta a campanha do irace**, que usa só C3, e C3 completa
10/10 nas duas instâncias de treino. Afeta a avaliação final, porque C3 falha em 1 de 10
sementes em `ALG_20241`, que é instância de teste, e o `target_runner` devolve
`CUSTO_INVIAVEL = 1e12` quando `hard_ok` é falso. Se o ALNS não recuperar a aula, a
configuração é eliminada por motivo alheio aos seus parâmetros. Item aberto em
`PENDENCIAS.md`.

**Alterações no artigo (`tabela_horario.tex`).**

| Onde | O que |
|---|---|
| Tabela 3 | passa a média, desvio, melhor, pior e `n` viável sobre 10 sementes; C1 em execução única; coluna de tempo removida da tabela e reduzida a uma frase, para não misturar ambientes |
| Tabela 4 | deixa de ser "idêntica para C1--C4" e passa a taxa de completude por instância e construtivo |
| Instâncias e Configuração | "Semente padrão: 42" vira "Sementes: 42 a 51" |
| Discussão, qualidade | os cinco percentuais viram média com desvio, mais o pior caso observado |
| Discussão, trade-off | "redução de até 98 %" vira "reduções médias de 65 % a 97 %" |
| Discussão, limites | a completude passa a ser afirmada por construtivo, não em bloco |
| Conclusão (i) e (iii) | mesma correção, com a exceção de C4 em ALG_20241 declarada |
| Trabalhos futuros | a análise sobre múltiplas sementes deixa de ser trabalho futuro para C2/C3/C4, porque foi feita; o que fica é estendê-la às soluções refinadas, com teste pareado |

**Verificação.** As duas tabelas novas foram compiladas isoladamente com `booktabs` e
`multirow` na largura de texto real do template SBPO (433,12 pt, medida carregando
`sbpo-template.sty`): sem `Overfull` após fixar `\tabcolsep` em 4 pt na Tabela 3. A
compilação completa do artigo não roda nesta máquina (faltam `algorithm.sty` e
`babel-portuguese`) e precisa ser conferida no ambiente do autor.

### D9: cronograma de resfriamento parametrizado pela razão de declínio (2026-09-02)

**Decisão.** `taxa_resfriamento` e `temperatura_minima` **saem do espaço de busca do irace**
e passam a ser **derivados** de um único parâmetro sintonizado, a **razão de declínio**
`rho = T_final / T_0`, e do orçamento em iterações `I`:

    T_min = rho * T_0                beta = rho^(1/I)

`rho` é declarado ao irace como `r,log (0.0001, 0.1)`. O espaço cai de **9 para 8
parâmetros**, e a razão experimentos por parâmetro sobe de 1200/9 = 133 para 1200/8 = 150,
sem alterar `maxExperiments` (a parede de 12 h é o limite da máquina).

**A recorrência do resfriamento NÃO muda:** segue `T ← max(T_min, β·T)`, geométrica, idêntica
ao pseudocódigo aprovado. Muda apenas **como β e T_min são obtidos**, o que é derivação de
calibração e não esquema novo. Não confundir com `resfriamento_modo="adaptativo"`, que
recalcula a taxa a cada iteração e segue fora da versão-base.

**Origem.** Revisão dos tipos do espaço de busca pedida na reunião com os professores (ver a
entrada abaixo). A revisão de tipo não encontrou nada a corrigir; encontrou dois defeitos de
**domínio**, com a mesma causa raiz: os dois parâmetros estavam declarados em termos
absolutos, enquanto `T_0` passou a ser derivada da FO inicial em 2026-09-01. Cronograma com
ponto de partida relativo e trajetória absoluta não fecha.

**Os números.** `T_0 = -X·f(s_0)/ln(0,5)` (`alns.py`, modo auto) com `X = 0,05`, sob
`I = 100`. As FO iniciais foram **medidas** em 2026-09-02 com `fo_gulosa_cpp` e semente
1234567, sob o protocolo do `target_runner`, e os `T_0` conferidos no `cronograma_efetivo` da
execução:

| Instância | f(s_0) medido | T_0 medido | β máximo que completa o declínio (T_min = 0,05) |
|---|---|---|---|
| VIX_20232 | 19   | 1,3706 | 0,967 |
| ALG_20232 | 1790 | 129,12 | 0,924 |

- **Defeito 1.** Alcançar `T_min = 1` em ALG dentro de 100 iterações exige
  `beta <= exp(-ln(129,12)/100) = 0,953`. Acima disso, 46,9% da amplitude do domínio
  (0,900 a 0,999), o SA operava a temperatura quase constante: com `beta = 0,999`,
  `T_100 = 0,905·T_0`, ou 116,9 em ALG. Passeio aleatório do início ao fim da avaliação.
- **Defeito 2.** `T_min = 1,0`, topo do domínio antigo, valia 73% de `T_0` em VIX e 0,77% em
  ALG. O teto conjunto de β na tabela acima (0,924) **exclui o default do projeto**, 0,97.

**CORREÇÃO DE BASE, e ela é minha.** A primeira versão desta entrada usava `f(s_0)` ~15 e
~1400, tirados da nota de 2026-09-01 no `parameters.txt`. Aquelas faixas ("VIX de 11 a 19",
"ALG de 1300 a 1445") são de custo **final**, pós-ALNS, e `T_0` sai da FO **inicial**, que é
maior. Os números acima são a base correta. Nenhuma conclusão mudou de sinal e todas ficaram
um pouco mais fortes (a faixa inoperante passou de 44,5% para 46,9% da amplitude). A nota de
01/09 no `parameters.txt` recebeu a ressalva, porque ela também sustenta a decisão de fixar
`temperatura_inicial_modo = "auto"`, cuja conclusão continua válida: as duas instâncias estão
separadas por um fator de 94 em FO inicial, ainda cerca de duas ordens de grandeza.

**Por que derivar e não reduzir os domínios (opção B, descartada).** Um domínio fixo de β só
é válido para um par `(T_0, I)`. Como `T_0` é derivada **por instância**, o intervalo
operante muda de instância para instância (0,970 contra 0,927), e qualquer alteração futura
do orçamento por avaliação invalidaria o domínio outra vez, em silêncio. Com `rho` o
parâmetro sintonizado é **invariante ao horizonte**: um `rho` calibrado em `I = 100` conserva
o significado sob outro `I`, o que importa porque a avaliação final não roda no mesmo
orçamento da sintonia.

**Por que não ligar o resfriamento adaptativo (opção C, descartada).** `_cooling_rate_iteracao`
(`alns.py`) já implementa `rho_i = (T_end/T_i)^(1/mu_i)`, `mu_i = nu·(1 - t_i/t_end)`, de
Kiefer (2017, Sec. 3.1.2) sobre Lewis e Thompson (2015), e resolve o mesmo problema. É um
**esquema de resfriamento diferente** do pseudocódigo aprovado e foi declarado fora da
versão-base em 2026-08-12 e 2026-08-25. Ligá-lo reabriria decisão fechada e faria a
dissertação reportar resultado de um método que o texto não descreve. Fica para a etapa de
melhorias, onde ganha um confronto natural sob orçamento igual: taxa derivada uma vez
(esta decisão) contra taxa recalculada por iteração.

**Nomenclatura.** "Razão de declínio", não "de descenso" (preferência de redação, 2026-09-02).
Identificador no código e no switch do irace: `razao_declinio` / `--razao-declinio`.

**O que mudou, arquivo por arquivo.**

| Arquivo | Mudança |
|---|---|
| `timetable/solver/alns.py` | parâmetro `razao_declinio: Optional[float] = None`; derivação após o cálculo de `T_0`, com validação de domínio (0,1) e de `iters > 0`; novo campo `cronograma_efetivo` em `ResultadoALNS` |
| `timetable/solver/config.py` | `"razao_declinio": None` em `PARAMETROS_ALNS` |
| `scenarios/alns_proposto/parameters.txt` | saíram `taxa_resfriamento` e `temperatura_minima`; entrou `razao_declinio "--razao-declinio " r,log (0.0001, 0.1)` |
| `scenarios/alns_proposto/default.txt` | duas colunas viraram uma, valor `0.0476` |
| `scenarios/alns_proposto/scenario.txt` | contagem 9 → 8 parâmetros e aritmética do orçamento |
| `tests/test_solver_interface.py` | 4 guardas novas (aritmética da derivação, `None` preserva o esquema absoluto, rejeição de domínio inválido, e guarda estrutural de que os dois parâmetros não voltem ao `parameters.txt`) |

**PADRÃO `None` DE PROPÓSITO, e é a contrapartida a declarar.** A derivação pressupõe que a
rodada termine pelo orçamento em **iterações**, o que vale na campanha (`--iters` com
`max_iters_sem_melhoria` desativado e `tempo_max_s` só como teto). Em produção o corte pode
vir de `tempo_max_s` antes de `iters`, e aí β sairia de um horizonte nominal que a rodada não
cumpre: o declínio ficaria truncado. Por isso `PARAMETROS_ALNS` mantém `None` (esquema
absoluto) e a derivação é acionada explicitamente pelo target-runner do irace. Consequência
direta: **a validação de transferência (`default` × `sintonizado`) precisa rodar com
orçamento em iterações**, ou o `rho` sintonizado não descreve o cronograma da rodada de
avaliação. Item aberto em `PENDENCIAS.md`.

**Default `0.0476`: preserva o comportamento, não o número nominal.** É `0,97^100`, o
declínio que o default do projeto (`beta = 0,97`) produz em `I = 100`, então a linha de base
do racing executa a mesma trajetória de temperatura de antes. O `T_min` efetivo do default
passa a **0,0652** em VIX e **6,146** em ALG (contra 0,05 absoluto nas duas), que é a
correção pretendida. Conferido em execução, não por conta: β derivado = 0,0476^(1/100) =
0,970010, e o `cronograma_efetivo` registrou `Tmin = 0,065239` em VIX e `6,14617` em ALG, com
`T_I` coincidindo com `T_min` ao fim das 100 iterações nas duas. Mesmo critério da nota histórica de 2026-09-01 sobre
`selecao_reativa_b`.

**Verificação executada.** Suíte completa verde com `PYTHONHASHSEED=0`: 31 testes, 1 xfail
esperado (`CC_20262`), e o **oráculo de regressão da toy_UFES permanece em FO best 5,0**, ou
seja a refatoração do bloco de `T_0` não alterou a trajetória do solver. `smoke_test.py` no
cenário `alns_proposto`: 8 parâmetros lidos, `default.txt` coerente com `parameters.txt`, e
4/4 avaliações do `target-runner` bem-sucedidas enviando 8 switches.

**`--check` do irace 4.4.3 na máquina do experimento (2026-09-02): passou.** O irace leu
`razao_declinio` como `type "r"`, `domain [1e-04, 1e-01]`, `transform "log"` com
`lower = -9,2103` e `upper = -2,3026`, que são `ln(1e-4)` e `ln(1e-1)`; o `default.txt` de 8
colunas entrou como candidata inicial com `razao_declinio = 0.0476`; e as três avaliações do
`target-runner.bat` enviaram os 8 switches e retornaram custo.

**Suspeita levantada pelo `--check`, e descartada por medição.** As três configurações
devolveram custo **idêntico**, 11,0 em `VIX_20232`, o que sugeriria que a instância satura em
100 iterações e não discriminaria configurações no racing. Não satura. Medido com a mesma
semente (1234567), 100 iterações, variando a configuração:

| Configuração | FO best | tempo |
|---|---|---|
| `default` (rho = 0,0476) | 19 → **11** | 72 s |
| canto frio, destruição mínima | 19 → **13** | 13 s |
| canto quente, destruição máxima | 19 → **14** | 168 s |

O empate do `--check` é artefato da amostra inicial do irace, que caiu na região central do
espaço. O que separa as configurações é o tamanho da destruição, não o cronograma.

**Efeito colateral quantificado na mesma medição:** o custo por avaliação varia por um
**fator de 13** (13 s a 168 s) entre os extremos do espaço. O orçamento em iterações iguala
iterações, não trabalho. Isso já constava do cabeçalho de `target_runner.py` como
contrapartida qualitativa da mudança de unidade de 2026-09-01; agora tem número, e vai
declarado no texto.

### Precedente bibliográfico para o espaço de busca do irace, e o defeito de domínio que ele revelou (2026-09-02)

**Origem.** Reunião com os professores da UFES. Pedido: avaliar se o **tipo** declarado de
cada parâmetro entregue ao irace (inteiro, real, categórico) é o adequado, tomando como
referência Ribeiro, Kampke e Mauri (2025), DOI 10.59254/sbpo-2025-212456, que sintoniza por
irace um híbrido ILS + SA para o Problema de Tabela-Horário de Jogos da Superliga
Brasileira de Voleibol e publica tipo, intervalo e valor calibrado dos seis parâmetros.

**Decisão 1: o trabalho entra como precedente bibliográfico, não como fonte de critério.**
Adicionado às referências da dissertação e do artigo (`ribeiro:25`), junto com o artigo do
próprio irace (`lopez-ibanez:16`), que ainda não constava de nenhuma das duas bibliografias.
Redação incluída em três lugares:

| Onde | O que |
|---|---|
| `ch2-literatura.tex` | seção "Sintonia automática de parâmetros": o que o trabalho faz, o que dele se reaproveita, e as duas ressalvas |
| `ch4-avaliacao.tex` | seção "Calibração dos parâmetros": o domínio de beta, o precedente e a verificação própria |
| `tabela_horario.tex` | uma frase no parágrafo dos parâmetros padrão do ALNS |

**Por que precedente e não fonte.** O artigo não justifica nenhum dos seis intervalos: a
Seção 5.1 informa que "são definidos os intervalos possíveis" e exibe a tabela, sem análise
de sensibilidade nem medição do que o domínio produz. Citar o intervalo como argumento
("adotamos o intervalo de X") terceiriza uma justificativa que o texto citado não tem. A
forma adotada na redação é **precedente mais verificação própria**: registra-se a
coincidência com a literatura e mede-se, no orçamento desta campanha, o que o domínio faz.

**Decisão 2: os tipos declarados no `parameters.txt` ficam como estão.** Revisão dos nove
parâmetros do espaço: `i` para contagens (`minimo_destroy`, `repair_k_regret`,
`repair_noise_prioridade`), `r` para grandezas contínuas, `r,log` para
`penalidade_nao_alocada`, que atravessa duas ordens de magnitude. Nenhum ajuste necessário.

Duas escolhas do trabalho citado **não** são replicadas, e o motivo vai declarado em
`ch2-literatura.tex`: `N_v` e `T_inicial` estão declarados como **categóricos** sobre grades
finitas, embora sejam grandezas numéricas ordenadas de efeito monotônico. O irace amostra
parâmetro categórico de uma distribuição discreta por nível, sem noção de vizinhança, ao
contrário de real e inteiro, cuja amostragem se concentra em torno das configurações elite
(López-Ibáñez et al., 2016). Declarar grandeza ordenada como categórica descarta a ordem
que o procedimento usaria para refinar o domínio. Se o motivo da grade era cobrir ordens de
magnitude, o recurso correto é escala logarítmica sobre domínio contínuo, que é o que o
projeto já faz em `penalidade_nao_alocada`.

**O que a revisão encontrou de fato, e não era o tipo.** Dois defeitos de **domínio**, com a
mesma causa raiz: `taxa_resfriamento` e `temperatura_minima` estão declaradas em termos
absolutos, enquanto T0 passou a ser derivada da FO em 2026-09-01 e o orçamento por avaliação
é de 100 iterações. Com `T0 = -X f(s0)/ln(0,5)` (`alns.py:1770`), `X = 0,05` e as FO de
referência do treino (VIX_20232 ~15, ALG_20232 ~1400), T0 vale 1,08 e 101. Daí:

- **beta:** completar o declínio até `T_min = 1` em ALG dentro de 100 iterações exige
  `beta <= 0,955`; acima disso (44,5% da amplitude do domínio atual) o SA opera a
  temperatura quase constante. Com `beta = 0,999`, `T_100 = 0,905 T0`.
- **T_min:** o valor 1,0 do domínio é 93% de T0 em VIX e 1% de T0 em ALG. Mantido
  `T_min = 0,05`, o teto de beta que permite completar o declínio é 0,970 em VIX e 0,927 em
  ALG, e o teto conjunto exclui o default do projeto (`taxa_resfriamento = 0,97`).

**Registrado como decisão D9 e fechado no mesmo dia**, com a reparametrização do cronograma
pela razão de declínio. A entrada da D9 está acima, com as alternativas descartadas, os
números e o que foi alterado no código.

**Nota de rastreabilidade.** As decisões de 2026-09-01 (orçamento por iterações, saída de
`selecao_reativa_b`, `selecao_reativa_delta`, `temperatura_inicial_modo` e
`temperatura_inicial` do espaço de busca) estavam documentadas **apenas** nos comentários de
`parameters.txt`, `scenario.txt` e `target_runner.py`. **Lacuna fechada em 2026-09-06** pela
entrada retroativa "Registro retroativo: as decisões de 2026-09-01 e a queda de
`maxExperiments`", que traz as justificativas com os números medidos, na posição cronológica de
01/09.

### Registro retroativo: as decisões de 2026-09-01 e a queda de `maxExperiments` (2026-09-01)

> **Entrada escrita em 2026-09-06**, para fechar a lacuna que a "Nota de rastreabilidade" da
> entrada de 02/09 já reconhecia. Todo número abaixo vem dos comentários de `scenario.txt`,
> `parameters.txt` e `default.txt`, que são a fonte que sobreviveu. Nada foi reconstruído de
> memória, e o que não tem fonte está declarado como tal.

**1. A unidade do orçamento passou de tempo para iterações**, 100 por avaliação, revertendo a
D2. Motivo: com orçamento em tempo, configurações caras executam menos iterações dentro do
mesmo `tempo_max_s`, e a degradação não é uniforme entre configurações, o que enviesa o racing.
Com orçamento em iterações, todas executam o mesmo número de iterações.

A contrapartida foi declarada no mesmo dia e medida depois, em 02/09: o custo por avaliação
varia por um **fator de 13** entre os cantos do espaço, de 13 s a 168 s na `VIX_20232` com a
mesma semente. Orçamento em iterações iguala **iterações**, não **trabalho**.

**2. `selecao_reativa_b` e `selecao_reativa_delta` saíram do espaço de busca.** O recálculo das
probabilidades roda em `iteracao % B == 0`, então são `floor(I/B)` recálculos. Com $I = 100$,
$B = 100$ e 16 operadores de destruição, o mecanismo faz 6,3 amostras por operador mas **um
único recálculo**, na última iteração. Valores menores de $B$ dariam mais recálculos com uma ou
duas amostras por operador, que é ruído amplificado, não adaptação. Não existe $B$ que opere
nesse orçamento com 27 operadores, e não se sintoniza o que não pode operar no orçamento em que
se mede. Os dois ficaram fixados pelos wrappers nos defaults do projeto, 100 e 2,0.

O histórico que motivou a saída: até 31/08 o domínio de $B$ era $(25, 400)$, e o piloto de
25/08 rodou com `tempo_max_s = 10`, ou seja 10 a 16 iterações por avaliação. **Nenhuma das 600
avaliações recalculou nada**, e os valores de $B$ nas cinco elites, de 45 a 381, eram ruído
puro. O `selecao_reativa_delta` voltou ao espaço em 04/09, quando o orçamento subiu para 200
iterações; o $B$ segue fora.

**3. `temperatura_inicial_modo` e `temperatura_inicial` saíram, com o modo fixado em `auto`.**
O modo `fixo` usa $T_0$ literal, e as duas instâncias de treino têm função objetivo inicial
separadas por quase duas ordens de grandeza: medido com `fo_gulosa_cpp` sob o protocolo do
`target_runner`, $f(s_0)$ vale 19 na `VIX_20232` e 1790 na `ALG_20232`, um fator de 94. Como o
critério de aceitação é $P = \exp(-\Delta/T)$ e $\Delta$ escala com a função objetivo, no
domínio antigo de $(0{,}5;\ 50)$ o valor 50 é mais de três vezes a função objetivo inteira da
`VIX` (aceita qualquer piora, o SA vira passeio aleatório) e 0,5 é 0,036% da da `ALG` (rejeita
quase tudo, o SA vira busca gulosa). **Não existe valor único naquele domínio que sirva às
duas.** O modo `auto` deriva $T_0 = -X f(s_0)/\ln(0{,}5)$ e resolve por construção: os $T_0$
efetivos medidos são 1,3706 e 129,12.

Ganho secundário: sem condicional no espaço, `fracao_piora_inicial` passou a ser exercitada em
**todas** as avaliações, e não em cerca de metade. Era, junto com `temperatura_inicial`, o
parâmetro pior amostrado do espaço.

**O que se perdeu, e vale declarar:** o modo `fixo` era a via clássica do SA e serviria como
controle experimental. Como as duas instâncias diferem por 94x, esse controle nunca teria
chance no racing; se o resultado for necessário na dissertação, ele sai de uma comparação
própria, com orçamento igual, não do racing.

**Efeito na contagem:** o espaço caiu de 13 para **9 parâmetros**, e o piso da regra de bolso
de 200 por parâmetro caiu de 2600 para 1800 avaliações. Nenhum parâmetro condicional restou.

**4. `maxExperiments` caiu de 3600 para 1200, em duas etapas no mesmo dia**, e esta é a segunda
lacuna que a entrada fecha. A cadeia, com o custo por avaliação em cada ponto:

| Etapa | `maxExperiments` | Custo por avaliação | Parede-alvo | Base do número |
|---|---|---|---|---|
| até 31/08 | 3600 | 65 s estimado | 16,3 h com `parallel = 4` | estimativa que nunca se confirmou |
| 01/09, manhã | 1700 | 70 s, sendo 10 s de overhead medido no piloto de 25/08 | 6 h com `parallel = 6` | overhead medido, tempo por iteração estimado |
| 01/09, 07:50 | 1200 | ~200 s | 12 h | `--check` da campanha na `VIX_20232`: 305,987 s, 317,717 s e 199,248 s, ou ~2,7 s por iteração |

A correção das 07:50 é o ponto que merece registro: a estimativa anterior **errava por um fator
de três**, porque vinha do `bin/medir_paralelismo.py` rodado só na `ALG_20232`, onde a iteração
custa cerca de 1,0 s com 6 processos. O `--check` na `VIX_20232` mediu 2,7 s por iteração.

**Por que a instância menor é a mais lenta**, e isso vale para dimensionar qualquer campanha
futura: a `ALG_20232` tem 94 aulas e **só o turno noturno**; a `VIX_20232` tem 65 aulas mas
turno matutino **e** noturno. Mais turnos significam mais períodos no domínio de cada aula,
mais posições candidatas por inserção, e o reparo é onde vai 98,5% do tempo da iteração. **O
que pesa é o tamanho do domínio, não o número de aulas.** Medir custo em uma instância só não
serve para dimensionar campanha.

A escolha de 12 h com 1200 em vez de 6 h com cerca de 520 foi deliberada: com 520 experimentos
seriam 47 por parâmetro, e o racing eliminaria candidata boa por falta de replicação. 1200 dá
109 por parâmetro, ainda abaixo dos 200 da regra de bolso, e isso foi declarado. Em 03/09
`maxExperiments` subiu para 2400, com o orçamento por avaliação em 200 iterações.

**5. A decisão D4, "onde executar as rodadas", registrada agora pelo que vigora.** O
`decisoes.md` classifica a D4 como **não localizada**: o tema aparece apenas na lista em prosa
da versão de 26/08 do `decisoes_abertas.md`, e o mais próximo de um registro é o rótulo
"(máquina do usuário, Windows)" no bloco 1 da ordem de execução daquela versão. **A data exata
não é atestável**, é 25 ou 26/08.

O que vigora, e é o ambiente declarado do experimento: as rodadas executam na máquina Windows
do autor, processador Intel Core i5-1334U, 16 GB de RAM, Windows 11 e Python 3.11, com
`parallel = 6` e `PYTHONHASHSEED = 0`. A consequência metodológica está registrada em outras
entradas e se repete aqui porque é a razão de a decisão importar: toda medição de tempo do
projeto é válida **para esse ambiente**, e a comparação de configurações exige mesmo hardware,
o que essa decisão garante ao custo de não haver execução em cluster nem paralelismo além de 6
processos.

**Regra que fica**, e que a D9 já seguiu: a entrada que fecha uma decisão leva o identificador
no título. Custa quatro caracteres e evita esta reconstrução.

### Migração do cenário para o irace 4.x, e cinco defeitos que ela revelou (2026-08-26)

**Contexto.** O cenário do irace foi escrito para a série 3.x e nunca havia sido lido pelo
R: o `smoke_test.py` cobre o encanamento Python, não a leitura do cenário. Ao instalar
**irace 4.4.3 sobre R 4.6.1** e rodar `--check`, apareceram cinco defeitos em sequência.
Nenhum deles era detectável do lado do Python, e **três abortariam a campanha de 16 h**.

| # | Sintoma no `--check` | Causa | Correção |
|---|---|---|---|
| 1 | `unknown variables: digits, forbiddenFile` | as duas opções saíram do `scenario.txt` na v4.0 | `digits` foi para a seção `[global]` e as restrições para `[forbidden]`, ambas dentro do `parameters.txt` |
| 2 | `Expected '\|' before condition ... ',log'` | na v4 a escala log é do **tipo**, não do domínio | `r,log (100, 10000)` em vez de `r (100, 10000, log)`; as três linhas idênticas em `_futuro/alns_sbpo/parameters.txt` também |
| 3 | `execution directory 'execDir' does not exist` | o `execDir` do cenário é resolvido a partir do diretório **do arquivo de cenário**, não do diretório de trabalho | os launchers passam `--exec-dir` sempre |
| 4 | `cannot create 'logFile'` | o `logFile` é resolvido relativo ao `execDir`, então passar o caminho completo o duplica | `--log-file irace.Rdata`, só o nome |
| 5 | `token inesperado (esperava --switch): '1001'` | `parse_known_args` empurra o primeiro posicional para `extras` quando um switch desconhecido antecede o bloco posicional | as duas chaves fixas foram para **depois** de `"$@"` / `%*` nos wrappers |

O defeito 4 existia **igual** no `run_irace.sh`, que passava `"${EXECDIR}/irace.Rdata"`. A
campanha real teria abortado na largada.

**Correção de uma avaliação minha.** Eu havia classificado o risco da incompatibilidade
3.x para 4.x como baixo, com o argumento de que o `smoke_test.py` cobria o caminho. Cinco
defeitos depois, o argumento estava errado no mérito: o smoke test cobre o wrapper e o
solver, e a leitura do cenário pelo R era justamente o trecho não exercitado. Fica a regra:
**mudança de versão maior de dependência externa não tem risco estimado, tem risco
medido**, e a medição é rodar `--check`.

**`targetRunnerRetries = 2`.** Uma avaliação que falhe por motivo transitório (lock de
arquivo no Windows, processo morto pelo SO) não deve derrubar campanha de 16 h. Com o
default 0, o irace aborta na primeira falha. O nome da opção foi confirmado na saída do
`--check`, não suposto.

**Custo medido, e o orçamento revisto.** 65 s por avaliação com `tempo_max_s = 60`, medido
no Windows do experimento (os 5 s de folga são carga da instância mais escrita do JSON).
Logo `3600 × 65 s = 65 h` de CPU e **~16,3 h de parede** com `parallel = 4`, não as 15 h
que o cenário declarava. O comentário de orçamento do `scenario.txt` também justificava os
3600 experimentos por **18** parâmetros, número anterior à redução para 13; foi reescrito.
Mantivemos 3600 (piso da regra prática é `200 × 13 = 2600`): 277 experimentos por parâmetro
em vez de 200 custa 1000 avaliações e evita eliminar candidata boa por falta de replicação.

**`run_irace.ps1`.** Equivalente PowerShell do launcher, para a máquina do experimento, que
é Windows. Diferenças todas por causa do sistema: `TT_PYTHON = python` (o `python3` do
Windows é o stub da Microsoft Store), `target-runner.bat` em vez do wrapper bash, e o irace
chamado por `Rscript -e "irace_cmdline(...)"` porque o executável `irace` não entra no PATH
no Windows. Tem também `-MaxExperiments`, que sobrepõe o `maxExperiments` **por linha de
comando**: editar o `scenario.txt` para um piloto e esquecer de reverter é como se roda a
campanha final com orçamento de piloto sem perceber.

**Resolução do `Rscript` independente de PATH.** O instalador do R no Windows não adiciona
`R-x.y.z\bin` ao PATH, e alterar o PATH de usuário **não afeta terminal já aberto**: o
VSCode captura o ambiente ao iniciar e repassa aos terminais filhos, então terminal novo em
janela antiga continua sem ver o R. Diagnosticado na prática, com o PATH de usuário já
gravado corretamente e o `Rscript` ainda irreconhecível. O launcher passou a resolver o
caminho por conta própria, com precedência `TT_RSCRIPT` > PATH > instalações padrão (versão
mais nova primeiro, ordenada por número e não alfabeticamente, senão `R-4.10.0` perderia de
`R-4.6.1`). Ganho colateral que motivou preferir isso a só arrumar o PATH: **o caminho
resolvido vai para o manifesto**, então o registro passa a dizer qual R rodou a campanha,
o que hoje era lacuna quando há mais de uma instalação.

**Dois defeitos a mais, achados na mesma revisão.** (a) O modo `--check` do `run_irace.sh`
chamava `irace --scenario ... --check` sem `--exec-dir`, `--log-file` nem `--target-runner`,
ou seja, falharia com o mesmo erro 3 da tabela; (b) a invocação principal do `.sh` também
não passava `--target-runner`, dependendo do que o `scenario.txt` declara. Ambas corrigidas,
com `TT_TARGET_RUNNER` como escape e verificação de existência do wrapper antes de chamar o
R.

**Estado.** `--check` passa (`Check successful`). Falta rodar o piloto.

---

### Harness de sensibilidade, teste de ponta a ponta e suíte de volta ao verde (2026-08-26)

**1. `repair_ops_ativos` no `alns_search`.** Parâmetro novo, simétrico ao
`destroy_ops_ativos` que já existia, com a mesma validação de nomes e a mesma
semântica: `None` = todos os reparos, lista = subconjunto. Existe para permitir a
remoção um-a-um dos reparos na análise de sensibilidade. `None` é o default, então
**nenhum comportamento mudou**: a regressão bit-a-bit do ALNS na `toy_UFES` sob
`PYTHONHASHSEED=0` continua idêntica. Como o adaptador em `solver/base.py` usa
`_filtrar_params(alns_search, params)`, a chave passou a ser aceita automaticamente pela
via de configuração, sem tocar no `PARAMETROS_ALNS`.

**2. `scripts/sensibilidade_operadores.py`.** Roda o ALNS de produção em 1 + 16 + 11 = 28
configurações: a linha de base e cada portfólio menos um operador. Substitui a análise
arquivada em `legacy/analise_sensibilidade/`, que rodava sobre o `alns_kiefer`, uma
implementação paralela e não a de produção.

Decisões embutidas no script:

- **Comparação pareada.** A linha de base e cada configuração reduzida compartilham o par
  (instância, semente). O efeito de remover um operador é a diferença de custo **dentro do
  mesmo par**, não a diferença entre médias de amostras independentes. Delta positivo
  significa que remover o operador piorou a solução, ou seja, que ele contribui.
- **Mesma função de custo do tuning:** `FO + 1e6 × não alocadas`, e `1e12` se violar hard.
  As constantes são as de `tuning/irace/target_runner.py`, com comentário avisando que
  divergir faz sensibilidade e tuning ranquearem por funções diferentes.
- **Dois modos.** `--modo triagem`: 60 s, 3 sementes, **só as 2 instâncias de treino**.
  `--modo definitiva`: 300 s, 5 sementes, as 4 instâncias. A triagem usa só o treino porque
  ela *altera o algoritmo*; a definitiva mede um algoritmo já fechado.
- **Manifesto por execução** com commit, host, plataforma, Python, sementes e orçamento, no
  mesmo espírito do `run_irace.sh`. Saídas em
  `outputs/analises/sensibilidade/<carimbo>_<modo>/`: `rodadas.csv` (uma linha por rodada)
  e `resumo.csv` (uma linha por operador).
- Uma rodada que estoure exceção é registrada e **não derruba a campanha**.

Validado com um smoke test na `toy_UFES` (1 semente, 0,6 s por rodada, 2 processos):
28 rodadas, os dois CSVs escritos, estatística pareada calculada. Os números de um smoke
test desse porte não têm significado, e o próprio relatório deixa isso evidente.

**3. `tests/test_pipeline_e2e.py`.** Quatro testes que exercitam `run_instance` de ponta a
ponta na `toy_UFES`, com ALNS desligado e saídas em diretório temporário: o pipeline
completa, o JSON de run é escrito, os quatro construtivos produzem solução viável e a FO do
`fo_gulosa_cpp` em v3 é 6,0. É o teste que faltava: os que existiam exercitavam os
componentes e passavam todos, enquanto o orquestrador estava quebrado desde 21/07.

**4. A suíte estava vermelha, e não era por causa disso.**
`test_parser.py::test_parse_instancia[CC_20262.txt]` falhava no assert
`problema.salas or problema.laboratorios`, porque a instância não tem nem sala nem
laboratório. A falha existe desde que a `CC_20262` entrou no repositório, em 03/08. Uma
suíte vermelha por um dado que a coordenação ainda não forneceu treina a equipe a ignorar
falha de teste, que é como o `NameError` de julho passou cinco semanas invisível.

Correção: a parametrização passou a marcar instâncias sabidamente incompletas com
`xfail(strict=False)`, num dicionário `INCOMPLETAS` que registra o **motivo** de cada uma.
No dia em que a `CC_20262` for regenerada, o pytest reporta `XPASS`, que é o aviso de que a
marca pode sair. Resultado atual: **27 passed, 1 xfailed**.

---

### Pipeline destravado: `NameError` que abortava toda execução (2026-08-25)

**Defeito.** Toda chamada de `run_instance` abortava no fim, ao montar o dicionário
`summary`, com `NameError: name 'path_xlsx' is not defined`
(`timetable/experiments/runner.py:981`).

**Causa.** O commit `e3ec4de` (2026-07-21, "refactor(export): remove exportadores
Excel/PDF nao consumidos") removeu a definição da variável e deixou a referência.
Confirmado por `git log -S "path_xlsx" -- timetable/experiments/runner.py`.

**Impacto, medido e não estimado.** O log mais recente em `outputs/logs/runs/` era de
**2026-07-16**, cinco dias antes do commit. Nenhuma execução completou entre 21/07 e
25/08: as exportações eram gravadas, o trabalho era feito, e o processo morria antes de
escrever o JSON de run, encerrando com código de erro. Numa execução multi-instância a
primeira instância derrubava a corrida inteira.

**Correção.** Três linhas: `path_xlsx: Optional[Path] = None` antes do bloco de
exportação, atribuição após exportar o melhor construtivo, e guarda no `summary`. Validado
com `python -m timetable.cli data/instances/toy_UFES.ctt --alns-variante nenhum --seed 42`:
roda ponta a ponta, FO 26,0 / 45,0 / 6,0 / 18,0 em v3, e o JSON volta a ser escrito.

**Lacuna que permitiu o silêncio.** A suíte `tests/` não tem teste de ponta a ponta de
`run_instance`. O teste mais barato imaginável, rodar a `toy_UFES` e verificar que o JSON
existe, teria pego isso em 21/07. Registrado como pendência ALTA.

---

### Aritmética das estimativas corrigida: o experimento roda sobre 4 instâncias (2026-08-26)

**Correção.** As estimativas de custo registradas nas decisões D1 e D8 falavam em "5
instâncias", contando a `toy_UFES`. Ela é resolvida trivialmente (FO ótima 5,0 em segundos)
e serve **apenas ao smoke test**, então não entra em campanha nem na análise de
sensibilidade. O experimento
roda sobre **4 instâncias reais**: `ALG_20232` e `VIX_20232` no treino, `ALG_20241` e
`VIX_20241` no teste.

**Instâncias fora do experimento, com o motivo medido:**

| Instância | Aulas | Alocadas | Situação |
|---|---|---|---|
| `CC_20262` | 76 | **0** | seções `SALAS:` e `LABS:` contêm apenas comentários `PENDENTE UFES`. Sem sala, nada é alocável. Depende de a coordenação informar as salas. |
| `ALG_20261` | 91 | **90** | inviável para o pipeline: 1e12 em 3 sementes de 20 min. Ver entrada dedicada. |

Ambas medidas em 2026-08-26, semente 42, formulação v3.

**Números corrigidos:**

| Etapa | Antes (5 instâncias) | Agora | Parede @4 |
|---|---|---|---|
| Triagem de sensibilidade (60 s, 3 sementes) | 420 rodadas | **168** (só as 2 de treino) | 0,7 h |
| Análise de sensibilidade definitiva (5 min, 5 sementes) | 700 rodadas | **560** (as 4) | 11,7 h |
| Validação de transferência (20 min, 10 sementes) | 3 instâncias de teste | **2** | 3,3 h |

**Ponto metodológico que apareceu junto.** A **triagem de sensibilidade** usa apenas as 2
instâncias de **treino**, e não as 4. A razão: a triagem *altera o algoritmo*, removendo
operadores. Decidir essa remoção olhando o desempenho nas instâncias de teste faria o
conjunto de teste influenciar o desenho do método, que é a mesma contaminação que a regra
"instâncias do tuning não entram na avaliação final" existe para evitar. A análise de
sensibilidade definitiva é diferente: ela **mede** um algoritmo já fechado e é reportada
por instância, então cobre as 4.

---

### `ALG_20261` retirada do conjunto de teste por inviabilidade medida (2026-08-26)

**Decisão.** `ALG_20261` sai do `test.txt`, como se fez com `CC_20262`. O conjunto de teste
fica com `VIX_20241` e `ALG_20241`, uma instância por campus.

**Evidência.** Caracterização feita em 2026-08-25, semente 42: dos 4 construtivos, três
param em 90 das 91 aulas e o `fo_elite` em 89. A aula que falha é sempre a mesma,
`REDESCOMP#2`, com motivo `RFt3 Recurso ocupado: lab1/lab3 no período (2,4)`. A explosão,
com profundidade ilimitada, não resolve. Em 2026-08-26 o ALNS foi executado com o orçamento
final de **20 min em três sementes** (42, 7 e 123), na máquina do autor: as três devolveram
custo **1e12**, ou seja restrição rígida violada. A semente 42 encerrou em 694 s, antes do
teto, por estagnação (`max_iters_sem_melhoria`).

**Por que isso inviabiliza o uso como instância de teste.** O `target_runner` devolve 1e12
quando a solução final viola hard. Com todas as configurações empatando no teto, a
instância não discrimina nada e ainda desloca a média do conjunto de teste. É o mesmo
critério que excluiu a `CC_20262`.

**Diagnóstico estrutural: o problema está no dado.** O turno noturno tem 10 períodos
(horários 4 e 5, cinco dias). Contando sobre `data/instances/ALG_20261.txt`:

| Recurso ou currículo | Demanda | Oferta | Ocupação |
|---|---|---|---|
| Currículo SI_2 | 10 aulas | 10 períodos | **100%** |
| Currículo SI_4 | 10 aulas | 10 períodos | **100%** |
| Currículo SI_6 | 10 aulas | 10 períodos | **100%** |
| Laboratórios com capacidade ≥ 40 (`lab1`, `lab3`) | 18 aulas noturnas | 20 slots | 90% |
| Sala com capacidade ≥ 70 (`S4`), demanda só do SI_2 | 8 aulas | 10 períodos | 80% |

Três currículos saturam **100%** dos períodos do turno: os alunos teriam aula em todos os
horários de todos os dias, sem uma única janela. Isso é implausível para uma grade real e
aponta para o noturno estar modelado com horários de menos, não para uma limitação do
solver. Some-se a isso que `PROG1MAT`, que exige laboratório para 40 alunos, está fixada em
(2,4) e (4,4), consumindo um dos dois laboratórios grandes justamente no período em que o
`REDESCOMP#2` falha.

**Perguntas a levar à coordenação, antes de qualquer tentativa de reativar a instância:**
(1) o turno noturno tem mesmo apenas 2 horários por dia? (2) `REDESCOMP` tem mesmo 40
alunos, ou caberia em `lab2` (30), o que soltaria a restrição mais apertada? (3) as aulas
fixas de `PROG1MAT` em (2,4) e (4,4) são imutáveis?

**Precedente.** É a terceira instância em que uma falha sistemática de alocação se revelou
inconsistência no dado, e não limitação do método: `VIX_20232`, `VIX_20241` (corrigidas em
julho) e agora `ALG_20261`. O padrão vale como observação metodológica na dissertação.

**Consequência sobre D7.** Com o teste em 2 instâncias, a decisão de reportar por instância
e adiar o teste agregado, tomada em 26/08, fica ainda mais necessária.

---

### Reporte do confronto final: descritivo agora, teste agregado adiado (2026-08-26)

**Decisão.** A campanha roda no cronograma atual. A tabela final da dissertação reporta,
**por instância**: média, desvio, melhor, pior sobre as sementes, e gap para o melhor valor
conhecido. O **teste de significância agregado** entre instâncias fica adiado para quando
houver mais instâncias reais de teste, e isso é declarado no texto como trabalho futuro.

**Por quê.** O conjunto de teste tinha 3 instâncias quando esta decisão foi tomada, e
ficou com **2** horas depois, quando a `ALG_20261` se mostrou inviável (entrada acima). Um
teste de Friedman com 2 ou 3 blocos tem poder baixo e o p-valor é frágil. Adiar o teste é
mais honesto do que publicá-lo fraco, e adiar **o teste** não é adiar **o trabalho**: a
campanha e o reporte descritivo seguem normalmente. A retirada da `ALG_20261` só reforça a
decisão.

**O que isso NÃO afeta.** O `testType = "friedman"` do `scenario.txt` governa o **racing**,
onde os blocos são os 12 pares (instância, semente) do treino e há amostra suficiente. A
decisão acima é sobre a tabela final, que é outra coisa.

**Alternativa considerada e descartada.** Segurar a campanha até existirem mais instâncias
reais. Descartada porque a `CC_20262` depende de a coordenação da UFES responder sobre as
seções `SALAS:`/`LABS:` vazias, pendência aberta desde 13/08 e sem prazo, e a `ALG_20261`
pode ser inviável. Amarrar o cronograma a um evento de terceiros sem data custaria mais do
que o rigor adicional entregaria.

**Compromisso registrado.** Quando o conjunto de teste crescer, aplicar Friedman com
pós-teste sobre as instâncias, ou Wilcoxon pareado sobre as sementes dentro de cada
instância, o que a amostra sustentar.

---

### Instâncias de treino: limitação aceita, e uma afirmação falsa corrigida (2026-08-26)

**Decisão.** O treino do irace fica com as **2 instâncias reais** de 2023/2
(`ALG_20232`, `VIX_20232`), repetidas 6 vezes. Nenhuma instância nova será construída para
a campanha. A limitação vai declarada na dissertação.

**Por quê.** As duas alternativas custam mais do que parecia, e uma delas se apoiava numa
premissa falsa.

**A premissa falsa.** O `README.md` do irace e o `train.txt` afirmavam que "o `parser_ctt`
já lê as instâncias `comp01..comp21` do ITC-2007". **É falso**, verificado lendo
`timetable/parsing/parser_ctt.py`: o parser reconhece apenas as seções do formato
COMP-UFES (`CURSOS:`, `SALAS:`, `LABS:`, `TURNOS:`, `CURRICULA:`, `AULAS_FIXAS:`,
`INDISPONIBILIDADES:`, `PESOS:`). O CB-CTT do ITC-2007 usa `COURSES:`, `ROOMS:`,
`CURRICULA:`, `UNAVAILABILITY_CONSTRAINTS:` e `END.`, e não tem laboratório, turno, aula
fixa nem pesos por campus. Os dois arquivos foram corrigidos. O
`docs/roteiro_dissertacao.md` já tratava o assunto corretamente, listando o mapeamento como
custo.

**Por que o ITC não entra, além do conversor.** As quatro softs do CB-CTT (capacidade de
sala, dias mínimos de trabalho, compactação de currículo, estabilidade de sala) não são as
seis do COMP-UFES. Sintonizar sobre as softs do ITC é sintonizar para outra função
objetivo; aplicar as softs do COMP-UFES a instâncias sem turno e sem laboratório produz
um objeto que não corresponde a nenhum dos dois problemas. O ITC continua fazendo sentido
como **validação externa** ao fim do trabalho, com os operadores genéricos, conforme já
registrado no roteiro, mas não como conjunto de treino da sintonia.

**Por que as sintéticas também não.** Exigiria escrever um gerador paramétrico. O
`scripts/gerar_instancia_cc_20262.py` constrói **uma** instância a partir de dados reais da
UFES, não é um gerador. Some a isso a objeção previsível de sintonizar em instâncias
geradas pelo próprio autor.

**O que compensa a limitação, e deve ser dito junto com ela.** A separação treino/teste é
**temporal**: sintoniza em 2023/2, um par por campus, e mede em 2024/1 e 2026/1. Isso já é
uma afirmação de generalização, e é a que se sustenta com dado real. O que **não** se pode
afirmar é generalização entre instâncias arbitrárias, e o texto não deve sugerir isso.

---

### Orçamento de tuning fixado em 60 s, com validação de transferência (2026-08-26)

**Decisão.** A campanha do irace roda com `tempo_max_s = 60` por avaliação, que já é o
default do `target-runner`. O `maxExperiments` **permanece em 3600**. O orçamento final da
avaliação continua em até 20 min por rodada.

**Custo.** 3600 × 60 s = 60 h de CPU, 15 h de parede com `parallel = 4`. As alternativas
eram 300 s (75 h de parede) e 1200 s (300 h, 12,5 dias), ambas inviáveis para uma campanha
que ainda vai ser repetida se algo estiver errado.

**Por que manter 3600 e não 2600.** Com 13 parâmetros a regra de bolso 200 × parâmetros
daria 2600 avaliações. A regra é um piso, não um teto: as 1000 avaliações extras custam
4 h de parede e dão mais material ao racing. Não há razão para cortar.

**O risco assumido, e como ele será medido.** `taxa_resfriamento` e `temperatura_minima`
são acopladas ao orçamento: a 60 s a busca executa poucas centenas de iterações nas
instâncias grandes, e a taxa ótima nesse regime não é necessariamente a de 20 min, onde
cabem milhares. Isso não se resolve por argumento, se mede. Protocolo: ao fim da campanha,
comparar `default` × `sintonizado` **no orçamento final de 20 min**, com 10 sementes, por
Wilcoxon pareado, sobre o conjunto de teste (2 instâncias: 40 rodadas, 13,3 h de CPU, 3,3 h
de parede em 4 processos). Se o sintonizado não vencer, o resultado é
reportável e informativo: significa que os parâmetros ótimos dependem do orçamento, o que é
uma observação legítima sobre o método e não um fracasso da campanha.

**Dependência.** O conjunto sobre o qual essa validação roda depende de D5 e D6, ainda em
aberto (composição do treino e destino da `ALG_20261`).

---

### Orçamento contado em tempo, com iterações registradas (2026-08-26)

**Decisão.** O orçamento por avaliação é contado em **tempo** (`tempo_max_s`), tanto na
campanha do irace quanto na avaliação final. O número de iterações passa a ser **medido e
registrado**, não controlado.

**Por quê.** Dois argumentos decidiram, e um deles contraria a recomendação anterior desta
mesma sessão, registrada em `docs/decisoes_abertas_2026-08-25.md`.

1. **Orçamento por iterações favorece configuração cara.** Os parâmetros sintonizados
   mudam o custo de cada iteração: `repair_k_regret = 8` avalia mais posições que
   `= 2`, e `fracao_destroy = 0,40` destrói e reinsere mais aulas que `= 0,05`. Com
   orçamento em iterações, essas configurações ganham mais tempo de CPU de graça, e o
   irace passa a premiar quem gasta mais por movimento. Com orçamento em tempo, quem é
   lento por iteração executa menos iterações e é penalizado, que é o comportamento
   correto para um solver que vai rodar em prazo fixo.
2. **A taxa de iterações varia demais entre instâncias para um valor único fazer
   sentido.** Medido nesta sessão, na mesma VM: `toy_UFES` executa 214 iterações em
   5,09 s (42,0 it/s) e `ALG_20261` executa 74 iterações em 30 s (2,5 it/s), uma razão de
   cerca de 17×. Um `iters` fixo daria orçamentos efetivos incomparáveis entre instâncias.

**O que a decisão custa, e como fica coberto.** Tempo não é reprodutível entre máquinas, e
com `parallel = 4` a contenção de CPU adiciona ruído. Mitigação adotada: rodar a campanha
inteira no mesmo hardware, com a máquina ociosa, e declarar o ambiente no `manifesto.txt`
que o `run_irace.sh` já grava (host, commit, versões). O ruído restante é variância, não
viés sistemático a favor de nenhuma configuração.

**Mudança de código.** O `summary` de `timetable/experiments/runner.py` ganhou o bloco
`"alns"`, com `iteracoes`, `aceitos`, `melhorias_best`, `tempo_s` e `iters_por_s` por par
(variante, construtivo). Antes esses números só apareciam no console e se perdiam.
Registrá-los é o que permite reportar na dissertação quantas iterações cabem no orçamento
em cada instância, que é a informação que o leitor precisa para reproduzir o experimento em
outro hardware. Validado em `toy_UFES` com `tempo_max_s = 5`: 214 iterações, 140 aceitos,
FO 6,0 → 5,0, que é o ótimo conhecido da instância.

---

### Artigo A3 reduzido à formulação V3 de janelas (2026-08-25)

**Decisão.** O artigo `Artigo_SBPO2026_LaTeX/tabela_horario.tex` passa a reportar
**somente a V3**. A tabela que comparava V1, V2 e V3 por construtivo e instância foi
removida, e a seção de janelas passou a sustentar a escolha por argumento semântico.

**Por quê.** As variantes V1 e V2 foram arquivadas em `legacy/evaluation_janelas/` em
julho, por decisão com o orientador, e a produção roda só com a V3. Manter uma tabela
empírica das três exigiria reativá-las, o que reabriria a porta para alguém rodar
experimento com V1 sem perceber. Entre preservar a evidência empírica e preservar a
coerência entre texto e código, optou-se pela segunda.

**Custo assumido, a declarar se questionado:** a escolha da V3 passa a se apoiar apenas
no argumento semântico, que é o de não penalizar o isolamento inevitável do dia de aula
única, e no contraste conceitual com V1, que confunde bloco compacto com aula solta ao
medir apenas o vão. Os números da comparação empírica das três variantes continuam
registrados neste arquivo, na entrada "Janelas do professor: variantes V1, V2, V3", e a
tabela pode ser reconstruída se a banca pedir.

**Números regerados** (semente 42, formulação V3, ALNS desligado, todas as instâncias
numa única execução):

| Instância | C1 | C2 | C3 | C4 | alocadas | hard_ok |
|---|---|---|---|---|---|---|
| ALG_20232 | 15775 | 14415 | **1635** | 2945 | 94/94 | sim |
| ALG_20241 | 21785 | 14975 | **400** | 1615 | 79/79 | sim |
| VIX_20232 | 63 | 105 | **18** | 77 | 65/65 | sim |
| VIX_20241 | 57 | 141 | **22** | 92 | 79/79 | sim |
| toy_UFES | 26 | 45 | **6** | 18 | 16/16 | sim |

C3 = `fo_gulosa_cpp` domina em todas. Reduções sobre o C1: 89,6% (ALG_20232), 98,2%
(ALG_20241), 71,4% (VIX_20232), 61,4% (VIX_20241) e 76,9% (toy_UFES).

**As cinco instâncias agora são resolvidas integralmente.** A tabela de completude
passou de "3 de 5" para "5 de 5", e o parágrafo que atribuía a falha das VIX a uma
característica estrutural foi reescrito: o texto agora relata o diagnóstico real, oito
choques por artefato de modelagem e dois por erro de dado, e extrai dele o ponto
metodológico de que falha sistemática de alocação em instância real é hipótese de
inconsistência no dado antes de ser evidência de limitação do método.

**Ambiente da medição.** Processador Intel Core i5-1334U, VM Linux com 2 vCPU e 3 GB de
RAM, Python 3.10.12. FO e completude são determinísticas com semente fixa e independem
do ambiente; apenas a coluna de tempo depende. O parágrafo de ambiente do artigo foi
atualizado para descrever o que de fato foi medido, e há um comentário no `.tex`
explicando como voltar ao ambiente Windows declarado antes, reexecutando e trocando
somente a coluna de tempo.

---

### Espaço de busca do irace: features desligadas saem do tuning (2026-08-25)

**Decisão.** Os 5 parâmetros que ativavam o **limite de destruição decrescente**
(`destroy_limit_decrescente`, `destroy_pct_inicial`, `destroy_delta`) e a
**penalidade adaptativa** (`penalidade_adaptativa`, `penalidade_alpha`) saíram do
`parameters.txt`. Os dois interruptores passaram a ser fixados em 0 pelo
`target-runner` e pelo `target-runner.bat`, como já se fazia com
`selecao_operador`. Espaço de busca: **18 → 13 parâmetros**.

**Por quê.** A versão-base declara desligadas as features adaptativas de Kiefer
et al. (2017) que não constam do pseudocódigo de referência, e nomeia quatro:
reheat, taxa de resfriamento adaptativa, limite de destruição decrescente e
penalidade adaptativa (`docs/PENDENCIAS.md` §4; entrada do A2 neste arquivo). As
duas primeiras já estavam fora do espaço de busca; as duas últimas continuavam
dentro. Com isso, o irace podia devolver `destroy_limit_decrescente = 1` ou
`penalidade_adaptativa = 1` e a configuração vencedora **não seria o algoritmo
descrito nos pseudocódigos A1/A2**: o tamanho da destruição passaria a decair ao
longo da busca em vez de ser a fração fixa arredondada, ou a penalidade por aula
não alocada passaria a crescer a cada iteração, mudando a função de aceitação. A
dissertação reportaria resultado de um método que o texto não descreve. É o mesmo
argumento que tirou o mecanismo de seleção do espaço: o irace sintoniza os
parâmetros de um algoritmo fixo, não decide qual algoritmo.

**Efeitos colaterais bem-vindos.** (1) `fracao_destroy` e
`penalidade_nao_alocada` deixaram de ser condicionais e passaram a ser
sintonizadas em todas as avaliações, o que aumenta a informação por experimento:
das 13, só o par do ramo da temperatura inicial é condicional, então cada
avaliação exercita 12 parâmetros. (2) A regra de bolso 200 × parâmetros cai de
3.600 para 2.600 avaliações. O `maxExperiments` **não** foi alterado: o valor
definitivo depende da decisão de orçamento, ainda aberta.

**O que NÃO se perdeu.** As duas features seguem implementadas e testadas. Podem
virar experimento próprio na etapa de melhorias, comparadas contra a versão-base
sob orçamento igual: a mesma decisão já tomada para o reheat e para o
resfriamento adaptativo. Reativá-las no tuning exige reativá-las antes no
pseudocódigo e no texto.

**Limpeza obrigatória que veio junto.** O `forbidden.txt` continha duas
expressões R citando `peso_minimo`, `reaction_factor`, `reheat_ativo`,
`reheat_iters` e `tamanho_segmento`, todos removidos do espaço em 12/08. O irace
avalia essas expressões contra a configuração amostrada, então nome inexistente
vira erro em R: a campanha teria falhado no `--check`. Sobrou a única regra cujos
dois parâmetros seguem ativos, `(minimo_destroy > 8) & (fracao_destroy < 0.10)`,
com o comentário corrigido (dizia "toy_UFES tem ~40 aulas"; são 16).

**Defeito de argparse encontrado na validação.** Passar os dois switches fixos
*antes* do bloco de posicionais faz o `parse_known_args` do `target_runner.py`
jogar o primeiro posicional em `extras`, com o erro
`token inesperado (esperava --switch): '1001'`. Os switches fixos vão depois de
`"$@"` / `%*`, e assim a fixação também tem a última palavra sobre qualquer valor
que o irace envie. Registrado em comentário no próprio wrapper.

**Validação.** `python tuning/irace/bin/smoke_test.py --tempo-max-s 3 -n 4`:
13 parâmetros lidos com sintaxe OK, `default.txt` coerente, 4/4 avaliações
bem-sucedidas com 12 switches ativos por configuração. Falta a validação do lado
do R: `run_irace.sh alns_proposto --check`.

---

### Conjuntos de treino e teste do irace: separação temporal (2026-08-25)

**Decisão.** `train.txt` passa a ter **ALG_20232 e VIX_20232** (6 repetições cada,
12 pares instância-semente). `ALG_20241` saiu do treino e foi para o `test.txt`,
que passa a ter **VIX_20241, ALG_20241 e ALG_20261**.

**Por quê.** O treino anterior tinha as três instâncias de 2023/2 e 2024/1
misturadas, e o teste tinha duas. A nova divisão é **temporal**: sintoniza-se em
2023/2, um par por campus (Alegre e Vitória), e mede-se em semestres posteriores
(2024/1 e 2026/1). Isso é uma afirmação de generalização mais forte e mais fácil
de defender do que um sorteio arbitrário de instâncias, e leva o conjunto de
teste de 2 para 3 instâncias.

**Contrapartida.** O treino cai de 18 para 12 pares. Como cada iteração do racing
divide o orçamento entre as avaliações, menos pares por corrida significa que a
mesma iteração cobre **mais configurações**. A limitação de fundo continua: 2
instâncias de treino medem robustez a semente, não generalização entre
instâncias. A saída registrada é migrar o treino para `comp01..comp21`
(ITC-2007), liberando as 5 da UFES para o teste.

**Pendência que isso não resolve.** `ALG_20261` está no teste sem nunca ter sido
caracterizada: não está em `config/experimento.toml`, não aparece na tabela de
instâncias deste arquivo nem do artigo, e não tem log em `outputs/logs/runs/`.
Rodar os construtivos nela antes da campanha.

---

### Escopo da versão-base: método único, campanha única (2026-08-13)

**Decisão.** A **seleção reativa de operadores** é o método da versão-base da
dissertação, e a versão-base trabalha **só com ela**. `roleta_pesos` e
`uniforme` permanecem implementados e cobertos por testes, mas **não serão
executados nem sintonizados** por enquanto.

**Por quê.** A decisão técnica já tinha sido tomada em 2026-08-12
(`SELECAO_OPERADOR = "selecao_reativa"`), mas parte da documentação continuava
descrevendo `roleta_pesos` como padrão: `README.md`, `docs/alns.md`,
`docs/CONTINUACAO_PROJETO.md`, `docs/roteiro_dissertacao.md`,
`scripts/gerar_catalogo_alns.py` e o docstring de
`timetable/solver/selecao/__init__.py`. Uma contradição entre o código e o texto
é exatamente o tipo de coisa que reaparece como pergunta na banca; a passada de
hoje eliminou a divergência. **Nenhum comportamento do solver mudou**: as
alterações são de documentação, docstrings e comentários.

**Consequências registradas:**

1. **irace com um único modo.** `selecao_operador` fica fora do espaço de busca
   (já estava, via `target-runner`); a decisão passa de "a decidir" a fechada em
   `docs/divergencias_codigo_vs_pseudocodigo.md`. O irace sintoniza os
   parâmetros de um algoritmo fixo: não escolhe o método.
2. **Comparativo dos 3 modos: ADIADO.** O protocolo (mesmo tempo, mesmas
   sementes, `uniforme` como baseline, Friedman + pós-teste, uma campanha irace
   por modo se houver tuning) foi preservado em
   `docs/comparacao_modos_selecao.md` para poder ser retomado sem redesenho.
   Motivo do adiamento: escopo, não é falta de mérito do experimento.
3. **Orçamento de tempo ainda em aberto.** O `tempo_max_s` baixo em uso
   (60 s/rodada no irace) é **provisório**, só para validar o encanamento. O
   valor oficial será definido depois, ciente de que ALG_20232 bateu o teto de
   1200 s e ALG_20241 usou 740 s na rodada completa.
4. **CC_20262 fora do experimento** enquanto a instância estiver em construção
   (bloqueada pelo dado de salas/laboratórios). Experimentos sobre as 5
   instâncias do COMP-UFES.

### Higiene: PDF didático aposentado e fim de linha normalizado (2026-08-13)

**1. `scripts/gerar_pdf_alns.py` → `legacy/gerar_pdf_alns/`.** O documento tinha
tabelas digitadas à mão, sem vínculo com `DESTROY_OPS_DISPONIVEIS`, e
dessincronizou em silêncio: descrevia roleta ponderada como mecanismo de
seleção, os cinco mecanismos de Kiefer como ativos, "9 reparos" no texto com 7
na tabela e "17 destrutivos" com 16 listados. Antes de arquivar, os números
foram corrigidos (16 / 5 / 11) e a capa recebeu aviso de documento congelado,
para que uma geração futura não produza um PDF factualmente errado. A prosa das
seções 1, 3 e 4 **não** foi reescrita: era exatamente esse trabalho que
motivou a aposentadoria. Fontes canônicas: `docs/alns.md` (mecânica) e
`scripts/gerar_catalogo_alns.py` (catálogo gerado do código).

**2. `.gitattributes` criado.** Sem normalização, as duas máquinas Windows e as
ferramentas Linux reescreviam o fim de linha uma da outra: o `LICENSE` aparecia
com 21 linhas trocadas por 21 sem mudança de conteúdo, e o
`snapshots_construcao.json` com 151 mil. `* text=auto` faz o git guardar sempre
LF no repositório; `*.sh` e `tuning/irace/target-runner` ficam com `eol=lf`
explícito por serem executados via bash. Falta rodar `git add --renormalize .`
em commit isolado: o arquivo sozinho não afeta o que já está no índice.

### Terminologia: "Explosão" adotada como nome canônico (2026-08-13)

**Decisão.** O reparo por deslocamento em cascata chama-se **Explosão**, em
código **e** em texto. "Cadeia de ejeção" deixa de ser o termo formal do
trabalho.

**Por quê.** Havia dois nomes para a mesma coisa: o código sempre usou
"explosão" (`timetable/solver/explosao.py`, `PARAMETROS_EXPLOSAO`, ~50
ocorrências em `construtivo.py`), enquanto o artigo e os docs usavam "cadeia de
ejeção". Manter os dois é o tipo de divergência que vira pergunta na banca.
Entre unificar no termo do código ou no termo da literatura, optou-se pelo do
código: **nenhuma linha de código mudou**, a alteração é inteiramente textual,
sem risco de regressão, e sem tocar no `config_snapshot` (a chave
`PARAMETROS_EXPLOSAO` continua idêntica, então snapshots antigos seguem
comparáveis).

**Onde o texto mudou:** título, resumo, palavras-chave, `\section`, `\caption` e
prosa do A3 (`tabela_horario.tex`); resumo e palavras-chave da dissertação; A2
(`pseudocodigos_alns.tex`); `README.md`; `docs/analises.md`;
`docs/CONTINUACAO_PROJETO.md`; `docs/divergencias_codigo_vs_pseudocodigo.md`;
`Artigo_Dissertacao/pseudocodigos/README.md`; comentário de cabeçalho em
`timetable/solver/config.py`.

**O vínculo com a literatura foi preservado de propósito em três pontos:** a
técnica é conhecida como *ejection chain* e abandonar a expressão isolaria o
trabalho da sua própria bibliografia:

1. *Abstract* e *keywords* em inglês (A3 e dissertação) mantêm
   "ejection chain(s)": é o termo internacional pelo qual o método é indexado.
2. A primeira menção no corpo do A3 e a definição na seção do reparo trazem
   "denominação adotada neste trabalho para a *cadeia de ejeção*
   \citep{rego:98,glover:96}".
3. As citações Glover (1996) e Rego (1998) permanecem intactas, inclusive no
   `.bib`.

**Nota:** entradas anteriores a esta data neste arquivo usam o termo antigo e
**não** foram reescritas, são registro datado, não documentação viva.

### Notação: colisão de símbolos resolvida nos pseudocódigos (2026-08-13)

**Decisão.** `δ` passa a designar **exclusivamente** o expoente de
intensificação da seleção reativa (`qᵢ=(1/Mᵢ)^δ`), em A1, A2 e A3.

**Por quê `δ` ficou com a seleção reativa e não com a cadeia de ejeção:** é o
mecanismo central da dissertação e o símbolo nomeia o parâmetro
`selecao_reativa_delta` no código, trocá-lo obrigaria a renomear código para
resolver um problema de texto. A profundidade da cadeia de ejeção só existe no
A3 e não tem contraparte de mesmo nome no código.

**Renomes aplicados em `Artigo_SBPO2026_LaTeX/tabela_horario.tex`:**

| Antes | Depois | Significado |
|---|---|---|
| `δ` | `d` | profundidade corrente da cadeia de ejeção |
| `δ_max` | `d_max` | profundidade máxima da cadeia |
| `λ` (fator da profundidade máxima) | `φ` | fator proporcional de `d_max` |

O terceiro renome resolve uma **segunda colisão** encontrada na mesma passada:
`λ` já designa a fração de destruição do ALNS (`fracao_destroy = 0,18`) em A2 e
A3, dois significados para o mesmo símbolo no mesmo documento.

**Verificado na mesma passada (nenhuma ação necessária):**

- **Reheat:** A1 o omite de propósito e o A2 o lista entre as features de Kiefer
  *desligadas na versão-base*, coerente com `reheat_ativo=False`. A divergência
  apontada em `PENDENCIAS.md` §4 já tinha morrido na reescrita do A2 (12/08).
- **Tamanho da destruição `k`:** o A2 usa `k ← min(|s|, max(k_min, ⌊|s|·λ⌉))`,
  idêntico ao A1 e ao código (`destroy_limit_decrescente=False`). O sorteio em
  `[k_min, n_max(i)]` não consta mais do A2.
- **`runner.py.bkp_*`:** nada rastreado no git; a pendência era fantasma.

### ALNS: seleção reativa promovida a mecanismo padrão e `k` por fração (2026-08-12)

**Contexto:** continuação da auditoria código × pseudocódigo A1 (registro
completo em `docs/divergencias_codigo_vs_pseudocodigo.md`). Dois pontos
resolvidos, ambos no padrão "versão simples primeiro, melhoria preservada".

**1. Seleção reativa é o mecanismo padrão** (item 2; ponto P2 de
`docs/divergencias_pseudocodigos.md`).

O pseudocódigo aprovado monta o laço do ALNS inteiro em torno das distribuições
`P^D`/`P^R` da `SelecaoReativa`, tratando-a como *o* mecanismo: não como um modo
opcional. O código tinha `SELECAO_OPERADOR = "roleta_pesos"` (Ropke & Pisinger),
e a reativa só rodava sob `selecao_operador="selecao_reativa"`.

`SELECAO_OPERADOR` passou a `"selecao_reativa"`. Os modos `roleta_pesos` e
`uniforme` permanecem disponíveis como tratamentos experimentais para o
comparativo entre esquemas de seleção. Verificado por instrumentação: numa
rodada de 575 iterações, `SelecaoReativa.escolher()` foi chamada 1150 vezes
(2 por iteração) e `atualizar()` 10 vezes (2 × 5 segmentos de B=100).

**1g. Pesos Ropke & Pisinger só no modo "roleta_pesos"; exports corrigidos**
(item 6; ponto P3).

**A1:** um único mecanismo adaptativo, as distribuições `P^D`/`P^R`.

**Código antes:** mesmo com a seleção reativa no comando, o laço computava a
cada iteração recompensas σ₁/σ₂/σ₃, segmentos, hashes de ineditismo e
normalização de pesos por tempo. Os pesos resultantes **nunca eram
consultados** para escolher operador.

**Medido antes de decidir** (toy_UFES, 300 iterações fixas, mediana de 3):
6,770 s com a maquinaria ligada × 6,807 s desligada, diferença de 0,5%, dentro
do ruído, com trajetória idêntica. **Era inofensivo para a busca.**

**O problema real era o relatório.** Os pesos alimentavam a coluna `peso_final`
dos CSVs de análise: um número que já não influenciava nada, mas era o único
indicador por operador exportado. Enquanto isso,
`SelecaoReativa.snapshot_probabilidades()` existia e **nunca era chamado**: a
grandeza que de fato governa a busca (`P_i`) não aparecia em lugar nenhum.

**Decisão: BASE + MELHORIA.**

1. A maquinaria de pesos só roda quando `selecao_operador == "roleta_pesos"`
   (variável `pesos_rp_ativos`). Sem parâmetro novo: o acoplamento é automático
   e não há como ficar inconsistente.
2. **Exports corrigidos.** `SelecaoReativa` ganhou acumuladores do run inteiro e
   `snapshot_estatisticas()`. Novas colunas em `destrutivos_stats.py`,
   `reparos_stats.py` e `experiment_logger.py`:

| Coluna | Significado | Direção |
|---|---|---|
| `prob_selecao` | `P_i` final, probabilidade de sorteio | maior = melhor |
| `fo_media_selecao` | `M_i` acumulado, FO média com o operador | **menor = melhor** |
| `peso_final` | peso R&P, só significativo em `roleta_pesos` | (constante fora dele) |

`M_i` usa acumuladores próprios, não o histórico do segmento: este é zerado a
cada `B` iterações por `atualizar()`.

**Verificado:** `Σ P_i = 1,000000`, `M_i` preenchido, `peso_final = 1,0` para
todos (valor inicial), os pesos não são mais atualizados. Oráculo inalterado
(151 iterações), como esperado.

**Efeito no irace.** Com os pesos inertes na configuração-base, **11 parâmetros**
(`reaction_factor`, `tamanho_segmento`, `peso_minimo`,
`normalizar_pesos_por_tempo`, `usar_scores_kiefer`, `sigma1..3`, `reward_*`)
passaram a ser condicionados a `selecao_operador == "roleta_pesos"` no
`parameters.txt`. Sem isso, o irace gastaria orçamento sintonizando ruído: para
qualquer valor desses parâmetros a FO seria idêntica, e o racing não teria como
distingui-los. A configuração-base tem agora **16 parâmetros ativos** (de 34).

**1f. Reheat desligado: não faz parte da versão-base** (ponto P4).

**Pseudocódigo:** omite o reheat **de propósito** e declara isso nas notas
("melhoria futura"). Não é divergência silenciosa: é escolha registrada.

**Código até aqui:** `reheat_ativo = True`.

**Constatação:** o reheat **nunca disparava**. `reheat_iters = 1500` exige 1500
iterações sem melhoria, mas `max_iters_sem_melhoria = 500` aborta a busca antes;
e `iters = 1500` faria o gatilho cair, no melhor caso, na última iteração.
Medido em toy_UFES: **830 iterações executadas, 0 reheats**. Ou seja, código e
pseudocódigo concordavam **por acidente**.

**Decisão: MELHORIA.** `reheat_ativo = False`. Agora concordam por decisão, e
o `Reheater` nem chega a ser instanciado (verificado). O mecanismo permanece
implementado em `alns_features.py::Reheater`.

**Para reativar:** `reheat_iters` precisa ser **menor** que
`max_iters_sem_melhoria` (ex.: 150-300 contra 500), senão o gatilho continua
inalcançável. Essa condição virou asserção no teste-guarda, que dispara se
alguém religar o reheat com valores incoerentes.

**Fecha o conjunto de features Kiefer opt-in.** As três que restavam ligadas
(`destroy_limit_decrescente`, `penalidade_adaptativa`, `reheat_ativo`) estão
agora desligadas por padrão, junto com o `resfriamento_modo="geometrico"`. A
versão-base passou a ser exatamente o pseudocódigo aprovado; todas as features
seguem implementadas e ativáveis para o capítulo de melhorias. Guarda única:
`test_features_kiefer_optin_desligadas_na_versao_base`.

**1e. Penalidade por aula não alocada volta a ser CONSTANTE** (item 5).

**Pseudocódigo:** trata `f = softs + penalidade não alocada` como função fixa.

**Código até aqui:** `penalidade_adaptativa = True`, a penalidade se
autorregulava a cada iteração aceita (`p·α` se inviável, `p/α` se viável),
conforme Kiefer (2017, Sec. 3.1.5).

**O motivo de desligar não é só fidelidade ao texto, a feature não funciona
neste orçamento, e produzia soluções finais incompletas.** Medido em ALG_20232
(`fo_gulosa_cpp`, seed 42):

1. **A penalidade não se move.** `p_inicial = f₀/n_aulas ≈ 17,4`; para chegar a
   `p_max = 550` com `α = 1,001` seriam necessários **~3.456 aceites inviáveis
   consecutivos**. Observado: após 40 iterações, `p` foi de 17,39 → **17,59**.
   O α é calibrado para as ~60.000 iterações do artigo; aqui rodamos dezenas a
   centenas. Na prática era uma penalidade constante baixa disfarçada de
   adaptativa.
2. **E o valor é baixo demais.** 17,4 é ~1% da FO soft (~1.600): deixar uma
   aula fora quase sempre compensava.
3. **Consequência concreta:**

| | FO best | aulas não alocadas |
|---|---|---|
| Construtivo (entrada do ALNS) | 1635,0 | **0** |
| ALNS, penalidade adaptativa | 1405,0 | **3** ⚠️ |
| ALNS, penalidade constante = 1000 | 1475,0 | **0** |

O ALNS **recebia grade completa e devolvia incompleta** como "melhor solução".
A FO 1405 era ilusória: grade com 3 aulas a menos não é comparável com uma
completa. Após a mudança, verificado: ALG_20232 volta a **0 não alocadas**.

**Decisão: BASE + MELHORIA.** `penalidade_adaptativa = False`;
`penalidade_nao_alocada = 1000` passa a ser a penalidade efetiva, valor que
domina a FO soft das instâncias do projeto e garante ordenação lexicográfica
(grade completa sempre vence incompleta). A penalidade adaptativa permanece
implementada e ativável: com a ressalva documentada de que `p_inicial` e `α`
precisam ser recalibrados ao porte do projeto (α ≈ 1,05-1,10 daria movimento em
centenas de iterações).

**Interação com o item 4:** com multa de ~17, a FO penalizada era quase igual à
soft e a seleção reativa continuava praticamente cega a reparos que falham. Com
1000, a correção do item 4 passa a ter efeito real. Os dois se reforçam.

**Impacto no oráculo: nenhum (151 iterações, FO 5,0)** na toy_UFES nenhuma
candidata tem aula fora, então a penalidade nunca entra na conta. Guarda
dedicada: `test_penalidade_constante_e_domina_a_fo_soft`.

**Resultados já salvos:** varridos os 5 run logs em `outputs/logs/runs/`:
**nenhum** registra aulas não alocadas pós-ALNS. As execuções arquivadas não
foram afetadas por este defeito.

**1d. Seleção reativa passa a registrar a FO PENALIZADA** (item 4 da auditoria).

**Pseudocódigo (Alg. 1, linha 15):** `P^D.Registrar(d, f(s'))`, com a nota de
parâmetros definindo `f` como *"softs + penalidade não alocada"*.

**Código até aqui:** registrava `aval_candidata.objetivo`, **somente os
softs**. Já a aceitação usava `score_candidata` = `objetivo + penalidade ×
não_alocadas`. Duas contas diferentes para a mesma solução.

**O defeito:** uma solução com aulas fora tem *menos* violações soft e,
portanto, FO soft *menor*. Um reparo que **falha** em reinserir aparecia como
bom para a seleção reativa e ganhava probabilidade, e essa distribuição é o
mecanismo de seleção da versão-base desde a decisão (a) acima, ou seja, o viés
atingia o coração do método.

**Decisão: BASE.** Passa a registrar `score_candidata`. O cálculo do score foi
movido para **antes** do bloco de registro (era feito depois).

**Evidência medida** (ALG_20232, `fo_gulosa_cpp`, seed 42):

- o problema é **real, não teórico**: 51 iterações geraram **35 candidatas
  incompletas**, 13 delas aceitas;
- a magnitude depende do item 5 (penalidade adaptativa):

| Configuração | gap máx. `M_i(penalizado) − M_i(soft)` | ranking dos reparos muda? |
|---|---|---|
| penalidade **adaptativa** (default) | 30,3 | não |
| penalidade **constante = 1000** | **800,0** | **sim** |

A penalidade adaptativa parte de `f(s₀)/n_aulas` ≈ 16, não de 1000: por isso a
distorção **hoje** é pequena. Mas os itens 4 e 5 são **acoplados**: desligar a
penalidade adaptativa (direção natural do item 5, já que o pseudocódigo trata
`f` como fixa) levaria o gap a 800 e reordenaria os operadores. Corrigir o 4
antes fecha essa porta.

**Impacto no oráculo: NENHUM: 151 iterações, FO 5,0.** Motivo verificado: na
toy_UFES toda candidata é completa (`n_inviaveis_geradas = 0`), então
`f == FO soft` e a trajetória é idêntica. A mudança só se manifesta em
instâncias onde o reparo falha: em ALG_20232, 13 candidatas incompletas em 27
iterações.

Como o oráculo não cobre esta mudança, foi adicionada a guarda
`tests/test_solver_interface.py::test_selecao_reativa_registra_fo_penalizada`.

**1c. `pendentes` renomeado: e a premissa do ponto P8 corrigida.**

O ponto P8 de `docs/divergencias_pseudocodigos.md` pedia renomear `pendentes` →
`aulas_nao_alocadas` no código, para alinhar ao símbolo `𝒰` adotado no
pseudocódigo A1. A auditoria mostrou que **a premissa estava errada**:

- `_ids_nao_alocados()` **já era** o `𝒰`: nome correto desde sempre;
- a variável chamada `pendentes` no reparo é
  `ids_removidas + _ids_nao_alocados(...)`, ou seja **A ∪ 𝒰** (a linha
  `s' ← r(s', A ∪ 𝒰)` do Alg. 1). Renomeá-la para `aulas_nao_alocadas` teria
  trocado um nome vago por um nome **incorreto**, já que inclui A;
- havia ainda dois usos de `pendentes` que não são aulas nem `𝒰`: a fila de
  warm-up de **operadores** na `SelecaoReativa` (o `pend` do Alg. 2) e as aulas
  ainda não processadas pelo laço MRV do **construtivo**.

Renomes aplicados (somente no ALNS proposto):

| Antes | Depois | Semântica |
|---|---|---|
| `ids_pendentes` | `ids_aulas_a_reinserir` | A ∪ 𝒰 |
| `pendentes_unicos` | colapsado em `ids_aulas_a_reinserir` | idem, deduplicado |
| `total_pendentes_repair` | `total_aulas_a_reinserir` | \|A ∪ 𝒰\| |
| `aulas_pendentes` | `aulas_a_reinserir` | idem, objetos `Aula` |
| `pendentes` (dict do regret) | `a_reinserir` | idem |
| `pendentes` (destrutivos) | `aulas_nao_alocadas` | 𝒰 puro |
| `self._pendentes` | `self._operadores_pendentes` | fila `pend`, operadores |

Adicionei no ponto de montagem do conjunto um comentário explicitando
`s' ← r(s', A ∪ 𝒰)` e advertindo para não confundir com `𝒰` sozinho: foi
justamente essa confusão que gerou o P8.

*Fora do escopo por decisão:* `construtivo.py` mantém `ids_pendentes` (conceito
do algoritmo de construção, A3, não do laço do ALNS); `alns_sbpo.py` e
`tabu_search.py` não foram tocados por estarem desvinculados da produção.

*Efeito colateral em artefato:* a observação de métricas por operador passou de
`pendentes=N` para `a_reinserir=N`. Nenhum script consome essa string (verificado
em `experiments/` e `scripts/`).

*Verificação:* oráculo de regressão **inalterado em 151 iterações**, rename
puramente cosmético.

**1b. Nomenclatura padronizada: "seleção reativa de operadores"** (ponto P1).

O termo `grasp_reativo` foi **eliminado dos identificadores**. O método usado e
defendido na dissertação é a *seleção reativa de operadores*; o **GRASP com α
reativo** (Prais & Ribeiro, 2000; Souza, 2024) é a *fonte de inspiração* do
mecanismo: aplicava a mesma mecânica reativa ao parâmetro α de um construtivo,
não à escolha de operadores. A linhagem continua citada na prosa, nas docstrings
e em `docs/referencias/README.md`.

| Antes | Depois |
|---|---|
| `solver/selecao/grasp_reativo.py` | `solver/selecao/selecao_reativa.py` |
| classe `SelecaoGraspReativa` | `SelecaoReativa` |
| flag `SELECAO_OPERADOR="grasp_reativo"` | `"selecao_reativa"` |
| `grasp_reativo_b` / `grasp_reativo_delta` | `selecao_reativa_b` / `selecao_reativa_delta` |
| switches irace `--grasp-reativo-*` | `--selecao-reativa-*` |

*Não renomeado, de propósito:* `docs/guias/construtivos.md` (fala da heurística
construtiva GRASP-like, outro assunto) e as referências bibliográficas.

As equações também foram realinhadas: o código citava "Eqs. 3.19/3.20" (do TCC
do Souza) e passou a citar as **Eqs. 1/2 do pseudocódigo do projeto**, com a
referência original entre parênteses. A nota de "rename pendente" foi removida
do pseudocódigo A1, e o item correspondente em `docs/PENDENCIAS.md` foi marcado
como concluído.

*Verificação:* o nome antigo não resolve mais (`ImportError` /
`ModuleNotFoundError`), e o oráculo de regressão ficou **inalterado em 151
iterações**, confirmando que o rename não mudou comportamento.

*Pendente:* propagar o nome ao A2 (`Artigo_Dissertacao/pseudocodigos/
pseudocodigos_alns.tex`), desatualizado por outros motivos também.

**2. `k` volta a ser fração de |s| arredondada** (item 3; ponto P5).

O pseudocódigo define `k` como fração de |s|. O código usava o **destroy limit
decrescente** (Kiefer, Sec. 3.1.3) por padrão, `k` sorteado em
`[minimo_destroy, n_max(i)]` com `n_max` decaindo ao longo da busca: feature
que o A1 nem menciona. `destroy_limit_decrescente` passou a `False`; a fórmula
da versão-base é

```
k = min(|s|, max(minimo_destroy, round(|s| × fracao_destroy)))
```

com arredondamento ao inteiro mais próximo (não se remove fração de aula: com
|s|=9 e fração 0,18, `round(1,62) = 2`). O limite decrescente segue implementado
e ativável.

*Sobre o piso:* com `minimo_destroy = 3`, o piso domina a fração para |s| < 14.
Comportamento **mantido por decisão explícita**: em instâncias pequenas, remover
1-2 aulas gera vizinhança tão restrita que o ALNS degenera em busca local, e o
custo de uma iteração (destruir + reparar + avaliar) não se paga. O piso garante
perturbação mínima com significado; `minimo_destroy` segue no espaço de busca do
irace (1-10) para calibração.

**Correção nos testes de regressão:** `selecao_operador`, `selecao_reativa_b`,
`selecao_reativa_delta` e `resfriamento_modo` **não constavam** da lista de chaves
do modo regressão, o oráculo rodava com os defaults da assinatura de
`alns_search`, medindo um regime que a produção não usava. Foram incluídos; a
lista agora vem integralmente de `PARAMETROS_ALNS`, de modo que qualquer mudança
de default passe a acusar no teste.

**Impacto no oráculo** (toy_UFES, seed 42, `PYTHONHASHSEED=0`): FO best
permanece **5,0** (ótimo da instância); iterações **127 → 151**. Acumulado do
dia: 109 → 127 (resfriamento) → 151 (estes dois itens).

**Cenário do irace atualizado:** `default.txt` sincronizado com os novos
defaults (validado programaticamente contra `PARAMETROS_ALNS`, 34 colunas, zero
divergências) e `parameters.txt` com `fracao_destroy` condicionado a
`destroy_limit_decrescente == "0"`, os dois blocos de cálculo de `k` são
mutuamente exclusivos, e sem a condição o irace gastaria orçamento sintonizando
parâmetro morto.

### ALNS: resfriamento do SA volta ao geométrico (versão-base) (2026-08-12)

**Contexto:** auditoria do código contra o pseudocódigo aprovado com a
orientação (`Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex`,
jul/2026) revelou divergência no resfriamento do Simulated Annealing.

- **Pseudocódigo:** `T ← max(T_min, γ·T)`, com γ = 0,97, geométrico.
- **Código até aqui:** cooling rate adaptativa
  `ρ_i = (T_end/T_i)^(1/μ_i)`, `μ_i = ν·(1 − t/t_end)` (Kiefer 2017,
  Sec. 3.1.2; Lewis & Thompson 2015), que faz T atingir T_min exatamente
  quando o orçamento se esgota. O γ existia apenas como *fallback* para o
  caso de `tempo_max_s` **e** `iters` serem ambos `None`: situação que
  **nunca ocorre em produção**. Verificado numericamente: com
  `tempo_max_s=120` e `iters=1500`, ρ_i = 0,9968 na iteração 10, não 0,97.

**Decisão:** adotar o esquema **geométrico como padrão**, seguindo a
orientação dos professores de "primeiro a versão simples, depois as
melhorias". A cooling rate adaptativa **não foi removida**: passou a ser
selecionável e fica reservada para a etapa de propostas de melhoria, onde
tem valor como contribuição (dispensa a calibração manual de γ e garante
convergência de T dentro do orçamento, o que é especialmente relevante
quando a parada é por tempo).

**Implementação:** novo parâmetro `resfriamento_modo` em `PARAMETROS_ALNS` e
na assinatura de `alns_search`:

| valor | comportamento | uso |
|---|---|---|
| `"geometrico"` (padrão) | `T ← max(T_min, γ·T)` | versão-base da dissertação |
| `"adaptativo"` | `ρ_i` de Kiefer/Lewis-Thompson | etapa de melhorias |

A função `_cooling_rate_iteracao` permanece intacta e testada; só deixou de
ser chamada por padrão. Guarda de regressão em
`tests/test_solver_interface.py::test_resfriamento_padrao_e_geometrico`.

**Impacto numérico** (toy_UFES, seed 42, `tempo_max_s=10`): γ efetivo passa
a ser exatamente 0,97 por iteração (medido: razões T[i+1]/T[i] = 0,97),
contra ≈0,9985 no adaptativo. FO best permanece **5,0** (ótimo da
instância) nos dois modos; iterações 292 → 353. **Resultados anteriores a
esta data foram gerados com o esquema adaptativo**: reexecutar antes de
comparar com os novos.

**Divergências restantes** entre pseudocódigo e código, levantadas na mesma
auditoria e ainda **em aberto** (decisão caso a caso, adiada): modo de
seleção padrão (`roleta_pesos` vs. seleção reativa); cálculo de `k` sob
`destroy_limit_decrescente`; FO registrada na seleção reativa sem a
penalidade de não alocadas; penalidade adaptativa ligada; maquinaria de
pesos Ropke & Pisinger em paralelo à seleção reativa; e a contagem de
reparos no texto (13 declarados vs. 11 implementados, resíduo da remoção
dos `2stage_mean*` em 2026-07-15).

**Registro completo da auditoria, item por item, com o estado de cada
decisão:** `docs/divergencias_codigo_vs_pseudocodigo.md`. Esse arquivo
também mantém o inventário das melhorias preservadas no código (desativadas
por padrão) que servirão de material ao capítulo de propostas.

### Limpeza de artefatos Excel: saídas não consumidas removidas (2026-07-15)

**Decisão:** diagnóstico completo dos 24 `.xlsx` do repositório mostrou que
nenhum código lia planilha alguma como *input*, todo Excel era saída pura, e
boa parte estava desatualizada em relação ao solver (ex.: `alns_metricas*.xlsx`
ainda listava os reparos `2stage_mean_*`, removidos em `c3aa67a`).

**Removidos (dados):** `experimento.xlsx` (5 instâncias),
`comparativo_instancias.xlsx`, `avaliacao_operadores.xlsx`,
`alns_metricas*.xlsx` (3), `sensibilidade_alns.xlsx`,
`comparativo_cpp_vs_python.xlsx` e a pasta `analise_alpha_fo_elite/`.

**Removidos (código gerador):** `utils/experiment_exporter.py`,
`utils/comparativo_exporter.py`, `utils/comparativo_alns_exporter.py`,
`utils/alns_metrics_exporter.py`, `experiments/avaliacao_operadores_xlsx.py`,
`scripts/gerar_xlsx_alns_metrics.py`,
`legacy/analise_sensibilidade/sensibilidade_alns.py`; blocos correspondentes
em `runner.py`/`cli.py` e a linha do `02_experimento.xlsx` em
`instance_readme.py`. Tudo recuperável no histórico do git.

**Mantidos:** `outputs/instancias/<inst>/{melhor_construtivo,pos_alns}/01_horarios.xlsx`
(avaliação visual das soluções), `docs/guias/catalogo_alns.xlsx`
(regenerado por `scripts/gerar_catalogo_alns.py`),
`scripts/comparativo_cpp_python.py` (regenera o comparativo quando necessário)
e o notebook `avaliacao_alpha_fo_elite.ipynb`.

**Fontes canônicas de resultados a partir de agora:** JSONs de
`outputs/logs/runs/` (resumo por run × instância) e CSVs de
`outputs/analises/{destrutivos,reparos}/` (eficiência por operador).
