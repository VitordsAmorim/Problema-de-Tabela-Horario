# Construtivos Implementados

Este documento descreve os algoritmos construtivos usados no pipeline
experimental do projeto. Todos eles seguem a mesma estrutura geral de
construcao incremental da grade: a cada iteracao, uma aula ainda nao alocada
e escolhida, seus candidatos viaveis sao filtrados pelas restricoes hard, e
uma alocacao definitiva e feita sem backtracking global.

A diferenca entre os construtivos esta principalmente na forma como o
candidato final, isto e, a combinacao de horario, recurso e professor, e
selecionado para a aula escolhida.

## `guloso`

Nome recomendado em texto academico:

**Heuristica construtiva deterministica baseada em MRV e LCV aproximado.**

Tambem pode ser chamado de:

- **Guloso MRV+LCV**
- **Construtivo MRV-LCV**
- **Construtivo orientado por restricoes**
- **Greedy MRV+LCV heuristic**

Este construtivo e guloso porque constroi a solucao incrementalmente, tomando
decisoes locais definitivas sem revisitar alocacoes anteriores. No entanto, ele
nao e um guloso simples do tipo "primeiro horario disponivel". A sua decisao e
guiada por duas heuristicas classicas de problemas de satisfacao de restricoes.

Primeiro, a proxima aula e escolhida por **MRV dinamico** (*Minimum Remaining
Values*): a cada iteracao, o algoritmo recalcula os candidatos viaveis das
aulas pendentes e seleciona a aula mais restrita, isto e, aquela com menor
numero de opcoes disponiveis.

Depois, para a aula escolhida, o candidato e selecionado por **LCV aproximado**
(*Least Constraining Value*): entre os candidatos viaveis, escolhe-se aquele
que tende a eliminar menos possibilidades das demais aulas ainda nao alocadas.
Essa estimativa e feita contando conflitos potenciais com os dominios
restantes.

Assim, a caracteristica central deste metodo nao e apenas ser guloso, mas ser
um construtivo deterministico orientado por restricoes, combinando MRV para a
escolha da variavel e LCV aproximado para a escolha do valor.

## `aleatorio`

Nome recomendado em texto academico:

**Heuristica construtiva estocastica baseada em MRV com selecao aleatoria de
candidato viavel.**

Tambem pode ser chamado de:

- **Construtivo MRV-aleatorio**
- **Guloso estocastico com MRV**
- **MRV com escolha aleatoria uniforme**
- **Randomized MRV constructive heuristic**

Este construtivo preserva a mesma logica de escolha da aula usada pelo
`guloso`: a proxima aula e selecionada por MRV dinamico, priorizando a aula
mais restrita no estado atual da solucao parcial.

A diferenca esta na escolha do candidato. Depois de filtrar todas as opcoes
que violariam restricoes hard, o algoritmo escolhe aleatoriamente uma das
opcoes viaveis. Se houver apenas uma opcao viavel, ela e escolhida diretamente.

Esse metodo serve como baseline estocastico. Ele permite observar quanto da
qualidade da solucao vem apenas da estrategia MRV de escolha das aulas e quanto
depende da regra usada para escolher o candidato final.

## `fo_gulosa_cpp`

Nome recomendado em texto academico:

**Heuristica construtiva gulosa baseada em MRV e menor impacto incremental na
funcao objetivo.**

Tambem pode ser chamado de:

- **Construtivo MRV+DeltaFO**
- **Guloso por menor impacto na FO**
- **MRV com selecao por funcao objetivo**
- **Objective-aware greedy constructive heuristic**

Este construtivo tambem escolhe a proxima aula por MRV dinamico, assim como os
demais. A diferenca esta na escolha do candidato para a aula selecionada.

Para cada candidato viavel, o algoritmo realiza uma avaliacao incremental:
aloca temporariamente a aula, calcula a funcao objetivo da solucao parcial e
desfaz a alocacao. Ao final, escolhe o candidato que produz o menor valor de
funcao objetivo naquele passo. Em caso de empate, a escolha e feita de forma
aleatoria entre os candidatos empatados, respeitando a seed configurada.

Esse construtivo e mais diretamente orientado pela qualidade da solucao do que
o `guloso` MRV+LCV. Enquanto o LCV estima indiretamente o impacto de um
candidato sobre as alocacoes futuras, este metodo mede diretamente o impacto
nas penalidades soft ja capturadas pela funcao objetivo.

No codigo, o nome `fo_gulosa_cpp` indica que esta estrategia foi usada como
equivalente ao comportamento do construtor implementado em C++ (`construtor_ic`).
A implementacao e Python puro. Desde 2026-07-15 o dispatcher tambem aceita o
alias `fo_gulosa` (o nome canonico `fo_gulosa_cpp` foi mantido).

## `fo_elite`

Nome recomendado em texto academico:

**Heuristica construtiva semi-gulosa baseada em MRV e selecao aleatoria dentro
da elite da funcao objetivo.**

Tambem pode ser chamado de:

- **Construtivo MRV+elite FO**
- **Semi-guloso por funcao objetivo**
- **MRV com lista restrita de candidatos**
- **GRASP-like constructive heuristic**

Este construtivo combina a avaliacao por funcao objetivo do `fo_gulosa_cpp`
com uma etapa de diversificacao estocastica. A proxima aula continua sendo
escolhida por MRV dinamico.

Para a aula escolhida, todos os candidatos viaveis sao avaliados de acordo com
o impacto incremental na funcao objetivo. Em vez de selecionar sempre o melhor
candidato, o algoritmo ordena os candidatos pelo valor obtido, forma uma elite
com os melhores candidatos e sorteia aleatoriamente um deles.

O tamanho da elite e controlado pelo parametro `--elite`. Por exemplo,
`--elite 0.5` considera os 50% melhores candidatos viaveis. O conjunto elite
sempre possui pelo menos um candidato.

Esse metodo busca equilibrar intensificacao e diversificacao: ele tende a
escolher candidatos bons segundo a funcao objetivo, mas evita repetir sempre a
mesma decisao gulosa. Por isso, pode ser entendido como uma estrategia
semi-gulosa, proxima da ideia de lista restrita de candidatos usada em metodos
do tipo GRASP.

## Resumo Comparativo

| Nome no codigo | Escolha da aula | Escolha do candidato | Natureza |
| --- | --- | --- | --- |
| `guloso` | MRV dinamico | LCV aproximado | Deterministica, orientada por restricoes |
| `aleatorio` | MRV dinamico | Aleatoria uniforme entre viaveis | Estocastica, baseline randomizado |
| `fo_gulosa_cpp` | MRV dinamico | Menor impacto incremental na FO | Gulosa orientada pela funcao objetivo |
| `fo_elite` | MRV dinamico | Aleatoria dentro da elite da FO | Semi-gulosa, com diversificacao |

## Apelidos Legados

O dispatcher do solver tambem aceita alguns nomes antigos por compatibilidade:

| Apelido | Equivale a |
| --- | --- |
| `construtivo2` | `aleatorio` |
| `construtivo3` | `fo_gulosa_cpp` |
| `construtivo4` | `fo_elite` |
| `fo_gulosa` | `fo_gulosa_cpp` (alias novo, 2026-07-15) |

