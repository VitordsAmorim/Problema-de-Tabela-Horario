# Saídas preservadas

**Política vigente:** testes novos reutilizam `testes/<categoria>/atual/`.
Falhas mantêm a última saída válida e apenas uma pasta `falha/`. Pilotos relevantes
usam `pilotos/<nome>/` e campanhas nomeadas usam `campanhas/`, sem sobrescrita.
Comandos e limites em [armazenamento por finalidade](../docs/ARMAZENAMENTO_RESULTADOS.md).

Organização revista em 10/09/2026. Material auxiliar antigo foi transferido para
`to_delete/limpeza_outputs_20260910/`, sem exclusão definitiva. O manifesto nessa
pasta (`manifesto_concluido.json`) registra caminhos originais, destinos e hashes.
Foram retirados 24 itens (23 pastas e um arquivo): 13.328 arquivos e 336,95 MiB.
O conteúdo passou de 781,03 para 444,08 MiB. Oito testes de integração passaram.
Referências em documentos
históricos continuam identificando a localização original; para material retirado,
substitua o prefixo `outputs/` por `to_delete/limpeza_outputs_20260910/`.

## Trabalho atual

- `piloto_irace_740_20260910/`: plano congelado, fontes, iniciais e 120 resultados
  do piloto. O resumo estava completo na organização desta pasta. Preservado
  integralmente para a próxima análise e para cópia entre computadores.
- `construtivos_periodos_vagos_20260909/`: iniciais do protocolo vigente,
  referenciadas por `config/experimento.toml`.
- `campanhas/`: inclui o estudo fatorial planejado. Suas iniciais em
  `construtivos_avaliacao_20260909/` também foram preservadas.
- `execucoes/`, `solucoes/`, `comparacoes/`: registros e entregas de comparação,
  incluindo a referência UFES usada por scripts e testes.

## Rastreabilidade científica

Os estudos `estudo_20260908/`, `perfil_20260908/`, `transferencia_20260908/`,
`baseline_BRISINGR-20260908_032024/` e `ablacao_BRISINGR-20260908_114314/`
contêm evidências históricas, não arquivos descartáveis. Foram mantidos,
assim como suas iniciais ainda referenciadas, os baselines, `results/`, `arquivo/`
e as campanhas de `tuning/`. A métrica antiga não deve ser misturada à vigente.

As validações recentes de períodos vagos, contratos, avaliação incremental e
protocolo irace permanecem disponíveis. `avaliacao_manual_20260908_164123/`
foi conservada por conter artefatos próprios de avaliação.

Não apagar `fontes/` ou editar `plano.json` dentro do piloto: o executor confere
os hashes. Não recriar iniciais apenas para limpar pastas.

Mover para `to_delete/` reduz o conteúdo de `outputs/`, mas não libera espaço
no disco. A quarentena permanece disponível para recuperação conforme AGENTS.md.
