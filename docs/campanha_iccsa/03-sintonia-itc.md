# Entrega 3 · Sintonia temporal do ITC na VIX

O benchmark executado duas vezes na VIXNBK235659 indicou **78 s por busca**.
A sintonia, a reavaliação no treino e a avaliação oficial usam esse mesmo orçamento total
na VIX, com uma thread e uma busca por vez. A sintonia de cada método ocorre em
`comp01`–`comp14`. As sete instâncias reservadas entram após a seleção dos três braços.
[Benchmark](../ITC2007.md#orçamento-do-itc-na-vix) ·
[Partições ICCSA](../../config/itc2007/cb_ctt/protocolo_iccsa.toml).

## Domínios fixados a partir do piloto

Na revisão `2477d81`, cada braço percorreu as 14 instâncias, três perfis e duas sementes
de busca comuns (`862601` e `862602`). As 252 buscas consumiram 5 h 27 min 36 s nominais.
A tabela registra os domínios derivados da vazão e a referência inicial efetivamente
incluída no racing. Os demais parâmetros seguem os arquivos de espaço do método.
[Espaço ALNS](../../tuning/irace/comparacao/alns_itc_parameters.txt) ·
[Espaço BRKGA](../../tuning/irace/comparacao/brkga_itc_parameters.txt).

| Braço | Factíveis no piloto | Parâmetros variáveis | Decisão de treino | Referência usada pelo racing |
|---|---:|---:|---|---|
| ALNS reativo | 84/84 | 9 | Período de atualização reativa de 60 a 140, H fixo em 5.738 iterações | Período 60 |
| BRKGA de uma chave | 82/84 | 5 | População de 3 a 16 | População 16 |
| BRKGA de duas chaves | 83/84 | 5 | População de 3 a 40 | População 30 |

As faixas limitam o custo da construção da população em relação ao tempo disponível.
Uma população pequena pode produzir zero mutantes pela discretização das frações, e
a factibilidade continua dependente da instância e da semente. A seleção mede a
cobertura e a qualidade de cada finalista. As três buscas sem incumbente permanecem
na contagem do treino. A decisão ITC identifica por SHA-256 os três resumos originais
usados para calibrar esses domínios. [Decisão ITC](../../config/itc2007/cb_ctt/itc.json) ·
[Diagnóstico das buscas](../../outputs/acervo/ufes/derivados/pilotos_iccsa_vix/selecionados/diagnostico_pilotos.json).

### Resultado do racing do ALNS

Na revisão `b61c3076`, o ALNS concluiu as duas rodadas na VIX. A Brisingr
conferiu cada custo das matrizes `irace.Rdata` contra o recibo, a melhor FO dentro
dos 78 s e a grade TXT. O validador oficial e o avaliador Python concordaram nas
oito parcelas e na FO de todas as 591 grades. As duas rodadas encerraram porque
o saldo do orçamento já era insuficiente para outra disputa.

| Rodada | Semente do irace | Chamadas realizadas / solicitadas | Configurações avaliadas | Instâncias visitadas | Elites finais |
|---|---:|---:|---:|---:|---:|
| 1 | 863101 | 298 / 300 | 43 | 13 | 5 |
| 2 | 863102 | 293 / 300 | 36 | 14 | 5 |

Os logs do irace somam 13 h 17 min 36 s de tempo de parede. O campo geral de
`estado.json` ainda indica `em_andamento`. Nesse mesmo arquivo, `rodada01` e
`rodada02` constam como concluídas e válidas. Ambas têm `concluida.json`,
com hashes que conferem com as matrizes R, as elites, as sementes e o orçamento.

A referência permaneceu entre as cinco elites das duas rodadas. As outras oito
configurações são distintas. A distribuição das chamadas varia por candidata e
por instância. As avaliações de `comp12`, por exemplo, ocorreram apenas na segunda
rodada. A seleção coloca as **nove candidatas** nos mesmos 70
blocos de treino, incluindo `comp12`. São **630 buscas**, ou **13 h 39 min
nominais**, para decidir o braço ALNS. As sementes sorteadas nas duas rodadas
são distintas das reservadas à seleção e ao teste.
[Elites, parâmetros e cobertura por rodada](../../outputs/acervo/ufes/derivados/pos_pilotos_iccsa_vix/selecionados/racing_alns_itc.json).

### As quatro buscas do perfil leve em comp05

Todas iniciaram os três indivíduos. Com fração elite 0,2, fração mutante 0,1,
probabilidade de herdar da elite 0,7 e lista restrita de tamanho 2, cada geração
teve uma elite, dois descendentes e zero mutantes. A última coluna mostra a FO
da melhor grade factível disponível nos 78 s.

| Tarefa | Chaves | Semente | Inicialização (s) | Avaliações | Gerações completas | FO |
|---|---:|---:|---:|---:|---:|---:|
| p074 | 1 | 862601 | 0,1230 | 2.230 | 1.113 | Sem grade |
| p206 | 1 | 862602 | 0,1246 | 2.087 | 1.042 | Sem grade |
| p077 | 2 | 862601 | 0,1183 | 2.195 | 1.096 | 1.760 |
| p200 | 2 | 862602 | 0,1324 | 2.116 | 1.056 | Sem grade |

A primeira grade de p077 chegou aos 0,43 s. As três ausências tiveram mais de
mil gerações completas, o que afasta a explicação de que a formação da população
consumiu o prazo. A diversidade da população ao longo da busca não foi medida.
Os perfis de referência e amplo encontraram grade nas oito buscas de comp05.
Como a população e a lista restrita variaram juntas, esses dados permitem levantar
uma hipótese sobre diversidade. As duas sementes não isolam o efeito de cada fator
nem sustentam um novo corte da população. As ausências contam na taxa de sucesso
e ficam sem FO oficial. A conferência na VIX lê as coleções e os certificados originais.

## Revisão de uma chave após comp05

O autor aprovou refazer somente o racing e a seleção do BRKGA de uma chave no ITC.
A seleção original de `b61c3076` permanece inconclusiva. As oito elites tiveram
0/40 buscas factíveis em `comp05` e zero indivíduos factíveis em 76.917 avaliações
de cromossomos. A referência com RCL 3 obteve 5/5. As demais 13 instâncias tiveram
585/585. As 16 buscas sem grade do racing original ocorreram na mesma instância,
todas com RCL 2. O racing de duas chaves obteve 15/15 com RCL 2 nessa instância.
Essas contagens descrevem as buscas da VIX. A demonstração abaixo isola a causa.

### Por que a construção fica bloqueada

Em [comp05](../../data/instances/itc2007/cb_ctt/comp05.ctt), seis disciplinas
conflitam duas a duas. `LetIta1`, `LinLetLat1`, `StoCon`, `StoMod1` e `StoArtMod1`
somam 13 aulas com 14 períodos na união das disponibilidades. `Bibgra` acrescenta
três aulas e somente dois períodos exclusivos. As 16 aulas exigem os 16 períodos
distintos. Portanto, `Bibgra` precisa usar o 5º e o 6º períodos do 3º dia
(`2 4` e `2 5` no arquivo, com índices a partir de zero). A preferência por dias
distintos é uma restrição suave.

O [decodificador](../../timetable/solver/brkga/itc2007.py) prioriza o menor número
de combinações disponíveis de dia, período e sala. `Bibgra` e `BibgraCS` empatam
inicialmente com 54 cada. Uma vez escolhido o primeiro curso, o critério determina
as seis primeiras alocações em dois grupos de três. `BibgraCS` influencia a escolha
das salas e está fora do conjunto de seis disciplinas acima.

Com uma chave compartilhada, as aulas de cada curso entram em ordem crescente das
chaves. Para uma lista de dois candidatos, as posições possíveis são `111`, `112`,
`122` e `222`. Entre os 16 pares de sequências por ordem dos cursos, três exigiriam
que a primeira chave no intervalo superior precedesse uma do inferior. Restam 13
pares por ordem, ou 26 prefixos. Em 25 deles, `Bibgra` perde ambos os períodos
exclusivos. No restante, perde um. Sem realocação posterior, nenhum cromossomo
com uma chave e RCL 2 completa a grade, qualquer que seja a duração da busca.

O [teste reproduzível](../../tests/itc2007/test_comp05.py) enumera esses prefixos
e verifica a prioridade a cada inserção. Os registros compactos da VIX preservam
as métricas da melhor solução inicial. Na reconstrução local, essas métricas
coincidiram nas 45 buscas. Com o mesmo quarto cromossomo da semente `864001`,
o validador oficial confirmou 150/152 aulas com RCL 2 e 152/152 com RCL 3.
Também foram verificadas grades factíveis com chaves reescaladas para RCL 4–8
e com duas chaves independentes e RCL 2. São exemplos de alcançabilidade,
sem garantia de sucesso em 78 s. A reconstrução não integra a amostra da VIX.

### Decisão para a nova coleta

- [Decisão congelada](../../config/itc2007/cb_ctt/iccsa_comp05.json) e
  [espaço exclusivo](../../tuning/irace/comparacao/brkga_itc_uma_chave_rcl3_parameters.txt).
  RCL inteira **3–8** em todo o treino de uma chave. População 3–16, referência
  com população 16 e RCL 3, demais parâmetros, API C++, decodificador, instâncias,
  pesos e limite de 78 s permanecem iguais. O braço de duas chaves mantém RCL 2–8. ALNS e
  UFES seguem seus planos originais.
- Duas rodadas novas com `maxExperiments = 300`, sementes `863211` e `863212`.
  Apenas as elites distintas dessas rodadas e a referência disputam os mesmos
  70 blocos de `comp01`–`comp14` com `864011`–`864015`. As sete novas sementes
  passaram pela auditoria local. A VIX confere seu acervo antes de gravar o
  primeiro manifesto. Conferir também os sorteios reais antes da seleção.
- Mantém-se o menor posto médio único com **70/70** buscas factíveis. Empate
  ou cobertura insuficiente da primeira colocada encerra a etapa sem vencedora.
  Preservar os dois lotes separadamente e relatar o esforço adicional de sintonia
  de uma chave. A seleção inicial não fornece candidatas nem observações à nova.
- Reservam-se `comp15`–`comp21` e `865001`–`865010` para o teste oficial.
  Antes dele, conferir a procedência das três seleções em suas respectivas revisões.
  [Execução na VIX](README.md#novo-treino-de-uma-chave-no-itc).

### Justificativa para manter a sintonia de duas chaves

A decisão de repetir apenas o treino de uma chave decorre do diagnóstico em
`comp05`, instância do conjunto de treinamento. Com duas chaves, a prioridade da
aula e a posição na lista restrita de candidatos (RCL) são codificadas separadamente.
Essa independência permite sequências de inserção inacessíveis à chave compartilhada
com RCL 2. O exemplo validado e as 15 grades factíveis em 15 buscas do racing de
duas chaves com RCL 2 em `comp05` demonstram que esse valor é admissível nessa
representação. Excluí-lo eliminaria uma opção viável. Por isso, mantêm-se o domínio
2–8, as duas rodadas originais e a seleção já iniciada para duas chaves. A decisão
foi tomada antes de conhecer os resultados dessa seleção e das instâncias reservadas.

**Alcance da comparação no artigo e na dissertação.** A pergunta é qual desempenho
cada representação entrega em 78 s após sua própria sintonia. Os domínios de
população também diferem (3–16 e 3–40, respectivamente). A repetição de uma chave
acrescenta esforço e aproveita informação obtida no treino original. Assim, as
diferenças observadas na avaliação refletem o conjunto de escolhas de cada versão.
Atribuir uma diferença exclusivamente ao número de chaves exige um estudo controlado
separado, registrado nas [pendências da dissertação](../PENDENCIAS.md#pendências-de-escrita-e-melhoria-do-trabalho).

**Contabilização.** Informar por braço as chamadas solicitadas e realizadas, as
buscas de seleção e o tempo de máquina. A primeira sintonia de uma chave consumiu
599 das 600 chamadas solicitadas e a seleção inconclusiva consumiu 630 buscas.
A revisão prevê outras 600 chamadas e 70 buscas por candidata distinta. Em duas
chaves, o racing consumiu 586 das 600 chamadas e a seleção prevê 630 buscas.
Apresentar o custo acumulado de cada braço, mesmo preservando em separado os
resultados da primeira tentativa. O mesmo prazo por busca não iguala esses totais.

Na campanha ICCSA da VIX, o limite de **78 s por busca** consta nas 84 medições
do piloto de cada BRKGA, nas 1.185 avaliações dos dois racings originais e nas 630
buscas da seleção original de uma chave. A seleção de duas chaves e o novo treino
de uma chave mantêm esse limite por plano. O tempo total registrado pode incluir
o encerramento e a validação. O [avaliador do prazo](../../timetable/experiments/comparacao/adaptadores.py)
considera a melhor solução factível disponível até o limite, incluindo o tempo
gasto na formação da população inicial.

## Orçamento do irace e janelas de máquina

Cada braço recebe **duas rodadas independentes com `maxExperiments = 300` por rodada**.
O racing elitista usa Friedman, confiança 0,95, `firstTest=5`, `blockSize=1`, `eachTest=1`
e `mu=5`. Capping e pós-seleção interna ficam desativados. O target usa a melhor FO
factível no prazo ou o custo externo de $10^{12}$ se a busca terminar sem incumbente.
A inicial do ALNS tem custo de construção medido e creditado na VIX. A formação da
população inicial do BRKGA conta no relógio da busca.

Com R 4.6.1 e irace 4.4.3, o mínimo aceito pelo cenário ALNS é **300** chamadas
(cinco iterações de racing previstas e cinco sobreviventes mínimos). O mínimo dos dois
BRKGAs é **180** (quatro e quatro). A biblioteca recusa a proposta de 200 no ALNS.
O esforço comum de 300 atende ao piso técnico e à janela disponível. A estabilidade
da escolha será medida no treino com as duas rodadas e as reavaliações. O
[teste com custo sintético](../../tests/experiments/test_comparacao_irace.py)
exercita as seis rodadas originais e as duas da revisão no pacote instalado.
[Manual do irace](https://cloud.r-project.org/web/packages/irace/refman/irace.html).

| Etapa | Buscas ou chamadas previstas | Tempo nominal | Janela |
|---|---:|---:|---|
| Três racings, na ordem ALNS, uma chave, duas chaves | 6 × 300 = 1.800 chamadas solicitadas | 39 h (13 h por braço) | 48 h, com 9 h de margem nominal |
| Seleção de todas as configurações distintas nos respectivos braços | 70 × C buscas | 1 h 31 min × C | Dimensionar ao fechar os racings, com margem para gravação e retomadas |
| Avaliação oficial de UFES e ITC | 120 + 210 buscas | 20 h 33 min | 24 h, com 3 h 27 min de margem nominal |

`C` soma o número de configurações distintas a reavaliar em cada braço, incluindo sua
referência. Por exemplo, quinze configurações somam 22 h 45 min só de seleção.
Mesmo com apenas uma por braço, racing, seleção e avaliação já somam **64 h 06 min**,
além do complemento térmico UFES e dos custos operacionais. Registrar as chamadas
efetivas e as solicitadas em `orcamento_irace.json` por rodada. A eliminação das
candidatas, a conclusão dos blocos e o trabalho fora do target afetam o tempo de parede.

## Seleção e retomada

Na coleta original, os seis valores de `seeds_irace` identificam rodadas independentes. O irace sorteia
internamente as sementes das buscas de cada rodada e as exporta em `sementes.csv`.
A seleção aplica as mesmas cinco sementes (`864001`–`864005`) a cada configuração
finalista nas 14 instâncias de treino. As dez oficiais (`865001`–`865010`) ficam
reservadas para as sete instâncias de teste. Conferir as reservas nos acervos de
ambas as máquinas antes da coleta e verificar a disjunção com os sorteios reais do
racing antes de prosseguir. [Decisão e sementes](../../config/itc2007/cb_ctt/itc.json).

Em cada braço, reunir as elites de ambas as rodadas e a referência, eliminar duplicatas
por parâmetros efetivos e reavaliar cada configuração nos mesmos 70 blocos
instância–semente. Congelar a vencedora pelo menor posto médio sobre os blocos,
exigindo primeiro lugar sem empate e factibilidade nas 70 buscas. Em caso de seleção
inconclusiva, conservar o diagnóstico no treino. A abertura do teste depende das
três seleções concluídas.

O coordenador da VIX oferece etapas separadas para a janela de racing e a de seleção.
Os manifestos de cada cenário, os logs Rdata, as elites, os sorteios e os recibos
permanecem associados à rodada. Depois de uma interrupção, repetir a mesma etapa
com a mesma revisão e as mesmas decisões. Os comandos com o Python direto da
`.venv` estão no [roteiro da campanha](README.md). As seis rodadas de treino e
as avaliações oficiais são coletas novas. [Avaliação pareada](04-avaliacao.md).
