# docs/historico/

Artefatos VENCIDOS do espaço de busca. Ficam aqui para reconstruir o que valia em
cada campanha, e **não** para consulta corrente.

## Fichas de parâmetros

| Arquivo | Descreve | Por que venceu |
|---|---|---|
| `parametros_espaco_busca_alns_proposto_20260901.xlsx` | 9 parâmetros, com `taxa_resfriamento` e `temperatura_minima` sintonizados e `selecao_reativa_delta` fixado | Decisão D9 (02/09/2026) trocou os dois primeiros por `razao_declinio`; `selecao_reativa_delta` entrou no espaço em 04/09/2026 |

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
verificador aponta qual documento ficou para trás.
