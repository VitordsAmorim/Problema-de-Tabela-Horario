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

## Experimento de 14 dias na UFES

O professor executa um único BAT no Windows x64. Ele faz a sintonia do ALNS e do
BRKGA de uma chave nas seis instâncias de treino, com 180 s por avaliação. As duas
configurações escolhidas anteriormente na VIX participam como referências.

1. Instale **Git para Windows**, **Python 3.11.9 x64** (marque a opção de adicionar ao
   PATH), **R 4.6.1 x64** e
   **Rtools45** no diretório padrão. O Rtools fornece o compilador C++.
   [Git](https://git-scm.com/downloads/win) · [Python 3.11.9](https://www.python.org/downloads/release/python-3119/) · [R para Windows](https://cran.r-project.org/bin/windows/base/) · [Rtools](https://cran.r-project.org/bin/windows/Rtools/).
2. No PowerShell, obtenha o projeto com Git em uma pasta curta. Se o pesquisador
   enviou `professor_14dias.bundle`, coloque-o ao lado da pasta `PTH`. O comando
   abaixo importa essa revisão local. Use o hash informado no lugar de
   `HASH_RECEBIDO`. Se recebeu um checkout Git já preparado nessa revisão,
   abra sua pasta e comece em `python --version`.

   ```powershell
   git clone https://github.com/VitordsAmorim/Problema-de-Tabela-Horario.git PTH
   cd PTH
   if (Test-Path ..\professor_14dias.bundle) { git fetch ..\professor_14dias.bundle refs/heads/development }
   git checkout --detach HASH_RECEBIDO
   python --version
   # Prossiga com Python 3.11.9
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
   .\.venv\Scripts\python.exe -m pip install --no-deps -e .
   .\.venv\Scripts\python.exe -m pip check
   ```

3. No console do **R 4.6.1**, instale o **irace 4.4.3**. Se o R oferecer criar uma
   biblioteca pessoal, aceite. A última linha deve imprimir `4.4.3`.

   ```r
   options(repos = c(CRAN = "https://cloud.r-project.org"))
   install.packages("remotes", type = "binary")
   remotes::install_version("irace", version = "4.4.3", upgrade = "never", type = "source")
   packageVersion("irace")
   ```

4. Volte ao PowerShell. Execute a conferência e, quando estiver pronto para dedicar
   o computador à coleta, inicie a campanha. Mantenha-o ligado à tomada e sem
   hibernação. Também é possível iniciar por duplo clique no [arquivo BAT](scripts/experimentos/irace_professor_ufes.bat).

   ```powershell
   .\scripts\experimentos\irace_professor_ufes.bat conferir
   .\scripts\experimentos\irace_professor_ufes.bat executar
   ```

   Use `status` em outro terminal para acompanhar. Se a execução for interrompida,
   use `executar` novamente no mesmo checkout para retomar. O fluxo registra o início
   original da janela de 14 dias. As seis grades de referência já acompanham o
   projeto. O preparo local mede o custo de reproduzi-las. As buscas seguintes
   integram o experimento de treino.

5. Ao terminar, envie ao pesquisador **um único arquivo**,
   `outputs/ufes/alns/irace/professor_14dias_entrega.zip`. Ele reúne os registros
   dos dois métodos e seus tempos em `resultados_e_tempos.csv`. Para entregar uma
   coleta interrompida, espere o processo encerrar e, na raiz do projeto, execute
   `.\scripts\experimentos\irace_professor_ufes.bat empacotar`. O arquivo
   `entrega.json` dentro do ZIP identifica se a entrega é completa ou parcial.

O [plano da campanha](config/ufes/irace_professor_14dias.json) fixa duas rodadas
independentes por método, com orçamento de 1.350 avaliações por rodada. São 270 h nominais de racing e
cerca de 30 h de seleção, considerando 11 candidatas no ALNS e 9 no BRKGA,
seis instâncias e cinco sementes novas. As 36 h restantes cobrem a preparação,
o encerramento das execuções e a entrega. O número de elites e o custo de cada chamada
afetam o prazo. O BAT reserva as últimas 6 h para encerrar e empacotar. A comparação
com as referências usa o mesmo computador e orçamento. Consulte o
[protocolo de 14 dias](docs/EXPERIMENTOS.md#sintonia-de-14-dias-no-computador-da-ufes).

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
Após duas rodadas, o ALNS selecionou `r02_elite004` em 330 reavaliações factíveis
a 180 s. Para o BRKGA de uma chave, a sintonia a 600 s no treino atual selecionou
`r02_elite002` em 150 reavaliações factíveis. Estas são as duas referências do
experimento de 14 dias. As campanhas anteriores permanecem no
[acervo local](outputs/README.md#campanhas-preservadas).
A avaliação final prevista na VIX usa 20 sementes por instância, 180 s totais, uma
thread e execução sequencial. Prioridades e entregas permanecem no
[registro de pendências](docs/PENDENCIAS.md#prioridades-e-decisões-para-as-próximas-campanhas).

O [estudo dos construtivos](docs/EXPERIMENTOS.md#estudo-dos-construtivos-ufes) usa 100 sementes
compartilhadas no treino; a [comparação de chaves BRKGA](docs/BRKGA_E_CPLEX.md#comparação-ufes-de-uma-ou-duas-chaves-por-aula)
tem perfis separados para Brisingr e VIXNBK235659. A
[referência Manual](outputs/ufes/referencia_ufes/README.md) está calculada para as seis VIX
atuais; compará-la com ALNS exige resultados com os mesmos hashes de entrada e pesos.
Não modificar código, dados ou dependências de uma campanha em execução.
