# Resultados: mínimo necessário

Guardar evidência que permita refazer tabelas, gráficos e validação. Código e entradas
versionadas são recuperados pelo commit Git; **campanhas novas não copiam o projeto**.
Executar no checkout limpo da revisão registrada, preparado antes da campanha.
Excel, CSV, figuras, LP/MPS e trajetória integral são exportações sob demanda.

O ZIP histórico do piloto de sintonia ITC fica em
`acervo/itc/legacy/alns/irace/orcamentos_360_720_1440_2880_s101_211_307_anterior.zip`.
O índice do acervo e os inventários antigos são registros históricos; não garantem
a disponibilidade dos pacotes. As tabelas e descrições derivadas de pacotes removidos
não substituem as fontes necessárias para revalidar ou reproduzir seus resultados.

## Documentos para consulta

`outputs/` é a única raiz de saídas do projeto. A coleção explicativa tem três PDFs,
todos em `outputs/documentacao/guias/`:

| Guia | Conteúdo |
|---|---|
| `01_brkga_e_api.pdf` | Caderno da UFES com uma chave, decoder da Toy, chamada da API C++ e capítulos históricos |
| `02_alns_e_modelo_exato.pdf` | Ciclo ALNS, parâmetros selecionados, formulação MILP e solvers |
| `03_experimentos_irace_e_resultados.pdf` | Sintonia, orçamento, sementes, leitura da FO e rastreabilidade |

O caderno de abertura do guia 01 acompanha o padrão UFES de uma chave compartilhada
por aula. Os quatro capítulos anexos documentam os exemplos e as coletas de origem.
No guia 03, página 2, as quatro instâncias pertencem ao treino histórico. O protocolo
vigente usa seis. Consultar o [protocolo experimental](../docs/EXPERIMENTOS.md).

São derivados de consulta, fora do Git, com entrega local. Criar ou atualizar cópias
na pasta 03 documentação do Drive exige permissão explícita prévia do autor para a
operação e o destino, conforme o [AGENTS](../AGENTS.md#outputs-e-git).
As fontes dos guias permanecem em `docs/`. A documentação de submissão fica na
[pasta do artigo ICCSA](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).
`documentacao/acervo/guias_originais.zip` reunia dez PDFs e o material de apoio dos
exemplos. Esse pacote está ausente neste checkout. A geração completa exige o ZIP.
Para atualizar o caderno usando o volume 01 local e seu `manifesto.json`, executar
o comando do [guia do BRKGA](../docs/BRKGA_E_CPLEX.md#material-de-estudo).
O gerador confere o SHA-256 do volume e a seleção de páginas dos anexos. O manifesto
registra a abertura atual no item do volume 01 e conserva a procedência dos capítulos
históricos. Os marcadores do PDF levam ao caderno e a cada capítulo.

`documentacao/brkga/fontes_brkga/` conserva os geradores históricos, o exemplo verificado
e seu manifesto. Os dois JSONs são evidência preservada. A reprodução histórica exige
as fontes da revisão indicada pelos hashes e o PDF-base guardado no ZIP. O gerador
`scripts/analises/gerar_pdf_brkga_api.py` produz um intermediário em `.tmp/documentacao/`,
sem acrescentar um quarto PDF à coleção de consulta.

Em checkouts que ainda tenham materiais locais em `output/pdf/`, após atualizar
o código, executar `scripts/manutencao/unificar_pasta_output.ps1`. O comando junta
os arquivos ao destino canônico sem sobrescrever conteúdos divergentes e remove
somente os diretórios que ficaram vazios. Nenhuma campanha é movida.

## Gráficos para consulta

`outputs/graficos/trabalho/` reúne cópias organizadas dos gráficos explicativos:
`alns_ufes_180s/` (evolução completa, detalhe e último minuto), `brkga_chaves/`
e `historicos/`. `indice.json` registra origem, tamanho e SHA-256 de cada arquivo.
As figuras consumidas pela versão SBPO e as evidências das campanhas ficam em seus caminhos originais.
Os gráficos históricos não são reunidos estatisticamente com a campanha atual.

`scripts/analises/organizar_graficos_consulta.py` atualiza as cópias conhecidas e o
pacote `outputs/graficos/graficos_trabalho.zip`. Aceita `--raiz-adicional CAMINHO`
para consultar um checkout que contenha os gráficos locais ignorados pelo Git.
O pacote é um derivado de transferência; os gráficos correntes ficam na pasta 02 resultados do Drive.
Para novos materiais, atualizar um dos três guias ou a subpasta de gráficos do assunto,
em vez de criar PDFs explicativos soltos. Arquivos brutos continuam no acervo científico.

## Campanhas preservadas

Os pilotos ICCSA da VIX têm um manifesto em `ufes/alns/campanhas/pilotos_iccsa_vix/`
e três resumos nas pastas de campanha de ALNS e BRKGA em `itc/`. O
[inventário da transferência](acervo/ufes/derivados/pilotos_iccsa_vix/origem.json)
identifica os quatro destinos e os hashes dos arquivos originais. O consolidado e o
[diagnóstico pareado](acervo/ufes/derivados/pilotos_iccsa_vix/selecionados/diagnostico_pilotos.json)
ficam nos derivados selecionados. As tentativas completas desses pilotos
permanecem na VIX. A transferência de código para a etapa seguinte usou um Git bundle
local em `acervo/ufes/derivados/pilotos_iccsa_vix/transferencia/`.

Da revisão `b61c3076`, a Brisingr recebeu os 36 registros UFES em
`ufes/alns/campanhas/horizontes_iccsa_vix/`, as iniciais ITC em
`itc/alns/campanhas/pilotos_iccsa_vix/referencias/`, as decisões e o controle da
fila em `itc/alns/irace/iccsa2027_itc_vix_78s/` e as duas rodadas completas em
`itc/alns/irace/iccsa2027_itc_vix_78s_alns/`. Cada recibo acompanha sua coleção
ou grade TXT. O inventário identifica os quatro conjuntos, os arquivos de controle
e os resultados conferidos que acompanham o Git.
[Inventário da transferência pós-pilotos](acervo/ufes/derivados/pos_pilotos_iccsa_vix/origem.json).

Layout: `outputs/<ufes|itc>/<metodo>/{campanhas,irace}/<nome>/`.
Métodos: `solucoes_construtivas`, `alns`, `brkga`, `milp` (UFES).
O caminho é estável; estado e finalidade ficam nos metadados.

No [diagnóstico das 21 instâncias ITC](../docs/ITC2007.md#diagnóstico-das-21-instâncias-com-alns-e-brkga),
`itc/alns/campanhas/<nome>/execucoes.csv` reúne os dois métodos. Cada linha aponta para
a grade e o log do validador na pasta da respectiva campanha, quando disponíveis.

As referências atuais de sintonia UFES são o ALNS de cinco dias, concluído em
22/11/2026 com `r02_elite004`, e o BRKGA de uma chave, concluído em 01/12/2026
com `r02_elite002`. Nesta máquina, seis conjuntos anteriores de sintonia, seleção
e calibração ficam em `acervo/ufes/legacy/{alns,brkga}/`. O inventário local
`acervo/ufes/legacy/indice.json` registra os caminhos de origem e destino e o
SHA-256 de cada árvore. As junções nos caminhos históricos preservam os leitores.

Na Brisingr, `acervo/itc/legacy/` guarda as coletas anteriores do ITC.
O `indice.json` local registra origem, destino, tamanho e SHA-256 de cada arquivo.
O acervo reúne o piloto de sintonia, o lote ALNS de 21 instâncias e suas iniciais,
as medições do construtivo, o ensaio ALNS/BRKGA em comp01/comp02 e o exemplo BRKGA na Toy.
O leitor das coleções históricas localiza as iniciais arquivadas pelo hash registrado.
O índice identifica também as fontes ausentes do piloto e do diagnóstico de 252 execuções.
Os diretórios operacionais em `outputs/itc/` e os slots de teste continuam disponíveis
para novas execuções.

A nova campanha do professor grava controle, ambiente, comprovantes das seis grades
e respectivos tempos de construção em `ufes/alns/irace/professor_14dias_controle/`.
Cada método tem uma pasta `ufes/<metodo>/irace/professor_14dias_<metodo>/`, com
rodadas e seleção. O lançador gera `ufes/alns/irace/professor_14dias_entrega.zip` e
verifica os hashes antes de apresentar o arquivo para envio.

| Consultar no ZIP do professor | O que contém |
|---|---|
| `entrega.json` | Estado completo ou parcial, commit, quantidade de avaliações por método e etapa e inventário SHA-256 |
| `resultados_e_tempos.csv` | Uma linha por avaliação concluída, com método, etapa, rodada quando aplicável, configuração, instância, semente, factibilidade, FO no prazo, limite e tempo contabilizado |
| Pastas de controle, entradas e código | Máquina, sistema, CPU, dependências, instruções de compilação e DLL, código executado, instâncias, grades, pesos e sementes de construção |
| `sintonia/` e `selecao/` de cada método | Espaço de parâmetros, sementes do irace e do algoritmo, orçamento solicitado e realizado das rodadas encerradas, checkpoints R, elites, tentativas, logs, registros canônicos, ranking e decisão quando concluída |

Para reconferir um ZIP recebido, passe seu caminho à ferramenta na raiz do checkout:

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.entrega_irace_ufes "C:\PTH\professor_14dias_entrega.zip"
```

Para as referências exatas UFES, a campanha MILP guarda os registros canônicos em
`resultados/` e as tabelas `analise/execucoes.csv` e `analise/referencias.csv`.
A primeira tem uma linha por combinação prevista de solver, instância e semente.
A segunda reúne os certificados e limites por instância. Preservar também as referências das aulas
fixas identificadas no manifesto. Consultar o
[protocolo das referências exatas](../docs/BRKGA_E_CPLEX.md#referências-exatas-nas-instâncias-ufes).

A sequência VIX de cinco dias por método usa três pastas: controle/preparação em
`ufes/alns/irace/irace_ufes_sequencia_5dias/`, ALNS em
`ufes/alns/irace/alns_ufes_11_vix_5dias/` e BRKGA em
`ufes/brkga/irace/brkga_api_ufes_vix_5dias/`. Preservar e transferir as três completas.
Consultar [protocolo e arquivos](../docs/EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix).

| Conservar | Necessidade |
|---|---|
| Manifesto/plano, catálogo e estado | Matriz prevista, protocolo, sementes, commit, ambiente, parâmetros e hashes |
| Registros de resultados (TXT/JSON no ALNS-ITC; SQLite nos demais) | Todas as repetições, FO e componentes, factibilidade, orçamento, tempos e melhor grade por execução |
| Iniciais compartilhadas e manifesto | Revalidar a origem, preservar fixações e contabilizar construção |
| Eventos da melhor FO factível | Curvas por tempo, sem trajetória completa de cada iteração |
| `irace.Rdata` e log por tentativa | Auditar sintonia, elites, sementes e encerramento |
| Metadados de conclusão/tentativa | Verificar integridade e retomar sem duplicar observações |

Comparação temporal acrescenta somente a ordem pareada e o comprovante de construção
(máquina, ambiente, revisão, custo e hashes).
Pilotos de calibração guardam um JSON de medições agregadas. O piloto isolado ALNS UFES
dos onze parâmetros conserva também a coleção de registros e as iniciais em `_auxiliares/`.
Preservar a pasta inteira antes de reutilizar o slot quando fundamentar uma decisão.
A sensibilidade UFES
guarda catálogo, estado e um resumo com parâmetros comuns, controles, diferenças
pareadas, componentes, candidatas parciais e melhorias; dispensa grades e trajetória integral.

Não guardar só campeões na avaliação: média, desvio, testes e robustez exigem **todas as
sementes**. O racing conserva resumos de todas as avaliações e a melhor grade elegível por
instância; a seleção e avaliação conservam grades finais mínimas por repetição.
Metadados de integridade e controle não são cópias de resultados.

`--preservar NOME` exige revisão commitada e limpa no escopo experimental. Nenhum commit
é criado automaticamente. Estado `completa` significa matriz cumprida; factibilidade e
papel científico são campos separados. Retomar usa revisão e ambiente originais.

## Estudo dos construtivos

O estudo de construtivos usa `ufes/solucoes_construtivas/campanhas/<nome>/` e mantém
`manifesto_estudo.json`, a coleção SQLite em `resultados/`, `execucoes.csv` e os resumos.
Cada registro `execucao_construtivo` v1 contém grade, avaliação, medidas, semente e hash
do manifesto. Os leitores `listar_registros`/`ler_registro` acessam essa coleção.
O CSV é conferido contra as medidas e hashes dos registros antes da análise ou retomada.
Essas grades são evidência do estudo. A promoção explícita pelo script
`scripts/experimentos/selecionar_iniciais_construtivos.py` revalida as selecionadas e cria
um conjunto citável novo, sem reconstruir grades nem alterar os registros do estudo. Comandos e critérios
no [guia de experimentos](../docs/EXPERIMENTOS.md#estudo-dos-construtivos-ufes).

## Referência Manual das grades UFES

O processo de reconstrução das grades institucionais de Vitória está isolado em
[`ufes/referencia_ufes/`](ufes/referencia_ufes/README.md). Essa pasta reúne os scripts
específicos, escolhas de sala, soluções, parcelas da FO, planilhas e valores LaTeX usados
na versão SBPO preservada e na dissertação. As entradas aprovadas e o avaliador canônico são dependências
compartilhadas, lidas sem alteração. A reconstrução não é uma campanha de ALNS nem gera
iniciais para os algoritmos. Histórico e conferências antigas ficam separados das saídas
atuais. Os hashes e a validação completa sustentam a publicação da coluna Manual.

## Iniciais

O piloto temporal ALNS na Brisingr está preservado integralmente em
`ufes/alns/campanhas/piloto_calibracao_brisingr_20261115/`: `vazao_180s/` contém 24
execuções e `confirmacao_180s/` contém oito. Cada pasta inclui registros canônicos,
iniciais, resumo, auditoria por reavaliação e hashes da cópia. A raiz reúne a estimativa
de orçamento e o espaço efetivo de parâmetros. É evidência de calibração no treino,
sem racing ou avaliação final; não depende da retenção do slot `.tmp/testes/`.

A coleção versionada das quatro instâncias históricas de treino está em
`outputs/ufes/solucoes_construtivas/iniciais_fo_gulosa_treino_100/construtivos/`:
quatro `melhor.json`, `manifesto.json` e `selecao.json`. São as melhores grades factíveis
de `fo_gulosa_cpp` entre as 100 sementes do treino, com menor semente no empate.
O manifesto congela os hashes; a seleção conserva commit, ambiente, parâmetros e referências
aos registros de origem. A coleção completa do estudo permanece como evidência das 1.600
execuções. O plano-base conserva essas quatro iniciais. Para localizar as iniciais,
recibos, sementes e resultados da campanha VIX de cinco dias, consultar o
[registro da sequência](../docs/PENDENCIAS.md#situação-da-sequência-vix-e-próximos-passos).

UFES: `outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/`,
versionado, semente 42, para as entradas históricas. Esse conjunto não é compatível
com o conjunto atual de instâncias reais; gerar novos conjuntos explicitamente no fluxo
do estudo, sem alterar os históricos. Iniciais novas são objetos compartilhados por SHA-256, sem cópia
por campanha. ITC usa `outputs/itc/solucoes_construtivas/compartilhadas/objetos/` e índice.
O carregador confere entrada, modelo, pesos, semente e factibilidade; não reconstrói nem
edita manifestos para aceitar divergências. Transferir os objetos referenciados junto dos
resultados. Tempos de construção usados em comparação temporal devem ser da mesma máquina.

## Registros

Usar `timetable.experiments.registros.{listar_registros,ler_registro,registro_existe}`.
Nas novas execuções ALNS-ITC, `<base>/<instância>/<run_id>.json` contém os metadados
e `<run_id>.txt`, ao lado, contém a melhor grade factível no formato oficial.
O JSON referencia o TXT por nome e SHA-256; a inicial continua compartilhada por referência.
Não se grava SQLite nesses resultados. Transferir TXT, JSON e iniciais referenciadas juntos.

Os demais métodos continuam usando SQLite, com transações, deduplicação e hashes.
Neles, e em resultados históricos ALNS-ITC, o identificador JSON pode ser lógico,
sem arquivo físico. Não copiar um ponteiro isolado. Os leitores aceitam todos esses
formatos e os preservados V1/V2, sem converter nem reescrever resultados antigos.

Para derivar o CSV canônico de execuções já lidas, usar
`timetable.experiments.registros.exportar_tabela(registros, destino)`.
A exportação é atômica e não altera os registros de origem.

O perfil `compacto` é padrão: configurações, pesos, ambiente, sementes, FO e componentes,
factibilidade, faltantes, parada, orçamento, tempos, eventos e grade mínima.
`diagnostico` acrescenta trajetória completa (no JSON do ALNS-ITC, comprimida na
coleção SQLite dos demais); usar apenas quando necessária.

O fluxo temporal `alns_ufes_11` usa diagnóstico para conservar a evidência dos pilotos
e de cada avaliação do irace. Guarda FO e seis componentes, factibilidade, faltantes,
grade da incumbente, eventos de melhoria, trajetória, operadores, tempos de busca,
preparação e construção creditada. `cronograma_efetivo` identifica T0, Tmin, taxa e
horizonte. `parametros_alns` conserva os valores executados; `protocolo` distingue
semente ALNS, rodada e semente irace. O snapshot identifica código, ambiente, pesos,
entrada e inicial pelos respectivos metadados e hashes.

No racing temporal, cada avaliação tem coleção em
`rodadas/rNN/avaliacoes/<id>/tentativas/<n>/` e recibo `conclusao.json`. Esse recibo
valida o registro pelo hash antes de reutilizar o cache. Conservar a pasta completa
da campanha, incluindo `irace.Rdata`, logs, CSV de sementes/elites e iniciais referenciadas.

O piloto diagnóstico isolado escreve em `.tmp/testes/ufes/alns/desempenho/atual/`.
Seu `resumo.json` aponta `artefatos_base`, os identificadores de `medicoes[].registro`
e os arquivos/hashes das iniciais. Esses identificadores devem ser lidos com
`ler_registro(atual / artefatos_base / registro)`. Antes de reutilizar o slot,
preservar a pasta inteira que sustenta uma decisão experimental; copiar somente
`resumo.json` ou um identificador lógico perde a coleção e as iniciais. O slot não
é armazenamento permanente de evidência científica.

### Histórico da melhor FO factível

ALNS conserva `alns.historico_fo`: pontos inicial, melhoria e final, com iteração,
`tempo_s`, FO, `hard_ok` e faltantes. BRKGA conserva `eventos_melhoria` com geração e tempo.
MILP conserva incumbentes, bound e tempos disponíveis pelo solver.

Desenhar degraus da melhor factível, filtrando `hard_ok=true` e zero faltantes. O relógio
ALNS começa após avaliar a inicial e exclui carga, construção e persistência; a comparação
temporal soma a preparação e a construção creditada. Não atribuir melhorias posteriores
ao limite à qualidade naquele limite. Não agregar FOs brutas de instâncias diferentes.

## Consultar um resultado

O lote UFES de 20 sementes usa `outputs/ufes/alns/campanhas/<nome>/`, com plano,
catálogo, estado e `resultados/colecao.sqlite3`. Seus derivados `execucoes.csv`,
`eventos_fo.csv` e `resumo.json`/`resumo.csv` são atualizados durante a execução e podem
ser refeitos com `scripts/experimentos/executar_alns_ufes.py --resumir NOME`.
As linhas identificam instância, partição, semente, tentativa e conclusão; tentativas
parciais são conservadas, mas não entram nas estatísticas de repetições concluídas.
O protocolo legado v2 registra 180 s de busca, sem teto de iterações, e cronograma
térmico de 740. O lote de 1480 pertence ao protocolo v1, preservado sem conversão.
Esse executor usa `r03_c374`, não a nova sintonia temporal de onze parâmetros.
Comandos e alcance: [experimentos](../docs/EXPERIMENTOS.md#lote-legado-ufes-com-20-sementes).

Na comparação de chaves BRKGA, o BAT local encaminha ao checkout isolado da coleta.
Consultar seu `outputs/ufes/brkga/campanhas/<nome>/`, não o do desenvolvimento.
Preservar a pasta completa e as referências; perfis Local e VIX mantêm campanhas separadas.

```powershell
.\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py outputs/ufes/alns/testes/atual/resultados/toy_UFES/ultimo.json
.\.venv\Scripts\python.exe scripts/analises/consultar_irace.py PASTA_DA_TENTATIVA
```

Conferir FO por componente, factibilidade, faltantes, orçamento realizado e parada.
No irace, `--avaliacoes` lista avaliações; `--metadado execucao` consulta o estado.
Leitura e exportação reutilizam entradas locais com o hash registrado, exigindo
avaliador compatível. Se faltarem esses bytes, consultar o checkout histórico preparado.
Versões adicionais permanecem nos pacotes do acervo, sem cópia expandida permanente.

## Exportar derivados

Os derivados para consulta são entregues localmente. Quando o autor autorizar a
operação e o destino no Drive, usar a subpasta do assunto na
[pasta do projeto](https://drive.google.com/drive/folders/1D5z7F_GYXdZvYi5VDixtBNzm6Vk74Mrp).
As subpastas são 01 parâmetros, 02 resultados, 03 documentação, 04 dados e 05 referências compartilhadas.
Manter uma versão corrente por documento. Os PDFs ALNS/BRKGA/MILP da pasta 03 são
derivados dos guias do repositório; atualizar o guia antes de regenerá-los.
O envio é feito pela conexão do assistente; os executores locais não sincronizam o
Drive automaticamente. O Drive não substitui a coleção canônica nem seus metadados.

```powershell
.\.venv\Scripts\python.exe scripts/analises/reexportar_resultado.py REGISTRO --formatos excel csv
```

`--saida PASTA_NOVA` preserva uma exportação; `origem.json` liga registro, campanha,
parâmetros e hashes aos derivados. `--instancia` exige os mesmos bytes; `--fontes` permite
usar o avaliador da revisão correspondente. Tabelas e figuras publicadas têm uma única
versão corrente e sua procedência. Os derivados provisórios da versão SBPO fazem parte do acervo.

O formato `excel` atende ALNS/BRKGA dos modelos UFES e ITC, além do MILP UFES.
ALNS/BRKGA produzem Salas, Curriculos, Professores e Análise FO; MILP acrescenta
Resumo MILP, com os certificados do solver. A exportação usa a grade final salva,
confere sua factibilidade e aplica apenas as regras do respectivo problema.

### Exportar solução ITC

O ALNS-ITC salva o TXT oficial automaticamente, sem opção adicional:

```text
outputs/itc/alns/testes/atual/resultados/<instancia>/<run_id>.txt
outputs/itc/alns/campanhas/<campanha>/resultados/<instancia>/<run_id>.txt
```

O JSON ao lado guarda a FO e a procedência; o TXT guarda somente a melhor grade
factível daquela execução. Para a CLI com `--seed 7`, o nome é `seed7.txt`.
Executores de comparação podem usar outras subpastas, sempre com TXT ao lado do JSON.

Para resultados antigos em SQLite, para BRKGA ou para obter uma cópia em outro destino:

```powershell
.\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py REGISTRO --exportar-itc grade.out
```

`grade.out` é texto simples no padrão `disciplina sala dia período`, sem cabeçalho,
com índices iniciados em zero. Também pode se chamar `grade.txt` ou `grade.sol`.
No comando de exportação, o arquivo precisa ser novo e sua pasta já deve existir.
A grade é revalidada antes de escrever. A conferência externa exige executar o C++ oficial
com a instância e a grade, seguindo o [guia ITC](../docs/ITC2007.md#validação-reproduzível).

Esse formato de quatro campos é exclusivo do ITC. A grade UFES inclui também a
identidade de cada aula, o professor escolhido e o tipo de recurso, preservados no
registro canônico. Atualmente não há opção dedicada de exportação TXT da grade UFES;
PDF/Excel e registros JSON/SQLite não devem ser confundidos com um TXT para o validador ITC.

### Horários das melhores execuções do irace

```powershell
.\.venv\Scripts\python.exe scripts/analises/gerar_horarios_irace.py PASTA_CAMPANHA --saida horarios.xlsx
```

Exporta campeões de treino, não uma configuração vencedora por média. Campanhas antigas
sem grade original precisam de reprodução explícita na revisão registrada, identificada
como reprodução. `--sobrescrever` atualiza as grades no mesmo arquivo, preservando as
alocações e abas de evidência, sem criar versões antigas. Não executar novo racing para exportar.

## Testes

Algoritmos: `outputs/<problema>/<metodo>/testes/{atual,falha}/`.
Ferramentas/pytest: `.tmp/testes/<problema>/<metodo>/<sanidade|desempenho|diagnostico>/`.

O diagnóstico do ALNS reativo UFES guarda `resumo.json`, log e metadados do slot:
FO por componente, melhorias, factibilidade, sementes e estatísticas dos operadores.
Não grava grades, trajetórias integrais nem cópias do projeto. O slot pode ser reutilizado para outro diagnóstico.
Slots marcados por `politica.json` guardam uma conclusão e uma falha; a execução usa
`em_execucao`. Não guardar observação científica única em slot substituível.
O gerenciador `scripts/manutencao/teste_rapido.py` aceita `{saida}` para logs/XML.
Remover lock após queda só depois de conferir processos.

## Transferir e arquivar

Transferir campanha, coleção e iniciais referenciadas. Git transfere código/entradas;
não transferir `.venv` nem cache temporário. `scripts/manutencao/fechar_campanha.py` e
`scripts/manutencao/acervo.py` verificam pacotes por hash.
Pacotes existentes preservam suas fontes e ressalvas: não são guias do estado atual.
Uma cópia expandida pode ser removida quando todos os seus arquivos correspondem ao
pacote íntegro e nenhum consumidor depende dela. Não apagar resultados únicos pelo tamanho.

### Migrar outro checkout

`python scripts/manutencao/reorganizar_outputs.py` mostra o plano; `--aplicar` confere
hashes e move para os caminhos estáveis. Leitores resolvem aliases de caminhos preservados.
Localizar: `python scripts/manutencao/organizar_outputs.py --localizar NOME`.

## Git

As exceções de `.gitignore` mantêm iniciais históricas de produção, índice e pacotes
nominais do acervo, procedências/selecionados de derivados e a referência Manual.
Não versionar testes, caches ou árvores expandidas. Preservar os commits científicos
acessíveis no repositório; um hash sem seu commit não permite reprodução.
Decisões metodológicas ficam em [CHANGELOG](../CHANGELOG.md).
