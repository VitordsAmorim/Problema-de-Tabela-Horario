# Os 11 operadores de reparo — pseudocódigo, fluxogramas e exemplos

Complemento do [README.md](README.md). Para cada operador: pseudocódigo fiel
ao código (`timetable/solver/alns.py` e `timetable/solver/reparos/soft.py`),
fluxograma quando o fluxo difere do esqueleto comum, e dois exemplos numéricos.

**Cenário-base dos exemplos** (no espírito da `toy_UFES`): professores **P1**
e **P2**; cursos **Prog** e **Calc** (aulas Prog#1, Calc#2, …); salas **S1** e
**S2**; dias **seg–sex**; períodos **1–6** por dia (nos exemplos, 1–2 = manhã,
3–4 = tarde, 5–6 = noite; "seg P1" = segunda, 1º período). Pesos soft da toy:
`compactacao_curriculo` = 1, `estabilidade_sala` = 2, `optativas_turno` = 1,
`estabilidade_horario` = 1, `janelas_professor` = 3, `sobrecarga_professor` = 4.
Com esses pesos, **p̂max = 5 × (2 + 1 + 1) = 20** (função `estimar_p_max`) e a
amplitude do ruído dos operadores *noise* é **μ·p̂max = 0,04 × 20 = ±0,8**.
Parâmetros vigentes: k = 5 (regret), μ = 0,04, ν = 6.

Em todos os operadores, aula sem vaga viável fica **pendente** (penalidade
1000 por aula no score de aceitação — ver README).

---

## 1. Gulosos

### 1.1 `greedy_repair`

O único reparo que **não calcula custo nenhum**: pega a primeira vaga viável.
Rápido, impreciso — serve de "linha de base" barata na roleta.

```text
Entrada: solução parcial S, pendentes P, domínios dom
1.  L ← ordenar(P): menos posições no domínio primeiro;
       empates por mais currículos, mais alunos, id
2.  para cada aula a ∈ L:
3.      C ← vagas viáveis de a em S           ▷ (período, sala, professor) sem violar hard,
                                              ▷ na ordem fixa de candidatos_ordenados
4.      se C = ∅: continue                    ▷ a fica pendente
5.      (t, r, p) ← C[0]                      ▷ PRIMEIRA vaga da lista, sem medir FO
6.      alocar a em (t, r, p)
7.  devolver S
```

**Exemplo 1 (simples).** Prog#1 tem 3 vagas viáveis, nesta ordem:
(seg P1, S1, P1), (ter P1, S2, P1), (qua P3, S1, P1). O greedy aloca na
**primeira** — seg P1, S1 — mesmo que ter P1 encostasse em outra aula de P1 e
custasse menos. Nenhuma FO é avaliada.

**Exemplo 2 (por que "mais difícil primeiro").** Pendentes: Prog#3 (domínio
com só 2 posições: seg P1 em S1 ou S2) e Calc#1 (8 posições, incluindo seg P1
em S1 e S2). A ordenação do passo 1 põe Prog#3 antes (2 < 8): ela ocupa
seg P1/S1 e Calc#1 vai para qualquer uma das suas outras opções. Se a ordem
fosse invertida e Calc#1 pegasse seg P1/S1 e outra aula ocupasse seg P1/S2,
Prog#3 ficaria **pendente** (+1000 no score) — a ordem protege as aulas
restritas.

### 1.2 `best_insertion_repair`

Mesma ordem de aulas, mas escolhe a vaga por **simulação completa**: aloca,
mede a FO, desaloca, e fica com a de menor FO (= menor custo de inserção †).

```text
Entrada: S, P, dom, avaliador
1.  L ← ordenar(P)                            ▷ mesma ordem do greedy
2.  para cada aula a ∈ L:
3.      C ← vagas viáveis de a em S
4.      se C = ∅: continue                    ▷ pendente
5.      para cada (t, r, p) ∈ C:
6.          alocar a em (t, r, p);  f ← FO(S);  desalocar a
7.          se f < f_melhor, ou f ≅ f_melhor e
             (horário, dia, sala, professor) < chave_melhor:   ▷ desempate fixo
8.              f_melhor ← f;  melhor ← (t, r, p)
9.      alocar a em melhor
10. devolver S
```

**Exemplo 1 (simples).** Prog#1 pode ir em 3 vagas. Simulando: seg P1 sobe a
FO em +3 (cria aula isolada de P1, peso 3), ter P1 em +0 (encosta em aula de
P1), qua P3 em +2 (sala extra para o curso, peso 2). Escolhe **ter P1**.

**Exemplo 2 (desempate determinístico).** Duas vagas empatam com custo 0:
(qua P2, S1, P1) e (seg P3, S2, P1). A chave de desempate compara **horário
antes do dia**: (horário 2, dia qua, S1, P1) < (horário 3, dia seg, S2, P1)
porque 2 < 3 → vence **qua P2**, ainda que seg venha antes na semana. Sem
essa regra, o vencedor dependeria da ordem de varredura — com ela, a mesma
entrada sempre produz a mesma saída (reprodutibilidade).

### 1.3 `greedy_noise_repair`

O `best_insertion` com **ruído no custo**: a cada custo medido soma-se um
sorteio uniforme em [−μ·p̂max, +μ·p̂max]. O ruído entra **depois** da medição
e **antes** da comparação:

```text
Entrada: S, P, dom, avaliador, rng, μ = 0,04, p̂max
1.  L ← ordenar(P)
2.  para cada aula a ∈ L:
3.      C ← vagas viáveis;  se C = ∅: continue
4.      base ← FO(S);  amplitude ← μ · p̂max
5.      para cada (t, r, p) ∈ C:
6.          custo ← FO(S com a em (t,r,p)) − base        ▷ custo de inserção (†)
7.          custo ← custo + Uniforme(−amplitude, +amplitude)   ▷ ← o ruído entra AQUI
8.          guardar (t, r, p) se custo é o menor até agora
9.      alocar a na vaga de menor custo ruidoso
10. devolver S
```

```mermaid
flowchart TD
    A["Para cada vaga viável"] --> B["Medir custo real:<br/>aloca → FO → desaloca"]
    B --> C["Somar ruído<br/>Uniforme(−0,04·p̂max, +0,04·p̂max)"]
    C --> D{"Menor custo<br/>ruidoso até agora?"}
    D -- "sim" --> E["Guardar como melhor vaga"]
    D -- "não" --> A
    E --> A
    A -- "acabaram as vagas" --> F["Alocar na melhor vaga ruidosa"]
```

**Exemplo 1 (simples).** Na toy, amplitude = ±0,8. Vagas com custos reais
10,0 e 10,3: após o ruído, a de 10,3 pode ficar com 9,6 e "vencer" — o ALNS
explora um caminho que o guloso puro nunca visitaria. Uma vaga de custo 25
continua **nunca** sendo escolhida (25 − 0,8 ≫ 10 + 0,8): o ruído só decide
quase-empates.

**Exemplo 2 (destravando empates estruturais).** Calc#2 tem 5 vagas viáveis,
todas com custo real 0 (nenhuma soft é afetada). O `best_insertion` escolheria
**sempre a mesma** (regra fixa de desempate); com ruído, o argmin é sorteado
quase uniformemente entre as 5 — a cada iteração do ALNS a candidata gerada é
outra, que é exatamente o tipo de diversificação que o Simulated Annealing
precisa para não repetir soluções.

---

## 2. Arrependimento (regret)

### 2.1 `regret_repair`

Abandona a ordem fixa: trabalha por **rodadas**. Em cada rodada calcula, para
todas as pendentes, o *arrependimento* (quanto a aula perde se não for
inserida agora) e insere **a de maior regret** na sua melhor vaga; os custos
são **recalculados** na rodada seguinte, pois cada inserção muda a solução.

```text
Entrada: S, P, dom, avaliador, k = 5, p̂max
1.  enquanto P ≠ ∅:
2.      base ← FO(S)
3.      para cada aula a ∈ P:
4.          C ← vagas viáveis de a;  se C = ∅: a não concorre nesta rodada
5.          custos ← [custo de inserção (†) de cada vaga], em ordem crescente
6.          regret(a) ← Σ_{i=2..k} Δ_i,  onde
                Δ_i = custos[i] − custos[1]   se a vaga i existe
                Δ_i = p̂max                    se a aula tem menos de i vagas
7.      se nenhuma aula concorreu: parar        ▷ as restantes ficam pendentes
8.      a* ← aula de MAIOR regret
9.      alocar a* na sua melhor vaga (custos[1]);  remover a* de P
10. devolver S                                   ▷ volta ao passo 1: custos mudaram
```

```mermaid
flowchart TD
    A["Pendentes P"] --> B{"P vazio?"}
    B -- "sim" --> Z["Solução candidata"]
    B -- "não" --> C["RODADA: para CADA aula de P,<br/>recalcular custos de todas as vagas<br/>e o regret (vagas faltantes somam p̂max)"]
    C --> D{"Alguma aula<br/>tem vaga?"}
    D -- "não" --> Z2["Restantes ficam pendentes"] --> Z
    D -- "sim" --> E["Inserir a aula de MAIOR regret<br/>na sua melhor vaga"]
    E --> B
```

**Exemplo 1 (simples).** Duas aulas, ambas com 5+ vagas (nada é preenchido
com p̂max). Aula A: custos 0, 6, 7, 8, 9 → regret = 6+7+8+9 = **30**. Aula B:
custos 1, 2, 2, 3, 3 → regret = 1+1+2+2 = **6**. A entra primeiro (custo 0);
na rodada seguinte, os custos de B são recalculados e ela entra na melhor vaga
que sobrou. Intuição: para B "tanto faz" a vaga (custos parecidos); para A,
perder a vaga de custo 0 custaria caro.

**Exemplo 2 (a aula com MENOS vagas ganha por causa do p̂max).** Na toy,
p̂max = 20, k = 5. Aula A tem só **2 vagas**, custos 1 e 9 → regret =
(9−1) + 20 + 20 + 20 = **68** (3 vagas faltantes). Aula B tem 5 vagas, custos
0, 4, 5, 6, 9 → regret = 4+5+6+9 = **24**. A vence — mesmo com custos "piores",
ter poucas opções é tratado como urgência: se A esperar e alguém ocupar sua
vaga de custo 1, pode sobrar só a de 9 (ou nenhuma). É o preenchimento com
p̂max que codifica essa urgência.

### 2.2 `regret_noise_repair`

O mesmo algoritmo do `regret_repair` com uma única mudança: no passo 5, cada
custo recebe **antes da ordenação** o ruído Uniforme(−μ·p̂max, +μ·p̂max) — o
mesmo do `greedy_noise`. O ruído afeta **dois** níveis: (a) qual vaga é "a
melhor" de cada aula; (b) o valor do regret e, portanto, **a ordem em que as
aulas entram**.

```text
(igual ao regret_repair, trocando o passo 5 por:)
5'. custos ← [custo (†) + Uniforme(−0,04·p̂max, +0,04·p̂max) de cada vaga],
    em ordem crescente
```

**Exemplo 1 (ordem de inserção muda).** Aulas com regrets reais 12,1 e 12,4:
com ruído ±0,8 em cada custo, ora uma entra primeiro, ora a outra — e quem
entra primeiro pode ocupar a vaga que a outra queria, gerando soluções finais
diferentes a cada chamada.

**Exemplo 2 (a "melhor vaga" da própria aula muda).** Aula com custos reais
3,0 e 3,1: com ruído, a vaga de 3,1 às vezes aparece como a mais barata
(3,1 − 0,7 = 2,4 < 3,0 + 0,2). Nesse sorteio a aula é inserida na **outra**
vaga e o seu regret também muda (a diferença 2º−1º é recalculada com os
valores ruidosos) — diversificação dupla com um único mecanismo.

---

## 3. Dois estágios (2-stage)

### 3.1 `2stage_best_repair`

Adaptação do Algoritmo 4 de Kiefer et al. (2017, §3.3.1). **Estágio 1**:
sorteia uma regra de prioridade e insere na vaga de menor custo. **Estágio
2** (ativado em 2026-07-15): ao final, para cada aula alocada, testa as salas
alternativas livres no **mesmo dia/horário** e efetiva a melhor troca quando
ela reduz a FO. Aqui período+sala são atribuídos juntos no estágio 1 (as hard
de capacidade/sala exigem isso); o estágio 2 é o análogo, nesta formulação,
da reatribuição de salas do artigo.

```text
Entrada: S, P, dom, avaliador, rng
── Estágio 1 ──────────────────────────────────────────────────────────
1.  regra ← sorteio uniforme em {SD, LD, aleatória}
2.  prioridade(a) ← conforme a regra:
       SD (saturation degree): −(nº de períodos com alguma sala do domínio livre)
                               ▷ menos opções livres = maior prioridade
       LD (largest degree):    nº de currículos + nº de professores da aula
       aleatória:              constante (mantém a ordem de chegada;
                               nas variantes noise, o ruído embaralha)
3.  L ← P ordenada por prioridade DECRESCENTE
4.  para cada aula a ∈ L:
5.      C ← vagas viáveis;  se C = ∅: continue      ▷ pendente
6.      alocar a na vaga de menor custo de inserção (†)   ▷ como o best_insertion
── Estágio 2 (refinamento de sala) ───────────────────────────────────
7.  para cada aula a alocada em S, com alocação (t, r, p):
8.      A ← posições do domínio com o MESMO (dia, horário) de t e sala ≠ r
9.      se A = ∅: continue
10.     f_atual ← FO(S);  desalocar a       ▷ checagem hard com a aula FORA
                                            ▷ (evita autoconflito — o bug antigo)
11.     para cada alternativa r' ∈ A que passa nas hard:
12.         alocar a em (t, r', p);  f' ← FO(S);  desalocar a
13.         guardar r' se f' é o menor e f' < f_atual
14.     se houve melhora: alocar a em (t, r'_melhor, p)   ▷ TROCA EFETIVADA
        senão: realocar a em (t, r, p)                    ▷ restaura a original
15. devolver S
```

```mermaid
flowchart TD
    A["Pendentes"] --> B["Sortear regra de prioridade:<br/>SD, LD ou aleatória (chances iguais)"]
    B --> C["ESTÁGIO 1<br/>ordenar por prioridade decrescente;<br/>inserir cada aula na vaga<br/>de menor custo (†)"]
    C --> D["ESTÁGIO 2<br/>para cada aula alocada:<br/>desalocar e testar salas alternativas<br/>livres no mesmo dia/horário"]
    D --> E{"Alguma sala<br/>reduz a FO?"}
    E -- "sim" --> F["Efetivar a melhor troca de sala"]
    E -- "não" --> G["Restaurar a alocação original"]
    F --> H["Solução candidata"]
    G --> H
```

**Exemplo 1 (simples — efeito do SD).** Pendentes: Prog#2, cujo domínio só
tem **1 período** ainda com sala livre (SD = −1), e Calc#3, com 12 períodos
livres (SD = −12). Ordenação decrescente: −1 > −12 → Prog#2 (a "sufocada")
entra primeiro e garante seu único período; Calc#3, flexível, escolhe depois
entre as 12 opções a de menor custo.

**Exemplo 2 (interessante — estágio 2 melhorando `estabilidade_sala`).**
No estágio 1 (ordem SD), Prog#3 entrou cedo, quando nenhuma outra aula de
Prog estava alocada — ter P2 em S1 e em S2 custavam o mesmo, e ela ficou em
**S2**. Depois entraram Prog#1 (seg P1, S1) e Prog#2 (ter P1, S1): agora o
curso Prog usa **duas** salas (S1 e S2), pagando 2 na soft
`estabilidade_sala` (peso toy 2). No estágio 2, ao examinar Prog#3: S1 está
livre em ter P2, a checagem hard (com Prog#3 desalocada) passa, e a FO com
Prog#3 em S1 cai 2 pontos → a troca **S2 → S1 é efetivada**, mesmo
dia/horário, mesmo professor. Antes da correção de 2026-07-15 essa troca era
calculada e descartada.

### 3.2 `2stage_best_noise_repair`

O mesmo algoritmo do `2stage_best_repair` com ruído em **dois pontos** do
estágio 1 (o estágio 2 é idêntico, sem ruído):

```text
(diferenças em relação ao 2stage_best_repair:)
2'. prioridade(a) ← prioridade(a) + inteiro aleatório em [−ν, +ν],  ν = 6
6'. custo de cada vaga ← custo (†) + Uniforme(−0,04·p̂max, +0,04·p̂max)
```

**Exemplo 1 (ruído na prioridade).** Regra SD, aulas com SD −3 e −5 (a de −3
é a mais sufocada e deveria entrar primeiro). Com o ruído inteiro em [−6, +6]:
prioridades podem virar −3 + (−4) = −7 e −5 + 3 = −2 → a ordem **inverte** e a
aula flexível entra primeiro. Em outra chamada, não. A regra de prioridade
vira uma tendência, não uma lei.

**Exemplo 2 (ruído no custo).** Com a ordem já definida, Prog#1 tem vagas de
custo real 4,0 (ter P1) e 4,5 (qua P3). Ruído ±0,8: às vezes qua P3 "vence"
(4,5 − 0,6 = 3,9 < 4,0 + 0,3). Se a escolha ruidosa deixar Prog#1 numa sala
diferente da do resto do curso, o **estágio 2** (determinístico) ainda pode
corrigir a sala no mesmo dia/horário — ruído para explorar, refinamento para
não pagar caro à toa.

---

## 4. Soft-específicos

Os 4 operadores (`sobrecarga_professor_repair`, `compactacao_curriculo_repair`,
`janelas_professor_repair`, `optativas_turno_repair`) compartilham o mesmo
núcleo, `_repair_por_soft` (`timetable/solver/reparos/soft.py`): reinserem
cada pendente na vaga viável que **minimiza o custo de UMA soft-alvo**, com
**desempate pela FO total**. São o espelho, no reparo, dos destrutivos
dedicados (ex.: `sobrecarga_professor_destroy` remove as aulas que causam a
soft; o repair correspondente as devolve em posições que não a recriam).

```text
Entrada: S, P, dom, avaliador, soft_alvo
1.  L ← ordenar(P)                       ▷ mesma ordem dos gulosos (difíceis primeiro)
2.  para cada aula a ∈ L:
3.      C ← vagas viáveis;  se C = ∅: continue       ▷ pendente
4.      para cada (t, r, p) ∈ C:
5.          alocar a em (t, r, p)
6.          (FO_total, custos_por_soft) ← avaliar_soft(S)
7.          desalocar a
8.          chave ← (custos_por_soft[soft_alvo], FO_total)   ▷ ordem lexicográfica
9.      alocar a na vaga de MENOR chave
            ▷ 1º critério: menor custo da soft-alvo (já ponderado pelo peso)
            ▷ 2º critério (empate): menor FO total — não piora o resto à toa
10. devolver S
```

### 4.1 `sobrecarga_professor_repair` (soft-alvo: `sobrecarga_professor`, peso toy 4)

A soft conta excesso de aulas do professor no dia e sequências noite → manhã
seguinte. **Exemplo:** P1 já tem 4 aulas na segunda (o máximo diário). Vaga A
= seg P5: a 5ª aula do dia gera 1 violação → custo da soft = 4. Vaga B =
qua P1 (dia vazio de P1): custo 0 → escolhe B. Se **duas** vagas zeram a
sobrecarga (qua P1 e qua P3), decide a FO total: qua P3 encosta na aula que o
currículo tem em qua P2 (não cria aula isolada) → FO menor → vence qua P3.
É o desempate que impede o operador de consertar uma soft criando outra.

### 4.2 `compactacao_curriculo_repair` (soft-alvo: `compactacao_curriculo`, peso toy 1)

A soft penaliza aula isolada (sem vizinha adjacente) no dia do currículo.
**Exemplo:** o currículo CC1 tem aulas em ter P1 e ter P2. Reinserindo
Calc#2: vaga ter P3 → encosta no bloco, custo da soft 0; vaga ter P5 → aula
isolada, custo 1. Escolhe **ter P3** (e o dia do currículo vira um bloco
P1–P2–P3, sem buracos).

### 4.3 `janelas_professor_repair` (soft-alvo: `janelas_professor`, v3, peso toy 3)

A v3 penaliza aula isolada do professor no dia, **isentando** o dia com uma
única aula. **Exemplo:** P2 dá aulas em qui P1 e qui P3 — ambas isoladas
(buraco em P2), custo atual da soft = 2 × 3 = 6. Reinserindo a pendente de
P2: vaga qui P2 → as três aulas ficam adjacentes, custo da soft cai para 0;
vaga sex P1 → o dia de 1 aula é isento (não soma nada), mas as duas de quinta
continuam isoladas: custo permanece 6. Escolhe **qui P2** (fecha o buraco).

### 4.4 `optativas_turno_repair` (soft-alvo: `optativas_turno`, peso toy 1)

A soft penaliza disciplina apenas-optativa alocada fora do turno do seu
currículo. **Exemplo:** optativa de um currículo **noturno** está pendente.
Vaga qua P5 (noite): custo da soft 0; vaga qua P2 (manhã): custo 1. Entra em
**qua P5** — desde que hard-viável (sala livre, professor disponível); se só
houver vaga viável fora do turno, o operador ainda insere (melhor pagar 1 na
soft do que 1000 por aula pendente) na vaga de menor FO total.

---

*Nota histórica:* até 2026-07-15 existiam também `2stage_mean_repair` e
`2stage_mean_noise_repair`, removidos por não terem contraparte teórica na FO
do COMP-UFES (capacidade de sala aqui é hard; no CB-CTT do artigo é a soft em
que best/mean diferem). Ver [README](README.md#nota--decisão-de-2026-07-15) e
o CHANGELOG.
