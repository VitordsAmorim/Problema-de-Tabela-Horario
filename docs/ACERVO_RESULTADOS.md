# Resultados descartáveis e citáveis

Guia operacional revisado em 19/09/2026. Novas execuções ALNS usam a coleção SQLite V3;
iniciais são compartilhadas por hash. Os JSONs históricos permanecem intocados.
Manifestos continuam separados. As rotinas de ZIP abaixo são ferramentas opcionais de
acervo legado, não o formato das novas campanhas. Os ZIPs que existiam em `outputs/`
foram removidos por solicitação do autor, com inventário em
[REGISTRO_REMOCAO_ZIPS_20260919.json](REGISTRO_REMOCAO_ZIPS_20260919.json).
Consulte [formato e retenção](OUTPUTS_COMPACTOS.md) e a [árvore de outputs](../outputs/README.md).
As seções de limpeza datadas abaixo preservam os resultados de cada etapa, inclusive
falhas posteriormente resolvidas. O estado ao fechar a reorganização está em
[Migração UFES](MIGRACAO_UFES.md): 654 testes aprovados, sem falhas ou skips.

## Política

Limpeza adicional autorizada e realizada em 17/09/2026: removidas definitivamente
`outputs/campanhas/ensaio_irace_750/`,
`outputs/campanhas/irace_oficial_2400_20260914_114827/` e
`outputs/campanhas/teste_irace_toy_20260917_151523/`.
Na mesma data, por decisão do autor, foram removidas integralmente as áreas locais
`outputs/testes/` e `outputs/pilotos/`. Elas não estavam rastreadas no Git nem foram
fechadas em `outputs/arquivo/`; novos testes e pilotos devem ser executados novamente.
O `dados.json` editorial versionado conserva os números e hashes usados naquela edição
do artigo. O gerador pode recriar tabelas e figuras desse snapshot, mas informa esse
modo e não declara nova conferência das fontes científicas removidas.

A análise derivada de `irace_final_vix_01` fica em
`outputs/ufes/alns/completas/sintonia/irace_final_vix_01/derivadas/irace_final_vix_01_20260917/`: dois Excel, leitura estatística
resumida e subpasta de evidências. É local e ignorada pelo Git. Contém 23.981 custos
de treino extraídos dos dez Rdata, 50 elites e duas grades reproduzidas com as
fontes congeladas. Não há resultados de teste em 2024/1 nesta campanha.
As grades reproduzidas conferiram FO 1.290 (ALG) e 130 (VIX), 740 iterações,
94 e 65 aulas alocadas e validação dura completa. A campanha não guardou as grades
históricas; igualdade de FO não comprova identidade da solução.

| Finalidade | Local e retenção |
|---|---|
| Testar e depurar | `outputs/<problema>/<algoritmo>/testes/<finalidade>/atual/`; última conclusão e uma falha. |
| Execução ativa | `outputs/<problema>/<algoritmo>/em_andamento/<finalidade>/<nome>/`; plano anterior à execução. |
| Estudo parcial relevante | `outputs/<problema>/<algoritmo>/parciais/<finalidade>/<nome>/`; preservado com propósito/motivo. |
| Protocolo completo | `outputs/<problema>/<algoritmo>/completas/<finalidade>/<nome>/`; matriz cumprida e validada. |
| Experimento fechado | `outputs/arquivo/<nome>.zip`; conteúdo completo verificável e restaurável. |
| Publicação manual | `outputs/results/<nome>/`: origem com hash do pacote e arquivos explicitamente selecionados. |

Entradas oficiais ficam em `data/pacotes_instancias/ufes/`; a referência de regressão Toy fica em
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
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/ufes/alns/completas/pilotos/piloto_atual
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/ufes/alns/completas/sintonia/irace_final_01 `
    --rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py outputs/arquivo/ufes__alns__irace_final_01.zip --conferir
```

O fechamento valida o plano e todas as rodadas. O resumo fica no ZIP em
`_acervo/resumo.csv`; o fechamento não cria `outputs/results/`.
Para pilotos, confere fontes,
iniciais, parâmetros, sementes e orçamento e reavalia as grades com o código
congelado. Para irace, confere a matriz de corridas, cadeia de retomada e os Rdata
com R; essa verificação não reexecuta ALNS nem comprova a qualidade das elites.
O CSV informa avaliações efetivas e avisos de orçamento para análise posterior.
O ZIP inclui logs e evidências; `fontes/` não é duplicado quando já consta em
`fontes.zip`. Pilotos antigos sem esse ZIP conservam a árvore dentro do pacote.

Na hierarquia nova, os pacotes e publicações usam `problema__algoritmo__nome`, evitando
colisões entre estudos UFES/ITC ou algoritmos distintos. Pacotes legados mantêm seus nomes.
Esse fechamento científico atende estudos, fatoriais, pilotos e irace; o manifesto compacto
da CLI é um registro preservado separado, não um plano de estudo aceito por esse fechador.

Pilotos/irace interrompidos podem ser arquivados explicitamente com
`--interrompida "motivo da interrupção"`. O resumo mantém tarefas ausentes e
incompletas; o pacote fica marcado como interrompido. Experimentos ativos são
recusados. O fechamento de estudos de orçamento/fatoriais anteriores permanece
compatível e continua exigindo completude.

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py restaurar `
    outputs/arquivo/ufes__alns__piloto_atual.zip
```

Sem destino, usa `outputs/ufes/alns/testes/diagnostico/atual/pacote`, substituível. Um destino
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
.\.venv\Scripts\python.exe scripts/analises/reexportar_resultado.py `
    outputs/ufes/alns/testes/sanidade/atual/resultados/toy_UFES/ultimo.json --formatos excel csv
```

`--saida PASTA_NOVA` preserva explicitamente os derivados. `--instancia CAMINHO`
permite transferir a entrada para outra máquina; o Excel exige o mesmo hash e
revalida a FO e a factibilidade. `--fontes PASTA_FONTES` executa a exportação com
o modelo histórico isolado, sem editar o registro. CSVs de operadores são derivados
diretamente das estatísticas salvas. `origem.json` vincula cada exportação ao JSON.

Na comparação UFES, `--diagnosticos` habilita PNGs e inspeções. Sem essa opção,
o programa gera JSON da comparação e Excel, sem prévias tabulares.
A planilha é conferida independentemente das prévias. O destino padrão passou a
`outputs/ufes/alns/testes/diagnostico/atual/`; `--saida arquivo.xlsx` é explícito e não
sobrescreve arquivos existentes. Registros históricos incompatíveis com o modelo
atual continuam recusados, sem reconstrução implícita.

`piloto_racing.ps1` usa uma área substituível por padrão; `-Saida PASTA_NOVA` preserva explicitamente o ensaio. O manifesto identifica que o runner é
sintético: não é evidência de qualidade do ALNS. Este tipo não é confundido com
o piloto de parâmetros no fechamento científico.

## Publicar um conjunto pequeno e identificável

O fechamento não publica resultados automaticamente. Para selecionar um arquivo que
já está no pacote e gerar `origem.json`, use explicitamente:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py publicar outputs/arquivo/ufes__alns__irace_final_01.zip `
    --arquivos rodada_01/configuracao_tuned.toml
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py indexar
```

O caminho precisa existir no ZIP. A publicação preserva esse caminho sob
`selecionados/`, evitando colisões de nomes. `origem.json` registra os hashes.
O comando `indexar` cria `outputs/results/indice_acervo.json` sob demanda.
O índice inclui também ZIPs históricos, distinguindo a verificação do hash externo
da validação interna oferecida pelo protocolo novo. Não promover automaticamente
todos os PNGs, planilhas ou JSONs de diagnóstico a resultados publicados.

## Git, cópia independente e retenção

As regras de ignore seguem categorias, com uma exceção explícita para as iniciais de
produção em `outputs/ufes/iniciais/iniciais_producao_20260909/construtivos/`: seus cinco
`melhor.json` e o manifesto permanecem versionados. Novas campanhas registram referências
dessas iniciais ou de objetos únicos em `outputs/ufes/iniciais/objetos/`, sem copiá-los
por campanha. As cópias históricas e manifestos de outras campanhas/pilotos ficam ignorados,
salvo as exceções nominais. Uma nova campanha não exige nova regra de ignore nem commit
de seus construtivos; exige o commit do código e das entradas executadas.
Índice, resumos, origem e arquivos explicitamente publicados em `selecionados/` também
são permitidos. Brutos, logs, ZIPs novos e testes permanecem ignorados.

Na migração desta política, cópias anteriormente rastreadas são retiradas apenas do índice
com `git rm --cached`, mantendo os arquivos locais. Antes de atualizar um clone antigo em
outra máquina, preservar uma cópia dos experimentos afetados: o `git pull` desse commit
pode remover os arquivos antes rastreados naquele clone. Restaurá-los depois a partir do
pacote preservado mantém o experimento local, agora ignorado pelo Git.
Nenhum histórico Git é reescrito; excluir arquivos atuais não reduz os commits anteriores. Os bytes dos resultados selecionados
são preservados por `.gitattributes` para manter os hashes entre máquinas.

Exceção autorizada em 17/09/2026: `outputs/ufes/alns/completas/irace_final_vix_01/` pode entrar
integralmente no Git por sua relevância experimental. A transferência para o Brisingr
preservou os 209 arquivos por SHA-256. A validação conferiu fontes, iniciais e os dez
Rdata: sementes 1001 a 1010, 23.981 avaliações somadas dos resumos e zero avisos de
orçamento. As iniciais da campanha continuam ligadas ao manifesto
`b456bd94253ac81e8363d83ccf9c2abb98f6744664903f95d80becdb081ea922`; o padrão de
produção não mudou. A exceção de ignore vale somente para essa pasta e conserva a
exclusão de caches Python. Todos os arquivos da campanha têm conversão de texto
desativada no Git para preservar seus hashes. O backup externo continua necessário.
Desde 22/09/2026, a pasta está em `outputs/ufes/alns/completas/sintonia/irace_final_vix_01/`;
a exceção do Git acompanha esse destino.

Para copiar uma campanha nova concluída, incluir suas coleções, manifestos e as iniciais
referenciadas; manter disponível a revisão Git registrada. Não copiar o cache temporário.
Conferir os hashes ao transferir. As rotinas abaixo continuam disponíveis para pacotes
legados que existam em outro local; ZIP não é requisito das novas campanhas.

```powershell
# Substitua o destino por uma pasta sua, sincronizada ou em outro dispositivo.
.\.venv\Scripts\python.exe scripts/manutencao/acervo.py copiar `
    outputs/arquivo/ufes__alns__piloto_atual.zip "D:/AcervoMestrado"
.\.venv\Scripts\python.exe scripts/manutencao/fechar_campanha.py `
    "D:/AcervoMestrado/ufes__alns__piloto_atual.zip" --conferir
```

O comando confere origem e destino e recusa um pacote diferente com o mesmo nome.
Nenhum serviço de nuvem foi configurado e nenhuma transferência externa foi feita.

Para originais já movidos à quarentena, `scripts/manutencao/acervo.py planejar-limpeza PACOTE
--backup COPIA` exige hashes idênticos, confere a quarentena e testa restauração
numa pasta temporária. Produz somente um plano: não apaga arquivos. Antes de uma
remoção definitiva, conferir dependências de consumidores e independência da cópia.
O projeto não elimina evidências científicas automaticamente por idade ou tamanho.

## Testes rápidos e iniciais

Construção descartável: `outputs/ufes/iniciais/testes/sanidade/atual/iniciais/<instancia>/melhor.json`.
Construção citável: `outputs/ufes/iniciais/completas/construcao/<nome>/construtivos/<instancia>/melhor.json`.
Para gerar uma construção citável individual, usar CLI `--etapa construir --preservar NOME`.
`--dir-construtivos` é destino explícito e recusa iniciais existentes. A duração da execução
não determina se o resultado é descartável ou citável.

O ALNS descartável pode reutilizar uma inicial de teste compatível antes da inicial do TOML.
Para eliminar ambiguidade, informar `--solucao-inicial`. A construção de produção e o manifesto
estão versionados no Git; cerca de 1,61 MiB para os cinco `melhor.json`. Tempos e datas tornam
arquivos regenerados diferentes: copiar os bytes existentes é preferível para reproduzir campanhas.
`--seed-construcao` confere a semente esperada da inicial; não muda a semente do ALNS.

Um `--preservar` da CLI guarda plano, coleção de resultados e grades, referência da
inicial, revisão Git e ambiente. Não cria uma cópia do projeto nem um ZIP de fontes.
Isso documenta somente a matriz solicitada, não executa dez sementes automaticamente.
O modo descartável não reduz sozinho o orçamento do solver.
Para testes de programas que aceitam saída configurável:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest -- python -m pytest -q --junitxml "{saida}/junit.xml"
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
outputs/ufes/iniciais/iniciais_producao_20260909/construtivos/
  manifesto.json
  ALG_20232/melhor.json
  ALG_20241/melhor.json
  VIX_20232/melhor.json
  VIX_20241/melhor.json
  toy_UFES/melhor.json
```

As cópias anteriores e o piloto antigo estão somente no ZIP externo.
Novos pilotos usam a versão 2 do plano e o diretório unificado.

A reorganização não recalculou as iniciais. O carregador reconhece apenas o par
exato de assinaturas certificado em `timetable/problems/ufes/compatibilidade.py`,
além de conferir instância, pesos, semente, manifesto e avaliação. Isso não autoriza
alterar planos ou substituir fontes congeladas de campanhas antigas.


## Substituição e falhas

Cada área de teste possui `politica.json`. O gerenciador recusa pastas preexistentes
sem essa identificação, nomes que escapem da área, symlinks/junctions e execuções
simultâneas no mesmo slot. Durante a execução escreve em `em_execucao/`.
Ao concluir, promove para `atual/` e remove a versão anterior. Se falhar, mantém
`atual/` intacta e substitui apenas `falha/`. Portanto, há no máximo uma conclusão
e uma falha por finalidade, sem acúmulo de quarentenas.

Encerramento abrupto do processo pode deixar `em_uso.lock`. Só remover esse arquivo
depois de confirmar que não existe teste daquela categoria em execução. A próxima
execução recupera uma promoção interrompida e limpa apenas seus próprios slots.
Não guardar iniciais científicas, ambientes, arquivos manuais ou dados únicos
dentro de `outputs/testes/`.


## Limpeza e arquivo externo em 12/09/2026

Registro histórico desta data. Os caminhos operacionais atuais estão nas seções acima;
os estados de pilotos descritos abaixo não acompanham suas execuções posteriores.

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
institucionais e o controle Toy. As cópias para `data/pacotes_instancias/ufes/` e
`tests/fixtures/` preservam os bytes e entram no Git. O diretório
`outputs/construtivos` deixou de ser usado.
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

## Limpeza de código e auxiliares em 16/09/2026

Registro histórico anterior à migração UFES. As falhas listadas nesta seção foram
tratadas nas etapas seguintes; consultar a [validação final](MIGRACAO_UFES.md#validação-final).

Por autorização explícita do autor, foram removidos `legacy/`, `data/solucoes_cpp/`,
o notebook de avaliação de alpha e seu README, `scripts/baseline_pre_unificacao.py`,
o cenário estacionado ALNS-SBPO, os três validadores pontuais de `tmp/`,
`tmp/node_modules/`, exemplos do template da dissertação e auxiliares/builds antigos
de LaTeX. `tmp/node_modules` era uma junção: somente o link foi removido,
preservando o runtime externo do Codex. Os caches do código de trabalho também foram limpos.
Arquivos antes versionados continuam recuperáveis no histórico Git; esta remoção não criou ZIP
nem nova quarentena. A autorização de exclusão é específica para esses itens.

Permanecem os PDFs de consulta atuais, as figuras e tabelas utilizadas nos textos,
as anotações da orientação e as referências bibliográficas. A suíte deixou de
importar métricas de `legacy/`: o exemplo de duas lacunas entre blocos consecutivos
continua verificado contra a métrica de produção. A rejeição de v3 como métrica
atual e a identificação da unidade dos relatórios históricos continuam testadas.

Os fontes de `timetable/`, as configurações operacionais, os pesos e as iniciais
não foram alterados por esta limpeza. Comentários históricos nesses fontes ainda
podem citar `legacy/`; os caminhos referem-se ao estado anterior recuperável no Git.
Campanhas e pilotos existentes, inclusive suas fontes congeladas, foram preservados.
O ambiente `.venv` não foi modificado. A reorganização do pacote e a retirada de
outros módulos sem consumidores ficam para uma etapa separada.

Validação: os 215 testes selecionados passaram antes da limpeza. Depois, a execução
completa com continuação após erros de coleta registrou 622 testes aprovados,
quatro falhas em `test_iniciais_citaveis.py` e um erro de coleta em
`test_professores_genericos_ufes.py`. As quatro expectativas exigem versionar
iniciais de qualquer campanha/piloto, contrariando a política vigente; os mesmos
caminhos também são ignorados pelo `.gitignore` já commitado em HEAD. O erro de
coleta é a ausência de `pdfplumber`, importado pelo gerador de instâncias, mas não
declarado no lock. Nenhuma expectativa nem dependência foi alterada para ocultar
essas ocorrências. A suíte completa, portanto, não está aprovada.

A regressão Toy em Python 3.11.9, PYTHONHASHSEED=0, seed 42 e 740 iterações
reproduziu integralmente solução, avaliação e trajetória da referência: FO 40 → 35,
factível, 11 aulas alteradas; estabilidade de horário 35 e os outros cinco custos
zero. O ALNS levou 3,393 s, contra 2,219 s registrados na referência histórica;
essas medições isoladas não permitem inferir mudança de desempenho. O teto era
2.400 s e todas as 740 iterações foram executadas, sem reconstruir a inicial.

Artigo, dissertação e os dois pseudocódigos compilaram em área de testes, sem
substituir os PDFs de consulta. Permanecem avisos de pacotes e formatação da
dissertação, sem referências indefinidas nos logs finais. A conferência de SHA-256
dos 227 arquivos protegidos não encontrou alterações: inclui os fontes Python de
produção, configurações, entradas, iniciais e PDFs preservados. A remoção local
somou aproximadamente 130 MiB; os 320 MiB do destino externo da junção não foram
apagados. Evidências em `outputs/testes/limpeza_antes/atual/`,
`outputs/testes/limpeza_depois/falha/`, `outputs/testes/limpeza_gitignore/atual/`,
`outputs/testes/limpeza_latex/atual/` e `outputs/testes/acervo/atual/`.

## Limpeza complementar e dependências em 16/09/2026

Em nova autorização, o autor solicitou a exclusão definitiva dos doze módulos sem
consumidores operacionais encontrados na inspeção:

- `timetable/utils/`: `experiment_logger.py`, `instance_readme.py`, `logging_setup.py`,
  `metrics.py`, `random_utils.py` e `solution_writer.py`;
- `timetable/visualization/`: `construction_html.py` e `prints_soft.py`;
- `timetable/experiments/`: `destrutivos_stats.py` e `reparos_stats.py`;
- `timetable/solver/`: `relocate.py` e `types.py` (consumido apenas pelo primeiro).

Também foi removido `requirements.txt`. A declaração das dependências diretas fica
no `pyproject.toml`; o ambiente experimental completo continua fixado no
`requirements-lock.txt`. Foram acrescentados `pdfplumber==0.11.9`,
`pdfminer.six==20251230`, `pypdfium2==5.13.0`, `cryptography==50.0.1`,
`cffi==2.1.1`, `pycparser==3.0` e `xlsxwriter==3.2.9`. A resolução respeitou o lock
anterior: nenhuma versão já fixada foi atualizada. Instalação e `pip check` concluídos
na `.venv` de Python 3.11.9. Um PDF original de oferta INF foi lido com sucesso
(13 páginas, 22.706 caracteres), sem regenerar instâncias.

O exportador `scripts/gerar_comparacao_ufes_alns.mjs` foi substituído por
`timetable/visualization/comparacao_excel.py`, chamado pelo mesmo comando Python
de comparação. A planilha mantém nove abas, gráfico, fórmulas e resultados em cache;
confere custos ponderados, totais e reduções antes de salvar. XlsxWriter permite
gravar os caches das fórmulas sem executar Excel ou Node. `openpyxl` continua usado
para leitura/conferência e pelos outros exportadores. Não há mais dependência
operacional de `@oai/artifact-tool` ou do runtime do Codex nessa comparação.

`--diagnosticos` passa a produzir nove prévias **tabulares** e uma inspeção JSON,
usando Pillow, Matplotlib e openpyxl já presentes no lock. Os PNGs mostram até 35
linhas por aba; não reproduzem gráficos nem formatação condicional do Excel.
Os arquivos XLSX continuam contendo esses recursos. A impressão do resumo também
trata FO de referência zero, sem tentar formatar um percentual indefinido.

A assinatura do modelo permaneceu
`4bfa8e645cca5bebca7b92f8e36154795098c07bb1b467eea5afe628acb8726c`.
Foram conferidos, antes/depois, os hashes de 17 arquivos: cinco iniciais e seu
manifesto, configurações e instâncias. Nenhum mudou. As fontes e dependências
congeladas das campanhas anteriores não foram editadas. A retirada de módulos
altera o digest geral das fontes e a ampliação do lock altera o registro do ambiente;
campanhas novas devem congelar o novo estado. A limpeza e a exportação não exigem
reconstruir as iniciais nem invalidam, por si só, os resultados anteriores.

Validação completa: **641 aprovados, quatro falhas e um skip**, sem erro de coleta.
As quatro falhas são as mesmas expectativas antigas de ignore já identificadas na
primeira etapa (`test_iniciais_citaveis.py`); não foram modificadas para obter verde.
Após os ajustes finais de precisão de valores fracionários e metadados do exportador,
os **19 testes direcionados passaram**, incluindo execução do comando, nove abas,
fórmulas/caches, percentuais, FO zero, diagnósticos, recusa de sobrescrita e entradas
inconsistentes. O controle de exportação usa autocomparação da referência, identificado
como `CONTROLE_EXPORTACAO_SEM_BUSCA`; não representa um resultado de busca ALNS.
Lint dos arquivos alterados aprovado. A suíte completa continua com as quatro falhas
conhecidas, portanto não está integralmente aprovada.

A Toy executou 740/740 iterações, seed 42, PYTHONHASHSEED=0, com igualdade integral
da solução, avaliação e trajetória histórica: FO 40 → 35, factível, 11 aulas
alteradas, custo de estabilidade de horário 35 e demais componentes zero.
Tempo ALNS: 6,249 s, com teto de 2.400 s; a suíte rodava em paralelo, portanto esse
tempo não serve para comparar desempenho. Evidências em
`outputs/testes/limpeza_dependencias/falha/`,
`outputs/testes/exportador_python/atual/` e `outputs/testes/acervo/atual/`.

## Fichas e catálogos derivados

`scripts/analises/gerar_planilha_parametros.py` mantém uma ficha corrente em `docs/` e move
as anteriores para `docs/historico/`, sem sobrescrever históricos. Os PDFs bibliográficos
em `docs/referencias/` são fontes externas; planilhas e figuras geradas são derivados.
Esta organização dos Markdown não removeu esses arquivos. Regenerar uma planilha pode
ser necessário para atualizar seus links, mesmo que seu conteúdo numérico não tenha mudado.
