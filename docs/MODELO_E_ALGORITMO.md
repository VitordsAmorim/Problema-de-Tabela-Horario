# Modelo e algoritmo de produção

Revisado em 17/09/2026. Descreve o fluxo UFES atual; os algoritmos históricos foram retirados
da árvore ativa e podem ser consultados no histórico Git. Para execução, ver
[Windows](EXECUCAO_WINDOWS.md); para sintonia,
[espaço de busca](espaco_de_busca.md) e [experimentos](EXPERIMENTOS.md).

## Arquitetura

| Etapa | Fonte principal | Responsabilidade |
|---|---|---|
| Entrada | `timetable/cli.py`, `config/ufes/experimento.toml` | Selecionar etapa, parâmetros e destino |
| Leitura | `problems/ufes/{parsing,models,expansion,domain}/` | Validar instância, expandir aulas e domínios |
| Contexto | `problems/ufes/contexto.py` | Montar problema, aulas, cache e avaliador canônicos |
| Construção | `solver/construtivos/ufes/`, `experiments/construcao.py` | Comparar quatro métodos e salvar a inicial |
| Carregamento | `experiments/artefatos.py`, `experiments/iniciais.py` | Conferir compatibilidade e manifesto |
| Busca | `solver/alns/ufes/algoritmo.py`, `solver/alns/selecao/` | Destruir, reparar, aceitar e preservar incumbente |
| Validação | `problems/ufes/{constraints,evaluation,solution}/` | Restrições, penalidades e integridade da solução |
| Referência institucional | `problems/ufes/referencia_institucional.py` | Avaliar e comparar a grade projetada |
| Registro | `experiments/runner.py`, `utils/config_snapshot.py` | JSON canônico, orçamento e procedência |
| Derivados | `experiments/reexportacao.py`, `visualization/resultado_excel.py` | Excel/CSV a partir do JSON |

Os diretórios da tabela são relativos a `timetable/`, salvo os caminhos explicitamente completos.
R/irace é necessário apenas à sintonia. Não há interface Streamlit no fluxo de produção.

`experiments/pipeline.py` é uma entrada de compatibilidade para o contexto UFES.
`core/` contém caminhos e envelope de resultado, sem regras do problema.
O [BRKGA clássico](BRKGA.md) tem motor compartilhado e decodificadores próprios.
O [MILP CPLEX UFES](CPLEX_UFES.md) mantém essas mesmas regras e seis componentes;
seu guia descreve as linearizações e a validação limitada pela licença Community.
O [modelo, construtivo e ALNS-ITC](ITC2007.md)
são independentes. `solver/alns/mecanismos.py` reúne seleção, aceitação SA, resfriamento,
orçamento e captura da incumbente, mantendo os operadores em cada problema.
Estrutura e equivalência anteriores: [migração](MIGRACAO_UFES.md).

## Representação e admissibilidade

Cada encontro semanal vira uma aula atômica. A alocação associa aula, dia, índice de horário,
recurso e professor elegível. `Curso` no código significa disciplina. Professores listados
para uma disciplina são alternativas: não representam docência conjunta nem obrigam que
todos os encontros escolham o mesmo professor.

Uma solução final admissível precisa:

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

Alocar e desalocar verificam chaves e propriedade dos índices antes de mutações.
A certificação final reconstrói conflitos a partir das alocações, independentemente dos
índices incrementais. Avaliação suave baixa ou uma solução parcial sem conflitos não
comprovam admissibilidade: aulas ausentes são contabilizadas separadamente.

## Função objetivo

`config/ufes/pesos_soft.toml` é obrigatório e fornece seis pesos explícitos. Os valores gravados
em TXT/CTT são históricos. Para uma solução completa, `FO(s) = soma(w_r * P_r(s))`:

| Componente | Peso | Penalidade bruta |
|---|---:|---|
| `estabilidade_sala` | 5 | Salas distintas por disciplina menos uma, com mínimo zero |
| `estabilidade_horario` | 5 | Aulas da disciplina menos a frequência de seu índice de horário modal |
| `janelas_professor` | 50 | Períodos vazios entre aulas do professor no mesmo dia |
| `compactacao_curriculo` | 100 | Aulas isoladas por currículo/dia, sem vizinha imediatamente anterior ou posterior |
| `optativas_turno` | 100 | Aula fora do turno do vínculo optativo aplicável |
| `sobrecarga_professor` | 1000 | Eventos manhã/noite no mesmo dia e noite/manhã no dia seguinte |

No horário modal, empates são apresentados pelo menor índice, sem mudar a penalidade.
Para períodos vagos, ordenar os horários ocupados distintos `h1 < ... < hn` por professor/dia:

```text
G = soma(h[i+1] - h[i] - 1), para i=1,...,n-1
G = 0 se n <= 1
```

Contam-se inclusive lacunas entre turnos. Não há isenção de almoço nem contagem antes da
primeira ou depois da última aula. A unidade é período, não minuto. A variante vigente é
`periodos_vagos`; registros antigos v3 mediam isolamento e não podem ser reinterpretados.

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
`max(1, floor(alpha * n))` candidatos; `--elite` controla sua fração. Não é um limiar
entre custos mínimo/máximo. O nome `fo_gulosa_cpp` é histórico: a implementação é Python
e seu nome não comprova equivalência exata com uma implementação C++.

LCV é determinístico na escolha usual, mas a recuperação por explosão usa sorteios.
Os outros métodos também usam aleatoriedade. Mesmos dados, código, parâmetros, ambiente e
semente permitem reproduzir a grade; isso não significa independência da semente nem
igualdade byte a byte de arquivos regenerados, que incluem tempos e datas.

Quando não há candidato, a explosão tenta deslocar uma cadeia de bloqueadores. Uma explosão
bem-sucedida invalida os candidatos previamente calculados, que precisam ser reconstruídos.
Falha heurística não prova inviabilidade matemática da instância.

A escolha entre construtivos prioriza factibilidade, menos aulas ausentes e menor FO.
`melhor.json` conserva a solução, avaliações dos quatro métodos, semente, parâmetros e hashes.
O ALNS carrega uma inicial compatível existente; não chama o construtivo para contornar falhas.

## ALNS

Produção aceita a seleção reativa. A busca parte da construção salva, escolhe um destrutivo
e um reparo a cada iteração e preserva separadamente a melhor solução completa factível.
Pode explorar candidatas parciais com pontuação `F(s) = FO(s) + lambda * u(s)`, em que `u`
é o número de aulas ausentes. Essa penalidade não integra a FO suave reportada.

O pedido de destruição é `min(|s|, max(m, round(f * |s|)))`. Remoção efetiva depende do
operador e das fixações: o pedido não garante a mesma quantidade removida em todas as regras.
Após o reparo, a aceitação de uma piora de pontuação `Delta` usa `exp(-Delta/T)`.
O resfriamento de produção é geométrico; a sintonia deriva temperatura mínima e taxa a
partir de rho e do orçamento. Fórmulas e limites estão no guia de parâmetros.

O portfólio ativo contém:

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

`worst_destroy` usa `worst_sample_size=12`, limitando a remoção desse operador à amostra.
O catálogo exato está em `solver/alns/ufes/destrutivos.py`; operadores definidos mas fora da lista
ativa não integram automaticamente o experimento.

| Reparos | Regra principal |
|---|---|
| `greedy_repair` | Ordem por domínio, currículos e alunos; primeiro candidato admissível |
| `best_insertion_repair` | Na mesma ordem de aulas, melhor custo de inserção por aula |
| `greedy_noise_repair` | Versão gulosa com ruído no custo de inserção |
| `regret_repair`, `regret_noise_repair` | Priorizar o arrependimento de adiar a melhor opção |
| `2stage_best_repair`, `2stage_best_noise_repair` | Reinserção e refinamento das salas |
| `sobrecarga_professor_repair`, `compactacao_curriculo_repair` | Custo priorizado para o componente indicado |
| `janelas_professor_repair`, `optativas_turno_repair` | Custo priorizado para o componente indicado |

O refinamento em duas etapas pode percorrer todas as aulas alocadas para melhorar salas;
não se limita às recém-inseridas. Regret-k soma excessos de custo das alternativas sobre a
melhor; alternativas faltantes recebem `p_max_noise`, que é uma estimativa operacional,
não limite superior provado da FO. Alterar essas regras é mudar o método.
Reaquecimento, penalidade adaptativa e destruição decrescente estão desligados no protocolo
vigente. Swap e relocate isolados não são etapas adicionais do laço de produção.

## Seleção reativa e leitura das estatísticas

Cada família mantém sua distribuição. O aquecimento sorteia sem reposição até todos os
operadores terem sido escolhidos uma vez; não reinicia a cada segmento. A cada B iterações:

```text
M_i = média da pontuação F das candidatas no segmento em que i foi usado
q_i = (1 / max(M_i, epsilon)) ** delta
P_i = q_i / soma(q_j)
```

Para operador sem observação, usa-se a média das médias dos operadores observados.
Sem observação de nenhum operador, mantém-se a distribuição. Destruição e reparo recebem
a mesma pontuação da candidata: o crédito é compartilhado e não estima efeito causal separado.

`pontuacao_media_execucao` resume toda a execução; `ultima_atualizacao` registra a janela,
contagens, média observada, média utilizada, imputação e q que produziram `prob_selecao`.
Não reconstruir a probabilidade final usando a média acumulada. O segmento parcial final
não causa recálculo forçado. O campo de pesos da roleta histórica não mede seleção reativa.

O avaliador incremental acelera custos e é confrontado com a avaliação completa nos testes.
O registro final conserva componentes, trajetória, mudanças e orçamento cumprido. Ctrl+C
preserva a incumbente como interrompida, sem salvar todo o estado para retomada exata do ALNS.
O teto de tempo é checado entre iterações; não é prazo rígido.

## Texto acadêmico

Descrever o que está implementado, distinguindo pontuação transitória, FO e admissibilidade.
O capítulo de proposta está em
[ch3-proposta.tex](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch3-proposta.tex).
A formulação indexada completa ainda deve ser consolidada no texto; isso não exige um novo
solver exato. A avaliação com uma construção fixa mede a busca condicionada àquela inicial.
