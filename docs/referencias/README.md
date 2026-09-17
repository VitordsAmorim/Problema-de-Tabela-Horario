# Referências: artigos e trabalhos de base

Artigos de referência e trabalhos de IC/TCC que embasam o projeto. São **fontes
externas** (não documentação do código); a documentação do projeto fica em `docs/`.

A seleção para o artigo, as chaves BibTeX, as correções de autoria/ano e a
recorrência conferida nos trabalhos SBPO estão no
[guia de citações](GUIA_CITACOES_ARTIGO.md). As subpastas `SBPO15` a `SBPO22`
e `Surveys` compõem o acervo de consulta; seus modelos e resultados não são
automaticamente aplicáveis à formulação atual.

| Arquivo | O que é | Papel no projeto |
|---|---|---|
| [SBPO2025_Ribeiro_ILS_SA_Voleibol.pdf](SBPO2025_Ribeiro_ILS_SA_Voleibol.pdf) | Ribeiro, Kampke e Mauri (2025), *Algoritmo híbrido Iterated Local Search e Simulated Annealing para o problema de tabela-horário de jogos da Superliga Brasileira de Voleibol*, SBPO. | **Referência prioritária para a escrita**, indicada pelo autor do projeto: organização da apresentação do problema, método e resultados experimentais. O problema esportivo e o método ILS/SA diferem do problema universitário e do ALNS deste projeto. |
| `ALNS_Kiefer.pdf` | Kiefer, Hartl, Schnell (2017), *Adaptive large neighborhood search for the curriculum-based course timetabling problem*, Annals of OR 252(2). | Referência metodológica do ALNS para CB-CTT (base do ALNS proposto e do protocolo experimental, Tabelas 10/11). |
| `ERI-ES-2024-ARTIGO.pdf` | Lima, Maciel, Boeres, Kampke (2024), *Algoritmo ALNS aplicado ao Problema de Tabela-Horário para Cursos de Computação da UFES* (ERI-ES). | **Fundação do trabalho**: define a formulação COMP-UFES (8 restrições fortes, 6 fracas) e o ALNS inicial (2+2 operadores). |
| `Souza-TCC-MBV-GRASP.pdf` | F. G. A. de Souza (2025), *Algoritmos para o Problema da Árvore Geradora com Quantidade Mínima de Vértices Branch* (TCC). | Referência de GRASP com α reativo e estrutura do texto. A seleção reativa de operadores se inspira nessa ideia, sem executar GRASP com α reativo no ALNS. |

Os PDFs diretamente nesta pasta têm uma exceção no `.gitignore` e podem ser
versionados para consulta nas outras máquinas. Essa exceção não inclui os PDFs
das subpastas; a revisão editorial não alterou essa política. São materiais de
apoio; a autoria deve ser citada.

O artigo do SBPO 2025 está cadastrado nas bibliografias do artigo e da dissertação
com a chave `ribeiro:25`, DOI [10.59254/sbpo-2025-212456](https://doi.org/10.59254/sbpo-2025-212456).
A cópia foi obtida do PDF já disponível em Downloads e conferida por SHA-256,
preservando o conteúdo original.

O modelo implementado está no [guia atual](../MODELO_E_ALGORITMO.md), e os valores
publicados usados para justificar a sintonia no [espaço de busca](../espaco_de_busca.md).
