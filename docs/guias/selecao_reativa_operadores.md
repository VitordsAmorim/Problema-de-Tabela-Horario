# Seleção Reativa dos Operadores do ALNS

> Documento consolidado em 2026-07-15 a partir de arquivos separados (historico completo no git). O pseudocodigo LaTeX/PDF e as anotacoes de reunioes continuam na pasta `selecao_reativa_operadores/`.

## Visão geral

Material didático sobre o mecanismo de **seleção reativa dos operadores** usado no
ALNS deste projeto: a cada iteração, decidir qual operador de destruição e qual de
reparo aplicar por meio de **distribuições de probabilidade que se ajustam ao
desempenho observado**. O mecanismo é **inspirado no GRASP com α reativo**
(Prais & Ribeiro, 2000; Souza, 2024) — do qual se reaproveita apenas a ideia de manter
candidatos com probabilidades adaptativas.

### Arquivos desta pasta

| Arquivo | Conteúdo |
|---|---|
| [01_origem_e_motivacao.md](01_origem_e_motivacao.md) | De onde vem a ideia (mecanismo reativo do GRASP com α reativo) e por que usar probabilidades adaptativas em vez de pesos fixos |
| [02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md) | A mecânica: como as probabilidades Pᵢ são recalculadas (Mᵢ, qᵢ = (1/Mᵢ)^δ, normalização), o papel de δ e de B, warm-up |
| [03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md) | Onde isso aparece no código — seleção de operadores do ALNS vs. o construtivo `fo_elite` |
| [pseudocodigo_selecao_reativa.tex](../../Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex) / `.pdf` | Pseudocódigo: (1) laço do ALNS limpo, (2) laço comentado/realçado, (3) rotina `SelecaoReativa` (escolha + recálculo das probabilidades) |
| [anotacoes_reunioes/](../../Artigo_Dissertacao/pseudocodigos/anotacoes_reunioes/) | Anotações de reunião preservadas (PDF comentado, nomeado por data) |

### Leitura sugerida (em ordem)

1. [01_origem_e_motivacao.md](01_origem_e_motivacao.md) — a origem e a motivação.
2. [02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md) — a mecânica de recálculo das probabilidades.
3. [03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md) — como o projeto usa isso hoje (e qual parte ainda não é reativa).
4. Compile [pseudocodigo_selecao_reativa.tex](../../Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex) (`pdflatex` duas vezes) para o pseudocódigo.

### Referência direta no código

> **Nota (rename pendente).** Os identificadores abaixo ainda usam "selecao_reativa"; a
> renomeação para refletir *seleção reativa* está prevista para uma etapa posterior
> (Parte 2) e não altera o comportamento.

- `timetable/solver/selecao/selecao_reativa.py` — implementação (classe `SelecaoReativa`).
- `timetable/solver/alns.py` — laço principal do ALNS, onde a seleção é usada.
- `timetable/solver/config.py` — flag `SELECAO_OPERADOR` e parâmetros `selecao_reativa_b` / `selecao_reativa_delta`.
- `docs/alns.md` — documentação de referência do ALNS como um todo (este material é um recorte só da seleção reativa).

## Origem e motivação

O projeto usa um mecanismo de **seleção reativa dos operadores** no ALNS: em vez de
pesos fixos, mantém-se para cada operador uma **probabilidade de escolha que se ajusta
ao desempenho observado** durante a própria execução. A ideia é reaproveitada do
**GRASP com α reativo** (Prais & Ribeiro, 2000; Souza, 2024) — usado aqui apenas como
inspiração, não como método em si.

### De onde vem a ideia

No **GRASP** (Feo & Resende, 1989/1995), a construção gulosa randomizada monta uma
Lista Restrita de Candidatos (RCL) cujo tamanho é controlado por um parâmetro
**α ∈ [0, 1]** (α = 0 → guloso puro; α = 1 → aleatório puro). A qualidade depende muito
de α, e o valor "certo" varia de instância para instância.

A variante **GRASP com α reativo** resolve isso **aprendendo durante a execução**: em
vez de fixar α, mantém-se um conjunto de valores candidatos {α₁, …, αₙ}, cada um com uma
probabilidade que é **recalculada periodicamente** conforme o desempenho médio que
produziu. Valores que geraram melhores soluções passam a ser sorteados com mais
frequência.

### O salto para a seleção de operadores

Este projeto reaproveita **apenas o mecanismo reativo** (candidatos com probabilidades
que se ajustam pelo desempenho) e o aplica a um conjunto diferente de candidatos: **não
a valores de α, mas aos operadores de destruição e de reparo do ALNS**. A mecânica de
recálculo é a mesma; muda o que são os "candidatos" (ver
[02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md)).

### Motivação

- Pesos fixos por operador exigem calibração manual e não se adaptam à instância nem à
  fase da busca.
- Operadores diferentes rendem mais em momentos diferentes; deixar a probabilidade
  reagir ao desempenho recente concentra esforço nos operadores mais úteis **sem
  eliminar** os demais (ver *warm-up* e o tratamento de operadores não usados em
  [02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md)).

> Nota: o construtivo `fo_elite` do projeto segue a lógica da **construção** do GRASP
> (elite = RCL, com `percentual_elite` no papel de α), mas hoje é **fixo, não reativo**
> — ver [03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md).

## Mecânica da seleção reativa

Mantém-se, para um conjunto de candidatos `A`, uma distribuição de probabilidades `Pᵢ`
recalculada periodicamente conforme o desempenho observado. No projeto, `A` são os
**operadores** do ALNS — uma distribuição para os de destruição e outra, independente,
para os de reparo.

### Distribuição inicial

```text
Pᵢ = 1 / |A|      para todo i    (início: uniforme)
```

### Registro do desempenho

A cada iteração, sorteia-se um candidato conforme as probabilidades atuais, aplica-se e
**registra-se a FO da solução produzida** (`f(s')`) associada ao candidato usado.
Durante um segmento de `B` iterações apenas se **acumula** esse histórico (soma das FOs
e número de usos por candidato) — as probabilidades ainda não mudam.

### Recálculo das probabilidades (a cada B iterações)

Para cada candidato `i` usado no segmento, calcula-se a **FO média**:

```text
Mᵢ = média de f(s') nas iterações em que i foi usado    (dentro do segmento)
```

Daí um peso não normalizado `qᵢ` e a nova probabilidade `Pᵢ` (Eqs. 3.20 e 3.19 de
Souza, 2024):

```text
qᵢ = (1 / Mᵢ) ^ δ
Pᵢ = qᵢ / Σⱼ qⱼ
```

Como o problema é de **minimização**, `Mᵢ` menor → `qᵢ` maior → `Pᵢ` maior: operadores
com melhor FO média passam a ser escolhidos com mais frequência.

#### O expoente δ e o período B

- **δ > 0** controla a *agressividade* da preferência: δ grande concentra a
  probabilidade nos melhores; δ → 0 aproxima da uniforme. Padrão: **2.0**.
- **B** controla a *frequência* do recálculo (tamanho do segmento): B pequeno adapta
  rápido, mas com médias ruidosas; B grande dá médias estáveis e reage devagar.
  Padrão: **100**.

### Dois detalhes importantes

**1. Candidatos não usados no segmento.** Recebem, no recálculo, a **média global** dos
usados (valor neutro) como `Mᵢ` — assim não são zerados nem premiados e continuam
selecionáveis (preserva diversificação).

**2. Warm-up.** Enquanto houver candidato nunca escolhido, a seleção força um deles
(sorteio sem reposição), garantindo ao menos uma observação de cada antes de a
preferência começar a concentrar.

### Resumo do ciclo

```text
1. Pᵢ = 1/|A| para todo i
2. a cada iteração:
   a. escolhe i por Pᵢ (ou warm-up, se ainda há candidato nunca usado)
   b. aplica e registra f(s') associada a i
   c. a cada B iterações: recalcula Mᵢ, qᵢ = (1/Mᵢ)^δ, Pᵢ = qᵢ/Σⱼqⱼ; zera o histórico
```

Este é o ciclo detalhado em pseudocódigo em
[pseudocodigo_selecao_reativa.tex](../../Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex) (rotina
`SelecaoReativa`) e mapeado ao código em
[03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md).

## A seleção reativa no projeto

O método de melhoria é o **ALNS**. A cada iteração ele decide **qual** operador de
destruição e **qual** de reparo aplicar — é aí que entra a **seleção reativa dos
operadores**.

A ideia reativa aparece em **dois pontos independentes** do código; vale separá-los.
O foco deste material é o segundo.

### 1. Construção: o construtivo `fo_elite`

`construir_solucao_fo_elite` (`timetable/solver/construtivo.py`) segue a **construção**
do GRASP: ordena os candidatos viáveis pela FO, monta a "elite" (= RCL, com
`percentual_elite` no papel de α) e sorteia dentro dela. **Hoje esse parâmetro é fixo**
(padrão 0.5, ajustável via `--elite`) — não há recálculo por histórico, ou seja, **não
é reativo**. Torná-lo reativo é um passo futuro.

### 2. Seleção reativa dos operadores do ALNS (foco)

A mecânica reativa (probabilidades que se ajustam pelo desempenho médio) é aplicada aos
**operadores de destruição e de reparo**. Mantêm-se **duas distribuições independentes**,
instanciadas dentro de `alns_search` (`timetable/solver/alns.py`):

- uma para os **16 destrutivos**;
- outra para os **11 reparos**.

Cada iteração: escolhe destrutivo e reparo pelas distribuições (warm-up no início),
aplica destruição + reparo, avalia `f(s')` e credita essa FO a **ambos**; a cada `B`
iterações as probabilidades são recalculadas (ver
[02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md)).

#### Ativação e parâmetros

Em `timetable/solver/config.py`:

- `SELECAO_OPERADOR = "selecao_reativa"` — **é o padrão** (não precisa "ligar");
- `selecao_reativa_b` (B, padrão **100**) — a cada quantas iterações recalcular;
- `selecao_reativa_delta` (δ, padrão **2.0**) — agressividade de `qᵢ = (1/Mᵢ)^δ`.

> **Rename concluído (2026-08-12).** Os identificadores de código já refletem o
> nome canônico *seleção reativa*: classe `SelecaoReativa` em
> `timetable/solver/selecao/selecao_reativa.py`, valor de flag `"selecao_reativa"`
> e parâmetros `selecao_reativa_b` / `selecao_reativa_delta`. O termo
> "grasp_reativo" foi eliminado dos identificadores e permanece só onde designa a
> *fonte* do mecanismo (Prais & Ribeiro 2000; Souza 2024).

> **Escopo (2026-08-13).** Este é o **método da versão-base**: a seleção reativa é
> o mecanismo do algoritmo, não um modo opcional. `roleta_pesos` e `uniforme`
> seguem no código como tratamentos de comparação **adiados** — ver
> [`comparacao_modos_selecao.md`](../comparacao_modos_selecao.md).

### Distinção rápida

| | Construtivo `fo_elite` | Seleção de operadores do ALNS |
|---|---|---|
| Papel do "α" | `percentual_elite` (tamanho da elite/RCL) | probabilidade de escolha de cada operador |
| É reativo? | **Não** — valor fixo | **Sim** |
| Onde está o código | `timetable/solver/construtivo.py` | `timetable/solver/selecao/selecao_reativa.py` + `timetable/solver/alns.py` |

### Próximos passos

> As pendências deste guia foram consolidadas em [`docs/PENDENCIAS.md`](../PENDENCIAS.md)
> (seções 1, 3 e 5). Este documento permanece como referência técnica do método.
