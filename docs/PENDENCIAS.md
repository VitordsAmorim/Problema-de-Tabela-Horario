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

## 0. Escopo da versão-base (decisão de 2026-08-13)

Fixado para evitar que as pendências abaixo sejam lidas como trabalho ativo:

- **Método único:** a versão-base roda **só** com `SELECAO_OPERADOR = "selecao_reativa"`.
  `roleta_pesos` e `uniforme` permanecem no código, mas **não são executados nem
  sintonizados**.
- **irace:** campanha de **um único modo**; `selecao_operador` está fora do espaço de busca.
- **Instâncias:** as 5 do COMP-UFES. **CC_20262 fica fora** do experimento enquanto a
  instância estiver em construção (ver `CC_20262_pendencias_ufes.md`).

## 1. Avaliação experimental

- [ ] ⏸️ **[ADIADO — 2026-08-13] Comparar os 3 modos de seleção de operadores**
  (`roleta_pesos` × `uniforme` × `selecao_reativa`) sob **mesmo tempo e mesma seed**, com
  **múltiplas sementes** e **testes estatísticos**, `uniforme` como baseline.
  **Fora do escopo atual** — protocolo, justificativa e passos de reativação preservados em
  [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md).
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 2); CONTINUACAO §5 item 4.*
- [ ] **[ALTA] Definir o orçamento de tempo oficial** (`tempo_max_s`) do experimento.
  O valor baixo em uso hoje é **provisório**, para validar o encanamento do irace. Na
  rodada completa ALG_20232 bateu o teto de 1200 s e ALG_20241 usou 740 s — a 300 s as
  duas são cortadas antes de convergir. Decidir **depois** de o irace estar validado,
  e usar o mesmo teto para todas as instâncias.
  *Origem: CONTINUACAO §0.1(b); decisão de escopo de 2026-08-13.*

## 2. Decisões metodológicas do algoritmo (definir e declarar na dissertação)

- [x] **[ALTA] Definir qual seleção é a "principal"** e qual `ALNS_VARIANTE` é a oficial.
  ✅ **DECIDIDO em 2026-08-12 (código) e 2026-08-13 (documentação).**
  **Seleção reativa de operadores** é o método da versão-base
  (`SELECAO_OPERADOR = "selecao_reativa"`); variante oficial `"proposto"`. O pseudocódigo
  A1 deixa de ser "um dos modos" e passa a ser *o* mecanismo do algoritmo. Documentação
  alinhada em `README.md`, `docs/alns.md`, `docs/CONTINUACAO_PROJETO.md`,
  `docs/roteiro_dissertacao.md`, `scripts/gerar_catalogo_alns.py` e
  `timetable/solver/selecao/__init__.py`.
  *Origem: divergencias, Ponto 2.*
- [ ] **[ALTA] Separar os dois esquemas de adaptação** na **redação**, sem misturar
  terminologia: (a) FO média por operador com `P_i = (1/M_i)^δ / Σ` (estilo GRASP
  reativo, A1) — **é o que está em uso**; (b) recompensa σ (`σ1`/`σ2`/`σ3`) + pesos por
  média móvel exponencial `ρ` (estilo Ropke/Kiefer, laço principal A2) — presente no
  código, **não usado** na versão-base. São mecanismos genuinamente distintos.
  *Qual está em uso já está decidido (item acima); resta escrever os dois separadamente
  no texto e alinhar o A2.*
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
- [x] **[MÉDIA] Padronizar o nome do reparo** ✅ **DECIDIDO em 2026-08-13 — e na direção
  oposta à que este item propunha.** O nome canônico é **EXPLOSÃO**, em código *e* texto;
  "cadeia de ejeção" deixa de ser o termo formal. O código já usava "explosão"
  (`explosao.py`, `PARAMETROS_EXPLOSAO`), então **nenhuma linha de código mudou** — quem se
  moveu foi o texto. Atualizados: título, resumo, palavras-chave, seção e caption do A3;
  resumo e palavras-chave da dissertação; A2; `README.md`; `docs/analises.md`;
  `CONTINUACAO_PROJETO.md`; `divergencias_codigo_vs_pseudocodigo.md`; comentário do
  `config.py`.
  **Exceções deliberadas** — o vínculo com a literatura é preservado em três pontos:
  (a) o *abstract* e as *keywords* em inglês do A3 e da dissertação mantêm
  "ejection chain(s)", que é o termo internacional; (b) a primeira menção no corpo do A3 e
  a definição na Seção de reparo trazem "denominação adotada neste trabalho para a
  *cadeia de ejeção* \citep{rego:98,glover:96}"; (c) as citações Glover (1996) e Rego (1998)
  permanecem intactas, inclusive no `.bib`.
  *Origem: divergencias Ponto 6.*
- [ ] **[BAIXA] Conferir o nome da variável do conjunto de operadores candidatos** na classe
  da seleção reativa (ex.: `operadores`/`operadores_candidatos`, alinhado a `𝒪`), sem
  reaproveitar o nome usado para as aulas removidas.
  *Origem: divergencias Ponto 9 (parte do código; pseudocódigo já feito).*

## 4. Consistência entre os pseudocódigos

- [x] **[BAIXA] Reheat:** ✅ **resolvido na reescrita do A2 (2026-08-12), verificado em
  2026-08-13.** O A1 omite o reheat de propósito e o A2 **não o executa**: lista-o entre as
  "features adaptativas de Kiefer et al. (2017) — todas desligadas na versão-base, por não
  constarem do pseudocódigo de referência", junto de cooling rate adaptativa, limite de
  destruição decrescente e penalidade adaptativa. Coerente com `reheat_ativo=False`.
  *Origem: divergencias Ponto 4.*
- [x] **[BAIXA] Tamanho da destruição `k`:** ✅ **resolvido na reescrita do A2 (2026-08-12),
  verificado em 2026-08-13.** O A2 usa
  `k ← min(|s|, max(k_min, ⌊|s|·λ⌉))` — a mesma fração arredondada do A1 e do código
  (`destroy_limit_decrescente=False`). O sorteio em `[k_min, n_max(i)]` não consta mais.
  *Origem: divergencias Ponto 5.*
- [x] **[BAIXA] Colisão do símbolo `δ`:** ✅ **resolvido em 2026-08-13.** `δ` fica exclusivo
  do **expoente de intensificação da seleção reativa** (A1/A2/A3) — preservado porque nomeia
  o parâmetro `selecao_reativa_delta` no código. A **profundidade da explosão** no A3
  passou a `d` (corrente) e `d_max` (limite). Na mesma passada, o fator proporcional da
  profundidade máxima deixou de ser `λ` (que já designa a fração de destruição do ALNS) e
  virou `φ`. Arquivo: `Artigo_SBPO2026_LaTeX/tabela_horario.tex`.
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

- [x] **[BAIXA] Remover `runner.py.bkp_*`** ✅ **já não há nada rastreado** (verificado em
  2026-08-13: `git ls-files | grep bkp` não retorna nada). Pendência fantasma — saíram do
  índice em algum commit anterior.
  *Origem: CONTINUACAO §(d).*
- [x] **[BAIXA] `scripts/gerar_pdf_alns.py`** ✅ **corrigido e aposentado em 2026-08-13.**
  A auditoria mostrou que o problema era muito maior que o "17": o PDF descrevia o algoritmo
  anterior a 12/08 (roleta ponderada, cinco mecanismos de Kiefer como ativos, 9 reparos no
  texto e 7 na tabela). Números corrigidos (16 destrutivos, 5 específicos, 11 reparos) e
  capa marcada como **documento congelado**; script movido para
  `legacy/gerar_pdf_alns/`, com README explicando o porquê e como reativar.
  *Origem: CONTINUACAO §(d).*
- [ ] **[MÉDIA] Aplicar a renormalização de fim de linha.** O `.gitattributes` **já existe**
  (criado em 2026-08-13, com `* text=auto`, `eol=lf` para `*.sh` e `target-runner`, e lista
  de binários). Falta rodar **na máquina do usuário**, em commit isolado:
  `git add --renormalize .` + commit. Sem esse passo o arquivo não tem efeito sobre o que
  já está no índice. Fazer antes de qualquer rodada experimental.
  *Origem: sessão de 2026-08-13.*

---

### Concluídos recentemente (referência — não repetir)

- Reparos soft-específicos `janelas_professor_repair` e `optativas_turno_repair` (~01/07/2026).
- CSV de eficiência por reparo, espelho do de destrutivos (`reparos_stats.py`) (~01/07/2026).
- Suíte `pytest` em `tests/` (parser, modelo, regressão de FO, registro SOLVERS) (2026-07-15).
- Pseudocódigo A1: `pendentes`→`𝒰` e conjunto de operadores `A`→`𝒪` (2026-07-21) — falta só
  refletir no código (itens da seção 3 acima).
- Planilha Excel de ranking de operadores — feita e depois removida; fonte canônica agora são
  os CSVs em `outputs/analises/{destrutivos,reparos}/`.
