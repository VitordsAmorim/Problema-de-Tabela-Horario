# Operadores de reparo do ALNS — guia introdutório

Este guia explica, para quem está aprendendo, os **11 operadores de reparo
(repair)** do ALNS "proposto". A referência tabular está em
[`docs/guias/catalogo_alns.xlsx`](../catalogo_alns.xlsx) (aba **Reparos**);
os detalhes operador a operador (pseudocódigo, fluxogramas e exemplos
numéricos) estão em [`operadores.md`](operadores.md). Código-fonte:
[`timetable/solver/alns.py`](../../../timetable/solver/alns.py) e
[`timetable/solver/reparos/soft.py`](../../../timetable/solver/reparos/soft.py).

## O que é um reparo no ALNS?

A cada iteração o ALNS sorteia um par de operadores: o **destroy** remove um
subconjunto de aulas da solução corrente (criando "buracos" propositais) e o
**repair** tenta reinserir essas aulas pendentes — sempre respeitando todas as
restrições fortes (hard) — de modo a montar uma **solução candidata**, que em
seguida passa pelo critério de aceitação (Simulated Annealing). O destroy
diversifica (desfaz decisões ruins ou apenas abre espaço); o reparo é quem
decide **onde** cada aula volta, e é essa decisão que diferencia os 11
operadores: todos compartilham o mesmo esqueleto (ordenar pendentes → listar
vagas viáveis → escolher uma → alocar), mudando apenas o **critério de
escolha** da vaga e, no caso do regret, a **ordem** de inserção.

## Conceitos fundamentais

- **Vaga (candidato) viável** — uma combinação (período = dia + horário,
  sala, professor elegível) tirada do domínio da aula que, no estado atual da
  solução, não viola nenhuma restrição hard (sala livre, professor livre,
  currículo livre, capacidade, regras de domínio…). É o que
  `_listar_candidatos_viaveis` devolve: para cada candidato do domínio, roda
  `violacoes_hard` e mantém só os que passam sem erro.

- **Custo de inserção — a convenção (†) do catálogo** — quanto a FO (soma
  ponderada das penalidades soft) **sobe** ao alocar a aula naquela vaga.
  É medido por simulação (`_custo_insercao_alns`): aloca, avalia a FO,
  desaloca; custo = FO_nova − FO_base. A "melhor vaga" é a de menor custo.
  No catálogo xlsx, toda vez que uma célula diz "custo de inserção (†)", o
  símbolo (†) é um marcador de nota de rodapé: ele remete à definição de
  vaga viável e de custo dada no rodapé da aba Reparos.

- **p̂max (penalidade máxima estimada)** — como o parâmetro
  `repair_p_max_noise` é `None` na configuração vigente, o valor é estimado
  por `estimar_p_max` a partir dos pesos soft da instância:
  `p̂max = max(1, 5 × (peso_estabilidade_sala + peso_estabilidade_horario +
  peso_compactacao_curriculo))`. Na toy_UFES (pesos 2, 1 e 1) isso dá
  **p̂max = 20**. Ele é usado em dois lugares: (a) a amplitude do ruído dos
  operadores *noise* é `μ·p̂max` (com μ = 0,04 → ±0,8 na toy); (b) no
  regret, cada vaga **faltante** (aula com menos de k = 5 vagas) soma p̂max ao
  arrependimento, inflando de propósito a prioridade de quem tem poucas opções.

- **Ordem de reparo ("mais difícil primeiro")** — `_ordenar_aulas_para_reparo`
  ordena as pendentes por: (1) **menos posições no domínio** primeiro (aula
  mais restrita entra antes, enquanto ainda há espaço); empates por (2) mais
  currículos, (3) mais alunos, (4) id da aula (desempate determinístico).
  Exceções: o **regret** substitui essa ordem por rodadas de "quem mais perde
  se esperar", e o **2-stage** sorteia a regra de prioridade (SD/LD/aleatória).

- **Aula sem vaga viável** — fica **pendente** (não-alocada): o reparo não
  força nem trava. No score de aceitação, cada aula pendente soma a
  penalidade `penalidade_nao_alocada = 1000` à FO, o que torna a candidata
  incompleta muito pior que qualquer solução completa — o Simulated Annealing
  quase sempre a rejeita, e a busca volta para a última solução completa.

## Fluxograma geral (esqueleto comum)

```mermaid
flowchart TD
    A["Aulas pendentes após o destroy<br/>(removidas + já não alocadas)"] --> B["Ordenar as pendentes<br/>(mais difícil primeiro: menos posições viáveis,<br/>mais currículos, mais alunos)"]
    B --> C{"Ainda há aula<br/>pendente?"}
    C -- "não" --> H["Solução candidata<br/>(segue para o critério de aceitação / SA)"]
    C -- "sim" --> D["Listar as vagas viáveis da aula<br/>(período + sala + professor<br/>sem violar nenhuma hard)"]
    D --> E{"Existe vaga<br/>viável?"}
    E -- "não" --> F["Aula fica pendente<br/>(+1000 no score de aceitação)"]
    F --> C
    E -- "sim" --> G["Escolher a vaga pelo<br/>CRITÉRIO DO OPERADOR"]
    G --> I["Alocar a aula na vaga escolhida"]
    I --> C

    G -.- G1["Gulosos: 1ª vaga (greedy) ou<br/>menor custo de inserção, ± ruído"]
    G -.- G2["Regret: troca a ordem fixa por rodadas —<br/>insere quem tem maior arrependimento"]
    G -.- G3["2-stage: prioridade sorteada (SD/LD/aleatória)<br/>+ menor custo; ao final, estágio 2<br/>tenta trocar salas no mesmo dia/horário"]
    G -.- G4["Soft-específicos: menor custo de UMA<br/>soft-alvo; desempate pela FO total"]
```

As caixas tracejadas mostram **onde cada família se diferencia**: todas
percorrem o mesmo esqueleto; muda o critério de escolha da vaga (e, no regret
e no 2-stage, também a ordem das aulas).

## As 3 famílias (índice)

| Família | Operadores | Critério de escolha | Detalhes |
|---|---|---|---|
| **Gulosos / arrependimento** | `greedy_repair`, `best_insertion_repair`, `greedy_noise_repair`, `regret_repair`, `regret_noise_repair` | 1ª vaga viável (greedy) ou menor custo de inserção (†), com ruído opcional; o regret prioriza, a cada rodada, a aula que mais perde se esperar | [Gulosos](operadores.md#1-gulosos) · [Arrependimento](operadores.md#2-arrependimento-regret) |
| **Dois estágios (2-stage)** | `2stage_best_repair`, `2stage_best_noise_repair` | Estágio 1: ordem por prioridade sorteada (SD/LD/aleatória) + menor custo; Estágio 2: troca de sala no mesmo dia/horário quando reduz a FO | [Dois estágios](operadores.md#3-dois-estágios-2-stage) |
| **Soft-específicos** | `sobrecarga_professor_repair`, `compactacao_curriculo_repair`, `janelas_professor_repair`, `optativas_turno_repair` | Menor custo de UMA soft-alvo; desempate pela FO total | [Soft-específicos](operadores.md#4-soft-específicos) |

## Nota — decisão de 2026-07-15

Os operadores `2stage_mean_repair` e `2stage_mean_noise_repair` foram
**removidos** (a roleta passou de 13 para 11 reparos): no artigo de Kiefer et
al. (2017), best/mean diferem apenas na estimativa da penalidade de capacidade
de sala, que lá é *soft* — no COMP-UFES capacidade é **hard**, então o mean
não tem contraparte teórica na FO. Na mesma data, o **estágio 2** dos
operadores 2-stage (troca de sala pós-inserção) foi **ativado** — estava
inerte por bug. Motivação completa e impacto no oráculo de regressão: última
seção do [CHANGELOG.md](../../../CHANGELOG.md).
