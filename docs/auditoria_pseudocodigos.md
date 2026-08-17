# Auditoria dos pseudocódigos × código implementado

> **Data:** 2026-08-12 (auditoria e correções no mesmo dia).
> **Escopo:** todos os pseudocódigos do projeto, conferidos contra o código de
> produção após as decisões registradas em
> `docs/divergencias_codigo_vs_pseudocodigo.md` e no `CHANGELOG.md`.

## Inventário

Varredura de `*.tex` no projeto (excluindo `.venv/` e `build/`): **três**
arquivos contêm pseudocódigos, num total de **24 algoritmos**.

| Ref. | Arquivo | Algoritmos | Pacote LaTeX | Estado |
|---|---|---|---|---|
| **A1** | `Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex` | 2 | `algorithm2e` | ✅ **referência** — o código foi alinhado a ele |
| **A2** | `Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex` | 5 | `algorithm` + `algpseudocode` | ✅ **reescrito** em 12/08/2026 |
| **A3** | `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex` | 12 | `algorithm` + `algpseudocode` | ✅ pseudocódigo atualizado · ⚠️ **resultados de VIX desatualizados** |

⚠️ **Inconsistência de forma (pendente por decisão):** A1 usa `algorithm2e`;
A2 e A3 usam `algorithm`+`algpseudocode`. Sintaxes incompatíveis — não dá para
copiar trechos entre eles. Padronização **adiada** em 12/08/2026.

---

## A1 — pseudocódigo da seleção reativa ✅

**Veredito: coerente com o código.** Foi contra ele que auditamos os sete itens
de 12/08, e foi o código que se moveu.

**Correções já aplicadas:** contagem de reparos (13 → 11); nota de nomenclatura
(deixou de dizer "rename pendente" — o rename foi feito).

**Três lacunas de completude ainda abertas** (não são contradições — o texto
está correto, apenas incompleto):

| # | O que falta no A1 | Código |
|---|---|---|
| a | O piso `k_min` não aparece na linha do `k` | `k = min(\|s\|, max(k_min, round(\|s\| × λ)))` |
| b | `k_min` e a penalidade `π` não constam da lista de entradas | ambos são parâmetros do método — e serão sintonizados pelo irace |
| c | A nota "Material relacionado" cita `01_origem_e_motivacao.md`, `02_mecanica_selecao_reativa.md` e `03_selecao_reativa_no_projeto.md` | **nenhum dos três existe** — o guia é o arquivo único `docs/guias/selecao_reativa_operadores.md` |

O item (c) é referência quebrada; (a) e (b) valem porque são parâmetros que o
irace vai calibrar e precisam existir no texto. **Como o A1 é o documento
aprovado com a orientação, os ajustes ficaram pendentes de confirmação.**

---

## A2 — pseudocódigos do ALNS ✅ reescrito (12/08/2026)

Estrutura do arquivo **preservada** (preâmbulo, palavras-chave em português,
documento autocontido, seção de observações). Conteúdo reescrito para o código
atual.

### O que mudou

| # | Antes | Agora |
|---|---|---|
| 1 | Abertura: seleção "por roleta proporcional a pesos adaptativos" | **Seleção reativa** como mecanismo; roleta descrita como modo alternativo |
| 2 | `SelecaoGraspReativa` — "modo opcional" | `SelecaoReativa` — mecanismo padrão, com `Escolher`/`Registrar`/`Atualizar` |
| 3 | `k ← sorteado em [k_min, n_max(i)]` (limite decrescente) | `k ← min(\|s\|, max(k_min, ⌊\|s\|·λ⌉))` |
| 4 | "se estagnado então reheat de T e restaura n_max" | removido — reheat desligado |
| 5 | `AtualizaPesos` no laço principal | movido para o bloco de "modo alternativo" |
| 6 | "dois ALNS coexistem; `sbpo` ativa por padrão" | ALNS proposto é o único ativo; SBPO e Tabu desvinculados |
| 7 | `r(s', A)` — "removidas e pendentes" | `r(s', A ∪ 𝒰)` |
| 8 | "plano B: completa aleatório se faltar" | **removido** — não existe no código (ver nota abaixo) |
| 9 | "Eqs. 3.19–3.20" (numeração do TCC do Souza) | **Eqs. 1 e 2** do A1 |
| 10 | — | acrescentados: `f = Softs + π·\|𝒰\|` explícito, T₀ por Kirkpatrick, critério de parada híbrido, features Kiefer desligadas, métricas `P_i`/`M_i` |

> **Nota sobre o "plano B":** o A2 afirmava que o destroy *"completa aleatório
> se faltar"* para atingir `k`. Esse mecanismo **não existe no código** — o que
> há é *fallback* para `random_destroy` quando um operador não encontra
> candidato, o que é diferente. Ou foi removido em algum momento, ou descreveu
> uma intenção que nunca virou código.

---

## A3 — artigo SBPO 2026

### Pseudocódigo ✅ atualizado

**Correção de uma avaliação anterior errada:** eu havia alertado que o A3 tinha
resultados de ALNS atrelados, o que tornaria arriscado atualizar seu
pseudocódigo. **Não é o caso** — verificado: o artigo **não reporta nenhum
resultado de ALNS ou Tabu**. As tabelas são sobre os construtivos C1–C4 e a
explosão; as seções de metaheurísticas são descritivas, e os trabalhos
futuros preveem "a integração das soluções construtivas com as metaheurísticas".

Portanto a atualização foi segura:

- `alg:alns` reescrito para a **seleção reativa** (com `Registrar`/`Atualizar`,
  `A ∪ 𝒰`, `k` por fração e `f = Softs + π·|𝒰|`);
- texto da subseção reescrito, título passou a "ALNS com Seleção Reativa de
  Operadores";
- tabela de parâmetros: saiu o fator de reação `η` (inerte); entraram `T_min`,
  `B`, `δ` e `π`;
- `alg:tabu` **não precisou mudar** — descreve o `tabu_search.py`, que está
  intacto; apenas saiu do registro de produção;
- adicionada a entrada `prais:00` ao `.bib` (a citação da seleção reativa não
  existia). Verificado: as 15 chaves citadas têm entrada.

### ⚠️ Resultados de VIX — desatualizados, NÃO corrigidos

O artigo reporta que `VIX_20232` e `VIX_20241` ficam com **4 e 6 aulas não
alocadas**, e conclui que *"a explosão atinge limite de eficácia em VIX"*
(o artigo dizia "cadeia de ejeção" até o rename de terminologia de 2026-08-13).

Isso foi **desmentido em julho/2026**: o CHANGELOG registra que a inviabilidade
era **erro de dados** — placeholders de departamento tratados como um professor
único pela RFt2, e uma dupla reserva real de sala. Após a correção:
**VIX_20232 → 65/65** e **VIX_20241 → 79/79**, ambas com `hard_ok = True`.

O artigo, portanto, atribui ao **método** uma limitação que era dos **dados**.
Afeta quatro pontos: a tabela de completude, o parágrafo que a interpreta, a
conclusão (iii) e os trabalhos futuros ("recuperação de aulas não alocadas em
VIX" — problema que não existe mais).

**Não foi alterado automaticamente:** corrigir exige reexecutar os construtivos
sobre as instâncias corrigidas, e é um resultado reportado. Foi inserido um
bloco de comentário LaTeX (`%`, invisível no PDF) no ponto exato da tabela, com
o diagnóstico e os números novos.

---

## Validação

- **Estrutural (feita):** ambientes `algorithm`/`algorithmic`/`table`/`tabular`,
  blocos `\If/\EndIf`, `\For/\EndFor`, `\While/\EndWhile` e chaves — balanceados
  nos três arquivos.
- **Citações (feita):** 15 chaves citadas no A3, 15 no `.bib`, nenhuma órfã.
- ⚠️ **Compilação (NÃO feita):** o ambiente de trabalho não tem `babel[brazil]`
  nem `algorithm.sty`, e não havia rede para instalar. **Compile localmente
  antes de confiar**, especialmente o A3.

## Pendências

| # | Item | Natureza |
|---|---|---|
| 1 | Três lacunas do A1 (`k_min`, penalidade, "Material relacionado") | confirmar com a orientação |
| 2 | Resultados de VIX no A3 | reexecutar construtivos e atualizar tabela + conclusão |
| 3 | Padronização do pacote LaTeX (`algorithm2e` × `algpseudocode`) | adiada por decisão |
| 4 | Pontos P6, P7 e P9 de `docs/divergencias_pseudocodigos.md` | nomenclatura entre pseudocódigos |
