# Origem e motivação

O projeto usa um mecanismo de **seleção reativa dos operadores** no ALNS: em vez de
pesos fixos, mantém-se para cada operador uma **probabilidade de escolha que se ajusta
ao desempenho observado** durante a própria execução. A ideia é reaproveitada do
**GRASP com α reativo** (Prais & Ribeiro, 2000; Souza, 2024) — usado aqui apenas como
inspiração, não como método em si.

## De onde vem a ideia

No **GRASP** (Feo & Resende, 1989/1995), a construção gulosa randomizada monta uma
Lista Restrita de Candidatos (RCL) cujo tamanho é controlado por um parâmetro
**α ∈ [0, 1]** (α = 0 → guloso puro; α = 1 → aleatório puro). A qualidade depende muito
de α, e o valor "certo" varia de instância para instância.

A variante **GRASP com α reativo** resolve isso **aprendendo durante a execução**: em
vez de fixar α, mantém-se um conjunto de valores candidatos {α₁, …, αₙ}, cada um com uma
probabilidade que é **recalculada periodicamente** conforme o desempenho médio que
produziu. Valores que geraram melhores soluções passam a ser sorteados com mais
frequência.

## O salto para a seleção de operadores

Este projeto reaproveita **apenas o mecanismo reativo** (candidatos com probabilidades
que se ajustam pelo desempenho) e o aplica a um conjunto diferente de candidatos: **não
a valores de α, mas aos operadores de destruição e de reparo do ALNS**. A mecânica de
recálculo é a mesma; muda o que são os "candidatos" (ver
[02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md)).

## Motivação

- Pesos fixos por operador exigem calibração manual e não se adaptam à instância nem à
  fase da busca.
- Operadores diferentes rendem mais em momentos diferentes; deixar a probabilidade
  reagir ao desempenho recente concentra esforço nos operadores mais úteis **sem
  eliminar** os demais (ver *warm-up* e o tratamento de operadores não usados em
  [02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md)).

> Nota: o construtivo `fo_elite` do projeto segue a lógica da **construção** do GRASP
> (elite = RCL, com `percentual_elite` no papel de α), mas hoje é **fixo, não reativo**
> — ver [03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md).
