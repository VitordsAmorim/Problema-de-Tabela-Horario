# Tabela-horário universitária

Artigo SBPO: ALNS com seleção reativa para UFES e ITC-2007 CB-CTT/UD2, com modelos
independentes, e resultados exploratórios do BRKGA UFES. O projeto da dissertação
PPGI/UFES também oferece MILP (CPLEX, HiGHS ou GLPK).

Entrada: `python -m timetable.cli --problema ufes|itc --metodo alns|brkga|milp`.
ALNS exige inicial salva e validada. Ambiente experimental: Python 3.11.9 na `.venv`,
`requirements-lock.txt` e `PYTHONHASHSEED=0`; sintonia: R 4.6.1 e irace 4.4.3.

## Organização

| Pasta | Conteúdo |
|---|---|
| `timetable/problems/` | Modelos e avaliadores separados UFES/ITC |
| `timetable/solver/` | Construtivos, ALNS, BRKGA e MILP |
| `timetable/experiments/` | Protocolos, execução e registros canônicos |
| `config/`, `data/` | Parâmetros, entradas e fontes institucionais |
| `tuning/irace/` | Espaços de busca e executores |
| `scripts/`, `tests/` | Ferramentas e validação |
| `Artigo_Dissertacao/` | Textos acadêmicos e pseudocódigos |
| `outputs/` | Iniciais e resultados científicos |

Na UFES, a CLI interpreta os argumentos e delega a execução a
[`experiments/execucao_ufes.py`](timetable/experiments/execucao_ufes.py).
A projeção da grade de referência pertence ao domínio UFES. A consulta aos resultados
salvos e a montagem do relatório ficam em
[`experiments/referencia_ufes/`](timetable/experiments/referencia_ufes/).

## Guias

- [Execução e testes](docs/EXECUCAO_WINDOWS.md).
- [Modelo UFES e ALNS](docs/MODELO_E_ALGORITMO.md).
- [Protocolo e revisão científica](docs/EXPERIMENTOS.md).
- [Registro central de pendências](docs/PENDENCIAS.md).
- [Parâmetros e domínios](docs/espaco_de_busca.md).
- [ITC-2007](docs/ITC2007.md).
- [BRKGA e MILP](docs/BRKGA_E_CPLEX.md).
- [Resultados: mínimo necessário](outputs/README.md).
- [Dados UFES](data/pacotes_instancias/README.md), [scripts](scripts/README.md),
  [testes](tests/README.md) e [referências](docs/referencias/README.md).
- [Decisões importantes](CHANGELOG.md).

A UFES tem doze instâncias reais: seis de treino e seis de teste, com três de Alegre
e três de Vitória em cada grupo, conforme o [protocolo](config/ufes/protocolo.toml).
ALG_20251 e VIX_20251 integram o treino; ALG_20252 integra o teste das próximas campanhas.
A participação anterior de ALG_20252 na sintonia ALNS permanece registrada: a divisão
atual não torna seu teste independente dessa seleção. A auditoria das demais exposições
permanece pendente, com baixa prioridade operacional.
As duas ALG de 2025 têm grades completas revalidadas pelo avaliador canônico;
caracterização e evidências em [dados UFES](data/pacotes_instancias/README.md).

O espaço temporal ALNS `alns_ufes_11` explora 11 parâmetros conjuntamente, com reais
em escala linear e temperaturas inicial e mínima absolutas. Na VIXNBK235659, a sequência
de cinco dias por método preparou as iniciais e calibrou seu conjunto de seis instâncias,
que incluía ALG_20252. Esse conjunto permanece identificado nos registros preservados.
Após duas rodadas do irace, o ALNS selecionou `r02_elite004` em 330 reavaliações
factíveis a 180 s. O BRKGA de duas chaves concluiu a calibração e foi interrompido
na primeira rodada. A nova sintonia usa uma chave por aula, treino com três instâncias
de cada campus e calibração própria, em pastas com sufixo `_treino_3x3`.
[Execução na VIX](docs/EXECUCAO_WINDOWS.md#nova-sintonia-brkga-com-uma-chave-na-vix).
`r03_c374`, escolhida em 960 reavaliações a 740 iterações, é referência histórica;
a [consulta em Excel](docs/EXPERIMENTOS.md#consulta-visual-ufes-em-excel) usa essa configuração
somente para inspeção. Comparação temporal e ablação científicas continuam pendentes.
As próximas campanhas usam a VIX, 20 sementes por instância, 180 s totais, uma thread
e execução sequencial. A ablação é opcional de baixa prioridade e a comparação entre
genes fica para trabalho posterior. As duas rodadas ALNS já estão concluídas; não
há exigência de um terceiro irace agora. Prioridades e entregas permanecem no
[registro de pendências](docs/PENDENCIAS.md#prioridades-e-decisões-para-as-próximas-campanhas).

O [estudo dos construtivos](docs/EXPERIMENTOS.md#estudo-dos-construtivos-ufes) usa 100 sementes
compartilhadas no treino; a [comparação de chaves BRKGA](docs/BRKGA_E_CPLEX.md#comparação-ufes-de-uma-ou-duas-chaves-por-aula)
tem perfis separados para Brisingr e VIXNBK235659. A
[referência Manual](outputs/ufes/referencia_ufes/README.md) está calculada para as seis VIX
atuais; compará-la com ALNS exige resultados com os mesmos hashes de entrada e pesos.
Não modificar código, dados ou dependências de uma campanha em execução.
