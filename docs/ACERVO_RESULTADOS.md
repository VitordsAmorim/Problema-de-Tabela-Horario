# Resultados descartáveis e citáveis

Guia consolidado em 12/09/2026. O formato dos JSONs canônicos da construção e do ALNS
permanece inalterado. Manifestos de campanha e de publicação são arquivos separados.
Nenhum algoritmo, domínio do irace, peso ou restrição foi modificado.

## Política

| Finalidade | Local e retenção |
|---|---|
| Testar e depurar | `outputs/testes/<categoria>/atual/`; substituição somente ao concluir. Falhas ficam no slot gerenciado, sem acumular versões. |
| Piloto relevante | `outputs/pilotos/<nome>/`; preservado e fechável quando compatível com o plano de parâmetros. |
| Campanha científica | `outputs/campanhas/<nome>/`; fontes e iniciais compartilhados, rodadas separadas. Não sobrescrever. |
| Experimento fechado | `outputs/arquivo/<nome>.zip`; conteúdo completo verificável e restaurável. |
| Consulta e publicação | `outputs/results/<nome>/`: resumo, origem com hash do pacote e arquivos explicitamente selecionados. |

Entradas oficiais ficam em `data/referencias/`; a referência de regressão Toy fica em
`tests/fixtures/regressao_toy_740/`. As iniciais de produção continuam preservadas.
Os resultados anteriores foram retirados da avaliação vigente e arquivados fora do projeto.
Um resultado interrompido pode ser citável; a interrupção não autoriza
apagar suas evidências. O limite de versões aplica-se aos testes descartáveis.

## Campanhas irace

Preparação, execução, aplicação de elites e retomada estão em [experimentos](EXPERIMENTOS.md).
O executor usa fontes congelados e preserva um Rdata por tentativa. Dez rodadas compartilham
iniciais; o fechamento não substitui a reavaliação científica das configurações escolhidas.

## Fechar, conferir e restaurar

```powershell
.\.venv\Scripts\python.exe scripts/fechar_campanha.py outputs/pilotos/piloto_atual
.\.venv\Scripts\python.exe scripts/fechar_campanha.py outputs/campanhas/irace_final_01 `
    --rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
.\.venv\Scripts\python.exe scripts/fechar_campanha.py outputs/arquivo/irace_final_01.zip --conferir
```

O fechamento valida o plano e todas as rodadas. Para pilotos, confere fontes,
iniciais, parâmetros, sementes e orçamento e reavalia as grades com o código
congelado. Para irace, confere a matriz de corridas, cadeia de retomada e os Rdata
com R; essa verificação não reexecuta ALNS nem comprova a qualidade das elites.
O CSV informa avaliações efetivas e avisos de orçamento para análise posterior.
O ZIP inclui logs e evidências; `fontes/` não é duplicado quando já consta em
`fontes.zip`. Pilotos antigos sem esse ZIP conservam a árvore dentro do pacote.

Pilotos/irace interrompidos podem ser arquivados explicitamente com
`--interrompida "motivo da interrupção"`. O resumo mantém tarefas ausentes e
incompletas; o pacote fica marcado como interrompido. Experimentos ativos são
recusados. O fechamento de estudos de orçamento/fatoriais anteriores permanece
compatível e continua exigindo completude.

```powershell
.\.venv\Scripts\python.exe scripts/acervo.py restaurar `
    outputs/arquivo/piloto_atual.zip
```

Sem destino, usa `outputs/testes/restauracao/atual/pacote`, substituível. Um destino
explícito precisa ser uma pasta nova, sem sobrescrever uma campanha existente.
A restauração confere os arquivos originais e reconstrói `fontes/` quando
necessário. Não executa o conteúdo. Caminhos absolutos antigos nos JSONs continuam
intactos; reexportação aceita uma instância equivalente por hash em outro local.

`--mover-originais` continua opcional: transfere os originais para
`to_delete/campanhas/<nome>/` após validação. Não libera espaço nem apaga os dados.
Não mover campanhas ainda usadas por análises ou outras execuções.

## Exportar somente o que for necessário

```powershell
# Lê a última rodada salva; não executa ALNS. Saída substituível.
.\.venv\Scripts\python.exe scripts/reexportar_resultado.py `
    outputs/testes/alns/atual/resultados/toy_UFES/ultimo.json --formatos excel csv
```

`--saida PASTA_NOVA` preserva explicitamente os derivados. `--instancia CAMINHO`
permite transferir a entrada para outra máquina; o Excel exige o mesmo hash e
revalida a FO e a factibilidade. `--fontes PASTA_FONTES` executa a exportação com
o modelo histórico isolado, sem editar o registro. CSVs de operadores são derivados
diretamente das estatísticas salvas. `origem.json` vincula cada exportação ao JSON.

Na comparação UFES, `--diagnosticos` habilita PNGs e inspeções. Sem essa opção,
o programa gera JSON da comparação e Excel, sem o NDJSON automático da biblioteca.
A planilha é conferida independentemente das prévias. O destino padrão passou a
`outputs/testes/comparacao_ufes/atual/`; `--saida arquivo.xlsx` é explícito e não
sobrescreve arquivos existentes. Registros históricos incompatíveis com o modelo
atual continuam recusados, sem reconstrução implícita.

`piloto_racing.ps1` usa uma área substituível por padrão; `-Preservar NOME` ou
`-Saida PASTA_NOVA` preserva o ensaio. O manifesto identifica que o runner é
sintético: não é evidência de qualidade do ALNS. Este tipo não é confundido com
o piloto de parâmetros no fechamento científico.

## Publicar um conjunto pequeno e identificável

O fechamento gera `resumo.csv`, `origem.json` com hash do ZIP e atualiza
`outputs/results/indice_acervo.json`. Para selecionar um arquivo que já está no pacote:

```powershell
.\.venv\Scripts\python.exe scripts/acervo.py publicar outputs/arquivo/irace_final_01.zip `
    --arquivos rodada_01/configuracao_tuned.toml
.\.venv\Scripts\python.exe scripts/acervo.py indexar
```

O caminho precisa existir no ZIP. A publicação preserva esse caminho sob
`selecionados/`, evitando colisões de nomes. `origem.json` registra os hashes.
O índice inclui também ZIPs históricos, distinguindo a verificação do hash externo
da validação interna oferecida pelo protocolo novo. Não promover automaticamente
todos os PNGs, planilhas ou JSONs de diagnóstico a resultados publicados.

## Git, cópia independente e retenção

As regras de ignore seguem categorias, com uma exceção explícita para as iniciais de
produção em `outputs/campanhas/iniciais_producao_20260909/construtivos/`: seus cinco
`melhor.json` e o manifesto permanecem versionados. As cópias de construtivos e manifestos
de outras campanhas/pilotos ficam ignoradas, preservadas localmente e em pacotes completos
verificados. Uma nova campanha não exige nova regra nem commit de seus construtivos.
Índice, resumos, origem e arquivos explicitamente publicados em `selecionados/` também
são permitidos. Brutos, logs, ZIPs novos e testes permanecem ignorados.

Na migração desta política, cópias anteriormente rastreadas são retiradas apenas do índice
com `git rm --cached`, mantendo os arquivos locais. Antes de atualizar um clone antigo em
outra máquina, preservar uma cópia dos experimentos afetados: o `git pull` desse commit
pode remover os arquivos antes rastreados naquele clone. Restaurá-los depois a partir do
pacote preservado mantém o experimento local, agora ignorado pelo Git.
Nenhum histórico Git é reescrito; excluir arquivos atuais não reduz os commits anteriores. Os bytes dos resultados selecionados
são preservados por `.gitattributes` para manter os hashes entre máquinas.

Recomendação de cópia: arquivos de trabalho locais; ZIPs fechados também em pasta
sincronizada com histórico de versões, acessível na segunda máquina. Alternativa:
HD externo atualizado regularmente. Outra pasta no mesmo disco não protege de
defeito do disco. Sincronização de pastas ativas propaga alterações/exclusões;
por isso transferir pacotes fechados e conferir seu hash.

```powershell
# Substitua o destino por uma pasta sua, sincronizada ou em outro dispositivo.
.\.venv\Scripts\python.exe scripts/acervo.py copiar `
    outputs/arquivo/piloto_atual.zip "D:/AcervoMestrado"
.\.venv\Scripts\python.exe scripts/fechar_campanha.py `
    "D:/AcervoMestrado/piloto_atual.zip" --conferir
```

O comando confere origem e destino e recusa um pacote diferente com o mesmo nome.
Nenhum serviço de nuvem foi configurado e nenhuma transferência externa foi feita.

Para originais já movidos à quarentena, `scripts/acervo.py planejar-limpeza PACOTE
--backup COPIA` exige hashes idênticos, confere a quarentena e testa restauração
numa pasta temporária. Produz somente um plano: não apaga arquivos. Antes de uma
remoção definitiva, conferir dependências de consumidores e independência da cópia.
O projeto não elimina evidências científicas automaticamente por idade ou tamanho.

## Testes rápidos e iniciais

Construção descartável: `outputs/testes/construtivo/atual/iniciais/<instancia>/melhor.json`.
Construção citável: `outputs/campanhas/<nome>/construtivos/<instancia>/melhor.json`, com manifesto.
Para gerar uma construção citável individual, usar CLI `--etapa construir --preservar NOME`.
`--dir-construtivos` é destino explícito e recusa iniciais existentes. A duração da execução
não determina se o resultado é descartável ou citável.

O ALNS descartável pode reutilizar uma inicial de teste compatível antes da inicial do TOML.
Para eliminar ambiguidade, informar `--solucao-inicial`. A construção de produção e o manifesto
estão versionados no Git; cerca de 1,61 MiB para os cinco `melhor.json`. Tempos e datas tornam
arquivos regenerados diferentes: copiar os bytes existentes é preferível para reproduzir campanhas.
`--seed-construcao` confere a semente esperada da inicial; não muda a semente do ALNS.

Um `--preservar` da CLI guarda registro e inicial, mas não faz o congelamento completo dos
scripts científicos. O modo descartável não reduz sozinho o orçamento do solver.
Para testes de programas que aceitam saída configurável:

```powershell
.\.venv\Scripts\python.exe scripts/teste_rapido.py --categoria pytest -- python -m pytest -q --junitxml "{saida}/junit.xml"
```

O token `python` usa o interpretador do gerenciador. O marcador `{saida}` precisa ser passado
ao programa; arquivos gravados em outros locais não são redirecionados automaticamente.
Ambientes e dependências ficam fora de `outputs`. Excel, PNGs, perfis e CSVs derivados não
precisam acompanhar cada ensaio; reexportar a partir do registro preservado quando necessário.

## Identidade da inicial

Cada conjunto citável novo inclui `construtivos/manifesto.json`: nome da instância,
SHA-256 do arquivo, semente da construção e hashes de instância, modelo e pesos.
O carregador confere o manifesto quando presente; produção e os consumidores que
exigem um conjunto citável recusam sua ausência. Hash ou semente divergente causam
erro antes do ALNS. Expectativas explícitas também podem ser fornecidas pela API.
Fontes legadas sem manifesto continuam legíveis quando o consumidor permite isso.

Um manifesto existente não é atualizado para aceitar arquivos alterados. Mudanças
intencionais exigem um novo conjunto/experimento. Não editar `melhor.json` nem
`manifesto.json` para contornar uma falha de compatibilidade.

As iniciais vigentes são as mesmas cinco construções já utilizadas em produção,
sem recalculá-las, agora em:

```text
outputs/campanhas/iniciais_producao_20260909/construtivos/
  manifesto.json
  ALG_20232/melhor.json
  ALG_20241/melhor.json
  VIX_20232/melhor.json
  VIX_20241/melhor.json
  toy_UFES/melhor.json
```

As cópias anteriores e o piloto antigo estão somente no ZIP externo.
Novos pilotos usam a versão 2 do plano e o diretório unificado.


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


## Limpeza e arquivo externo em 12/09/2026

Por decisão do autor, os resultados anteriores deixam a área ativa. O pacote
`historico_anterior_nova_campanha_20260912.zip` fica fora do projeto, para transferência
manual à pasta de arquivo. Inclui os 2.109 arquivos anteriores de `outputs` e fontes,
configurações, entradas e textos de apoio: 2.426 arquivos, além de `MANIFESTO_ARQUIVO.json`.
Tamanho do ZIP: 66.588.329 bytes. SHA-256:

```text
24ebd6eec7da70ee32deda7c5b65e6cf2aebed6b5d60b25141f5502683474e64
```

Todos os arquivos foram conferidos contra o manifesto por tamanho e SHA-256 no ZIP
e na origem antes da limpeza. O pacote conserva a estrutura relativa ao repositório.
É um arquivo de transição completo, não um pacote científico do `fechar_campanha.py`;
o índice corrente não o apresenta como resultado da nova campanha.
Para consultá-lo, extrair fora do projeto. Não restaurar o ZIP inteiro sobre a árvore atual.
O manifesto e o script de migração de 10/09 também estão dentro dele, nos caminhos originais.
O arquivo foi entregue em `Downloads`, fora do repositório; a cópia também teve o hash conferido.
Mover para o destino definitivo de sua preferência. Nenhuma cópia em outro dispositivo foi feita.

Permanecem ativas somente as cinco iniciais compatíveis e o manifesto, as entradas
institucionais e o controle Toy. As cópias para `data/referencias/` e `tests/fixtures/`
preservam os bytes e entram no Git. O diretório `outputs/construtivos` deixou de ser usado.
As categorias de saída são criadas sob demanda. O índice corrente passa a listar apenas
pacotes novos. As tabelas antigas não integram a avaliação vigente dos textos.

A data de um arquivo não determina sua compatibilidade: mudanças na FO, nos pesos ou
no algoritmo exigem verificar o protocolo. Reavaliar a grade final antiga não reproduz
a trajetória que seria obtida pelo modelo novo. A referência Toy serve para regressão,
e as iniciais foram aceitas pelos validadores atuais; nenhuma delas comprova desempenho
da nova campanha. O piloto antigo permanece apenas no ZIP externo.

Validação desta limpeza: 614 testes passaram antes da remoção; com as pastas históricas
ausentes, passaram os 39 testes de integração selecionados, o piloto descartável Toy
(duas avaliações) e a regressão Toy de 740 iterações. Solução e trajetória coincidiram
com a referência: FO 40 → 35, factível, 11 aulas alteradas; custo final de estabilidade
de horário 35 e demais componentes zero. Artigo e dissertação compilaram sem referências
indefinidas; permanecem avisos de pacotes e formatação da classe LaTeX.

O novo `outputs/pilotos/piloto_atual` foi preparado, sem executar suas 120 avaliações,
com 12 configurações, cinco sementes, duas instâncias de treino e quatro processos.
Fontes, pesos e iniciais estão congelados. Comandos no [protocolo](EXPERIMENTOS.md).
As dez rodadas oficiais dependem da análise desse piloto e da definição final do orçamento.

## Fichas e catálogos derivados

`scripts/gerar_planilha_parametros.py` mantém uma ficha corrente em `docs/` e move
as anteriores para `docs/historico/`, sem sobrescrever históricos. Os PDFs bibliográficos
em `docs/referencias/` são fontes externas; planilhas e figuras geradas são derivados.
Esta organização dos Markdown não removeu esses arquivos. Regenerar uma planilha pode
ser necessário para atualizar seus links, mesmo que seu conteúdo numérico não tenha mudado.
