# Sintonia com irace

Para ITC-2007, consulte o [protocolo próprio](itc2007/README.md), com treino,
validação e avaliação final separados. Os cenários abaixo continuam exclusivos UFES.

O cenário UFES vigente é `alns_reativo_740_4inst`, com seleção reativa e dez parâmetros.
Usa 740 iterações e B=80–140 por custo local. `alns_reativo_1480` permanece disponível
explicitamente para o futuro, com 1480 iterações e B=80–290.
Não há parâmetros condicionais: as 10 declarações são exercitadas conforme os operadores escolhidos.
O cenário permite seis processos e 10000 avaliações; são aproximadamente
1000 avaliações por parâmetro por divisão aritmética, sem garantia de suficiência.
O plano tem três rodadas, reserva de 3000 avaliações para seleção e reavaliação
das elites com 15 sementes por instância. O treino usa seis blocos das quatro
instâncias ALG/VIX de 2023/2 e 2024/1; `blockSize=4`, `firstTest=3`, `mu=12`.
Validar esses valores no piloto antes da campanha completa.

- [Parâmetros, valores fixos e fundamentação](../../docs/espaco_de_busca.md).
- [Teste curto, pilotos, três rodadas e avaliação final](../../docs/EXPERIMENTOS.md).
- [Instalação e segundo computador](../../docs/EXECUCAO_WINDOWS.md).
- [Preservação, fechamento, retomada e transferência](../../docs/ACERVO_RESULTADOS.md).

As fontes operacionais são `scenarios/alns_reativo_740_4inst/parameters.txt`, `default.txt`,
`scenario.txt` e `protocolo.toml`. Os cenários `alns_proposto` e `alns_reativo_740`
conservam configurações anteriores, com suas listas de treino/teste.
O teste reservado não é consultado automaticamente pelo cenário atual. Campanhas
anteriores conservam seus próprios fontes e planos; a reorganização não permite
retomá-las com o código atual em substituição ao snapshot original.

| Fluxo | Uso |
|---|---|
| `alns_reativo_740_4inst -Check` | Integração com o cenário vigente, sem racing |
| `smoke_toy` | Racing curto com ALNS real na Toy; utiliza os nove parâmetros históricos de `alns_proposto` |
| `alns_reativo_740_4inst` | Sintonia de dez parâmetros em quatro instâncias; teste reservado separado |
| `bin/piloto_parametros.py` | Avaliações pareadas de configurações ALNS; não executa racing |
| `bin/piloto_racing.ps1` | Runner sintético para estudar o racing; não executa ALNS |

Os comandos completos ficam no [guia de experimentos](../../docs/EXPERIMENTOS.md).
ALNS-SBPO foi removido; sua configuração anterior permanece no histórico Git.

Os avisos do target runner ficam na pasta indicada por `TT_IRACE_EXECDIR` nas campanhas.
Em chamadas diretas sem essa variável, ficam em
`outputs/ufes/alns/testes/diagnostico/atual/` (slot substituível).
Cada categoria conserva somente o último aviso concluído, usando o gerenciador de testes.
