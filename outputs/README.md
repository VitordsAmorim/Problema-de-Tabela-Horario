# Resultados: mínimo necessário

Guardar evidência que permita refazer tabelas, gráficos e validação. Código e entradas
versionadas são recuperados pelo commit Git; **campanhas novas não copiam o projeto**.
Executar no checkout limpo da revisão registrada, preparado antes da campanha.
Excel, CSV, figuras, LP/MPS e trajetória integral são exportações sob demanda.

## Campanhas preservadas

Layout: `outputs/<ufes|itc>/<metodo>/{campanhas,irace}/<nome>/`.
Métodos: `solucoes_construtivas`, `alns`, `brkga`, `milp` (UFES).
O caminho é estável; estado e finalidade ficam nos metadados.

| Conservar | Necessidade |
|---|---|
| Manifesto/plano, catálogo e estado | Matriz prevista, protocolo, sementes, commit, ambiente, parâmetros e hashes |
| Coleção SQLite de resultados | Todas as repetições, FO e componentes, factibilidade, orçamento, tempos e grade final mínima |
| Iniciais compartilhadas e manifesto | Revalidar a origem, preservar fixações e contabilizar construção |
| Eventos da melhor FO factível | Curvas por tempo, sem trajetória completa de cada iteração |
| `irace.Rdata` e log por tentativa | Auditar sintonia, elites, sementes e encerramento |
| Metadados de conclusão/tentativa | Verificar integridade e retomar sem duplicar observações |

Comparação temporal acrescenta somente a ordem pareada e o comprovante de construção
(máquina, ambiente, revisão, custo e hashes). A ablação compartilha iniciais e usa dois
controles na mesma matriz; não guarda cópias do projeto.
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
Essas grades são evidência do estudo; não substituem iniciais oficiais. Comandos e critérios
no [guia de experimentos](../docs/EXPERIMENTOS.md#estudo-dos-construtivos-ufes).


## Iniciais

O piloto temporal ALNS na Brisingr está preservado integralmente em
`ufes/alns/campanhas/piloto_calibracao_brisingr_20261115/`: `vazao_180s/` contém 24
execuções e `confirmacao_180s/` contém oito. Cada pasta inclui registros canônicos,
iniciais, resumo, auditoria por reavaliação e hashes da cópia. A raiz reúne a estimativa
de orçamento e o espaço efetivo de parâmetros. É evidência de calibração no treino,
sem racing ou avaliação final; não depende da retenção do slot `.tmp/testes/`.

O próximo irace UFES usa `ufes/solucoes_construtivas/iniciais_fo_gulosa_treino_100/construtivos/`,
versionado: quatro grades de `fo_gulosa_cpp`, menor FO factível e menor seed no empate,
com manifesto e procedência. Caminhos, hashes e seeds estão no plano dos onze parâmetros.
UFES histórico: `outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/`,
versionado, semente 42. Iniciais novas são objetos compartilhados por SHA-256, sem cópia
por campanha. ITC usa `outputs/itc/solucoes_construtivas/compartilhadas/objetos/` e índice.
O carregador confere entrada, modelo, pesos, semente e factibilidade; não reconstrói nem
edita manifestos para aceitar divergências. Transferir os objetos referenciados junto dos
resultados. Tempos de construção usados em comparação temporal devem ser da mesma máquina.

## Registros

Usar `timetable.experiments.registros.{listar_registros,ler_registro,registro_existe}`.
Um identificador `<coleção>/<instância>/<run_id>.json` pode ser lógico, sem JSON físico.
Não copiar um ponteiro isolado. Os leitores aceitam os formatos preservados V1/V2;
a escrita corrente é SQLite, com transações, deduplicação e hashes.

Para derivar o CSV canônico de execuções já lidas, usar
`timetable.experiments.registros.exportar_tabela(registros, destino)`.
A exportação é atômica e não altera os registros de origem.

O perfil `compacto` é padrão: configurações, pesos, ambiente, sementes, FO e componentes,
factibilidade, faltantes, parada, orçamento, tempos, eventos e grade mínima.
`diagnostico` acrescenta trajetória completa comprimida; usar apenas quando necessária.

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
O plano registra 1480 iterações com resfriamento original de 740 e referências às
iniciais existentes. Comandos e alcance: [experimentos](../docs/EXPERIMENTOS.md).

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

```powershell
.\.venv\Scripts\python.exe scripts/analises/reexportar_resultado.py REGISTRO --formatos excel csv
```

`--saida PASTA_NOVA` preserva uma exportação; `origem.json` liga registro, campanha,
parâmetros e hashes aos derivados. `--instancia` exige os mesmos bytes; `--fontes` permite
usar o avaliador da revisão correspondente. Tabelas e figuras publicadas têm uma única
versão corrente e sua procedência. Os derivados provisórios do artigo são rascunhos.

O formato `excel` atende ALNS/BRKGA dos modelos UFES e ITC, além do MILP UFES.
ALNS/BRKGA produzem Salas, Curriculos, Professores e Análise FO; MILP acrescenta
Resumo MILP, com os certificados do solver. A exportação usa a grade final salva,
confere sua factibilidade e aplica apenas as regras do respectivo problema.

### Exportar solução ITC

```powershell
.\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py REGISTRO --exportar-itc grade.out
```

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

O diagnóstico pareado UFES guarda `resumo.json`, log e metadados do slot:
FO por componente, melhorias, factibilidade, sementes e estatísticas dos operadores.
Não grava grades, trajetórias integrais nem cópias do projeto. É exploratório e substituível;
a ablação confirmatória permanece em campanha preservada.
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

As exceções de `.gitignore` mantêm iniciais de produção, índice e pacotes nominais do acervo.
Não versionar testes, caches ou árvores expandidas. Preservar os commits científicos
acessíveis no repositório; um hash sem seu commit não permite reprodução.
Decisões metodológicas ficam em [CHANGELOG](../CHANGELOG.md).
