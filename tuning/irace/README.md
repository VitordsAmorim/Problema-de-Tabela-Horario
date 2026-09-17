# Sintonia com irace

O cenário vigente é `alns_reativo_740`, com seleção reativa e dez parâmetros.
Não há parâmetros condicionais: as 10 declarações são exercitadas conforme os operadores escolhidos.
O cenário permite seis processos e 2400 avaliações; são aproximadamente
240 avaliações por parâmetro por divisão aritmética, sem garantia de suficiência.

- [Parâmetros, valores fixos e fundamentação](../../docs/espaco_de_busca.md).
- [Teste curto, pilotos, dez rodadas e avaliação final](../../docs/EXPERIMENTOS.md).
- [Instalação e segundo computador](../../docs/EXECUCAO_WINDOWS.md).
- [Preservação, fechamento, retomada e transferência](../../docs/ACERVO_RESULTADOS.md).

As fontes operacionais são `scenarios/alns_reativo_740/parameters.txt`, `default.txt`,
`scenario.txt` e `protocolo.toml`. O cenário `alns_proposto` conserva a configuração histórica.
O teste reservado não é consultado automaticamente pelo cenário atual. Campanhas
anteriores conservam seus próprios fontes e planos; a reorganização não permite
retomá-las com o código atual em substituição ao snapshot original.

| Fluxo | Uso |
|---|---|
| `alns_reativo_740 -Check` | Integração com o cenário vigente, sem racing |
| `smoke_toy` | Racing curto com ALNS real na Toy; utiliza os nove parâmetros históricos de `alns_proposto` |
| `alns_reativo_740` | Sintonia vigente de dez parâmetros, com treino e teste separados |
| `bin/piloto_parametros.py` | Avaliações pareadas de configurações ALNS; não executa racing |
| `bin/piloto_racing.ps1` | Runner sintético para estudar o racing; não executa ALNS |

Os comandos completos ficam no [guia de experimentos](../../docs/EXPERIMENTOS.md).
ALNS-SBPO foi removido; sua configuração anterior permanece no histórico Git.

Os avisos do target runner ficam na pasta indicada por `TT_IRACE_EXECDIR` nas campanhas.
Em chamadas diretas sem essa variável, ficam em
`outputs/testes/avisos_selecao_reativa/atual/` ou `outputs/testes/avisos_orcamento/atual/`.
Cada categoria conserva somente o último aviso concluído, usando o gerenciador de testes.
