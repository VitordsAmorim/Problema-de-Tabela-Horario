# Modelo e algoritmo UFES

Fluxo UFES vigente: representação, restrições, função objetivo, construtivos e ALNS.
O ITC-2007 está em [ITC2007.md](ITC2007.md), os métodos de comparação em
[BRKGA_E_CPLEX.md](BRKGA_E_CPLEX.md), a execução em [EXECUCAO_WINDOWS.md](EXECUCAO_WINDOWS.md)
e os parâmetros da sintonia em [espaco_de_busca.md](espaco_de_busca.md).

## Arquitetura

`problems/ufes/` define entrada, domínios, restrições, FO e solução;
`solver/construtivos/ufes/` constrói; `solver/alns/ufes/` busca;
`solver/alns/selecao/` escolhe operadores. `mecanismos.py` compartilha SA,
resfriamento e orçamento, sem regras de domínio. `experiments/` valida iniciais,
executa e registra; `visualization/` exporta sob demanda.

## Representação e admissibilidade

Cada encontro semanal vira uma aula atômica. A alocação associa aula, dia, índice de horário,
recurso e professor elegível. `Curso` no código significa disciplina. Professores listados
para uma disciplina são alternativas: não representam docência conjunta nem obrigam que
todos os encontros escolham o mesmo professor.

Restrições hard. Uma solução final admissível precisa:

- alocar todas as aulas exatamente uma vez, dentro do horizonte;
- usar recurso existente, tipo compatível, capacidade suficiente e professor elegível;
- evitar conflitos simultâneos de professor, disciplina, currículo e recurso;
- respeitar indisponibilidades da disciplina e fixações;
- respeitar a união dos turnos dos vínculos curriculares obrigatórios.

Vínculos optativos também participam dos conflitos de currículo. Disciplinas com algum
vínculo obrigatório usam a regra dos turnos obrigatórios; a penalidade de turno optativo
não se aplica a elas. Turnos têm intervalos disjuntos. `min_dias_trabalho` é metadado e
não impõe mínimo de dias. Não presumir indisponibilidades de professor ou sala que a
instância não representa.

Aula fixa preserva dia, horário e professor escolhido na inicial. Sala explícita também
é obrigatória; sem sala explícita, a busca pode trocar apenas por recurso admissível.
Uma fixa temporariamente removida mantém essa referência de professor.

Alocar e desalocar verificam chaves e índices antes de mutações. A certificação final
reconstrói conflitos a partir das alocações, independentemente dos índices incrementais.
FO baixa ou solução parcial sem conflitos não comprovam admissibilidade: aulas ausentes
são contabilizadas separadamente.

## Função objetivo

`config/ufes/pesos_soft.toml` é obrigatório e fornece seis pesos explícitos. Os pesos
gravados nos TXT/CTT são apenas registro. Para uma solução completa,
$FO(s)=\sum_r w_r\,P_r(s)$:

| Componente | Peso | Penalidade bruta $P_r$ |
|---|---:|---|
| `estabilidade_sala` | 5 | Salas distintas por disciplina menos uma, com mínimo zero |
| `estabilidade_horario` | 5 | Aulas da disciplina menos a frequência de seu índice de horário modal |
| `janelas_professor` | 50 | Períodos vazios entre aulas do professor no mesmo dia |
| `compactacao_curriculo` | 100 | Aulas isoladas por currículo/dia, sem vizinha imediatamente anterior ou posterior |
| `optativas_turno` | 100 | Aula fora do turno do vínculo optativo aplicável |
| `sobrecarga_professor` | 1000 | Eventos manhã/noite no mesmo dia e noite/manhã no dia seguinte |

No horário modal, empates são apresentados pelo menor índice, sem mudar a penalidade.
Para períodos vagos, com os horários ocupados distintos $h_1<\dots<h_n$ do professor no dia:

$$G=\sum_{i=1}^{n-1}\left(h_{i+1}-h_i-1\right),\qquad G=0\ \text{se}\ n\le 1.$$

Contam-se inclusive lacunas entre turnos. Não há isenção de almoço nem contagem antes da
primeira ou depois da última aula. A unidade é período, não minuto. A variante vigente é
`periodos_vagos`; a métrica v3 (isolamento) é recusada como métrica atual.

Sobrecarga identifica manhã por Mat/M/Matutino/Manhã e noite por Not/N/Noturno/Noite, sem
distinção de caixa ou acentos. Vespertino não substitui noturno. Cada padrão vale uma unidade
por professor/dia, ambos podem ocorrer e não há fechamento circular da semana.

## Construção

O pipeline executa quatro métodos com geradores reiniciados na semente de construção:

| Método | Escolha do candidato viável |
|---|---|
| `guloso_restricao_mrv_lcv` (`guloso`) | MRV para escolher aula e LCV aproximado para candidato |
| `aleatorio` | MRV e sorteio uniforme de candidato |
| `fo_gulosa_cpp` | MRV e menor FO da inserção, com sorteio entre empates |
| `fo_elite` | MRV e sorteio entre os melhores candidatos por FO |

MRV prioriza a aula com menos opções viáveis no estado corrente. A elite tem
$\max(1,\lfloor\alpha n\rfloor)$ candidatos; `--elite` controla $\alpha$. Não é um limiar
entre custos mínimo e máximo. `fo_gulosa_cpp` é implementado em Python.

Quando não há candidato, a explosão tenta deslocar uma cadeia de bloqueadores e invalida os
candidatos calculados antes. Falha heurística não prova inviabilidade da instância.
Mesmos dados, código, parâmetros, ambiente e semente reproduzem a grade; arquivos
regenerados diferem em tempos e datas.

A escolha entre construtivos prioriza factibilidade, menos aulas ausentes e menor FO.
`melhor.json` conserva a solução, as avaliações dos quatro métodos, semente, parâmetros e
hashes. O ALNS carrega uma inicial compatível existente e nunca chama o construtivo para
contornar falhas.

## ALNS

`alns_search` recebe contexto, inicial, RNG, parâmetros tipados e callbacks.
`solver/base.py` adapta os dicionários externos. Não reconstruir inicial ao carregar.

### Dinâmica da busca

Produção usa seleção reativa. A busca parte da construção salva, escolhe um destrutivo
e um reparo a cada iteração e preserva separadamente a melhor solução completa factível.
Pode explorar candidatas parciais com pontuação $F(s)=FO(s)+\lambda\,u(s)$, em que $u$
é o número de aulas ausentes. Essa penalidade não integra a FO reportada.

O pedido de destruição é $k=\min\{|s|,\max(m,\operatorname{round}(f|s|))\}$. A remoção
efetiva depende do operador e das fixações. Após o reparo, uma piora $\Delta$ de pontuação
é aceita com probabilidade $e^{-\Delta/T}$. O resfriamento é geométrico; na sintonia,
temperatura mínima e taxa derivam de $\rho$ e do orçamento ([espaço de busca](espaco_de_busca.md)).

Portfólio ativo, 16 destrutivos:

| Destrutivos | Orientação |
|---|---|
| `random_destroy`, `random_period_destroy`, `room_day_destroy` | Aleatoriedade, período ou recurso/dia |
| `worst_destroy`, `worst_curso_destroy`, `random_penalty_destroy` | Custos e disciplinas penalizadas |
| `related_destroy` | Proximidade entre aulas |
| `isolation_capacity_destroy`, `spread_stability_destroy` | Isolamento/capacidade e dispersão/estabilidade |
| `curriculum_destroy`, `teacher_destroy` | Currículo ou professor |
| `unassigned_focused_destroy` | Bloqueios associados a aulas ausentes |
| `worst_turno_destroy`, `janelas_professor_destroy` | Turnos e períodos vagos |
| `sobrecarga_professor_destroy`, `optativas_turno_destroy` | Componentes docentes e optativas |

`worst_destroy` usa `worst_sample_size=12` e remove no máximo 12 aulas. O catálogo exato
está em `solver/alns/ufes/destrutivos.py`; operadores definidos fora da lista ativa não
entram no experimento.

E 11 reparos:

| Reparos | Regra principal |
|---|---|
| `greedy_repair` | Ordem por domínio, currículos e alunos; primeiro candidato admissível |
| `best_insertion_repair` | Na mesma ordem de aulas, melhor custo de inserção por aula |
| `greedy_noise_repair` | Versão gulosa com ruído no custo de inserção |
| `regret_repair`, `regret_noise_repair` | Priorizar o arrependimento de adiar a melhor opção |
| `2stage_best_repair`, `2stage_best_noise_repair` | Reinserção e refinamento das salas |
| `sobrecarga_professor_repair`, `compactacao_curriculo_repair` | Custo priorizado para o componente indicado |
| `janelas_professor_repair`, `optativas_turno_repair` | Custo priorizado para o componente indicado |

O refinamento em duas etapas pode percorrer todas as aulas alocadas para melhorar salas.
Regret-k soma excessos de custo das alternativas sobre a melhor; alternativas faltantes
recebem `p_max_noise`, estimativa operacional e não limite superior provado da FO.
Reaquecimento, penalidade adaptativa e destruição decrescente estão desligados.
Swap e relocate isolados não fazem parte do laço.

Custo devolvido ao irace (`tuning/irace/target_runner.py`, `_custo`): $FO_{best}+10^6\cdot u$
se a solução final é hard-factível e $10^{12}$ caso contrário. Na prática é lexicográfico,
e é distinto da penalidade interna $\lambda$ que o irace sintoniza.

## Seleção reativa

Cada família (destrutivos, reparos) mantém sua distribuição. O aquecimento sorteia sem
reposição até todos os operadores terem sido escolhidos uma vez; não se repete a cada
segmento. A cada $B$ iterações:

$$M_i=\text{média de }F\text{ das candidatas do segmento em que }i\text{ foi usado},\qquad
q_i=\left(\frac{1}{\max(M_i,\varepsilon)}\right)^{\delta},\qquad P_i=\frac{q_i}{\sum_j q_j}.$$

Operador sem observação recebe a média das médias dos observados; sem nenhuma observação,
a distribuição é mantida. Destruição e reparo recebem a mesma pontuação da candidata: o
crédito é compartilhado e não estima efeito separado de cada um.

`pontuacao_media_execucao` resume a execução; `ultima_atualizacao` registra janela,
contagens, média observada, média utilizada, imputação e $q$ que produziram `prob_selecao`.
Não reconstruir a probabilidade final pela média acumulada. O segmento parcial final não
força recálculo.

## Registro e interrupção

O avaliador incremental é confrontado com a avaliação completa nos testes. O registro final
conserva componentes, histórico da melhor FO, mudanças e orçamento cumprido. Ctrl+C preserva
a incumbente como interrompida (código 130), sem salvar o estado do RNG para retomada exata.
A CLI UFES e os novos lotes de 20 sementes encerram automaticamente somente por tempo,
com padrão de 180 segundos por execução. Não param por ausência de melhoria nem por
número de iterações. O horizonte térmico e Tmin controlam somente o resfriamento.
O prazo é cooperativo, conferido entre operações; não é prazo rígido. Controles explícitos
por iterações e os protocolos congelados de sintonia permanecem independentes desse padrão.

## Texto acadêmico

Descrever o que está implementado, distinguindo pontuação $F$, FO e admissibilidade. O
capítulo de proposta está em
[ch3-proposta.tex](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch3-proposta.tex).
A formulação indexada ainda precisa ser consolidada no texto; o MILP do
[CPLEX UFES](BRKGA_E_CPLEX.md#cplex-ufes) serve de base. Avaliar com construção fixa
mede a busca condicionada àquela inicial.

Divergências entre o pseudocódigo do artigo (`Artigo_SBPO2026_LaTeX/tabela_horario.tex`,
Algoritmo 2) e a implementação, ainda não corrigidas no texto:

1. **Incumbente.** O pseudocódigo atualiza a melhor por $f(s')<f^*$, com $f$ incluindo a
   penalidade de faltantes; uma parcial poderia substituir uma completa. O código usa a
   chave lexicográfica $\chi$ (factibilidade, faltantes, FO). Usar $\chi$ no pseudocódigo.
2. **Hard.** O código rejeita candidata com conflito hard antes da decisão do SA; o
   pseudocódigo não mostra isso. Incluir, mantendo a pontuação registrada para os dois
   operadores mesmo quando a candidata é rejeitada.
3. **Notação.** $D$ (dias e destrutivos), $R$ (salas e reparos), $A$ (aulas e aulas
   removidas), $f$ e $F$, $\gamma$ e $\beta$ estão reutilizados. Usar símbolos distintos.
4. **Sorteio.** O código sorteia $u$ só no ramo em que a aceitação é necessária; sortear em
   toda iteração muda a trajetória. Pôr o sorteio no ramo ou declarar que o pseudocódigo
   não especifica o consumo do RNG.
5. **Texto ao redor.** O parágrafo que diz que o pseudocódigo "omite apenas detalhes de
   instrumentação" deixou de ser verdadeiro.

Ajustar apenas o artigo; os arquivos de referência em `Artigo_Dissertacao/pseudocodigos/`
não devem ser alterados.
