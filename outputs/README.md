# Resultados e áreas de execução

Guia principal de armazenamento, consulta, exportação e preservação dos resultados.
Ambiente e comandos para executar os algoritmos estão no
[guia de execução](../docs/EXECUCAO_WINDOWS.md).

As saídas são separadas por problema, método e uso. Os caminhos de campanhas são
estáveis: estado e finalidade ficam em `estado.json` e `catalogo.json`, sem mover a
campanha ao concluir ou interromper. As pastas são criadas sob demanda.

```text
outputs/
  ufes/
    solucoes_construtivas/
      iniciais_producao_20260909/construtivos/
      objetos/<sha256>.json
      testes/{atual,falha}/
      campanhas/<nome>/
    alns/
      testes/{atual,falha}/
      campanhas/<nome>/
      irace/<nome>/
    brkga/                       # testes, campanhas e irace
    cplex/                       # testes e campanhas
  itc/
    solucoes_construtivas/        # testes, campanhas e compartilhadas/objetos
    alns/                        # testes, campanhas e irace
    brkga/                       # testes, campanhas e irace
  acervo/
    indice.json
    ufes/<nome>.zip
    itc/<nome>.zip
```

`testes/atual/` contém o último lote concluído; uma nova execução do mesmo problema e
método substitui esse lote. `falha/` conserva a última falha, sem apagar `atual/`.
Durante a execução existe `em_execucao/`; `politica.json` identifica a área substituível.
`campanhas/` contém execuções preservadas. `irace/` contém campanhas de sintonia.
`acervo/` contém pacotes verificáveis; derivados selecionados são publicados explicitamente
em `acervo/<problema>/derivados/<nome>/`.

O estado pode ser `em_andamento`, `completa` ou `parcial`. Completa significa que a matriz
declarada foi cumprida e validada; não significa ótimo, factível ou avaliação final.
Finalidades: `sintonia`, `sensibilidade`, `desempenho`, `diagnostico`, `construcao`,
`piloto` e `avaliacao_final`. O identificador `itc2007_cbctt` continua aceito como `itc/`.
O índice mantém a classificação histórica dos pilotos BRKGA sem reescrever seus catálogos.
Localizar uma campanha: `python scripts/manutencao/organizar_outputs.py --localizar NOME`.

Ferramentas de manutenção, pytest e verificações internas usam `.tmp/testes/`, separados
dos testes dos algoritmos. Nenhum commit ou push é feito automaticamente.

### Migrar outro checkout

`python scripts/manutencao/reorganizar_outputs.py` mostra o plano; `--aplicar` move os
arquivos e confere todos os hashes. Recusa destinos ocupados, locks, execuções pendentes e
links. O inventário da movimentação fica em `.tmp/migracao_outputs.json`. Os manifestos e
registros históricos permanecem byte a byte; leitores aceitam aliases dos caminhos antigos.
Depois, `python scripts/manutencao/acervo.py indexar` atualiza o índice consultável do acervo.

## Campanhas preservadas

`--preservar NOME` e os executores de campanha rodam uma **revisão Git commitada**. O
lançamento recusa mudanças não commitadas, inclusive arquivos novos, em `timetable`,
`scripts`, `tuning/irace`, `config`, `data/instances`, `data/instances_historicas`,
`requirements-lock.txt` e
`pyproject.toml` (`timetable/experiments/revisoes.py`). A árvore do commit é extraída em
`%TEMP%/timetable-revisoes/<repositório>/<commit>/`, fora de outputs, compartilhada entre
campanhas da mesma revisão e reconstruível pelo Git; o commit precisa continuar acessível.
Campanhas novas não têm `fontes/` nem `fontes.zip`. Testes descartáveis aceitam o checkout
em edição.

Cada campanha declara a matriz antes de executar:

| Arquivo | Para que serve |
|---|---|
| `catalogo.json` | Matriz planejada; não é inferida dos arquivos encontrados |
| `estado.json` | Progresso e conclusão; factibilidade é registrada à parte |
| `manifesto.json` / `plano.json` | Commit, ambiente, entradas, pesos, sementes e protocolo, com hashes |
| `resultados/colecao.sqlite3` | Todas as execuções, grades finais mínimas, configurações e detalhes dos campeões |
| `construtivos/manifesto.json` | Referências com hash às iniciais usadas |
| `derivadas/` | Excel, figuras e análises pedidas explicitamente |

## Iniciais

Conjunto de produção, versionado no Git e apontado por `[execucao].dir_construtivos` em
`config/ufes/experimento.toml`: `ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/`, com
`manifesto.json` e um `melhor.json` por instância (ALG_20232, ALG_20241, VIX_20232, VIX_20241,
toy_UFES).

| Uso | Caminho |
|---|---|
| Construção em slot substituível | `outputs/ufes/solucoes_construtivas/testes/atual/iniciais/<instancia>/melhor.json` |
| Construção citável (`--etapa construir --preservar NOME`) | `ufes/solucoes_construtivas/campanhas/<nome>/construtivos/<instancia>/melhor.json` |
| Inicial nova referenciada por campanha | `ufes/solucoes_construtivas/objetos/<sha256>.json` |
| ITC | `itc/solucoes_construtivas/compartilhadas/objetos/<sha256>.json`, com um `indice.json` ([ITC](../docs/ITC2007.md#construção-inicial)) |

O manifesto registra instância, SHA-256 do arquivo, semente de construção e hashes de
instância, modelo e pesos. O carregador confere hash, semente, compatibilidade e avaliação
antes do ALNS e nunca reconstrói. Manifesto existente não é atualizado para aceitar arquivos
alterados: mudança intencional exige conjunto novo. O carregador aceita a assinatura de modelo
anterior apenas no par certificado em `timetable/problems/ufes/compatibilidade.py`.
Copiar os bytes existentes é preferível a regenerar, porque tempos e datas mudam os arquivos.

## Registros

Ler sempre com `timetable.experiments.registros.ler_registro` (ou `listar_registros`,
`registro_existe`) ou `scripts/analises/consultar_resultado.py`, nunca com `json.loads`.
Identificadores são lógicos, `<coleção>/<instância>/<run_id>.json`, sem arquivo físico.
Registros V1/V2 antigos (`registros.jsonl.gz`, `_compartilhados/`, ponteiros) continuam
legíveis sem conversão; não copiar um ponteiro isolado da coleção.
Os leitores e aliases históricos ficam em `experiments/legado/`. A escrita pública aceita
somente SQLite (formato 3). `consolidar_registros` confere os vínculos sem reescrever o legado
nem gerar CSV; o encerramento de avaliações irace também preserva JSONL antigos intactos.
Geradores V2 existem apenas em `tests/apoio/`, para exercitar consulta e restauração.

Para desenvolver consumidores, a fachada pública continua em `experiments/registros.py`:
`salvar_registro`, `ler_registro`, `listar_registros`, `registro_existe` e
`consolidar_registros`. Operações compartilhadas de bytes e arquivos estão em
`experiments/persistencia.py` (`serializar_json`, `desserializar_json`, `sha256_bytes`,
`escrever_atomico`, `caminho_interno`, `travar_diretorio`). Não importar funções privadas
dos gravadores. `colecao.py` cuida apenas de transações SQLite, com `conectar`, `gravar_item`,
`ler_item_transacao`, `ler_item` e `chaves`; não depende dos envelopes de algoritmos.
Os gravadores `alns_registros.py`, `brkga_registros.py` e `cplex_registros.py` adaptam seus
envelopes, e `formato_registro.py` reúne transformações de grades e resumos ALNS.

`experiments/contratos.py` descreve as configurações, ambientes, orçamentos e registros
canônicos com `TypedDict`, sem mudar os campos serializados. A tipagem não substitui
hashes, validações de leitura nem o avaliador canônico. A fixture
`tests/fixtures/persistencia_v2_v3.json`, capturada antes da extração das interfaces,
protege o conteúdo canônico dos formatos V2/V3 e a leitura nos dois perfis.

O perfil `compacto` (padrão) guarda, por execução: semente ALNS, vínculo à inicial e sua
semente, instância, parâmetros, pesos, ambiente e commit, FO e parcelas, factibilidade,
faltantes, tempos, orçamento pedido e executado, motivo de parada, eventos de melhoria e a
grade final mínima para revalidar. `--perfil-saida diagnostico` guarda também a trajetória
integral comprimida. Excel, CSV e figuras são gerados sob demanda.

No irace, cada tentativa guarda `colecao.sqlite3`, `irace.Rdata` e `irace.stdout.log`.
A coleção reúne avaliações, configurações deduplicadas, melhor grade elegível por instância,
avisos, resumos e metadados de rodada e execução. Avaliação e campeão são gravados na mesma
transação, com SHA-256 por item; SQLite serializa workers concorrentes e reverte gravações
interrompidas. Rodada e tentativa são campos explícitos; uma retomada cria `tentativa_NN/`
e conserva a coleção anterior e a cópia `recuperacao.Rdata` que comprova sua origem.
O encerramento impede novas avaliações na tentativa. Não há grade de todas as avaliações;
sintonia não é avaliação final. Leitores aceitam JSON/JSONL antigos sem convertê-los.

A seleção conjunta por `tuning/irace/bin/selecionar_elites.py` usa outra campanha em
`outputs/ufes/alns/irace/<nome>/`, com finalidade `sintonia` e alcance `validacao_no_treino`.
`plano.json` e `plano.sha256` congelam configurações, duas revisões (executor e solver),
hashes das entradas, referências às iniciais e sementes. Os registros completos ficam em
`outputs/execucoes/colecao.sqlite3` dentro dessa campanha, e `resumo.json` é derivado deles.
O segundo bloco, se solicitado, cria uma campanha nova vinculada à primeira, sem editar
seu plano. Comandos e interpretação no [protocolo](../docs/EXPERIMENTOS.md#seleção-conjunta-das-rodadas-ufes).

Identificadores do teste de elites, como `1t`, são preservados com `fase=teste`, contagem e
campeões separados; não alteram os mínimos nem as contagens de treino.
Consultar com `python scripts/analises/consultar_irace.py PASTA_DA_TENTATIVA`;
`--avaliacoes` lista avaliações e `--metadado execucao` mostra o estado operacional.

### Histórico da melhor FO factível

Execuções ALNS guardam `alns.historico_fo` nos dois perfis, e cada avaliação do irace guarda o
mesmo campo em `colecao.sqlite3`. Pontos com `tipo` (`inicial`, `melhoria`, `final`),
`iteracao`, `tempo_s`, `objetivo`, `hard_ok` e `nao_alocadas`:

- inicial: iteração e tempo zero, FO e factibilidade da inicial;
- melhoria: só nova incumbente factível, no instante em que foi preservada;
- final: estado restaurado e validado, mesmo sem melhoria.

`tempo_s` usa o relógio monotônico do orçamento ALNS, iniciado após a avaliação inicial; exclui
carga, construção e persistência. Com interrupção, o ponto final usa a maior iteração concluída
ou com melhoria. Para gráficos: filtrar `hard_ok = true` e `nao_alocadas = 0`, desenhar degraus
e estender o último patamar até o final. Não é a FO corrente, que pode piorar. Comparar curvas
de sementes da mesma configuração e instância; não agregar FOs brutas de instâncias diferentes.

## Consultar um resultado

Após o [exemplo ALNS Toy](../docs/EXECUCAO_WINDOWS.md#executar-a-cli), conferir
`hard_ok=True`, `iteracoes_executadas=740`, `orcamento_completo=True` e a planilha:

```powershell
$r = .\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py `
    outputs/ufes/alns/testes/atual/resultados/toy_UFES/ultimo.json | ConvertFrom-Json
$r.depois.avaliacao | Format-List objetivo, hard_ok
$r.orcamento | Format-List iteracoes_executadas, orcamento_completo
Get-ChildItem outputs/ufes/alns/testes/atual/excel | Format-Table Name, Length
```

## Exportar derivados

Exportar derivados sem nova busca:

```powershell
.\.venv\Scripts\python.exe scripts/analises/reexportar_resultado.py `
    outputs/ufes/alns/testes/atual/resultados/toy_UFES/ultimo.json --formatos excel csv
```

`--saida PASTA_NOVA` preserva os derivados; `--instancia CAMINHO` aceita a entrada em outro
local com o mesmo hash; `--fontes PASTA` exporta com o modelo histórico isolado.
O `origem.json` registra identidade e hash do manifesto da campanha, `run_id`, hash do
conteúdo do registro, formatos, parâmetros de exportação e hashes dos derivados. Um registro
sem manifesto é identificado como avulso; não ganha uma campanha presumida. Para o artigo,
usar `--saida` em uma pasta própria da campanha e preservar esse manifesto junto dos arquivos.
`timetable.experiments.derivados.conferir_derivados` confere os hashes publicados.

As figuras e tabelas de `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/resultados/provisorios_20260914/`
são produzidas sob demanda por `scripts/analises/gerar_resultados_irace_artigo.py`. Seu
`origem.json` vincula o snapshot `dados.json`, a campanha, a seleção, o gerador, os parâmetros
gráficos e os arquivos usados no artigo. Regenerar pelo snapshot editorial não comprova
novamente os hashes das fontes históricas ausentes.

### Exportar solução ITC

Depois do [exemplo ALNS ITC](../docs/ITC2007.md#execução-integrada-e-coleção):

```powershell
.\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py `
    outputs/itc/alns/testes/atual/resultados/comp01/seed7.json `
    --exportar-itc grade_comp01.out
```

O `.json` identifica um registro lógico da coleção. A exportação confere hashes e avaliação;
o arquivo `.out` usa o formato oficial ITC, sem planilha institucional UFES.

## Horários das melhores execuções do irace

`scripts/analises/gerar_horarios_irace.py` lê os `irace.Rdata` de uma campanha concluída,
seleciona o menor custo observado **por instância de treino** e exporta o layout
tradicional: salas com capacidade, aulas com número de alunos, professores e
currículos, com cores por disciplina. Usa openpyxl/pandas do lock e `Rscript` para
ler o Rdata.

```powershell
.\.venv\Scripts\python.exe scripts/analises/gerar_horarios_irace.py `
    outputs/ufes/alns/irace/NOME_DA_CAMPANHA `
    --saida outputs/ufes/alns/irace/NOME_DA_CAMPANHA/derivadas/horarios.xlsx
```

Substituir `NOME_DA_CAMPANHA` pela campanha concluída. O exemplo cria um relatório novo.
Se R não estiver no PATH, informar `--rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"`.
Para atualizar um relatório existente, acrescentar `--sobrescrever`.
Esse modo exige as mesmas alocações e componentes da FO, conserva as
demais abas e guarda uma cópia anterior em `evidencias/historico/`. Relatórios novos
incluem resumo da FO, alocações e análise detalhada por instância.

O comando confere fontes, iniciais e Rdata por SHA-256. Campanhas novas exportam a grade
original capturada, sem executar o solver. Em campanhas antigas, reutiliza as reproduções
compatíveis de `evidencias/reproducao_<instancia>.json`, reavaliando-as com o código
congelado. Se ausentes, executa uma reprodução por instância, com orçamento e
semente históricos, no Python exigido pela campanha; não executa novo racing nem
reconstrói iniciais. Recusa custo divergente, incompletude e violação dura.
A procedência e hashes do Excel/gerador ficam em `evidencias/exportacao_horarios.json`.

Empates usam rodada, ID da configuração, semente e par em ordem crescente. O menor
custo individual não identifica a configuração com melhor média. Grades originais
não armazenadas pelo target-runner não podem ser recuperadas a partir do custo:
o arquivo identifica explicitamente as reproduções. A campanha congelada não muda.

## Testes

Cada slot de algoritmo (`outputs/<problema>/<metodo>/testes/`) tem `politica.json`.
O gerenciador escreve em
`em_execucao/`, promove para `atual/` ao concluir e, se falhar, mantém `atual/` e substitui só
`falha/`: no máximo uma conclusão e uma falha por problema e método. Recusa pastas sem marcação,
symlinks, junctions e execuções simultâneas no mesmo slot. Após queda abrupta, remover
`em_uso.lock` só depois de confirmar que nada daquele slot está rodando. Não guardar dados
científicos únicos em slots de teste; exportar a evidência antes de substituí-la.

Os [comandos de teste](../docs/EXECUCAO_WINDOWS.md#testes) usam o gerenciador
`scripts/manutencao/teste_rapido.py`. O marcador `{saida}` aponta para a pasta da execução.
No exemplo pytest, log e XML ficam em `.tmp/testes/ufes/alns/diagnostico/atual/`; uma falha
fica em `falha/`. O log é limitado a 1 MiB; fixtures usam pasta temporária curta fora de
`outputs`, removida ao terminar. A categoria é metadado, não cria outro slot: pytest,
regressão Toy e outros diagnósticos substituem a mesma finalidade do mesmo problema/método.
Exportar explicitamente a evidência que precisar conservar antes de outro diagnóstico:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/exportar_teste.py `
    caminho/diagnostico.zip --finalidade diagnostico --estado atual
```

O ZIP novo contém o slot e um manifesto de hashes conferidos. `--estado falha` exporta a
última falha; `--problema` e `--algoritmo` escolhem outro grupo. O comando recusa sobrescrita
e slot em uso. Para exportar o lote ALNS em outputs, usar `--categoria alns`;
`--categoria diagnostico` (padrão) exporta o slot interno. A CI publica explicitamente seus logs temporários como artefatos.

## Transferir e arquivar

Para copiar uma campanha nova: coleções, manifestos e as iniciais referenciadas, com a revisão
Git registrada acessível; não copiar o cache temporário. SQLite só com escritores encerrados.
Conferir SHA-256 na origem e no destino.

Fechamento opcional em ZIP (`acervo/ufes/<nome>.zip` para UFES; `acervo/itc/` para ITC; layouts anteriores
podem usar `<problema>__<algoritmo>__<nome>.zip`), resumo em `_acervo/resumo.csv`:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/ufes/alns/irace/NOME `
    --rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/acervo/ufes/NOME.zip --conferir
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py restaurar outputs/acervo/ufes/NOME.zip
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py copiar outputs/acervo/ufes/NOME.zip "D:/AcervoMestrado"
```

O fechamento valida plano e rodadas; em pilotos reavalia as grades com o código registrado, no
irace confere a matriz, a cadeia de retomada e os Rdata (sem reexecutar ALNS). Experimentos
ativos são recusados; `--interrompida "motivo"` arquiva uma campanha interrompida como tal.
`restaurar` usa por padrão `.tmp/testes/ufes/alns/diagnostico/atual/pacote`; destino explícito
precisa ser pasta nova. `--mover-originais` testa a restauração em uma pasta temporária,
confere novamente o inventário e move os originais validados para
`to_delete/campanhas/<nome>/`. `acervo.py planejar-limpeza PACOTE --backup COPIA` só produz um
plano, sem apagar. `acervo.py publicar ... --arquivos CAMINHO` e `acervo.py indexar` criam
`acervo/<problema>/derivados/` e `acervo/indice.json` apenas quando chamados. Nada é apagado automaticamente por idade ou tamanho.

Legado que não atende ao fechamento científico pode ser preservado integralmente com
`--historica "MOTIVO" --processos-conferidos`. Esse modo registra
`preservada_sem_certificacao`, os hashes presentes e as divergências contra os manifestos;
não certifica resultados, não reavalia o solver e não altera fontes ou registros históricos.
Locks impedem o arquivamento. Um estado histórico de execução só é aceito quando o host
é local e os PIDs registrados comprovadamente terminaram. A confirmação de inspeção de
processos também é exigida para campanhas antigas sem registro operacional.

O inventário e as ressalvas ficam no `fechamento.json` dentro de cada ZIP. O índice
`acervo/indice.json` registra SHA-256 dos pacotes, origem e tipo de validação.
`to_delete/campanhas/` conserva os diretórios originais e não é apagado por esse fluxo.
Hashes e restauração local não substituem uma cópia em outro dispositivo.
O mecanismo exclui caches regeneráveis (`__pycache__`, `.pytest_cache`, `node_modules`)
do pacote; esses diretórios, se presentes, permanecem nos originais movidos.

## Git

Versionado em `outputs/`: este README, `migracao_layout_20260917.json`, o conjunto de iniciais
de produção, o índice do acervo e, por exceção nominal, `acervo/ufes/irace_final_vix_01.zip` e
`acervo/ufes/piloto_740_4inst_20260919_000406.zip`, com o conteúdo integral dessas campanhas.
Os demais pacotes são locais e precisam ser transferidos à parte entre máquinas. O
`.gitignore` ainda tem regras para caminhos de layouts anteriores; os diretórios originais
das campanhas arquivadas estão em `to_delete/campanhas/`, ignorado pelo Git. Uma campanha nova
não precisa de regra de ignore; precisa do commit do código e das entradas que executa.

## Acervo existente

A tabela descreve o conteúdo de cada pacote. Parâmetros e caminhos internos a eles não são
instruções para uma campanha atual.

| Campanha | Local | O que é |
|---|---|---|
| `irace_final_vix_01` | `acervo/ufes/irace_final_vix_01.zip` | 10 rodadas (sementes 1001 a 1010), cenário `alns_reativo_740`, treino ALG_20232 e VIX_20232, 23.981 avaliações, zero avisos de orçamento |
| `piloto_740_4inst_20260919_000406` | `acervo/ufes/piloto_740_4inst_20260919_000406.zip` | Piloto de racing do cenário vigente, 1.200 avaliações; preservado sem certificação, com divergências de fontes registradas no pacote |
| `piloto_horizonte_treino_c110`, `piloto_orc_c110`, `piloto_orc_c110_g1` | `acervo/ufes/<nome>.zip` | Pilotos de horizonte com a config 110 de `irace_final_vix_01`, 17 e 18/09; preservados sem certificação por usarem formato antigo |
| `irace_oficial_2400` | `acervo/ufes/irace_oficial_2400.zip` | Uma rodada encerrada (seis avisos de orçamento) e outra sem encerramento; estado órfão preservado sem reescrita e sem certificação |
| `piloto_irace_1480_4inst_20260918`, `_r2` | `acervo/ufes/<nome>.zip` | Planos de piloto do cenário 1480 não iniciados: ALG_20262 mudou após o congelamento; arquivados como interrompidos |

`irace_final_vix_01` usa iniciais ligadas ao manifesto
`b456bd94253ac81e8363d83ccf9c2abb98f6744664903f95d80becdb081ea922`, não ao conjunto de produção,
e guarda fontes congeladas do layout antigo dentro do pacote. As análises derivadas existentes
também foram empacotadas. Para consultar ou exportar, restaurar em uma pasta nova e informar
essa pasta aos consumidores; não retomar com o código atual. Os pacotes não contêm os
`fontes.zip` de campanhas antigas, e o fechamento não apresenta como verificado o hash de um
ZIP ausente. Caminhos de layouts anteriores são
resolvidos pelos aliases isolados em `experiments/legado/`.
`scripts/manutencao/migrar_outputs_historicos.py --por-finalidade` e `--por-problema`
planejam a migração em outra cópia; os migradores não participam das campanhas atuais.
`organizar_outputs.py --indice` gera `indice.csv` sob demanda.
A aplicação da migração exige `--executar --processos-conferidos`; conferir o plano e os
processos antes de mover arquivos. Não reescrever manifestos nem fontes históricas.

A Toy usada pela regressão e pela inicial de produção está em
`tests/fixtures/regressao_toy_740/toy_UFES.ctt`, com SHA-256
`c080b09a0cab419a9afff625fdf25314ad7866f83984dee9df1dd6ac66e0999b`.
Os controles, os pilotos, o detalhamento UFES e a exportação Excel localizam entradas por
`timetable/experiments/entradas.py`, exigindo o hash da referência, inicial ou registro.
A Toy atual tem outros bytes e não substitui essa entrada. As quatro instâncias reais
de produção continuam em `data/instances/ufes/`, também conferidas pelo hash esperado.
Não se procuram entradas em `to_delete/` nem se descompactam campanhas automaticamente.
Uma entrada ausente ou divergente impede a operação; registros e manifestos não são reescritos.
Outras versões históricas ficam em `data/instances_historicas/ufes/objetos/<sha256>.txt`.
O manifesto desse diretório relaciona cada backup à entrada idêntica ou ao objeto preservado.
O resolvedor também exige o hash esperado ao acessar esses objetos; eles não substituem as
entradas atuais nem autorizam retomar uma campanha antiga.
Na reexportação, um `--instancia` explícito com hash diferente é recusado.
Análises de campanhas históricas e modelos incompatíveis ainda exigem restauração explícita
do pacote correspondente; preservar a entrada não torna modelos diferentes compatíveis.

O pacote `acervo/ufes/apoio_tmp.zip` preserva os arquivos auxiliares de análise e os backups,
com inventário interno verificável pelo mesmo mecanismo de acervo. Não representa uma
campanha certificada. Os originais ficam em `to_delete/temporarios/tmp/`, ignorados pelo Git.
As exceções do Git permitem os pacotes nominais e as iniciais de produção; árvores antigas
expandidas, `tmp/` e `to_delete/` não são áreas de publicação.

## Histórico

Inventários de migração, manifestos e fontes congeladas documentam o contexto original de
cada campanha; não são guias de execução. Se um caminho antigo deixou de existir, ajustar o
consumidor, sem reescrever o registro.

Decisões passadas e documentos retirados ficam só no Git. O antigo registro de decisões está
em `464d1c3:CHANGELOG.md`; guias retirados antes, em `372dd77:docs/`. Consultar sem
restaurá-los sobre os guias atuais:

```powershell
git show 464d1c3:CHANGELOG.md
git ls-tree -r --name-only 372dd77 -- docs/
```

As instruções recuperadas valem para a revisão e o experimento que descrevem. Para trabalho
novo, usar o [índice dos guias vigentes](../README.md#guias). Fichas de parâmetros substituídas
ficam em `docs/historico/` e não são verificadas como documentação operacional atual.
