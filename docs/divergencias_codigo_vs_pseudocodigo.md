# Divergências: CÓDIGO × pseudocódigo A1 (seleção reativa)

> **Objetivo:** registrar, de forma rastreável, cada ponto em que o código de
> produção divergia do pseudocódigo aprovado com a orientação — e a decisão
> tomada para cada um.
>
> **Criado em:** 2026-08-12.
> **Auditoria:** `timetable/solver/alns.py` (`alns_search`) e
> `timetable/solver/selecao/selecao_reativa.py` contra
> `Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex`
> (versão de jul/2026, discutida com os professores).

## Escopo e relação com o outro documento

| Documento | Compara | Estado |
|---|---|---|
| `docs/divergencias_pseudocodigos.md` | pseudocódigo **A1 × A2 × A3** (entre si) | criado 2026-07-21; **deletado no working tree** — ver nota abaixo |
| **este arquivo** | **código × A1** | ativo |

Referências dos pseudocódigos, mantidas do documento anterior:

- **A1** — `Artigo_Dissertacao/pseudocodigos/pseudocodigo_selecao_reativa.tex`
  (seleção reativa; Alg. 1 = laço do ALNS, Alg. 2 = `SelecaoReativa`). **É a
  versão mais atual e a referência desta auditoria.**
- **A2** — `Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex` (ALNS geral;
  **desatualizado**).
- **A3** — `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex`
  (construção: MRV dinâmico, C1–C4, cadeia de ejeção).

> **Nota:** o `docs/divergencias_pseudocodigos.md` está marcado como deletado no
> working tree (`git status` → `D`). Os pontos que ele rastreava (P1–P9) **não
> foram todos resolvidos**. Onde há correspondência, este arquivo cita o número
> original (`P2`, `P3`, …) para não criar numeração concorrente. Decidir se
> aquele arquivo volta ou se este o substitui.

## Enquadramento metodológico

Orientação dos professores da UFES: **primeiro a versão simples, depois as
melhorias.** Portanto cada divergência se resolve por uma de três vias:

| Via | Significado |
|---|---|
| **BASE** | O código passa a fazer o que o A1 diz. É a versão-base da dissertação. |
| **MELHORIA** | O comportamento extra é preservado no código, desativado por padrão, atrás de um seletor documentado. Vira material do capítulo de propostas de melhoria. |
| **TEXTO** | O A1 é corrigido para descrever o que o código já faz (quando o código está certo e o texto, defasado). |

Uma divergência pode combinar **BASE + MELHORIA**: é o padrão adotado no item 1.

---

## Placar

| # | Ponto | Corresp. | Via | Status |
|---|---|---|---|---|
| 1 | Resfriamento do SA: geométrico × cooling rate adaptativa | — (novo) | BASE + MELHORIA | ✅ **resolvido** 2026-08-12 |
| 2 | Modo de seleção padrão: `roleta_pesos` × seleção reativa | P2 | BASE | ✅ **resolvido** 2026-08-12 |
| 3 | Cálculo de `k`: fração de \|s\| × limite decrescente | P5 | BASE + MELHORIA | ✅ **resolvido** 2026-08-12 |
| 4 | FO registrada na seleção reativa: sem × com penalidade | — (novo) | BASE | ✅ **resolvido** 2026-08-12 |
| 5 | Penalidade por não alocada: constante × adaptativa | — (novo) | BASE + MELHORIA | ✅ **resolvido** 2026-08-12 |
| 6 | Maquinaria Ropke & Pisinger em paralelo à seleção reativa | P3 | BASE + MELHORIA | ✅ **resolvido** 2026-08-12 |
| 7 | Contagem de reparos: 13 no texto × 11 no código | — (novo) | TEXTO | ✅ **resolvido** 2026-08-12 |
| — | Reheat omitido no A1, presente no código | P4 | MELHORIA | ✅ **resolvido** 2026-08-12 |

---

## ✅ 1. Resfriamento do SA — RESOLVIDO (2026-08-12)

**A1, Alg. 1, linha 25:** `T ← max(T_min, γ·T)`, com γ = 0,97 e T_min = 0,05.

**Código antes:** cooling rate adaptativa
`ρ_i = (T_end/T_i)^(1/μ_i)`, `μ_i = ν·(1 − t/t_end)`
(Kiefer 2017, Sec. 3.1.2; Lewis & Thompson 2015). O γ existia apenas como
*fallback* para o caso de `tempo_max_s` **e** `iters` serem ambos `None` —
situação que **nunca ocorre em produção**.

**Evidência numérica:** com `tempo_max_s=120` e `iters=1500`, ρ_i = 0,9968 na
iteração 10 — não 0,97.

**Decisão — BASE + MELHORIA.** Novo parâmetro `resfriamento_modo`:

| valor | fórmula | papel |
|---|---|---|
| `"geometrico"` (**padrão**) | `T ← max(T_min, γ·T)` | versão-base, = A1 |
| `"adaptativo"` | `ρ_i` de Kiefer/Lewis-Thompson | etapa de melhorias |

**Onde:**

- `timetable/solver/config.py` → chave `resfriamento_modo` em `PARAMETROS_ALNS`,
  com o histórico completo em comentário.
- `timetable/solver/alns.py` → parâmetro na assinatura de `alns_search`,
  despacho no ponto do resfriamento, e nota `.. note::` em
  `_cooling_rate_iteracao` marcando-a como melhoria futura.
- `tests/test_solver_interface.py::test_resfriamento_padrao_e_geometrico` →
  guarda: falha se o padrão mudar sem atualizar o pseudocódigo.
- `CHANGELOG.md` → entrada "ALNS — resfriamento do SA volta ao geométrico".

**Impacto:** toy_UFES, seed 42, `PYTHONHASHSEED=0` — FO best permanece **5,0**
(ótimo da instância); iterações **109 → 127**. Razões T[i+1]/T[i] medidas =
0,97 exato. Oráculos de regressão atualizados nos dois arquivos de teste.

⚠️ **Resultados gerados antes de 2026-08-12 usaram o esquema adaptativo.**
Reexecutar antes de qualquer comparação.

**Achado colateral:** o comentário `# modo regressao: cooling geometrico` nos
testes era **falso**. Zerar `tempo_max_s` não bastava — com `iters=200`,
`_cooling_rate_iteracao` entrava pelo ramo das iterações e devolvia ρ≈0,976,
nunca o fallback. O oráculo de 109 foi gerado nesse regime híbrido. Comentários
corrigidos.

---

## ✅ 2. Modo de seleção padrão — RESOLVIDO (2026-08-12) (corresp. P2)

**A1:** monta o Alg. 1 inteiro em torno de `P^D`/`P^R` da `SelecaoReativa`, como
se fosse *o* mecanismo do ALNS.

**Código antes:** `SELECAO_OPERADOR = "roleta_pesos"`. A seleção reativa só
rodava com `selecao_operador="selecao_reativa"` (`alns.py:1628`).

**Decisão — BASE.** `SELECAO_OPERADOR = "selecao_reativa"`. A **seleção reativa é
o mecanismo da versão-base da dissertação**. `roleta_pesos` (Ropke & Pisinger) e
`uniforme` permanecem disponíveis como tratamentos experimentais para o
comparativo entre esquemas de seleção.

**Onde:**

- `timetable/solver/config.py` → `SELECAO_OPERADOR`, com a decisão em comentário.
- `timetable/solver/alns.py` → default da assinatura de `alns_search` alinhado.
- `tests/test_regressao_fo.py` e `tests/test_solver_interface.py` →
  `selecao_operador`, `selecao_reativa_b` e `selecao_reativa_delta` **entraram na
  lista de chaves** do modo regressão. Antes ficavam de fora e o oráculo rodava
  com o default da assinatura, medindo um regime diferente do de produção.
- `tuning/irace/scenarios/alns_proposto/default.txt` → candidata inicial
  atualizada.

**Verificação:** instrumentei `SelecaoReativa` numa rodada real —
575 iterações produziram **1150 chamadas de `escolher()`** (2 por iteração:
destrutivo + reparo) e **10 de `atualizar()`** (2 × 5 segmentos de B=100).
A seleção reativa está de fato no caminho de execução.

**Progresso na outra metade do P2:** "a variante ativa por padrão é `sbpo`"
**também foi resolvido** — o ALNS-SBPO e a Busca Tabu saíram do registro
`SOLVERS` e `alns_proposto` é o único solver de produção.

**✅ Nomenclatura (ponto P1) — RESOLVIDA no mesmo dia.** O nome canônico do
mecanismo é **seleção reativa de operadores**. O termo "GRASP reativo" saiu dos
identificadores e permanece só onde designa a *fonte* do mecanismo (Prais &
Ribeiro, 2000; Souza, 2024) — a linhagem intelectual continua citada na prosa,
nas docstrings e em `docs/referencias/README.md`.

| Antes | Depois |
|---|---|
| `selecao/grasp_reativo.py` | `selecao/selecao_reativa.py` |
| classe `SelecaoGraspReativa` | `SelecaoReativa` |
| flag `"grasp_reativo"` | `"selecao_reativa"` |
| `grasp_reativo_b` / `grasp_reativo_delta` | `selecao_reativa_b` / `selecao_reativa_delta` |
| `--grasp-reativo-b` / `--grasp-reativo-delta` | `--selecao-reativa-b` / `--selecao-reativa-delta` |
| vars locais `sel_grasp_d` / `sel_grasp_r` | `sel_reativa_d` / `sel_reativa_r` |

**NÃO renomeado (de propósito):** menções ao GRASP em
`docs/guias/construtivos.md` (é sobre a heurística construtiva GRASP-like,
outro assunto), a referência bibliográfica em `docs/referencias/README.md`, e a
prosa de linhagem em `docs/guias/selecao_reativa_operadores.md` e nas
docstrings.

Também alinhei a numeração das equações: o código citava "Eqs. 3.19/3.20" (do
TCC do Souza); agora cita as **Eqs. 1/2 do pseudocódigo do projeto**, mantendo a
referência original entre parênteses.

**Verificado:** o nome antigo não resolve mais — `ImportError` para
`SelecaoGraspReativa` e `ModuleNotFoundError` para
`timetable.solver.selecao.grasp_reativo`. Oráculo de regressão **inalterado em
151 iterações**, confirmando que o rename foi puramente cosmético. Nota de
pendência removida do A1.

**Resta:** propagar o nome para o A2 (`Artigo_Dissertacao/pseudocodigos/
pseudocodigos_alns.tex`), que está desatualizado por outros motivos também.

### ✅ Nomenclatura de `𝒰` (ponto P8) — RESOLVIDA em 2026-08-12

O P8 pedia `pendentes` → `aulas_nao_alocadas`. **A premissa estava errada:**
`_ids_nao_alocados()` já era o `𝒰`, e a variável chamada `pendentes` no reparo é
`ids_removidas + _ids_nao_alocados(...)` = **A ∪ 𝒰** (a linha
`s' ← r(s', A ∪ 𝒰)` do Alg. 1). O nome sugerido seria *pior* que o original.

| Antes | Depois | Semântica |
|---|---|---|
| `ids_pendentes` | `ids_aulas_a_reinserir` | A ∪ 𝒰 |
| `pendentes_unicos` | colapsado no anterior | idem, deduplicado |
| `total_pendentes_repair` | `total_aulas_a_reinserir` | \|A ∪ 𝒰\| |
| `aulas_pendentes` | `aulas_a_reinserir` | idem, objetos `Aula` |
| `pendentes` (dict do regret) | `a_reinserir` | idem |
| `pendentes` (destrutivos) | `aulas_nao_alocadas` | **𝒰 puro** |
| `self._pendentes` (`SelecaoReativa`) | `self._operadores_pendentes` | fila `pend` do Alg. 2 — **operadores** |

**Fora do escopo por decisão:** `construtivo.py` mantém `ids_pendentes` (aulas
ainda não processadas pelo laço MRV — conceito do A3, não do `𝒰` do A1);
`alns_sbpo.py` e `tabu_search.py` não foram tocados (desvinculados da produção).

**Verificado:** oráculo inalterado em **151 iterações**.

**Pendência no irace:** com a reativa promovida a método, manter
`selecao_operador` no espaço de busca permite ao irace devolver `roleta_pesos`
como melhor configuração — contradizendo o texto. As opções estão anotadas no
`parameters.txt`; decidir antes de gastar orçamento.

---

## ✅ 3. Cálculo de `k` — RESOLVIDO (2026-08-12) (corresp. P5)

**A1, Alg. 1, linha 9:** `k ← número de aulas a remover`, comentário lateral
"fração de |s|".

**Código antes:** com `destroy_limit_decrescente=True` (**era o padrão**), `k`
era sorteado em `[minimo_destroy, n_max(i)]`, com `n_max(i)` decrescente
(Kiefer, Sec. 3.1.3). O A1 **não menciona** essa feature — diferente do reheat,
que ele omite declaradamente.

**Decisão — BASE + MELHORIA.** `destroy_limit_decrescente = False` por padrão.
A fórmula da versão-base é

```
k = min(|s|, max(minimo_destroy, round(|s| × fracao_destroy)))
```

O arredondamento é ao **inteiro mais próximo**: não se remove fração de aula —
com |s|=9 e fração 0,18, `round(1,62) = 2`. O limite decrescente segue
implementado e ativável por `destroy_limit_decrescente=True`.

**Onde:** `solver/config.py` (chave + justificativa), `solver/alns.py` (bloco
comentado com a fórmula, no ponto do cálculo de `k`), `default.txt` do irace.

**Valores medidos** com `fracao_destroy=0,18` e `minimo_destroy=3`:

| \|s\| | \|s\|×0,18 | round | k final |
|---|---|---|---|
| 9 | 1,62 | 2 | **3** (piso) |
| 16 | 2,88 | 3 | 3 |
| 20 | 3,60 | 4 | 4 |
| 50 | 9,00 | 9 | 9 |
| 94 | 16,92 | 17 | 17 |

**Sobre o piso (`minimo_destroy`) — decisão de 2026-08-12:** com
`minimo_destroy = 3`, o piso domina a fração para |s| < 14. Isso é
**intencional e desejado**: em instâncias pequenas, uma destruição de 1–2 aulas
produz vizinhança tão restrita que o ALNS degenera em busca local, e o custo de
uma iteração (destruir + reparar + avaliar) deixa de se pagar. O piso garante
uma perturbação mínima com significado. `minimo_destroy` continua no espaço de
busca do irace (domínio 1–10), então o valor pode ser calibrado por instância.

📝 **Nota de fidelidade:** `round` do Python usa arredondamento bancário, então
um produto exatamente `.5` vai para o par mais próximo (`round(2,5) = 2`, não 3).
Ocorre raramente; registrado no código para o texto poder ser preciso.

**Correção no cenário do irace:** `fracao_destroy` passou a ser condicional a
`destroy_limit_decrescente == "0"`, e `destroy_pct_inicial`/`destroy_delta` a
`== "1"`. Os dois blocos são mutuamente exclusivos — sem as condições, o irace
gastaria orçamento sintonizando parâmetro morto em metade das configurações.

---

## ✅ 4. FO registrada na seleção reativa — RESOLVIDO (2026-08-12)

**A1, Alg. 1, linha 15:** `P^D.Registrar(d, f(s'))`, e a nota de parâmetros
define f como "softs + penalidade não alocada".

**Código antes:** registrava `aval_candidata.objetivo` — **somente os softs**.
A aceitação usava `score_candidata` = `objetivo + penalidade × não_alocadas`.

**O defeito:** solução com aulas fora tem menos violações soft → FO soft menor.
O reparo que **falhava** parecia bom e ganhava probabilidade. Como a seleção
reativa virou o mecanismo da versão-base (item 2), o viés atingia o método
principal.

**Decisão — BASE.** Registra `score_candidata`; o cálculo do score foi movido
para antes do bloco de registro.

**Evidência medida** (ALG_20232, seed 42) — o problema é real:
51 iterações → **35 candidatas incompletas**, 13 aceitas.

| Configuração | gap máx. `M_i(penalizado) − M_i(soft)` | ranking muda? |
|---|---|---|
| penalidade **adaptativa** (default) | 30,3 | não |
| penalidade **constante = 1000** | **800,0** | **sim** |

⚠️ **Itens 4 e 5 são acoplados.** A penalidade adaptativa parte de
`f(s₀)/n_aulas` ≈ 16, não de 1000 — por isso hoje a distorção é pequena.
Desligá-la (direção natural do item 5) levaria o gap a 800 e reordenaria os
operadores. Por isso o 4 foi feito antes do 5.

**Impacto no oráculo: nenhum (151 iterações, FO 5,0).** Na toy_UFES toda
candidata é completa (`n_inviaveis_geradas = 0`), então `f == FO soft` e a
trajetória não muda. Guarda dedicada em
`tests/test_solver_interface.py::test_selecao_reativa_registra_fo_penalizada`,
já que o oráculo não cobre esta mudança.

**Nota de honestidade metodológica:** a primeira medição que fiz deste item
estava **errada** — instrumentei supondo que `registrar()` vinha depois do
cálculo do score, quando é o contrário, e acabei pareando o score da iteração
anterior. O resultado (rankings quase invertidos) era espetacular e falso.
Refeito com o pareamento correto, chegou-se aos números acima.

---

## ✅ 5. Penalidade por aula não alocada — RESOLVIDO (2026-08-12)

**A1:** trata f como fixa ao longo da busca.

**Código antes:** `penalidade_adaptativa=True` — o peso da aula não alocada era
multiplicado por `α` a cada iteração aceita (Kiefer, Sec. 3.1.5).

**O motivo de desligar não é fidelidade ao texto — a feature não funciona neste
orçamento.** Medido em ALG_20232 (`fo_gulosa_cpp`, seed 42):

| Constatação | Número |
|---|---|
| `p_inicial = f₀/n_aulas` | **17,4** (~1% da FO soft ≈ 1.600) |
| aceites inviáveis para ir de 17,4 a `p_max=550` com α=1,001 | **~3.456** |
| `p` observado após 40 iterações | 17,39 → **17,59** |

Ou seja: penalidade constante baixa **disfarçada de adaptativa**. O α é
calibrado para as ~60.000 iterações do artigo; aqui rodamos dezenas a centenas.

**Consequência concreta — o ALNS piorava a viabilidade:**

| | FO best | aulas não alocadas |
|---|---|---|
| Construtivo (entrada do ALNS) | 1635,0 | **0** |
| ALNS, penalidade adaptativa | 1405,0 | **3** ⚠️ |
| ALNS, penalidade constante = 1000 | 1475,0 | **0** |

A FO 1405 era ilusória: grade com 3 aulas a menos não é comparável com uma
completa. Verificado após a mudança: ALG_20232 volta a **0 não alocadas**.

**Decisão — BASE + MELHORIA.** `penalidade_adaptativa = False`;
`penalidade_nao_alocada = 1000` vira a penalidade efetiva — valor que domina a
FO soft e garante ordenação lexicográfica (completa > incompleta, sempre). A
adaptativa segue implementada e ativável, com a ressalva de que `p_inicial` e
`α` precisam ser recalibrados ao porte do projeto.

**Interação com o item 4:** com multa de ~17, a FO penalizada era quase igual à
soft e a seleção reativa continuava cega a reparos que falham. Com 1000, a
correção do item 4 passa a ter efeito real — os dois se reforçam.

**Impacto no oráculo: nenhum (151 iterações).** Na toy_UFES nenhuma candidata
tem aula fora, então a penalidade nunca entra na conta. Guarda:
`tests/test_solver_interface.py::test_penalidade_constante_e_domina_a_fo_soft`.

**Resultados já salvos:** varridos os 5 run logs de `outputs/logs/runs/` —
nenhum registra aulas não alocadas pós-ALNS. Arquivo histórico não afetado.

---

## ✅ 6. Maquinaria Ropke & Pisinger — RESOLVIDO (2026-08-12) (corresp. P3)

**A1:** um único mecanismo adaptativo — as distribuições `P^D`/`P^R`.

**Código antes:** mesmo com a seleção reativa no comando, o laço continuava
computando recompensas σ₁/σ₂/σ₃, segmentos, hashes de ineditismo e normalização
de pesos por tempo — a cada iteração. Os pesos resultantes **nunca eram
consultados** para escolher operador.

**Medições (toy_UFES, 300 iterações fixas, mediana de 3):**

| | Tempo |
|---|---|
| Maquinaria ligada | 6,770 s |
| Desligada | 6,807 s |

Diferença de 0,5% — dentro do ruído, e trajetória idêntica. **Ou seja: era
inofensivo para a busca.** A caracterização de "custo desperdiçado" que eu havia
feito antes de medir estava errada.

**O problema real era outro:** os pesos alimentavam a coluna `peso_final` dos
CSVs de análise (`destrutivos_stats.py`, `reparos_stats.py`,
`experiment_logger.py`). Com a seleção reativa ativa, esse número **não
influenciava nada** — mas era o único indicador por operador exportado, e podia
ser lido como se governasse a busca. Pior: `SelecaoReativa.snapshot_probabilidades()`
existia e **nunca era chamado** — a grandeza que de fato manda (`P_i`) não
aparecia em lugar nenhum.

**Decisão — BASE + MELHORIA.**

1. A maquinaria de pesos só roda quando `selecao_operador == "roleta_pesos"`
   (variável `pesos_rp_ativos` em `alns_search`). Não há parâmetro novo: o
   acoplamento é automático e não dá para ficar inconsistente. Para religar em
   todos os modos — instrumentação comparativa entre esquemas — basta forçar
   `pesos_rp_ativos = True`.
2. **Exports corrigidos.** `SelecaoReativa` ganhou acumuladores do run inteiro e
   o método `snapshot_estatisticas()`; os CSVs passaram a trazer:

| Coluna | Significado | Direção |
|---|---|---|
| `prob_selecao` | `P_i` final — probabilidade de sorteio | maior = melhor |
| `fo_media_selecao` | `M_i` acumulado — FO média com o operador | **menor = melhor** |
| `peso_final` | peso R&P — só significativo em `roleta_pesos` | (constante fora dele) |

`M_i` usa acumuladores próprios, e não o histórico do segmento — este é zerado
a cada `B` iterações por `atualizar()`.

**Verificado:** `Σ P_i = 1,000000`; `M_i` preenchido; `peso_final = 1,0` para
todos (valor inicial), confirmando que os pesos não são mais atualizados.
Oráculo inalterado (151 iterações) — como esperado, já que os pesos nunca
afetaram a busca.

**Efeito colateral no irace — relevante.** Com os pesos R&P inertes na
configuração-base, **11 parâmetros** (`reaction_factor`, `tamanho_segmento`,
`peso_minimo`, `normalizar_pesos_por_tempo`, `usar_scores_kiefer`, `sigma1..3`,
`reward_*`) deixaram de ter efeito. Ficaram condicionados a
`selecao_operador == "roleta_pesos"` no `parameters.txt`; sem isso o irace
gastaria orçamento sintonizando ruído. A configuração-base tem agora
**16 parâmetros ativos** (de 34).

## ✅ 7. Contagem de reparos — RESOLVIDO (2026-08-12)

**A1, notas:** "D (16 destrutivos) e R (13 reparos)".

**Código:** destrutivos = **16** ✅; reparos = **11**
(`REPAIR_OPERATOR_STATES`).

**Causa:** resíduo da remoção de `2stage_mean_repair` e
`2stage_mean_noise_repair` em 2026-07-15 (sem contraparte teórica na FO do
COMP-UFES — ver `CHANGELOG.md`). A remoção levou a roleta de 13 para 11; a nota
do A1 não acompanhou.

**Feito:** corrigido para **11** em 10 pontos que afirmam *estado atual*: o A1
`.tex`, `README.md` (2x), `docs/roteiro_dissertacao.md` (3x), `docs/analises.md`
(2x), `timetable/solver/config.py` e `docs/guias/selecao_reativa_operadores.md`.

**Deliberadamente NÃO alterados:** `CHANGELOG.md`, a tabela de histórico de
`docs/alns.md`, `docs/CONTINUACAO_PROJETO.md` e `legacy/`. Nesses arquivos o
"13" é registro histórico — era verdade na data da entrada. Reescrever apagaria
o rastro de quando e por que a contagem mudou.

---

## ✅ Reheat — RESOLVIDO (2026-08-12) (corresp. P4)

**A1:** omite o reheat **de propósito** e declara isso nas notas ("melhoria
futura"). Não era divergência silenciosa — era escolha registrada.

**Código antes:** `reheat_ativo = True`.

**Constatação:** o reheat **nunca disparava**. `reheat_iters = 1500` exige 1500
iterações sem melhoria, mas `max_iters_sem_melhoria = 500` aborta a busca antes;
e `iters = 1500` faria o gatilho cair, no melhor caso, na última iteração.
Medido em toy_UFES: **830 iterações, 0 reheats**. Código e A1 concordavam **por
acidente**.

**Decisão — MELHORIA.** `reheat_ativo = False`; agora concordam por decisão.
Verificado: o `Reheater` nem chega a ser instanciado. O mecanismo segue
implementado em `alns_features.py::Reheater`.

**Para reativar:** `reheat_iters` precisa ser **menor** que
`max_iters_sem_melhoria` (ex.: 150–300 contra 500), senão o gatilho continua
inalcançável. Condição virou asserção no teste-guarda.

---

## Estado da versão-base

Com o reheat desligado, **todas as features adaptativas de Kiefer et al. (2017)
que estavam ligadas por padrão foram desativadas**. A versão-base do ALNS passou
a ser exatamente o pseudocódigo aprovado:

| Feature (Kiefer) | Padrão | Item |
|---|---|---|
| Cooling rate adaptativa (§3.1.2) | `resfriamento_modo="geometrico"` | 1 |
| Destroy limit decrescente (§3.1.3) | `destroy_limit_decrescente=False` | 3 |
| Reheat (§3.1.4) | `reheat_ativo=False` | P4 |
| Penalidade adaptativa (§3.1.5) | `penalidade_adaptativa=False` | 5 |

Guarda única: `test_features_kiefer_optin_desligadas_na_versao_base`.

⚠️ **Ainda ligadas** (item 6, em aberto): `normalizar_pesos_por_tempo=True` e
`usar_scores_kiefer=True` — pertencem à maquinaria Ropke & Pisinger, que roda em
paralelo à seleção reativa sem afetar a escolha.

## Melhorias preservadas no código (material do capítulo de propostas)

Inventário do que está implementado, desativado por padrão e pronto para a
etapa de melhorias:

| Mecanismo | Onde | Padrão | Referência |
|---|---|---|---|
| Cooling rate adaptativa | `alns.py::_cooling_rate_iteracao` | desligado (`resfriamento_modo="geometrico"`) | Kiefer 2017 §3.1.2; Lewis & Thompson 2015 |
| Penalidade adaptativa de inviabilidade | `alns_features.py::PenalidadeInviabAdaptativa` | desligada (`penalidade_adaptativa=False`) | Kiefer 2017 §3.1.5; Gendreau et al. 1994 |
| Reheat após estagnação | `alns_features.py::Reheater` | desligado (`reheat_ativo=False`) | Kiefer 2017 §3.1.4 |
| Pesos adaptativos + roleta | `alns.py` (`pesos_rp_ativos`) | só em `selecao_operador="roleta_pesos"` | Ropke & Pisinger 2006 |
| Destroy limit decrescente | `alns_features.py::DestroyLimitDecrescente` | desligado (`destroy_limit_decrescente=False`) | Kiefer 2017 §3.1.3 |
| Seleção por roleta de pesos adaptativos | `alns.py::_selecionar_operador` | não-padrão (o padrão é `selecao_operador="selecao_reativa"`) | Ropke & Pisinger 2006 |
| Seleção uniforme (controle) | idem | não-padrão | — |
| ALNS-SBPO (2ª metaheurística) | `solver/alns_sbpo.py` | fora do registro `SOLVERS` | Inácio et al., SBPO 2024 |
| Busca Tabu (pura e híbrida) | `solver/tabu_search.py`, `ruin_recriate.py` | fora do registro `SOLVERS` | — |
| Cenário irace do ALNS-SBPO | `tuning/irace/scenarios/_futuro/alns_sbpo/` | estacionado | — |

Os dois solvers desvinculados têm testes-guarda em
`tests/test_solver_interface.py` e instruções de reativação no bloco "Solvers
desvinculados da produção" de `timetable/solver/base.py`.

---

## Ordem de ataque

1. ✅ Item 1 (resfriamento) — feito 2026-08-12.
2. ✅ Item 2 (seleção reativa como padrão) — feito 2026-08-12.
3. ✅ Item 3 (`k` por fração arredondada) — feito 2026-08-12.
4. ✅ Item 7 (13 → 11 reparos) — feito 2026-08-12.
5. ✅ Item 4 (FO penalizada na seleção reativa) — feito 2026-08-12.
6. ✅ Item 5 (penalidade constante) — feito 2026-08-12.
7. ✅ Reheat (P4) — desligado 2026-08-12.
8. ✅ Item 6 (pesos R&P + exports) — feito 2026-08-12.

**Todos os itens do Algoritmo 1 estão fechados.** Pendências remanescentes, de
outra natureza:

- propagar as decisões para o **A2** (`pseudocodigos_alns.tex`), desatualizado;
- ~~decidir se `selecao_operador` continua no espaço de busca do irace~~ —
  ✅ **DECIDIDO em 2026-08-13: fica FORA.** O irace sintoniza os parâmetros de um
  algoritmo fixo (`selecao_reativa`), não escolhe o método. A campanha atual roda
  com **um único modo de seleção**; o comparativo entre os três está adiado
  (protocolo em [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md));
- pontos P6, P7 e P9 de `docs/divergencias_pseudocodigos.md`, que tratam de
  nomenclatura entre pseudocódigos e não envolvem código.
7. Depois: pendência de nomenclatura P1 (`selecao_reativa` → `selecao_reativa`) e
   unificação A1/A2/A3 conforme `docs/divergencias_pseudocodigos.md`.

## Efeito acumulado no oráculo de regressão

toy_UFES, seed 42, `PYTHONHASHSEED=0`, `iters=200`, `max_iters_sem_melhoria=80`:

| Estado | FO best | Iterações |
|---|---|---|
| Antes da auditoria | 5,0 | 109 |
| Após item 1 (resfriamento geométrico) | 5,0 | 127 |
| Após itens 2 e 3 (seleção reativa + `k` por fração) | 5,0 | **151** |

A FO ótima da instância (5,0) foi atingida em todos os regimes — o que muda é a
trajetória. ⚠️ **Todo resultado gerado antes de 2026-08-12 precisa ser
reexecutado** antes de comparação com os novos.
