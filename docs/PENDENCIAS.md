# Pendências do projeto

Registro central das tarefas e decisões do projeto. Os itens riscados têm evidência de
conclusão no alcance indicado. Os itens em aberto identificam o resultado ou a decisão que falta.
Protocolos e comandos permanecem no [guia de experimentos](EXPERIMENTOS.md).
Este registro não autoriza executar novas campanhas, alterar campanhas congeladas ou
publicar artefatos no Google Drive. O projeto contém o recorte ALNS e a ficha da
configuração BRKGA de uma chave. Os dados dessa sintonia permanecem na pasta recebida da VIX.

## Prioridades e decisões para as próximas campanhas

O padrão e a referência BRKGA UFES são **uma chave por aula com API C++**. Duas chaves
continuam disponíveis como opção explícita para trabalho comparativo posterior.
A máquina definida é a **VIXNBK235659**, com **20 sementes por instância, 180 s totais,
uma thread e execução sequencial** na avaliação dos algoritmos. As duas rodadas ALNS
e sua seleção estão concluídas no conjunto original; outra sintonia ALNS não é
requisito neste momento. As próximas campanhas usam três instâncias de cada campus
em cada grupo: treino com ALG_20251 e VIX_20251, teste com ALG_20252. A participação
anterior de ALG_20252 na sintonia ALNS permanece registrada e impede tratar essa
avaliação como independente da seleção. As repetições do irace são distintas das
20 sementes da avaliação posterior.

| Prioridade | Trabalho | Estado e dependência |
|---|---|---|
| Alta | Congelar e preparar a avaliação comum | Máquina, amostra e orçamento definidos. A configuração de uma chave selecionada a 600 s é `r02_elite002`. Faltam revisão, sementes, entradas, fixações e planos finais |
| Alta | Consolidar análises e textos | ALNS tem seleção concluída `r02_elite004`; avaliação final e comparação entre métodos ainda exigem novas coletas |
| Posterior | Comparar uma e duas chaves | Definir se a pergunta é o efeito da representação com parâmetros fixos ou o desempenho de versões sintonizadas separadamente |
| Baixa, opcional | Ablação ALNS reativa–uniforme | Controle implementado; execução e análise adiadas. Seria útil para atribuir contribuição à seleção reativa |
| Baixa operacional | Auditar a influência das observações nas instâncias de teste | ALG_20252 já participou da sintonia ALNS; conferir as demais exposições antes de qualquer alegação de independência |

Essa organização não inicia campanhas nem encerra as pendências de evidência. A
auditoria e a ablação não são pré-requisitos para iniciar o racing no treino, mas
limitam, respectivamente, as alegações de independência e de contribuição reativa.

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
  selecionou `r02_elite002` no treino corrente. A [ficha do artigo](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_irace_uma_chave_600s.json)
  identifica a escolha após as duas rodadas e a reavaliação com cinco sementes novas.
- [ ] Preparar a avaliação final com as configurações e a revisão executável congeladas.
  Máquina e orçamento definidos: VIX, 20 sementes por instância, 180 s totais,
  uma thread e sequência. Falta definir as sementes e congelar a matriz; a declaração
  de independência depende da auditoria de exposição das reservadas.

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
- [ ] Identificar o lote de 20 execuções a apresentar, exportar a melhor grade de cada
  instância em Excel e conferir ao menos uma de Vitória e uma de Alegre. O lote
  histórico `ufes_20_sementes_180s_20261109` tem 20 execuções factíveis por instância
  e os mínimos em `resumo.csv` para dez entradas daquela revisão. Falta evidência dos
  Excel correspondentes e de sua inspeção nos dois campi. Para a análise experimental,
  preservar a melhor factível de **cada execução**, com a respectiva semente.
- [x] ~~Explicar os genes e a decodificação do BRKGA.~~ O [guia dos métodos](BRKGA_E_CPLEX.md)
  descreve as representações. O [notebook da Toy](../notebooks/brkga_toy/brkga_toy_passo_a_passo.ipynb)
  permite acompanhar a transformação das chaves em uma grade.
- [x] ~~Comparar uma e duas chaves no estudo Python a 120 s.~~ Foram 30 pares de
  sementes em cada uma das quatro instâncias históricas de treino. O estudo e os
  perfis posteriores da API estão identificados no guia dos métodos.
- [ ] Gerar resultados do BRKGA com **20 execuções de 180 segundos** com uma chave por aula
  para a avaliação comum na VIX. A [coleta descritiva de cinco sementes](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_r02_5_sementes_180s.json)
  está na Tabela 9 do artigo e na tabela de uma chave da dissertação. O estudo
  pareado de representações continua restrito ao treino.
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
- [ ] Atualizar na dissertação o relato da sintonia temporal ALNS com a seleção VIX
  no conjunto de origem de seis instâncias, incluindo ALG_20252. Identificar a origem
  dos dados e distinguir esse conjunto da divisão corrente de três por campus;
  preservar o alcance das tabelas anteriores e seus orçamentos.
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
- [ ] **6. Conferir PDF e coerência com o artigo SBPO** (prompts 17 e 20).
  Verificar apresentação, referências cruzadas e compatibilidade das afirmações comuns
  entre os textos. Registrar o que foi conferido e o que ainda depende de evidência.

#### Fechamento da escrita do artigo SBPO

A contribuição, o catálogo dos operadores e o pseudocódigo já estão redigidos no
[artigo](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex).
As pendências abaixo correspondem aos campos **D1–D5** da análise confirmatória e da
conclusão. Retomar conforme a evidência necessária estiver disponível; concluir uma
coleta de sintonia não encerra automaticamente a escrita da avaliação final.

- [ ] **D1 — Incorporar a procedência dos resultados recebidos.** Identificar etapa,
  revisão, máquina/hardware, entradas, pesos, iniciais, representação BRKGA, configuração,
  sementes, orçamento e contagens completas/factíveis. Concluir quando cada tabela nova
  tiver fonte rastreável e estiver classificada como sintonia, seleção, ablação ou teste.
- [ ] **D1 — Redigir o alcance da auditoria das reservadas.** Incorporar a conclusão do
  autor sobre as exposições nas duas máquinas, incluindo os lotes de novembro, conforme
  [decisões em aberto](#decisões-em-aberto). Concluir quando a alegação de independência
  estiver delimitada pela auditoria; novas sementes não eliminam influência anterior.
- [ ] **D2 — Opcional, baixa prioridade: ablação reativa–uniforme (Q1).** Inserir tabela,
  diferenças por instância, dispersão e inferência admitida pelo protocolo. Concluir com
  direção, magnitude e consistência do efeito na configuração congelada, sem alegar
  comparação de variantes ressintonizadas ou equivalência por ausência de significância.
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
- [ ] **D5 — Atualizar conclusão, resumo e abstract em conjunto.** Substituir a síntese
  pendente pelas respostas sustentadas a Q1–Q3. Concluir quando direção, magnitude,
  configurações, números e limitações concordarem nos três trechos e nas duas línguas,
  inclusive se não houver vantagem reativa. Manter identificada a evidência exploratória.
- [x] ~~Delimitar o papel do ITC no artigo.~~ O texto identifica o uso exploratório,
  os orçamentos heterogêneos e a equivalência de comp03 e comp15 sob renomeação das salas.
  A comparação de desempenho por método permanece uma questão da dissertação.
- [ ] **Fechar a revisão editorial após incorporar os dados.** Conferir referências e
  fontes primárias das afirmações centrais, legendas, referências cruzadas e coerência
  com a dissertação. O PDF do artigo em `ac50813` tem 15 páginas. Condensar o trabalho
  completo para o [limite de 12 páginas do SBPO](https://eventos.galoa.com.br/sbpo-2026/page/7689-informacoes-gerais)
  com as tabelas definitivas, compilar e conferir o PDF e a documentação.
  Retirar cada marcador D1–D5 somente após cumprir seu critério de fechamento.

Para discussão futura, comparar o crédito convencional, ressintonizar a variante uniforme
ou variar as iniciais são extensões com desenho próprio; não são requisitos automáticos
da ablação planejada nem campanhas autorizadas por esta lista. A aceitação institucional
pelos coordenadores também permanece distinta da redução de penalidades do modelo.

Manter as entregas locais. Qualquer escrita no Google Drive exige a permissão explícita
prévia do autor, conforme as regras de [artefatos](../AGENTS.md#outputs-e-git).

## Decisões em aberto

- **Campanha após a sintonia.** Congelar os parâmetros selecionados no plano de
  avaliação e preparar N = 20 execuções por instância na VIX,
  com sementes distintas, 180 s totais, uma thread e sequência. Preservar a melhor solução factível de
  **cada execução**, identificada por instância, configuração e semente: são 20
  melhores por instância quando N = 20. Exportar somente essas grades nos formatos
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
- **Ablação opcional, baixa prioridade:** execução adiada pelo autor. UFES aceita
  `uniforme` como controle. Mantém aquecimento sem reposição,
  sorteios, iniciais, portfólio e parâmetros; probabilidades ficam em 1/n. B delimita
  métricas; delta não atua nesse controle. A campanha deve alterar somente a seleção.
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

**O autor adiou a campanha completa.** A Tabela 9 e a Figura 3 do artigo apresentam
o BRKGA de uma chave, configuração `r02_elite002`, nas 12 instâncias UFES,
com execução na VIXNBK235659.
O [recorte de cinco sementes](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_r02_5_sementes_180s.json)
registra 55 de 60 execuções factíveis em 180 s. Em ALG_20262, as cinco buscas
esgotaram o prazo sem incumbente. As células de FO, DP e desvio percentual ficam em
branco. A dissertação também apresenta essa tabela com o desvio assinado contra o Manual.

A tabela histórica do BRKGA de duas chaves na dissertação usa duas sementes por instância.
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
Para a nova campanha na VIX, a matriz vigente tem seis instâncias de treino e seis
reservadas. Vinte sementes em cada uma das doze instâncias correspondem a **240
execuções e 12 h nominais por método**, além de preparação e persistência. O plano
completo ainda precisa ser preparado e congelado, com a configuração aplicada e
a distinção entre treino e avaliação reservada.

Na coleta histórica de duas chaves, a primeira elite **3** do irace BRKGA API de seis horas usou
população **20**, fração de elite **0,3061**, fração de mutantes **0,1050**,
probabilidade de herança elite **0,6875** e lista de candidatos de tamanho **2**.
A coleta usou motor `api_cpp`, decodificador Python determinístico, dois genes por aula,
uma população e uma thread, sem busca local. A procedência está no
[recorte das tabelas de parâmetros](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/parametros_irace_temporal.json).
A configuração foi escolhida no racing e aplicada à coleta de duas sementes.

Antes de executar, falta:

1. **Congelar a escolha e a revisão executável.** Registrar a escolha obtida no treino para
   uma chave por aula, os parâmetros completos, a origem do irace, o commit, Python 3.11.9, lock,
   compilação C++ e hashes da API/DLL. Qualquer reavaliação para escolher parâmetros
   deve ocorrer somente no treino, antes desse congelamento.
2. **Usar a VIX e auditar 20 sementes novas.** Conferir o histórico das duas
   máquinas antes de fixar os identificadores, conservando sementes de algoritmo,
   construção e irace em campos distintos. Para comparação direta com o ALNS,
   coletar ambos sob mesma máquina e protocolo; não reunir tempos da VIX e Brisingr.
3. **Conferir entradas, pesos e fixações das instâncias da matriz aprovada.** Usar os hashes atuais e
   referências compatíveis, verificadas pelo avaliador canônico. A referência de
   fixações não vira indivíduo BRKGA; a população é construída pelo próprio motor.
   Não reutilizar tempos de preparação medidos em outro equipamento.
4. **Preparar plano e comando de execução com etapas separadas.** Criar configuração
   congelada, conferência somente leitura, preparação explícita, execução, status e
   consolidação, com retomada apenas da mesma revisão e manifesto. Usar coleção nova
   em `outputs/ufes/brkga/campanhas/`, sem sobrescrever calibração ou racing. A etapa
   de conferência não pode iniciar execução. O critério é tempo total de 180 s,
   incluindo preparação e decodificação, sem teto de gerações como parada alternativa.
5. **Validar a integração antes da campanha.** Conferir orçamento e interrupção,
   propagação de erros, registro da melhor factível no prazo e preservação de fixações,
   usando Toy/treino. Não executar as seis reservadas para escolher parâmetros ou tempo.
6. **Executar somente quando solicitado e conferir a matriz completa.** Conferir todos
   os registros previstos na matriz com sementes e estado explícitos, incluindo eventuais execuções sem
   solução factível. Revalidar cada grade completa e suas seis parcelas de FO.
   Identificar as seis instâncias de treino e verificar a exposição anterior
   das seis reservadas; não declarar avaliação final independente sem essa auditoria.
7. **Consolidar a avaliação de 20 sementes.** Gerar recorte rastreável com factibilidade,
   melhor FO, média, desvio amostral, pior FO, tempos e componentes por instância.
   Publicar FO factível disponível até 180 s, indicando o número efetivo de factíveis;
   não converter ausências em zero nem em FO penalizada. Calcular `gap_M` contra a grade Manual quando houver referência compatível. Atualizar a tabela e
   legenda somente com a amostra efetivamente coletada. Preparar ZIP leve com
   manifestos, parâmetros, sementes, registros canônicos e resumo para transferência,
   sem `.venv`, compiladores ou binários desnecessários.
