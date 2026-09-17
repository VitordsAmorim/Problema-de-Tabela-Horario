# Auditoria científica do artigo SBPO 2026, 15/09/2026

> Registro histórico da edição de 15/09/2026. Diagnósticos, caminhos e números de
> linha abaixo se referem àquele estado; não são uma nova auditoria da versão atual.
> A reorganização posterior está em [Migração UFES](MIGRACAO_UFES.md), e os comandos
> vigentes em [Experimentos](EXPERIMENTOS.md). O conteúdo do parecer foi preservado.

Objeto: `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex` (47.298 bytes, 6.112 palavras
de texto corrido após remoção de comandos LaTeX, contado por script), `tabela_horario.bib`,
`resultados/provisorios_20260914/`, confrontados com o código de `timetable/`, `tuning/irace/`,
`config/` e com os artefatos da campanha em `outputs/campanhas/`.

**Nenhum arquivo de código, configuração, instância ou experimento foi alterado.**
As únicas escritas desta sessão foram este documento e sua cópia no projeto.

---

## Veredito

O artigo está tecnicamente honesto e editorialmente disciplinado em um grau que não é comum:
ele declara limitações que a maioria dos autores esconde (corrida contaminada, ausência de ablação,
médias no treino não sendo estimativa de generalização, resultados de outra semântica não
reaproveitados). Essa é a sua maior força e deve ser preservada.

O que o impede de ser submetido não é redação. São três coisas:

1. **A contribuição central não está demonstrada e a literatura mais próxima sugere que ela pode
   não existir.** O artigo propõe a seleção reativa de operadores como mecanismo do método, mas não
   a compara com nada. Kiefer et al. (2017), Tabela 11, mediram exatamente essa ablação no mesmo
   problema: seleção uniforme de operadores deteriora 2,42%, e **seleção uniforme sem os operadores
   de ruído melhora 0,26%** em relação ao ALNS adaptativo completo. Turkeš, Sörensen e Hvattum (2021)
   fizeram a meta-análise da camada adaptativa do ALNS. Um revisor com essas duas referências na mão
   pergunta, na primeira página do parecer, por que não há um braço sem adaptação.
2. **A métrica do resumo não sustenta conclusão nenhuma.** "X% melhores que as soluções iniciais"
   mede o quanto o ALNS melhora o próprio ponto de partida. Com os dados do próprio projeto, esse
   número vale 21,64%, 35,32%, 48,87% ou 91,81% conforme a instância, a forma de agregar e qual
   construtivo é tomado como base (contas na seção Entregável 7). Um número que varia por fator 4
   conforme escolhas arbitrárias do autor não é resultado.
3. **Não há referência externa alguma: nem limite inferior, nem melhor valor conhecido, nem método
   concorrente.** Todos os custos são absolutos, em uma formulação local, sem gap. O `.bib` já traz
   `kampke:20`, a tese sobre limitantes inferiores para PTHU, e ela não é citada.

Ordem recomendada: (1) rodar a ablação da seleção reativa, que é barata e decide se o artigo tem
tese; (2) trocar a métrica do resumo; (3) fechar formulação, κ e ν no texto, que é reprodutibilidade
pura; (4) ampliar trabalhos relacionados e bibliografia; (5) só então reescrever.

Nível de maturidade atual, na minha avaliação: **estrutura e honestidade de artigo pronto, evidência
de relatório técnico interno.** Submetido hoje, seria rejeitado por insuficiência de evidência, não
por erro.

---

## 0. O que este artigo está propondo atualmente

Reconstrução a partir dos fontes, sem interpretação generosa.

**Problema.** Problema de Tabela-Horário Universitária (PTHU) na formulação institucional COMP-UFES,
herdada de Lima, Maciel, Boeres e Kampke (2024). É uma variante *curriculum-based* no sentido de que
currículos agrupam disciplinas que não podem coincidir, mas não é CB-CTT do ITC-2007: acrescenta
professor como variável de decisão, tipo de ambiente (sala versus laboratório), turnos, aulas fixas
e distinção obrigatória/optativa; e move capacidade de sala de soft (ITC-2007) para hard. Mínimo de
dias de trabalho, que é soft no ITC-2007, é lido e não imposto.

**Formulação.** Não há modelo de programação inteira. O artigo define a solução como função total
$s: A \to D\times H\times R\times P$ sobre aulas atômicas $a\in A$, com $s(a)=(d_a,h_a,r_a,p_a)$, e
apresenta oito condições de admissibilidade H1 a H8 (completude e domínio, elegibilidade do docente,
conflitos acadêmicos, ocupação de recurso, tipo e capacidade, indisponibilidade, fixações, turnos
obrigatórios pela união). A escolha do professor é por aula, não por disciplina.

**Função objetivo.** $FO(s)=\sum_{j=1}^{6}w_j\phi_j(s)$, com pesos congelados e iguais entre
instâncias, $(w_1,\dots,w_6)=(5,5,50,100,100,1000)$: estabilidade de sala, estabilidade de horário,
períodos vagos do professor, compactação de currículo (aulas isoladas), optativas fora do turno,
sobrecarga do professor (manhã mais noite no mesmo dia, e noite seguida de manhã no dia seguinte).
Todas as seis são contagens de ocorrências. Para estados parciais, a busca usa
$F(s)=FO(s)+\pi|A\setminus A(s)|$ e uma ordem lexicográfica
$\chi(s)=([s\notin\mathcal S],\,|A\setminus A(s)|,\,FO(s))$ para proteger a incumbente.

**Método.** Duas etapas separadas por arquivo em disco. Etapa `construir`: quatro heurísticas
(guloso por restrição com MRV/LCV, aleatório, guloso pela FO de inserção, seleção em elite), escolha
lexicográfica, persistência com hash. Etapa `alns`: ALNS com 16 destrutivos e 11 reparos, tamanho de
destruição $k=\min\{|A(s)|,\max(k_{\min},\mathrm{round}(\rho_d|A(s)|))\}$ com $k_{\min}=3$, aceitação
por Simulated Annealing com $T_0=XF_0/\ln 2$ e resfriamento geométrico derivado de
$\rho=T_{\min}/T_0$, e cadeia de ejeção (chamada "explosão") só no construtivo. Não há relocate nem
swap independentes.

**Seleção reativa.** Duas distribuições independentes, uma para destruição e outra para reparo.
Aquecimento por sorteio sem reposição até cada operador ter ao menos uma observação. A cada $B$
iterações, $M_i$ é a média de $F(s')$ das candidatas geradas com o operador $i$ **no segmento**,
$q_i=(1/\max\{M_i,\varepsilon\})^{\delta}$ e $\Pi_i=q_i/\sum_j q_j$. Operadores sem observação
recebem a média aritmética das médias dos usados. Destrutivo e reparo recebem o **mesmo** $F(s')$.
A inspiração declarada é o GRASP com $\alpha$ reativo (Prais e Ribeiro, 2000; Souza, 2025).

**Sintonia.** irace 4.4.3, dez parâmetros reais/inteiros com escalas linear e log, racing elitista
com Friedman, `firstTest=10`, `mu=20`, `maxExperiments=2400`, `testNbElites=0`, treino em ALG_20232
e VIX_20232 (2023/2), teste temporal reservado em ALG_20241 e VIX_20241.

**Resultados apresentados.** Um piloto de 12 configurações, um ensaio irace de 750 avaliações com
reavaliação das elites em dez sementes novas, e uma corrida de 2.399 avaliações declarada
exploratória por seis avaliações truncadas por suspensão do Windows. Nenhum teste estatístico.
Nenhum gap.

**Contribuições que o artigo parece pretender.** Lendo a introdução e a Tabela 1: integração do
portfólio ao mecanismo reativo, preservação explícita da melhor solução factível, separação entre
preparação da inicial e busca, e avaliação incremental das seis componentes. O próprio artigo
declara que a contribuição isolada de cada operador não foi estabelecida por ablação.

**Leitura crítica desta síntese.** Das quatro contribuições declaradas, três são propriedades de
engenharia de software (separação de etapas, proteção lexicográfica da incumbente, avaliação
incremental). São boas decisões, mas um revisor de periódico não as considera contribuição
científica: são o que se espera de uma implementação correta. A única candidata a contribuição
científica é o mecanismo reativo aplicado a operadores, e é justamente a que não tem evidência.

---

## Entregável 1: Diagnóstico geral

### Pontos fortes reais

| # | Ponto | Por que conta |
|---|---|---|
| F1 | Delimitação bibliográfica explícita (Tabela 1, "origem do método") | Raro e defensável. Cada elemento do método aponta a fonte e declara em que a implementação difere. Isso desarma a acusação mais comum em artigo de metaheurística aplicada, a de reempacotar o método alheio. |
| F2 | Declaração das limitações antes de o revisor as encontrar | Corrida contaminada, ausência de ablação, médias no treino enviesadas, valores publicados sob outra semântica não reutilizados. |
| F3 | Rastreabilidade forte | Hash de instância, de perfil de pesos e de modelo em cada execução; iniciais congeladas por campanha; manifesto de campanha com versões de Python, R e irace e as dependências fixadas. Verificado em `outputs/campanhas/irace_oficial_2400/manifesto.json`. |
| F4 | Separação treino/teste **temporal** e não aleatória | Sintoniza em 2023/2 e reserva 2024/1. É afirmação de generalização mais forte que um sorteio, e está corretamente implementada: `testNbElites = 0` no `scenario.txt`, então o irace não toca no conjunto reservado durante o racing. |
| F5 | Correspondência texto/código do modelo | Confirmei as seis softs e as oito condições duras linha a linha contra `timetable/evaluation/` e `timetable/constraints/`. Estão corretas (detalhe no Entregável 5). |
| F6 | Ausência de risco de plágio | Comparação de n-gramas de 8 palavras entre o `.tex` normalizado e os 48 PDFs de `docs/referencias` extraídos: **1 único n-grama compartilhado**, "iterated local search ils com simulated annealing sa", que é nome de método. Método e script descritos na seção final. |

### Fragilidades, por gravidade

| ID | Fragilidade | Classe | Grau |
|---|---|---|---|
| C1 | Seleção reativa sem ablação, com literatura próxima sugerindo efeito nulo ou negativo | científica/experimental | CRÍTICO |
| C2 | Métrica do resumo ("X% melhor que a inicial") não é resultado científico | científica | CRÍTICO |
| C3 | Nenhum gap, nenhum limite inferior, nenhum comparador externo | experimental | CRÍTICO |
| C4 | $\kappa$ e $\nu$ sintonizados e nunca definidos no texto | metodológica/matemática | CRÍTICO |
| C5 | Função de custo entregue ao irace descrita de forma incorreta | metodológica | CRÍTICO |
| A1 | Sem variáveis de decisão formais; impede limite inferior e gap | matemática | ALTO |
| A2 | Crédito confundido entre destrutivo e reparo, declarado mas não medido | metodológica | ALTO |
| A3 | Orçamento igual em iterações não é orçamento igual em trabalho | experimental | ALTO |
| A4 | Nenhum teste estatístico em nenhuma comparação | experimental | ALTO |
| A5 | Nomenclatura fora da terminologia consolidada de Adaptive Operator Selection | científica/bibliográfica | ALTO |
| A6 | Lacunas bibliográficas fundadoras e metodológicas (lista no Entregável 3) | bibliográfica | ALTO |
| A7 | Introdução sem lacuna, hipótese, contribuições numeradas nem organização | estrutural | ALTO |
| A8 | Trabalhos relacionados curtos, descritivos, sem comparação crítica | estrutural | ALTO |
| M1 | Colisão de símbolos com Kiefer et al. ($\delta$, $\eta$, $\kappa$) | matemática | MÉDIO |
| M2 | Observações fortes dos dados provisórios não exploradas ($\eta$ e $\nu$ colapsados; parentesco das elites) | experimental | MÉDIO |
| M3 | Pesos soft sem justificativa nem análise de sensibilidade | metodológica | MÉDIO |
| M4 | Parâmetros do racing omitidos (`mu`, `targetRunnerRetries`, `digits`) | experimental | MÉDIO |
| M5 | "14% do horizonte uniforme" calculado com $B=100$, mas $B$ é sintonizado | textual | MÉDIO |
| M6 | Quatro construtivos apresentados como característica, sendo que um domina sempre | científica | MÉDIO |
| B1 | Resumo com marcador `\resultadoapreencher` e macro `\pendente` ativa | editorial | BAIXO |
| B2 | Instância Toy citada no protocolo e ausente de qualquer resultado | editorial | BAIXO |
| B3 | Modelo exato do processador não informado | editorial | BAIXO |

### Riscos científicos

- **Risco de tese vazia.** Se a ablação mostrar que seleção uniforme empata com a reativa sob mesmo
  orçamento, o artigo perde sua única contribuição candidata. Isso não é motivo para não fazer a
  ablação: é motivo para fazê-la **agora**, antes de reescrever. Um resultado negativo bem medido,
  publicado com Wilcoxon pareado e tamanho de efeito, é publicável no SBPO e replica em contexto
  brasileiro o achado de Kiefer et al. (2017) e de Turkeš et al. (2021). Um resultado negativo
  descoberto por um revisor não é.
- **Risco de sobreajuste de hiperparâmetro ao conjunto de treino.** Dez parâmetros, duas instâncias
  de treino. Seis repetições medem robustez à semente, não à instância. O `train.txt` já declara essa
  limitação; o artigo precisa declará-la também, com o número: **duas instâncias, dez parâmetros**.
- **Risco de conclusão sobre uma amostra de tamanho 1.** As cinco elites vêm de uma corrida e, pelo
  `dados.json`, têm parentesco: 124 e 105 são filhas de 88; 88 e 135 são filhas de 68. Não são cinco
  observações independentes. O artigo diz "as cinco configurações não são cinco corridas
  independentes"; pode dizer melhor, nomeando os pais.

### Riscos metodológicos

- Crédito idêntico para destrutivo e reparo (A2). O artigo declara, mas a consequência é que
  qualquer ordenação de operadores pela $\Pi_i$ final é inválida. O artigo já evita essa ordenação,
  o que está correto; falta medir o tamanho do confundimento.
- Orçamento em iterações (A3). Configurações com $\rho_d$ e $k_r$ maiores fazem mais trabalho por
  iteração. O próprio `tuning/irace/target_runner.py` documenta a contrapartida no cabeçalho. Está
  ausente do artigo.
- Iniciais fixas. A busca sempre parte do mesmo ponto por instância. Isso reduz variância, o que é
  bom para o racing, mas significa que o método nunca foi testado a partir de pontos de partida
  diferentes. Limitação a declarar.

---

## Entregável 2: Revisão seção por seção

Formato: **estado atual → problema → impacto → recomendação → referências úteis**, com grau e classe.

### Título

**Estado.** "Adaptive Large Neighborhood Search com Seleção Reativa de Operadores para o Problema de
Tabela-Horário Universitária".

**Problema.** O título anuncia a seleção reativa como o diferencial, e o artigo não a avalia. Além
disso, "Tabela-Horário Universitária" sem qualificação sugere o problema genérico, enquanto o estudo
é sobre uma formulação institucional específica, não comparável ao ITC-2007. *(BAIXO, editorial;
vira ALTO se o título permanecer prometendo o que os experimentos não entregam.)*

**Recomendação.** Duas alternativas, conforme o resultado da ablação:

- Se a ablação for favorável: manter o título e acrescentar o escopo, por exemplo
  "*Seleção reativa de operadores em um ALNS para o Problema de Tabela-Horário Universitária:
  calibração automática e avaliação em instâncias reais da UFES*".
- Se a ablação for nula ou negativa: reposicionar para o que o trabalho de fato entrega, por exemplo
  "*Calibração automática por irace de um ALNS com portfólio ampliado para o Problema de
  Tabela-Horário Universitária da UFES*".

### Resumo e abstract

**Estado.** Contexto, problema, método e critério de aceitação estão presentes. A frase de resultado
é um molde: "soluções, em média, X% melhores que as soluções iniciais".

**Problema.** Três, e o primeiro é CRÍTICO.

1. *(CRÍTICO, científica)* A métrica escolhida não é interpretável. Cálculo com os próprios dados do
   projeto, usando a elite 124 (Tabela 4 do artigo) contra as iniciais salvas
   (`outputs/campanhas/irace_oficial_2400/construtivos/*/melhor.json`):
   - ALG_20232: $(1685-1320{,}36)/1685 = 21{,}64\%$
   - VIX_20232: $(565-135)/565 = 76{,}11\%$
   - média aritmética das duas instâncias: $48{,}87\%$
   - redução agregada (soma das FO): $35{,}32\%$
   - se a base fosse o **pior** construtivo em ALG_20232 (FO 16.125): $91{,}81\%$

   O mesmo experimento produz 21,64%, 35,32%, 48,87% ou 91,81% conforme escolhas do autor. Números
   conferidos por mim a partir dos JSON de construtivos e da Tabela 4 do artigo.
2. *(ALTO, científica)* Falta protocolo no resumo: número de execuções, sementes, critério de parada.
3. *(MÉDIO, editorial)* Não há uma frase de conclusão que responda à pergunta do trabalho.

**Impacto.** O resumo é o que o revisor lê primeiro. Prometer percentual sobre a própria inicial
sinaliza, para quem conhece a área, que não há comparador.

**Recomendação.** Substituir a frase de resultado por três elementos verificáveis: (i) factibilidade
em todas as execuções; (ii) FO média e desvio por instância, com número de sementes; (iii) o
resultado da ablação, seja qual for o sinal. Se quiser manter um percentual, que seja **por
instância**, com o denominador nomeado, e nunca uma média entre instâncias de escalas diferentes.

**Referências úteis.** Bettinelli et al. (2015) para o argumento de por que FO absoluta de formulação
local não é comparável; Turkeš et al. (2021) para o enquadramento da ablação.

### Introdução

**Estado.** Três parágrafos. Contextualiza a distinção hard/soft, cita Schaerf (1999) e Lewis (2008),
declara objetivo e delimita o escopo. Termina com um parágrafo de contribuições em prosa.

**Problemas.**

- *(ALTO, estrutural)* Não há **lacuna** explícita. O texto diz o que faz, não o que a literatura
  ainda não resolveu. Uma introdução de artigo precisa da sequência: o problema importa, a literatura
  chegou até aqui, falta isto, este trabalho faz isto.
- *(ALTO, estrutural)* Não há **hipótese**. O trabalho testa o quê? Formulável: "distribuições de
  seleção adaptadas pela qualidade média absoluta das candidatas produzem soluções melhores, sob
  mesmo orçamento, que seleção uniforme, em instâncias reais de PTHU".
- *(ALTO, estrutural)* Contribuições em prosa, não numeradas, e três das quatro são propriedades de
  implementação, não contribuições. Ver seção 0.
- *(MÉDIO, estrutural)* Não há parágrafo de organização do artigo.
- *(MÉDIO, científica)* Não há justificativa de por que o problema institucional merece investigação
  própria, existindo o ITC-2007. A justificativa existe e é boa (sala como restrição rígida, turnos,
  laboratórios, professor como variável), mas está espalhada na Seção 2.
- *(BAIXO, bibliográfica)* A complexidade do problema nunca é mencionada. `even:76` está no `.bib` e
  não é citado.

**Recomendação.** Reescrever em cinco parágrafos: (1) o problema e seu custo institucional;
(2) o que a literatura consolidou, com as três linhas relevantes (formulações de benchmark,
metaheurísticas para PTHU, configuração automática); (3) a lacuna, formulada como pergunta;
(4) o que este trabalho faz e a hipótese que testa; (5) contribuições numeradas e organização.
Sobre as contribuições, listar no máximo três e só as que os experimentos sustentarem.

**Referências úteis.** de Werra (1985) e Schaerf (1999) para fundação; Even, Itai e Shamir (1976)
para complexidade (já no `.bib`); Di Gaspero, McCollum e Schaerf (2007) para o ITC-2007;
Bellio et al. (2016) e López-Ibáñez et al. (2016) para configuração automática em timetabling.

### Revisão da literatura e delimitação

**Estado.** Duas subseções, cerca de 1,5 página, mais a Tabela 1 de origem do método. Cobertura:
Schaerf, Lewis, Bettinelli, Rocha, Segatto, Monteiro, Lima, Ropke e Pisinger, Pisinger e Ropke,
Kiefer, Prais e Ribeiro, Souza, Kirkpatrick, López-Ibáñez, Ribeiro et al.

**Problemas.**

- *(ALTO, estrutural)* É o padrão "autor A fez X, autor B fez Y" que o próprio briefing quer evitar,
  no bloco UFES. Não há comparação crítica: nenhum parágrafo diz por que uma abordagem funcionou
  melhor que outra, ou o que falhou.
- *(ALTO, bibliográfica)* Famílias de método inteiras estão ausentes: hyper-heuristics, Adaptive
  Operator Selection, VNS, LNS além de Ropke e Pisinger, algoritmos genéticos, LAHC, programação
  inteira. No acervo local, hyper-heuristics aparece em 9 de 48 arquivos de referência e é ignorado
  pelo artigo.
- *(ALTO, científica)* Não existe posicionamento da seleção reativa dentro de AOS. Ver A5 e o
  Entregável 6.
- *(MÉDIO, bibliográfica)* O ITC-2007 é discutido sem citar sua definição original. O artigo cita
  `bettinelli:15` (um survey) para falar do "modelo clássico do ITC-2007". A fonte primária é
  Di Gaspero, McCollum e Schaerf (2007).
- *(MÉDIO, estrutural)* Não há tabela comparativa de trabalhos. O SBPO valoriza, e ela organiza o que
  hoje é prosa.

**Recomendação.** Reorganizar por tema, não por autor, em quatro blocos: (a) formulações e
benchmarks; (b) metaheurísticas para PTHU, com o bloco UFES como caso especial; (c) LNS/ALNS e
seleção de operadores; (d) configuração automática. Acrescentar uma tabela com colunas
*trabalho, variante, método, instâncias, forma de calibração, o que reporta*. Essa tabela resolve
simultaneamente a falta de comparação crítica e a falta de posicionamento.

**Referências úteis.** Ver Entregável 3, coluna "onde entra".

### Formulação implementada

Tratada em detalhe no Entregável 5. Resumo: **matematicamente correta e fiel ao código**, com dois
buracos (variáveis de decisão e definição de $\kappa$/$\nu$) e uma oportunidade forte (ligar $\phi_4$
à *curriculum compactness* do ITC-2007, que é literalmente a mesma contagem).

### Método implementado

**Estado.** Preparação da inicial com pseudocódigo, destruição/reparo/aceitação, seleção reativa com
pseudocódigo, avaliação incremental e rastreabilidade. Duas figuras próprias.

**Problemas.**

- *(CRÍTICO, metodológica)* $\kappa$ e $\nu$ aparecem na Tabela 2 de calibração e **nunca são
  definidos**. No código, $\kappa$ governa o sorteio dentro de cada destrutivo sobre a lista ordenada
  de candidatos, $\mathrm{idx}=\lfloor n\cdot U^{\kappa}\rfloor$ com $U\sim\mathcal U[0,1)$
  (`timetable/solver/alns_destroy_ops.py:129` e `:144`), que é o parâmetro de determinismo de
  Ropke e Pisinger (2006) e é o mesmo $\kappa$ de Kiefer et al. (2017). $\nu$ é ruído inteiro somado
  à prioridade de reinserção, `base += rng.randint(-ν, +ν)` (`timetable/solver/alns.py:827-828`),
  aplicado sobre as regras *saturation degree* e *largest degree*. Sem essas duas definições o método
  não é reimplementável.
- *(ALTO, metodológica)* As regras de prioridade SD e LD do reparo em duas etapas não são descritas
  no artigo, nem citadas. SD é a regra de Brélaz (1979).
- *(MÉDIO, estrutural)* A explosão (cadeia de ejeção) é descrita sem citação. `glover:96` e `rego:98`
  estão no `.bib`, sem uso, e o próprio `timetable/solver/config.py` registra que o nome consagrado é
  *ejection chain*.
- *(MÉDIO, textual)* A frase "Em 200 iterações, a atualização da última iteração não influencia uma
  escolha posterior" é resíduo de um protocolo anterior de 200 iterações. No protocolo atual de 740
  ela não se aplica e confunde.
- *(MÉDIO, matemática)* "A distribuição inicial permanece uniforme durante cerca de 14% dele" usa
  $B=100$. Com $B$ sintonizado e elites entre 128 e 137, a fração real é 17,3% a 18,5%
  ($128/740$ e $137/740$, conta minha), e o número de atualizações cai de 7 para 5
  ($\lfloor 740/137\rfloor$).
- *(BAIXO, matemática)* Vale registrar que a formulação de Prais e Ribeiro usa
  $q_i=(\hat z/M_i)^{\delta}$, com $\hat z$ a incumbente. Como $\hat z^{\delta}$ é fator comum, ele
  se cancela na normalização e $\Pi_i$ é idêntico ao da forma $q_i=(1/M_i)^{\delta}$ aqui usada.
  Dizer isso em uma frase mostra domínio e justifica a simplificação em vez de deixá-la parecer
  um desvio.

**Recomendação.** Acrescentar uma subseção curta "Parâmetros dos operadores" com $\kappa$, $\nu$,
$\eta$, $p_{\max}$ e $k_r$ definidos formalmente, cada um com uma frase de por que existe e de quem
veio. Isso resolve C4, parte de A6 e a colisão de notação de uma vez.

**Referências úteis.** Ropke e Pisinger (2006) para $\kappa$ e ruído; Kiefer et al. (2017) para os
valores de referência; Brélaz (1979) para SD; Glover (1996) e Rego (1998) para a cadeia de ejeção.

### Avaliação computacional: instâncias, ambiente e protocolo

**Estado.** Muito bom, e o melhor pedaço do artigo em reprodutibilidade. Instâncias de treino e
teste, iniciais com FO nomeadas, ambiente com versões, orçamento, paralelismo, tipo de teste do
racing.

**Verificações minhas, todas confirmadas contra os artefatos:**

| Afirmação do artigo | Fonte verificada | Resultado |
|---|---|---|
| FOs iniciais 1685, 565, 400, 285 | `construtivos/*/melhor.json` | confere exatamente |
| 740 iterações, teto 2.400 s | `rodada_01/rodada.json`, `TT_IRACE_ITERS`, `TT_IRACE_TEMPO_MAX_S` | confere |
| quatro avaliações simultâneas | `rodada.json`, `--parallel 4` | confere (o `scenario.txt` declara 6; a linha de comando sobrepõe) |
| Python 3.11.9, R 4.6.1, irace 4.4.3, Windows build 26200, 12 CPUs lógicas | `manifesto.json`, `rodada.json` | confere |
| 21,38 h de parede | `execucao.json`: 2026-09-13T14:40:12Z a 2026-09-14T12:03:08Z | confere |
| seis cortes com 572, 688, 542, 1, 551, 520 iterações | `rodada_01/avisos_orcamento.log` | confere |
| nenhuma chamada truncada pertence às elites | avisos apontam configs 165 a 168, 170, 171; elites 124, 88, 135, 105, 151 | confere |
| racing elitista, Friedman, primeira comparação após dez avaliações | `scenario.txt`: `elitist=1`, `testType="friedman"`, `firstTest=10` | confere |
| avaliação no reservado desativada | `scenario.txt`: `testNbElites=0` | confere |

**Problemas.**

- *(ALTO, experimental)* A frase "o target-runner devolve a FO" está incorreta. O custo é
  $\mathrm{custo} = FO_{best} + 10^{6}\cdot|A\setminus A(s^*)|$, e $10^{12}$ se houver violação dura
  (`tuning/irace/target_runner.py:123`, `:126`, `:212`). Com FO típica de 1.320 em ALG_20232, uma
  aula fora pesa cerca de 758 vezes a FO inteira (conta minha: $10^6/1320$), ou seja, na prática a
  função de custo é lexicográfica. Isso importa porque $\pi$, a penalidade **interna** de aceitação,
  está sendo sintonizada no intervalo $[100;10^4]$: a separação entre a penalidade interna
  sintonizada e a penalidade externa fixa é um acerto de desenho que impede o configurador de
  "ganhar" baixando $\pi$, e precisa estar escrito.
- *(ALTO, experimental)* Orçamento igual em iterações não é orçamento igual em esforço. O próprio
  `target_runner.py` documenta que $\rho_d$ e $k_r$ maiores fazem mais trabalho por iteração e que
  a unidade mais justa seria o número de avaliações da função objetivo, que não existe hoje.
  Esse parágrafo precisa ir para o artigo como limitação, e a evidência já está nos dados: a elite 24
  do ensaio ganhou 0,86% de FO ao custo de +38,8% de tempo em ALG ($79{,}25/57{,}10$, conta minha)
  e +32,6% em VIX ($67{,}60/50{,}97$).
- *(MÉDIO, experimental)* Faltam `mu = 20`, `targetRunnerRetries = 2`, `digits = 6` e a composição do
  `train.txt` (duas instâncias repetidas seis vezes cada). `digits = 6` explica por que a Tabela 3
  tem seis casas decimais e evita que pareça precisão espúria.
- *(MÉDIO, experimental)* `firstTest = 10` no irace conta **instâncias** (pares instância-semente),
  não "avaliações por candidata". Redigir com precisão.
- *(MÉDIO, experimental)* `max_iters_sem_melhoria = 741` desativa a parada por estagnação no
  protocolo de sintonia. O Algoritmo 2 menciona "critério de parada antecipada" sem dizer que, nas
  avaliações do racing, ele está inativo.
- *(BAIXO, editorial)* Modelo do processador ausente. O manifesto registra "Intel64 Family 6 Model
  186 Stepping 3"; nomear o modelo comercial ajuda a comparação futura.
- *(BAIXO, editorial)* A instância Toy é citada no protocolo e não aparece em resultado nenhum.

### Espaço de busca e calibração

**Estado.** Tabela 2 com os dez parâmetros, domínios, escalas e referência. Confrontei com
`tuning/irace/scenarios/alns_reativo_740/parameters.txt` e `default.txt`: **os dez parâmetros, os dez
domínios, as quatro escalas logarítmicas e os dez valores de referência conferem exatamente.**

**Problemas.**

- *(MÉDIO, matemática)* Colisão de símbolos com a fonte citada. Em Kiefer et al. (2017), Tabela 3,
  $\delta=3$ é o parâmetro de decaimento do *destroy limit*, $\eta=1{,}3$ é o controle de excesso de
  alunos isento de penalidade no reparo *2-stage mean*, e $\kappa=5$ é o controle de seleção dos
  destrutivos. Aqui $\delta$ é o expoente reativo, $\eta$ é ruído de inserção e $\kappa$ coincide.
  Como o artigo escreve "os valores de Kiefer et al., $\kappa=5$ e ruídos 0,04 e 6", o leitor que for
  conferir vai encontrar três símbolos com significados diferentes. Uma nota de rodapé resolve.
- *(MÉDIO, bibliográfica)* A justificativa dos intervalos aparece só como "hipótese de busca". É
  honesto, mas o artigo pode fazer melhor citando a prática consolidada: Bellio et al. (2016)
  calibraram SA para CB-CTT com racing e discutem escolha de domínios; López-Ibáñez et al. (2016)
  discutem o efeito da escala.
- *(BAIXO, textual)* "O intervalo de $B$ oferece cinco a nove atualizações e 5 a 8,75 observações
  uniformes esperadas por destrutivo": corretos ($740/140=5{,}29$, $740/80=9{,}25$, $80/16=5$,
  $140/16=8{,}75$). Falta o lado do reparo: 7,27 a 12,73 ($80/11$ e $140/11$).

### Ensaios preparatórios, corrida exploratória, elites provisórias

Tratados no Entregável 7.

### Consolidação e rastreabilidade

**Estado.** Descreve o plano das dez corridas válidas, a regra de reunião das elites e a ordem
treino/reavaliação/teste reservado. É a melhor seção de planejamento do artigo.

**Problema.** *(MÉDIO, experimental)* O plano diz "sob regra e orçamento de reavaliação definidos
antes dessa comparação", mas não os define. Um revisor lê isso como promessa não cumprida.
Definir agora, no texto: quantas sementes, qual teste, qual correção para comparações múltiplas
(serão muitas elites), qual tamanho de efeito.

**Recomendação.** Pré-registrar a regra no próprio artigo. Sugestão concreta: reunir as elites das
dez corridas, remover duplicatas exatas, reavaliar cada uma contra a referência em $n$ sementes novas
pareadas nas duas instâncias de treino, ordenar por FO média, aplicar Friedman seguido de pós-teste
de Nemenyi ou Wilcoxon pareado com correção de Holm, e levar ao teste reservado apenas a vencedora.
Declarar $n$ antes de rodar.

### Conclusão

**Estado.** Curta, honesta, sem alegação além dos dados. Diz explicitamente que não se conclui
suficiência de orçamento nem superioridade do método.

**Problemas.**

- *(ALTO, estrutural)* Não há discussão. O artigo passa de resultados para conclusão sem uma seção
  que interprete. Os dados provisórios já permitem discussão substantiva (Entregável 7, M2).
- *(MÉDIO, estrutural)* As limitações estão dispersas pelo texto em vez de reunidas. Uma subseção
  "Limitações" ao final é o formato que os revisores esperam e evita que cada limitação pareça uma
  ressalva defensiva isolada.
- *(MÉDIO, estrutural)* Trabalhos futuros em uma frase. Merece a lista do Entregável 8.

---

## Entregável 3: Auditoria bibliográfica

### 3.1 O que já está no `.bib` e o que é usado

25 entradas em `tabela_horario.bib`, **15 citadas no `.tex`, 10 nunca citadas**. Conferido por
extração de chaves `@tipo{chave` contra `\cite*{...}`.

Não citadas: `bonutti:12`, `even:76`, `glover:90`, `glover:96`, `kampke:20`, `lach:12`, `muller:09`,
`rego:98`, `russell:10`, `wren:96`.

Isso não aparece no PDF, porque o BibTeX imprime apenas as citadas. Mas cinco delas apontam lacunas
reais no texto:

| Chave | Deveria ser citada em | Grau |
|---|---|---|
| `kampke:20` | discussão de limite inferior e gap; é a tese sobre limitantes inferiores para PTHU, do próprio coautor | ALTO |
| `glover:96`, `rego:98` | descrição da explosão, que é uma cadeia de ejeção | MÉDIO |
| `even:76` | complexidade, na introdução | MÉDIO |
| `muller:09` | vencedor do ITC-2007 CB-CTT, na revisão | MÉDIO |
| `bonutti:12`, `lach:12` | benchmark e limites inferiores para CB-CTT, ao delimitar a não comparabilidade | MÉDIO |

Sugiro **não** citar `russell:10` e `wren:96` só para inflar a bibliografia, a menos que sustentem
uma afirmação concreta. `glover:90` (Tabu Search) não tem lugar no texto atual.

Correção de metadados a fazer: `lach:12` pode receber DOI `10.1007/s10479-010-0700-7` (conferido na
página da editora).

### 3.2 Referências ausentes e verificadas

Todas as entradas abaixo foram **verificadas por mim** em fonte externa (Crossref, página da editora
ou repositório bibliográfico), com autoria, veículo, volume, páginas, ano e DOI conferidos nesta
sessão. Nenhuma foi tirada apenas da bibliografia de outro artigo.

| Obra | Metadados verificados | Onde entra no artigo | Grau |
|---|---|---|---|
| Turkeš, R.; Sörensen, K.; Hvattum, L. M. (2021). *Meta-analysis of metaheuristics: Quantifying the effect of adaptiveness in adaptive large neighborhood search*. European Journal of Operational Research, 292(2), 423-442. DOI 10.1016/j.ejor.2020.10.045 | verificada | revisão (bloco ALNS), desenho do experimento de ablação, discussão | **CRÍTICO** |
| Bellio, R.; Ceschia, S.; Di Gaspero, L.; Schaerf, A.; Urli, T. (2016). *Feature-based tuning of simulated annealing applied to the curriculum-based course timetabling problem*. Computers & Operations Research, 65, 83-92. DOI 10.1016/j.cor.2015.07.002 | verificada | revisão (bloco configuração automática); precedente direto de calibração automática em timetabling universitário | **CRÍTICO** |
| Fialho, Á.; Da Costa, L.; Schoenauer, M.; Sebag, M. (2010). *Analyzing bandit-based adaptive operator selection mechanisms*. Annals of Mathematics and Artificial Intelligence, 60(1-2), 25-64. DOI 10.1007/s10472-010-9213-y | verificada | seção da seleção reativa; taxonomia crédito/seleção | ALTO |
| Thierens, D. (2005). *An adaptive pursuit strategy for allocating operator probabilities*. GECCO '05, 1539-1546. DOI 10.1145/1068009.1068251 | verificada | seção da seleção reativa; *probability matching* versus *adaptive pursuit* | ALTO |
| Burke, E. K.; Gendreau, M.; Hyde, M.; Kendall, G.; Ochoa, G.; Özcan, E.; Qu, R. (2013). *Hyper-heuristics: a survey of the state of the art*. Journal of the Operational Research Society, 64(12), 1695-1724. DOI 10.1057/jors.2013.71 | verificada | revisão; posicionar o mecanismo em relação a hiper-heurísticas de seleção | ALTO |
| de Werra, D. (1985). *An introduction to timetabling*. European Journal of Operational Research, 19(2), 151-162 | verificada | introdução; obra fundadora, presente em 6 dos 48 arquivos do acervo | ALTO |
| Battiti, R.; Tecchiolli, G. (1994). *The Reactive Tabu Search*. ORSA Journal on Computing, 6(2), 126-140. DOI 10.1287/ijoc.6.2.126 | verificada | nota de nomenclatura: origem do adjetivo "reativo" em metaheurísticas | MÉDIO |
| Brélaz, D. (1979). *New methods to color the vertices of a graph*. Communications of the ACM, 22(4), 251-256 | existência e conteúdo bem estabelecidos; **volume e páginas não reconferidos nesta sessão**, confirmar antes de citar | regra de prioridade SD do reparo em duas etapas | MÉDIO |
| Di Gaspero, L.; McCollum, B.; Schaerf, A. (2007). *The Second International Timetabling Competition (ITC-2007): Curriculum-based Course Timetabling (Track 3)*. Relatório técnico | existência verificada em múltiplas fontes; **número do relatório não confirmado**, copiar da entrada usada por Lima et al. (2024) | definição primária do ITC-2007, hoje citado via survey | MÉDIO |
| Windras Mara, S. T. et al. (2022). *A survey of adaptive large neighborhood search algorithms and applications*. Computers & Operations Research, 146, 105903 | existência verificada; **lista completa de autores não confirmada** nesta sessão | revisão do bloco ALNS | MÉDIO |
| Birattari, M. et al. *F-Race / racing para configuração* | **não verificada nesta sessão**; não citar sem conferir | fundamento do racing, antes de `lopez-ibanez:16` | MÉDIO |

Distinção que o briefing pediu, explicitada: as sete primeiras linhas eu conferi diretamente em
fonte externa nesta sessão. As quatro últimas eu **não** conferi por completo e estão marcadas.
Não recomendo inserir nenhuma delas no `.bib` antes de conferir.

### 3.3 Prais e Ribeiro: uma armadilha a evitar

Existem **duas** obras de Prais e Ribeiro de 2000, e elas não são a mesma:

- Prais, M.; Ribeiro, C. C. (2000a). *Reactive GRASP: An application to a matrix decomposition
  problem in TDMA traffic assignment*. INFORMS Journal on Computing, 12, 164-176. **É a que está no
  `.bib` do artigo.**
- Prais, M.; Ribeiro, C. C. (2000b). *Parameter variation in GRASP procedures*. Investigación
  Operativa, 9, 1-20. **É a que o TCC de Souza cita** (`Souza-TCC-MBV-GRASP.txt`, linha 4810), e o
  TCC é a fonte declarada da implementação.

Ambas verificadas na bibliografia anotada de GRASP de Festa e Resende. Recomendo manter 2000a, que é
a canônica para GRASP reativo, e acrescentar uma nota de que o TCC de Souza apoia-se em 2000b. Isso
elimina um ponto de fricção com um revisor que conheça as duas.

### 3.4 Recorrência no acervo local

Contagem minha, por script, sobre 48 PDFs extraídos com `pdftotext`. O método: normaliza o texto,
localiza a última ocorrência de um cabeçalho de referências e busca o fragmento distintivo do título
na seção resultante. Seis arquivos não tiveram cabeçalho detectado e caíram no fallback do último
quarto do documento, então os números são **mínimos confirmados**, não contagem exaustiva. Um dos
PDFs (`SBPO15/142895.pdf`) tem extração textual defeituosa.

| Obra | Arquivos com ocorrência confirmada | Relevância para este trabalho |
|---|---|---|
| Schaerf (1999), *A survey of automated timetabling* | 20 de 48 | Alta, já citada |
| "Tabu search" (fragmento genérico, captura títulos e citações) | 23 de 48 | Baixa; o fragmento não discrimina obra |
| ITC-2007 / *International Timetabling Competition* | 11 de 48 | Alta, citar a fonte primária |
| Kirkpatrick, Gelatt e Vecchi (1983) | 10 de 48 | Alta, já citada |
| Babaei, Karimpour e Hadidi (2015), survey UCTP | 9 de 48 | Média, survey recente e abrangente |
| Hyper-heuristics (família) | 9 de 48 | **Alta, e ausente do artigo** |
| Lewis (2008) | 7 de 48 | Alta, já citada |
| Wren (1996) | 6 de 48 | Média, já no `.bib` sem uso |
| de Werra (1985) | 6 de 48 (via descoberta por sobrenome e ano) | **Alta, e ausente** |
| Rocha (2013) | 6 de 48 | Alta, já citada |
| Carter (1996), família | 5 de 48 | Média, exame timetabling |
| Daskalaki (2004) | 5 de 48 | Média, formulação de PI para PTHU |
| Even, Itai e Shamir (1976) | 5 de 48 | Média, já no `.bib` sem uso |
| Lourenço et al., ILS | 5 de 48 | Média |
| Pisinger e Ropke (2010) | 4 de 48 | Alta, já citada |
| Feo e Resende (1995) | 4 de 48 | Baixa para este método |
| Kiefer et al. (2017) | 3 de 48 | **Máxima**, já citada |
| Ropke e Pisinger (2006) | 2 de 48 | **Máxima**, já citada |
| López-Ibáñez et al. (2016) | 1 de 48 | Máxima, já citada |
| Prais e Ribeiro | 0 de 48 nas seções de referências detectadas | Máxima para o mecanismo, apesar da raridade no acervo |

Leitura: **frequência no acervo e relevância metodológica são quase ortogonais neste caso.** As duas
obras mais próximas do método (Ropke e Pisinger; Prais e Ribeiro) aparecem 2 e 0 vezes. As mais
frequentes (Schaerf, Kirkpatrick) são pano de fundo. O acervo local é dominado por anais do SBPO
sobre estudos de caso institucionais, que compartilham o problema e não o método. Isso é, em si, um
argumento a favor do trabalho: a combinação ALNS mais seleção adaptativa é rara no corpus brasileiro
de PTHU que o acervo representa. Mas é um argumento sobre **o acervo**, não sobre a literatura
mundial, e o artigo não pode escrevê-lo como se fosse sobre a literatura.

---

## Entregável 4: Mapa de literatura

```
FUNDAÇÃO DO PROBLEMA
  de Werra (1985) ....... introdução ao timetabling            [AUSENTE]
  Even, Itai, Shamir (1976) ... complexidade                    [no .bib, sem uso]
  Schaerf (1999) ........ taxonomia PTHE/PTHU/PTHEx             [citado]
  Wren (1996) ........... scheduling x timetabling x rostering  [no .bib, sem uso]

SURVEYS
  Lewis (2008) .......... metaheurísticas para PTHU             [citado]
  Bettinelli et al. (2015) ... CB-CTT                           [citado]
  Babaei et al. (2015) .. abordagens para UCTP                  [AUSENTE, 9/48 no acervo]
  Burke e Petrovic (2002), Pillay (2014), Teoh et al. (2015)    [AUSENTES, opcionais]

BENCHMARK E FORMULAÇÃO DE REFERÊNCIA
  Di Gaspero, McCollum, Schaerf (2007) ... ITC-2007 track 3     [AUSENTE, primária]
  Bonutti et al. (2012) ... instâncias, validação               [no .bib, sem uso]
  Müller (2009) ......... vencedor ITC-2007                     [no .bib, sem uso]
  Lach e Lübbecke (2012) ... limites e novas soluções           [no .bib, sem uso]

LNS / ALNS
  Ropke e Pisinger (2006) ... ALNS, pesos adaptativos, ruído, κ [citado]
  Pisinger e Ropke (2010) ... LNS, capítulo de handbook         [citado]
  Kiefer et al. (2017) ...... ALNS para CB-CTT, operadores,     [citado]
                              Tabelas 10 e 11 de ablação
  Windras Mara et al. (2022) ... survey de ALNS                 [AUSENTE]
  Turkeš, Sörensen, Hvattum (2021) ... META-ANÁLISE DA          [AUSENTE, decisiva]
                              CAMADA ADAPTATIVA

SELEÇÃO DE OPERADORES  <<<< onde este trabalho se posiciona
  Prais e Ribeiro (2000) .... GRASP com α reativo               [citado, é a inspiração]
  Souza (2025) .............. Alg. 7, α reativo                 [citado, é a fonte da forma]
  Thierens (2005) ........... probability matching /            [AUSENTE]
                              adaptive pursuit
  Fialho et al. (2010) ...... AOS, crédito e seleção            [AUSENTE]
  Burke et al. (2013) ....... hiper-heurísticas de seleção      [AUSENTE]
  Battiti e Tecchiolli (1994) ... origem de "reativo"           [AUSENTE]

ACEITAÇÃO
  Kirkpatrick et al. (1983) ... SA                              [citado]

CONFIGURAÇÃO AUTOMÁTICA
  López-Ibáñez et al. (2016) ... irace                          [citado]
  Bellio et al. (2016) ......... tuning automático em CB-CTT    [AUSENTE, precedente direto]
  Birattari et al. .............. racing / F-Race               [AUSENTE, conferir antes]

LINHA UFES / SBPO (antecedentes institucionais)
  Rocha (2013) GRASP ........................................... [citado]
  Segatto et al. (2015) GRASP + Kempe .......................... [citado]
  Monteiro et al. (2017) ILS + SA .............................. [citado]
  Kampke e Müller (2022) análise de aleatoriedade e movimentos .. [AUSENTE, pertinente]
  Kampke (2020) limitantes inferiores .......................... [no .bib, sem uso]
  Lima et al. (2024) COMP-UFES + ALNS .......................... [citado, antecedente direto]
  Ribeiro, Kampke e Mauri (2025) ILS+SA + irace ................ [citado]
```

**Onde este trabalho se posiciona.** Na interseção de três blocos: PTHU institucional (herdado de
Lima et al.), ALNS para timetabling (herdado de Kiefer et al.) e seleção adaptativa de operadores
(importada do GRASP reativo). O ponto de contato que ninguém ocupou é o terceiro: aplicar a regra
$\Pi_i\propto M_i^{-\delta}$, com $M_i$ a **qualidade média absoluta** da candidata, a um portfólio
de destrutivos e reparos, e calibrar $\delta$ e $B$ automaticamente. Não encontrei, nem no acervo
nem nas buscas desta sessão, trabalho que faça exatamente isso em timetabling. **Isso é ausência de
evidência contrária, não evidência de inexistência**, e é por isso que o artigo não pode escrever
"pela primeira vez na literatura".

---

## Entregável 5: Auditoria matemática

Confrontei cada equação do artigo com o módulo correspondente. **O modelo está correto e fiel ao
código.** Os problemas são de completude e de notação, não de corretude.

### 5.1 Conjuntos, índices e parâmetros

| Item | Estado | Observação |
|---|---|---|
| $A$, $D$, $H$, $R$, $P_a$, $C$, $P$, $K$ | definidos | ok |
| $c(a)$, $n_a$, $\tau_a$, $K^O(a)$, $K^E(a)$, $K(a)$, $t_a=(d_a,h_a)$, $H_k$ | definidos | ok |
| $A_c(s)$, $R_c(s)$, $N_{c,h}(s)$, $[E]$, $A(s)$, $o_{k,d,h}$, $m_{p,d}$, $n_{p,d}$, $G_{p,d}$ | definidos onde usados | ok |
| $U_c$ | definido em H6 | ok |
| $\operatorname{tipo}(\cdot)$, $\operatorname{cap}(\cdot)$ | usados sem definição formal | BAIXO, matemática |
| $\kappa$, $\nu$ | **usados na Tabela 2 e nunca definidos** | CRÍTICO, ver C4 |
| $\varepsilon$ | citado como "$\varepsilon>0$", sem valor | BAIXO; no código é `1e-9` |
| $w_j$ | valores dados, unidade e origem não | MÉDIO, ver M3 |

**Colisão de símbolos.** $n_a$ (alunos da aula $a$) e $n_{p,d}$ (indicador de noturno) usam a mesma
letra com significados diferentes. $P$ é conjunto de professores e $P_a$ é conjunto de professores
elegíveis, o que é consistente, mas $\pi$ e $p_{\max}$ e $p_a$ convivem na mesma página. Recomendo
uma tabela de notação, que também resolve a colisão externa com Kiefer (M1).
*(MÉDIO, matemática)*

### 5.2 Variáveis de decisão

*(ALTO, matemática, ID A1)* O artigo justifica a ausência de modelo de PI dizendo que ele não é usado
pelo solver. A justificativa é honesta, mas custa caro:

- sem variáveis, não há relaxação linear, logo não há limite inferior;
- sem limite inferior, não há gap (que é exatamente a lacuna C3);
- em banca de mestrado, a formulação será cobrada.

A formulação compacta é direta a partir do que já existe. Com
$x_{a,d,h,r,p}\in\{0,1\}$ valendo 1 se a aula $a$ ocupa $(d,h)$ na sala $r$ com o professor $p$:

$$\sum_{(d,h,r,p)\,\in\,\mathcal D_a} x_{a,d,h,r,p}=1,\qquad \forall a\in A,$$

com $\mathcal D_a$ o domínio pré-calculado da aula $a$ (que o código já constrói em
`timetable/domain/`), mais as somas de ocupação por $(d,h,r)$, por $(d,h,p)$, por $(d,h,\text{curso})$
e por $(d,h,k)$ limitadas a 1. As seis softs precisam de variáveis auxiliares (indicadores de uso de
sala por disciplina, ocupação curricular por período, presença por turno), que são lineares. Sugiro
colocar isso em um apêndice, explicitando que o solver não resolve o modelo e que ele serve para
(i) definir formalmente o problema e (ii) obter limite inferior em instâncias pequenas.

### 5.3 Restrições rígidas H1 a H8

Todas conferem com o código. Verificações e ressalvas:

| Cond. | Código | Veredito | Ressalva a declarar |
|---|---|---|---|
| H1 completude | `evaluation/avaliador.py`, `constraints/` | correta | Como afirmação, H1 define o espaço, não restringe. Redigir como "uma solução é uma função total..." e não como restrição. *(BAIXO)* |
| H2 elegibilidade | `constraints/alocacao.py:21` | correta | |
| H3 conflitos | `constraints/hard_checks.py:110`, `:117`, `:124` | correta | Falta o quantificador explícito $\forall a,b\in A,\ a\ne b$ na equação. *(BAIXO)* |
| H4 recurso | `hard_checks.py:104` | correta | |
| H5 tipo e capacidade | `alocacao.py:34`, `:36`, `:39` | correta | Desigualdade inclusiva, já dito |
| H6 indisponibilidade | `alocacao.py:41`, `domain/dominio.py:282` | correta | O artigo diz certo: não há calendário de professor nem de sala. *(mantida)* |
| H7 fixações | `solution/fixacoes.py`, `expansion/` | correta | **Falta declarar que o docente da aula fixa não vem da instância**: `AULAS_FIXAS` fixa dia, horário e opcionalmente sala, e o professor é congelado a partir da solução inicial. Está registrado na auditoria de restrições de 09/09. *(MÉDIO, matemática)* |
| H8 turnos, união | `expansion/expandir_aulas.py:38,46-55`, `dominio.py:198`, `candidatos.py:10`, `alocacao.py:49` | correta | Vale registrar o caso-limite que confunde: a união **não** libera o intervalo entre turnos. Com M em 0-1 e N em 4-5, os horários 2 e 3 seguem proibidos. Uma frase evita leitura errada. *(MÉDIO, matemática)* |

Também vale declarar, em uma frase, que a associação da $i$-ésima linha de `AULAS_FIXAS` à aula
atômica `Curso#i` é simétrica, porque aulas de uma disciplina são intercambiáveis em todos os
atributos. Isso já foi verificado experimentalmente na auditoria de 09/09 e antecipa a pergunta
"a ordem das linhas importa?". *(BAIXO)*

### 5.4 Função objetivo e as seis componentes

Confronto equação a equação com `timetable/evaluation/`:

| $\phi$ | Equação do artigo | Módulo | Veredito |
|---|---|---|---|
| $\phi_1$ | $\sum_{c}\max\{|R_c(s)|-1,0\}$ | `estabilidade_sala.py` | **confere** |
| $\phi_2$ | $\sum_c(|A_c(s)|-\max_h N_{c,h}(s))$ | `estabilidade_horario.py` | **confere**, inclusive o desempate por menor índice no relatório, que está implementado (`periodo_modal = min(...)`) |
| $\phi_3$ | $\sum_p\sum_d G_{p,d}$, $G_{p,d}=\sum_{i=1}^{n-1}(h_{i+1}-h_i-1)$ | `periodos_vagos_professor.py` | **confere** |
| $\phi_4$ | $\sum_k\sum_d\sum_h o_{k,d,h}(1-o_{k,d,h-1})(1-o_{k,d,h+1})$ | `compactacao_curriculo.py` | **confere**, incluindo vizinhos fora do horizonte com ocupação zero |
| $\phi_5$ | $\sum_{a:K^O(a)=\varnothing}\sum_{k\in K^E(a)}[h_a\notin H_k]$ | `optativas_turno.py` | **confere**, dado que $H_k$ é a união dos turnos declarados |
| $\phi_6$ | $\sum_p(\sum_d m_{p,d}n_{p,d}+\sum_{d=1}^{|D|-1}n_{p,d}m_{p,d+1})$ | `sobrecarga_professor.py` | **confere** exatamente, incluindo o retorno zero quando falta matutino ou noturno e o erro quando os turnos se sobrepõem |

Observação importante: o código mudou entre 09/09 e hoje. A componente $\phi_3$ era, até o commit
`854b365`, a variante v3 que contava **aulas isoladas** e dava custo zero a um intervalo ocioso entre
dois blocos. Hoje é `periodos_vagos_professor.py`, que conta períodos vagos de verdade, e **o artigo
descreve a versão atual, corretamente**. Esse ponto merece atenção porque é exatamente o tipo de
divergência que passa despercebida; nesta versão não há divergência.

Pontos a melhorar:

- *(ALTO, bibliográfica e científica)* $\phi_4$ é, literalmente, a *curriculum compactness* do
  ITC-2007: contagem de aulas isoladas por currículo e dia. O artigo diz "ITC-style simplificada" no
  código e não faz a ligação no texto. Fazer essa correspondência explícita, com citação, dá ao
  leitor de CB-CTT uma âncora imediata e melhora muito a seção de formulação.
- *(MÉDIO, matemática)* Assimetria entre $\phi_3$ e $\phi_4$: a componente docente mede **duração**
  (períodos vagos) e a curricular mede **ocorrência** (aulas isoladas). O artigo diz "ao contrário da
  métrica docente, um dia com uma aula é penalizado", o que está certo, mas não explicita que as duas
  unidades são diferentes. Um leitor que somar $\phi_3$ e $\phi_4$ mentalmente vai errar.
- *(MÉDIO, metodológica, ID M3)* Os pesos $(5,5,50,100,100,1000)$ aparecem sem justificativa e sem
  análise de sensibilidade. O artigo diz corretamente que não há ordenação lexicográfica e dá o
  exemplo de equivalência (uma aula isolada = dois períodos vagos). Falta: de onde vêm os valores
  (entrevistas com coordenadores, como em Lima et al.?) e o que muda se forem outros. Contraste com
  Lima et al. (2024), que permitem pesos **variáveis por campus** (com $\omega_6=0$ em Vitória).
  Fixar pesos iguais entre instâncias é decisão defensável, mas é decisão e precisa de argumento.
- *(BAIXO, textual)* A chave interna do peso continua `janelas_professor`, enquanto a métrica se
  chama "períodos vagos". Uma nota evita confusão para quem abrir `config/ufes/pesos_soft.toml`.

### 5.5 Pontuação de aceitação e ordem lexicográfica

$F(s)=FO(s)+\pi|A\setminus A(s)|$ e $\chi(s)=([s\notin\mathcal S],|A\setminus A(s)|,FO(s))$.
Confere com `timetable/solver/alns.py` (bloco `_pontuacao_aceitacao` e as chaves lexicográficas).

Uma imprecisão pequena no Algoritmo 2: o pseudocódigo escreve
`se χ(s')<χ(s*) ou Δ≤0 ou u<exp(-Δ/T)`. O código aceita por `melhorou_global or melhorou_corrente`,
onde `melhorou_corrente = score_candidata < score_atual - 1e-9`, e só então cai no ramo do SA com
`prob = exp(-Δ/T) if Δ>0 else 1.0`. O comportamento resultante é o mesmo que o pseudocódigo descreve
(para $\Delta=0$ a probabilidade é 1), mas o sorteio de $u$ acontece também quando a probabilidade é
1, o que consome um número do gerador. Isso é irrelevante para o resultado e relevante para
reprodutibilidade bit a bit. *(BAIXO, matemática)*

### 5.6 Arrependimento e ruído

$\operatorname{regret}_{k_r}(a)=\sum_{j=2}^{k_r}(c_{a,j}-c_{a,1})$ e
$p_{\max}=\max\{1,5(w_1+w_2+w_4)\}=550$. Conferi:
$5\cdot(5+5+100)=550$, e `estimar_p_max` em `timetable/solver/alns_features.py:266` usa exatamente
`estabilidade_sala`, `estabilidade_horario` e `compactacao_curriculo` com fator 5. **Confere.**

O artigo já é cuidadoso ao dizer que $p_{\max}$ é escala heurística e não limite superior demonstrado.
Manter.

---

## Entregável 6: Auditoria metodológica

### 6.1 Algoritmo e operadores

Portfólio: 16 destrutivos e 11 reparos, conferidos nas listas de `timetable/solver/config.py`.
Confere com o artigo.

- *(ALTO, metodológica)* O reparo `2stage_best_repair`, no segundo estágio, percorre **todas** as
  aulas alocadas para tentar melhorar a sala, não apenas as reinseridas. O artigo declara isso, o que
  é correto e honesto. A consequência metodológica, que o artigo **não** tira, é que esse operador
  não é comparável aos outros dez: ele é uma busca local global disfarçada de reparo, e é o operador
  mais caro do portfólio. Se ele for o mais selecionado, o método deixa de ser "ALNS com portfólio"
  e vira "ALNS com uma busca local dominante". Em Kiefer et al. (2017), Tabela 10, o `2-Stage best`
  tem 22,44% de frequência de seleção e 4,68% de deterioração quando removido, a maior da tabela.
  Vale medir o análogo aqui.
- *(MÉDIO, metodológica)* Seis destrutivos da família `worst_<soft>` existem no código e estão
  desativados. O artigo não menciona. Não é obrigatório mencionar, mas se a ablação for feita, o
  conjunto ativo precisa estar declarado sem ambiguidade.

### 6.2 Seleção reativa: terminologia e fundamentação

*(ALTO, científica, ID A5)* O mecanismo implementado, traduzido para a terminologia consolidada, é:

- **Atribuição de crédito (credit assignment):** qualidade absoluta instantânea da candidata,
  $F(s')$, agregada por média aritmética dentro de uma janela de $B$ iterações, com imputação por
  média das médias para operadores não observados.
- **Regra de seleção (selection rule):** *probability matching* com transformação de potência
  inversa, $\Pi_i\propto M_i^{-\delta}$, sem probabilidade mínima garantida.

Na literatura de Adaptive Operator Selection (Fialho et al., 2010; Thierens, 2005) essas são
exatamente as duas dimensões usadas para classificar mecanismos. O artigo não usa nenhum desses
termos.

**A nomenclatura "seleção reativa de operadores" é defensável**, e recomendo mantê-la, por três
razões: (i) descreve a genealogia real (GRASP reativo); (ii) "reativo" tem precedente estabelecido em
metaheurísticas desde Battiti e Tecchiolli (1994); (iii) trocar o nome agora quebraria a coerência
com o código, os pseudocódigos aprovados e a dissertação.

**Mas ela precisa de um parágrafo de posicionamento**, mais ou menos assim, em conteúdo:

> O mecanismo pertence à classe de *Adaptive Operator Selection* (Fialho et al., 2010), na qual se
> distingue a atribuição de crédito da regra de seleção. O crédito aqui é a qualidade absoluta média
> da candidata no segmento, e não um ganho relativo nem uma recompensa discreta como em Ropke e
> Pisinger (2006). A regra de seleção é *probability matching* com transformação de potência inversa,
> em vez da combinação convexa de pesos de Ropke e Pisinger ou da *adaptive pursuit* de Thierens
> (2005). Adota-se o termo "seleção reativa" por continuidade com o GRASP reativo de Prais e Ribeiro
> (2000), de onde a forma funcional foi transposta, e por precedente do adjetivo em Battiti e
> Tecchiolli (1994).

Isso transforma o que hoje parece um nome caseiro em uma escolha informada, e é o tipo de parágrafo
que muda a impressão de um parecer.

### 6.3 Propriedades do mecanismo que o artigo deveria explicitar

Três são calculáveis e nenhuma está no texto:

1. **Invariância de escala e a razão com Prais e Ribeiro.** Como já observado, $q_i=(\hat z/M_i)^{\delta}$
   e $q_i=(1/M_i)^{\delta}$ geram a mesma distribuição. Além disso, multiplicar todos os $M_i$ por
   uma constante não muda $\Pi_i$: a regra é invariante à escala da FO. **Mas não é invariante a
   deslocamentos aditivos**, e é exatamente isso que $\pi$ produz, porque operadores que deixam mais
   aulas fora sofrem um deslocamento maior. Com $\pi$ sintonizável em $[100;10^4]$ e FO típica de
   1.320 em ALG, um $\pi$ alto faz $M_i$ ser dominado pela contagem de aulas faltantes, e a seleção
   passa a medir "quem completa a grade", não "quem produz boa grade". Esta é uma interação genuína
   entre dois parâmetros sintonizados e merece um parágrafo. *(ALTO, metodológica)*
2. **Nenhum operador pode ser eliminado, mas pode ser praticamente eliminado.** Não há piso de
   probabilidade. Com $\delta=5{,}24$ (elite 88) e uma razão de médias de 2 entre dois operadores, a
   razão de probabilidades é $2^{5{,}24}\approx 37{,}8$ (conta minha). Com 16 destrutivos, isso
   concentra rapidamente. O artigo diz "operadores sem observação recebem a média dos usados", que
   evita zerar, mas não evita concentração. *(MÉDIO, metodológica)*
3. **Tamanho da amostra por operador.** Com $B=100$ e $|\mathcal D|=16$, a esperança sob distribuição
   uniforme é 6,25 observações por destrutivo e 9,09 por reparo. Sob distribuição já concentrada, é
   muito menos para os operadores desfavorecidos. Isso significa que $M_i$ é estimado com amostra
   pequena e alta variância, e a atualização amplifica ruído. O artigo toca no assunto na seção do
   espaço de busca e não conecta com a qualidade da estimativa. *(MÉDIO, metodológica)*

### 6.4 Confundimento de crédito

*(ALTO, metodológica, ID A2)* Destrutivo e reparo recebem o mesmo $F(s')$
(`timetable/solver/alns.py`, bloco "Seleção reativa: Registrar"). O artigo declara: "esse sinal não
identifica a contribuição causal de cada operador". Correto e necessário.

O que falta é **medir o tamanho do problema**, e a medição é barata porque a trajetória já registra
o par $(d,r)$ por iteração: uma tabela $16\times 11$ com a média de $F(s')$ por par, mais as médias
marginais. Se a variância entre linhas (destrutivos) for pequena comparada à variância entre colunas
(reparos), então a distribuição dos destrutivos está sendo guiada quase inteiramente pelo reparo
sorteado, e isso precisa ser dito. Essa análise responde diretamente ao que um revisor perguntaria.

### 6.5 irace

| Item | Estado no artigo | Estado no código/artefatos | Ação |
|---|---|---|---|
| Justificativa da escolha do irace | uma frase geral | | Ampliar: racing elimina candidatas ruins cedo, o que importa quando cada avaliação custa ~60-80 s. Citar Bellio et al. (2016) como precedente em timetabling. *(MÉDIO)* |
| Dez parâmetros, domínios, tipos, escalas | Tabela 2 | `parameters.txt` | **confere exatamente** |
| Orçamento | 2.400 avaliações | `maxExperiments=2400` | confere |
| Instâncias de configuração | ALG_20232, VIX_20232 | `train.txt`, 6 repetições cada | Declarar as repetições *(MÉDIO)* |
| Função de custo | "o target-runner devolve a FO" | $FO_{best}+10^6\cdot$faltantes; $10^{12}$ se inviável | **corrigir, CRÍTICO (C5)** |
| Sementes | 2001 a 2010 para as corridas | `rodada.json`: `--seed 2001` | confere |
| Configuração final | não fixada ainda | | ok, é o plano |
| Overfitting ao treino | declarado e tratado por separação temporal | `testNbElites=0` | Reforçar com o número: 10 parâmetros, 2 instâncias *(ALTO)* |
| Separação configuração/avaliação | correta | | ok, é ponto forte |
| Parâmetros do racing omitidos | `mu`, `targetRunnerRetries`, `digits`, `eachTest`, `confidence` | `scenario.txt` | acrescentar *(MÉDIO)* |

### 6.6 Protocolo experimental

- *(ALTO, experimental, ID A4)* Nenhum teste estatístico aparece no artigo. As comparações
  provisórias são descritivas, e o artigo declara isso. Para a versão final, o próprio projeto já tem
  Wilcoxon exato em `tuning/irace/bin/confrontar_configuracoes.py` e Friedman em
  `tuning/irace/bin/medir_snr.py`. Falta apenas reportar, com tamanho de efeito ao lado do valor-p.
- *(ALTO, experimental, ID A3)* Orçamento igual em iterações, não em trabalho. Declarar.
- *(MÉDIO, experimental)* As iniciais são fixas por instância. A busca nunca partiu de pontos
  diferentes. Declarar como limitação e, se possível, incluir um experimento com iniciais variadas
  (Entregável 8, E7).
- *(MÉDIO, experimental)* Duas instâncias de treino e duas de teste. A tabela final terá $n=2$
  instâncias, o que impede teste agregado entre instâncias. O `test.txt` já registra essa decisão
  (reportar por instância). O artigo precisa registrar também.

---

## Entregável 7: Auditoria dos resultados parciais

Premissa respeitada: nada aqui trata os resultados atuais como conclusivos.

### 7.1 O que é válido e deve permanecer

| Elemento | Veredito | Observação |
|---|---|---|
| Tabela 2 (espaço de sintonia) | **manter** | Confere com `parameters.txt`. É tabela de protocolo, não de resultado; não muda com a campanha nova. |
| Figura `avaliacoes_racing` (avaliações por etapa) | **manter, com a legenda atual** | A legenda já avisa que não é curva de convergência, o que é exatamente o mal-entendido que ela poderia causar. |
| Descrição dos seis cortes, com as contagens de iteração | **manter e reforçar** | Ver 7.3. |
| Parágrafo sobre o motivo do encerramento em 2.399 | **manter** | Conferido em `dados.json`: `"estado": "Not enough budget to race more than the minimum configurations"`. |
| Tabela 3 (elites) | **manter como material exploratório** | Ver 7.4: há análise a extrair que hoje não é feita. |
| Tabela 4 (FO nos pares do próprio racing) | **manter com a ressalva atual** | A ressalva "não constitui validação externa" é correta e essencial. |
| Figura `reavaliacao_pareada` | **manter** | É o único resultado do artigo obtido em sementes novas. |

### 7.2 O que precisa ser reformulado

| Elemento | Problema | Grau |
|---|---|---|
| Frase de resultado do resumo | métrica não interpretável, ver C2 | CRÍTICO |
| Comparação elite 24 versus referência | apenas descritiva: média, desvio, contagem de vitórias | ALTO |
| Ausência de mínimo, máximo e mediana | o artigo reporta média e desvio; falta melhor, pior e mediana, que o próprio briefing exige e que `relatar_estudo.py` já quase produz (falta o máximo) | ALTO |
| Ausência de tamanho de efeito | com $n=10$ pares e diferença de $-11{,}5$ contra desvios de 10,33 e 9,26, um $d$ de Cohen pareado ou um $r$ de Wilcoxon é obrigatório | ALTO |
| Tempo reportado sem análise | 57,10 para 79,25 s em ALG é +38,8% de tempo por 0,86% de FO. Isso é uma **troca**, não um ganho, e precisa ser discutido | ALTO |

Sobre a comparação elite 24 versus referência: com dez diferenças pareadas, sete vitórias, dois
empates e uma derrota, o teste de sinais bilateral sobre 8 pares não nulos dá
$p = 2\cdot\Pr[X\ge 7]$ com $X\sim \mathrm{Bin}(8;0{,}5)$, isto é
$p = 2\cdot(8+1)/256 = 0{,}0703$ (conta minha, teste de sinais, não Wilcoxon). Não atinge 0,05.
O Wilcoxon pareado, que usa as magnitudes, pode dar valor diferente, e é ele que deve ser reportado,
com os dados brutos. **O ponto é que, ao ser testada, a diferença de 0,86% provavelmente não
sobrevive**, e é melhor o autor descobrir isso agora.

### 7.3 O que fortalecer sobre os cortes

O artigo diz que seis chamadas foram truncadas e que nenhuma pertence às elites. Ambas confirmadas.
O que o artigo **não** diz, e que é o argumento mais forte para descartar a corrida:

Do `avisos_orcamento.log`, os seis cortes não estão espalhados. Quatro ocorreram no **mesmo par
instância-semente** (par 8, semente 2014695359, VIX_20232), afetando as configurações 165, 166, 167 e
168; os outros dois no par 1 (semente 2076284744, ALG_20232), afetando as configurações 170 e 171.
Como o teste de Friedman opera sobre **postos dentro de blocos**, e o bloco é o par
instância-semente, quatro configurações truncadas no mesmo bloco distorcem diretamente a ordenação
daquele bloco. Isso é muito mais grave do que "seis observações ruins em 2.399" e justifica o
descarte de forma técnica, não apenas prudencial. *(Recomendação ALTA, experimental.)*

### 7.4 Análise que os dados provisórios já permitem e que o artigo não faz

Todos os números abaixo foram calculados por mim a partir da Tabela 3 do artigo e de
`resultados/provisorios_20260914/dados.json`. São **observações sobre uma única corrida com cinco
configurações aparentadas**, portanto hipóteses, não achados.

**(a) Posição das elites dentro dos domínios.** Normalizei cada valor para $[0,1]$ no seu domínio, em
escala linear ou logarítmica conforme a Tabela 2:

| Parâmetro | escala | mín | máx | média |
|---|---|---|---|---|
| $\rho_d$ | linear | 0,21 | 0,51 | 0,39 |
| $X$ | log | 0,50 | 0,66 | 0,59 |
| $\rho$ | log | 0,06 | 0,22 | 0,14 |
| $\pi$ | log | 0,35 | 0,94 | 0,61 |
| $k_r$ | linear | 0,83 | **1,00** | 0,97 |
| $\eta$ | linear | **0,00** | 0,10 | **0,03** |
| $\nu$ | linear | **0,00** | 0,25 | 0,10 |
| $\delta$ | log | 0,21 | 0,74 | 0,49 |
| $\kappa$ | linear | 0,70 | 0,89 | 0,79 |
| $B$ | linear | 0,80 | 0,95 | 0,88 |

Duas leituras que o artigo não faz:

- **$\eta$ e $\nu$ colapsaram para perto de zero.** As cinco elites têm $\eta\le 0{,}019$ (domínio até
  0,20) e $\nu\in\{0,1,3\}$ (domínio até 12). Em outras palavras, **o racing desligou o ruído**. Isso
  converge com Kiefer et al. (2017), que mediram deterioração de apenas 0,22% ao remover os
  operadores de ruído e escreveram que a perturbação adicional não foi crucial. É um dos poucos
  pontos em que os resultados provisórios **concordam com a literatura**, e é material de discussão
  de alto valor. *(Recomendação ALTA, científica.)*
- **$k_r$, $B$ e $\kappa$ pressionam o limite superior.** $k_r=8$ em quatro das cinco elites, com
  domínio $[2,8]$; $B$ entre 128 e 137 com domínio $[80,140]$; $\kappa$ entre 7,29 e 8,97 com domínio
  $[1,10]$. O artigo já diz, corretamente, que proximidade do limite não estabelece importância. Mas
  a ação prática é clara: **se a campanha das dez corridas confirmar a saturação, os intervalos de
  $k_r$ e $B$ estão truncando o espaço e devem ser ampliados** em uma campanha posterior, declarando
  a ampliação. *(MÉDIO, experimental.)*

**(b) Estrutura de parentesco das elites.** Do `dados.json`: 124 e 105 têm `.PARENT. = 88`;
88 e 135 têm `.PARENT. = 68`; 151 tem seu próprio pai. As cinco elites são, portanto, duas linhagens.
Reportar isso é mais forte do que a frase atual "não são cinco corridas independentes".
*(MÉDIO, experimental.)*

**(c) Um padrão entre $\pi$ e $\delta$, apresentado como hipótese.** As três elites com
$\pi<10^3$ têm $\delta>3{,}2$; as duas com $\pi>4{,}8\times 10^3$ têm $\delta<1$. Calculei o
coeficiente de Spearman: $\rho_S=-0{,}60$ com $n=5$, que **não é significativo** (a distribuição
exata de Spearman com $n=5$ exige $|\rho_S|\ge 0{,}9$ para $p<0{,}05$ bilateral). Também há
$\rho_S(\pi,\eta)=+0{,}90$, igualmente sobre $n=5$ e configurações aparentadas, portanto sem valor
inferencial.

Ainda assim, a hipótese é mecanicamente plausível e conecta com 6.3(1): com $\pi$ alto, $M_i$ é
dominado pelas aulas faltantes, o sinal por operador fica achatado, e um $\delta$ alto amplificaria
ruído; com $\pi$ baixo, o sinal é a FO suave e suporta um $\delta$ agressivo. **Este é exatamente o
tipo de observação que deve ir para a discussão marcada como hipótese a testar nas dez corridas, com
o $\rho_S$ e o $n$ explícitos.** *(MÉDIO, científica.)*

### 7.5 Análises ausentes que o texto reconhece

O artigo diz que não exporta curvas das 740 iterações nem decomposição da FO por componente porque o
target-runner não as registra. Correto. Consequências para a campanha final:

- A reavaliação detalhada das elites **precisa** exportar: trajetória da FO, série de $\Pi_i$ por
  segmento, contagem de seleção por operador, decomposição das seis componentes, e tempo.
- Sem a série de $\Pi_i$ por segmento, não há como mostrar que a seleção reativa faz algo. Com sete
  atualizações por execução, a série tem sete pontos; é pouco, mas é o que existe, e a evolução ao
  longo de dez sementes já dá uma figura.

---

## Entregável 8: Experimentos faltantes

| Prior. | Experimento | Pergunta científica respondida | Necessidade |
|---|---|---|---|
| **1** | **E1. Ablação da seleção reativa.** Três braços: (a) reativa; (b) uniforme; (c) probabilidades fixas na distribuição média observada da reativa. Mesmo orçamento em iterações, mesmas iniciais, mesmas sementes pareadas, duas instâncias de treino, $n\ge 20$ sementes. Wilcoxon pareado por instância com tamanho de efeito. | A adaptação da distribuição melhora a solução, sob mesmo orçamento? | **Indispensável.** Sem ela o artigo não tem contribuição demonstrada. O código já suporta: `SELECAO_OPERADOR` aceita `"uniforme"`. |
| **1** | **E2. Default versus configuração do irace, no conjunto reservado.** Referência versus configuração escolhida, em ALG_20241 e VIX_20241, $n\ge 20$ sementes pareadas, por instância. | A calibração automática transfere para instâncias nunca vistas? | **Indispensável.** É a única evidência de generalização que o desenho temporal permite. |
| **1** | **E3. Registro de gap.** Para cada instância: limite inferior por componente onde for combinatoriamente calculável ($\phi_1$ e $\phi_2$ têm limite inferior trivial pela estrutura da instância), mais melhor valor conhecido acumulado em `outputs/execucoes/`. Reportar $gap = (FO - LB)/LB$. | Quão longe do ótimo estamos? | **Indispensável.** Hoje todo resultado é custo absoluto sem referência (achado A15 da auditoria de 09/09, ainda aberto). |
| **2** | **E4. Reimplementar o ALNS de Lima et al. (2024) sob a formulação atual** (2 destrutivos, 2 reparos, 15% de destruição) e rodar nas mesmas instâncias, pesos, iniciais e orçamento. | O portfólio ampliado de 16+11 vale mais que o portfólio de 2+2 do antecedente? | **Forte.** É o comparador externo mais defensável disponível, porque resolve a incomparabilidade de formulação executando o método antigo sob a formulação nova. Sem ele, "ampliar o portfólio" é afirmação sem teste. |
| **2** | **E5. Contribuição marginal por operador (leave-one-out).** Remover um destrutivo por vez, mesmo orçamento, medir a deterioração. Formato da Tabela 10 de Kiefer et al. (2017). | Quais operadores importam e quais são peso morto? | **Forte.** Com 16 destrutivos, 16 execuções por instância por semente. Caro, mas é o que justifica manter o portfólio grande. Alternativa barata: começar pelos 5 menos selecionados. |
| **2** | **E6. Confundimento de crédito.** Tabela $16\times 11$ de média de $F(s')$ por par (destrutivo, reparo), a partir das trajetórias já registradas. Decomposição de variância entre linhas e colunas. | O crédito do destrutivo é dominado pelo reparo pareado? | **Forte e barata.** Não exige execução nova se as trajetórias tiverem sido salvas. |
| **2** | **E7. Sensibilidade à solução inicial.** Rodar a partir das quatro iniciais construtivas em vez de só da melhor. | O ALNS converge para a mesma qualidade independentemente do ponto de partida, ou o resultado é herdado do construtivo? | **Forte.** Especialmente porque o `fo_gulosa_cpp` domina os outros por fator 3,7 a 55,8 (7.6 abaixo). Se o ALNS partindo da pior inicial chegar perto, isso é um resultado positivo forte sobre o método. |
| **3** | **E8. Evolução de $\Pi_i$ ao longo dos segmentos.** Série das sete atualizações, média sobre sementes, por instância. | A distribuição de fato se afasta da uniforme, e em que direção? | Média. É a figura que ilustra o mecanismo; sozinha não prova benefício. |
| **3** | **E9. Estudo de orçamento.** 740 versus 1.500 iterações (o perfil `config/ufes/avaliacao_1500.toml` já existe), mesmas sementes. | 740 iterações são suficientes, ou o método ainda está melhorando quando para? | Média. Responde à pergunta que o artigo levanta e não responde. |
| **3** | **E10. Sensibilidade aos pesos.** Perturbar $(w_1,\dots,w_6)$ e verificar se a ordenação entre configurações se mantém. | As conclusões dependem da ponderação arbitrária das softs? | Média. É a defesa contra a crítica "os pesos foram escolhidos para dar esse resultado". |
| **4** | **E11. Comparação entre a métrica de $\phi_3$ atual e a variante que conta aulas isoladas** (preservada em `legacy/evaluation_janelas/`). | Medir duração em vez de ocorrência produz grade melhor para o docente? | Baixa para o artigo, alta para a dissertação. É material de capítulo de propostas. |

**Sobre o custo de E1 e E2.** Tomando 70 s por execução (ordem de grandeza, a partir dos 57 a 79 s
reportados no artigo), E1 com 3 braços, 2 instâncias e 20 sementes são 120 execuções, cerca de
2,3 horas em 1 processo ou 35 minutos em 4. E2 com 2 braços, 2 instâncias e 20 sementes são 80
execuções. **Os dois experimentos que decidem se o artigo tem tese custam menos de meio dia de
máquina.** Isso é o argumento mais forte deste relatório.

---

## Entregável 9: Plano de melhoria priorizado

### Prioridade 1, necessária antes de submeter

| # | Ação | Classe | Resolve |
|---|---|---|---|
| P1.1 | Rodar E1 (ablação da seleção reativa) e E2 (default versus irace no reservado) | experimental | C1 |
| P1.2 | Substituir a métrica do resumo por factibilidade, FO média e desvio por instância, e o resultado da ablação | científica | C2 |
| P1.3 | Definir $\kappa$ e $\nu$ no texto, com fórmula e origem; acrescentar SD/LD e citar Brélaz | metodológica | C4 |
| P1.4 | Corrigir a descrição da função de custo do irace e explicar a separação entre $\pi$ interno e penalidade externa | metodológica | C5 |
| P1.5 | Reportar Wilcoxon pareado com tamanho de efeito em toda comparação entre configurações | experimental | A4 |
| P1.6 | Acrescentar Turkeš et al. (2021), Bellio et al. (2016), Fialho et al. (2010), de Werra (1985), Di Gaspero et al. (2007) | bibliográfica | A6 |
| P1.7 | Reescrever a introdução com lacuna, hipótese e contribuições numeradas | estrutural | A7 |
| P1.8 | Acrescentar o parágrafo de posicionamento em AOS | científica | A5 |
| P1.9 | Declarar orçamento igual em iterações, não em trabalho, com os números de tempo já disponíveis | experimental | A3 |

### Prioridade 2, fortemente recomendada

| # | Ação | Classe | Resolve |
|---|---|---|---|
| P2.1 | Rodar E3 (gap) e citar `kampke:20` | experimental | C3 |
| P2.2 | Acrescentar a formulação com variáveis de decisão, em apêndice | matemática | A1 |
| P2.3 | Reorganizar trabalhos relacionados por tema, com tabela comparativa | estrutural | A8 |
| P2.4 | Rodar E6 (confundimento de crédito) e reportar | metodológica | A2 |
| P2.5 | Acrescentar seção de Discussão, com o achado de $\eta$ e $\nu$ colapsados e a hipótese $\pi\times\delta$ | científica | conclusão sem discussão |
| P2.6 | Reforçar o argumento de descarte da corrida com a concentração dos cortes em dois blocos | experimental | 7.3 |
| P2.7 | Ligar $\phi_4$ à *curriculum compactness* do ITC-2007, com citação | bibliográfica | 5.4 |
| P2.8 | Justificar os pesos soft e declarar a diferença em relação a Lima et al. (pesos por campus) | metodológica | M3 |
| P2.9 | Acrescentar `mu`, `targetRunnerRetries`, `digits`, repetições do `train.txt` e o modelo do processador | experimental | M4, B3 |

### Prioridade 3, melhoria de qualidade

| # | Ação | Classe |
|---|---|---|
| P3.1 | Tabela de notação, resolvendo a colisão com Kiefer et al. | matemática |
| P3.2 | Citar `glover:96` e `rego:98` na explosão; `even:76` na introdução; `muller:09`, `bonutti:12`, `lach:12` na delimitação | bibliográfica |
| P3.3 | Corrigir a fração uniforme do horizonte (17,3% a 18,5% com $B$ sintonizado) e remover a frase residual sobre 200 iterações | textual |
| P3.4 | Declarar que o docente da aula fixa vem da inicial e que a associação $i$-ésima fixa para `Curso#i` é simétrica | matemática |
| P3.5 | Declarar o caso-limite da união de turnos (o intervalo entre turnos não é liberado) | matemática |
| P3.6 | Precisar que `firstTest = 10` conta pares instância-semente | experimental |
| P3.7 | Reportar as observações esperadas por reparo (7,27 a 12,73), além das por destrutivo | experimental |
| P3.8 | Acrescentar mínimo, máximo e mediana a toda tabela de FO | experimental |
| P3.9 | Nota sobre Prais e Ribeiro 2000a versus 2000b | bibliográfica |
| P3.10 | Reunir as limitações em uma subseção própria | estrutural |

### Prioridade 4, opcional

| # | Ação |
|---|---|
| P4.1 | E5 (leave-one-out por operador), começando pelos menos selecionados |
| P4.2 | E7 (sensibilidade à inicial), E9 (orçamento), E10 (sensibilidade aos pesos) |
| P4.3 | Reportar a tabela dos quatro construtivos como resultado (ver 7.6) |
| P4.4 | Substituir `\pendente` e `\resultadoapreencher` antes do PDF final; remover a instância Toy do protocolo ou dar-lhe uma linha em algum resultado |

---

## 7.6 Um achado lateral que vale uma tabela

Ao conferir as FO iniciais citadas no artigo, li os quatro resultados construtivos de cada instância
em `outputs/campanhas/irace_oficial_2400/construtivos/*/melhor.json`:

| Instância | MRV/LCV | Aleatório | FO gulosa | Elite | Escolhido |
|---|---:|---:|---:|---:|---|
| ALG_20232 | 16.125 | 14.665 | **1.685** | 3.065 | fo_gulosa_cpp |
| ALG_20241 | 22.335 | 15.025 | **400** | 1.755 | fo_gulosa_cpp |
| VIX_20232 | 2.075 | 2.560 | **565** | 1.660 | fo_gulosa_cpp |
| VIX_20241 | 1.190 | 2.105 | **285** | 955 | fo_gulosa_cpp |
| toy_UFES | 1.530 | 1.620 | **40** | 795 | fo_gulosa_cpp |

Razões (conta minha): MRV/LCV custa de 3,7 a 55,8 vezes a FO do guloso pela FO; o aleatório, de 4,5 a
40,5 vezes; a seleção em elite, de 1,8 a 19,9 vezes.

Três consequências:

1. *(MÉDIO, científica, ID M6)* O artigo apresenta "quatro heurísticas construtivas" e uma seleção
   lexicográfica como parte do método. Na prática a seleção é **degenerada**: o mesmo método vence em
   todas as instâncias, por ordem de grandeza. Apresentar quatro construtivos como característica do
   método, quando três nunca vencem, superdimensiona a contribuição.
2. *(oportunidade)* A tabela acima **é um resultado**, e bom: mostra que, nesta formulação, guiar a
   inserção pelo custo da FO domina a ordenação por restrição (MRV/LCV), que é justamente a
   estratégia do Algoritmo 1 de Lima et al. (2024). É uma comparação limpa, já medida, entre a
   heurística construtiva do antecedente e a atual.
3. *(atenção)* A auditoria de 09/09 registrou (achado A6) que `fo_gulosa_cpp` **não** reproduz a
   ordenação MRV do C++ e que sua docstring afirma equivalência. Antes de escrever qualquer coisa
   sobre esse construtivo no artigo, esse ponto precisa ser resolvido. Não verifiquei nesta sessão se
   ele continua aberto.

---

## Estratégia de reescrita

Não reescrevi nada. A recomendação é fasear, e a fase 1 depende de experimento, não de texto.

| Seção | Destino |
|---|---|
| Título | **corrigir** depois de E1, conforme o sinal do resultado |
| Resumo e abstract | **reescrever** a frase de resultado; manter o resto da estrutura |
| Introdução | **reestruturar completamente** (lacuna, hipótese, contribuições numeradas, organização) |
| Revisão da literatura | **reorganizar** por tema e **aprofundar** com os quatro blocos ausentes; manter a Tabela 1, que é o melhor elemento do artigo |
| Formulação: H1-H8 | **manter**, com as quatro declarações de caso-limite (P3.4, P3.5) |
| Formulação: função objetivo | **manter**, acrescentando a correspondência com o ITC-2007 e a justificativa dos pesos |
| Formulação: variáveis de decisão | **acrescentar** em apêndice |
| Método: preparação da inicial | **manter**, redimensionando a alegação sobre os quatro construtivos |
| Método: destruição, reparo, aceitação | **aprofundar** com a subseção de parâmetros dos operadores |
| Método: seleção reativa | **aprofundar** com o posicionamento em AOS e as três propriedades de 6.3 |
| Método: avaliação incremental | **manter** |
| Avaliação: instâncias, ambiente, protocolo | **corrigir** (função de custo, parâmetros do racing, orçamento em iterações) |
| Avaliação: espaço de busca | **manter**, com a nota de notação |
| Ensaios preparatórios | **corrigir** (teste estatístico, tamanho de efeito, discussão da troca FO/tempo) |
| Corrida exploratória | **manter e reforçar** com a concentração dos cortes |
| Elites provisórias | **aprofundar** com 7.4 (a, b, c) |
| Consolidação | **manter**, definindo agora a regra de reavaliação |
| Discussão | **criar** |
| Conclusão | **reescrever** depois de tudo; acrescentar subseção de limitações |

### Dois exemplos de reescrita, no seu estilo, sem copiar nenhuma fonte

**Exemplo 1, frase de resultado do resumo.**

Atual:

> Em instâncias reais da UFES, o método obtém soluções, em média, X% melhores que as soluções
> iniciais, considerando a redução do valor da função objetivo.

Proposta (a preencher com os números da campanha final):

> Em duas instâncias reais da UFES, o método produziu solução factível em todas as N execuções, com
> função objetivo média de A (desvio B) em ALG_20241 e C (desvio D) em VIX_20241, sobre N sementes
> independentes. A configuração obtida por irace não diferiu da configuração de referência em
> VIX_20241 (Wilcoxon pareado, p = ...) e a superou em ALG_20241 (p = ..., tamanho de efeito ...),
> ao custo de E% de tempo adicional.

O que muda: o denominador some, o comparador aparece, a incerteza é quantificada e a troca com tempo
fica explícita.

**Exemplo 2, parágrafo de posicionamento da seleção reativa.**

Atual, o artigo apresenta o mecanismo e o contrasta apenas com Ropke e Pisinger. Proposta de
conteúdo, a redigir com suas palavras:

> A escolha de operadores por distribuições que se adaptam ao desempenho observado pertence à classe
> de seleção adaptativa de operadores, na qual se separam duas decisões: como transformar o resultado
> de uma aplicação do operador em crédito, e como transformar o histórico de créditos em
> probabilidade de escolha (Fialho et al., 2010). O mecanismo adotado aqui atribui como crédito a
> qualidade absoluta da candidata, agregada por média dentro de um segmento de B iterações, e
> converte médias em probabilidades por potência inversa. Difere, portanto, tanto do esquema de
> recompensas discretas combinadas por fator de reação (Ropke e Pisinger, 2006; Kiefer et al., 2017)
> quanto da estratégia de perseguição de Thierens (2005), que desloca a distribuição em direção ao
> operador de melhor desempenho por um passo de aprendizado. A forma funcional é transposta do GRASP
> com alfa reativo (Prais e Ribeiro, 2000), com o conjunto de valores do parâmetro substituído pelo
> portfólio de operadores; o adjetivo "reativo" segue o uso consagrado desde Battiti e Tecchiolli
> (1994) para mecanismos que ajustam parâmetros a partir do próprio histórico de busca.

---

## Como foi verificado, e limites desta auditoria

**Ambiente.** VM Linux local do desktop (não o Windows do experimento), Python 3.10.12, `pdftotext`
para extração dos PDFs. Nada foi executado do solver; nenhum experimento foi rodado; nenhum arquivo
do repositório foi alterado.

**Fontes lidas integralmente:** `tabela_horario.tex`, `tabela_horario.bib`,
`resultados/provisorios_20260914/tabelas.tex` e `dados.json`, `docs/referencias/README.md` e
`GUIA_CITACOES_ARTIGO.md`, `timetable/evaluation/*.py` (oito módulos), `timetable/solver/selecao/selecao_reativa.py`,
`tuning/irace/scenarios/alns_reativo_740/{scenario,parameters,default,protocolo}.txt|toml`,
`tuning/irace/instances/{train,test}.txt`, `config/*.toml`, `ERI-ES-2024-ARTIGO` (Lima et al., 2024),
e as três auditorias anteriores no projeto.

**Fontes lidas parcialmente:** `timetable/solver/alns.py` (blocos de crédito, aceitação, temperatura,
prioridade), `timetable/solver/alns_destroy_ops.py` (sorteio por $\kappa$),
`tuning/irace/target_runner.py` (custo, avisos, iniciais), `ALNS_Kiefer.pdf` (seções 3.1 a 3.3, 4.2,
Tabelas 3, 10 e 11), `Souza-TCC-MBV-GRASP.pdf` (seção 3.3.2 e referências), os 48 PDFs de
`docs/referencias` (primeira página e seção de referências, por script).

**Verificações computacionais que fiz:**

| # | O que | Como | Resultado |
|---|---|---|---|
| V1 | Chaves do `.bib` citadas e não citadas | extração e `comm` | 15 de 25 citadas |
| V2 | Risco de plágio | n-gramas de 8 palavras, texto normalizado, artigo contra 48 PDFs | 1 n-grama, e é nome de método |
| V3 | Recorrência bibliográfica | busca de fragmentos de título em seções de referências detectadas | tabela de 3.4; mínimos confirmados |
| V4 | FO das iniciais | leitura dos `melhor.json` | confere com o artigo |
| V5 | Ambiente, paralelismo, orçamento, tempo de parede, sementes | `manifesto.json`, `rodada.json`, `execucao.json` | tudo confere |
| V6 | Os seis cortes | `avisos_orcamento.log` | conferem, e estão concentrados em dois blocos |
| V7 | Elites e parentesco | `dados.json` | duas linhagens |
| V8 | Posição das elites nos domínios, Spearman, percentuais | script Python sobre a Tabela 3 e a Tabela 4 do artigo | tabelas de 7.4 |
| V9 | Metadados das referências recomendadas | Crossref, páginas de editora, bibliografia anotada de GRASP | 7 verificadas, 4 marcadas como não verificadas |
| V10 | $p_{\max}=550$ | conferência da fórmula contra `estimar_p_max` | confere |

**Limites.** (i) Não executei o solver nem reproduzi nenhum resultado numérico do artigo além dos que
constam em arquivos; os valores das Tabelas 3 e 4 foram tomados como dados de entrada, não
reauditados contra o `irace.Rdata`. (ii) Não li os 16 destrutivos e os 11 reparos um a um; li a
política comum, o despachante e o sorteio por $\kappa$. (iii) A contagem bibliográfica de 3.4 usa
detecção heurística de seção de referências e falhou em 6 dos 48 arquivos; são mínimos, não uma
revisão sistemática. (iv) A busca por "trabalho que já faça exatamente esta combinação" foi feita nas
referências locais e em buscas na web nesta sessão; **ausência de resultado não é prova de
inexistência**, e nenhuma alegação de ineditismo deve se apoiar só nisso. (v) Não verifiquei se o
achado A6 da auditoria de 09/09 (ordenação MRV do `fo_gulosa_cpp`) continua aberto. (vi) Quatro
referências recomendadas estão marcadas como não verificadas e não devem entrar no `.bib` sem
conferência.
