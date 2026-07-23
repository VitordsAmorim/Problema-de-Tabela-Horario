# Divergências entre os pseudocódigos — pontos a corrigir

> **Objetivo:** registrar as inconsistências identificadas entre os pseudocódigos do
> projeto (e o código) para não perdê-las e corrigi-las de forma rastreável.
> **Criado em:** 2026-07-21.
> **Status geral:** aberto (nenhum ponto corrigido ainda).

## Arquivos envolvidos

| Ref. | Arquivo | Escopo |
|------|---------|--------|
| **A1** | `docs/guias/selecao_reativa_operadores/pseudocodigo_selecao_reativa.tex` | Detalha **só o modo de seleção reativa** do ALNS (Alg. 1: laço do ALNS com comentários laterais; Alg. 2: `SelecaoReativa`). |
| **A2** | `Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex` | ALNS geral — **"estado atual"** (pipeline, laço com roleta por pesos, `SelecaoRoleta`, `AtualizaPesos`, `SelecaoGraspReativa` opcional). |
| **A3** | `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex` | Artigo SBPO — **construção** (MRV Dinâmico, variantes C1–C4, Reparo por Cadeia de Ejeção). |

> Observação: A1, A2 e A3 têm **propósitos diferentes**, então parte das diferenças é
> esperada. O problema aparece ao **unificar tudo na dissertação**, onde as versões
> passam a se contradizer.

## Resumo por prioridade

| # | Ponto | Arquivos | Prioridade | Feito? |
|---|-------|----------|------------|--------|
| 2 | Qual seleção é a "principal" (reativa vs. roleta por pesos; variante ativa) | A1 × A2 | **Alta** | [ ] |
| 3 | Esquema de adaptação diferente (FO média vs. recompensa σ + pesos) | A1 × A2 | **Alta** | [ ] |
| 1 | Nome do mecanismo reativo (três nomes) | A1, A2, código | Média | [ ] |
| 6 | Nome do reparo por cadeia de ejeção ("Explosão" vs. "Cadeia de Ejeção") | A2, A3 | Média | [ ] |
| 4 | Reheat (omitido vs. presente) | A1 × A2 | Baixa | [ ] |
| 5 | Tamanho da destruição `k` (fração fixa vs. `[k_min, n_max(i)]` decrescente + plano B) | A1 × A2 | Baixa | [ ] |
| 7 | Símbolo `δ` com dois sentidos | A1 × A3 | Baixa | [ ] |
| 8 | Renomear `pendentes` no **código** para alinhar ao símbolo `𝒰` do pseudocódigo | código | Média | [ ] |
| 9 | Conjunto de operadores candidatos: `A`→`𝒪` (feito no A1); conferir/alinhar no código | A1, código | Baixa | [ ] |

---

## Detalhamento

### [ ] Ponto 2 — Qual seleção é a "principal" (ALTA)
- **A1** monta o laço ALNS inteiro em torno da **seleção reativa**, como se fosse *o* mecanismo.
- **A2** diz que o laço padrão usa `SelecaoRoleta` (pesos adaptativos, Ropke & Pisinger) e que a
  reativa é **1 de 3 modos opcionais** (`roleta_pesos` / `uniforme` / `grasp_reativo`, flag
  `SELECAO_OPERADOR`). Além disso, a variante ativa por padrão é `"sbpo"`; a de 16 destrutivos
  ("atual", Kiefer) está **dormente** (flag `ALNS_VARIANTE`).
- **Por que importa:** quem lê só o A1 pensa que a reativa é o coração do algoritmo; o A2 diz que
  o padrão ativo é outro. Afeta a interpretação de *qual é o algoritmo de fato*.
- **Como resolver (rascunho):** decidir e declarar explicitamente qual é o método padrão da
  dissertação; enquadrar o A1 como "detalhamento de um dos modos de seleção" ou promover a reativa
  a padrão (e alinhar as flags no código). Definir também qual `ALNS_VARIANTE` é a oficial.

### [ ] Ponto 3 — Esquema de adaptação diferente (ALTA)
- **A1:** credita a **FO média** por operador e recalcula `P_i = (1/M_i)^δ / Σ` (estilo GRASP reativo).
- **A2 (laço principal):** usa **recompensa σ** (`σ1` novo melhor global, `σ2` melhora corrente,
  `σ3` aceito) + atualização de pesos por **média móvel exponencial** (fator `ρ`) — estilo Ropke/Kiefer.
- **Por que importa:** são **dois mecanismos genuinamente distintos**, não sinônimos. Precisa ficar
  claro qual está em uso e não misturar a terminologia.
- **Como resolver (rascunho):** descrever os dois como mecanismos separados e associados aos modos do
  Ponto 2; garantir que cada pseudocódigo diga a qual modo pertence.

### [ ] Ponto 1 — Nome do mecanismo reativo (MÉDIA)
- Três nomes para a mesma coisa: **A1** `SelecaoReativa`; **A2** `SelecaoGraspReativa`; **código**
  `grasp_reativo.py` / `SELECAO_OPERADOR="grasp_reativo"` / classe `SelecaoGraspReativa`.
- O próprio A1 (seção de notas) já reconhece que a renomeação está **pendente**.
- **Como resolver (rascunho):** escolher **um** nome canônico e propagar para os 3 pseudocódigos e o
  código (arquivo, classe e valor da flag).

### [ ] Ponto 6 — Nome do reparo por cadeia de ejeção (MÉDIA)
- **A3** usa "Reparo por Cadeia de Ejeção" no título/seção, mas o invoca como `Explosão` dentro do
  algoritmo do MRV. **A2** (pipeline) escreve "Reparo por Explosão (cadeia de ejeção)".
- **Como resolver (rascunho):** padronizar o nome (ex.: "Cadeia de Ejeção" como termo formal e
  "Explosão" só como apelido interno, ou vice-versa) e usar o mesmo em todos os lugares/código.

### [ ] Ponto 4 — Reheat (BAIXA)
- **A1:** reheat **omitido de propósito** (e declara isso nas notas). **A2:** reheat **presente**
  ("se estagnado → reheat de `T` e restaura `n_max`").
- **Como resolver (rascunho):** decidir se o reheat entra no pseudocódigo de referência; se sim,
  incluí-lo no A1; se não, alinhar o A2.

### [ ] Ponto 5 — Tamanho da destruição `k` (BAIXA)
- **A1:** `k` = fração de `|s|`, sem esquema decrescente. **A2:** `k` sorteado em
  `[k_min, n_max(i)]` com **limite decrescente** + **"plano B"** (completa aleatório se faltar).
- **Como resolver (rascunho):** unificar a definição de `k` (com ou sem `n_max` decrescente e plano B)
  entre os pseudocódigos, conforme o que o código faz.

### [ ] Ponto 7 — Símbolo `δ` com dois sentidos (BAIXA)
- **A1:** `δ` = expoente de intensificação da seleção reativa. **A3:** `δ_max` = profundidade máxima
  da cadeia de ejeção.
- **Como resolver (rascunho):** renomear um dos dois símbolos na dissertação unificada para evitar
  colisão (ex.: manter `δ` para o expoente reativo e usar outra letra para a profundidade da cadeia).

### [ ] Ponto 8 — Renomear `pendentes` no código (MÉDIA)
- **Já decidido (2026-07-21):** no pseudocódigo A1, o conjunto de aulas não alocadas deixou de se
  chamar `pendentes` e passou a ser o símbolo `𝒰` (*U* caligráfico, de *unassigned*), distinto do
  `U(0,1)` do sorteio uniforme.
- **Pendente no código (avaliar depois):** renomear a variável correspondente a `pendentes` no
  código para um identificador alinhado ao pseudocódigo (sugestão: `aulas_nao_alocadas`).
- **Como resolver (rascunho):** localizar os usos de `pendentes` no código, avaliar o impacto do
  rename e aplicar de forma consistente, rodando os testes ao final.

### [ ] Ponto 9 — Símbolo do conjunto de operadores candidatos (BAIXA)
- **Já feito (2026-07-21):** no A1, o argumento da `SelecaoReativa` (conjunto de candidatos) deixou
  de ser `A` e passou a `𝒪` (*operadores*), para não colidir com o `A` do Algoritmo 1 (aulas
  removidas pelo destrutivo). Afeta a entrada, o corpo da rotina e a equação (`∑_{j∈𝒪}`).
- **Pendente no código (conferir depois):** garantir que a variável/parâmetro que representa o
  conjunto de operadores candidatos (na classe da seleção reativa) tenha nome coerente com `𝒪`
  (ex.: `operadores`/`operadores_candidatos`), sem reaproveitar o nome usado para as aulas removidas.

---

## Ordem de ataque planejada
1. **Hoje:** ajustes de *forma/escrita* no **A1** (`pseudocodigo_selecao_reativa.tex`).
2. **Depois:** atacar as divergências acima, começando por **2 e 3** (afetam a interpretação do algoritmo).
3. **Por fim:** propagar as decisões para o **código** (nomes de arquivos/classes/flags e comportamento).
