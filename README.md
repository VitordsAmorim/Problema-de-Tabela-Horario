# Tabela-horário universitária: UFES e ITC-2007

Projeto de dissertação de mestrado da UFES. A implementação atual resolve o problema
UFES com quatro construtivos e ALNS com seleção reativa. Também avalia a grade
institucional projetada com a mesma função objetivo e exporta a comparação em Excel.

O repositório reúne os problemas e algoritmos, mantendo suas regras separadas.

| Recurso | UFES | ITC-2007 |
|---|---|---|
| Leitura, restrições e avaliação | Implementados | CB-CTT/UD2 validado contra o avaliador oficial |
| Construção inicial | Quatro métodos | Construtivo próprio com reparos e reinícios limitados |
| ALNS | Implementado e validado | Portfólio próprio CB-CTT/UD2, execução e sintonia piloto |
| BRKGA | Clássico, decodificador próprio | Clássico, decodificador CB-CTT/UD2 |
| CPLEX | MILP opcional; equivalência em casos pequenos, licença completa pendente | Fora do escopo previsto |
| Comparação institucional | Disponível, com as ressalvas da referência projetada | Não se aplica |

As 21 instâncias CB-CTT estão preservadas byte a byte. O ITC tem uma entrada própria
para ler, avaliar e construir iniciais; consulte o [guia ITC-2007](docs/ITC2007.md).
Os mecanismos comuns do ALNS foram extraídos com controle de solução, trajetória
e ordem dos sorteios UFES. `--problema itc` seleciona a adaptação ITC; omitir a opção
mantém o fluxo UFES. Novas estratégias e avaliação competitiva ficam para estudos próprios.
`--metodo brkga` seleciona o motor clássico de uma população, sem busca local.
Os decodificadores usam as restrições e avaliações canônicas de cada problema;
consulte [BRKGA: execução e protocolo](docs/BRKGA_E_CPLEX.md#brkga).
`--metodo cplex` seleciona o MILP UFES via DOcplex; consulte o
[guia CPLEX](docs/BRKGA_E_CPLEX.md#cplex-ufes), incluindo instalação opcional e limites da validação.

## Começar

1. Preparar o ambiente pelo [guia principal de execução](docs/EXECUCAO_WINDOWS.md).
2. Seguir o exemplo de [construção e ALNS](docs/EXECUCAO_WINDOWS.md#executar-a-cli)
   e [conferir a Toy](docs/EXECUCAO_WINDOWS.md#conferir-a-toy).
3. Consultar, exportar e preservar os resultados pelo
   [guia principal de armazenamento](outputs/README.md).

Esses dois guias concentram as instruções operacionais comuns. Os guias abaixo tratam
das regras de cada problema, das opções de cada método e dos protocolos experimentais.

## Organização

```text
timetable/
├── cli.py
├── core/                      # caminhos e envelope de resultado
├── problems/
│   ├── ufes/                  # modelo, parsing, domínios, restrições, FO e soluções
│   └── itc2007/cb_ctt/        # modelo, parser, avaliação e intercâmbio oficial
├── solver/
│   ├── construtivos/ufes/
│   ├── construtivos/itc2007/  # inicial CB-CTT independente
│   ├── alns/
│   │   ├── ufes/             # algoritmo, destrutivos e reparos UFES
│   │   ├── itc2007/          # estado incremental, operadores e busca CB-CTT
│   │   ├── selecao/          # seleção dos operadores
│   │   └── mecanismos.py    # SA, resfriamento, orçamento e incumbente
│   ├── brkga/                # motor clássico e decodificadores UFES/ITC
│   └── cplex/ufes/           # MILP UFES, dependências opcionais
├── experiments/              # execução, persistência e campanhas
└── visualization/            # relatórios e exportações
config/ufes/                  # execução e pesos operacionais
data/instances/               # entradas separadas por problema
data/pacotes_instancias/ufes/  # fontes e referências institucionais
scripts/                     # dados, experimentos, análises e manutenção
tests/                       # UFES, ITC, solvers, experimentos e fixtures
tuning/irace/                 # cenários e executores de sintonia
docs/                        # guias
Artigo_Dissertacao/           # textos, figuras e anotações acadêmicas
outputs/                     # testes, pilotos e campanhas
```

`alns/selecao/` escolhe operadores; não corresponde a um segundo problema.
O núcleo compartilhado permanece pequeno; os domínios, avaliações e operadores
continuam separados por problema.

## Guias

| Quero… | Onde consultar |
|---|---|
| Instalar, rodar a CLI e conferir a Toy | [Execução no Windows](docs/EXECUCAO_WINDOWS.md) |
| Entender restrições, FO, construtivos e ALNS UFES | [Modelo e algoritmo](docs/MODELO_E_ALGORITMO.md) |
| Entender os parâmetros da sintonia | [Espaço de busca](docs/espaco_de_busca.md) |
| Ver o estado, o protocolo, o irace e as decisões em aberto | [Experimentos](docs/EXPERIMENTOS.md) |
| Avaliar, construir ou rodar ALNS no ITC-2007 | [ITC-2007 / CB-CTT](docs/ITC2007.md) |
| Rodar BRKGA ou o MILP CPLEX | [Métodos de comparação](docs/BRKGA_E_CPLEX.md) |
| Saber onde ficam, como ler e como transferir resultados | [Outputs](outputs/README.md) |
| Consultar instâncias UFES, premissas e a grade oficial | [Dados UFES](data/pacotes_instancias/README.md) |
| Encontrar a bibliografia | [Referências](docs/referencias/README.md) |
| Encontrar um executor ou um cenário irace | [Scripts](scripts/README.md), [irace](tuning/irace/README.md) |

Fontes de verdade: `config/ufes/pesos_soft.toml` (pesos), `config/ufes/experimento.toml`
(execução), `tuning/irace/scenarios/alns_reativo_740_4inst/` (sintonia) e os manifestos de
cada experimento. Os guias descrevem o estado atual; ao mudar o comportamento, atualizar o
guia do assunto em vez de abrir relatório datado, e rodar
`scripts/manutencao/verificar_consistencia_docs.py`. Registros de migração, auditorias e
decisões antigas têm consulta própria em
[documentação histórica](outputs/README.md#documentação-histórica).
