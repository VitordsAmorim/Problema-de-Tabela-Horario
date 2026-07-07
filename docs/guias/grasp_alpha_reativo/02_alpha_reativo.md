# GRASP com α Reativo

Referência clássica: Prais & Ribeiro (2000), *"Reactive GRASP: An
Application to a Matrix Decomposition Problem in TDMA Traffic Assignment"*.
O projeto usa uma formulação equivalente descrita em Souza (2024,
Algoritmo 7 da dissertação citada no código), que é a versão apresentada
abaixo.

## O problema que motiva o α reativo

Como visto em [01_o_que_e_grasp.md](01_o_que_e_grasp.md), o GRASP clássico
exige fixar um valor de α antes de rodar. Só que:

- α bom para uma instância pode ser ruim para outra;
- calibrar α manualmente (testar vários valores, comparar resultados)
  consome tempo e precisa ser refeito a cada nova instância;
- mesmo dentro de **uma** execução, pode ser que valores diferentes de α
  sejam melhores em fases diferentes da busca.

## A ideia central: aprender durante a própria execução

Em vez de um α fixo, mantém-se um **conjunto de candidatos**
`A = {α₁, α₂, ..., αₙ}` (no GRASP clássico, um conjunto de valores de α,
por exemplo `{0.1, 0.2, ..., 0.9}`). Cada candidato `i` tem uma
**probabilidade de ser escolhido**, `Pᵢ`, que começa uniforme:

```text
Pᵢ = 1 / n         para todo i   (início)
```

A cada iteração, sorteia-se um candidato conforme as probabilidades
atuais e roda-se uma iteração do GRASP com ele. O algoritmo vai
**registrando o desempenho** de cada candidato (a FO das soluções obtidas
quando ele foi usado). Periodicamente, essas probabilidades são
**recalculadas** com base nesse desempenho observado — candidatos que
produziram, em média, soluções melhores passam a ter probabilidade maior
de serem escolhidos de novo. Isso é o que torna o GRASP "reativo": ele
reage ao seu próprio histórico de desempenho.

## Fórmula de recálculo das probabilidades

Seguindo a formulação usada no projeto (Souza, 2024 — Eqs. 3.19 e 3.20):

Para cada candidato `i`, calcula-se a **média de desempenho no
segmento** (o bloco de `B` iterações desde o último recálculo):

```text
Mᵢ = média da FO das soluções produzidas nas iterações em que o
     candidato i foi usado, dentro do segmento
```

A partir de `Mᵢ`, calcula-se um peso não normalizado `qᵢ` (Eq. 3.20):

```text
qᵢ = (1 / Mᵢ) ^ δ
```

E então normaliza-se para obter a nova probabilidade (Eq. 3.19):

```text
Pᵢ = qᵢ / Σⱼ qⱼ
```

Como o problema é de **minimização** (queremos FO menor), um candidato
com `Mᵢ` menor gera `qᵢ` maior — e portanto `Pᵢ` maior. Ou seja:
**quanto melhor a média de FO produzida por um candidato, maior a chance
dele ser escolhido no próximo segmento.**

O expoente **δ > 0** controla a agressividade dessa preferência:

- δ pequeno (perto de 0) → probabilidades quase uniformes, mesmo com
  diferenças de desempenho (mais exploração/diversificação).
- δ grande → concentra fortemente a probabilidade nos candidatos com
  melhor desempenho médio (mais intensificação, mas risco de convergir
  cedo demais para um subconjunto pequeno de candidatos).

## Dois detalhes práticos importantes

**1. Candidatos nunca usados no segmento.** Se um candidato não foi
escolhido nenhuma vez dentro do segmento (não há `Mᵢ` observado), ele
recebe, para fins do cálculo, a **média global dos candidatos usados**
naquele segmento — um valor neutro. Isso evita que ele fique com
probabilidade zero para sempre (o que o eliminaria definitivamente da
busca, perdendo diversificação).

**2. Warm-up inicial.** Antes de a distribuição reativa começar a valer,
o algoritmo força cada candidato a ser escolhido **pelo menos uma vez**
(sorteio sem reposição entre os ainda não testados). Isso garante que
todo candidato tenha ao menos uma observação real antes de a preferência
começar a se concentrar — sem warm-up, o primeiro candidato sorteado por
sorte poderia dominar a distribuição sem nunca dar chance aos outros.

## Resumo do ciclo reativo

```text
1. Pᵢ = 1/n para todo i                              (início, uniforme)
2. repita a cada iteração:
     a. escolhe candidato i conforme Pᵢ (ou warm-up, se ainda houver
        candidato nunca testado)
     b. roda uma iteração usando o candidato i
     c. registra a FO obtida associada ao candidato i
     d. a cada B iterações:
          recalcula Mᵢ, qᵢ = (1/Mᵢ)^δ, Pᵢ = qᵢ / Σⱼ qⱼ  (para todo i)
          zera o histórico do segmento
```

Este é exatamente o ciclo implementado na classe `SelecaoGraspReativa` do
projeto — só que, como descrito em
[03_como_usamos_no_projeto.md](03_como_usamos_no_projeto.md), o conjunto
de candidatos `A` não são valores de α, e sim **operadores do ALNS**.
