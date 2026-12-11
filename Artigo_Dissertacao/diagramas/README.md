# Diagramas do artigo e da dissertação

Cada desenho tem um arquivo-fonte TikZ (`.tex`), uma figura vetorial para o LaTeX
(`.pdf`) e uma imagem para abrir no navegador ou usar em apresentações (`.svg`).
A dissertação e a versão SBPO preservada incluem PDFs desta pasta. Para o manuscrito
do ICCSA, consultar as [orientações LNCS sobre figuras](../Artigo_ICCSA2027_AAMDA/README.md).

| Desenho | O que mostra | Imagem | Fonte |
|---|---|---|---|
| Métodos de solução | Uma iteração do ALNS e uma geração do BRKGA a partir de suas respectivas entradas | [SVG](fluxos_metodos.svg) | [TikZ](fluxos_metodos.tex) |
| ALNS temporal UFES | Produção da candidata, crédito, aceitação e preservação da melhor grade no prazo | [SVG](alns_ufes.svg) | [TikZ](alns_ufes.tex) |
| Movimento ALNS UFES | Horários e custos de três estados do exemplo de destruição e reparo usado nos dois textos | [SVG](movimento_alns.svg) | [TikZ](movimento_alns.tex) |
| Chaves do BRKGA | Escolha na mesma lista de alocações, com duas chaves ou uma chave compartilhada | [SVG](genes_brkga.svg) | [TikZ](genes_brkga.tex) |
| Sintonia histórica UFES | Corridas do irace e reavaliação das configurações a 740 iterações | [SVG](irace_ufes.svg) | [TikZ](irace_ufes.tex) |
| Orçamento temporal UFES | Etapas incluídas no tempo total de cada meta-heurística | [SVG](orcamento_temporal.svg) | [TikZ](orcamento_temporal.tex) |

## Gerar as figuras

Na raiz do repositório, com a `.venv` do projeto, pdfLaTeX (standalone, TikZ e Latin Modern)
e Poppler (`pdftocairo`) no PATH:

```powershell
.\.venv\Scripts\python.exe Artigo_Dissertacao/diagramas/gerar.py --svg
```

Para gerar só uma figura, acrescente o nome, por exemplo `--svg alns_ufes`.
Sem `--svg`, o gerador compila apenas os PDFs. O [preâmbulo](figura.tex)
define fontes, cores e setas. As larguras na figura de orçamento são esquemáticas.

As alocações e métricas do movimento vêm do
[exemplo validado](../Artigo_SBPO2026_LaTeX/figuras/metodo/exemplo_validado.json).
O [gerador do exemplo](../../scripts/analises/gerar_figuras_metodo_artigo.py)
reavalia os três estados com o avaliador UFES e atualiza também as duas cópias de
compatibilidade da versão SBPO em `Artigo_SBPO2026_LaTeX/figuras/metodo/`. Os números da figura de
chaves ilustram a decodificação. Os números do irace correspondem à seleção histórica
documentada no [capítulo de sintonia](../dissertacao_mestrado/capitulos/protocolo_sintonia.tex).

O arquivo `alns_ufes_revisao.snapshot.json` e suas exportações com o sufixo
`_revisao` preservam o desenho de revisão do tldraw que antecedeu a figura de publicação.
