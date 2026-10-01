# Sintonia com irace

Cenário UFES: `alns_reativo_740_4inst`, seleção reativa e dez parâmetros.
`parameters.txt`, `default.txt`, `scenario.txt` e `protocolo.toml` são as fontes.
As quatro congeladas são treino; seis instâncias UFES estão reservadas para teste.

- [Protocolo e comandos](../../docs/EXPERIMENTOS.md).
- [Domínios e valores fixos](../../docs/espaco_de_busca.md).
- [Ambiente](../../docs/EXECUCAO_WINDOWS.md).
- [Resultados compactos](../../outputs/README.md).
- [ITC independente](itc2007/README.md).

`-Check` confere integração; `smoke_toy` usa os nove parâmetros de `alns_proposto`.
`alns_reativo_740` atende registros preservados; `alns_reativo_1480` exige escolha
explícita de outro horizonte. Não retomar campanhas com revisão diferente.
`piloto_parametros.py` mede configurações; `piloto_racing.ps1` usa runner sintético.
Avisos ficam em `TT_IRACE_EXECDIR` ou no slot de diagnóstico quando fora de campanha.

O espaço opcional `comparacao/alns_ufes_selecao_parameters.txt` escolhe uniforme ou
reativa; δ e B são condicionais da reativa. Ativar com `modelo --espaco-parametros
alns_ufes_selecao`, somente no ALNS UFES. São 11 declarações, nove ativas na uniforme.
Não altera o cenário vigente nem substitui a ablação. No CSV de elites, `NA` representa
somente parâmetros inativos. Qualquer redução do treino exige amostra e justificativa no plano.
