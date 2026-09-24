# Referências bibliográficas

PDFs de consulta e guia de citação do artigo e da dissertação. São fontes externas, não
documentação do código. As chaves estão em
[`tabela_horario.bib`](../../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.bib).
O modelo implementado está em [modelo](../MODELO_E_ALGORITMO.md) e os valores publicados que
ancoram a sintonia em [espaço de busca](../espaco_de_busca.md).

## Trabalhos de base

| Arquivo | O que é | Papel no projeto |
|---|---|---|
| [SBPO2025_Ribeiro_ILS_SA_Voleibol.pdf](SBPO2025_Ribeiro_ILS_SA_Voleibol.pdf) | Ribeiro, Kampke e Mauri (2025), *Algoritmo híbrido Iterated Local Search e Simulated Annealing para o problema de tabela-horário de jogos da Superliga Brasileira de Voleibol*, SBPO. | **Referência prioritária para a escrita**, indicada pelo autor do projeto: organização da apresentação do problema, método e resultados experimentais. O problema esportivo e o método ILS/SA diferem do problema universitário e do ALNS deste projeto. |
| `ALNS_Kiefer.pdf` | Kiefer, Hartl, Schnell (2017), *Adaptive large neighborhood search for the curriculum-based course timetabling problem*, Annals of OR 252(2). | Referência metodológica do ALNS para CB-CTT (base do ALNS proposto e do protocolo experimental, Tabelas 10/11). |
| `ERI-ES-2024-ARTIGO.pdf` | Lima, Maciel, Boeres, Kampke (2024), *Algoritmo ALNS aplicado ao Problema de Tabela-Horário para Cursos de Computação da UFES* (ERI-ES). | **Fundação do trabalho**: define a formulação COMP-UFES (8 restrições fortes, 6 fracas) e o ALNS inicial (2+2 operadores). |
| `Souza-TCC-MBV-GRASP.pdf` | F. G. A. de Souza (2025), *Algoritmos para o Problema da Árvore Geradora com Quantidade Mínima de Vértices Branch* (TCC). | Referência de GRASP com α reativo e estrutura do texto. A seleção reativa de operadores se inspira nessa ideia, sem executar GRASP com α reativo no ALNS. |

As subpastas `SBPO15` a `SBPO22` e `Surveys` são acervo de consulta: 48 PDFs, 33 deles artigos
SBPO (triagem de 14/09, não revisão sistemática). Seus modelos e resultados não se aplicam
automaticamente à formulação atual. Só os PDFs desta pasta têm exceção no `.gitignore`; os das
subpastas ficam locais.

## O que aproveitar na escrita

- **Ribeiro, Kampke e Mauri (SBPO 2025):** sequência introdução, literatura,
  modelagem, método, calibração, resultados e conclusão; separação dos
  pseudocódigos e exemplos de movimento. O problema esportivo e a configuração
  ILS/SA não são os do presente trabalho.
- **Lima et al. (ERI-ES 2024):** antecedente direto COMP-UFES, construção seguida
  de ALNS e ilustração da destruição/reconstrução. Explicitar as diferenças
  operacionais atuais, sobretudo janelas, sobrecarga e pesos comuns às instâncias.
- **Segatto et al. (SBPO 2015, `SBPO15/142999.pdf`):** explicar o movimento e
  sua relação com a vizinhança. A cadeia de Kempe daquele GRASP não é um
  operador ativo do nosso ALNS.
- **Monteiro et al. (SBPO 2017, `SBPO17/168562.pdf`):** separar algoritmo
  genérico e adaptação, ilustrar movimentos e reunir parâmetros em tabela.
- **Kampke e Müller (SBPO 2022, `SBPO22/galoa-proceedings--sbpo-2022--157428.pdf`):**
  distinguir análise de movimentos de resultados globais de uma meta-heurística.
  O atual racing não é uma ablação de operadores.

As duas novas figuras do artigo são próprias. O exemplo de movimentação contém
alocações prescritas e foi conferido pelo avaliador canônico. Não é uma trajetória
observada do ALNS. O gerador está em
[`gerar_figuras_metodo_artigo.py`](../../scripts/analises/gerar_figuras_metodo_artigo.py);
as figuras e o pequeno registro de validação ficam em
[`figuras/metodo/`](../../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/figuras/metodo/).

## Obras citadas

| Chave | Obra | Uso pertinente e limite |
|---|---|---|
| `schaerf:99` | Schaerf (1999), *A survey of automated timetabling*. Artificial Intelligence Review, 13, 87–127. | Classificação dos problemas e distinção entre regras. Não atribuir automaticamente um teorema de complexidade à nossa formulação. |
| `lewis:08` | Lewis (2008), *A survey of metaheuristic-based techniques for University Timetabling problems*. OR Spectrum, 30, 167–190. [DOI](https://doi.org/10.1007/s00291-007-0097-0). | Tratamento das restrições e diversidade de métodos. Ano da edição: 2008; publicação eletrônica em 2007. |
| `bettinelli:15` | Bettinelli, Cacchiani, Roberti e Toth (2015), *An overview of curriculum-based course timetabling*. TOP, 23, 313–349. [Editora](https://link.springer.com/article/10.1007/s11750-015-0366-z). | Situar CB-CTT e explicar diferenças da formulação local, como capacidade rígida e ausência de mínimo de dias. |
| `rocha:13` | Walace de Souza Rocha (2013), *Algoritmo GRASP para o Problema de Tabela-horário de Universidades*. Dissertação, UFES. | Antecedente local de GRASP, SA e Path Relinking. |
| `segatto:15` | Segatto, Boeres, Rangel e Kampke (2015), *Um Algoritmo GRASP com Cadeia de Kempe Aplicado ao Problema de Tabela-horário para Universidades*. SBPO, 2643–2654. | Antecedente local e descrição de vizinhança; não afirmar que foi implementado no nosso solver. |
| `monteiro:17` | Monteiro, Kampke, Bissoli e Mauri (2017), *Algoritmo Híbrido Iterated Local Search e Simulated Annealing para o Problema de Tabela-Horário de Universidades*. SBPO. | Comparação conceitual de método e apresentação de movimentos. Não comparar FOs de formulações distintas. |
| `lima:24` | Lima, Maciel, Boeres e Kampke (2024), *Algoritmo ALNS Aplicado ao Problema de Tabela-Horário para Cursos de Computação da UFES*. ERI-ES. | Antecedente direto do modelo COMP-UFES e do ALNS. O PDF local fundamenta o conteúdo; as métricas atuais devem ser definidas explicitamente. |
| `ropke:06` | Ropke e Pisinger (2006), *An adaptive large neighborhood search heuristic for the pickup and delivery problem with time windows*. Transportation Science, 40, 455–472. | Estrutura ALNS, destruição e reparo. A atualização por recompensas discretas não é a seleção reativa de produção. |
| `pisinger:10` | Pisinger e Ropke (2010), *Large neighborhood search*. Handbook of Metaheuristics, 399–420. | Referencial do esquema geral de busca em vizinhança ampla. |
| `kiefer:17` | Kiefer, Hartl e Schnell (2017), *Adaptive large neighborhood search for the curriculum-based course timetabling problem*. Annals of Operations Research, 252, 255–282. [DOI](https://doi.org/10.1007/s10479-016-2151-2). | ALNS para CB-CTT, operadores e valores que ancoram parâmetros. Não atribuir ao artigo os intervalos completos que escolhemos. |
| `prais:00` | Prais e Ribeiro (2000), *Reactive GRASP: An application to a matrix decomposition problem in TDMA traffic assignment*. INFORMS Journal on Computing, 12, 164–176. | Fundamento da adaptação reativa por qualidade média; aqui a escolha é entre operadores. |
| `souza:25` | Filipe Gomes Arante de Souza (2025), *Algoritmos para o Problema da Árvore Geradora com Quantidade Mínima de Vértices Branch*. TCC, UFES. | Algoritmo 7 e equações 3.19–3.20: inspiração direta da implementação reativa. O problema original é de árvores, não de horários. |
| `kirkpatrick:83` | Kirkpatrick, Gelatt e Vecchi (1983), *Optimization by simulated annealing*. Science, 220, 671–680. [Editora](https://www.science.org/doi/10.1126/science.220.4598.671). | Critério probabilístico de aceitação. A proteção lexicográfica da incumbente é uma decisão adicional deste projeto. |
| `lopez-ibanez:16` | López-Ibáñez et al. (2016), *The irace package: Iterated racing for automatic algorithm configuration*. Operations Research Perspectives, 3, 43–58. [DOI](https://doi.org/10.1016/j.orp.2016.09.002). | Racing e configuração automática; não garante suficiência de 2.400 avaliações. |
| `ribeiro:25` | Ribeiro, Kampke e Mauri (2025), *Algoritmo híbrido Iterated Local Search e Simulated Annealing para o problema de tabela-horário de jogos da Superliga Brasileira de Voleibol*. SBPO. [Anais](https://proceedings.science/p/212456?lang=pt-br). | Organização do texto e precedente de calibração por irace; não transferir conclusões esportivas. |

## Cautelas

- O PDF de Rocha identifica **Walace de Souza Rocha, 2013**, não “Wallace Souza,
  2018”. A entrada antiga não correspondia ao documento e foi corrigida no `.bib`
  do artigo para `rocha:13`.
- A tese de Kampke é da **UFES, 2020**, sobre limitantes inferiores; a entrada
  antiga apontava outra instituição, título e ano. A entrada correta `kampke:20`
  fica disponível, mas não foi incluída artificialmente no texto: será útil quando
  discutirmos limites inferiores e gaps.
- A folha de rosto e a aprovação do TCC de Souza indicam **2025**. O artigo
  cita esse ano. Comentários históricos do solver ainda mencionam 2024; não foram
  alterados nesta revisão editorial nem foram modificadas fontes congeladas.
- Blum e Roli (2003), Feo e Resende (1995) e trabalhos sobre outros métodos são
  leituras complementares. Só acrescentar uma citação se ela fundamentar uma
  afirmação concreta que permaneça no texto. Frequência não substitui pertinência.
- A biblioteca da dissertação não foi sincronizada nesta edição do artigo.
  Quando revisarmos a dissertação, aplicar as mesmas correções bibliográficas.
- Existem duas obras de Prais e Ribeiro de 2000. A do `.bib` é *Reactive GRASP*, INFORMS
  JoC 12:164-176; o TCC de Souza cita a outra, *Parameter variation in GRASP procedures*,
  Investigación Operativa 9:1-20.
- No acervo SBPO, o survey de Schaerf aparece às vezes com ano 1995, mas volume 13 e páginas
  87-127 são da edição de 1999. Kirkpatrick 1983 e 1984 são obras diferentes; o texto usa 1983.
- Não atribuir a artigos intervalos de parâmetros que eles não publicam (ver espaço de busca).

## A acrescentar

Verificadas na auditoria do artigo de 15/09/2026 (versão completa no Project,
`claude/auditoria_artigo_20260915_completa.md`):

- Turkeš, Sörensen e Hvattum (2021), EJOR 292(2):423-442, DOI 10.1016/j.ejor.2020.10.045
  (meta-análise da camada adaptativa do ALNS).
- Bellio, Ceschia, Di Gaspero, Schaerf e Urli (2016), C&OR 65:83-92, DOI 10.1016/j.cor.2015.07.002.
- Fialho, Da Costa, Schoenauer e Sebag (2010), Ann. Math. AI 60(1-2):25-64, DOI 10.1007/s10472-010-9213-y.
- Thierens (2005), GECCO'05:1539-1546, DOI 10.1145/1068009.1068251.
- Burke et al. (2013), JORS 64(12):1695-1724, DOI 10.1057/jors.2013.71.
- de Werra (1985), EJOR 19(2):151-162.
- Battiti e Tecchiolli (1994), ORSA JoC 6(2):126-140, DOI 10.1287/ijoc.6.2.126.

Não verificadas, conferir antes de inserir: Brélaz (1979) volume e páginas; Di Gaspero,
McCollum e Schaerf (2007) número do relatório; Windras Mara et al. (2022) autores;
Birattari et al. (F-Race).
