# Tabela-horário universitária

Artigo SBPO: ALNS com seleção reativa para UFES e ITC-2007 CB-CTT/UD2, com modelos
independentes. O projeto da dissertação PPGI/UFES também oferece BRKGA e MILP UFES
(CPLEX, HiGHS ou GLPK).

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

## Guias

- [Execução e testes](docs/EXECUCAO_WINDOWS.md).
- [Modelo UFES e ALNS](docs/MODELO_E_ALGORITMO.md).
- [Protocolo, revisão científica e pendências](docs/EXPERIMENTOS.md).
- [Parâmetros e domínios](docs/espaco_de_busca.md).
- [ITC-2007](docs/ITC2007.md).
- [BRKGA e MILP](docs/BRKGA_E_CPLEX.md).
- [Resultados: mínimo necessário](outputs/README.md).
- [Dados UFES](data/pacotes_instancias/README.md), [scripts](scripts/README.md),
  [testes](tests/README.md) e [referências](docs/referencias/README.md).
- [Decisões importantes](CHANGELOG.md).

A UFES usa quatro instâncias de treino e seis de teste reservado, com aprovações por hash
em [protocolo](config/ufes/protocolo.toml). A seleção de 740 iterações escolheu `r03_c374`
após 960 reavaliações; comparação temporal e ablação ainda precisam de execução científica.
Pilotos e campanhas usam a VIXNBK235659. A configuração principal do ALNS será sintonizada
por tempo; a sensibilidade de ruído, penalidade e 1480 iterações permanece no treino.
Não modificar código, dados ou dependências de uma campanha em execução.
