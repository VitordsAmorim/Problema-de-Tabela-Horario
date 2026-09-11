# Armazenamento por finalidade

Atualização de 11/09/2026: [acervo, exportação e transferência](ACERVO_RESULTADOS.md)
completam esta política. Pilotos e irace compatíveis podem ser fechados; o irace
usa fontes congelados; Excel/CSV podem ser reexportados sem executar ALNS.

Política aprovada em 10/09/2026: sobrescrita por padrão nos testes rápidos;
preservação explícita nos pilotos relevantes e nas campanhas científicas.
O solver, as sementes, os pesos e a função objetivo não mudam por essa escolha.
Construtivos novos seguem [duas categorias e uma convenção citável](INICIAIS_CITAVEIS.md).

```text
outputs/
  testes/
    construtivo/atual/iniciais/<instancia>/melhor.json
    alns/atual/resultados/<instancia>/ultimo.json
    alns/atual/excel/                         # somente com --excel
    irace_check/atual/
    piloto/atual/ensaio/
    <categoria>/falha/                        # somente a última tentativa falha
  pilotos/<nome>/                             # preservado, nome exclusivo
  campanhas/<nome>/                          # execução CLI preservada
    construtivos/<instancia>/melhor.json
    construtivos/manifesto.json
  campanhas/<campanha_irace>/rodada_01/       # rodada irace preservada
  campanhas/<campanha_irace>/rodada_02/
```

As saídas anteriores foram migradas em 10/09/2026, com conferência por SHA-256.
O piloto completo de 120 avaliações está em `outputs/pilotos/irace_740_20260910`;
as iniciais vigentes estão em `outputs/campanhas/iniciais_producao_20260909/construtivos`.
Consulte [o índice da migração](MIGRACAO_OUTPUTS_20260910.md) para localizar históricos
e arquivos compactados. Registros congelados conservam seus caminhos originais.

## Teste rápido: comandos padrão

Na raiz, PowerShell, com Python 3.11.9:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa construir
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --iters 30
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Check
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --teste
```

Repetir o comando substitui a saída anterior da mesma categoria. A CLI mantém
o orçamento informado/configurado; escolher armazenamento de teste não reduz
automaticamente as iterações do ALNS. `-Check` usa duas iterações por padrão.
O ensaio `--teste` do piloto usa duas configurações, uma semente, Toy, 20 iterações,
dois processos e teto de 60 s; esses valores podem ser sobrepostos explicitamente.

Construção sem destino explícito grava apenas na área de teste. O ALNS de teste
usa a inicial de teste daquela instância quando disponível; caso contrário usa
a inicial indicada pelo TOML. `--solucao-inicial` e `--dir-construtivos` têm
precedência. Nunca há reconstrução implícita. Uma inicial de teste incompatível
é rejeitada, sem trocar silenciosamente por outra inicial.

Para Excel descartável, acrescente `--excel` à CLI: ele acompanha a mesma pasta
do teste. `--dir-excel` continua sendo exportação explícita e recusa arquivo
existente. Construção em `--dir-construtivos` explícito também recusa iniciais
existentes, protegendo as campanhas.

## Testes e diagnósticos genéricos

Use o gerenciador e passe `{saida}` ao programa que gera arquivos:

```powershell
.\.venv\Scripts\python.exe scripts/teste_rapido.py --categoria pytest -- python -m pytest -q --junitxml "{saida}/junit.xml"
.\.venv\Scripts\python.exe scripts/teste_rapido.py --categoria custo -- python tuning/irace/bin/medir_custo_avaliacao.py --saida "{saida}/avaliacoes.csv"
```

O token `python` usa o mesmo interpretador do gerenciador. O comando roda na raiz
e seu log fica na área do teste. Arquivos que um programa grave em outros caminhos
não são redirecionados magicamente: usar sua opção `--saida` com o marcador.
Ambientes virtuais ficam na `.venv` da raiz; dependências nunca em `outputs/`.

## Preservar uma execução ou um piloto

```powershell
# Registro CLI preservado; informar a inicial científica explicitamente
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --iters 740 --preservar comparacao_01 --solucao-inicial outputs/campanhas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json

# Preparar piloto novo, sem executá-lo; o nome não pode existir
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --nome piloto_02 --preparar
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --executar outputs/pilotos/piloto_02
```

`--saida` continua aceito para pilotos e estudos existentes. O piloto congela
código, pesos, protocolo, dados e iniciais, uma vez por plano. O modo CLI
`--preservar` conserva o registro, as iniciais e seus metadados; não substitui o congelamento
completo realizado pelos scripts de campanhas. Não promover automaticamente um
ensaio descartável a evidência definitiva. Para um piloto relevante, preparar
um plano com nome próprio desde o início.

## Campanhas irace e rodadas independentes

Depois de aprovar os domínios e o protocolo, cada rodada pode ser organizada assim:

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Campanha irace_final_01 -Rodada 1 -Seed 1001 -Iters 740
```

Repetir para as rodadas 2 a 10, com sementes distintas do configurador, quando
a campanha final for autorizada. As rodadas compartilham `construtivos/` na pasta
da campanha e verificam sua identidade antes de executar.

Uma pasta de rodada existente é erro; não é sobrescrita. No protocolo de 11/09,
a retomada informa `-Recuperar` explicitamente e conserva rodada e semente:
a nova tentativa ocupa `rodada_01/tentativa_02/`. A tentativa anterior precisa
estar marcada como falha. Retomada não conta como outra réplica independente.
`-Recuperar auto` não é aceito; campanhas antigas não são convertidas implicitamente.
Sem `-Campanha`, o launcher cria `outputs/campanhas/irace_<cenario>_<carimbo>/`.
No Bash, os equivalentes incluem `TT_IRACE_CAMPANHA`, `TT_IRACE_RODADAS`,
`TT_IRACE_RODADA`, `TT_IRACE_SEED` e `TT_IRACE_RECUPERAR`.

O formato canônico dos registros científicos e os arquivos de retomada do irace
são mantidos. Esta alteração não converte resultados para JSONL nem descarta
trajetórias científicas. O congelamento conjunto das dez rodadas deve ser feito
na preparação da campanha final, antes de executar a primeira rodada.

## Substituição e falhas

Cada área de teste possui `politica.json`. O gerenciador recusa pastas preexistentes
sem essa identificação, nomes que escapem da área, symlinks/junctions e execuções
simultâneas na mesma categoria. Durante a execução escreve em `em_execucao/`.
Ao concluir, promove para `atual/` e remove a versão anterior. Se falhar, mantém
`atual/` intacta e substitui apenas `falha/`. Portanto, há no máximo uma conclusão
e uma falha por categoria, sem acúmulo de quarentenas.

Encerramento abrupto do processo pode deixar `em_uso.lock`. Só remover esse arquivo
depois de confirmar que não existe teste daquela categoria em execução. A próxima
execução recupera uma promoção interrompida e limpa apenas seus próprios slots.
Não guardar iniciais científicas, ambientes, arquivos manuais ou dados únicos
dentro de `outputs/testes/`.
