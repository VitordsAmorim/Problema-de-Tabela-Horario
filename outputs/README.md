# Resultados e áreas de execução

Guia principal de armazenamento, consulta, exportação e preservação dos resultados.
Ambiente e comandos para executar os algoritmos estão no
[guia de execução](../docs/EXECUCAO_WINDOWS.md).

As saídas experimentais seguem `outputs/<problema>/<metodo>/<estado>/<finalidade>/<campanha>/`.
As pastas são criadas sob demanda. Iniciais compartilhadas e slots de teste têm as variantes
descritas abaixo. Nenhum commit ou push é feito automaticamente.

```text
outputs/
  ufes/
    iniciais/<conjunto>/construtivos/          # conjuntos compartilhados de iniciais
    iniciais/objetos/<sha256>.json             # iniciais novas, uma cópia por conteúdo
    alns/
      completas/<finalidade>/<campanha>/
      parciais/<finalidade>/<campanha>/
      em_andamento/<finalidade>/<campanha>/
      testes/<finalidade>/{atual,falha,em_execucao}/
    brkga/                                     # mesmas áreas
    cplex/                                     # mesmas áreas
  itc/
    iniciais/                                  # compartilhadas/objetos, completas, testes
    alns/                                      # mesmas áreas
    brkga/                                     # mesmas áreas
  arquivo/                                     # só quando se fecha um pacote ZIP
  results/                                     # só por publicação manual
```

| Estado | Significado |
|---|---|
| `completas` | Matriz declarada cumprida e validada. Não significa ótimo, factível nem avaliação final |
| `parciais` | Interrompida ou incompleta, com propósito e motivo; não é apagada automaticamente |
| `em_andamento` | Plano declarado, execução em curso |
| `testes` | Slots substituíveis: `sanidade`, `desempenho`, `diagnostico` |

Finalidades de campanha: `sintonia`, `sensibilidade`, `desempenho`, `diagnostico`,
`construcao`, `pilotos`, `avaliacao_final`. Construções isoladas usam `iniciais` no lugar do
método. O identificador `itc2007_cbctt` continua aceito e é armazenado em `itc/`.
Localizar uma campanha: `python scripts/manutencao/organizar_outputs.py --localizar NOME`.

## Campanhas preservadas

`--preservar NOME` e os executores de campanha rodam uma **revisão Git commitada**. O
lançamento recusa mudanças não commitadas, inclusive arquivos novos, em `timetable`,
`scripts`, `tuning/irace`, `config`, `data/instances`, `requirements-lock.txt` e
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
`config/ufes/experimento.toml`: `ufes/iniciais/iniciais_producao_20260909/construtivos/`, com
`manifesto.json` e um `melhor.json` por instância (ALG_20232, ALG_20241, VIX_20232, VIX_20241,
toy_UFES).

| Uso | Caminho |
|---|---|
| Construção descartável | `ufes/iniciais/testes/sanidade/atual/iniciais/<instancia>/melhor.json` |
| Construção citável (`--etapa construir --preservar NOME`) | `ufes/iniciais/completas/construcao/<nome>/construtivos/<instancia>/melhor.json` |
| Inicial nova referenciada por campanha | `ufes/iniciais/objetos/<sha256>.json` |
| ITC | `itc/iniciais/compartilhadas/objetos/<sha256>.json`, com um `indice.json` ([ITC](../docs/ITC2007.md#construção-inicial)) |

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

No irace, cada tentativa guarda `resultados.jsonl.gz` (uma linha por avaliação),
`configuracoes.jsonl.gz`, `solucoes.json` com a melhor grade original elegível por instância,
e `irace.Rdata`. Não há grade de todas as avaliações do racing; sintonia não é avaliação final.

### Histórico da melhor FO factível

Execuções ALNS guardam `alns.historico_fo` nos dois perfis, e cada avaliação do irace guarda o
mesmo campo em `resultados.jsonl.gz`. Pontos com `tipo` (`inicial`, `melhoria`, `final`),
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
    outputs/ufes/alns/testes/sanidade/atual/resultados/toy_UFES/ultimo.json | ConvertFrom-Json
$r.depois.avaliacao | Format-List objetivo, hard_ok
$r.orcamento | Format-List iteracoes_executadas, orcamento_completo
Get-ChildItem outputs/ufes/alns/testes/sanidade/atual/excel | Format-Table Name, Length
```

## Exportar derivados

Exportar derivados sem nova busca:

```powershell
.\.venv\Scripts\python.exe scripts/analises/reexportar_resultado.py `
    outputs/ufes/alns/testes/sanidade/atual/resultados/toy_UFES/ultimo.json --formatos excel csv
```

`--saida PASTA_NOVA` preserva os derivados; `--instancia CAMINHO` aceita a entrada em outro
local com o mesmo hash; `--fontes PASTA` exporta com o modelo histórico isolado.

### Exportar solução ITC

Depois do [exemplo ALNS ITC](../docs/ITC2007.md#execução-integrada-e-coleção):

```powershell
.\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py `
    outputs/itc/alns/testes/sanidade/atual/resultados/comp01/seed7.json `
    --exportar-itc grade_comp01.out
```

O `.json` identifica um registro lógico da coleção. A exportação confere hashes e avaliação;
o arquivo `.out` usa o formato oficial ITC, sem planilha institucional UFES.

## Horários das melhores execuções do irace

`scripts/analises/gerar_horarios_irace.py` lê os `irace.Rdata` de uma campanha concluída,
seleciona o menor custo observado **por instância de treino** e exporta o layout
tradicional: salas com capacidade, aulas com número de alunos, professores e
currículos, com cores por disciplina. Usa Python/openpyxl/pandas já presentes no
lock e `Rscript` para ler Rdata. Não depende de Node nem do runtime do Codex.

```powershell
.\.venv\Scripts\python.exe scripts/analises/gerar_horarios_irace.py `
    outputs/ufes/alns/completas/sintonia/NOME_DA_CAMPANHA `
    --saida outputs/ufes/alns/completas/sintonia/NOME_DA_CAMPANHA/derivadas/horarios.xlsx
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

Cada slot (`testes/<finalidade>/`) tem `politica.json`. O gerenciador escreve em
`em_execucao/`, promove para `atual/` ao concluir e, se falhar, mantém `atual/` e substitui só
`falha/`: no máximo uma conclusão e uma falha por finalidade. Recusa pastas sem marcação,
symlinks, junctions e execuções simultâneas no mesmo slot. Após queda abrupta, remover
`em_uso.lock` só depois de confirmar que nada daquele slot está rodando. Não guardar dados
científicos únicos em slots de teste; copiar a evidência para uma campanha antes.

Os [comandos de teste](../docs/EXECUCAO_WINDOWS.md#testes) usam o gerenciador
`scripts/manutencao/teste_rapido.py`. O marcador `{saida}` aponta para a pasta da execução.
No exemplo pytest, log e XML ficam em `ufes/alns/testes/diagnostico/atual/`; uma falha
fica em `falha/`. O log é limitado a 1 MiB; fixtures usam pasta temporária curta fora de
`outputs`, removida ao terminar. A categoria é metadado, não cria outro slot: pytest,
regressão Toy e outros diagnósticos substituem a mesma finalidade do mesmo problema/método.
Copiar o XML que precisar consultar depois antes de executar outro diagnóstico.

## Transferir e arquivar

Para copiar uma campanha nova: coleções, manifestos e as iniciais referenciadas, com a revisão
Git registrada acessível; não copiar o cache temporário. SQLite só com escritores encerrados.
Conferir SHA-256 na origem e no destino.

Fechamento opcional em ZIP (`arquivo/<problema>__<algoritmo>__<nome>.zip`, resumo em
`_acervo/resumo.csv`):

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/ufes/alns/completas/sintonia/NOME `
    --rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/arquivo/ufes__alns__NOME.zip --conferir
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py restaurar outputs/arquivo/ufes__alns__NOME.zip
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py copiar outputs/arquivo/ufes__alns__NOME.zip "D:/AcervoMestrado"
```

O fechamento valida plano e rodadas; em pilotos reavalia as grades com o código registrado, no
irace confere a matriz, a cadeia de retomada e os Rdata (sem reexecutar ALNS). Experimentos
ativos são recusados; `--interrompida "motivo"` arquiva uma campanha interrompida como tal.
`restaurar` usa por padrão o slot `ufes/alns/testes/diagnostico/atual/pacote`; destino explícito
precisa ser pasta nova. `--mover-originais` move os originais validados para
`to_delete/campanhas/<nome>/`. `acervo.py planejar-limpeza PACOTE --backup COPIA` só produz um
plano, sem apagar. `acervo.py publicar ... --arquivos CAMINHO` e `acervo.py indexar` criam
`results/` apenas quando chamados. Nada é apagado automaticamente por idade ou tamanho.

## Git

Versionado em `outputs/`: este README, `migracao_layout_20260917.json`, o conjunto de iniciais
de produção e, por exceção nominal, `ufes/alns/completas/sintonia/irace_final_vix_01/` e
`ufes/alns/completas/sintonia/piloto_740_4inst_20260919_000406/` (com conversão de texto
desligada no `.gitattributes` para preservar os hashes). O resto é ignorado. Uma campanha nova
não precisa de regra de ignore; precisa do commit do código e das entradas que executa.

## Acervo existente

**Registros históricos:** a tabela descreve o que foi executado ou planejado à época.
Seus parâmetros e caminhos não são instruções para iniciar uma campanha atual.

| Campanha | Local | O que é |
|---|---|---|
| `irace_final_vix_01` | `ufes/alns/completas/sintonia/` | 10 rodadas (sementes 1001 a 1010), cenário `alns_reativo_740`, treino ALG_20232 e VIX_20232, 23.981 avaliações, zero avisos de orçamento |
| `piloto_740_4inst_20260919_000406` | `ufes/alns/completas/sintonia/` | Piloto de racing do cenário vigente, 1.200 avaliações |
| `piloto_horizonte_treino_c110`, `piloto_orc_c110`, `piloto_orc_c110_g1` | `ufes/alns/completas/sensibilidade/` | Pilotos de horizonte com a config 110 de `irace_final_vix_01`, 17 e 18/09 |
| `irace_oficial_2400` | `ufes/alns/parciais/sintonia/` | Uma rodada encerrada (seis avisos de orçamento) e outra sem encerramento |
| `piloto_irace_1480_4inst_20260918`, `_r2` | `ufes/alns/parciais/sintonia/` | Planos de piloto do cenário 1480 não iniciados: ALG_20262 mudou após o congelamento |

`irace_final_vix_01` usa iniciais ligadas ao manifesto
`b456bd94253ac81e8363d83ccf9c2abb98f6744664903f95d80becdb081ea922`, não ao conjunto de produção,
e guarda fontes congeladas do layout antigo. A análise derivada fica em `derivadas/`, local e
ignorada. Campanhas antigas continuam com seus caminhos absolutos e fontes; não retomá-las com
o código atual. Os ZIPs antigos de outputs foram removidos em 19/09 por decisão do autor; o hash
de um ZIP ausente não é apresentado como verificado. Caminhos de layouts anteriores são
resolvidos por aliases; `organizar_outputs.py --por-finalidade` e `--por-problema` planejam a
migração em outra cópia. `organizar_outputs.py --indice` gera `indice.csv` sob demanda.
A aplicação da migração exige `--executar --processos-conferidos`; conferir o plano e os
processos antes de mover arquivos. Não reescrever manifestos nem fontes históricas.

## Documentação histórica

[CHANGELOG.md](../CHANGELOG.md) registra decisões passadas. Inventários de migração,
manifestos e fontes congeladas documentam o contexto original; não são guias de execução.
Se um caminho antigo deixou de existir, ajustar o consumidor ou consultar a revisão
correspondente, preservando o registro original.

Documentos retirados na consolidação permanecem no histórico Git. A revisão `372dd77`
contém, por exemplo, `docs/ACERVO_RESULTADOS.md`, `docs/OUTPUTS_COMPACTOS.md`,
`docs/MIGRACAO_UFES.md`, `docs/auditoria_artigo_sbpo2026_20260915.md` e
`docs/decisao_horizonte_20260918.md`. Consultar sem restaurá-los sobre os guias atuais:

```powershell
git ls-tree -r --name-only 372dd77 -- docs/
git show 372dd77:docs/ACERVO_RESULTADOS.md
```

As instruções recuperadas valem para a revisão e o experimento que descrevem. Para trabalho
novo, usar o [índice dos guias vigentes](../README.md#guias). Fichas de parâmetros substituídas
ficam em `docs/historico/` e não são verificadas como documentação operacional atual.
