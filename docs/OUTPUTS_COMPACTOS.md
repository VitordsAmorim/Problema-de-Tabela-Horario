# Contrato dos outputs compactos

Desde 22/09/2026, campanhas gerenciadas usam
`outputs/<problema>/<metodo>/<estado>/<finalidade>/<campanha>/`.
Os registros datados abaixo documentam os layouts anteriores; seus caminhos são
resolvidos por aliases, sem reescrever manifestos e fontes congeladas. A migração
foi inventariada em `outputs/migracao_finalidades_20260922.json`, retirado após a
reorganização por decisão do autor. O catálogo e os manifestos permanecem nas campanhas.

## Formato vigente desde 19/09/2026

Novas campanhas preservadas usam uma revisão commitada do código e das entradas.
O lançamento recusa mudanças relevantes ainda não commitadas, incluindo arquivos novos.
O identificador do commit, hashes, parâmetros efetivos, pesos, sementes e ambiente ficam
no manifesto e nos registros. Nenhum commit é criado automaticamente.

O processo reinicia importando exclusivamente os arquivos do commit. A árvore fica no
cache temporário `%TEMP%/timetable-revisoes/<repositório>/<commit>/`, compartilhado entre
campanhas da mesma revisão, fora de outputs. Não existem novos `fontes/` ou `fontes.zip`
nas campanhas. O cache pode ser removido quando não houver execuções usando a revisão;
ele é reconstruível pelo Git. O commit precisa permanecer acessível no repositório.
Testes descartáveis continuam aceitando o checkout em edição, sem copiar fontes.

Cada inicial é preservada uma única vez no conjunto compartilhado. As iniciais científicas
existentes são reutilizadas pelos mesmos bytes; outras entradas são guardadas por SHA-256
em `outputs/ufes/iniciais/objetos/`. A campanha conserva somente
`construtivos/manifesto.json`, com origem relativa, hash, semente, instância e modelo.
O carregamento verifica os hashes e a factibilidade, sem reconstrução implícita.
Nas campanhas novas, a coleção também referencia a grade inicial e os diagnósticos
da construção, em vez de repetir esses dados dentro dos resultados.
Ao transferir uma campanha, inclua as iniciais referenciadas e o repositório com o commit.

O ALNS grava `colecao.sqlite3`: tabelas de resultados, grades finais mínimas,
configurações compartilhadas e detalhes dos campeões. É um arquivo SQLite da biblioteca
padrão do Python, com gravação transacional, concorrência e verificação de hashes.
São mantidas todas as sementes e grades da avaliação final. O perfil `compacto` conserva
componentes da FO, factibilidade, orçamento, tempos, métricas e eventos de melhoria;
`diagnostico` conserva também a trajetória integral. Planilhas e figuras são sob demanda.

`listar_registros(base)` devolve identificadores lógicos no formato anterior
`instancia/run_id.json`; use `ler_registro` para lê-los e `registro_existe` para consultá-los.
Não existem arquivos individuais nem ponteiros no formato novo. O leitor mantém V1/V2
sem converter os históricos. `consolidar_registros` valida a coleção nova e mantém a
consolidação anterior exclusivamente para coleções antigas.

No irace, cada tentativa conserva `resultados.jsonl.gz`, `configuracoes.jsonl.gz`,
`solucoes.json` com os campeões originais e seu `irace.Rdata`, além dos metadados de execução.
O racing continua distinto da avaliação final. Logs por execução dos pilotos e estudos
deixam de ser gerados no perfil comum; o modo de perfilamento conserva seus diagnósticos.

Os ZIPs existentes em outputs foram removidos por autorização explícita, registrada em
[REGISTRO_REMOCAO_ZIPS_20260919.json](REGISTRO_REMOCAO_ZIPS_20260919.json).
Manifestos, fontes extraídas, resultados e iniciais históricos não foram reescritos.
Onde a árvore extraída permanece, sua integridade é conferida pelos hashes originais.
Um ZIP removido não é declarado íntegro nem restaurado implicitamente.
Três pilotos antigos não tinham a árvore de fontes extraída: seus resultados permanecem,
mas a auditoria com aquelas fontes depende de recuperar o código correspondente de outra
origem. O inventário identifica esses casos; nenhuma identidade histórica foi alterada.

Validação desta implementação: 781 testes da suíte completa aprovados; após o ajuste
final de recuperação de uma coleção vazia, dez testes específicos também aprovados.
As 31 declarações documentais foram conferidas contra o código. O teste real de dez
sementes Toy (42–51) revalidou todas as grades: a coleção ocupou 98.304 bytes em um arquivo,
contra 3.283.392 bytes dos JSONs completos V1 equivalentes, redução de 97,01%.
Essa comparação mede os registros, não todo o acervo nem o formato V2 já compactado.
O controle de semente 42 preservou solução e trajetória exatas: FO 40 → 35, factível,
740 iterações, 11 aulas alteradas, custo 35 em estabilidade de horário e zero nos
outros cinco componentes. ALNS: 2,290 s; total sem construção: 2,739 s.
A entrada do controle foi selecionada pelo hash da referência, pois o Toy corrente
tem bytes diferentes. Nenhuma inicial de produção foi reconstruída.
Evidência substituível: `outputs/ufes/alns/testes/desempenho/atual/validacao_outputs.json`.

As seções datadas abaixo documentam o formato anterior e suas medições.

Implementação de 17/09/2026. O modelo UFES e os algoritmos não foram alterados.
O leitor aceita os registros anteriores; a migração de pastas não converte nem regrava
fontes, iniciais ou resultados históricos. Organização: [outputs](../outputs/README.md).

## Revisão da hierarquia em 18/09/2026

Destinos atuais: `outputs/<ufes|itc>/<metodo>/<estado>/<campanha>/`.
Construções isoladas usam `iniciais` no lugar do método. Os conjuntos compartilhados
continuam separados das cópias congeladas dentro das campanhas. O identificador
`itc2007_cbctt` permanece aceito e é armazenado na pasta `itc`, sem converter metadados.

Foram migrados 740 arquivos sem alterar seus bytes, incluindo os três pilotos recentes.
O inventário de 18/09 (`outputs/migracao_layout_20260918.json`) foi retirado após a
reorganização; o inventário de 17/09 foi preservado.
Índice, leitores, fechamento, CLI, pilotos, estudo fatorial e orquestração usam a nova
hierarquia. Caminhos anteriores são traduzidos pelo catálogo. Slots de teste permanecem
substituíveis: o inventário atesta seus bytes no momento da migração, não após novos testes.
As interfaces explícitas de pacotes/publicação `arquivo/` e `results/` continuam compatíveis;
não são destinos das novas execuções. Documentação renderizada usa `docs/gerados/`.

Validação: suíte completa com 741 testes aprovados e duas falhas preexistentes: pesos
ausentes em `ALG_20262.txt` e quatro divergências documentais relacionadas ao horizonte
740/1480. Essas alterações prévias não foram modificadas para ocultar falhas.
Após os ajustes finais, 82 testes direcionados de armazenamento, catálogo, migração,
registros e fechamento passaram; sintaxe Python e PowerShell também conferida.
Controle Toy com Python 3.11.9, hashseed 0, sementes 42 e 740 iterações: solução e
trajetória idênticas à referência, factível, FO 40 → 35, 11 aulas alteradas; custo 35
em estabilidade de horário e zero nos outros cinco componentes. ALNS: 4,118 s;
total sem construção: 5,073 s. Evidência substituível:
`outputs/ufes/alns/testes/diagnostico/atual/validacao.json`.

## Cinco mudanças

1. Hierarquia por problema, método e conclusão (revisada em 18/09); índice reconstruível.
2. Plano anterior à execução, com propósito, matriz esperada e estados verificáveis.
3. Registros V2 compactos, compartilhamento por hash e compressão ao consolidar.
4. Retenção limitada dos testes e captura original dos melhores resultados do irace.
5. Migração conferida por SHA-256, leitores compatíveis e controles de regressão.

## Dados que permanecem

Cada avaliação oficial conserva semente ALNS, vínculo à inicial e sua semente, instância,
parâmetros, pesos, ambiente/código, FO e parcelas, penalidades, factibilidade, aulas faltantes,
tempos, orçamento solicitado/executado e motivo da parada. As alocações finais mínimas
continuam disponíveis para revalidar cada execução: guardar somente FO não seria suficiente.

Os detalhes explicativos extensos são mantidos para o campeão elegível de cada grupo de
instância, inicial, configuração e modelo/pesos. Cortes de orçamento não vencem uma execução
elegível. Empates são resolvidos deterministicamente; não misturar campanhas/protocolos.
O perfil compacto mantém eventos de melhoria e métricas calculadas da trajetória real.
Ele não inventa os pontos intermediários descartados. Para estudá-los, executar em perfil
diagnóstico, que conserva a trajetória integral comprimida.

### Histórico da melhor FO factível

Novas execuções ALNS também preservam `alns.historico_fo` nos dois perfis.
Cada avaliação capturada pelo irace guarda o mesmo campo `historico_fo` na linha
de `resultados.jsonl.gz`, inclusive quando não vence a seleção de melhores grades.
O histórico contém pontos com `tipo` (`inicial`, `melhoria`, `final`), `iteracao`,
`tempo_s`, `objetivo`, `hard_ok` e `nao_alocadas`:

- Inicial: iteração e tempo zero, com a FO e a factibilidade da solução inicial.
- Melhoria: somente uma nova incumbente factível, com a iteração e o instante
  em que sua cópia foi preservada. A primeira solução factível também conta.
- Final: estado restaurado e validado, mesmo quando não houve nenhuma melhoria.

`tempo_s` usa o relógio monotônico do orçamento ALNS, iniciado após a avaliação
inicial, e termina após a validação final. Exclui carregar a instância/construção
e persistir o resultado; não é o tempo total do target-runner. Com interrupção
dentro de uma iteração, o ponto final usa a maior iteração concluída ou com melhoria
registrada; `orcamento.iteracoes_executadas` continua contando somente as concluídas.

Para os gráficos, filtrar `hard_ok = true` e `nao_alocadas = 0` e desenhar degraus,
mantendo cada FO até o próximo ponto. A inicial parcial fica registrada, mas não deve
ser tratada como incumbente factível. O ponto final estende o último patamar até o
término. Assim é possível medir o tempo e as iterações sem melhoria no trecho observado.
Não confundir essa curva com a FO corrente, que pode piorar durante a busca.

Sementes, instância, parâmetros e orçamento continuam no envelope da execução.
Comparar curvas de sementes da mesma configuração e instância; não agregar FOs brutas
de instâncias diferentes. Registros antigos sem `historico_fo` permanecem legíveis;
o tempo de cada melhoria não pode ser recuperado a partir do tempo total.

Novos construtivos guardam resumo dos quatro candidatos e detalhes completos somente do
escolhido, uma vez. Os arquivos de produção existentes continuam idênticos e citáveis.

## Formato e leitura

O registro individual V2 referencia objetos em `_compartilhados/` por SHA-256. Ao consolidar,
os registros passam a `registros.jsonl.gz`, com ponteiros pequenos nos caminhos individuais
para retomada e compatibilidade. Grades usam colunas e linhas sem repetir os nomes dos campos.
Todos esses arquivos formam uma coleção: não copiar somente o ponteiro.

```powershell
.\.venv\Scripts\python.exe scripts/analises/consultar_resultado.py `
    outputs/ufes/alns/testes/sanidade/atual/resultados/toy_UFES/ultimo.json
```

A API `ler_registro(path, detalhar=False)` devolve o envelope expandido, incluindo grade e
resumo. `detalhar=True` recupera o detalhe do campeão ou reavalia com o modelo/entrada
compatíveis, conferindo hashes, FO, parcelas e contagens. Não serve para reinterpretar
resultados históricos com uma métrica diferente. Para estes, usar suas fontes congeladas.

`resultados.csv` é derivado, não substitui grades nem metadados. `manifesto.json` não é
um log redundante: vincula os resultados ao experimento. Seu tamanho é pequeno comparado
à duplicação de trajetórias e descrições das restrições em cada execução.

## Irace e avaliação final são diferentes

Cada tentativa de sintonia registra uma linha de resumo por avaliação, configurações
deduplicadas e a grade original do melhor resultado elegível por instância. O Rdata permanece
para auditar o racing. O exportador utiliza a grade capturada sem executar novamente o ALNS.
Campanhas históricas sem grades continuam identificadas como reproduções, não originais.
As dez rodadas do configurador não são dez sementes ALNS de avaliação final.

## Testes e segurança

Teste padrão é substituível; preservar requer nome/protocolo explícito. Os slots são
`sanidade`, `desempenho` e `diagnostico`, por problema/algoritmo. O nome antigo da categoria
é apenas roteamento, não abre infinitas pastas. A última conclusão só é substituída após
sucesso; conserva-se somente a última falha. O gerenciador recusa links e pastas sem marcação.

O `teste_rapido.py` mantém o final do log limitado a 1 MiB. Para `python -m pytest`, usa
fixtures temporárias fora de outputs, apagadas após a execução; JUnit e log permanecem.
Não colocar dados científicos únicos em áreas de teste. Um diagnóstico substitui outro
diagnóstico: copie explicitamente a evidência relevante para uma campanha antes de continuar.

O catálogo considera completa somente a matriz planejada validada. Factibilidade e propósito
ficam separados: uma sintonia concluída não vira avaliação final. Parciais não são removidas
por tamanho/idade. Não promova uma campanha cortada simplesmente por conter arquivos.

## Validação e medição

Controle de 17/09/2026: dez execuções Toy reais, sementes ALNS 42–51, inicial seed 42,
Python 3.11.9, PYTHONHASHSEED=0, 740 iterações e parâmetros da referência congelada.
As dez grades finais foram reconstituídas e revalidadas com os mesmos componentes e FO.
A seed 42 manteve a solução e toda a trajetória da referência: FO 40 → 35, 11 aulas alteradas.

Os envelopes V1 equivalentes ocupariam 3.465.065 bytes; a coleção V2 completa medida ocupou
54.183 bytes (redução de 98,44%, aproximadamente 3,30 MiB → 52,9 KiB). Inclui registros,
grades, objetos compartilhados, CSV e detalhes do campeão; não inclui fontes/inputs, que
seriam comuns aos dois formatos. Esse ganho é desta medição Toy, não promessa para toda
campanha. Não foi aplicada compressão retroativa nos 486 arquivos científicos migrados.

Reproduzir o controle: `python scripts/manutencao/validar_outputs_compactos.py`.
Evidência substituível: `outputs/ufes/alns/testes/desempenho/atual/validacao_outputs.json`.

Na suíte completa desta alteração, 722 testes passaram e um teste já falhava antes:
`test_todas_instancias_registram_e_executam_pesos_aprovados` para `ALG_20262.txt`, cuja
entrada não contém o registro dos seis pesos. A entrada foi preservada; a falha não foi
ocultada nem a expectativa alterada. Após os ajustes finais de compatibilidade, os 212
testes de experimentos/interrupção passaram. As 31 conferências documentais também passaram.
Modelo, pesos operacionais e algoritmos não tiveram alterações.
