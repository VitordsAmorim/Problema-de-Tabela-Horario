# Resultados e áreas de execução

A organização distingue problema, algoritmo, propósito e conclusão do protocolo.
As pastas são criadas sob demanda; BRKGA, CPLEX e ITC ainda não têm solver ativo.

```text
outputs/
  indice.csv
  iniciais/ufes/<conjunto>/construtivos/
  completas/<problema>/<algoritmo>/<campanha>/
  parciais/<problema>/<algoritmo>/<campanha>/
  em_andamento/<problema>/<algoritmo>/<campanha>/
  testes/<problema>/<algoritmo>/<finalidade>/{atual,falha,em_execucao}/
```

Problemas: `ufes` e `itc2007_cbctt`. Algoritmos previstos: UFES com ALNS, BRKGA e
CPLEX; ITC com ALNS e BRKGA. Construtivos têm área própria quando executados isoladamente.
Testes têm somente três finalidades: `sanidade`, `desempenho` e `diagnostico`.
Um novo rótulo de teste não cria outra coleção permanente.

## O que consultar

| Arquivo | Para que serve |
|---|---|
| `indice.csv` | Catálogo regenerável: caminho, propósito, previstas, concluídas, válidas, tamanho. |
| `catalogo.json` | Matriz planejada antes das execuções; não é inferida dos arquivos encontrados. |
| `estado.json` | Progresso e conclusão; factibilidade é registrada separadamente. |
| `manifesto.json` / `plano.json` | Código, ambiente, entradas, pesos, sementes e protocolo verificáveis. |
| `resultados.csv` | Resumo de todas as execuções ALNS: FO, componentes, penalidades, orçamento e tempos. |
| `registros.jsonl.gz` e `_compartilhados/` | Registros compactos e grades finais; não separar ao copiar. |
| `_melhores/` | Detalhes dos campeões elegíveis de cada grupo comparável. |
| `derivadas/` | Excel, figuras e análises solicitadas; não gerados a cada execução. |

Um JSON pequeno por execução pode ser apenas um ponteiro para a coleção comprimida.
Leia com `timetable.experiments.registros.ler_registro` ou
`scripts/analises/consultar_resultado.py`, não diretamente com `json.loads`.
O perfil padrão conserva os resultados de todas as sementes e as grades finais mínimas;
`--perfil-saida diagnostico` da CLI conserva também a trajetória integral.

No irace, cada tentativa guarda `resultados.jsonl.gz`, configurações deduplicadas e apenas
a melhor grade original elegível por instância em `melhores/`. Não são grades de todas
as avaliações do racing. `irace.Rdata` continua preservado. A avaliação final oficial
mantém a grade de cada execução. Sintonia não equivale à avaliação final.

## Conclusão e retenção

Completa significa matriz declarada cumprida e validada: um protocolo de dez rodadas
só termina com as dez válidas. Não significa ótimo, factível nem avaliação final.
Parciais guardam propósito e motivo; não são apagadas automaticamente. Ensaios de teste
substituem somente seu slot identificado, conservando a última conclusão e uma falha.
Logs do gerenciador de testes são limitados a 1 MiB, e fixtures pytest ficam temporárias.

A migração de 17/09/2026 preservou os 486 arquivos originais por SHA-256:
VIX em `completas/ufes/alns/irace_final_vix_01`; `irace_oficial_2400` em `parciais`;
iniciais de produção em `iniciais/ufes/iniciais_producao_20260909`; análises VIX em
`derivadas/`. O inventário está em `migracao_layout_20260917.json`.
Manifestos, fontes e iniciais antigos não foram convertidos ao formato novo.
A campanha parcial tem uma rodada encerrada (com seis avisos de orçamento) e outra
sem encerramento registrado; não contém duas rodadas concluídas.

Somente as iniciais de produção e a campanha VIX nominal continuam autorizadas no Git.
Os 209 arquivos originais VIX conservam os bytes; derivados continuam ignorados.
Nenhum commit ou push é feito automaticamente. `arquivo/` e `results/` permanecem
interfaces de compatibilidade para pacotes ZIP e publicações explicitamente selecionadas,
não destinos padrão de novas execuções.

Para reconstruir o índice: `python scripts/manutencao/organizar_outputs.py --indice`.
Detalhes: [acervo](../docs/ACERVO_RESULTADOS.md), [formato](../docs/OUTPUTS_COMPACTOS.md)
e [execução dos experimentos](../docs/EXPERIMENTOS.md).
