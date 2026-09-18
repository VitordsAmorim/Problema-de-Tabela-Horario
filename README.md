# Tabela-horário universitária — UFES e ITC-2007

Projeto de dissertação de mestrado da UFES. A implementação atual resolve o problema
UFES com quatro construtivos e ALNS com seleção reativa. Também avalia a grade
institucional projetada com a mesma função objetivo e exporta a comparação em Excel.

O repositório reúne os problemas e algoritmos, mantendo suas regras separadas.

| Recurso | UFES | ITC-2007 |
|---|---|---|
| Leitura, restrições e avaliação | Implementados | Implementação posterior |
| Construtivos e ALNS | Implementados e validados | Adaptação posterior |
| BRKGA | Implementação posterior | Implementação posterior |
| CPLEX | Implementação posterior | Fora do escopo previsto |
| Comparação institucional | Disponível, com as ressalvas da referência projetada | Não se aplica |

As 21 instâncias CB-CTT estão preservadas, mas a existência dessa pasta não torna a
CLI compatível com ITC. A modalidade e o protocolo da futura implementação devem ser
confirmados antes de desenvolver seus algoritmos.

## Começar

Usar **Python 3.11.9**, ambiente `.venv` na raiz e dependências do
`requirements-lock.txt`; `pyproject.toml` declara as dependências diretas.
Instalação, R/irace e configuração do terminal estão no
[guia Windows](docs/EXECUCAO_WINDOWS.md). R só é necessário para a sintonia.

Com o ambiente instalado, executar no PowerShell, na raiz do projeto:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt `
    --etapa construir --seed 42
if ($LASTEXITCODE -ne 0) { throw "Falha na construção." }

.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt `
    --etapa alns --seed 42 --seed-construcao 42 `
    --solucao-inicial outputs/testes/ufes/construtivo/sanidade/atual/iniciais/toy_UFES/melhor.json `
    --iters 740 --tempo-max-s 2400 --excel
if ($LASTEXITCODE -ne 0) { throw "Falha no ALNS ou na exportação." }
```

Nesse teste, o padrão atual da CLI produz construção **FO 40** e ALNS **FO 25**,
com solução factível e 740 iterações completas. A regressão congelada produz **FO 35**:
ela usa outro resfriamento. A distinção e os comandos de conferência estão no
[guia de execução](docs/EXECUCAO_WINDOWS.md#conferir-a-toy).

Os resultados descartáveis ficam em `outputs/testes/ufes/construtivo/sanidade/atual/` e
`outputs/testes/ufes/alns/sanidade/atual/`. O ALNS exige uma inicial salva compatível e não a
reconstrói implicitamente. Campanhas científicas usam fontes, pesos e iniciais congelados.

## Organização

```text
timetable/
├── cli.py
├── core/                      # caminhos e envelope de resultado
├── problems/
│   ├── ufes/                  # modelo, parsing, domínios, restrições, FO e soluções
│   └── itc2007/cb_ctt/        # reservado
├── solver/
│   ├── construtivos/ufes/
│   ├── alns/
│   │   ├── ufes/             # algoritmo, destrutivos e reparos UFES
│   │   └── selecao/          # seleção dos operadores
│   ├── brkga/                # reservado
│   └── cplex/                # reservado para UFES
├── experiments/              # execução, persistência e campanhas
└── visualization/            # relatórios e exportações
config/ufes/                  # execução e pesos operacionais
data/instances/               # entradas separadas por problema
data/pacotes_instancias/ufes/  # fontes e referências institucionais
scripts/                     # dados, experimentos, análises e manutenção
tests/                       # UFES, solvers, experimentos, fixtures e reserva ITC
tuning/irace/                 # cenários e executores de sintonia
docs/                        # guias e evidências
Artigo_Dissertacao/           # textos, figuras e anotações acadêmicas
outputs/                     # testes, pilotos e campanhas
```

`alns/selecao/` escolhe operadores; não corresponde a um segundo problema.
Seu reaproveitamento será avaliado ao implementar o ALNS-ITC. O núcleo compartilhado
permanece pequeno; restrições e avaliação UFES estão em `problems/ufes/`.

## Guias

| Quero… | Onde consultar |
|---|---|
| Instalar e testar construção/ALNS | [Execução no Windows](docs/EXECUCAO_WINDOWS.md) |
| Rodar um irace curto ou uma campanha completa | [Experimentos](docs/EXPERIMENTOS.md) |
| Entender os parâmetros da sintonia | [Espaço de busca](docs/espaco_de_busca.md) |
| Entender restrições, FO e algoritmos | [Modelo](docs/MODELO_E_ALGORITMO.md) |
| Comparar com a grade institucional | [Dados e referências](docs/DADOS_E_REFERENCIAS.md#comparação-com-a-grade-oficial) |
| Preservar, exportar ou transferir resultados | [Acervo](docs/ACERVO_RESULTADOS.md) |
| Encontrar um executor | [Scripts](scripts/README.md) |
| Consultar todos os documentos | [Índice](docs/README.md) |

A reorganização UFES foi validada com **654 testes aprovados**, regressão Toy e
controles em quatro instâncias reais. Esse é um registro da migração, não uma
afirmação de que a suíte foi executada a cada edição deste README. Os parâmetros,
resultados e limites estão no [registro da migração](docs/MIGRACAO_UFES.md).
