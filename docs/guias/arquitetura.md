# Documentacao Didatica do Projeto de Tabela-Horario

Material gerado em 05/04/2026, com foco em estudo, entendimento profundo do codigo e apoio a escrita academica no contexto de um mestrado em Informatica.

## Como ler este material

Este documento foi escrito para explicar o **codigo atual** do projeto, e nao apenas a teoria geral de timetabling. Quando a implementacao se afasta de uma formulacao classica da literatura, isso e apontado explicitamente. Quando existe algum modulo legado, parcial ou fora do pipeline principal, isso tambem e indicado.

O projeto, hoje, combina:

- leitura de instancias em formato inspirado no CCTT/ITC;
- expansao de cursos em aulas atomicas;
- construcao de dominios de alocacao;
- checagens hard incrementais e avaliacao global;
- construtivo guloso com MRV dinamico e LCV aproximado;
- busca tabu pura;
- busca tabu hibrida com ruin-and-recreate;
- ALNS com destroy e repair adaptativos;
- exportacao de PDFs, logs em JSON e experimentos em XLSX.

## 1. Visao geral do projeto

O objetivo do projeto e resolver um problema de **tabela-horario academica** no qual aulas precisam ser alocadas em pares **(dia, periodo)** e em um **recurso fisico** adequado, respeitando restricoes rigidas e minimizando penalidades associadas a criterios de qualidade.

Do ponto de vista academico, o problema pertence a familia de **course timetabling**. Cada curso pode gerar varias aulas ao longo da semana, e cada aula precisa ser colocada em um slot temporal e em uma sala ou laboratorio compativel. A solucao precisa ser **viavel** sob restricoes hard e, entre as solucoes viaveis, procura-se reduzir a funcao objetivo composta pelas soft constraints.

A arquitetura atual do codigo segue uma separacao razoavelmente clara:

- `parsing` representa a leitura da instancia.
- `expansion` transforma cursos em aulas individuais.
- `domain` constroi o espaco estatico de opcoes de alocacao.
- `constraints` concentra pre-processamento e checagens hard.
- `solution` representa a solucao e as operacoes incrementais de alocar e desalocar.
- `evaluation` concentra a funcao objetivo e o avaliador global.
- `solver` implementa os metodos construtivos e de melhoria.
- `visualization` gera PDFs e organiza impressao de resumos.
- `utils` cuida de instrumentacao experimental, serializacao e exportacao.

Em termos de arquitetura de execucao, o ponto de entrada e `timetable/cli.py`. Ele organiza o pipeline experimental completo, executa os algoritmos de melhoria e produz os artefatos finais. A configuracao nao fica mais hardcoded no `cli.py`: ela vem do arquivo versionado `config/experimento.toml` (com precedencia defaults do codigo < TOML < argumentos de CLI, ver secao 18.1).

## 2. Fluxo completo do codigo

O fluxo atual pode ser entendido como uma cadeia de transformacoes e refinamentos:

1. O `cli.py` resolve o caminho da instancia e configura a seed.
2. O parser carrega o arquivo e devolve um objeto `Problema`.
3. O modulo `expandir_aulas.py` transforma cada curso em varias instancias de `Aula`, como `Curso#1`, `Curso#2` e assim por diante.
4. O modulo `dominio.py` constroi, para cada aula, a lista estatica de opcoes `(slot, recurso)` que respeitam regras locais de dominio.
5. O cache hard e construido para acelerar verificacoes repetidas.
6. O construtivo guloso constroi a primeira solucao usando MRV dinamico para escolher a aula e LCV aproximado para escolher o candidato.
7. A solucao gulosa e avaliada, registrada e opcionalmente exportada em PDF.
8. A mesma solucao gulosa e copiada para alimentar os metodos de melhoria.
9. A Tabu Search pura e/ou hibrida e executada conforme o parametro `--tabu-modo`.
10. O ALNS tambem e executado a partir de outra copia da mesma solucao gulosa.
11. Os resultados sao comparados no XLSX, enquanto o PDF "final" usa a Tabu de referencia do pipeline.
12. O resumo da execucao e salvo em JSON.

Um ponto importante para comparacao experimental: o pipeline atual foi escrito para que **Tabu** e **ALNS** partam da **mesma solucao gulosa**, com a **mesma instancia** e a **mesma seed**. Isso reduz vies de comparacao e e particularmente util para estudos academicos.

## 3. Leitura da instancia e parser

O parser principal esta em `timetable/parsing/parser_ctt.py`. Ele faz mais do que apenas ler texto: tambem executa validacoes de consistencia.

O arquivo de entrada segue uma variacao em portugues do formato de course timetabling. As secoes mais relevantes sao:

- `CURSOS`: cursos, professores, numero de aulas, minimo de dias, quantidade de alunos e tipo de recurso.
- `SALAS` e `LABS`: recursos fisicos e capacidades.
- `TURNOS`: janelas de periodos que representam matutino, vespertino, noturno etc.
- `CURRICULA`: associa curriculos, turnos preferenciais, cursos obrigatorios e optativos.
- `AULAS_FIXAS`: fixa cursos em slots especificos.
- `INDISPONIBILIDADES`: slots proibidos para determinados cursos.
- `PESOS`: valores lidos da instancia, embora os pesos efetivamente usados pelo avaliador venham de `PESOS_SOFT_PADRAO`, centralizado em `timetable/experiments/pipeline.py`.

O parser remove comentarios, ignora linhas vazias, respeita o marcador `FIM.` e devolve uma dataclass `Problema`. Desde a refatoracao de 2026-07-15, as dataclasses do modelo de dominio (`Problema`, `Curso`, `Sala`, `Laboratorio`, `Turno`, `Curriculo`, `AulaFixa`, `Indisponibilidade`) vivem em `timetable/models/problema.py`, ao lado de `models/aula.py`. O arquivo `parser_ctt.py` contem **apenas** a funcao `load_ctt()` e faz re-export de compatibilidade dessas classes, entao imports antigos continuam funcionando. Novos parsers de formato devem produzir um `Problema` de `timetable.models.problema`.

## 4. Expansao das aulas

O solver nao trabalha no nivel de "curso agregado". Ele trabalha no nivel de **aula individual**. Essa expansao e feita em `timetable/expansion/expandir_aulas.py`.

Para cada curso com `n` aulas semanais, o modulo gera `n` objetos `Aula`, com identificadores como `ALG#1`, `ALG#2`, `ALG#3`. Cada objeto `Aula` carrega:

- identificador unico;
- codigo do curso;
- lista de professores possiveis;
- tipo de recurso exigido;
- numero de alunos;
- curriculos associados;
- curriculos obrigatorios e optativos;
- informacoes de turno permitidas;
- flag de aula fixa.

A regra de turno merece destaque. Na implementacao atual:

- se o curso e **obrigatorio** em algum curriculo, os turnos permitidos sao derivados desses curriculos obrigatorios;
- se ele aparece apenas como **optativo**, o turno nao vira uma restricao hard direta na expansao;
- quando nao ha obrigatoriedade em nenhum curriculo, a aula fica liberada para qualquer turno.

Essa decisao e relevante para a escrita academica porque mostra que o projeto trata o conceito de turno de forma assimetrica entre componentes obrigatorias e optativas.

## 5. Representacao do dominio

O dominio estatico e montado em `timetable/domain/dominio.py`. O objetivo dessa etapa e construir, para cada aula, todas as opcoes locais plausiveis antes de considerar conflitos com outras aulas.

As entidades centrais dessa camada sao:

- `Slot` em `domain/slots.py`, que representa `(dia, periodo)` e tambem oferece um identificador global linear;
- `Recurso` em `domain/recursos.py`, com tipo (`SALA` ou `LAB`), codigo e capacidade;
- `OpcaoAlocacao` em `domain/dominio.py`, que combina um `Slot` com um `Recurso`.

O dominio de uma aula considera:

- compatibilidade de tipo entre aula e recurso;
- capacidade minima do recurso;
- indisponibilidades do curso;
- aulas fixas no nivel de aula expandida;
- regra de turno hard no dominio.

O resultado e um dicionario `id_aula -> lista de OpcaoAlocacao`.

O modulo tambem possui `filtrar_dominio`, que nao reconstrui o dominio do zero. Em vez disso, ele elimina rapidamente opcoes trivialmente inviaveis com base nos indices de ocupacao da solucao atual. Essa filtragem e crucial para desempenho dos metodos de busca.

## 6. Estruturas centrais da solucao

A modelagem da solucao atual esta principalmente em `timetable/solution/solucao.py` e `timetable/solution/operacoes.py`.

A classe `Solucao` guarda:

- `alocacoes`, um dicionario `id_aula -> Alocacao`;
- `ocupado_recurso`;
- `ocupado_professor`;
- `ocupado_curriculo`;
- `ocupado_curso`.

A classe `Alocacao` combina:

- `slot`;
- `recurso`;
- `professor`.

O aspecto mais importante aqui nao e apenas o dicionario de alocacoes, mas os **indices incrementais**. Eles permitem verificar conflitos em tempo praticamente constante durante o construtivo, a busca local, a Tabu e o ALNS.

As operacoes fundamentais sao:

- `alocar`: grava a alocacao e atualiza todos os indices;
- `desalocar`: remove a alocacao e limpa os indices;
- `pode_alocar` em `solution/operacoes.py`: verifica apenas conflitos basicos de ocupacao;
- `violacoes_hard` em `constraints/hard_checks.py`: faz uma checagem hard mais completa.

Essa separacao ajuda a manter a busca eficiente: os algoritmos internos usam o que for mais barato quando possivel, e recorrem a verificacoes mais completas quando necessario.

## 7. Restricoes hard implementadas

As restricoes hard aparecem em duas camadas principais:

- `constraints/hard_preprocess.py`, que monta estruturas auxiliares invariantes;
- `constraints/hard_checks.py` e `evaluation/avaliador.py`, que verificam a viabilidade.

As restricoes hard observadas no codigo atual sao:

### 7.1 RFt1 - Conflito de curso

Duas aulas do mesmo curso nao podem ocorrer no mesmo slot. Isso e usado em checagens incrementais e tambem na avaliacao hard global.

### 7.2 RFt2 - Conflito de professor e de curriculo

O mesmo professor nao pode ministrar duas aulas no mesmo slot. Do mesmo modo, aulas de um mesmo curriculo nao podem colidir no mesmo slot.

### 7.3 RFt3 - Conflito de recurso

Uma sala ou laboratorio nao pode sediar duas aulas no mesmo slot.

### 7.4 RFt4 - Indisponibilidades

Certos cursos nao podem ser alocados em determinados pares `(dia, periodo)`.

### 7.5 RFt5 - Aulas fixas

Algumas aulas sao obrigadas a ocupar um slot predefinido. No codigo atual, a associacao de `AULAS_FIXAS` para `Curso#i` respeita a ordem de leitura no arquivo.

### 7.6 RFt6 - Compatibilidade entre aula e recurso

Aulas do tipo sala so podem usar sala, e aulas do tipo laboratorio so podem usar laboratorio.

### 7.7 RFt7 - Turno

O turno aparece como restricao hard em partes importantes do fluxo:

- a expansao define `turnos_curriculos`;
- o dominio filtra slots que nao pertencem ao turno permitido;
- o avaliador global marca violacao hard se a aula for alocada fora do turno.

Ha, porem, uma sutileza relevante: `constraints/hard_checks.py` registra em comentario que RFt7 estava planejada para virar soft e, nesse modulo incremental especifico, ela nao e rechecada explicitamente. Em outras palavras, o projeto trata o turno como hard no dominio e no avaliador final, mas nao de maneira totalmente simetrica em todas as verificacoes incrementais. Isso deve ser mencionado com honestidade em texto academico.

### 7.8 RFt8 - Capacidade

O recurso precisa comportar a quantidade de alunos da aula.

## 8. Funcao objetivo e soft constraints

A funcao objetivo e centralizada em `timetable/evaluation/avaliador.py` e `timetable/evaluation/f_objetivo.py`.

O processo e:

1. cada componente soft devolve um `SoftResult`;
2. `combinar_softs` aplica os pesos de `PESOS_SOFT_PADRAO` (`timetable/experiments/pipeline.py`);
3. o objetivo total e a soma ponderada dessas penalidades.

Os pesos atualmente configurados no pipeline principal sao:

- `estabilidade_sala = 2.0`
- `janelas_professor = 1.0`
- `estabilidade_horario = 3.0`
- `compactacao_curriculo = 1.0`
- `optativas_turno = 1.0`

A estrutura de retorno do avaliador inclui:

- `hard_ok`;
- lista de `violacoes_hard`;
- `objetivo`;
- `soft_custos` ponderados;
- `soft_penalidades` cruas;
- `soft_detalhes`, usados tanto para impressao resumida quanto para exportacao detalhada no XLSX.

## 9. Soft constraints implementadas

### 9.1 Estabilidade de sala

Implementada em `evaluation/estabilidade_sala.py`.

Significado: um mesmo curso deve, idealmente, usar o menor numero possivel de salas distintas.

Como e calculada:

- para cada curso, coleta-se o conjunto de salas usadas por suas aulas alocadas;
- a penalidade local e `max(0, quantidade_de_salas_distintas - 1)`;
- a penalidade total e a soma sobre todos os cursos.

Impacto na qualidade: reduz dispersao espacial de uma disciplina e favorece estabilidade logistica.

### 9.2 Estabilidade de horario

Implementada em `evaluation/estabilidade_horario.py`.

Significado: as aulas de um mesmo curso tendem a ficar melhores quando concentradas no mesmo periodo do dia.

Como e calculada:

- para cada curso, coleta-se a lista de periodos das aulas alocadas;
- determina-se o periodo modal;
- a penalidade e `numero_de_aulas - frequencia_modal`.

Impacto na qualidade: favorece padroes mais estaveis para os estudantes, como manter uma disciplina sempre no mesmo horario.

### 9.3 Janelas de professor

Implementada em `timetable/evaluation/janelas_professor_v3.py`, a única variante
ativa (`_VARIANTES_JANELAS = {"v3": ...}` em `timetable/evaluation/avaliador.py`).
As variantes v1 e v2 estão arquivadas em `legacy/evaluation_janelas/`.

Significado, com cuidado: **a v3 não mede janela, mede isolamento.** Por professor
e dia, um dia com uma única aula é isento e um dia com duas ou mais penaliza cada
aula sem aula vizinha em `p-1` nem em `p+1`. É contagem de aulas isoladas, não
duração de intervalo, então um ou dois horários ociosos entre dois blocos custam
**zero**. Verificado em 09/09/2026 e fixado em teste (`CASOS_SOFT`,
`[(0,0),(0,1),(0,4),(0,5)] -> 0`), logo é especificação, não defeito. A variante
que mede o intervalo é a v1, `gaps = span_dia - qtd_aulas_dia`, em
`legacy/evaluation_janelas/janelas_professor.py`. Renomear a componente para
isolamento do professor é recomendação em aberto.

Como e calculada:

- para cada professor e para cada dia, ordenam-se os periodos de aula;
- calcula-se `gaps = (max_periodo - min_periodo + 1) - quantidade_de_aulas`;
- a penalidade total e a soma dos gaps.

Impacto na qualidade: reduz ociosidade e fragmentacao da jornada docente.

### 9.4 Compactacao de curriculo

Implementada em `evaluation/compactacao_curriculo.py`.

Significado: penaliza aulas isoladas de um curriculo em determinado dia.

Como e calculada:

- para cada curriculo e dia, observa-se o conjunto de periodos ocupados;
- um periodo e considerado isolado quando nao existe aula nem no periodo anterior nem no posterior;
- a penalidade corresponde ao numero de aulas isoladas.

Impacto na qualidade: produz dias mais compactos para os estudantes do curriculo.

### 9.5 Optativas no turno

Implementada em `evaluation/optativas_turno.py`.

Significado: um curso optativo de um curriculo deve preferencialmente ficar no turno desse curriculo.

Como e calculada:

- percorre-se cada aula alocada;
- para cada curriculo associado, verifica-se se o curso e optativo naquele curriculo;
- se for optativo, compara-se o periodo da aula com os turnos preferidos do curriculo;
- fora do turno preferido, soma-se uma penalidade por aula-curriculo.

Impacto na qualidade: reduz o choque de disciplinas optativas com a organizacao temporal esperada de cada curriculo.

## 10. Construtivo guloso

O construtivo principal esta em `timetable/solver/construtivo.py`. Ele e a base comum para todas as comparacoes posteriores, porque tanto a Tabu quanto o ALNS recebem copias da solucao produzida aqui.

A estrategia e claramente descrita no proprio modulo:

- recalcular os candidatos viaveis das aulas ainda nao alocadas;
- escolher a proxima aula por **MRV dinamico**;
- escolher o candidato por um **LCV aproximado**;
- efetivar a insercao;
- repetir ate esgotar as aulas ou identificar falhas.

A heuristica MRV dinamico significa que a aula escolhida e aquela com menor numero de opcoes validas restantes no estado atual. Em caso de empate, o codigo prioriza:

- mais curriculos associados;
- maior numero de alunos;
- ordem original da lista.

A heuristica de valor e chamada internamente de LCV aproximado porque estima quantos candidatos de outras aulas seriam eliminados por conflito de slot, recurso, professor, curso ou curriculo. O candidato com menor impacto estimado e escolhido.

Os logs `GULOSO-MRV` e `GULOSO-ALOC` ajudam a entender esse fluxo:

- `GULOSO-MRV` indica a aula selecionada;
- `GULOSO-ALOC` indica a alocacao confirmada.

O construtivo tambem registra falhas em `FalhaAlocacao`, o que e importante para analise experimental e para explicar casos em que a solucao inicial nao e completa.

## 11. Busca local

O projeto possui uma busca local, hoje **arquivada** em `legacy/solvers/busca_local.py`. Ela esta implementada e instrumentada, mas **nao faz parte do pipeline principal do `cli.py`** e nao esta mais no pacote `timetable`.

Isso significa que ela deve ser descrita como componente existente no codigo, mas nao como metodo padrao das execucoes experimentais atuais.

A busca local trabalha como hill climbing:

- usa `swap` e `relocate`;
- avalia movimentos amostrados em uma vizinhanca por iteracao;
- aceita apenas movimentos que reduzem estritamente a funcao objetivo.

A variante de relocate da busca local tenta guiar a aula para o **periodo modal do curso**, o que a diferencia do relocate da Tabu, que e mais neutro e amostrado.

## 12. Movimentos implementados

### 12.1 Swap

O swap principal esta em `timetable/solver/moves.py` por meio de `tentar_swap_completo`.

Conceito: duas aulas alocadas trocam completamente seus pares `(slot, recurso)`, preservando cada professor original. O movimento e validado sob restricoes hard e faz rollback automatico se a troca se mostrar inviavel.

Onde e usado:

- busca local;
- Tabu pura;
- Tabu hibrida.

Variantes registradas nas metricas:

- `tradicional_busca_local`;
- `tradicional_tabu_tabu_puro`;
- `tradicional_tabu_tabu_hibrido`.

### 12.2 Relocate

O relocate dedicado esta em `timetable/solver/relocate.py` e tambem aparece com wrappers especificos em busca local e Tabu.

Conceito: uma aula ja alocada e movida para outra opcao viavel do seu dominio, preservando professor.

Onde e usado:

- busca local;
- Tabu pura;
- Tabu hibrida.

Variantes importantes:

- `guiado_periodo_modal` na busca local;
- `tradicional_tabu_tabu_puro` e `tradicional_tabu_tabu_hibrido` na Tabu.

### 12.3 Insercao construtiva

Embora nao seja chamada de "movimento local" no sentido classico, o projeto registra a insercao do construtivo como operador `insercao / mrv_lcv`.

### 12.4 Ruin-and-Recreate

Implementado em `legacy/solvers/ruin_recriate.py` (arquivado; nao esta mais no pacote `timetable`).

Conceito: remove-se um subconjunto de aulas alocadas e tenta-se reconstruir a solucao priorizando aulas nao alocadas e ordem MRV.

Onde e usado:

- apenas na Tabu hibrida;
- nao aparece na Tabu pura.

### 12.5 Operadores do ALNS

Os operadores do ALNS nao sao movimentos unitarios classicos, mas sim operadores de destroy e repair:

- `random_destroy`;
- `worst_destroy`;
- `unassigned_focused_destroy`;
- `greedy_repair`;
- `best_insertion_repair`.

## 13. Busca Tabu pura

A implementacao da busca tabu esta em `legacy/solvers/tabu_search.py` (arquivada; nao esta mais no pacote `timetable`). Ela pode rodar em dois modos. No modo puro, `usar_ruin_recriate=False`.

Estrutura da vizinhanca:

- candidatos de `relocate`;
- candidatos de `swap`.

Estrategia por iteracao:

- amostrar candidatos;
- avaliar os candidatos viaveis;
- escolher o melhor candidato admissivel;
- permitir movimento tabu por **aspiracao** quando ele melhora a melhor solucao global;
- aplicar o melhor candidato mesmo que ele nao melhore a solucao corrente, para escapar de plateaus.

A tabu list armazena a ideia de "nao voltar esta aula para a posicao anterior" por um numero fixo de iteracoes (`tenure`).

A Tabu pura, portanto, e um baseline baseado em vizinhanca local classica. Ela:

- preserva a logica de lista tabu;
- preserva a funcao objetivo;
- preserva a aspiracao;
- nao usa destruicao global;
- nao usa reconstrucao da solucao.

No terminal, o prefixo de log associado a esse modo e `[TABU_PURO]`.

## 14. Busca Tabu hibrida

A Tabu hibrida usa o mesmo motor de busca local tabuada, mas com `usar_ruin_recriate=True`.

O mecanismo adicional entra quando ha um numero configuravel de iteracoes sem melhoria da melhor solucao global. Nessa situacao:

- aplica-se `ruin_and_recriate`;
- a solucao corrente e parcialmente destruida;
- tenta-se reinserir aulas, priorizando nao alocadas;
- a lista tabu e limpa apos a etapa de ruin-recreate.

Na pratica, a Tabu hibrida combina dois comportamentos:

- exploracao local intensa via swap e relocate;
- diversificacao mais forte via destruicao e reconstrucao.

No terminal, o prefixo de log associado a esse modo e `[TABU+RR]`.

Do ponto de vista experimental, essa separacao entre Tabu pura e Tabu hibrida e muito importante, porque permite isolar o ganho advindo da diversificacao global.

## 15. ALNS

O ALNS atual esta em `timetable/solver/alns.py`. Ele foi implementado com foco em ser **funcional, comparavel e simples**, e nao como uma versao super sofisticada.

A estrutura geral segue o padrao destroy + repair:

1. escolher um operador de destroy por roleta ponderada;
2. escolher um operador de repair por roleta ponderada;
3. gerar uma solucao candidata;
4. avaliar a candidata;
5. decidir aceitacao;
6. atualizar pesos dos operadores;
7. manter a melhor solucao global separada.

Destroy operators:

- `random_destroy`: remove aleatoriamente algumas aulas alocadas;
- `worst_destroy`: tenta remover aulas com maior impacto negativo aproximado na FO;
- `unassigned_focused_destroy`: quando ha aulas nao alocadas, tenta remover bloqueadores provaveis para abrir espaco.

Repair operators:

- `greedy_repair`: reinsere aulas por ordem gulosa deterministica;
- `best_insertion_repair`: testa candidatos e escolhe a insercao de menor impacto imediato na FO.

Criterio de aceitacao:

- aceita sempre quando melhora a pontuacao da solucao corrente;
- aceita pioras ocasionalmente por um mecanismo simples de simulated annealing;
- a pontuacao de aceitacao combina a FO com uma penalidade forte para aulas nao alocadas.

Adaptacao dos pesos:

- nova melhor solucao global recebe recompensa maior;
- melhoria da solucao corrente recebe recompensa intermediaria;
- movimento aceito sem melhoria recebe recompensa menor;
- rejeicao recebe recompensa baixa, mas ainda assim atualiza o peso.

Essa estrategia deixa o ALNS comparavel com a Tabu porque:

- parte da mesma solucao gulosa;
- usa a mesma seed base;
- usa o mesmo avaliador;
- exporta metricas no mesmo sistema experimental.

## 16. Metricas experimentais e instrumentacao

O projeto possui uma camada experimental relativamente bem organizada em `timetable/utils`.

Os componentes principais sao:

- `ExperimentLogger`: acumula tudo em memoria durante a execucao;
- `experiment_exporter.py`: grava o XLSX;
- `run_logger.py`: salva o resumo JSON;
- `operator_metrics.py`: centraliza metricas por operador e movimentos detalhados;
- `solution_serializer.py`: converte solucoes para linhas tabulares;
- `soft_details_export.py`: transforma `soft_detalhes` em linhas para o XLSX.

O XLSX atual tende a conter as seguintes abas:

- `resumo_execucao`;
- `etapas`;
- `solucao_gulosa`;
- `solucao_final`;
- `solucao_tabu`;
- `solucao_tabu_puro`;
- `solucao_tabu_hibrido`;
- `solucao_alns`;
- `falhas_guloso`;
- `comparacao_metodos`;
- `alns_operadores`;
- `soft_constraints_detalhe`;
- `operadores_resumo`;
- `movimentos_detalhe`;
- `metadata`.

A aba `comparacao_metodos` e a mais importante para comparacao direta entre metodos. Nela ficam registrados, por metodo:

- objetivo inicial comum;
- objetivo final;
- delta do objetivo;
- tempo total;
- iteracoes;
- melhorias;
- alocadas finais;
- nao alocadas finais;
- observacoes.

A aba `soft_constraints_detalhe` centraliza os detalhes que antes poderiam poluir o terminal. Ela registra, para `antes` e `depois`, os detalhes por componente soft em formato tabular.

## 17. O que vai para terminal, JSON, XLSX e PDF

### 17.1 Terminal

O terminal hoje foi enxugado para privilegiar resumos executivos:

- leitura da instancia e seed;
- progresso das etapas;
- resumo das soft constraints;
- objetivo antes e depois;
- delta, alocadas e nao alocadas;
- logs iterativos dos metodos quando o debug esta ativo.

Os detalhes completos das soft constraints ficaram preferencialmente no XLSX.

### 17.2 JSON

O JSON salvo em `outputs/logs/runs` guarda:

- identificacao da run;
- seed;
- instancia;
- tempos por etapa;
- metodos planejados e executados;
- comparacao entre metodos;
- avaliacoes;
- solucoes serializadas.

### 17.3 XLSX

O XLSX e o artefato principal para analise experimental. Ele concentra:

- resumo macro da execucao;
- dados por etapa;
- solucoes;
- falhas do construtivo;
- comparacao entre metodos;
- operadores e movimentos;
- detalhes das soft constraints.

### 17.4 PDF de horarios

A camada `visualization/export_pipeline.py` produz PDFs por sala, curriculo e professor.

Um detalhe metodologico importante: o PDF "final" do pipeline principal usa a **Tabu de referencia**, que hoje significa:

- Tabu hibrida, se ela foi executada;
- caso contrario, Tabu pura.

Logo, o PDF final nao representa automaticamente o melhor entre Tabu e ALNS. Para comparacao cientifica, essa distincao precisa ser mencionada.

## 18. Estrutura de arquivos e papel de cada modulo

A arvore principal do projeto pode ser resumida assim:

```text
Problema-de-Tabela-Horario/
  config/
    experimento.toml
  data/
    instances/
      ALG_20232.txt
      ALG_20241.txt
      toy_UFES.ctt
  outputs/
    experimentos/
    horarios_pdf/
    solucoes/
    logs/
      runs/
    documentacao/
  tests/
    conftest.py
    test_parser.py
    test_regressao_fo.py
    test_solver_interface.py
  legacy/
    analise_sensibilidade/
    evaluation_janelas/
  timetable/
    cli.py
    parsing/
      parser_ctt.py
    expansion/
      expandir_aulas.py
    domain/
      slots.py
      recursos.py
      dominio.py
    constraints/
      hard_preprocess.py
      hard_checks.py
    models/
      aula.py
      problema.py
    solution/
      solucao.py
      operacoes.py
    evaluation/
      avaliador.py
      components.py
      f_objetivo.py
      estabilidade_sala.py
      estabilidade_horario.py
      janelas_professor.py
      compactacao_curriculo.py
      optativas_turno.py
    solver/
      base.py
      construtivo.py
      busca_local.py
      moves.py
      relocate.py
      tabu_search.py
      ruin_recriate.py
      alns.py
    experiments/
      runner.py
      pipeline.py
      config_io.py
    visualization/
      export_pipeline.py
      prints_soft.py
    utils/
      experiment_logger.py
      experiment_exporter.py
      operator_metrics.py
      run_logger.py
      solution_serializer.py
      soft_details_export.py
```

Resumo por pacote:

- `models`: modelo de dominio central, `problema.py` (Problema, Curso, Sala, Laboratorio, Turno, Curriculo, AulaFixa, Indisponibilidade) e `aula.py` (Aula).
- `parsing`: leitura e validacao da instancia (`load_ctt()`; re-exporta os modelos por compatibilidade).
- `expansion`: transformacao de cursos em aulas atomicas.
- `domain`: espaco de busca estatico e filtragem incremental.
- `constraints`: pre-processamento e verificacao hard.
- `solution`: estado da solucao e operacoes incrementais.
- `evaluation`: avaliacao soft e hard.
- `solver`: heuristicas construtivas e metaheuristicas, com interface comum em `base.py`.
- `experiments`: runner, montagem canonica do contexto (`pipeline.py`) e leitura da configuracao TOML (`config_io.py`).
- `visualization`: PDFs e apresentacao resumida em terminal.
- `utils`: instrumentacao, exportacao e serializacao (nao importa internals de `solver`; dados como `DESCRICOES_DESTROY` sao injetados pelo runner).

### 18.1 Configuracao externa em TOML (`config/experimento.toml` + `config_io.py`)

Desde 2026-07-15, os parametros de execucao nao ficam mais hardcoded no topo do `cli.py`. O arquivo versionado `config/experimento.toml` define instancias, construtivos ativos, variante/modo do ALNS, variantes de janela e geracao de artefatos. A ordem de precedencia e: defaults do codigo < TOML < argumentos de CLI. As tabelas `[parametros.alns]`, `[parametros.alns_sbpo]` e `[parametros.tabu]` fazem override parcial dos dicts de `timetable/solver/config.py`. O loader e `timetable/experiments/config_io.py` (usa `tomllib`; em Python < 3.11, `tomli>=2.0`); chave desconhecida gera erro com a lista das chaves validas. Novos argumentos de CLI: `--config`, `--instancia` (repetivel), `--construtivos`, `--alns-variante {proposto,sbpo,ambos,nenhum}`, `--alns-modo {todos,focado,unico}`.

### 18.2 Montagem canonica do contexto (`experiments/pipeline.py`)

O modulo `timetable/experiments/pipeline.py` define `ContextoPipeline` e a funcao `montar_contexto()`, que e a montagem canonica do problema: parse → `expandir_aulas` → dominios → cache hard → `Avaliador`, com `PESOS_SOFT_PADRAO` centralizado. Runner e scripts (`baseline_pre_unificacao.py`, `gerar_pdf_alns.py`, `gerar_xlsx_alns_metrics.py`) usam essa mesma funcao, eliminando montagens duplicadas e divergentes.

### 18.3 Interface comum de solver (`solver/base.py` e o registro SOLVERS)

`timetable/solver/base.py` define a dataclass `ResultadoSolver` e o registro `SOLVERS` com tres entradas: `"alns_proposto"`, `"alns_sbpo"` e `"tabu"`. Cada entrada e um adaptador com assinatura uniforme `(sol, ctx, *, params, rng, **extras)`. O runner itera sobre o registro em vez de fazer branch por string. Um novo metodo de melhoria entra no pipeline registrando um adaptador em `SOLVERS`.

### 18.4 Suite de testes (`tests/`)

A suite pytest (extra `[dev]`) cobre: parse de todas as instancias, consistencia do modelo, expansao/dominios, o registro `SOLVERS` e regressao de FO na `toy_UFES` (construtivo guloso seed 7 → FO 26.0 exata; ALNS seed 42 → best 5.0 em 143 iteracoes). A regressao do ALNS e bit-a-bit somente sob `PYTHONHASHSEED=0`: sem isso o teste e pulado e valem os testes de propriedade. Comandos: `pytest`, `PYTHONHASHSEED=0 pytest` (PowerShell: `$env:PYTHONHASHSEED="0"; pytest`).

## 19. Observacoes arquiteturais importantes

Ha alguns pontos do codigo que merecem registro explicito para estudo e para escrita academica:

- O pipeline principal atual **nao usa** `busca_local.py`, embora o modulo esteja implementado.
- O pacote `timetable/models` foi consolidado em 2026-07-15: alem de `Aula` (`aula.py`), todas as dataclasses do problema vivem em `models/problema.py`. O `parser_ctt.py` so faz re-export de compatibilidade dessas classes (resolvendo a pendencia registrada aqui em versoes anteriores deste documento).
- O arquivo `timetable/models/instance.py` (vestigio de uma porta anterior, codigo morto) foi removido na mesma refatoracao.
- O projeto registra tanto `solucao_final` quanto `solucao_tabu`. Quando a Tabu hibrida existe, ela vira a referencia final do pipeline.
- A checagem de turno RFt7 nao esta tratada de modo totalmente uniforme em todos os modulos incrementais.
- As Buscas Tabu (pura e hibrida) continuam registradas em `SOLVERS`, mas estao desligadas por padrao no `config/experimento.toml` (`executar_tabu_puro = false`, `executar_tabu_hibrido = false`); a execucao padrao roda construtivos + ALNS.

Esses pontos nao invalidam o projeto. Ao contrario, sao observacoes valiosas para uma escrita academica honesta, que explique nao apenas os sucessos do modelo, mas tambem o seu estado real de implementacao.

## 20. Como descrever o projeto em texto academico

Uma maneira fiel de apresentar o projeto em artigo ou dissertacao seria:

- descrever o problema como um course timetabling adaptado ao contexto academico local;
- explicar que o solver opera no nivel de aulas expandidas;
- deixar claro que o construtivo guloso fornece uma solucao inicial comum;
- apresentar Tabu pura, Tabu hibrida e ALNS como metodos de melhoria comparaveis;
- informar que a avaliacao usa restricoes hard mais funcao objetivo ponderada por soft constraints;
- destacar que a instrumentacao experimental foi desenhada para registrar etapas, operadores, solucoes e detalhes das soft constraints.

Em um capitulo metodologico, vale a pena separar:

- modelagem dos dados;
- construcao da solucao inicial;
- metodos de melhoria;
- avaliacao;
- protocolo experimental.

Este projeto ja fornece material suficiente para essa divisao.

## 21. Sugestoes praticas de estudo do codigo

Para estudar o codigo com profundidade, a sequencia recomendada e:

1. ler `cli.py` e `config/experimento.toml` para entender o pipeline completo e a configuracao;
2. ler `models/problema.py`, `parser_ctt.py` e `expandir_aulas.py` para entender a instancia;
3. ler `experiments/pipeline.py` (`montar_contexto`) para ver a montagem canonica do contexto;
4. ler `dominio.py`, `solucao.py` e `operacoes.py` para entender a representacao do estado;
5. ler `avaliador.py` e os componentes soft;
6. ler `construtivo.py`;
7. comparar `tabu_search.py` com `alns.py`, passando por `solver/base.py` (registro `SOLVERS`);
8. por fim, estudar `experiment_logger.py`, o XLSX exportado e a suite em `tests/`.

Esse caminho tende a reduzir a sensacao de complexidade, porque segue a mesma ordem em que os dados fluem no sistema.

## 22. Comandos uteis

Exemplos reais de execucao:

```powershell
python -m timetable.cli
python -m timetable.cli data\instances\ALG_20232.txt
python -m timetable.cli --config config\experimento.toml
python -m timetable.cli --instancia data\instances\toy_UFES.ctt --alns-modo unico
python -m timetable.cli --construtivos fo_gulosa,fo_elite --alns-variante proposto
$env:PYTHONHASHSEED="0"; pytest
```

A execucao das Buscas Tabu e controlada pelas chaves `executar_tabu_puro` / `executar_tabu_hibrido` do `config/experimento.toml` (nao ha mais flag `--tabu-modo`).

Artefatos gerados normalmente:

- `outputs/horarios_pdf/01_guloso`
- `outputs/horarios_pdf/02_final`
- `outputs/experimentos`
- `outputs/logs/runs`

## 23. Fechamento

O estado atual do projeto ja e suficientemente rico para estudo aprofundado e para uma narrativa academica consistente. Ele possui:

- uma modelagem clara do problema;
- um construtivo inicial explicavel;
- multiplos metodos de melhoria comparaveis;
- avaliacao detalhada;
- instrumentacao experimental orientada a reproducibilidade.

Ao mesmo tempo, ele ainda preserva caracteristicas tipicas de um projeto de pesquisa em evolucao, como assimetrias de implementacao e arquivos parcialmente legados. Isso e normal em contexto de mestrado. O mais importante e que agora essas decisoes estao explicitadas e podem ser incorporadas conscientemente a escrita da dissertacao ou de um artigo.
