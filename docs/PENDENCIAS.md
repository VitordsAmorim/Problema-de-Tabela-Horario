# Pendências do projeto — Problema de Tabela-Horário

> Lista **única e rastreável** das pendências em aberto do desenvolvimento do algoritmo
> (ALNS + seleção de operadores) e da dissertação.
>
> **Consolidada em 2026-07-23** a partir de: `docs/CONTINUACAO_PROJETO.md` (seção 5),
> `docs/guias/selecao_reativa_operadores.md` (Próximos passos) e
> `docs/divergencias_pseudocodigos.md` (removido; conteúdo em aberto migrado para cá).
> Itens já resolvidos foram retirados — ver "Concluídos" no rodapé.
>
> **Prioridade:** `[ALTA]` `[MÉDIA]` `[BAIXA]`. **Origem** = de qual documento/ponto o item
> veio (para rastreabilidade).

## 1. Avaliação experimental

- [ ] **[ALTA] Comparar os 3 modos de seleção de operadores** (`roleta_pesos` × `uniforme`
  × `selecao_reativa`) sob **mesmo tempo e mesma seed**, com **múltiplas sementes** e
  **testes estatísticos**. Usar `uniforme` como baseline da seleção reativa.
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 2); CONTINUACAO §5 item 4.*

## 2. Decisões metodológicas do algoritmo (definir e declarar na dissertação)

- [ ] **[ALTA] Definir qual seleção é a "principal"** e qual `ALNS_VARIANTE` é a oficial.
  Hoje a documentação se contradiz: o guia trata a seleção reativa como o mecanismo
  central, enquanto outros docs dizem que o padrão é `roleta_pesos` (pesos adaptativos,
  Ropke & Pisinger) e que a variante ativa é `proposto`. Decidir e declarar
  explicitamente; enquadrar o pseudocódigo A1 como "detalhamento de um dos modos de
  seleção" **ou** promover a reativa a padrão (alinhando as flags no código).
  *Origem: divergencias, Ponto 2.*
- [ ] **[ALTA] Separar os dois esquemas de adaptação** e dizer qual está em uso, sem
  misturar terminologia: (a) FO média por operador com `P_i = (1/M_i)^δ / Σ` (estilo GRASP
  reativo, A1); (b) recompensa σ (`σ1`/`σ2`/`σ3`) + pesos por média móvel exponencial `ρ`
  (estilo Ropke/Kiefer, laço principal A2). São mecanismos genuinamente distintos.
  *Origem: divergencias, Ponto 3.*

## 3. Padronização de nomenclatura (pseudocódigo ↔ código)

- [x] **[MÉDIA] Nome canônico do mecanismo reativo.** ✅ **FEITO em 2026-08-12.**
  Nome canônico: **seleção reativa de operadores**. O termo "GRASP reativo" foi
  eliminado dos identificadores e permanece só onde designa a *fonte* do
  mecanismo (Prais & Ribeiro 2000; Souza 2024). Renomes aplicados:
  módulo `selecao/grasp_reativo.py` → `selecao/selecao_reativa.py`;
  classe `SelecaoGraspReativa` → `SelecaoReativa`;
  flag `"grasp_reativo"` → `"selecao_reativa"`;
  parâmetros `grasp_reativo_b/_delta` → `selecao_reativa_b/_delta`;
  switches do irace `--grasp-reativo-*` → `--selecao-reativa-*`.
  Nota de pendência removida do pseudocódigo A1. Ver `CHANGELOG.md` e
  `docs/divergencias_codigo_vs_pseudocodigo.md`.
  *Origem: divergencias Ponto 1; selecao_reativa_operadores.md (Próximos passos, item 3 — "Parte 2" do rename).*
  *Resta propagar para o A2 (`pseudocodigos_alns.tex`), que está desatualizado.*
- [x] **[MÉDIA] Renomear `pendentes` no código.** ✅ **FEITO em 2026-08-12**, porém
  **não como o enunciado sugeria**. A auditoria mostrou que a premissa do P8 estava
  errada: `_ids_nao_alocados()` **já era** o `𝒰`, e a variável chamada `pendentes` no
  reparo é `ids_removidas + _ids_nao_alocados(...)`, isto é **A ∪ 𝒰**. Renomeá-la para
  `aulas_nao_alocadas` teria trocado um nome vago por um nome *incorreto*.

  Renomes efetivamente aplicados (só no ALNS proposto):

  | Antes | Depois | Semântica |
  |---|---|---|
  | `ids_pendentes` | `ids_aulas_a_reinserir` | **A ∪ 𝒰** — o que o reparo recebe |
  | `pendentes_unicos` | (colapsado em `ids_aulas_a_reinserir`) | idem, deduplicado |
  | `total_pendentes_repair` | `total_aulas_a_reinserir` | tamanho de A ∪ 𝒰 |
  | `aulas_pendentes` | `aulas_a_reinserir` | idem, objetos `Aula` |
  | `pendentes` (dict do regret) | `a_reinserir` | idem |
  | `pendentes` (`unassigned_focused_destroy`) | `aulas_nao_alocadas` | **𝒰 puro** |
  | `pendentes` (`alns_destroy_ops`) | `aulas_nao_alocadas` | **𝒰 puro** |
  | `self._pendentes` (`SelecaoReativa`) | `self._operadores_pendentes` | fila `pend` do Alg. 2 — **operadores**, não aulas |

  Arquivos: `solver/alns.py`, `solver/reparos/soft.py`, `solver/alns_destroy_ops.py`,
  `solver/selecao/selecao_reativa.py`. Oráculo de regressão **inalterado (151
  iterações)**, confirmando rename puramente cosmético.

  **Fora do escopo por decisão:** `solver/construtivo.py` mantém `ids_pendentes` —
  ali "pendentes" são as aulas ainda não processadas pelo laço MRV, conceito do
  algoritmo de **construção** (A3), não o `𝒰` do laço do ALNS (A1). `alns_sbpo.py`
  e `tabu_search.py` também não foram tocados (estão desvinculados da produção).
  *Origem: divergencias Ponto 8 (parte do código; pseudocódigo já feito).*
- [ ] **[MÉDIA] Padronizar o nome do reparo por cadeia de ejeção** ("Cadeia de Ejeção" como
  termo formal e "Explosão" só como apelido interno) em pseudocódigos e código.
  *Origem: divergencias Ponto 6.*
- [ ] **[BAIXA] Conferir o nome da variável do conjunto de operadores candidatos** na classe
  da seleção reativa (ex.: `operadores`/`operadores_candidatos`, alinhado a `𝒪`), sem
  reaproveitar o nome usado para as aulas removidas.
  *Origem: divergencias Ponto 9 (parte do código; pseudocódigo já feito).*

## 4. Consistência entre os pseudocódigos

- [ ] **[BAIXA] Reheat:** decidir se entra no pseudocódigo de referência (A1, hoje omitido
  de propósito) ou alinhar o A2 (que o inclui).
  *Origem: divergencias Ponto 4.*
- [ ] **[BAIXA] Tamanho da destruição `k`:** unificar a definição — fração fixa de `|s|` (A1)
  vs. sorteio em `[k_min, n_max(i)]` com limite decrescente + "plano B" (A2) — conforme o
  que o código faz.
  *Origem: divergencias Ponto 5.*
- [ ] **[BAIXA] Colisão do símbolo `δ`:** expoente de intensificação da seleção reativa (A1)
  vs. profundidade máxima da cadeia de ejeção (A3). Renomear um dos dois na dissertação
  unificada.
  *Origem: divergencias Ponto 7.*

## 5. Melhorias no algoritmo

- [ ] **[MÉDIA] Tornar `percentual_elite` reativo** no construtivo `fo_elite` (hoje é valor
  fixo), aplicando a mesma lógica reativa da seleção de operadores.
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 1).*
- [ ] **[BAIXA] Reparos soft-específicos restantes:** `estabilidade_horario_repair` e
  `estabilidade_sala_repair` (peso 5 e/ou já parcialmente cobertos pelo estágio 2 do
  2-stage).
  *Origem: CONTINUACAO §5 item 1.*

## 6. Higiene / versionamento

- [ ] **[BAIXA] Remover `runner.py.bkp_*`** ainda rastreados no git (`git rm --cached`).
  *Origem: CONTINUACAO §(d).*
- [ ] **[BAIXA] Corrigir `scripts/gerar_pdf_alns.py`**, que ainda informa "17 destroy"
  (deveria ser 16; passada dedicada pendente).
  *Origem: CONTINUACAO §(d).*

---

### Concluídos recentemente (referência — não repetir)

- Reparos soft-específicos `janelas_professor_repair` e `optativas_turno_repair` (~01/07/2026).
- CSV de eficiência por reparo, espelho do de destrutivos (`reparos_stats.py`) (~01/07/2026).
- Suíte `pytest` em `tests/` (parser, modelo, regressão de FO, registro SOLVERS) (2026-07-15).
- Pseudocódigo A1: `pendentes`→`𝒰` e conjunto de operadores `A`→`𝒪` (2026-07-21) — falta só
  refletir no código (itens da seção 3 acima).
- Planilha Excel de ranking de operadores — feita e depois removida; fonte canônica agora são
  os CSVs em `outputs/analises/{destrutivos,reparos}/`.
