# Referências: artigos e trabalhos de base

Artigos de referência e trabalhos de IC/TCC que embasam o projeto. São **fontes
externas** (não documentação do código); a documentação do projeto fica em `docs/`.

| Arquivo | O que é | Papel no projeto |
|---|---|---|
| `ALNS_Kiefer.pdf` | Kiefer, Hartl, Schnell (2017), *Adaptive large neighborhood search for the curriculum-based course timetabling problem*, Annals of OR 252(2). | Referência metodológica do ALNS para CB-CTT (base do ALNS proposto e do protocolo experimental, Tabelas 10/11). |
| `ERI-ES-2024-ARTIGO.pdf` | Lima, Maciel, Boeres, Kampke (2024), *Algoritmo ALNS aplicado ao Problema de Tabela-Horário para Cursos de Computação da UFES* (ERI-ES). | **Fundação do trabalho**: define a formulação COMP-UFES (8 restrições fortes, 6 fracas) e o ALNS inicial (2+2 operadores). |
| `Souza-TCC-MBV-GRASP.pdf` | F. G. A. de Souza, *Algoritmos para o Problema da Árvore Geradora com Quantidade Mínima de Vértices Branch* (TCC). | Referência de GRASP com α reativo e estrutura do texto. A seleção reativa de operadores se inspira nessa ideia, sem executar GRASP com α reativo no ALNS. |

> Observação: PDFs são ignorados pelo Git (`.gitignore`), estes arquivos são
> locais e não entram no versionamento.

O modelo implementado está no [guia atual](../MODELO_E_ALGORITMO.md), e os valores
publicados usados para justificar a sintonia no [espaço de busca](../espaco_de_busca.md).
