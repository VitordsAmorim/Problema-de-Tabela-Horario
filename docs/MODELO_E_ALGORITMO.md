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

O ALNS UFES tenta melhorar uma tabela-horário retirando e recolocando parte das aulas.
O portfólio completo tem **16 destrutivos e 11 reparos**. Cada iteração combina um de cada
grupo. São 176 pares possíveis, com uma distribuição de probabilidades para os 16 e outra
para os 11. O problema ITC-2007 possui modelo e portfólio próprios, com 12 destrutivos e
5 reparos. O Algoritmo 1 do artigo descreve especificamente o fluxo temporal da UFES.

### Dinâmica da busca

Três grades têm papéis diferentes. A **corrente** é o ponto de partida da tentativa seguinte.
A **candidata** é uma cópia da corrente depois da remoção e do reparo. A **incumbente** guarda
a melhor grade completa e factível conhecida quando a inicial é factível. A corrente pode
piorar e até ter aulas ausentes enquanto a incumbente continua disponível.
Nos experimentos do artigo, partir de uma inicial completa e validada garante que já
existe uma grade que pode ser entregue mesmo se a busca terminar sem nenhuma melhoria.

1. Carregar a inicial salva, conferir sua identidade, reavaliá-la e guardar uma cópia. A semente da busca controla seus sorteios. A construção tem semente e registro próprios.
2. Sortear o destrutivo e o reparo. Na cópia da corrente, retirar as aulas escolhidas e tentar reinserir tanto as retiradas agora quanto as que já estavam ausentes.
3. Avaliar a candidata inteira. A FO soma as seis penalidades ponderadas da grade. Para comparar estados parciais, a busca usa **F = FO + π × u**, em que *u* conta as aulas ausentes. Cada um dos dois operadores recebe a mesma pontuação F, inclusive se a candidata acabar rejeitada.
4. Decidir se a candidata passa a ser a corrente. Uma violação rígida além de aulas ausentes impede o aceite e leva a uma pontuação de pelo menos 10¹². A melhora da incumbente é aceita diretamente, assim como uma redução de F superior a 10⁻⁹ em relação à corrente. Os demais casos passam pelo sorteio de recozimento simulado.
5. Guardar uma nova incumbente quando melhora a chave ordenada por factibilidade, número de faltantes e FO. Partindo de uma inicial factível, isso exige uma grade completa de FO estritamente menor. Resfriar, registrar a iteração e continuar enquanto houver orçamento. Ao final, restaurar a incumbente e submetê-la à validação completa.

As seis parcelas da FO na UFES são estabilidade de sala (peso 5), estabilidade do índice de
horário (5), períodos vagos do professor (50), aulas isoladas no currículo (100), optativas
fora do turno aplicável (100) e sobrecarga do professor (1.000). Os custos de inserção podem
ser calculados por diferenças incrementais. A candidata reparada e a grade devolvida passam
pelo avaliador completo. [Pesos](../config/ufes/pesos_soft.toml) · [Laço da busca](../timetable/solver/alns/ufes/algoritmo.py)

### Uma iteração em seis períodos

Quatro aulas A, B, C e D usam o mesmo professor, currículo e sala. Na grade inicial abaixo,
os períodos 2 e 3 são janelas do professor e A é a única aula isolada do currículo. Logo,
FO = 2 × 50 + 1 × 100 = 200. O exemplo ilustrativo do artigo usa π = 1.000.

| Estado | 1 | 2 | 3 | 4 | 5 | 6 | FO | Ausentes | F |
|---|---|---|---|---|---|---|---:|---:|---:|
| Corrente | A | · | · | B | C | D | 200 | 0 | 200 |
| Após a remoção | A | · | · | · | · | · | 100 | 3 | 3.100 |
| Candidata após o reparo | A | B | C | D | · | · | 0 | 0 | 0 |

Ao retirar B, C e D, desaparecem as duas janelas. O custo da grade cai para 100, mas faltam
três aulas. Esse estado intermediário ainda está nas mãos do reparo. Ao recolocá-las em
2, 3 e 4, desaparece também o isolamento de A. **O crédito do par é 0**, a pontuação da
candidata reparada. Se a incumbente era a grade inicial e a cópia termina no prazo, a
grade de FO 0 passa a ser corrente e incumbente. [Grade e custos conferidos pelo avaliador](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/figuras/metodo/exemplo_validado.json)

### O que os 16 destrutivos retiram

Se há *n* aulas alocadas, a meta é **k = min(n, max(m, round(f × n)))**, com piso *m* = 3
e fração *f*. No perfil do artigo, uma grade com 100 aulas pede 20 remoções. O destrutivo
por pior custo examina até 13 nessa configuração. Já um bloco de 22 aulas elegíveis de um
professor pode sair inteiro. Uma fixa com sala explícita fica protegida. Uma fixa sem sala
explícita pode sair temporariamente se o professor da inicial estiver vinculado. Ao voltar,
preserva horário e professor e só pode trocar para uma sala admissível.

| Operador | Como escolhe as aulas |
|---|---|
| `random_destroy` | Sorteia aulas elegíveis sem reposição. Toda aula elegível tem a mesma chance inicial. |
| `random_period_destroy` | Sorteia pares dia–período e esvazia cada período escolhido de suas aulas elegíveis. |
| `room_day_destroy` | Sorteia pares sala–dia e retira em bloco as aulas elegíveis daquela sala no dia. |
| `worst_destroy` | Amostra até *w* aulas. Retira cada uma em simulação, mede a variação da FO e a restaura. Seleciona até *k* aulas com as menores variações. |
| `worst_curso_destroy` | Soma por disciplina os custos atribuídos às suas aulas. Favorece as disciplinas mais caras e retira em bloco suas aulas elegíveis. |
| `random_penalty_destroy` | Sorteia primeiro aulas de disciplinas com custo atribuído positivo. Se faltarem aulas para a meta, completa o sorteio entre as demais. |
| `related_destroy` | Parte de uma aula aleatória. A cada escolha, toma uma das já selecionadas como referência e favorece turmas de tamanho próximo, com currículos ou professores elegíveis em comum. |
| `isolation_capacity_destroy` | Favorece aulas isoladas em mais currículos, sem aula vizinha no período anterior ou seguinte do dia. Sem isoladas, sorteia entre as elegíveis. Na UFES, capacidade de sala é rígida. |
| `spread_stability_destroy` | Favorece disciplinas com maior soma ponderada das instabilidades de horário e de sala. Retira suas aulas elegíveis em bloco. |
| `curriculum_destroy` | Dá prioridade a currículos com mais aulas isoladas e retira em bloco suas aulas elegíveis. |
| `teacher_destroy` | Sorteia professores e retira, por professor, todas as aulas elegíveis. |
| `unassigned_focused_destroy` | Conta quantas vezes uma aula ocupa recurso, disciplina, professor ou currículo nas opções de aulas faltantes. Retira os bloqueadores mais frequentes. Sem faltantes ou bloqueadores, sorteia aulas. |
| `worst_turno_destroy` | Agrega por turno os custos atribuídos às aulas removíveis, favorece os turnos mais caros e sorteia até *k* aulas em um turno escolhido. |
| `janelas_professor_destroy` | Prioriza professores com janelas. Nos dias com lacuna, tenta retirar a primeira e a última aula. Sem professor penalizado, sorteia entre as elegíveis. |
| `sobrecarga_professor_destroy` | Favorece professores com sobrecarga e embaralha suas aulas elegíveis. A aula retirada pode estar fora dos horários que geraram a penalidade. |
| `optativas_turno_destroy` | Sorteia optativas que o avaliador marcou fora do turno. Completa a meta com aulas aleatórias se necessário. |

Nas remoções com lista ordenada e escolha por posição, κ controla o viés. Para *N* itens
e um sorteio uniforme *U* entre 0 e 1 (sem incluir 1), eleva-se *U* a κ, multiplica-se
por *N* e toma-se a parte inteira. O primeiro item tem índice zero.
Um κ maior favorece o começo da lista. Esse sorteio ocorre *dentro* do destrutivo, depois
da escolha do operador. A lista ativa é `DESTROY_OPS_DISPONIVEIS`. As seis funções de
remoção por componente com prefixo `worst_` fora dessa lista não participam do sorteio.
[Implementação das remoções](../timetable/solver/alns/ufes/destrutivos.py)

### O que os 11 reparos recolocam

Os reparos tentam alocar a união das aulas recém-retiradas com as já ausentes, sem duplicatas.
Uma posição inclui dia, período, recurso e professor. Cada alternativa passa pelas verificações
rígidas. Se uma aula continua sem posição viável, pode permanecer ausente na candidata.
Nos reparos de ordem fixa, começa-se pelo menor domínio de período e recurso, depois por mais
currículos, mais alunos e, em caso de empate, pelo identificador.

| Operador | Como escolhe a aula e a posição |
|---|---|
| `greedy_repair` | Segue a ordem fixa das aulas e usa a primeira posição viável na ordem do domínio e dos professores. |
| `best_insertion_repair` | Segue a mesma ordem e testa as posições viáveis da aula da vez. Escolhe a de menor FO resultante. |
| `greedy_noise_repair` | Na mesma ordem, minimiza a variação da FO acrescida de ruído uniforme sorteado para cada alternativa. |
| `regret_repair` | Compara as aulas ainda pendentes. Insere primeiro a que mais perderia se deixasse escapar sua melhor posição. Recalcula as alternativas após cada inserção. |
| `regret_noise_repair` | Calcula o mesmo arrependimento com custos perturbados por ruído. O ruído pode mudar tanto a aula prioritária quanto a posição escolhida. |
| `2stage_best_repair` | Sorteia a prioridade entre menos períodos com recurso livre, mais vínculos de currículo e professores elegíveis, ou ordem aleatória. Insere pela melhor posição e depois tenta melhorar as salas de todas as aulas alocadas. |
| `2stage_best_noise_repair` | Acrescenta ruído inteiro à prioridade e ruído ao custo da inserção na primeira etapa. O refinamento posterior de sala exige melhora da FO real, no mesmo horário e com o mesmo professor. |
| `sobrecarga_professor_repair` | Minimiza primeiro a sobrecarga docente gerada por manhã e noite no mesmo dia ou por noite seguida de manhã no dia seguinte. |
| `compactacao_curriculo_repair` | Minimiza primeiro o custo de aulas isoladas no dia dos currículos. |
| `janelas_professor_repair` | Minimiza primeiro os períodos vagos entre a primeira e a última aula do professor no dia. |
| `optativas_turno_repair` | Minimiza primeiro o custo dos vínculos optativos fora do turno aplicável. |

Os quatro últimos reparos seguem a ordem fixa de aulas e usam a FO total para desempatar
posições. O refinamento de salas dos dois reparos em duas etapas pode atingir até uma aula
que ficou na grade durante a destruição. As trocas de sala pertencem ao reparo. O laço
principal termina a geração da candidata sem iniciar uma busca local independente.

**Exemplo de arrependimento.** Para três alternativas de custo 5, 8 e 20 e ordem de
arrependimento 3, o valor é (8 − 5) + (20 − 5) = 18. Uma segunda aula com custos 6, 7 e 8
teria arrependimento 3. A primeira entra antes. Se há pelo menos uma posição viável e falta
uma alternativa entre as três, o algoritmo soma 550 por alternativa faltante com os pesos
vigentes. O ruído de inserção varia entre −η × 550 e +η × 550. Essa escala é usada na
escolha de posições. A avaliação final da candidata usa os custos reais.
[Catálogo](../timetable/solver/alns/ufes/catalogo.py) · [Reinserção](../timetable/solver/alns/ufes/reparacao.py) · [Reparos por componente](../timetable/solver/alns/ufes/reparos/soft.py)

## Seleção reativa

**Como começa o sorteio.** Cada grupo mantém sua lista de operadores ainda por experimentar.
Sorteia-se sem reposição entre os pendentes do respectivo grupo. Com o portfólio completo,
os 11 reparos aparecem nas primeiras 11 escolhas e os 16 destrutivos nas primeiras 16.
Na 12ª iteração o reparo já pode repetir. Terminado o aquecimento de cada grupo, a seleção
sorteia pela distribuição acumulada. Até o primeiro recálculo do artigo, as probabilidades
armazenadas são 1/16 = 6,25% por destrutivo e 1/11 ≈ 9,09% por reparo.

**Como o grupo aprende.** Ao término de cada segmento de *B* iterações, para cada operador
*i* do grupo:

1. Calcular a média *Mᵢ* das pontuações **F das candidatas reparadas** nas iterações em que o operador participou, aceitas e rejeitadas. Quanto menor essa média, melhor.
2. Se o operador ficou sem uso no segmento, atribuir a ele a média simples das médias dos operadores usados. Se ninguém foi observado, manter as probabilidades anteriores.
3. Calcular o peso **qᵢ = (1 / max(Mᵢ, ε))^δ**, com ε = 10⁻⁹. Esse piso permite usar até uma média zero. Dividir o peso de cada operador pela soma dos pesos do próprio grupo para obter **Pᵢ = qᵢ / Σq**. Assim as probabilidades somam 1 em cada grupo.
4. Zerar somas e contagens do segmento. O aquecimento ocorre uma única vez. A distribuição recém-calculada vale para as próximas escolhas. Uma janela incompleta ao encerrar fica registrada sem provocar outro recálculo.

**Conta de uma janela.** Imagine três operadores de um mesmo grupo, depois do aquecimento,
com *B* = 4 e δ = 2. A produziu 10 três vezes, B produziu 30 uma vez e C ficou sem uso.
A média atribuída a C é (10 + 30)/2 = 20. Calcular a média das quatro candidatas daria 15
e super-representaria A. A tabela mostra o sorteio seguinte.

| Operador | Usos | Média utilizada | Peso q | Probabilidade |
|---|---:|---:|---:|---:|
| A | 3 | 10 | 1/100 | 36/49 ≈ 73,47% |
| B | 1 | 30 | 1/900 | 4/49 ≈ 8,16% |
| C | 0 | 20 (imputada) | 1/400 | 9/49 ≈ 18,37% |

Triplicar o custo médio de A para chegar ao de B torna A nove vezes mais provável que B
quando δ = 2. Aumentar δ acentua a preferência por custos menores. Diminuir *B* faz o
seletor reagir mais cedo, a partir de menos observações. A unidade observada é o par
aplicado àquela corrente. Um reparo pode ter tido sorte com o destrutivo parceiro ou atuar
quando a busca já alcançou grades melhores. Sua probabilidade indica o que o método
sorteará com mais frequência. Para medir o efeito da adaptação, o controle uniforme mantém
o aquecimento e usa chances iguais dentro de cada grupo. [Seleção reativa](../timetable/solver/alns/selecao/selecao_reativa.py) · [Controle uniforme](../timetable/solver/alns/selecao/selecao_uniforme.py) · [Testes das contas](../tests/solver/test_selecao_reativa.py)

### Aceitação e temperatura

A probabilidade *Pᵢ* decide **qual operador usar**. Outra probabilidade decide **se a
candidata vira corrente**. Para uma piora de Δ = F(candidata) − F(corrente) > 0, a chance
de aceite é **exp(−Δ/T)**. Para Δ = 10, ela é 36,79% a T = 10 e 0,00454% a T = 1.
Essas temperaturas ilustram a regra. Um empate entre candidatas elegíveis que não melhora a
incumbente é aceito com probabilidade 1 e consome um sorteio. O aceite de uma piora dá
à próxima iteração outro ponto de partida, mantendo guardada a melhor grade factível.
Por exemplo, se uma candidata elegível reduz F em apenas 0,0000000005 e a incumbente
continua melhor, a candidata ainda é aceita com probabilidade 1. A tolerância de 10⁻⁹
faz essa diferença passar pelo sorteio, o que importa para reproduzir a trajetória com
a mesma semente.

No perfil absoluto, **γ = (Tmin/T₀)^(1/H)** e, ao concluir uma iteração,
**T ← max(Tmin, γ × T)**. O artigo chama essa taxa de β. As entradas térmicas são
`temperatura_inicial` e `temperatura_minima`, finitas e com 0 < Tmin < T₀.
*H* é o horizonte em iterações que leva ao piso de temperatura. No modo temporal,
havendo tempo, a busca continua no piso. Reaquecimento, penalidade adaptativa por
faltantes e redução progressiva da meta de destruição estão desligados nos perfis abaixo.
[Aceitação e resfriamento](../timetable/solver/alns/mecanismos.py)

### Qual configuração está em uso

| Controle | CLI UFES sem sobrescrita | Coleta temporal do artigo |
|---|---|---|
| Orçamento | 180 s de busca | 180 s totais, incluindo preparação e construção creditada |
| Fração de destruição e amostra de pior custo | 0,18 e 12 | 0,201338 e 13 |
| Viés κ na lista ordenada | 5 | 8,781055 |
| Ordem do arrependimento | 5 | 3 |
| Ruído de custo e ruído inteiro de prioridade | 0,04 e 6 | 0,039306 e 5 |
| Janela B e expoente δ | 100 e 2 | 128 e 2,194334 |
| Temperatura inicial e mínima | 50 e 0,05 | 143,991013 e 0,479538 |
| Horizonte térmico H | 740 | 4.943 |
| Penalidade π por aula ausente | 1.000 | 5.782,647534 |

No artigo, a tabela dos onze parâmetros identifica **r01_elite004**, selecionada na sintonia
de 24 h. Nessa execução, as candidatas 1 a 128 alimentam a primeira atualização, se a busca
chegar a ela. A 129ª é a primeira escolha que usa essas novas probabilidades. O resfriamento
tem γ ≈ 0,99884657. A CLI combina os valores-base com o perfil do experimento.
[CLI](../timetable/cli.py) · [Perfil da CLI](../config/ufes/experimento.toml) · [Valores-base](../timetable/solver/alns/ufes/config.py) · [Configuração do artigo](../config/ufes/alns_pos_irace.json)

A sequência de cinco dias na VIX selecionou **r02_elite004** em outro treino, a 180 s
totais, com B = 93, δ = 11,282131 e H = 4.757. A referência **r03_c374** foi selecionada
a 740 iterações, com parametrização térmica relativa. A consulta visual em Excel reutiliza
essa configuração com orçamento de 180 s de busca. O identificador e o orçamento do registro
indicam qual perfil reproduzir. Os parâmetros térmicos legados, como `razao_declinio` e
`fracao_piora_inicial`, existem para os controles que os declaram explicitamente.
[Protocolos de execução](EXPERIMENTOS.md) · [Referência a 740 iterações](../config/ufes/alns_selecionado.json) · [Espaço de busca](espaco_de_busca.md)

## Registro e interrupção

A execução registra a melhor FO factível, seus componentes e quando houve melhora.
`prob_selecao` e `ultima_atualizacao` permitem conferir o último recálculo de cada operador.
`pontuacao_media_execucao` cobre a execução inteira. `n_usos_pendentes` conta os usos da
janela ainda aberta. Por exemplo, se o perfil do artigo para entre as iterações 300 e 301,
a probabilidade final vem das iterações 129 a 256. As últimas 44 escolhas ficam pendentes.

**O que conta como iteração.** `orcamento.iteracoes_executadas` conta as iterações que
chegaram ao registro normal da trajetória. Quando o prazo interrompe uma tentativa já
iniciada, `alns.tentativa_interrompida` identifica a iteração, o destrutivo, o reparo,
a etapa em que a busca detectou a expiração, o tempo observado e se os dois seletores
receberam crédito. Isso explica, por exemplo, como um par de operadores pode receber
crédito por uma candidata avaliada cuja cópia como nova incumbente terminou tarde.
Se a busca encontra o prazo esgotado entre iterações, a última iteração concluída já
está na trajetória. Ao ler um registro antigo sem esse campo, a ocorrência de uma
tentativa interrompida permanece desconhecida.

**Quando uma melhoria entra na curva de FO.** O executor e a busca compartilham um prazo
monotônico. No regime de orçamento total, o prazo corresponde ao início da execução mais
o limite contratado, descontado o custo creditado da construção. Assim, o tempo de
preparação já corre contra o orçamento. A melhoria passa a valer quando a grade completa
e factível já foi avaliada e sua cópia terminou **antes** do prazo. Num orçamento total de
180 s, uma cópia concluída aos 179,99 s conta mesmo que a gravação ocorra depois. Aos
180,00 s ou 180,01 s prevalece a incumbente anterior. [Executor UFES](../timetable/experiments/runner.py) · [Publicação no ALNS](../timetable/solver/alns/ufes/algoritmo.py)

`cronograma_efetivo` informa temperaturas, taxa e horizonte. No perfil temporal da CLI e
nos lotes temporais, a parada automática é por tempo, inclusive quando a FO passa muitas
iterações sem melhorar. Uma interrupção por Ctrl+C preserva a incumbente reavaliada e o
estado de interrupção (código 130). A sequência do gerador aleatório não é salva para
retomada exata. [Registro das iterações e encerramento](../timetable/solver/alns/ufes/acompanhamento.py)

O executor temporal do irace usa a menor FO factível registrada no prazo ou 10¹² na ausência
de incumbente factível nesse prazo. O alvo histórico usa a regra externa FO + 10⁶ × faltantes
quando `hard_ok` é verdadeiro e 10¹² diante de violação rígida. O π da tabela acima pertence
à comparação interna entre estados da busca. [Executor temporal](../timetable/experiments/comparacao/adaptadores.py) · [Alvo histórico](../tuning/irace/target_runner.py)

## Texto acadêmico

### O código segue o Algoritmo 1 do artigo

O Algoritmo 1, “Estrutura do ALNS UFES com orçamento temporal”, e a equação de seleção
reativa descrevem o portfólio completo com inicial factível. **A lógica de busca confere.**
O quadro registra a comparação com a implementação da revisão `b045f9a28645`. Para o
prazo e a contagem das execuções atuais, ver [Registro e interrupção](#registro-e-interrupção).
[Artigo, seção Busca e seleção reativa](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex#L336)

| Trecho conferido | Resultado da comparação |
|---|---|
| Inicial e cópia protegida | O fluxo experimental reavalia a inicial, vincula os professores fixos e guarda uma cópia. O núcleo também admite uma inicial parcial cujas únicas violações sejam aulas ausentes. A garantia de devolver uma grade factível vale ao partir da inicial factível exigida pelo artigo. |
| Escolha de operadores e geração | Coincidem os 16 destrutivos, 11 reparos, os dois sorteios, a cópia da corrente e o reparo das aulas já ausentes. Uma fixa sem sala explícita pode sair temporariamente com referência docente vinculada. Sua reinserção continua sujeita ao horário e professor fixados. |
| Crédito e atualização | Coincidem a pontuação penalizada das candidatas, o crédito a ambos antes do aceite na UFES, o recálculo nos múltiplos de B, o tratamento de operadores sem uso e a normalização por grupo. O artigo indica separadamente que o ITC registra o crédito depois da decisão de aceite. |
| Aceitação e proteção da melhor grade | Coincidem a rejeição de outras violações rígidas, o recozimento e a ordem da chave da incumbente. Para melhora da corrente, o código exige redução de F superior a 10⁻⁹. Uma redução positiva menor ou igual a essa tolerância, sem melhora da chave, é aceita pelo ramo probabilístico e consome um sorteio. |
| Prazo antes do crédito | No pseudocódigo, a avaliação, F e a chave aparecem antes da segunda checagem de tempo. No código, a checagem vem logo após a avaliação integral. Depois vêm F e o crédito, e só então a chave. No limite do prazo, pode mudar se a última tentativa conta no seletor. |
| Publicação e saída | Ambos exigem copiar a melhoria dentro do prazo interno e reavaliam a grade devolvida. Se a cópia termina tarde, o código preserva a incumbente anterior e sai antes do resfriamento e do registro da iteração. O pseudocódigo ainda mostra o resfriamento após condicionar a publicação. |

**Como interpretar as 100 observações do artigo.** A tabela temporal usa a coleta da
revisão `43ce866a075d`. O artigo relata coincidência entre a FO de encerramento e a FO
disponível no prazo registrado nas 100 execuções. A auditoria da revisão `b045f9a28645`
identificou um intervalo entre a medição da preparação e o início do relógio interno da
busca. Os dados publicados permitem citar as FOs e os tempos registrados à época. Para
medir o efeito de um prazo compartilhado, seria necessária uma execução que o utilizasse.
[Recorte temporal do artigo](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/ufes_10_sementes_180s.json)

**Onde conferir no código.** Para entrada e fixações, ver `preparar_busca` e
`vincular_professores_fixos`. Para o crédito, a checagem de prazo e a publicação, seguir
`_avaliar_e_aceitar`. Para as probabilidades, ver `SelecaoReativa.atualizar`.
`montar_resultado` restaura e revalida a melhor grade. A regressão Toy a 740 iterações
confere grade, componentes, trajetória e sequência de sorteios em um controle por iterações.
Os testes da CLI temporal e da seleção cobrem o prazo e as janelas separadamente.
[Preparação](../timetable/solver/alns/ufes/preparacao.py#L116) · [Fixações](../timetable/problems/ufes/solution/fixacoes.py) · [Crédito e publicação](../timetable/solver/alns/ufes/algoritmo.py#L132) · [Regressão Toy](../tests/solver/test_protecao_ufes.py) · [Testes temporais](../tests/experiments/test_cli_tempo_ufes.py)

A sintonia UFES a 740 iterações é descritiva no treino; o piloto ITC não é avaliação
competitiva. Construção fixa mede a busca condicionada à inicial. O
[capítulo de métodos da dissertação](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/metodos.tex)
e os pseudocódigos em `Artigo_Dissertacao/pseudocodigos/` são materiais distintos;
os pseudocódigos de referência permanecem preservados.
