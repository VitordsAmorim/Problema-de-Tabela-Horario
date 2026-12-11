# Pendências do projeto

Registro central das tarefas e decisões do projeto. Os itens riscados têm evidência de
conclusão no alcance indicado. Os itens em aberto identificam o resultado ou a decisão que falta.
Protocolos e comandos permanecem no [guia de experimentos](EXPERIMENTOS.md).
Este registro não autoriza executar novas campanhas, alterar campanhas congeladas ou
publicar artefatos no Google Drive. O projeto contém o recorte ALNS e a ficha da
configuração BRKGA de uma chave. Os dados dessa sintonia permanecem na pasta recebida da VIX.

## Prioridades e decisões para as próximas campanhas

O artigo segue para o **ICCSA 2027, workshop AAMDA 2027**, com prazo em **23 de março de
2027**. O [template LNCS e as regras da submissão](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md)
orientam as pendências de escrita. Os materiais do SBPO 2026 são de consulta histórica.

O padrão e a referência BRKGA UFES são **uma chave por aula com API C++**. Duas chaves
continuam disponíveis como opção explícita para trabalho comparativo posterior.
A máquina definida é a **VIXNBK235659**, com **180 s totais, uma thread e execução
sequencial** nas avaliações UFES. Novas avaliações oficiais pareadas de ALNS e BRKGA,
na UFES e no ITC, usam **10 execuções por instância e método**, com as mesmas dez
sementes inéditas nos dois métodos de cada comparação. As duas rodadas ALNS
e sua seleção estão concluídas no conjunto original; outra sintonia ALNS não é
requisito neste momento. As próximas campanhas usam três instâncias de cada campus
em cada grupo: treino com ALG_20251 e VIX_20251, teste com ALG_20252. A participação
anterior de ALG_20252 na sintonia ALNS permanece registrada e impede tratar essa
avaliação como independente da seleção. As repetições do irace são distintas das
sementes de busca da avaliação posterior.

| Prioridade | Trabalho | Estado e dependência |
|---|---|---|
| Alta | Preparar nova avaliação UFES na VIX | Gerar plano com 10 sementes por instância e método quando a coleta for autorizada. A campanha de 48 h e o perfil de 24 h mantêm suas amostras originais |
| Alta | Preparar a avaliação ITC na VIX | [Benchmark da máquina, microcampanhas e sintonia ITC](#planejamento-do-itc-2007-na-vix) |
| Alta | Consolidar análises e textos | ALNS tem seleção concluída `r02_elite004`; avaliação final e comparação entre métodos ainda exigem novas coletas |
| Posterior | Comparar uma e duas chaves | Definir se a pergunta é o efeito da representação com parâmetros fixos ou o desempenho de versões sintonizadas separadamente |
| Baixa operacional | Auditar a influência das observações nas instâncias de teste | ALG_20252 já participou da sintonia ALNS; conferir as demais exposições antes de qualquer alegação de independência |

Essa organização não inicia campanhas nem encerra as pendências de evidência. A auditoria das exposições delimita a independência das instâncias de teste. A avaliação do método completo deixa em aberto o efeito isolado da seleção reativa.

## Planejamento do ITC-2007 na VIX

- [ ] **Obter o tempo do benchmark oficial na VIXNBK235659.** O chat “Localize benchmark
  no trabalho do Wallace” identificou o programa usado por Walace de Souza Rocha. Falta a
  medição na VIX. Registrar aqui o valor em segundos, a data, a janela de uso da máquina e
  a localização da saída com a procedência da ferramenta. Atualizar este item quando outro
  chat concluir a medição ou mudar a disponibilidade da VIX. O tempo retornado será o
  limite dos dois métodos para a comparação sob o protocolo da competição.
- [ ] **Medir ganho por tempo no treino.** A [primeira microcampanha](ITC2007.md#primeira-microcampanha-itc)
  compara 180, 360 e **480 s, orientação do professor Edmar**. A segunda confirma o efeito
  de configurar as buscas para cada prazo e inclui o valor medido pelo benchmark se ele
  for diferente. A escolha do prazo precisa identificar a condição que será publicada.
- [ ] **Calibrar e sintonizar ALNS e BRKGA no ITC.** Calibrar na máquina da coleta e no
  orçamento definido, usando as sete instâncias de treino. Revisar os nove parâmetros
  do ALNS e os cinco do BRKGA. O plano propõe duas rodadas independentes de irace por
  método, com teto de avaliações a definir após os pilotos. Reavaliar as elites e a
  referência na validação com sementes inéditas e congelar as duas configurações para
  a avaliação oficial.
- [ ] **Planejar a avaliação oficial ITC.** Usar as dez sementes pareadas por instância e
  método em `comp15`–`comp21`, totalizando 140 buscas. Preservar as grades factíveis de
  cada execução e conferir com o validador oficial. Registrar exposições e incluir a
  análise sem `comp15`, equivalente a `comp03`.
- [ ] **Revisar as tabelas do artigo.** Substituir o diagnóstico de uma semente como
  evidência principal do ITC após a nova coleta, identificar o estudo de chaves como
  exploratório e atualizar a tabela de parâmetros com as configurações efetivamente usadas.
  Conferir a procedência de todas as tabelas, curvas e referências UFES, atualizar os
  fontes compartilhados quando couber e recompilar e conferir os PDFs afetados.

## Situação da sequência VIX e próximos passos

- [x] ~~Definir treino e teste com três instâncias de cada campus.~~ A divisão corrente
  está em `config/ufes/protocolo.toml`: ALG_20252 fica no teste e VIX_20251 no treino.
  As etapas da sequência antiga de cinco dias usaram o conjunto de origem, que
  incluía ALG_20252 no treino.
- [x] ~~Preparar as seis iniciais e calibrar o ALNS na VIX.~~ A preparação reproduziu
  as quatro grades históricas e registrou 800 construções nas duas instâncias novas
  de Alegre (quatro métodos × 100 sementes × duas instâncias). As iniciais selecionadas
  para ALG_20251 e ALG_20252 têm sementes 1052 e 1071, respectivamente. A preparação
  está em `irace_ufes_sequencia_5dias/preparacao/`, nos arquivos `selecao_novas.json`
  e `estudo_novas/execucoes.csv`, sob `alns/irace/` da entrega VIX.
- [x] ~~Concluir as duas rodadas independentes de irace do ALNS UFES.~~ Foram 889 e 835
  avaliações realizadas, respectivamente, sob limite de 900 por rodada. Os arquivos
  certificados das duas rodadas conferem com os hashes dos recibos.
- [x] ~~Selecionar a configuração temporal do ALNS no treino.~~ Foram 11 candidatas, seis instâncias e cinco
  sementes novas por instância, totalizando 330 execuções. O resumo registra todas
  como factíveis e seleciona `r02_elite004`, sem empate pelo critério declarado.
- [ ] Completar a análise dos registros individuais, trajetórias e estabilidade
  das elites ALNS. A configuração já foi selecionada; não falta uma rodada prevista.
- [x] ~~Calibrar o perfil BRKGA de duas chaves da sequência VIX.~~ A calibração
  registrou 48 execuções. A campanha de duas chaves fica como
  evidência parcial na revisão `07ecb53d9910929c3eb10b2aef0c0967af34f06b`,
  com 487 avaliações em cache na primeira rodada.
- [x] ~~Sintonizar o BRKGA de uma chave na VIX.~~ A campanha a 600 s por avaliação
  selecionou `r02_elite002` no treino corrente. A [ficha preservada na pasta SBPO](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_irace_uma_chave_600s.json)
  identifica a escolha após as duas rodadas e a reavaliação com cinco sementes novas.
- [ ] Preparar o próximo plano de avaliação comum na VIX com dez sementes por instância e
  método. A preparação identifica o commit executável, a compilação e as medições locais
  das iniciais. A interpretação das reservadas depende da exposição prévia de cada instância.

Origem dos arquivos da sequência anterior de cinco dias, com racing intermediário e BRKGA mantidos fora do checkout:
`C:\Users\Vitor\Documents\Mestrado UFES\resultados_vix_5dias_20261123_172012\outputs\ufes\`.
O recorte ALNS foi movido para `outputs/ufes/alns/irace/alns_ufes_11_vix_5dias/`
no projeto: preparação, seleção completa, `concluido.json` e arquivos finais das duas
rodadas. `indice_recorte.json` registra os hashes e ações por arquivo; `LEIA_RECORTE.md`
delimita o uso somente para análise. O recorte tem aproximadamente 56,21 MiB e não
permite retomar a campanha. As iniciais e os metadados comuns foram copiados para o
caminho irmão `irace_ufes_sequencia_5dias/`, preservando sua origem compartilhada.
No BRKGA: log e `irace.Rdata` da primeira rodada de
`brkga/irace/brkga_api_ufes_vix_5dias/sintonia/rodadas/r01/`.
O protocolo de execução está na
[sequência VIX](EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix).

## Comparação do protocolo irace com a literatura

O protocolo do projeto segue a lógica de configuração automática usada na literatura,
com orçamento de sintonia modesto e duas repetições do próprio configurador. Não há
uma regra universal exigindo duas, cinco ou dez rodadas. É preciso distinguir repetir
o irace, para investigar a estabilidade da sintonia, de repetir o ALNS configurado,
para avaliar seu desempenho.

### Exemplos consultados

| Trabalho | Protocolo relatado | Relação com o projeto |
|---|---|---|
| Nebro et al. (2019), NSGA-II | Sintonia nos nove problemas WFG; comparação posterior com 25 execuções independentes dos algoritmos em WFG e DTLZ. | As 25 execuções são dos algoritmos, não 25 rodadas de irace. Também separamos sintonia e avaliação; nossa avaliação reservada continua pendente. |
| Feola et al. (2023), robótica coletiva | Seis rodadas independentes de irace por nível de discretização, com 100 mil avaliações por rodada; o orçamento elevado foi motivado pelo ruído nos testes preliminares. | Investiga mais diretamente a estabilidade da sintonia que nossas duas rodadas; o custo e a aplicação são diferentes. |
| The two-region multi-depot pickup and delivery problem (2019), ALNS | Dezesseis instâncias de sintonia com características variadas; três configurações finais sem evidência estatística de diferença, das quais uma foi usada nos experimentos seguintes. | Destaca a representatividade do treino e a possibilidade de várias configurações competitivas. Não estabelece uma quantidade obrigatória de rodadas. |

Fontes primárias:
[Nebro et al. (2019)](https://lopez-ibanez.eu/doc/NebLopBarGar2019gecco.pdf),
[Feola et al. (2023)](https://pure.unamur.be/ws/portalfiles/portal/83858487/GECCO2023.pdf),
[estudo de ALNS (2019)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6560518/).

### Semelhanças e diferenças

O projeto define parâmetros, faixas e orçamento antes da execução, explora os onze
parâmetros conjuntamente e considera suas interações. As elites e a referência são
comparadas com sementes novas; há instâncias reservadas para avaliar posteriormente
a configuração congelada. Esse desenho é coerente com encontrar configurações adequadas
a um conjunto de instâncias dentro de um orçamento computacional.

O [guia oficial do irace](https://mlopez-ibanez.github.io/irace/irace-package.pdf)
relaciona o orçamento à dificuldade do cenário, ao espaço de parâmetros e à
heterogeneidade das instâncias. Cita valores típicos de mil a cem mil avaliações,
admitindo valores menores e maiores; mil não é um mínimo obrigatório. Essa referência
contextualiza o orçamento de até 900 avaliações por rodada, sem invalidá-lo nem
estabelecer equivalência entre custos de aplicações diferentes.

| Aspecto | Situação e limite da interpretação |
|---|---|
| Repetições do irace | Duas permitem observação inicial da variação; são evidência limitada para uma afirmação ampla de estabilidade da sintonia. |
| Orçamento | Foram realizadas 1.724 avaliações nas duas rodadas; isso não prova saturação do espaço de onze parâmetros. |
| Seleção | As 330 execuções comparam as candidatas encontradas, mas não compensam configurações que a busca não explorou. |
| Generalização | Cinco sementes novas nas mesmas seis instâncias de treino avaliam variação aleatória; não demonstram generalização para instâncias diferentes. |

As implicações para esta campanha são uma avaliação metodológica do projeto, não
resultados demonstrados pelos artigos citados. O ranking de seleção é descritivo e
foi usado para escolher a configuração; não constitui teste confirmatório de sua
superioridade. O resultado permite afirmar que há uma configuração selecionada por
protocolo explícito e reproduzível, sem afirmar valores ótimos, orçamento saturado
ou estabilidade entre muitas sintonias.

### Pendências metodológicas antes de decidir ampliar a sintonia

- [x] ~~Comparar as elites das duas rodadas e a referência nas mesmas condições.~~
  A seleção nas seis instâncias produziu o ranking em `selecao/resumo.json`.
- [ ] Examinar a diferença entre a vencedora, as demais elites e a referência,
  incluindo dispersão por instância e relação entre variação dos parâmetros e da FO. Parâmetros numericamente próximos
  não demonstram estabilidade por si sós; valores diferentes podem ter desempenho similar.
- [ ] Examinar evolução ao longo do orçamento e concentração nas bordas dos domínios,
  sem concluir saturação apenas porque a execução terminou.

Uma eventual ampliação da sintonia depende de uma pergunta de estabilidade definida
antes da coleta e investigada no treino. A avaliação final nas reservadas segue
o protocolo das [decisões em aberto](#decisões-em-aberto).

## Pendências para a próxima reunião

Checklist de preparação; as execuções dependem da identificação das entradas e do
protocolo correspondente.

- [x] ~~Disponibilizar as instâncias aos professores.~~ As entradas estão no repositório do projeto no GitHub.
- [x] ~~Verificar a factibilidade de ALG_20251 e ALG_20252.~~ Ambas têm
  grades completas revalidadas; dados, premissas e comando em
  [dados UFES](../data/pacotes_instancias/README.md#verificação-de-alegre-em-2025).
- [x] ~~Executar o ALNS nas duas entradas de Alegre de 2025.~~ A seleção temporal VIX
  inclui 55 execuções factíveis em cada semestre (11 configurações × cinco sementes).
- [x] ~~Reconstruir e avaliar a referência Manual de Vitória.~~ As seis grades somam
  456 aulas alocadas exatamente uma vez e passaram pela verificação de factibilidade.
  As pontuações e a origem das grades constam da [referência Manual](../outputs/ufes/referencia_ufes/README.md).
- **Comparação com a Manual em Alegre.** O `gap_M` permanece indisponível. Só cabe
  calculá-lo se houver uma grade institucional completa para o mesmo semestre,
  avaliada com as mesmas entradas e pesos. As testemunhas de factibilidade servem à
  conferência dos dados de Alegre.
- [ ] Exportar a melhor grade de cada instância do lote de 20 sementes do ALNS
  `alns_r02_elite004_brisingr_20sementes` em Excel e conferir ao menos uma de Vitória
  e uma de Alegre. O artigo e a dissertação apresentam os resultados desse lote.
  Falta evidência da inspeção dos Excel nos dois campi. Para a análise experimental,
  preservar a melhor factível de **cada execução**, com a respectiva semente.
- [x] ~~Explicar os genes e a decodificação do BRKGA.~~ O [guia dos métodos](BRKGA_E_CPLEX.md)
  descreve as representações. O [notebook da Toy](../notebooks/brkga_toy/brkga_toy_passo_a_passo.ipynb)
  permite acompanhar a transformação das chaves em uma grade.
- [x] ~~Comparar uma e duas chaves no estudo Python a 120 s.~~ Foram 30 pares de
  sementes em cada uma das quatro instâncias históricas de treino. O estudo e os
  perfis posteriores da API estão identificados no guia dos métodos.
- [ ] Conferir a procedência das tabelas de BRKGA UFES nos dois textos. A
  [coleta descritiva de cinco sementes](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_r02_5_sementes_180s.json)
  e a campanha de 40 sementes têm alcances próprios. A próxima avaliação comum na VIX
  usa dez sementes por instância e método. O estudo pareado de representações UFES
  continua restrito ao treino.
- [x] ~~Atualizar as tabelas temporais exploratórias de ALNS e BRKGA nos dois textos.~~
  Os percentuais usam a Manual onde há referência compatível. A tabela do BRKGA
  apresenta os resultados da população gerada pelo próprio algoritmo.
- [x] ~~Justificar a escolha dos construtivos na dissertação e descrever no artigo o construtivo utilizado.~~
  Os dois textos identificam os resultados exploratórios do BRKGA.

**ITC-2007 na dissertação**

- [x] ~~Confrontar a formulação ITC com a dissertação de Walace de Souza Rocha.~~
  O [guia ITC](ITC2007.md#correspondência-com-a-dissertação-de-walace-de-souza-rocha)
  relaciona restrições, função objetivo e mecanismos de busca dos dois trabalhos.
- [x] ~~Conferir soluções exportadas com o validador oficial.~~ Os testes registrados
  cobrem as oito parcelas da busca curta ALNS nas 21 instâncias, o decodificador
  BRKGA nas mesmas 21 e a exportação TXT. O [guia dos testes](../tests/itc2007/README.md)
  identifica os casos e seu alcance.
- [ ] Comparar a qualidade das soluções **finais de cada algoritmo** com valores
  publicados para as mesmas instâncias e com orçamento declarado. Na dissertação,
  manter separadas a correção de cada grade no ITC, a qualidade do ALNS e do BRKGA
  no benchmark e a validade institucional demonstrada com os dados da UFES.

### Pendências de escrita e melhoria do trabalho

Executar a revisão em ordem, começando pelo prompt 01 do guia local em
`outputs/documentacao/prompts/guia_prompts_revisao_academica.txt`. Trabalhar uma seção
ou aproximadamente 5 a 10 páginas por rodada, conforme a densidade. Em cada rodada,
apresentar primeiro o diagnóstico com trechos localizados; aplicar depois apenas as
correções aceitas pelo autor. A revisão pode avançar enquanto os experimentos executam;
resultados ainda sem evidência permanecem pendentes no texto.

- [x] ~~Concluir a ampliação bibliográfica acordada.~~ A revisão `319b080` encerrou
  essa etapa com 45 referências citadas na dissertação e atualizou o artigo. Na etapa
  2 abaixo, o trabalho restante é verificar o apoio de cada fonte à afirmação que a cita.
- [x] ~~Organizar o argumento de validação da dissertação em três etapas.~~ A seção
  sobre correção no ITC, qualidade no ITC e validade na UFES está no
  [capítulo de avaliação](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch4-avaliacao.tex)
  desde a revisão `0875b67`.
- [x] ~~Atualizar na dissertação o relato da seleção temporal ALNS na VIX.~~
  Os dois textos identificam as seis instâncias de origem da configuração
  `r02_elite004`, incluindo ALG_20252, e a divisão corrente de três por campus.
- [ ] Na próxima edição dos PDFs de consulta, corrigir a página 1 do guia 01 (uma
  chave por aula é o padrão UFES; duas foram usadas no estudo histórico) e a página 2
  do guia 03 (treino e teste têm três instâncias de cada campus). O gerador dos volumes depende do
  pacote de origem indicado no [guia de saídas](../outputs/README.md#documentos-para-consulta).

- [ ] **1. Diagnosticar estrutura, objetivos e contribuições** (prompts 01 e 03).
  Relacionar cada contribuição à evidência correspondente e localizar lacunas,
  repetições e contradições. Concluir quando houver uma ordem de correção definida.
- [ ] **2. Revisar literatura e referências por tema** (prompts 04 a 08).
  Conferir as fontes das afirmações centrais e explicitar as pendências de acesso ou
  evidência. Usar os plugins científicos disponíveis conforme a pergunta da revisão.
- [ ] **3. Revisar modelos e métodos separadamente** (prompts 09 e 10).
  Confrontar texto, guias e implementação, preservando a separação entre UFES e ITC.
  Concluir quando as divergências estiverem corrigidas ou encaminhadas ao autor.
- [ ] **4. Conferir protocolo, tabelas, discussão e conclusões** (prompts 11 a 14).
  Rastrear os números e delimitar amostra, orçamento, máquina, factibilidade e alcance
  de cada estudo, sem extrapolar resultados exploratórios para avaliação final.
- [ ] **5. Revisar linguagem, resumo e abstract** (prompts 15 e 16).
  Estabilizar antes o conteúdo técnico e conferir terminologia, números e força das
  conclusões nas versões em português e inglês.
- [ ] **6. Conferir PDF e coerência com o futuro manuscrito do ICCSA** (prompts 17 e 20).
  Verificar apresentação, referências cruzadas e compatibilidade das afirmações comuns
  entre os textos. Registrar o que foi conferido e o que ainda depende de evidência.

#### Preparação do manuscrito para o ICCSA 2027

A [pasta do ICCSA](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md) contém o
template LNCS. A criação do manuscrito será feita em etapa posterior. As pendências
abaixo registram as perguntas da análise confirmatória e da conclusão. Retomar conforme
a evidência necessária estiver disponível.

- [ ] **D1 — Incorporar a procedência dos resultados recebidos.** Identificar etapa,
  revisão, máquina/hardware, entradas, pesos, iniciais, representação BRKGA, configuração,
  sementes, orçamento e contagens completas/factíveis. Concluir quando cada tabela nova
  tiver fonte rastreável e estiver classificada como sintonia, seleção, ablação ou teste.
- [ ] **D1 — Redigir o alcance da auditoria das reservadas.** Incorporar a conclusão do
  autor sobre as exposições nas duas máquinas, incluindo os lotes de novembro, conforme
  [decisões em aberto](#decisões-em-aberto). Concluir quando a alegação de independência
  estiver delimitada pela auditoria; novas sementes não eliminam influência anterior.
- [ ] **D3 — Preencher a comparação ALNS–BRKGA (Q2).** Conferir condições comuns e
  apresentar factibilidade, estatísticas e diferenças por instância, com esforços de
  sintonia separados. Concluir somente com a matriz comparável e a inferência permitida;
  distinguir ausência de factível, interrupção e falha técnica, sem publicar FO artificial.
- [ ] **D4 — Explicar os resultados por componentes e trajetórias (Q3).** Relacionar
  componentes ponderados e contagens disponíveis às mudanças das grades. Inserir curvas
  da melhor factível no prazo e diagnósticos do seletor apenas quando registrados.
  Concluir com fontes e estatísticas identificadas, declarando dados ausentes, estabilidade
  condicionada à inicial e alcance da referência institucional reconstruída. Frequência
  de uso não comprova contribuição causal; distribuição final não reconstrói a trajetória.
- [ ] **D5 — Alinhar a conclusão e o resumo.** Responder a Q1–Q3 no artigo do ICCSA
  e manter coerência com o resumo, o abstract e a conclusão da dissertação. Conferir
  direção, magnitude, configurações, números e limitações. Identificar a evidência exploratória.
- [x] ~~Delimitar o diagnóstico ITC apresentado no artigo.~~ O texto identifica a única
  semente por método e instância e a equivalência de comp03 e comp15 sob renomeação
  das salas. O [planejamento do ITC](#planejamento-do-itc-2007-na-vix) define o trabalho
  para publicar a nova avaliação dos métodos no artigo e na dissertação.
- [ ] **Resolver o descompasso de orçamento do BRKGA entre sintonia e avaliação.**
  A legenda da Tabela 4 da versão SBPO (`tab:calibracao-brkga`) registra que a configuração
  `r02_elite002` foi selecionada a 600 s e aplicada a 180 s na Tabela 9
  (`tab:ufes-48h-brkga`). O ALNS foi sintonizado e avaliado a 180 s. Opções: reselecionar
  os finalistas do BRKGA a 180 s no treino, ou manter e declarar a limitação no texto.
  Concluir quando a configuração aplicada tiver orçamento de seleção igual ao da avaliação
  ou quando a limitação estiver declarada nas seções de sintonia e de resultados.
- [ ] **Fechar a revisão editorial após incorporar os dados.** Conferir referências e
  fontes primárias das afirmações centrais, legendas, referências cruzadas e coerência
  com a dissertação. Definir a categoria, conferir o limite de páginas do ICCSA,
  compilar e conferir o PDF LNCS com as tabelas definitivas.
  Retirar cada marcador D1–D5 somente após cumprir seu critério de fechamento.

Para discussão futura, comparar o crédito convencional ou variar as iniciais exigiria desenho próprio. A aceitação institucional
pelos coordenadores também permanece distinta da redução de penalidades do modelo.

Manter as entregas locais. Qualquer escrita no Google Drive exige a permissão explícita
prévia do autor, conforme as regras de [artefatos](../AGENTS.md#outputs-e-git).

## Decisões em aberto

- **Coletas oficiais após a sintonia.** Preparar perfis pareados de dez sementes, com
  uma thread e execução sequencial. Usar o prazo do protocolo de cada problema.
  Preservar a melhor solução factível de **cada execução**, identificada por instância,
  configuração e semente. Exportar somente essas grades nos formatos
  disponíveis de cada modelo (Excel, TXT oficial no ITC e demais exportações existentes),
  sem exportar grades intermediárias nem substituir o conjunto pela campeã global.
  Conservar metadados e estatísticas de todas as execuções, inclusive interrupções e
  falhas, e usar uma campanha preservada, fora dos slots de teste. Preparação e coleta
  permanecem pendentes; a gravação automática TXT/JSON do ALNS-ITC já está disponível.
- **Exposição das instâncias de teste.** ALG_20252 participou do racing e da seleção
  do ALNS e deve aparecer identificada nas tabelas. Segundo o autor, os lotes ALNS
  anteriores serviram à conferência dos dados e dos cálculos. As decisões da nova
  coleta seguem os protocolos atuais. Para a auditoria da comparação na VIX, relacionar
  as exposições nas duas máquinas aos respectivos hashes, incluindo a consulta visual
  quando executada. As entradas estão aprovadas por hash.
- **Sintonia temporal:** o ALNS UFES concluiu calibração, duas rodadas de irace e
  seleção no conjunto original de seis instâncias na sequência VIX, incluindo ALG_20252.
  Analisar estabilidade e preservar esse alcance. O BRKGA de uma chave concluiu a
  seleção a 600 s no treino corrente, com três instâncias de cada campus.
- **740 iterações:** é o horizonte da sintonia concluída, por custo. Não iguala tempo
  entre métodos nem demonstra saturação em todas as instâncias. Comparação temporal
  exige piloto próprio; não converter resultados antigos em novas execuções.
- **Domínios:** analisar as evidências do piloto e do racing sobre as faixas dos onze parâmetros e as bordas de kappa
  e regret, conforme a matriz no [espaço de busca](espaco_de_busca.md#8-matriz-dos-51-parâmetros-e-decisão-para-o-próximo-irace).
  Não ampliar faixas automaticamente; `razao_declinio` pertence somente ao legado.
- **Seleção temporal:** preservar o critério e a regra de empate da seleção ALNS concluída;
  qualquer nova seleção deve ser declarada antes de reavaliar elites
  com sementes inéditas; confirmação de desempenho usa os dados reservados.
- **BRKGA na dissertação.** O autor adiou a decisão entre justificar o critério
  lexicográfico da API adaptada e usar a biblioteca original com fitness escalar.
  A comparação exploratória da configuração 3 com a 7 também segue adiada e
  depende de um plano próprio. Os dois assuntos estão no [guia do BRKGA](BRKGA_E_CPLEX.md).
- **Dados de Vitória.** O recorte vigente de VIX_20262 usa a oferta regular.
  Se o autor optar por incluir optativas, falta confirmar a lista aplicável a 2026/2.
  Em VIX_20251, três ofertas EPR da turma regular têm vagas imputadas. Esse é um limite
  das fontes. Uma revisão com documentação institucional nova exigiria uma versão própria
  da entrada. A delimitação dos dois semestres está no [guia de dados](../data/pacotes_instancias/README.md).

### Avaliação comparativa do BRKGA com 20 sementes

O autor definiu a campanha comparativa de 24 h na VIX. A Tabela 9 e a Figura 3 do artigo apresentam
o BRKGA de uma chave, configuração `r02_elite002`, nas 12 instâncias UFES,
com execução na VIXNBK235659.
O [recorte de cinco sementes](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_r02_5_sementes_180s.json)
registra 55 de 60 execuções factíveis em 180 s. Em ALG_20262, as cinco buscas
esgotaram o prazo sem incumbente. As células de FO, DP e desvio percentual ficam em
branco. A dissertação também apresenta essa tabela com o desvio assinado contra o Manual.

A coleta histórica do BRKGA de duas chaves usa duas sementes por instância.
Nas quatro de treino da época, o orçamento foi de 180 s. Nas seis restantes, o
[recorte de 40 s](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_ufes_40s.json)
registra dez execuções factíveis em 12. As duas tentativas sem incumbente foram em ALG_20262.

A FO histórica 1810 vem de outra coleta do BRKGA de duas chaves em
Python, semente 7, com 300 s de busca. O registro lógico
`resultados/ALG_20262/seed7.json` da campanha
`brkga_20260922_ALG_20262` situa essa FO aos 293,69 s. Na entrada atual, a grade
mantém as 99 aulas alocadas, as 27 fixações e a FO 1810.

O planejamento histórico previa
**20 sementes por instância, 180 segundos totais por execução**, nas dez instâncias do protocolo preservado:
ALG_20232, ALG_20241, ALG_20261, ALG_20262, VIX_20232, VIX_20241, VIX_20251,
VIX_20252, VIX_20261 e VIX_20262. São **200 execuções**, equivalentes a dez horas
nominais sequenciais, além de preparação, encerramento e consolidação.
O perfil de 24 h cobre seis instâncias de treino e seis reservadas.
Vinte sementes em cada uma das doze instâncias correspondem a **240 execuções e
12 h nominais por método**, além de preparação e persistência. O perfil identifica
as configurações e distingue treino e avaliação reservada. Para novas avaliações
oficiais, vale a [regra de dez sementes](#prioridades-e-decisões-para-as-próximas-campanhas).

Na coleta histórica de duas chaves, a primeira elite **3** do irace BRKGA API de seis horas usou
população **20**, fração de elite **0,3061**, fração de mutantes **0,1050**,
probabilidade de herança elite **0,6875** e lista de candidatos de tamanho **2**.
A coleta usou motor `api_cpp`, decodificador Python determinístico, dois genes por aula,
uma população e uma thread, sem busca local. A procedência está no
[recorte das tabelas de parâmetros](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/parametros_irace_temporal.json).
A configuração foi escolhida no racing e aplicada à coleta de duas sementes.

O [procedimento de execução e retomada](EXPERIMENTOS.md#avaliação-comparativa-do-brkga-com-20-sementes)
inclui a conferência da revisão, das sementes e das doze referências, a coleta e a
consolidação do perfil de 24 h. As tabelas e figuras do artigo e da dissertação
identificam as coletas que documentam. Ao incorporar dados novos, registrar a
factibilidade, os custos por componente e o alcance da comparação nas reservadas.
