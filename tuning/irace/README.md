# Sintonia com irace

Para ITC-2007, consulte o [protocolo próprio](itc2007/README.md), com treino,
validação e avaliação final separados. Os cenários abaixo continuam exclusivos UFES.

O cenário UFES vigente é `alns_reativo_740_4inst`, com seleção reativa e dez parâmetros.
Orçamentos, blocos, paralelismo e rodadas estão no
[protocolo vigente](../../docs/EXPERIMENTOS.md#cenário-ufes-vigente).

- [Parâmetros, valores fixos e fundamentação](../../docs/espaco_de_busca.md).
- [Teste curto, pilotos, três rodadas e avaliação final](../../docs/EXPERIMENTOS.md).
- [Instalação e segundo computador](../../docs/EXECUCAO_WINDOWS.md).
- [Preservação, fechamento, retomada e transferência](../../outputs/README.md).

As fontes operacionais são `scenarios/alns_reativo_740_4inst/parameters.txt`, `default.txt`,
`scenario.txt` e `protocolo.toml`. Os cenários `alns_proposto` e `alns_reativo_740`
conservam configurações históricas, com suas listas de treino/teste.
**O protocolo UFES atual ainda não tem conjunto de teste reservado declarado.** Campanhas
anteriores conservam seus próprios fontes e planos; a reorganização não permite
retomá-las com o código atual em substituição ao snapshot original.

| Fluxo | Uso |
|---|---|
| `alns_reativo_740_4inst -Check` | Integração com o cenário vigente, sem racing |
| `smoke_toy` | Racing curto com ALNS real na Toy; utiliza os nove parâmetros históricos de `alns_proposto` |
| `alns_reativo_740_4inst` | Sintonia nas quatro instâncias de treino; avaliação final ainda não definida |
| `bin/piloto_parametros.py` | Avaliações pareadas de configurações ALNS; não executa racing |
| `bin/piloto_racing.ps1` | Runner sintético para estudar o racing; não executa ALNS |

Os comandos completos ficam no [guia de experimentos](../../docs/EXPERIMENTOS.md).
ALNS-SBPO foi removido; sua configuração anterior permanece no histórico Git.

Os avisos do target runner ficam na pasta indicada por `TT_IRACE_EXECDIR` nas campanhas.
Em chamadas diretas sem essa variável, usam a finalidade `diagnostico` dos
[slots de teste UFES/ALNS](../../outputs/README.md#testes), compartilhada com os demais
diagnósticos. A categoria identifica a execução, sem criar um slot separado.
