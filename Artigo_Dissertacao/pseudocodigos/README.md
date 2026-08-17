# Pseudocódigos do projeto

Fonte única dos pseudocódigos do algoritmo. Consolidado em **2026-08-12**: até
então o pseudocódigo da seleção reativa vivia em
`docs/guias/selecao_reativa_operadores/`, separado dos demais.

## Índice

| Ref. | Arquivo | Escopo | Estado |
|---|---|---|---|
| **A1** | `pseudocodigo_selecao_reativa.tex` | ALNS com **seleção reativa de operadores** — Alg. 1 (laço) e Alg. 2 (`SelecaoReativa`) | ✅ **REFERÊNCIA.** Discutido com a orientação (jul/2026). O código foi alinhado a ele. |
| **A2** | `pseudocodigos_alns.tex` | ALNS geral — pipeline, laço, `SelecaoRoleta`, `AtualizaPesos`, seleção reativa | ✅ **reescrito em 12/08/2026** — verificado em 13/08: usa seleção reativa, `k` por fração arredondada e lista as features de Kiefer como desligadas |
| **A3** | `../Artigo_SBPO2026_LaTeX/tabela_horario.tex` | Artigo SBPO 2026 — construtivos, explosão, Tabu, ALNS | ⚠️ **congelado** — contém tabelas de resultados gerados pelo código anterior |

O **A3 não foi movido para cá**: os algoritmos fazem parte do texto do artigo e
não existem como documento separado.

## Conteúdo da pasta

```
Artigo_Dissertacao/pseudocodigos/
├── README.md                              ← este arquivo
├── pseudocodigo_selecao_reativa.tex/.pdf  ← A1 (referência)
├── pseudocodigos_alns.tex/.pdf            ← A2
├── anotacoes_reunioes/                    ← PDFs comentados pela orientação (por data)
└── build/                                 ← artefatos LaTeX dos dois documentos
```

## Estado de sincronia com o código

A conferência item a item está em **`docs/auditoria_pseudocodigos.md`**. Resumo:

| | Coerente com o código? | Ação pendente |
|---|---|---|
| A1 | ✅ sim | completar 3 lacunas: piso `k_min`, penalidade nas entradas, e a nota "Material relacionado" (aponta para `01_/02_/03_.md`, que **não existem**) |
| A2 | ❌ 8 contradições + 5 imprecisões | reescrever o conteúdo, preservando a estrutura do arquivo |
| A3 | ❌ | decidir: congelar como registro do submetido, ou reexecutar experimentos e atualizar texto + tabelas juntos |

As decisões que causaram a defasagem estão em
`docs/divergencias_codigo_vs_pseudocodigo.md` e no `CHANGELOG.md` (12/08/2026).

## Nota sobre pacotes LaTeX

⚠️ Os documentos **não usam o mesmo pacote**:

- **A1** → `algorithm2e` (comentários laterais com `▷`, numeração de linhas)
- **A2 e A3** → `algorithm` + `algpseudocode`

A sintaxe é incompatível — não dá para copiar trechos entre eles. A
padronização ficou **adiada por decisão** (12/08/2026); até lá, cada documento
mantém seu pacote.

## Como compilar

```bash
cd Artigo_Dissertacao/pseudocodigos
pdflatex -output-directory=build pseudocodigo_selecao_reativa.tex   # duas vezes
pdflatex -output-directory=build pseudocodigos_alns.tex            # duas vezes
```

Os PDFs de consulta ficam na raiz da pasta; `build/` guarda os intermediários.

## Material relacionado

- `docs/guias/selecao_reativa_operadores.md` — guia didático do mecanismo
  (origem, mecânica, uso no projeto). Aponta para o A1 nesta pasta.
- `docs/auditoria_pseudocodigos.md` — conferência pseudocódigos × código.
- `docs/divergencias_codigo_vs_pseudocodigo.md` — decisões item a item.
- `docs/divergencias_pseudocodigos.md` — divergências entre A1/A2/A3 (arquivo
  marcado como deletado no working tree; pontos P6, P7 e P9 ainda abertos).
