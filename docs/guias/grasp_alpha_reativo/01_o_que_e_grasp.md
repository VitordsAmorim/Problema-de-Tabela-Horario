# O que é o GRASP

**GRASP** = *Greedy Randomized Adaptive Search Procedure* (Feo & Resende,
1989/1995). É uma metaheurística **multi-start**: repete-se muitas vezes o
mesmo processo de duas fases, guardando a melhor solução encontrada entre
todas as repetições.

## As duas fases (repetidas a cada "start")

### Fase 1 — Construção gulosa randomizada

Constrói-se uma solução do zero, elemento por elemento (no nosso problema,
isso seria "aula por aula"). A cada passo:

1. Calcula-se o custo/benefício de cada candidato ainda possível (uma
   função gulosa, a mesma ideia de um construtivo guloso comum).
2. Em vez de escolher **sempre o melhor** candidato (guloso puro) ou
   **um candidato qualquer** (aleatório puro), monta-se uma **Lista
   Restrita de Candidatos (RCL)** — os candidatos "bons o suficiente":

   ```text
   RCL = { candidatos c :  custo(c) ≤ custo_min + α · (custo_max − custo_min) }
   ```

   (fórmula para minimização; `custo_min`/`custo_max` são o melhor e o pior
   custo entre os candidatos da vez).
3. Sorteia-se **um** candidato dentro da RCL (não necessariamente o
   melhor) e ele é inserido na solução.
4. Repete até a solução estar completa.

O parâmetro **α ∈ [0, 1]** controla o tamanho da RCL:

- **α = 0** → RCL só tem o(s) melhor(es) candidato(s) → construção
  **100% gulosa** (determinística, sem diversidade).
- **α = 1** → RCL tem todos os candidatos → construção **100%
  aleatória** (bastante diversa, mas ignora a qualidade).
- **valores intermediários** → equilíbrio entre "escolher bem" (exploração
  local/intensificação) e "escolher diferente a cada repetição"
  (diversificação/exploração global).

### Fase 2 — Busca local

A solução construída na Fase 1 raramente é ótima. Aplica-se uma busca
local (por exemplo, tentar trocar/realocar elementos) até não haver mais
melhora — um **ótimo local**.

### Repetição (multi-start)

Fase 1 + Fase 2 são repetidas muitas vezes, cada vez com uma nova
randomização na construção. Como a RCL introduz aleatoriedade controlada,
cada repetição tende a começar de um ponto diferente do espaço de busca —
e por isso encontra ótimos locais diferentes. No fim, guarda-se a melhor
solução entre todas as repetições.

## Por que isso funciona

Um construtivo 100% guloso sempre produz a mesma solução (e a busca local
sempre parte do mesmo ponto, ficando presa ao mesmo ótimo local). Um
construtivo 100% aleatório diversifica bastante, mas desperdiça tempo
construindo soluções ruins que a busca local vai ter dificuldade de
recuperar. O GRASP tenta o meio-termo: **guloso o suficiente para começar
bem, aleatório o suficiente para não repetir sempre o mesmo caminho**.

## O problema prático do α

A qualidade do GRASP depende muito do valor de α escolhido, e o valor
"certo" varia de instância para instância — não existe um α universal
bom para tudo. Fixar um α manualmente exige tentativa e erro (calibração),
e o que funciona bem numa instância pode funcionar mal em outra.

Essa dificuldade motivou a variante **GRASP com α reativo**, descrita em
[02_alpha_reativo.md](02_alpha_reativo.md): em vez de fixar α, o próprio
algoritmo aprende, durante a execução, quais valores tendem a funcionar
melhor **naquela instância específica**.

## Nota de contexto do projeto

O projeto tem um construtivo, `fo_elite` (ver
[03_como_usamos_no_projeto.md](03_como_usamos_no_projeto.md)), que segue
exatamente essa lógica de Fase 1 do GRASP (RCL = "elite" dos melhores
candidatos pela função objetivo, sorteio dentro dela). O que ele **não**
tem, hoje, é a parte reativa — o parâmetro equivalente ao α (`percentual_elite`)
é fixo, não recalculado durante a execução.
