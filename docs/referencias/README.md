# Referências

Fontes externas para a dissertação e o artigo; não descrevem o código atual.
Chaves verificáveis na [bibliografia da versão SBPO preservada](../../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.bib)
e na [bibliografia da dissertação](../../Artigo_Dissertacao/dissertacao_mestrado/bibliografia.bib).
A preparação bibliográfica do artigo segue as
[orientações LNCS do ICCSA 2027](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).
A revisão é narrativa e articula formulações, mecanismos e validade experimental;
não declara uma busca bibliográfica sistemática exaustiva.

Antes de editar o artigo ou a dissertação, consultar o
[estudo comparativo dos artigos do ICCSA 2025](comparacao_iccsa_2025.md).
Ele reúne a análise dos oito trabalhos do AAMDA e de três estudos de otimização,
com exemplos para a redação, a apresentação dos resultados e a discussão dos limites.
O destino atual é o [COA 2027](https://iccsa.org/workshops). Preservar a identificação
dos trabalhos publicados no AAMDA 2025 como amostra histórica. Nas próximas revisões,
avaliar a contribuição em otimização combinatória e a aplicação universitária.

| Trabalho | Uso |
|---|---|
| Lima et al., ERI-ES 2024 | Antecedente COMP-UFES; 180 s e cinco execuções por instância (p. 8); explicitar diferenças da formulação vigente |
| Kiefer, Hartl e Schnell, 2017 | O Algoritmo 1 e a Seção 3.1 fundamentam a comparação dos seletores. A Seção 3.3.1 descreve o reparo em duas etapas e a Tabela 10 avalia a retirada de um operador por vez. |
| Turkeš, Sörensen e Hvattum, 2021 | Benefício médio da adaptação no ALNS; motivação da ablação |
| Pei et al., 2025 | Seleção adaptativa de operadores e estratégias de crédito |
| Ribeiro, Kampke e Mauri, SBPO 2025 | Organização do artigo e calibração; problema esportivo distinto |
| Souza, TCC 2025 | Inspiração da seleção reativa; não executamos GRASP |
| Ceschia, Di Gaspero e Schaerf, 2023 | Variantes e referências de benchmarks |
| Ceschia et al., 2026 | Referência para as melhores grades externas de comp05 e comp12 na discussão do diagnóstico ITC. |
| Bonutti et al., 2012; Bettinelli et al., 2015 | Formulações CB-CTT, infraestrutura de validação, métodos e limites |
| Gonçalves e Resende, 2011; Toso e Resende, 2015 | BRKGA clássico e separação entre motor e decodificador |
| López-Ibáñez et al., 2016; Cawley e Talbot, 2010 | Configuração automática, separação entre seleção e avaliação e viés de seleção |
| OptHub, Universidade de Udine | Catálogo UD2 e soluções externas; comp05 = 283 e comp12 = 289 |
| Demšar, 2006 | Comparações pareadas entre conjuntos |
| De Coster et al., 2022 | Diversidade das instâncias do CB-CTT e equivalência de comp03 e comp15. [Artigo](https://doi.org/10.1007/s10951-021-00701-x) |
| Thompson et al., 2023 | Comparação com a grade manual e avaliação pelos responsáveis pelo curso na Universidade da Cidade do Cabo. [Artigo](https://doi.org/10.5784/39-2-769) |
| Fan et al., 2026 | Na dissertação, a Tabela 9 fundamenta a discussão sobre atribuir crédito ao par de destruição e reparo. [Artigo](https://doi.org/10.3390/systems14101289) |

PDFs principais nesta pasta; subpastas são consulta bibliográfica. Só citar fontes que
sustentem afirmações concretas. Valores finais publicados não justificam atribuir ranges
inteiros ao autor. Melhores valores conhecidos não comprovam ótimo nem tempo comparável.
O capítulo de literatura da dissertação reúne uma síntese comparativa das fontes
e explicita quais perguntas exigem avaliação própria no projeto. A revisão da versão SBPO
concentra essa discussão na contribuição do ALNS reativo e no alcance das comparações.
O crédito convencional por eventos de sucesso e a média dos custos das candidatas são
descritos como mecanismos distintos. A comparação reativa--uniforme avalia a retirada da
adaptação em uma configuração congelada; ela não compara regras adaptativas diferentes
nem variantes ressintonizadas separadamente. O ERI-ES é antecedente institucional em prosa
na versão SBPO, sem confronto numérico entre modelos e entradas distintos.

Pei, Mei, Liu, Zhang e Yao, *Adaptive Operator Selection for Meta-Heuristics: A Survey*,
IEEE Transactions on Artificial Intelligence, 6(8):1991–2012, 2025, DOI
[10.1109/TAI.2025.3545792](https://doi.org/10.1109/TAI.2025.3545792), fundamenta o
posicionamento da seleção de operadores; sua revisão não comprova a novidade ou a eficácia
da regra implementada neste projeto.

Precisões: Rocha é Walace de Souza Rocha (2013); Kampke é tese UFES (2020);
Souza é TCC (2025); Schaerf, volume 13, pp. 87–127, é edição de 1999.
`Reactive GRASP` e `Parameter variation in GRASP procedures` são obras distintas de
Prais e Ribeiro (2000). Conferir a obra efetivamente citada.
Bonutti (2012) é Alex Bonutti; a fonte primária é o artigo de DOI
`10.1007/s10479-010-0707-0`. Para Kiefer (2017), conferir o método no PDF primário:
a resolução por CPLEX da Seção 2.3 é distinta dos reparos da Seção 3.3.
