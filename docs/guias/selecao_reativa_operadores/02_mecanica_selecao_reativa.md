# Mecânica da seleção reativa

Mantém-se, para um conjunto de candidatos `A`, uma distribuição de probabilidades `Pᵢ`
recalculada periodicamente conforme o desempenho observado. No projeto, `A` são os
**operadores** do ALNS — uma distribuição para os de destruição e outra, independente,
para os de reparo.

## Distribuição inicial

```text
Pᵢ = 1 / |A|      para todo i    (início: uniforme)
```

## Registro do desempenho

A cada iteração, sorteia-se um candidato conforme as probabilidades atuais, aplica-se e
**registra-se a FO da solução produzida** (`f(s')`) associada ao candidato usado.
Durante um segmento de `B` iterações apenas se **acumula** esse histórico (soma das FOs
e número de usos por candidato) — as probabilidades ainda não mudam.

## Recálculo das probabilidades (a cada B iterações)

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

### O expoente δ e o período B

- **δ > 0** controla a *agressividade* da preferência: δ grande concentra a
  probabilidade nos melhores; δ → 0 aproxima da uniforme. Padrão: **2.0**.
- **B** controla a *frequência* do recálculo (tamanho do segmento): B pequeno adapta
  rápido, mas com médias ruidosas; B grande dá médias estáveis e reage devagar.
  Padrão: **100**.

## Dois detalhes importantes

**1. Candidatos não usados no segmento.** Recebem, no recálculo, a **média global** dos
usados (valor neutro) como `Mᵢ` — assim não são zerados nem premiados e continuam
selecionáveis (preserva diversificação).

**2. Warm-up.** Enquanto houver candidato nunca escolhido, a seleção força um deles
(sorteio sem reposição), garantindo ao menos uma observação de cada antes de a
preferência começar a concentrar.

## Resumo do ciclo

```text
1. Pᵢ = 1/|A| para todo i
2. a cada iteração:
   a. escolhe i por Pᵢ (ou warm-up, se ainda há candidato nunca usado)
   b. aplica e registra f(s') associada a i
   c. a cada B iterações: recalcula Mᵢ, qᵢ = (1/Mᵢ)^δ, Pᵢ = qᵢ/Σⱼqⱼ; zera o histórico
```

Este é o ciclo detalhado em pseudocódigo em
[pseudocodigo_selecao_reativa.tex](pseudocodigo_selecao_reativa.tex) (rotina
`SelecaoReativa`) e mapeado ao código em
[03_selecao_reativa_no_projeto.md](03_selecao_reativa_no_projeto.md).
