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

A UFES tem quatro instâncias de treino e seis reservadas no
[protocolo](config/ufes/protocolo.toml). A aprovação das entradas por hash não encerra a
auditoria do uso anterior das reservadas; essa conferência permanece pendente.

O espaço temporal ALNS `alns_ufes_11` está implementado: 11 parâmetros conjuntos, reais
lineares e temperaturas inicial/mínima absolutas. Faltam pilotos na VIXNBK235659,
iniciais compatíveis e congelamento do orçamento antes da sintonia e da avaliação final.
`r03_c374`, escolhida em 960 reavaliações a 740 iterações, é referência histórica;
a [consulta em Excel](docs/EXPERIMENTOS.md#consulta-visual-ufes-em-excel) usa essa configuração
somente para inspeção. Comparação temporal e ablação científicas continuam pendentes.

O [estudo dos construtivos](docs/EXPERIMENTOS.md#estudo-dos-construtivos-ufes) usa 100 sementes
compartilhadas no treino; a [comparação de chaves BRKGA](docs/BRKGA_E_CPLEX.md#comparação-ufes-de-uma-ou-duas-chaves-por-aula)
tem perfis separados para Brisingr e VIXNBK235659. A
[referência Manual](outputs/ufes/referencia_ufes/README.md) está calculada para as seis VIX
atuais; compará-la com ALNS exige resultados com os mesmos hashes de entrada e pesos.
Não modificar código, dados ou dependências de uma campanha em execução.

## Comentários e documentação do código

Adotamos uma versão curta, em português, do
[estilo Google](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings).
A docstring começa com uma ou duas frases sobre a finalidade da função.
Acrescentar `Args:`, `Returns:` e `Raises:` somente quando unidades, formatos,
efeitos ou erros precisarem de explicação; não repetir os tipos já anotados.
Classes explicam o que representam; módulos explicam sua responsabilidade.

Comentários internos esclarecem o motivo de uma decisão, uma regra do modelo,
uma alteração de estado ou uma exigência de reprodutibilidade. Preferir uma
ou duas linhas, perto do trecho relevante. Não narrar operações óbvias,
copiar o nome da função em palavras ou manter histórico de mudanças no código.
Em PowerShell, R, shell e C++, aplicar o mesmo princípio com comentários nativos.
Preservar explicações técnicas existentes quando forem necessárias à correção.

Código de terceiros e fontes históricas congeladas conservam seus bytes.
Arquivos que participam da assinatura UFES seguem as restrições do
[AGENTS.md](AGENTS.md#invariantes-do-código), inclusive para comentários.
