# Pseudocódigos do projeto

Esta pasta preserva os fontes LaTeX dos pseudocódigos e anotações da orientação.
A descrição operacional atual está em [Modelo e algoritmo](../../docs/MODELO_E_ALGORITMO.md).

| Arquivo | Conteúdo |
|---|---|
| `pseudocodigo_selecao_reativa.tex` | Laço ALNS e seleção reativa discutidos com a orientação |
| `pseudocodigos_alns.tex` | Pipeline e mecanismos do ALNS, incluindo material histórico |
| `anotacoes_reunioes/` | PDFs comentados pela orientação |

Os algoritmos do artigo permanecem em `../Artigo_SBPO2026_LaTeX/tabela_horario.tex`.
Não presumir sincronização integral de um PDF antigo com o código atual. Ao revisar o texto,
conferir os contratos de fixações, períodos vagos, pontuação transitória, pedido de destruição
por fração e atualização por segmento. Resultados históricos devem manter sua procedência.
Esta consolidação documental não alterou os fontes LaTeX nem recompilou os PDFs.

## Compilação

O documento da seleção reativa usa `algorithm2e`; o documento geral usa
`algorithm` e `algpseudocode`. As sintaxes não são intercambiáveis.

Na pasta `Artigo_Dissertacao/pseudocodigos`, com LaTeX instalado e `build` existente:

```powershell
pdflatex -output-directory=build pseudocodigo_selecao_reativa.tex
pdflatex -output-directory=build pseudocodigo_selecao_reativa.tex
pdflatex -output-directory=build pseudocodigos_alns.tex
pdflatex -output-directory=build pseudocodigos_alns.tex
```

Os novos PDFs ficam em `build`; conferir antes de substituir cópias de consulta.
Os relatórios antigos de auditoria podem ser recuperados no Git. Para consultar a
fundamentação vigente, ver [parâmetros](../../docs/espaco_de_busca.md) e
[protocolo experimental](../../docs/EXPERIMENTOS.md).
