# Sintonia com irace

Novo espaço temporal UFES: `comparacao/alns_ufes_11_parameters.txt`, com onze
parâmetros conjuntos, todos os reais em escala linear. A referência exploratória
está em `comparacao/alns_ufes_11_referencia.json`; o plano-base para piloto está em
`config/ufes/alns_irace_11.json`, na raiz do repositório. O executor temporal
`timetable.experiments.comparacao.cli` usa iniciais compatíveis e planos com B,
horizonte e orçamento calibrados na máquina da campanha.
A sequência VIX de cinco dias concluiu essas etapas e a seleção ALNS a 180 s nas seis
instâncias de treino. [Protocolo e estado por método](../../docs/EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix).

Cenário de reprodução UFES: `alns_reativo_740_4inst`, seleção reativa e dez parâmetros.
`parameters.txt`, `default.txt`, `scenario.txt` e `protocolo.toml` são as fontes.
Esse cenário histórico usa quatro das seis instâncias de treino. Outras seis são reservadas para teste.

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
Não altera a reprodução de dez parâmetros nem a sintonia conjunta `alns_ufes_11`,
e não substitui a ablação. No CSV de elites, `NA` representa
somente parâmetros inativos. Qualquer redução do treino exige amostra e justificativa no plano.
