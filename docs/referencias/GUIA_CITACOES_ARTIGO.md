# Referências selecionadas para a escrita do artigo

Revisão do acervo local em 14/09/2026. A seleção considera a relação com o modelo
e com o algoritmo implementado, não apenas a frequência de citação.
Preserva as constatações bibliográficas e editoriais daquela edição; a organização
documental de 17/09 não realizou uma nova revisão da literatura nem sincronizou os textos.
As chaves abaixo estão em
[`tabela_horario.bib`](../../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.bib).

## O que aproveitar dos artigos de apoio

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

## Obras incorporadas ou mantidas no texto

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

## Recorrência confirmada no acervo SBPO

Foram inventariados 48 PDFs: 33 exemplares de artigos SBPO e 15 outros materiais
(artigos, revisões, dissertação, tese e cópias). Foi feita triagem de títulos,
seções e bibliografias, seguida de leitura dirigida dos trabalhos mais próximos.
Não é uma revisão sistemática nem uma contagem da literatura mundial.

As ocorrências abaixo foram conferidas pelo título da obra nas bibliografias
extraídas, e não pela simples presença do sobrenome. São **mínimos confirmados**:
o PDF `SBPO15/142895.pdf` tem extração textual defeituosa. Citações repetidas
dentro do mesmo arquivo contam uma vez; exemplares locais não equivalem
necessariamente a publicações independentes.

| Obra | Arquivos SBPO com ocorrência confirmada |
|---|---|
| Schaerf, *A survey of automated timetabling* — 12 | `SBPO15/142757`, `142769`, `142999`, `143094`; `SBPO16/155834`, `156748`; `SBPO17/168562`, `169038`, `169308`; SBPO20 `122645`; SBPO22 `157349`, `157428`. |
| Lewis, *A survey of metaheuristic-based techniques…* — 3 | `SBPO16/155834`; `SBPO17/168562`; SBPO22 `157428`. |
| Kirkpatrick, *Optimization by simulated annealing: Quantitative studies* (1984) — 4 | `SBPO15/142999`; `SBPO16/155834`; `SBPO17/168562`; SBPO22 `157428`. |
| Kirkpatrick, Gelatt e Vecchi, *Optimization by simulated annealing* (1983) — 2 | SBPO20 `122558`; artigo de Ribeiro et al. (2025). |
| López-Ibáñez et al., *The irace package…* — 1 | Artigo de Ribeiro et al. (2025). |

Em arquivos de 2016/2017, o survey de Schaerf aparece com ano 1995, mas volume
13 e páginas 87–127 correspondem à edição de 1999. Não propagamos esse ano.
Os artigos de Kirkpatrick de 1983 e 1984 são obras diferentes. O texto atual usa
o de 1983; não precisa citar ambos apenas para ampliar a bibliografia.

## Correções e referências para outra etapa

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

Os intervalos de calibração são decisões do protocolo atual. Fontes e argumentos
específicos estão também em [`espaco_de_busca.md`](../espaco_de_busca.md).
Os resultados da corrida com seis cortes analisada nessa revisão são exploratórios. Novas citações
e figuras explicativas não mudam essa limitação experimental.
