# docs/historico/

Artefatos VENCIDOS. Ficam aqui para reconstruir o que valia em cada campanha, e
**não** para consulta corrente.

Duas famílias moram aqui: fichas e figuras vencidas do espaço de busca (seções
abaixo) e **documentos aposentados**.

## Documentos aposentados

| Arquivo | Movido em | Por que saiu de `docs/` |
|---|---|---|
| `CONTINUACAO_PROJETO.md` | 09/09/2026 | Handoff escrito em julho de 2026. O próprio cabeçalho já avisava que as seções 0.1 em diante descrevem julho e não o estado atual, e quatro caminhos citados no corpo já não existem. Substituído, para consulta corrente, por `README.md`, `docs/EXECUCAO_WINDOWS.md` e `docs/PENDENCIAS.md`. |

## Fichas de parâmetros

| Arquivo | Descreve | Por que venceu |
|---|---|---|
| `parametros_espaco_busca_alns_proposto_20260901.xlsx` | 9 parâmetros, com `taxa_resfriamento` e `temperatura_minima` sintonizados e `selecao_reativa_delta` fixado | Decisão D9 (02/09/2026) trocou os dois primeiros por `razao_declinio`; `selecao_reativa_delta` entrou no espaço em 04/09/2026 |
| `parametros_espaco_busca_alns_proposto_20260908.xlsx` | 9 sintonizados e 51 no `PARAMETROS_ALNS`, exatamente o mesmo espaço da ficha corrente | **Venceu por regeneração, não por mudança de conteúdo.** Movida em 09/09/2026, quando `scripts/gerar_planilha_parametros.py` gerou a ficha de 09/09 e o `verificar_consistencia_docs.py` recusou as duas convivendo em `docs/`. Comparei as duas descompactando os `.xlsx`: diferem só no carimbo de geração, na data que aparece no cabeçalho de três abas e na linha de proveniência, que passou de `3b9fa77 mais alteracoes nao commitadas` para `cd65713 mais alteracoes nao commitadas`. Nenhum domínio, tipo ou classificação mudou |

## Figuras vencidas (`figuras_irace/`)

Movidas em 05/09/2026. Todas listam valores de parâmetros ou de orçamento que já não
valem: 9 parâmetros da configuração de 01/09, `iters = 100`, 1200 experimentos.

| Arquivo | O que traz de vencido |
|---|---|
| `anatomia_campanha_irace_20260901.pdf` | "9 parâmetros" de 01/09, "1200 exp.", cinco iterações do racing |
| `fig1_organizacao_arquivos.pdf` | "9 parâmetros, tipos e domínios", "1200 exp." |
| `fig2_ciclo_iteracoes.pdf` | "orçamento total: 1200 experimentos, repartido em 5 iterações" |
| `fig3_uma_avaliacao.pdf` | "iters = 100", "repassa os 9 switches", "100 iterações, o orçamento" |
| `matriz_do_racing_irace.pdf` | "100 iterações", "9 parâmetros · 1200 experimentos · configuração de 01/09/2026" |

**Não foram apagadas de propósito:** não existe gerador delas no repositório, então
apagar seria perda irreversível de trabalho manual. Ou se escreve o gerador, ou elas
seguem vencendo a cada mudança do espaço.

Continuam em `docs/figuras_irace/`, porque ilustram o **mecanismo** do irace e não
vencem: `fig4_racing_eliminacao.pdf`, `fig5_treino_teste.pdf` e
`custo_de_uma_configuracao_irace.pdf`. Elas caem na regra `*.pdf` do `.gitignore`;
para versioná-las, `git add -f`.

## Apagados em 05/09/2026

- `tuning/irace/PARAMETROS_IRACE.xlsx` (12/08, 13 parâmetros). A aba ALNS-SBPO era
  redundante com `tuning/irace/scenarios/_futuro/alns_sbpo/parameters.txt`, que é
  versionado e mais recente.
- `docs/irace_fluxograma_parametros_2026-08-25_v2.pdf` e `_v3.pdf` (13 parâmetros).
- `docs/irace_COMP-UFES_fluxograma_parametros.pdf` (13 parâmetros).

## Como não vencer de novo

A ficha corrente é `docs/parametros_espaco_busca_alns_proposto_<AAAAMMDD>.xlsx` mais
recente, **gerada** por `scripts/gerar_planilha_parametros.py`. Ela deixou de ser fonte
de verdade e passou a ser saída: o script lê `parameters.txt`, `default.txt`,
`scenario.txt` e `PARAMETROS_ALNS`, e aborta se a classificação não cobrir todas as
chaves do dicionário.

`scripts/verificar_consistencia_docs.py` fecha o outro lado: confere os números
declarados nos documentos contra o código, e roda como teste em
`tests/test_consistencia_docs.py`.

**Regra:** ao mudar o espaço de busca, rode os dois. O gerador regera a ficha, o
verificador aponta qual documento ficou para trás. E ao regerar a ficha, mova a
anterior para cá na mesma sessão: o verificador recusa duas em `docs/`, e foi
assim que a de 08/09 chegou aqui.

**Ressalva anotada em 09/09/2026.** A linha de proveniência que o gerador escreve
na ficha registra o commit mais "mais alteracoes nao commitadas". As três fichas
foram geradas de checkout sujo (`20260901` não verifiquei, `20260908` traz
`3b9fa77`, `20260909` traz `cd65713`). É o mesmo problema dos registros de
execução: o commit sozinho não identifica o código que gerou o artefato. Quem for
citar uma ficha na dissertação precisa dizer isso, ou regerá-la de um checkout
limpo.
