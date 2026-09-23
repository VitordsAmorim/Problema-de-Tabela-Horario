# Resultados e áreas de execução

A organização distingue problema, algoritmo, conclusão e finalidade do protocolo.
As pastas são criadas sob demanda. O [CPLEX UFES](../docs/CPLEX_UFES.md) usa
a mesma coleção SQLite, com status, limites e gaps próprios.
O ITC usa `itc/iniciais/`, `itc/alns/` e `itc/brkga/`; consulte o
[guia ITC](../docs/ITC2007.md) e o [guia BRKGA](../docs/BRKGA.md).

```text
outputs/
  indice.csv  # opcional; gerado apenas sob demanda
  ufes/
    iniciais/<conjunto>/construtivos/  # conjunto compartilhado
    alns/
      completas/<finalidade>/<campanha>/
      parciais/<finalidade>/<campanha>/
      em_andamento/<finalidade>/<campanha>/
      testes/<finalidade>/{atual,falha,em_execucao}/
    brkga/   # mesmas áreas; motor clássico
    cplex/   # mesmas áreas; MILP opcional UFES
  itc/
    iniciais/
    alns/    # completas, parciais, em_andamento e testes
    brkga/   # mesmas áreas; motor clássico
```

Pastas dos problemas: `ufes` e `itc`; o identificador técnico `itc2007_cbctt` continua
aceito, sem alterar metadados científicos. Algoritmos previstos: UFES com ALNS, BRKGA e
CPLEX; ITC com ALNS e BRKGA. Construções isoladas ficam em
`iniciais/<estado>/construcao/<campanha>`;
seus testes ficam em `iniciais/testes/<finalidade>`. Iniciais compartilhadas ficam no
nível do problema. Novas campanhas guardam somente referências com hash às iniciais;
as cópias de campanhas históricas permanecem legíveis.
Campanhas usam `sintonia`, `sensibilidade`, `desempenho`, `diagnostico`,
`construcao`, `pilotos` ou `avaliacao_final` como finalidade. As 11 execuções BRKGA
de 22/09/2026 foram classificadas como pilotos no inventário, sem editar seus
catálogos congelados.
Testes têm somente três finalidades: `sanidade`, `desempenho` e `diagnostico`.
Um novo rótulo de teste não cria outra coleção permanente.

## O que consultar

| Arquivo | Para que serve |
|---|---|
| `indice.csv` | Catálogo opcional, gerado sob demanda: caminho, propósito, previstas, concluídas, válidas, tamanho. |
| `catalogo.json` | Matriz planejada antes das execuções; não é inferida dos arquivos encontrados. |
| `estado.json` | Progresso e conclusão; factibilidade é registrada separadamente. |
| `manifesto.json` / `plano.json` | Código, ambiente, entradas, pesos, sementes e protocolo verificáveis. |
| `resultados/colecao.sqlite3` | Todas as execuções, grades, configurações e detalhes dos campeões. Nos estudos fica em `outputs/execucoes/`. |
| `construtivos/manifesto.json` | Identidades e hashes das iniciais compartilhadas. |
| `registros.jsonl.gz` e `_compartilhados/` | Formato V2 histórico, ainda legível sem conversão. |
| `derivadas/` | Excel, figuras e análises solicitadas; não gerados a cada execução. |

Novas execuções não criam JSONs individuais nem ponteiros. O identificador lógico
`<coleção>/<instância>/<run_id>.json` continua aceito pelo leitor, mesmo sem arquivo físico.
`listar_registros` enumera esses identificadores. Os JSONs pequenos do acervo V2 podem
ser ponteiros; não devem ser copiados isoladamente.
Leia com `timetable.experiments.registros.ler_registro` ou
`scripts/analises/consultar_resultado.py`, não diretamente com `json.loads`.
O perfil padrão conserva os resultados de todas as sementes e as grades finais mínimas;
`--perfil-saida diagnostico` da CLI conserva também a trajetória integral.

No irace, cada tentativa guarda `resultados.jsonl.gz`, configurações deduplicadas e apenas
a melhor grade original elegível por instância em `solucoes.json`. Não são grades de todas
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
Os arquivos históricos remanescentes conservam os bytes; derivados continuam ignorados.
Em 19/09, a exclusão dos ZIPs de outputs foi autorizada pelo usuário, inclusive
`fontes.zip` da VIX. O [inventário da remoção](../docs/REGISTRO_REMOCAO_ZIPS_20260919.json)
registra os arquivos retirados. Os manifestos antigos não foram reescritos: seu inventário
é histórico, e o hash de um ZIP ausente não é apresentado como verificado.
Nenhum commit ou push é feito automaticamente. `arquivo/` permanece disponível para
fechamento explícito em ZIP. O resumo fica dentro do ZIP em `_acervo/resumo.csv`;
`results/` só é criado por publicação manual via `scripts/manutencao/acervo.py`.

Para gerar o índice sob demanda: `python scripts/manutencao/organizar_outputs.py --indice`.
Encerrar, reabrir ou migrar campanhas não gera esse arquivo automaticamente.
O layout vigente desde 22/09/2026 acrescenta a finalidade após o estado. O inventário
`migracao_finalidades_20260922.json` registrou os movimentos e hashes, mas foi removido
por decisão do autor após a reorganização; aliases continuam resolvendo os caminhos anteriores.
Para planejar essa migração em outra cópia, usar
`python scripts/manutencao/organizar_outputs.py --por-finalidade`; após conferir os
processos, acrescentar `--executar --processos-conferidos`.
Em 18/09/2026, a hierarquia passou a problema → método → estado → campanha.
Os 740 arquivos existentes foram movidos sem alteração de conteúdo. O inventário
`migracao_layout_20260918.json` foi removido por decisão do autor. Caminhos antigos
são aceitos pelos leitores do catálogo;
os registros de 17/09 acima descrevem a organização daquela data.
Para planejar em outra cópia: `python scripts/manutencao/organizar_outputs.py --por-problema`.
Após conferir ausência de experimentos ativos, acrescentar `--executar --processos-conferidos`.
Detalhes: [acervo](../docs/ACERVO_RESULTADOS.md), [formato](../docs/OUTPUTS_COMPACTOS.md)
e [execução dos experimentos](../docs/EXPERIMENTOS.md).
