# `gerar_pdf_alns.py` — aposentado em 2026-08-13

Script que gerava `docs/guias/alns_kiefer_explicacao.pdf`, um documento didático
sobre o ALNS do projeto (operadores de destruição e reparo, mecanismos
adaptativos, parâmetros).

## Por que saiu de `scripts/`

O PDF tinha **tabelas escritas à mão**, sem nenhum vínculo com
`DESTROY_OPS_DISPONIVEIS`/`CATALOGO_REPAIR`. Dessincronizou em silêncio: em
13/08/2026 ele ainda descrevia o algoritmo **anterior** às decisões de 12/08 —

- seleção de operadores por **roleta ponderada** (hoje: seleção reativa);
- os **cinco mecanismos adaptativos de Kiefer** apresentados como ativos
  (hoje: todos desligados na versão-base);
- **9 reparos** no texto, 7 na tabela (hoje: 11, com 4 soft-específicos que o
  documento nunca conheceu);
- **17 destrutivos** no texto, 16 nas tabelas.

Mesma história da planilha de ranking de operadores, removida em 15/07/2026:
artefato que ninguém valida dessincroniza sozinho.

## O que foi corrigido antes de arquivar

Para o documento não ficar factualmente errado caso alguém o gere:

- contagens: 17 → **16** destrutivos; "específicos do projeto (6)" → **(5)**;
  "nove reparos" → **11**, explicitando que a tabela cobre só os 7 genéricos;
- capa com aviso de **documento congelado em 12/08/2026**, apontando
  `docs/alns.md` como fonte canônica;
- nota na seção de destruição avisando que a escolha do operador passou a ser
  feita pela seleção reativa.

**Não** foram reescritas as seções 1, 3 e 4 (prosa sobre roleta e mecanismos
adaptativos) — é isso que torna o documento obsoleto, e reescrevê-las era o
trabalho que motivou aposentá-lo.

## Fontes canônicas hoje

| Assunto | Onde |
|---|---|
| Mecânica do ALNS, parâmetros, modos de seleção | `docs/alns.md` |
| Catálogo de operadores (gerado do código) | `scripts/gerar_catalogo_alns.py` |
| Decisões e o porquê de cada uma | `CHANGELOG.md` |
| Pseudocódigos | `Artigo_Dissertacao/pseudocodigos/` |

## Como reativar

```bash
python legacy/gerar_pdf_alns/gerar_pdf_alns.py --sem-execucao \
       --saida docs/guias/alns_kiefer_explicacao.pdf
```

Depende só de `reportlab` quando usado com `--sem-execucao`. Sem essa flag, ele
importa `timetable.experiments.pipeline` e roda um ALNS de referência sobre
`data/instances/toy_UFES.ctt` para coletar métricas reais — nesse caso precisa do
pacote instalado (`pip install -e .`).

Antes de voltar a usá-lo em qualquer contexto oficial, reescreva as seções 1, 3
e 4 e faça as tabelas serem geradas a partir do código, não digitadas.
