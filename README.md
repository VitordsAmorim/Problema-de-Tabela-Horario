# Tabela-horário universitária: UFES e ITC-2007

Projeto de dissertação de mestrado (PPGI/UFES) e artigo SBPO. Resolve o problema de
tabela-horário da UFES com quatro construtivos e ALNS com seleção reativa, trata o
ITC-2007 CB-CTT/UD2 como problema separado e oferece BRKGA e MILP CPLEX como métodos
de comparação. As regras de cada problema ficam isoladas; só os mecanismos genéricos do
ALNS (aceitação SA, resfriamento, orçamento, incumbente) são compartilhados.

| Recurso | UFES | ITC-2007 |
|---|---|---|
| Leitura, restrições e avaliação | Implementados | CB-CTT/UD2, validado contra o avaliador oficial |
| Construção inicial | Quatro métodos | Construtivo próprio com ejeções e reinícios limitados |
| ALNS | Implementado, protegido por regressão congelada | Portfólio próprio; sintonia apenas piloto |
| BRKGA | Clássico, decodificador próprio | Clássico, decodificador próprio |
| CPLEX | MILP opcional; resolução das instâncias reais exige licença completa | Fora do escopo |
| Comparação com a grade institucional | Disponível (referência projetada) | Não se aplica |

A CLI única é `python -m timetable.cli`: `--problema ufes|itc` (padrão `ufes`),
`--metodo alns|brkga|cplex` (padrão `alns`) e `--etapa construir|alns`.

## Começar

1. Preparar o ambiente e rodar a Toy: [execução no Windows](docs/EXECUCAO_WINDOWS.md).
2. Consultar e preservar resultados: [outputs](outputs/README.md).
3. Antes de qualquer campanha: [protocolo experimental](docs/EXPERIMENTOS.md).

## Organização

```text
timetable/
├── cli.py                      # entrada única
├── core/                       # caminhos e envelope de resultado
├── problems/
│   ├── ufes/                   # modelo, parsing, domínios, restrições, FO e solução
│   └── itc2007/cb_ctt/         # modelo, parser, avaliação e formato oficial
├── solver/
│   ├── construtivos/{ufes,itc2007}/
│   ├── alns/
│   │   ├── ufes/               # busca, destrutivos e reparos UFES
│   │   ├── itc2007/            # estado incremental, operadores e busca CB-CTT
│   │   ├── selecao/            # seleção reativa dos operadores
│   │   └── mecanismos.py       # SA, resfriamento, orçamento e incumbente
│   ├── brkga/                  # motor e decodificadores UFES/ITC
│   └── cplex/ufes/             # MILP UFES, dependência opcional
├── experiments/                # execução, iniciais, persistência e campanhas
└── visualization/              # Excel e relatórios
config/{ufes,itc2007/cb_ctt}/   # execução, pesos e protocolos
data/instances/                 # entradas por problema (bytes preservados)
data/pacotes_instancias/ufes/   # fontes e referências institucionais
scripts/                        # dados, experimentos, análises e manutenção
tests/                          # rapido, integracao e regressao
tuning/irace/                   # cenários e executores de sintonia
docs/                           # guias
Artigo_Dissertacao/             # artigo, dissertação e pseudocódigos
outputs/                        # testes, campanhas e acervo
```

## Guias

| Quero… | Onde consultar |
|---|---|
| Instalar, rodar a CLI, conferir a Toy e testar | [Execução no Windows](docs/EXECUCAO_WINDOWS.md) |
| Entender restrições, FO, construtivos e ALNS UFES | [Modelo e algoritmo](docs/MODELO_E_ALGORITMO.md) |
| Entender os parâmetros sintonizados e fixos | [Espaço de busca](docs/espaco_de_busca.md) |
| Ver estado, protocolo, irace e decisões em aberto | [Experimentos](docs/EXPERIMENTOS.md) |
| Avaliar, construir ou rodar ALNS no ITC-2007 | [ITC-2007 / CB-CTT](docs/ITC2007.md) |
| Rodar BRKGA ou o MILP CPLEX | [Métodos de comparação](docs/BRKGA_E_CPLEX.md) |
| Localizar, ler, exportar e arquivar resultados | [Outputs](outputs/README.md) |
| Consultar instâncias UFES e pendências institucionais | [Dados UFES](data/pacotes_instancias/README.md) |
| Encontrar a bibliografia | [Referências](docs/referencias/README.md) |
| Encontrar um executor ou um cenário irace | [Scripts](scripts/README.md), [irace](tuning/irace/README.md) |
| Regras para agentes de código | [AGENTS.md](AGENTS.md) |

Fontes de verdade: `config/ufes/pesos_soft.toml` (pesos), `config/ufes/experimento.toml`
(execução), `tuning/irace/scenarios/alns_reativo_740_4inst/` (sintonia UFES),
`config/itc2007/cb_ctt/protocolo.toml` (ITC) e o manifesto de cada campanha.

Os guias descrevem apenas o estado atual. Ao mudar o comportamento, atualizar o guia do
assunto (sem abrir relatório datado nem documento paralelo) e rodar
`scripts/manutencao/verificar_consistencia_docs.py`. O histórico de decisões e de documentos
retirados fica no Git.
