# O que os artigos do ICCSA 2025 ensinam para a comparação entre ALNS e BRKGA

**Orientação atual para o ICCSA 2027.** O workshop escolhido é o
[Computational Optimization and Applications (COA 2027)](https://iccsa.org/workshops).
As comparações com o AAMDA 2025 documentam as versões anteriores e a amostra
original. Para o COA, avaliar a contribuição em otimização discreta, a qualidade
das comparações experimentais e a aplicação aos dois campi da UFES. O artigo
trata os bloqueios do decodificador na seção 5.7 e a discussão na 5.8.
A decisão sobre a Figura 5 está nas [pendências](../PENDENCIAS.md).

**Recomendação principal.** Abrir o artigo com a decisão que a coordenação precisa tomar.
Quanto tempo vale a pena esperar por uma grade factível e quanto melhora uma grade já
disponível? A introdução já distingue a frequência de entrega no prazo e o custo das
grades entregues. Levar a mesma lógica para a primeira frase do resumo, para as tabelas
centrais e para a conclusão.

A seleção reativa é uma contribuição de projeto do ALNS. O confronto com o BRKGA mede o
desempenho de dois métodos completos. Atribuir uma vitória à forma de premiar os operadores
exigiria um contraste controlado entre variantes do próprio ALNS. O artigo pode cumprir
sua proposta com as comparações já planejadas, desde que respeite esse limite.

**Como usar este estudo.** Antes de editar, comparar a versão em mãos com o retrato abaixo.
Aplicar as recomendações pertinentes ao trecho, conferindo a
[orientação editorial](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md),
o [protocolo de análise](../campanha_iccsa/04-avaliacao.md) e a
[procedência das tabelas](../campanha_iccsa/05-artigo.md). O andamento das coletas fica em
[Pendências](../PENDENCIAS.md). Este estudo serve de referência editorial para o artigo e a
dissertação. Não autoriza mudar experimentos, executar testes nas reservadas ou publicar dados.

## Comparação para a próxima revisão

As siglas A1–A8 e O1–O3 identificam os capítulos analisados a seguir. Os exemplos mostram
escolhas de autores publicados. A amostra não permite inferir o motivo dos aceites.

| Exemplo | Rascunho | Próxima revisão |
|---|---|---|
| A3 · Sucesso e tempo | Resumo abre com seleção | Abrir com entrega e custo no prazo |
| A7 · Ablação | Ressalva na seção 2 | Delimitar a contribuição desde o resumo |
| A2 · Representação | Dois estudos de chaves | Distinguir parâmetros comuns e sintonia própria |
| A6 · Desfechos | Tabelas históricas | Priorizar avaliações oficiais após a coleta |
| A7 · Frequência e duração | Marcos definidos | Mostrar frequência e tamanho dos ganhos |
| O1 · Objetivos em conflito | Parcelas em `comp05` | Preservar o exemplo de inversão |
| A3 e O3 · Código | Sementes e revisões | Reunir configuração, procedência e custo da sintonia |
| A6 · Comparadores | Ênfase no ALNS | Situar o decodificador na literatura de horários |
| O2 · Especialistas | Grade Manual | Distinguir custo e aceitação pelos usuários |
| Empacotamento · Efeitos | Testes planejados | Mostrar diferenças por instância |
| A6 · Figuras do método | Uma figura de dispersão | Dar prioridade ao gráfico temporal |

**Ordem sugerida.** Primeiro alinhar a pergunta e o alcance da contribuição. Em seguida,
apresentar o piloto, reforçar o contexto do BRKGA e preparar o quadro de configurações.
Após a validação da avaliação oficial, substituir os resultados provisórios, quantificar
as diferenças e voltar ao resumo e à conclusão.

## Alcance e fontes

A comparação cobre **11 capítulos da edição de 2025**. São os oito publicados sob o
[AAMDA no volume I dos workshops](https://link.springer.com/book/10.1007/978-3-031-97576-9)
e os três exemplos de otimização previamente selecionados por proximidade metodológica,
um do [COA](https://link.springer.com/book/10.1007/978-3-031-97596-7) e dois da
[conferência principal](https://link.springer.com/book/10.1007/978-3-031-97000-9).
O ano designa o evento. Ao gerar uma referência, conferir o ano bibliográfico na ficha do DOI.

Conferi a paginação, os resumos e as listas de referências dos onze capítulos na Springer.
Para **A6**, examinei também o manuscrito integral divulgado pelos autores. Para os outros
dez, não consegui confirmar o texto integral. As observações de conteúdo sobre esses dez
ficam limitadas às prévias públicas. Quantidades de tabelas, figuras, equações, execuções,
testes e pseudocódigos ausentes dessas prévias permanecem **desconhecidas**.
Dois textos integrais complementares aparecem em seção própria e ficam fora das contagens.

| Indicador | AAMDA 2025, 8 capítulos | Otimização, 3 capítulos | Rascunho em português |
|---|---:|---:|---:|
| Páginas por texto | 13 a 19 | 14 a 18 | 17 |
| Mediana de páginas | 18 | 14 | 17 |
| Referências por texto | 10 a 46 | 15 a 34 | 10 |
| Mediana de referências | 30,5 | 26 | 10 |

A extensão inclui as duas páginas extremas de cada intervalo. Os oito textos do AAMDA
somam 134 páginas, média de 16,75. Contei entradas numeradas em *References*, inclusive
software e bases de dados. A quantidade de referências mede o tamanho da lista. Para
avaliar a revisão, interessa verificar que afirmação cada fonte sustenta.

A [chamada do ICCSA 2027](https://iccsa.org/call-for-papers) define 12 a 18 páginas para
artigo completo de workshop e 8 a 11 para curto. A categoria ainda está em aberto no guia
local. As versões atuais já ocupam o limite de um artigo completo. Dois capítulos de 2025
têm 19 páginas publicadas. Essa paginação não altera a regra atual.
O [COA 2027](https://iccsa.org/workshops) inclui otimização discreta,
meta-heurísticas e estudos de caso. O prazo de submissão é **23 de março de 2027**.

## Oito estudos do AAMDA 2025

Os links levam às fichas dos capítulos. Os títulos em português identificam os assuntos.

### A1 · Detecção de anomalias em passagens ferroviárias

[Tuan et al., pp. 3–15, 30 referências](https://doi.org/10.1007/978-3-031-97576-9_1).
Os autores partem de sensores em operação, identificam a técnica de detecção com uma
máquina de vetores de suporte de uma classe e informam 96% de acurácia. A referência 26
identifica a fonte de dados. As cerca de dez mil passagens citadas caracterizam o país.
O resumo não estabelece esse número como tamanho da amostra.

**Aplicação.** Manter os denominadores visíveis. Na UFES histórica, 439 vitórias do ALNS
em 440 pares com duas grades respondem à pergunta sobre custo. A cobertura exige 480
tentativas por método. No resumo, informar a origem histórica e os 180 s antes dos números.

### A2 · Classificação de sessões com pesos por recência

[Taşgetiren et al., pp. 16–34, 38 referências](https://doi.org/10.1007/978-3-031-97576-9_2).
O estudo distingue três representações de sessões, a ponderação de eventos recentes e
quatro classificadores. Usa dados de comércio eletrônico e destaca o desempenho de modelos
LSTM. O resumo não informa a magnitude do ganho isolado da ponderação.

**Aplicação.** Separar duas perguntas sobre o BRKGA. No estudo histórico a 180 s, população
30 e lista restrita de tamanho 3 foram comuns às duas representações. Na avaliação a 78 s
cada uma passa por sintonia própria, com domínios de população de 3–16 e 3–40. Depois da
sintonia, a diferença observada inclui as escolhas de parâmetros de cada versão.

### A3 · Ordenação de provedores de nuvem

[Giommi et al., pp. 35–50, 31 referências](https://doi.org/10.1007/978-3-031-97576-9_3).
O resumo descreve a regra de ordenação existente, o custo operacional de uma tentativa
malsucedida e a combinação de previsão de sucesso com tempo de implantação. A primeira
referência aponta o código do AI-Ranker. Os autores qualificam o trabalho como em andamento.

**Aplicação.** Explicar primeiro a decisão de planejamento. Para cada prazo, a coordenação
precisa saber se recebe uma grade utilizável e qual custo resta. Uma execução sem grade
conta para a cobertura. A qualidade só pode ser medida quando há uma grade factível.
A analogia é decisória. O estudo de horários mede resultados observados, sem treinar um
preditor de sucesso.

### A4 · Impacto do turismo no patrimônio cultural

[Verdesca et al., pp. 51–69, 10 referências](https://doi.org/10.1007/978-3-031-97576-9_4).
Seis técnicas de modelagem de tópicos são examinadas pela convergência das interpretações
sobre o patrimônio. A bibliografia cobre os métodos e a avaliação de coerência dos tópicos.

**Aplicação.** Fechar cada contraste com o que os métodos têm em comum e onde divergem.
Por exemplo, as 42 grades do diagnóstico ITC são factíveis. É a composição do custo que
distingue os métodos. Em Alegre, a primeira diferença relevante já aparece na cobertura.

### A5 · Agrupamento de áreas de vegetação

[Yousif et al., pp. 70–87, 27 referências](https://doi.org/10.1007/978-3-031-97576-9_5).
O estudo compara K-means e classificação por limiares usando silhueta, índice
Davies–Bouldin e entropia. Discute o papel das variáveis e das fronteiras entre grupos.
A referência 27 identifica dados Landsat.

**Aplicação.** Formular conclusões condicionais ao perfil da instância. Em `ALG_20262`,
20 aulas dependiam de 20 posições. Em `ALG_20252`, eram 18 aulas para 20 posições. Com a
lista histórica de tamanho dois, excluir S9 na primeira escolha para ALGONUM podia consumir
uma posição indispensável. Esse diagnóstico explica a falha daquela configuração e limita
a extrapolação para outros semestres.

### A6 · Localização de falhas em repositórios de código

[Oskooei et al., pp. 88–105, 34 referências](https://doi.org/10.1007/978-3-031-97576-9_6).
O [manuscrito integral dos autores](https://doi.org/10.13140/RG.2.2.14166.77121)
tem 19 páginas e o capítulo publicado tem 18. Os localizadores seguintes são do manuscrito.

- A introdução apresenta a distância entre a linguagem do usuário e a do código. A revisão
  começa na p. 4. O método, a partir da p. 7, divide a solução em preparação e consulta.
  As figuras 2–5 ilustram o percurso entre níveis do repositório.
- Nas pp. 12–15, o estudo separa dados, comparadores, medidas e resultados. A Tabela 1,
  p. 13, caracteriza um repositório privado com 743 arquivos, nove chamados Jira e 86
  arquivos associados a falhas. A unidade de consulta importa tanto quanto o tamanho da base.
- A Tabela 2, p. 14, compara cinco alternativas em duas métricas. A proposta alcança
  0,89 em Pass@10 e 0,33 em Recall@10, contra 0,67 e 0,26 do Cursor. Encontrar pelo
  menos um arquivo relevante e recuperar o conjunto de arquivos são objetivos distintos.
  Não identifiquei teste inferencial na apresentação desses resultados.
- A conclusão começa na p. 15. O apêndice mostra exemplos de instruções e versões.
  Há seis figuras e duas tabelas. O resumo da Springer confirma as duas medidas da proposta.

**Aplicação.** Usar a Tabela 2 da UFES para caracterizar as entradas e reservar as tabelas
de desempenho para os desfechos. Mostrar lado a lado cobertura, tamanho do subconjunto
factível e custo. Levar a configuração completa para material rastreável. Assim como os
743 arquivos não criam 743 consultas independentes, dez sementes em cada uma de seis
instâncias não criam sessenta instâncias independentes.

### A7 · Detecção de anomalias em turbina a gás

[Zurlo et al., pp. 106–123, 46 referências](https://doi.org/10.1007/978-3-031-97576-9_7).
Os autores comparam o detector a um modelo em produção e discutem frequência e duração
dos falsos alarmes. Também relatam uma ablação com anomalias sintéticas na conectividade
do grafo. A comparação operacional é descrita como preliminar.

**Aplicação.** Separar quantas buscas melhoraram de quanto melhoraram. Para medir o efeito
da seleção reativa, seria preciso fixar inicial, operadores, parâmetros, sementes e orçamento
e variar apenas a regra. Comparar pares fixos de remoção e reparo responde a uma pergunta
de sensibilidade. Esse estudo adicional não integra a avaliação oficial planejada.

### A8 · Características dos sinais e classificação de modulações

[Teixeira et al., pp. 124–136, 11 referências](https://doi.org/10.1007/978-3-031-97576-9_8).
O desenho identifica os fatores do conjunto experimental de sinais QAM, incluindo número
de amostras de entrada, exemplos por ordem de modulação e taxa de sobreamostragem. O
objetivo é explicar a variação no desempenho e na generalização de uma rede convolucional.

**Aplicação.** Tornar visíveis os fatores de desenho que limitam a generalização. Relatar a
equivalência entre `comp03` e `comp15`, a exposição histórica de `ALG_20252` e o recorte de
turmas de Vitória. A sensibilidade sem `comp15` complementa a análise das sete reservadas.

## Três estudos de otimização do ICCSA 2025

### O1 · Objetivos locais e globais no escalonamento industrial

[Dos Santos, Costa e Varela](https://doi.org/10.1007/978-3-031-97596-7_12), COA,
pp. 180–193, 15 referências.
A questão é como conciliar as prioridades de cada fábrica com as da organização.
O trabalho usa NSGA-III em escalonamento distribuído e compara soluções para diferentes
combinações de objetivos. O resumo classifica os resultados como preliminares.

**Aplicação.** Explicar a perda que acompanha um ganho. Na Tabela 3 histórica, a diferença
de 1.028 pontos em `comp05` pode ser reconstituída a partir das parcelas da seção 6.1.
A convenção abaixo é custo do BRKGA menos custo do ALNS. Valores positivos favorecem o ALNS.

| ITC histórico, semente 7, 180 s | ALNS | BRKGA | Diferença em pontos |
|---|---:|---:|---:|
| Capacidade | 0 | 610 | +610 |
| Dias mínimos, já ponderados | 185 | 140 | −45 |
| Isolamento, já ponderado | 210 | 636 | +426 |
| Estabilidade de sala | 3 | 40 | +37 |
| **FO oficial UD2** | **398** | **1.426** | **+1.028** |

O BRKGA deixou nove unidades a menos de déficit de dias, dado o peso cinco. O ganho foi
insuficiente para compensar as demais parcelas. Este é um exemplo de interpretação de uma
FO escalar ponderada. O método de O1 resolve outro problema e trabalha com vários objetivos.
Não há justificativa aqui para otimizar pesos da UFES ou comparar as duas escalas de FO.

### O2 · Algoritmo genético interativo para clique máxima

[De Brito et al.](https://doi.org/10.1007/978-3-031-97000-9_6), conferência principal,
pp. 88–105, 34 referências.
Os autores combinam testes com instâncias DIMACS e uma avaliação heurística da interface por
especialistas. As referências 19 e 27 documentam esses dois fundamentos. Os 17,29% citados
no resumo dizem respeito a observações que sugeriram melhorias na ferramenta.

**Aplicação.** Distinguir três níveis de validação. O avaliador verifica a factibilidade.
O certificado MILP dá um ótimo ou limite para a mesma formulação. A comparação com a grade
Manual reconstruída mede as preferências representadas pelos pesos. A aceitação por docentes
ou coordenações exigiria observação própria. Se quiser discutir esse passo na dissertação,
o [caso da Universidade da Cidade do Cabo](https://orion.journals.ac.za/pub/article/view/769)
separa explicitamente comparação com a grade existente e validação pelos responsáveis.

### O3 · Otimização de consultas no Spark SQL

[Le](https://doi.org/10.1007/978-3-031-97000-9_13), conferência principal,
pp. 211–224, 26 referências.
O autor parte de uma limitação do otimizador existente ao considerar tempo e custo
monetário. Identifica o NSGA-G como mecanismo da extensão, cita o algoritmo anterior
na referência 14 e aponta um [repositório](https://github.com/dungltr/MOEA) na nota 2.
O resumo apresenta os experimentos como preliminares. Um link isolado não permite concluir
que todos os resultados sejam reproduzíveis.

**Aplicação.** Dizer o que veio de Kiefer, Hartl e Schnell, o que foi modificado e como a
modificação afeta o cálculo. Manter o exemplo de candidata rejeitada. Explicitar que
a regra atribui o mesmo custo aos dois operadores sorteados e que as médias dependem das
combinações observadas. Para o BRKGA, separar motor clássico, representação e decodificador
do problema. A lista de parâmetros efetivos deve permitir localizar a execução correspondente.

## Dois textos integrais de apoio

### Como relatar um ganho médio que esconde uma perda

Rasras et al. aparecem na [sessão 8B do programa](https://cyb25.iccsa.org/program/).
A [Springer os publicou em PhD Showcase](https://doi.org/10.1007/978-3-031-97657-5_21),
pp. 347–363.
Por isso o trabalho fica fora dos oito capítulos do AAMDA. No
[manuscrito aberto](https://arxiv.org/pdf/2601.10854), a introdução começa na p. 1, a
revisão na p. 3, o experimento na p. 4, a análise na p. 8 e a conclusão na p. 15.
As Tabelas 1–3 comparam variantes de três redes em UCF101. A Tabela 1, p. 8, mostra a
acurácia top-1 de 81,21% para M-MC3 e 86,10% para All-Temporal, junto a uma perda de
27,27 pontos percentuais na classe Haircut. As Tabelas 4–6 e as Figuras 4–6 aprofundam
os casos difíceis.

**Transposição para a UFES.** Juntar à vantagem em 439 dos 440 pares históricos a exceção
em `ALG_20261`, semente 314027039. O ALNS teve FO 1.815 contra 915 do BRKGA, uma perda de
900 pontos. A sobrecarga respondeu por 1.000 pontos do ALNS. Há ainda um fenômeno distinto,
as 40 buscas do BRKGA sem grade em `ALG_20262`. Relatar as duas exceções preserva tanto o
risco de uma grade cara quanto o de não entregar grade. A seção 6.3 já tem os dados.

### Como ligar desenho, pseudocódigo e inferência

O [capítulo sobre empacotamento do ICCSA 2025](https://doi.org/10.1007/978-3-031-97000-9_5)
discute a inicialização e a vizinhança em busca tabu e aceitação por limiar. Na
[versão ampliada de Landero-Nájera et al. em *Computers*](https://www.mdpi.com/2073-431X/15/5/274),
as seções 3 e 4 detalham os algoritmos e os contrastes. Os números seguintes são da
**extensão de 2026**. A seção 3.3.5 agrega 15 execuções de cada variante por instância,
sobre 324 instâncias. A Tabela 5 associa cenários e comparações. As Tabelas 6–7 apresentam
descritivas, a 8 mostra Wilcoxon e a 9 traz magnitude e intervalo por reamostragem.
A equação 3 mede esforço por contagem de soluções examinadas.

**Transposição para o projeto.** Explicitar a ligação entre pergunta, contraste e unidade de
análise. Usar segundos totais medidos na VIX e dez sementes no teste oficial. Com seis ou
sete instâncias, mostrar cada diferença é especialmente importante. Não importar a quantidade
de execuções, o indicador de esforço ou os procedimentos adicionais de inferência do artigo
ampliado. Na dissertação há espaço para pseudocódigo, tabela de configuração e análises por
instância. No artigo, preservar espaço para os dados que respondem às perguntas centrais.

## Leitura do rascunho por seção

Usei o [PDF de trabalho](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/build/rascunho_pt.pdf)
e o [fonte principal](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/rascunho_pt.tex)
de 15/12/2026, na árvore local da Brisingr com alterações prévias sobre `f67b3318`.
O PDF examinado tem SHA-256
`b923347fe4807503000fe38e5857ea8c1283616ba42da0ce95c8cfaf637c2313`.
O commit de base sozinho não reproduz essa versão. São nove seções, 17 páginas, cerca de
208 palavras no resumo, seis tabelas, uma figura, quatro equações e dez referências.
A leitura confronta o manuscrito com as tabelas e registros indicados abaixo. Não constitui
uma nova execução dos métodos nem uma auditoria de todas as grades históricas.

### Título, resumo e introdução, pp. 1–2

O título já nomeia os desfechos. A construção “com ALNS Com Seleção Reativa” repete a
preposição e deixa BRKGA sozinho na terceira linha. Uma alternativa mais curta é
*Factibilidade e custo de tabelas-horário universitárias com ALNS reativo e BRKGA*.
O exemplo de 45 alunos para 40 lugares deve continuar. Ele explica em uma passagem por
que a mesma decisão gera cinco pontos no ITC e inviabiliza a alocação na UFES.

**Exemplo de abertura para o resumo**, sem antecipar resultados oficiais.

> Quando o tempo de planejamento é limitado, com que frequência cada método entrega uma
> tabela-horário factível e qual é o custo das grades entregues? Estudamos essas perguntas
> no ITC-2007 e nos cursos de Computação da UFES. Comparamos um ALNS cuja seleção de
> operadores considera também as candidatas rejeitadas com um BRKGA de decodificação
> determinística.

No fechamento, associar a cada problema uma frase com prazo, número de instâncias,
denominador e magnitude observada. Concluir com o que se aprendeu sobre a decisão de
esperar mais. Retirar os números históricos do destaque quando os oficiais os substituírem.

### Trabalhos relacionados, pp. 2–3

A seção explica o mecanismo de Kiefer e a mudança no crédito dos operadores. Falta uma
comparação igualmente precisa do decodificador com abordagens de horários que usam chaves.
Há material aproveitável no
[capítulo de literatura](../../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch2-literatura.tex)
e na [bibliografia](../../Artigo_Dissertacao/dissertacao_mestrado/bibliografia.bib).

- Conferir [Londe et al.](https://arxiv.org/abs/2312.00961) para situar as escolhas de
  representação e hibridização. Usar a ficha publicada na bibliografia final.
- Voltar ao original de [Sena et al.](https://doi.org/10.5753/semish.2022.223191) antes de
  incorporar o contraste entre algoritmo híbrido para horários e BRKGA clássico sem busca
  local. Explicar quais componentes cada comparação inclui. Evitar transpor rankings entre
  modelos e tempos diferentes.
- Associar a [Demšar](https://www.jmlr.org/papers/v7/demsar06a.html) a justificativa do
  pareamento por conjunto. Explicar a adaptação da unidade de análise para instâncias
  de horários. A regra da campanha para matrizes incompletas vem do protocolo local.

Priorizar as fontes que sustentam decisões. Inserir os onze trabalhos de 2025 na bibliografia
apenas por terem sido aceitos no evento não ajudaria a responder à pergunta de pesquisa.

### Modelos e métodos, pp. 3–7

As equações 1–2 e a Tabela 1 distinguem as quatro parcelas oficiais do ITC das seis da UFES.
As equações 3–4 mostram a penalidade interna por faltantes e as probabilidades reativas.
Os [métodos](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/metodos_pt.tex) já trazem
exemplos numéricos de inserção e reparo. Eles explicam uma decisão melhor que uma lista
de todos os operadores.

Se houver espaço, usar um esquema curto do ciclo que costuma gerar dúvida. Após o reparo,
registrar o custo interno para ambos os operadores, mesmo em caso de rejeição. Distinguir
a decisão sobre a grade corrente da preservação da melhor factível e mostrar quando se
atualizam as probabilidades. Conferir a ordem no código da revisão descrita. No BRKGA,
explicitar que a referência das aulas fixas preserva alocações obrigatórias e não fornece
a população inicial. Um pseudocódigo completo é opcional no artigo.

### Desenho e resultados, pp. 7–14

A seção 5 já inclui a preparação no relógio, identifica máquina e revisão e explica o
pareamento. Para a versão de submissão, usar uma linha por configuração com identificador,
parâmetros efetivos, origem, custo de seleção e custo da inicialização. Distinguir semente
de construção, de busca e do irace. Diferenciar o instante da primeira grade factível do
instante da melhor grade. A coluna de tempo da Tabela 3 histórica mede o segundo.

| Coleta | Evidência do rascunho | Interpretação permitida |
|---|---|---|
| ITC, diagnóstico | 21 × 2 × 1 = 42 buscas | Uma observação por método e instância |
| ITC, chaves | 21 × 2 × 6 = 252 buscas | Efeito da representação sob parâmetros comuns |
| UFES, 48 h | 12 × 2 × 40 = 960 buscas | Desempenho daqueles perfis por semestre |

As duas coletas do [ITC](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/resultados_itc_pt.tex)
usaram a Brisingr. A da
[UFES](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/resultados_ufes_pt.tex)
usou a VIXNBK235659. Todas tiveram 180 s por execução. Os perfis da UFES foram selecionados
com 180 s para o ALNS e 600 s para o BRKGA. A dispersão do ALNS histórico na UFES mede
variação da busca a partir de uma inicial fixa por instância. Dizer isso junto aos resultados.

**Leitura visual.** As Tabelas 3 e 4 ocupam boa parte das pp. 9 e 10. Ambas têm 21 linhas
de instâncias. A Tabela 4 reúne 12 colunas em corpo de 8 pt. Evitar acrescentar outra
configuração no mesmo espaço. Na Tabela 5, p. 11, o mesmo traço designa duas situações
distintas. Preferir “s/r” para referência Manual indisponível e “0/40” na cobertura, com
custo indefinido quando a busca não entregou grade. A Figura 1, p. 12, já distingue os
métodos em cinza, informa quartis e registra o caso sem grade. Preservar esses recursos
e explicar a escala de raiz quadrada sempre que a figura for usada.

### O que a seção 8 já pode mostrar com dados de treino

O rascunho explica o cálculo temporal com um exemplo hipotético. Há um resultado real
disponível no [piloto UFES](../campanha_iccsa/02-piloto-ufes.md) da revisão `2477d81`.
Somei as contagens por instância no grupo `ufes.por_instancia` do
[JSON](../../outputs/acervo/ufes/derivados/pilotos_iccsa_vix/selecionados/diagnostico_pilotos.json).
São seis instâncias de treino com três sementes por método.
A unidade é a mesma trajetória observada em três marcos.

| Piloto UFES | Factíveis em 180/360/480 s | Melhoraram 180→360 | 360→480 | 180→480 |
|---|---|---:|---:|---:|
| ALNS reativo | 18/18 em cada marco | 7/18 | 2/18 | 7/18 |
| BRKGA de uma chave | 18/18 em cada marco | 18/18 | 11/18 | 18/18 |

**O que muda para a coordenação?** Neste treino, esperar além de 180 s refinou grades já
disponíveis. Nenhuma busca obteve a primeira grade nesse intervalo. O BRKGA reduziu o custo
mais vezes no trecho final e o ALNS terminou com menor FO nos 18 pares aos 480 s. A maior
mediana de redução do BRKGA entre 360 e 480 s foi 4,26% em `ALG_20241`. A do ALNS foi zero
em cada instância. A frequência de melhora, sua magnitude e a qualidade ao fim do prazo
respondem a perguntas diferentes.

Os intervalos não podem ser somados, pois uma busca pode melhorar duas vezes. Em
`ALG_20241` as medianas do BRKGA passam de 220 a 215 pontos. Calcular 5/220 daria 2,27%.
A estatística de 4,26% vem de calcular a redução percentual de cada trajetória e só depois
tomar a mediana. Usar a mesma ordem de cálculo nas legendas e na dissertação.

A decisão de manter o horizonte UFES em 4.757 iterações vem de um estudo térmico separado.
Na [sintonia ITC](../campanha_iccsa/03-sintonia-itc.md), as duas rodadas do ALNS usaram
298 e 293 chamadas de 300 solicitadas por rodada. O registro de nove candidatas descreve
a entrada na seleção. Para todos os métodos, conferir o resultado da seleção e o recibo
de cada rodada antes de preencher a configuração final.

### Avaliação oficial, discussão e conclusão, pp. 14–17

A seção 8.3 já prevê Wilcoxon, Friedman e Holm. O próximo passo editorial é vincular cada
conclusão à sua comparação, de acordo com o [plano ICCSA](../campanha_iccsa/README.md).

| Questão | Unidade de comparação | Evidência esperada |
|---|---|---|
| ITC, 78 s | 7 instâncias × 10 sementes | ALNS × BRKGA de uma chave |
| ITC, 78 s | Mesmos 7 blocos | Uma × duas chaves após sintonia própria |
| UFES, 480 s | 6 instâncias × 10 sementes | ALNS × BRKGA de uma chave |

São **210 buscas ITC e 120 UFES** previstas na VIX. As 70 buscas do BRKGA de uma chave
no ITC participam dos dois contrastes. Contá-las uma vez no total. Apresentar a análise
principal nas sete instâncias e a sensibilidade em seis sem `comp15`. Na UFES, registrar
a exposição anterior e manter a comparação restrita às configurações congeladas.

1. Em cada instância, informar quantas das dez buscas entregaram grade no prazo. Separar
   falha técnica, interrupção e busca concluída sem incumbente. Mostrar as três situações
   antes de interpretar a FO. Não substituir a ausência de grade por zero ou por um custo
   interno do algoritmo.
2. Para cada método, informar média, mediana, desvio padrão amostral, melhor e pior FO das
   grades factíveis, com o respectivo número de observações. Indicar quantos pares permitem
   a comparação direta. Se os conjuntos de sementes divergirem, distinguir as médias
   condicionais de cada método das diferenças nos pares com duas grades.
3. Com matriz integralmente factível, usar as médias das dez FOs por método e instância.
   Apresentar magnitudes por bloco, em pontos e com sinal definido. Usar Wilcoxon pareado
   para dois métodos quando aplicável. Para as três configurações ITC, seguir Friedman e
   ajuste de Holm nos contrastes pareados da família. Com matriz incompleta, manter cobertura
   e qualidade condicional conforme o protocolo. Evitar alegar equivalência a partir de um
   resultado sem significância.
4. Separar ótimo certificado, limite inferior, melhor grade conhecida e referência Manual.
   Com referência zero, relatar a distância em pontos. Interpretar as diferenças com as
   parcelas de cada modelo. Conferir se o resumo e a conclusão ainda se sustentam quando
   o leitor vê as falhas, os empates e os casos desfavoráveis.

## Como acomodar a revisão e aproveitar o trabalho na dissertação

**Artigo.** Substituir parte do histórico em vez de acrescentar outra seção de resultados.
Uma distribuição possível para um artigo completo é reservar três páginas para abertura
e literatura, quatro para modelos e métodos, duas para desenho e configuração, cinco para
resultados, duas para discussão e conclusão e até duas para referências e declarações.
O total de 18 é um teto de planejamento. Conferir no LNCS depois da tradução.

- Manter as Tabelas 1–2 se continuarem necessárias à leitura dos modelos. Reduzir as atuais
  Tabelas 3–5 a exemplos históricos identificados, preservando os originais. Usar o espaço
  para os sete casos de teste ITC, os seis da UFES e o piloto temporal identificado como
  treino. Se houver pouco espaço, reservar o detalhamento por semente ao material de apoio.
- Transformar a Tabela 6 de previsão em quadro de configurações e esforço efetivo quando
  as evidências estiverem disponíveis. Integrar o protocolo da seção 8 ao desenho e os
  resultados validados à seção 6. Conferir a correspondência com as
  [tabelas previstas](../campanha_iccsa/05-artigo.md).
- Para visualizar o piloto, mostrar cobertura e redução nos mesmos marcos. Se a cobertura
  permanecer constante, uma frase basta. Usar o espaço visual para diferenças de custo
  pareadas por instância. Evitar ligar pontos anteriores à primeira grade factível.
- O [modelo inglês](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/modelo_en.tex)
  já abre com a pergunta sobre entrega, mas ainda coloca a UFES antes do ITC em várias
  seções. No fechamento pelo autor, harmonizar a ordem ITC → UFES, os denominadores e as
  limitações com a versão validada. Conferir a declaração de uso de IA e a revisão humana.

**Dissertação.** Aproveitar a extensão para explicar por que cada decisão experimental
foi tomada e onde a evidência deixa de ser comparável.

- Na [metodologia](../../Artigo_Dissertacao/dissertacao_mestrado/capitulos/metodos.tex),
  aproveitar os pseudocódigos e o fluxograma já existentes. Relacionar sorteio, penalidade
  por faltantes, aceitação e atualização da melhor factível com o código correspondente.
  Descrever também a seleção da aula, a lista restrita e o tratamento de uma lista vazia.
- Na [avaliação](../../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch4-avaliacao.tex),
  identificar a divisão ITC 7/7/7 como histórica e a de 14/7 como a do ICCSA. Explicar o
  papel de cada partição na escolha de parâmetros. Distinguir as duas coletas UFES a 180 s.
  Na campanha de 24 h, com vinte sementes por instância, o ALNS entregou 240/240 grades
  e o BRKGA, 220/240. Na de 48 h, usada no artigo, com quarenta sementes por instância,
  os valores foram 480/480 e 440/480, respectivamente. A igualdade das proporções não
  justifica somar os lotes nem trocar os denominadores.
- Nas [conclusões](../../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch5-conclusoes.tex),
  separar a comparação entre métodos completos de uma pergunta futura sobre a seleção
  reativa. Distinguir vantagem na FO, disponibilidade de grade e eventual aceitação pelos
  responsáveis. Conservar as evidências históricas com seus limites e destacar separadamente
  os resultados oficiais quando certificados.
- As matrizes comuns atuais estão em [tabelas](../../Artigo_Dissertacao/tabelas/),
  nos arquivos `instancias_ufes.tex`, `itc_diagnostico_21.tex` e `itc_brkga_chaves_21.tex`.
  Preservar os dados históricos quando a nova tabela responder a outra pergunta.
  Conferir os consumidores de cada arquivo antes da troca e recompilar os documentos
  afetados conforme o [guia dos agentes](../../AGENTS.md).

**Critério para encerrar a revisão.** Um leitor deve conseguir localizar a comparação,
o orçamento, a configuração, as instâncias, o número de buscas com e sem grade e a fonte
de cada valor destacado. Deve também conseguir explicar uma exceção e dizer até onde a
conclusão vale. Se isso ainda exigir consultar o código, falta informação no texto ou na
legenda correspondente.
