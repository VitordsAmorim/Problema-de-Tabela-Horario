# Auditoria de arquivos gerados — 09/09/2026

> **Revisado em 11/09/2026 a pedido do autor.** A atualização abaixo descreve o
> estado atual. O relatório original de 09/09 foi preservado depois dela como
> registro histórico: seus caminhos, contagens, linhas e estados de implementação
> não devem ser usados como diagnóstico atual. Esta revisão altera somente este
> documento; não executa algoritmos, migra arquivos nem modifica o Git.

## Atualização de 11/09/2026 — armazenamento por finalidade

> **Implementação posterior à recomendação, em 11/09/2026:** as cinco etapas
> abaixo foram aplicadas. O procedimento operacional está em
> [ACERVO_RESULTADOS.md](ACERVO_RESULTADOS.md). Irace agora executa fontes
> congelados pelo mesmo executor nos dois launchers; pilotos/irace têm fechamento
> verificável; existe reexportação sem ALNS; diagnósticos são opcionais; publicação,
> índice, cópia e restauração têm comandos próprios. As regras de Git seguem
> categorias. O formato dos JSONs canônicos não mudou. A classificação e os números
> do levantamento abaixo descrevem o momento anterior a essa implementação.
>
> O piloto de 120 avaliações foi validado e fechado em
> `outputs/arquivo/irace_740_20260910.zip` (6.002.064 bytes, aproximadamente 5,72 MiB,
> contra 94,95 MiB na pasta original). Originais preservados; não houve limpeza
> definitiva nem transferência externa. O pacote e todas as rodadas foram conferidos.
> A exportação UFES sem diagnósticos deixou de gravar também o NDJSON automático
> da biblioteca: no teste real gravou somente o XLSX de aproximadamente 62 KB.

### Recomendação central

Generalizar **descartável versus citável** para as saídas do projeto, mantendo
uma única política de retenção e aproveitando os mecanismos já implementados.
A categoria depende do uso do resultado, não da extensão, duração ou comando:
um piloto pequeno que justificou o orçamento pode ser citável; uma execução
longa feita apenas para depuração pode continuar descartável.

Não é necessário criar outra árvore de pastas. `testes/` recebe tentativas
substituíveis; `pilotos/` e `campanhas/` recebem experimentos preservados;
`arquivo/` guarda pacotes fechados; `results/` reúne os derivados selecionados
para consulta e publicação. `referencias/` e as entradas em `data/` têm tratamento
próprio: não são cache. `construtivos/` conserva históricos; as novas iniciais
citáveis seguem a convenção já adotada dentro da campanha.

O estado **em execução, concluído, interrompido ou arquivado** é diferente da
finalidade de retenção. Uma campanha científica interrompida não vira lixo:
seus erros, cortes de orçamento e critérios de exclusão podem ser evidência.

### O que já existe e o que ainda falta

| Tema | Situação conferida nesta revisão |
|---|---|
| Testes substituíveis | Implementados em `timetable/experiments/armazenamento.py`: trabalho em `em_execucao/`, publicação em `atual/` ao concluir e retenção de `falha/` após erro. Um sucesso posterior limpa a falha anterior; `anterior/` é transitório, não um histórico ilimitado. CLI, `-Check` e piloto `--teste` já usam esse mecanismo. |
| Iniciais citáveis | Convenção `campanhas/<nome>/construtivos/<instancia>/melhor.json`, manifesto, hashes e semente esperada. As iniciais e o manifesto têm exceções específicas no Git; isso não versiona todos os resultados. |
| Acervo antigo | Migração de 10/09 já realizada, com índice e hashes. A raiz tem sete categorias, não as antigas pastas datadas soltas. Os registros congelados mantêm seus caminhos históricos. |
| Fechamento de campanha | **Já implementado**, por `scripts/fechar_campanha.py` e `timetable/experiments/fechamento.py`, para estudos de orçamento e estudo fatorial compatíveis. Valida a matriz, reavalia soluções com fontes congelados, gera ZIP e resumo e permite mover originais para quarentena. Não é ainda um fechamento universal para irace, pilotos ou qualquer JSON da CLI. |
| Redundância de fontes | O fechamento já evita incluir novamente a árvore `fontes/`, conferida contra `fontes.zip`. A cópia de trabalho continua útil enquanto o estudo executa. |
| CSVs do estudo fatorial | Exportação já opcional por `--exportar-csv`; não tratar este item como totalmente pendente. |
| Excel da execução ALNS | Já é opcional. Existe `exportar_resultado_excel` em `timetable/visualization/resultado_excel.py`; falta um comando dedicado que leia um registro salvo sem executar o solver. |
| Comparação UFES | `gerar_comparacao_ufes_alns.mjs` ainda produz inspeções e PNGs automaticamente. A recuperação de erro nativo em `avaliar_referencia_ufes.py` exige nove prévias; tornar os diagnósticos opcionais exige adaptar essa validação também. |
| Proveniência do irace | Pesos e iniciais já são preservados e conferidos; versões e commit são registrados. Ainda falta congelamento completo do código, entradas, cenário e protocolo efetivamente usados, com execução a partir desse conjunto. Registrar um caminho ou hash não preserva os bytes. |
| Piloto sintético do racing | `piloto_racing.ps1` usa um runner sintético e cria `outputs/pilotos/racing/<carimbo>`. Não mede qualidade do ALNS; ainda cabe integrar a escolha explícita entre teste substituível e piloto preservado. |

Referências operacionais atuais:
[armazenamento](ARMAZENAMENTO_RESULTADOS.md),
[iniciais citáveis](INICIAIS_CITAVEIS.md),
[fechamento](FECHAMENTO_CAMPANHAS.md) e
[migração](MIGRACAO_OUTPUTS_20260910.md).
O plano P1 a P5 citado em `PENDENCIAS.md` refere-se à auditoria do **solver**;
não deve ser confundido com as recomendações de armazenamento desta auditoria.

### Inventário atual e prioridade por volume

Leitura recursiva dos arquivos físicos de `outputs/` em 11/09/2026, sem executar
geradores. MiB significa 1.048.576 bytes; não é espaço alocado pelo sistema de
arquivos. A contagem inclui arquivos auxiliares presentes nessa árvore e conta
cada ZIP como um arquivo, sem somar novamente seus membros internos. Não inclui
`.venv`, histórico `.git`, `to_delete/` nem outros diretórios externos a `outputs/`.

| Categoria | Arquivos | MiB |
|---|---:|---:|
| `arquivo/` | 11 | 28,61 |
| `campanhas/` | 788 | 78,80 |
| `construtivos/` | 23 | 7,65 |
| `pilotos/` | 408 | 94,95 |
| `referencias/` | 346 | 20,20 |
| `results/` | 19 | 5,40 |
| `testes/` | 420 | 8,30 |
| `README.md` | 1 | < 0,01 |
| **Total** | **2.016** | **243,91** |

`git ls-files outputs` retorna **474 arquivos**, não os 636 da medição histórica.
Todo o volume atual de `pilotos/` está no piloto preservado
`irace_740_20260910` (120 avaliações). Ele é candidato a fechamento compatível
e compressão, não a descarte nem reconstrução. Não foi medido nesta revisão
quanto seu ZIP economizaria. O maior benefício potencial está em controlar
campanhas e pilotos, não em eliminar pequenos manifestos ou TOMLs.

### O que conservar, regenerar e não tratar como saída descartável

| Artefato | Política recomendada |
|---|---|
| JSON canônico por rodada ALNS | Substituível em testes; preservar todas as réplicas de um experimento citável, com factibilidade, componentes da FO, orçamento, tempo e trajetória necessária às análises. Não guardar somente a melhor. |
| `irace.Rdata` | Substituível nos ensaios descartáveis; preservar cada corrida científica, inclusive registros relevantes de interrupção e retomada. O CSV de elites não substitui a evidência do racing. |
| TOML sintonizado aplicado | A cópia usada na avaliação final faz parte da campanha, vinculada à corrida e à elite escolhida. Não depender de um arquivo genérico que será sobrescrito pela próxima sintonia. |
| Excel, CSVs de operadores e demais visualizações | Gerar sob demanda a partir da evidência preservada. Manter a versão selecionada quando consultada regularmente ou publicada; não gerar uma planilha por avaliação do irace. Regenerabilidade exige também entradas e gerador compatíveis, não apenas o JSON. |
| PNGs de prévia e NDJSON de inspeção | Diagnóstico opcional, normalmente na área substituível. Conservar se documentarem um defeito ou uma decisão relevante. A inspeção da comparação UFES ocupa hoje cerca de 3,28 MiB, mas o ganho maior continua nas campanhas. |
| `.prof`, logs e avisos | Descartáveis na depuração comum. Perfis que fundamentam afirmações de desempenho, erros e avisos que justificam cortes ou exclusões devem acompanhar o experimento. A política não deve apagar silenciosamente a evidência de falhas. |
| TEX, PDF, figuras e JSON de resultados publicados | Conservar os selecionados e sua ligação com campanha, dados e gerador. Auxiliares de compilação e prévias intermediárias podem ser regenerados. |
| Entradas oficiais e referências | Preservar `data/oferta_di_20262.json`, pesos, instâncias, planilhas institucionais e `outputs/referencias/solucoes/VIX_20262/referencia_ufes.csv`. `data/informatica.pdf` continua com zero bytes: o JSON da oferta não pode ser tratado como cache recuperável desse PDF. |

O artigo ainda inclui `resultados_20260908.tex` e a dissertação inclui seu
correspondente; a figura `convergencia_20260908.pdf` continua referenciada.
Preservar as fontes históricas dessas tabelas em
`outputs/campanhas/historicas/`, mesmo que não representem o protocolo atual.

### Próximas alterações recomendadas, em ordem

1. **Completar a preservação do irace antes das dez corridas finais.** Congelar
   código, entradas, parâmetros, cenário, divisão treino/teste, protocolo, pesos,
   iniciais e dependências uma vez por campanha, conferindo a identidade nas
   rodadas seguintes. Registrar sementes do configurador e avaliações, versões
   Python/R/irace, hardware, paralelismo, comandos e orçamento efetivo. Manter
   `rodada_01` a `rodada_10`, cada uma com seu Rdata, metadados e logs relevantes.
   O target atual não gera um JSON completo por avaliação: conservar esse
   comportamento e usar o runner nas reavaliações selecionadas das elites.

2. **Estender o fechamento existente a pilotos e irace.** Cada tipo precisa
   validar seu próprio plano, arquivos e estado; não basta aceitar qualquer
   pasta e compactá-la. Publicar um ZIP verificável e um resumo por experimento,
   mantendo uma única cópia dos dados compartilhados dentro do pacote. Para o
   piloto de 120 avaliações, respeitar o formato congelado original. O fechamento
   atual exige estudos completos; arquivamento de interrupções deve identificar
   o estado e as lacunas, sem declarar a campanha concluída.

3. **Oferecer reexportação sem solver e diagnósticos opcionais.** Um comando
   dedicado deve ler o JSON canônico e as entradas compatíveis para gerar
   Excel/CSV no destino escolhido. Prévias e inspeções ficam sob opção explícita,
   com validação adequada da planilha mesmo quando não são geradas. Usar os
   slots existentes de teste para perfis, medições rápidas e ensaios sintéticos,
   sem inventar uma categoria datada a cada comando.

4. **Definir o conjunto mínimo publicado e o destino do acervo.** Em `results/`,
   manter resumo, tabelas e figuras escolhidas, com identificação e hash do
   pacote de origem. No pacote, manter todas as rodadas e evidências necessárias
   à análise, inclusive falhas relevantes, e os dados necessários à reprodução.
   Um índice pequeno deve indicar finalidade, estado, localização, tamanho,
   hash e publicações que usam cada campanha. Não copiar todo o acervo para
   cada diretório de relatório.

5. **Consolidar a política de Git e retenção local.** Versionar código, entradas,
   configuração, iniciais pequenas já autorizadas e resultados curados. Pacotes
   volumosos ficam em armazenamento de acervo com cópia independente e localização
   registrada; Git não precisa transportar todos os brutos entre computadores.
   Ignorar arquivos não os remove do índice nem reduz o histórico já existente.
   Uma revisão futura das regras antigas deve ser precedida de classificação
   dos arquivos rastreados, sem `git rm --cached` indiscriminado.

   A quarentena `to_delete/campanhas/` é transitória: mover originais para ela
   reduz a desordem, mas não libera seus bytes. Após conferir o pacote, testar
   sua restauração, garantir uma cópia independente e verificar que nenhum
   consumidor usa a origem, propor uma limpeza explícita dos duplicados.
   Esta revisão não autoriza nem executa essa remoção.

6. **Adiar alterações de formato até medir a necessidade.** Reduzir metadados
   repetidos nos JSONs pode ajudar, mas requer versão de esquema, leitores
   compatíveis e preservação das referências por hash. A compressão já evita
   parte desse custo sem alterar os registros científicos. Arquivar exportadores
   antigos e generalizar `relatar_estudo.py` são melhorias de manutenção; têm
   prioridade menor para o volume em disco que os itens anteriores.

Não impor um limite de duas versões às campanhas científicas: a limitação vale
para tentativas descartáveis. Para resultados citáveis, limitar **derivados e
cópias redundantes**, preservando cada experimento que sustenta uma conclusão.
O objetivo é ter poucos pacotes consultáveis e resultados selecionados, mantendo
a evidência completa recuperável. Não há necessidade atual de banco de dados
nem de reexecutar experimentos apenas para reorganizar arquivos.

---

## Relatório original de 09/09/2026 — preservado para consulta histórica

## Conclusão

O núcleo atual é adequado: uma inicial reutilizável por instância e um JSON canônico
por rodada ALNS. O excesso está nas campanhas antigas mantidas abertas, na repetição
de informações dentro dos JSONs, nos derivados de diagnóstico e em exportadores
do pipeline arquivado que ainda permanecem no pacote principal.

Recomendação: manter as rodadas separadas enquanto a campanha executa; ao encerrá-la,
conservar um pacote comprimido com toda a evidência, um resumo para análise e somente
os Excel/PDF que serão consultados ou publicados. Não conservar apenas a melhor rodada:
isso impede verificar variabilidade, orçamento, falhas e comparações pareadas.

Esta auditoria não executou solvers, campanhas, geradores de planilhas nem limpeza.
Somente este relatório foi criado. Nenhum resultado, entrada ou algoritmo foi alterado.

## Método e limites

- Inspeção dos pontos de escrita e dos comandos em `timetable`, `scripts`, `tuning`,
  CI e `legacy`; rastreamento estático de imports e chamadas dos exportadores antigos.
- Inventário físico de `outputs`, `data`, `docs`, `Artigo_Dissertacao`, `legacy` e
  `to_delete`. Ambientes, `node_modules`, `__pycache__` e links de dependências não
  entram na contagem. Os números abaixo são MB decimais, não tamanho ocupado em disco.
- Leitura dos JSONs de campanha, pesos registrados e referências dos documentos.
- Compressão zlib em memória dos JSONs, sem criar arquivos comprimidos.
- Não é possível provar a última execução de um script por sua data ou por não haver
  importadores: scripts de terminal são pontos de entrada independentes. “Desacoplado”
  significa sem chamada encontrada no fluxo atual, não impossibilidade de uso externo.
- Inventário local: não inclui resultados que só existem no outro computador, artefatos
  remotos do GitHub Actions nem históricos do Git. Não certifica que campanhas estejam
  inativas; nenhuma deve ser movida enquanto estiver em andamento.
- Os caminhos de código abaixo são relativos à raiz; números de linha são os observados
  nesta revisão. Caminhos com `<...>` descrevem famílias de arquivos, não nomes literais.

## 1. Execução normal e campanhas

“Automático” significa automático **ao executar aquele comando**, não ao abrir o projeto.

| Comando / origem | Arquivos gerados | Quando / flags | Importância e retenção |
|---|---|---|---|
| `python -m timetable.cli --etapa construir` | `<dir-construtivos>/<instância>/melhor.json` | Sempre nessa etapa. Diretório vem do TOML ou `--dir-construtivos`; `--solucao-inicial` também resolve o destino explícito para uma única instância. | Essencial para iniciar o ALNS e reproduzir a preparação. Contém a grade vencedora e avaliações/tempos de todos os construtivos executados; não contém as quatro grades completas. |
| Diretório padrão atual da construção | `outputs/construtivos_pesos_unificados_20260908/<instância>/melhor.json` | `config/experimento.toml:6`. | O nome datado não o torna obsoleto: ainda é dependência operacional do padrão atual. |
| `python -m timetable.cli --etapa alns` | `outputs/execucoes/<instância>/<run_id>.json` | Sempre após retorno normal ou interrupção tratada pelo ALNS. Não exige flag de exportação. | Registro principal: antes/depois, FO bruta e ponderada, violações, alterações, sementes, parâmetros, orçamento, tempos, trajetória, operadores e proveniência. Guardar todas as rodadas das campanhas utilizadas. |
| CLI com `--dir-excel <pasta>` | `<pasta>/<instância>.xlsx` | Somente na etapa ALNS e com a flag. Um por instância. | Derivado para inspeção; abas Salas, Currículos, Professores e Análise FO. Pode ser regenerado do JSON com fontes/entradas compatíveis; atualmente não há comando dedicado na CLI para apenas reexportar um JSON. |
| `scripts/estudo_reprodutivel.py --modo orcamentos --saida <campanha>` | `manifesto.json`, `dependencias.txt`, `fontes.zip`, árvore `fontes/`, `construtivos/<instância>/melhor.json`, `logs/<instância>_<run_id>.log`, `outputs/execucoes/<instância>/<run_id>.json`, `resumo.json` | Todos automáticos nesse script. `--instancias`, `--seeds`, `--iters`, `--config`, `--workers` definem a matriz. | Fluxo preferível para estudo de orçamento. Fontes extraídas são usadas pelos workers. Resumo deriva das rodadas; ZIP/manifesto/entradas/iniciais/rodadas preservam a evidência. |
| Mesmo script com `--modo perfil` | Os arquivos anteriores e `logs/<instância>_<run_id>.prof` | Compara avaliação completa/incremental, 20 iterações, seed 42, sequencial; não usa a matriz ordinária de sementes/iterações. | Diagnóstico de desempenho, não campanha definitiva de qualidade. Guardar os perfis que sustentam uma afirmação de aceleração; os demais podem ir para diagnóstico arquivado. |
| `scripts/sensibilidade_operadores.py` | `manifesto.json`, `dependencias.txt`, `fontes.zip`, `fontes/` incluindo `iniciais/`, um log e um JSON canônico por rodada; `rodadas.json`, `rodadas.csv`, `resumo.json`, `resumo.csv` | Automáticos ao invocar. `--modo triagem/definitiva/verificacao`; `--saida` opcional. Padrão: `outputs/analises/sensibilidade/<data>_<modo>/`. | Ablação ativa e útil. JSON/CSV de rodadas e resumo são representações sobrepostas. `rodadas.json/csv` são checkpoints atualizados a cada rodada, inclusive erros. Escolher futuramente um checkpoint canônico e tornar CSV uma exportação. |
| `scripts/avaliar_orcamentos.py` | JSONs em `outputs/execucoes/<instância>/<campanha>_s<seed>_i<iters>.json` | Automático ao invocar; `--instancias` obrigatório; sementes/orçamentos opcionais. | Alternativa funcional, mas não cria pacote de fontes, manifesto e resumo de campanha como o estudo reprodutível. Candidato a unificação, não demonstradamente código morto. |

Implementações: `timetable/cli.py::main` (15); `experiments/construcao.py::caminho_inicial`
e `preparar_construtivos` (25/34); `experiments/runner.py::run_instance` (40);
`visualization/resultado_excel.py::exportar_resultado_excel` (11);
`scripts/estudo_reprodutivel.py::{congelar,executar,resumir,main}`;
`scripts/sensibilidade_operadores.py::{preparar_campanha,rodar_campanha}`.

Observações práticas:

- Sem `--dir-excel`, a CLI não gera CSV, Excel, PDF, HTML ou log de terminal em arquivo.
- O JSON do ALNS já reúne o “antes e depois”; não são necessários dois registros externos.
- A construção escreve `melhor.json` com sobrescrita permitida (`escrever_json` sem
  `exclusivo=True`); reconstruir no mesmo diretório pode substituir uma inicial usada
  por outra campanha. O ALNS recusa `run_id` existente; a exportação Excel também recusa
  nome existente. A política de imutabilidade não está uniforme.
- Em um estudo de N rodadas/I instâncias são pelo menos N JSONs, N logs, I iniciais,
  quatro arquivos comuns e os fontes extraídos; não são N planilhas. No modo perfil
  soma-se um `.prof` por rodada.
- `resumo.json` do estudo só é escrito depois de todas as rodadas: uma falha pode
  deixar os JSONs concluídos sem resumo. Ausência de resumo não autoriza descartar
  os resultados; falta um comando explícito de recuperação/consolidação.

## 2. Sintonia irace e utilitários experimentais

| Origem | Arquivos | Disparo | Avaliação |
|---|---|---|---|
| `tuning/irace/bin/run_irace.ps1` / `.sh` | `outputs/tuning/irace/<cenário>/<data>_<rótulo>/manifesto.txt`, `pesos_soft.toml`, `pesos_soft.json`, `irace.stdout.log`, `irace.Rdata` | Automáticos numa corrida comum. O nome exato do diretório difere entre launchers. | Guardar a campanha usada para selecionar parâmetros. O `.Rdata` contém a evidência do racing; não é substituído por um CSV das elites. |
| `run_irace.ps1 -Check` | Diretório `check_<data>/`, perfil TOML e JSON; arquivos que o irace produzir durante a checagem | Somente `-Check`. Esse ramo não passa pelo manifesto e pelo Tee-Object da corrida comum. | Teste de instalação/interface; guardar o diagnóstico necessário, não tratar como campanha concluída. |
| `run_irace.ps1 -Recuperar ...` | Nova campanha e cópia `irace_recuperacao.Rdata`, além do novo `irace.Rdata` | Somente retomada. | Cópia protege o checkpoint original. Arquivar a cadeia de retomada; não movê-la durante a execução. |
| irace, falhas de execução | `iracedump.rda` e outros dumps da biblioteca | Condicionais; encontrados no disco, não escritos diretamente pelo solver Python. | Diagnóstico de falha. Preservar se a falha não foi resolvida ou explica uma campanha excluída. |
| `tuning/irace/target_runner.py::main` | `avisos_orcamento.log`; `avisos_selecao_reativa.log` | Somente quando detecta corte de orçamento ou condição de aviso da seleção. Diretório via `TT_IRACE_EXECDIR`. | Importantes para a validade das avaliações, não mero lixo de console. |
| `Rscript tuning/irace/bin/extrair_melhor.R <Rdata> [saída]` | `melhores_configuracoes.csv`, `resumo.txt`; `desempenho_teste.csv` quando há testes no Rdata | Comando separado; o launcher somente sugere executá-lo. Padrão ao lado do Rdata. | Derivados de análise. Guardar a versão usada no texto e o Rdata original. |
| `python tuning/irace/aplicar_config.py <CSV> --saida <TOML>` | TOML escolhido, usualmente `config/experimento_tuned_*.toml` | Comando separado, `--saida` obrigatório. | Configuração usada nas avaliações finais deve ser congelada com a campanha. Não é resultado estatístico nem deve ficar só no diretório mutável `config/`. |
| `python -m timetable.experiments.congelar_pesos <destino>` | Perfil TOML e JSON de metadados ao lado | Manual ou automaticamente chamado pelos launchers. | Duplicação pequena: TOML contém a fonte, JSON contém conteúdo/hash/metadados. Futuramente o JSON pode ser incorporado ao manifesto. |
| `tuning/irace/bin/medir_custo_avaliacao.py` | `outputs/tuning/custo/custo_avaliacao_<data>.csv` ou `--saida` | Sempre ao terminar a medição. | Útil ao dimensionar custo/paralelismo; não necessário em toda campanha. |
| `tuning/irace/bin/medir_snr.py` | `outputs/tuning/snr/snr_<data>_<rótulo>.jsonl`; `.configs.json` quando gera as configurações | Invocação explícita; `--saida` muda destino; `--resumir` só lê e imprime. | Instrumento de sinal/ruído; manter se a metodologia usa essa análise. Não substituir JSONs completos de avaliação definitiva por estes resumos. |
| `tuning/irace/bin/confrontar_configuracoes.py` | `outputs/results/confronto_<data>_<rótulo>.jsonl` e `.configs.json` | Invocação explícita; `--saida`; `--resumir` só consulta. | Comparação default/sintonizado útil, mas é outro protocolo/formato. Unificar com o runner de campanha reduziria manutenção. |
| `tuning/irace/bin/piloto_racing.ps1` | Por combinação: `train.txt`, `scenario.txt`, `irace.stdout.log`, `irace.Rdata` e eventuais dumps | Comando de piloto separado, real ou sintético conforme opções. | Diagnóstico do desenho do racing; resultados sintéticos não medem qualidade do solver. |
| `tuning/irace/bin/profile_alns.py` | `.prof` no caminho escolhido | Apenas com `--saida`; sem isso imprime o perfil no terminal. | Utilitário ativo de diagnóstico. |
| `medir_paralelismo.py`, `resumir_piloto.py`, `conferir_config_tuned.py` | Não há exportação persistente própria identificada | Relatórios no terminal. Redirecionamento `>`/`Tee-Object` é uma decisão do usuário. | Não produzem arquivos automaticamente só por existirem. |
| `smoke_test.py` | Sem relatório persistente próprio; ao invocar o target pode haver os avisos condicionais acima | Comando separado e também helper importado por ferramentas de sintonia. | Manter como validação; ausência de arquivo de saída não significa código morto. |

Fontes principais: `run_irace.ps1::Freeze-Pesos` (209), ramos Check/Recuperar
(219/235), manifesto (292–316) e captura de log (355–356);
`target_runner.py::main` (324–330/355–405); `extrair_melhor.R` (83/98/140);
`aplicar_config.py::main` (431–433).

**Lacuna importante:** o target do irace atualmente imprime apenas custo e tempo; ele
chama o solver diretamente e **não** passa por `run_instance`, portanto **não grava
um JSON de solução para cada avaliação**. Isso evita milhares de grades, o que é bom.
As elites devem ser reavaliadas pelo fluxo canônico para produzir as soluções,
componentes e dados do artigo. Não prometer que o Rdata contém as grades completas.

**Outra lacuna:** o launcher congela pesos e registra versões/commit, mas não empacota
todos os fontes, entradas e iniciais como `estudo_reprodutivel.py`. Commit + quantidade
de arquivos modificados não preserva o conteúdo de um checkout sujo. Antes de reduzir
seu acervo, é necessário preservar essas dependências da campanha irace selecionada.

## 3. Referência institucional, planilhas auxiliares e documentos

| Origem | Saídas | Quando | Necessidade |
|---|---|---|---|
| `scripts/gerar_instancia_cc_20262.py::main` | **Atualmente** `data/instances/VIX_20262.txt` e `outputs/solucoes/VIX_20262/referencia_ufes.csv` | Sempre ao invocar. Apesar do nome antigo CC, o destino atual é VIX. | O TXT passa a ser entrada oficial do solver; o CSV é referência para comparação institucional, não saída descartável do ALNS. Preservar versão e fontes. |
| Leitura de oferta pelo mesmo gerador | `data/oferta_di_20262.json` | Atualizado quando existe PDF não vazio para extração; caso contrário o cache é lido. | Atualmente o PDF local está vazio. Este JSON é uma fonte de entrada efetiva e não deve ser removido como cache regenerável sem antes recuperar o original. |
| `scripts/avaliar_referencia_ufes.py <instância> <referência>` | `outputs/comparacoes/<instância>/comparacao_ufes_alns.json` e `.xlsx`, ou destino `--saida` | Sempre nesse comando. `--resultado-alns` fixa a execução; sem ele busca a mais recente compatível. | Comparação institucional útil para apresentação. Congelar os caminhos/hashes usados; seleção implícita da “mais recente” é inadequada para uma tabela publicada reproduzível. |
| `scripts/gerar_comparacao_ufes_alns.mjs`, chamado pelo Python anterior | `<nome>_previews/`: nove PNGs, `inspecao_componentes.txt`, `inspecao_erros.txt` | Atualmente automáticos, sem flag para desabilitar. Há ainda um `.xlsx.inspect.ndjson` observado na saída do runtime. | Diagnóstico visual, não dados científicos. Candidato a `--previews`/`--diagnostico`, desabilitado por padrão. A inspeção NDJSON encontrada ocupa 3,44 MB, mais que a planilha. |
| `scripts/gerar_planilha_parametros.py` | `docs/parametros_espaco_busca_alns_proposto_<data>.xlsx` | Manual; `--data`/`--saida` opcionais. Também executado automaticamente pelo CI Windows. | Documentação útil, mas não é dado experimental. Conservar versão publicada/atual; históricos podem ser arquivados. Parte da prosa é fixa e contém referências históricas, portanto regenerar não atualiza toda a interpretação. |
| `scripts/gerar_catalogo_alns.py` | `docs/guias/catalogo_alns.xlsx`, ou `--saida` | Só quando chamado. | Catálogo didático com conteúdo mantido no script; candidato a consolidar com a documentação de parâmetros/operadores. Não é necessário após cada rodada. |
| `scripts/relatar_estudo.py` | `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/resultados_20260908.tex` e `.../dissertacao_mestrado/capitulos/resultados_20260908.tex` | Sempre quando o comando chega à escrita; argumentos permitem escolher estudo/perfil/transferência. | Esses arquivos são realmente incluídos nos documentos atuais. Manter a evidência que os originou. |
| Mesmo relator, sem `--parcial` | `convergencia_20260908.pdf` e `.png` na pasta do artigo; `analise_validada.json` e `transferencia_validada.json` na pasta do estudo | Apenas relatório completo. `--parcial` ainda escreve os dois TEX. | PDF é consumido pelo LaTeX; PNG é alternativa de apresentação; JSONs são resumos derivados. O relator está vinculado ao protocolo histórico e contém números/textos fixos. Não é um gerador genérico seguro para campanhas novas. |
| Compilação LaTeX de artigo/dissertação/pseudocódigos | PDFs finais e auxiliares `.aux`, `.log`, `.out`, `.toc`, `.lof`, `.lot`, `.bbl`, `.blg`, `.brf`, `.idx`, `.ind`, `.ilg`, `.fls`, `.fdb_latexmk`, `.synctex.gz`; possíveis PDFs convertidos de EPS | Somente compilação por LaTeX/latexmk/editor, não pela CLI do solver. | Guardar fontes bibliográficos/figuras e PDF da versão publicada. Auxiliares de compilação são regeneráveis; logs necessários apenas para diagnosticar a compilação. |
| `scripts/render_study_docs.py` | `outputs/documentacao/documentacao_projeto_timetable.html` e `.pdf` | Só ao invocar; lê Markdown fixo no mesmo diretório. | Esse Markdown não existe no checkout inspecionado. É candidato forte a arquivar ou recuperar a fonte; não é parte da rotina atual. |
| `scripts/baseline_pre_unificacao.py` | `outputs/baseline_pre_unificacao.json`, ou `--saida` | Somente comando específico. | Instrumento histórico de assinatura de regressão da unificação; reconstrói MRV e executa protocolo próprio. Não é baseline científica corrente do pipeline de melhor inicial salva. Candidato a `legacy/` após conferir dependências externas. |
| `scripts/manutencao/limpar_travessoes.py` | Relatório textual em `--relatorio`, quando solicitado; pode editar fontes conforme modo | Somente manutenção explícita. | Não é exportação experimental; não executar em campanhas. |

A comparação UFES depende atualmente de Node e módulos do runtime de planilhas do
Codex (`avaliar_referencia_ufes.py::_node_artifact_tool`,27). Não é equivalente à
exportação CLI, que usa openpyxl. Para regeneração independente em outro computador,
essa dependência deve ser documentada/congelada ou substituída por uma implementação
portável. Os PNGs hoje também participam da verificação de sucesso após falha nativa
do processo; torná-los opcionais exige ajustar essa validação, não só remover a escrita.

**Entradas que não são lixo gerado:** as planilhas institucionais CC/EC em `data`,
`oferta_externa_20262.json`, os TXT/CTT, `config/pesos_soft.toml`, arquivos de cenário/
parâmetros/treino/teste do irace, `.bib`, figuras e artigos de referência. Mesmo quando
um TXT é produzido por gerador, ele vira uma entrada versionada do experimento.

## 4. Exportadores antigos ainda presentes no pacote

O rastreamento estático encontrou as chamadas de persistência abaixo somente no
pipeline arquivado, ou nenhuma chamada no fluxo atual. As antigas flags não estão
disponíveis em `timetable.cli` hoje.

| Arquivo / função | Saída antiga | Situação / recomendação |
|---|---|---|
| `utils/solution_writer.py::salvar_solucao_txt` (34) | `outputs/solucoes/<instância>/saida_melhor_<construtivo>.txt` | Chamado por `legacy/pipeline_20260907/runner.py`. Candidato a mover junto do legado. Não confundir com `referencia_ufes.csv`, ainda usada. |
| `utils/run_logger.py::salvar_run_summary` (23) | `outputs/logs/runs/<instância>.json` | Escrita legada. **Não mover o módulo inteiro sem adaptação:** `gerar_run_id` permanece usado pela CLI e avaliação de orçamentos. |
| `utils/config_snapshot.py::salvar_config_snapshot` (169) | `outputs/config_snapshot_ultimo.json` | Persistência separada antiga. **Manter `criar_config_snapshot`:** o runner atual incorpora seu resultado no JSON canônico. |
| `experiments/destrutivos_stats.py::exportar_destrutivos_csv` (59) | `outputs/analises/destrutivos/<instância>__destrutivos.csv` | Somente chamada no runner arquivado. Estatísticas atuais já estão no JSON da rodada. |
| `experiments/reparos_stats.py::exportar_reparos_csv` (63) | `outputs/analises/reparos/<instância>__reparos.csv` | Mesma situação; candidato a legado ou substituição por exportador de campanha. |
| `utils/instance_readme.py::escrever_readme_instancia` (55) | `outputs/instancias/<instância>/00_README.md` | Uso legado. Preferir manifesto da campanha e resumo derivado. |
| `utils/logging_setup.py::setup_logging` (36) | Arquivo `.log` passado ao helper | Somente importador encontrado no CLI arquivado. A CLI atual imprime progresso e não usa esse FileHandler. |
| `utils/experiment_logger.py::ExperimentLogger` (149) + `utils/soft_details_export.py` | Estruturas para várias abas antigas, inclusive Tabu | Uso ligado ao runner arquivado; não escrevem arquivos por si. Candidatos a migrar para legado. |
| `visualization/construction_html.py::gerar_html_construcao` (34) | `outputs/visualizacao_construcao/<instância>/construcao.html` | Chamada só no runner arquivado; antiga opção `--visualizar-construcao`. Não sai da CLI atual. |
| `visualization/snapshots.py::SnapshotCollector.salvar_json` (108) | `snapshots_construcao.json` ao lado do HTML | Exportação não conectada à CLI atual; o construtivo ainda possui instrumentação opcional. Não mover sem tratar importação/contrato do construtivo. |
| `visualization/export_pipeline.py::exportar_excel_horarios` | Antigamente `outputs/instancias/<instância>/{melhor_construtivo,pos_alns}/01_horarios.xlsx` | **Ativo e necessário:** reutilizado pela nova exportação `--dir-excel`. Os diretórios antigos estão obsoletos, a implementação não. |
| `utils/operator_metrics.py` | Antigas tabelas de movimentos/métricas | Ainda referenciado no ALNS e nos construtivos, embora a coleta opcional não seja ativada pelo runner normal. Não confundir com ausência das estatísticas atuais em `alns.operadores`. |
| `utils/metrics.py::Timer` | Sem arquivo próprio | Importador encontrado apenas no runner legado. Candidato à mesma organização, sem impacto no volume de dados. |
| `legacy/gerar_pdf_alns/gerar_pdf_alns.py` | `docs/guias/alns_kiefer_explicacao.pdf` | Já arquivado; documentação explicativa, não relatório de campanha corrente. |
| `legacy/analise_sensibilidade/alns_kiefer/exportador.py` | XLSX com Resultados, Operadores, Tabela7, Parâmetros, Sensibilidade e trajetórias opcionais | Já arquivado; não utilizado pela ablação reativa atual. |

Outros arquivos antigos existentes, como `data/solucoes_cpp/*.txt`, PDFs de análise
em `outputs/analises/app` e figuras históricas de irace, não possuem produtor conectado
à CLI atual identificado nesta auditoria. Classificar como acervo histórico/derivado,
não como saída automática corrente. Scripts pontuais em `outputs` (auditoria, baseline,
conferência de resultados e inspeção de PDFs) também não são entrypoints da produção;
guardar apenas os que tornam reproduzível uma evidência que será mantida.

## 5. Testes, CI e arquivos de ferramenta

- `pytest` comum cria cache e usa diretórios temporários para fixtures; os testes de
  pipeline/Excel geram JSONs e XLSX nesses temporários. Isso não é campanha científica.
- `--junitxml=<arquivo>` gera XML somente quando solicitado. Cobertura depende das
  respectivas opções; não é saída padrão configurada deste projeto.
- `.github/workflows/windows.yml` executa automaticamente em push/PR ou manualmente:
  planilha de parâmetros, testes com `outputs/ci/junit.xml`, Toy construir/ALNS e upload
  de `outputs/ci` e `outputs/execucoes/toy_UFES`. Esses resultados pertencem à máquina do
  GitHub Actions; não aparecem localmente sem download.
- Instalação/execução pode criar `.venv`, `__pycache__`, `.pyc`, metadados de pacote e
  caches. Distribuição só quando solicitada gera wheel/sdist/build. Não são evidência
  científica. O lock e a identificação do ambiente importam mais que copiar a venv.
- `outputs/pdfqa_*`, `validacao_excel_cli_*`, `citacoes_links_*` e similares contêm
  PNG/JPG, XML/JSON/TXT e scripts de verificações anteriores. Conservar um comprovante
  da validação da versão publicada; prévias intermediárias podem ir para `to_delete/`.

## 6. Inventário físico e volume

Em `outputs`: **2.162 arquivos, 363,23 MB**, excluindo ambientes/dependências/caches.
Os principais formatos: 541 JSONs (324,18 MB), 115 PNGs (14,18 MB), 652 fontes Python
(5,38 MB), 506 logs (5,05 MB), 1 NDJSON (3,44 MB), 55 Rdata (2,83 MB), 9 ZIPs
(2,20 MB), 19 XLSX (0,38 MB), 29 CSVs (0,15 MB). Rdata inclui também pilotos em outras
subpastas de tuning. Portanto, planilhas não são o principal custo de armazenamento.

| Pasta em `outputs/` | Arquivos | MB | Tratamento recomendado |
|---|---:|---:|---|
| `ablacao_BRISINGR-20260908_114314` | 652 | 207,035 | Campanha histórica com 280 rodadas e pesos anteriores em VIX; arquivar evidência se sustenta decisão de operadores. Não misturar com nova ablação. |
| `estudo_20260908` | 236 | 47,899 | 60 rodadas, fonte das tabelas históricas atuais: preservar pacote. |
| `transferencia_20260908` | 273 | 22,043 | 24 rodadas de transferência, usadas pelo relator: preservar pacote. |
| `baseline_BRISINGR-20260908_032024` | 155 | 17,377 | 20 rodadas com ponderação anterior em VIX: arquivar como baseline histórico. |
| `pdfqa_20260908` | 109 | 13,451 | Prévias/checagens; conservar comprovante final, arquivar ou quarentenar intermediários. |
| `execucoes` | 25 | 13,144 | Mistura de versões/pesos e execuções manuais. Classificar por proveniência, não pela pasta ou data apenas. |
| `tuning` | 248 | 8,302 | Campanhas, pilotos, checkpoints e diagnósticos. Preservar campanha usada/ativa; separar tentativas abandonadas. |
| `validacao_pesos_unificados_20260908` | 137 | 6,143 | Cinco rodadas canônicas com pesos unificados mais verificações; preservar prova resumida e pacote de evidência. |
| `comparacoes` | 14 | 5,618 | Comparação UFES corrente e prévias. JSON/XLSX úteis, diagnósticos opcionais. |
| `ablacao_verificacao_20260908` | 146 | 4,520 | Verificação funcional; não somar a experimento real. Arquivar com validação correspondente. |
| `perfil_20260908` | 18 | 3,541 | Perfis utilizados no relato histórico de desempenho: preservar evidência. |
| `visualizacao_construcao` | 2 | 2,801 | HTML/snapshots de fluxo antigo; diagnóstico opcional. |
| `construtivos` | 6 | 2,369 | Pasta antiga, mas há usos explícitos recentes possíveis; resolver referências de campanhas antes de mover. |
| `avaliacao_manual_20260908_164123` | 10 | 1,691 | Iniciais e cinco Excel para inspeção. Manter se consulta ativa; não substituir os JSONs em `execucoes`. |
| `construtivos_pesos_unificados_20260908` | 5 | 1,607 | Diretório padrão vigente; manter. |
| `construtivos_20260908` | 5 | 1,606 | Preparação histórica; preservar se referenciada, senão arquivar. |
| `validacao_latex_20260907` | 6 | 0,782 | Build/diagnóstico de versão anterior. |
| `construtivos_fixas_BRISINGR-20260908_114314` | 2 | 0,755 | Dependências da ablação histórica; incluir no pacote se necessárias. |
| `baselines` | 11 | 0,604 | Evidência de regressão histórica; preservar a usada pelos testes/relatos. |
| `citacoes_links_20260908` | 3 | 0,462 | Validação de links PDF; manter comprovante final se útil. |
| `validacao_fixas_20260908` | 10 | 0,360 | Validação histórica, não dado experimental corrente. |
| `validacao_excel_cli_20260908` | 5 | 0,245 | Prévias/roteiro de QA; opcionais. |
| `validacao_20260908` | 17 | 0,202 | Resultados de testes/checagens históricas. |
| `instancias` | 12 | 0,201 | Excel do pipeline antigo; derivado, não entrada oficial. |
| `analises` | 19 | 0,122 | CSVs de operadores legados e triagens antigas; fora da exportação atual. |
| `validacao_windows` | 5 | 0,076 | Validação de instalação; preservar resumo aplicável. |
| `construtivos_fixas_20260908` | 1 | 0,075 | Inicial de regressão; conferir dependências. |
| `auditoria_entradas_20260908` | 7 | 0,055 | Auditoria de estado anterior das entradas; histórico documental. |
| `logs` | 8 | 0,049 | Logs/sumários antigos; não são o JSON canônico atual. |
| `testes_restricoes_20260908` | 2 | 0,032 | Evidência de testes; não amostra científica. |
| `excel` | 1 | 0,030 | Exportação manual de consulta. |
| `solucoes` | 10 | 0,023 | Mistura: referência UFES ativa e TXT legados. Não mover a pasta inteira. |
| arquivo na raiz (`config_snapshot_ultimo.json`) | 1 | 0,011 | Snapshot separado legado, não produzido pelo runner atual. |
| `results` | 1 | 0,001 | Estrutura prevista de resultados oficiais, ainda não organização efetiva de todo o acervo. |

### Redundância medida

Compressão individual em memória: **324.182.693 bytes de JSON → 16.837.402 bytes**, uma
redução de **94,8%**, sem alterar conteúdo. Isso é uma medição zlib, não tamanho garantido
de um futuro ZIP com todos os formatos. Nenhum arquivo foi comprimido no disco.

Na ablação de 280 rodadas, só o campo `construcao` representa aproximadamente **78 MB**
ao serializar cada campo isolado com indentação. Ele repete as avaliações dos quatro
construtivos em cada rodada. A trajetória representa outra parcela grande. Primeira
ação recomendada: compressão; segunda: separar metadados e inicial comuns por campanha,
com hashes e pacote autocontido, sem perder a possibilidade de auditoria.

Os fontes extraídos duplicam `fontes.zip`, mas são uma **cópia de trabalho necessária
durante a campanha**. Depois do encerramento podem ser reconstruídos do ZIP, desde que
o procedimento de leitura/reexecução restaure os caminhos esperados. Não apagar essa
árvore enquanto workers a importam.

### Git

`git ls-files outputs` retornou **636 arquivos rastreados**. Exemplos: 176 em
`estudo_20260908`, 249 em `transferencia_20260908`, 109 em `pdfqa_20260908`, além de
iniciais, CSVs de operadores e `config_snapshot_ultimo.json`.

Logo, a intenção do `.gitignore` não corresponde inteiramente ao índice. Regras de
ignore não deixam de versionar um arquivo já rastreado, e nem todos os nomes de
campanhas estão cobertos. Uma futura organização deve tratar o índice explicitamente,
sem apagar a cópia local ou a evidência. Retirar do índice não reduz o histórico Git
já publicado; reescrever o histórico seria outra operação, não necessária agora.

## 7. O que realmente precisa permanecer para artigo e dissertação

| Afirmação / análise | Evidência mínima |
|---|---|
| Melhoria da FO | Antes/depois por rodada, penalidades brutas, pesos, custos, definição do avaliador e inicial. |
| Factibilidade | Grade completa e resultado da checagem canônica; entradas, fixações e regras compatíveis para revalidar. |
| Média, desvio, mediana, melhor/pior | **Todas** as sementes planejadas, inclusive falhas e orçamentos interrompidos, com critério de inclusão/exclusão. |
| Comparação pareada | Mesmas instâncias/iniciais/sementes e fatores controlados; identificar explicitamente o fator alterado. |
| Eficiência / orçamento | Iterações solicitadas/executadas, motivo de parada, tempo por etapa, hardware, paralelismo e regime de medição. |
| Convergência | Histórico do melhor FO ao longo das iterações; tempo acumulado se a figura usa eixo temporal. |
| Contribuição de operadores | Base e versões sem operador, pares válidos, parâmetros/portfólios e resultados de todas as réplicas. Frequência de uso sozinha não demonstra contribuição causal. |
| Efeito da sintonia | Rdata/cenário/parâmetros, seleção de elite, divisão treino/teste e reavaliações finais pelo runner. |
| Comparação UFES | Fonte institucional e transformação aplicada, referência CSV, entrada e resultado ALNS fixados, método de atribuição de salas e JSON da comparação. |
| Reprodutibilidade | Fontes exatos, entradas, configuração, perfil de pesos, iniciais, sementes, versões/lock, comando e hashes. |

Os JSONs atuais são autodescritivos, mas hashes não recuperam bytes perdidos. Uma
execução CLI manual não cria automaticamente `fontes.zip` nem copia sua instância;
para preservá-la como resultado oficial, anexar as dependências exatas ou referenciar
um snapshot realmente recuperável. O PDF ou Excel sozinho não supre esses requisitos.

**Não eliminar os dados das tabelas atuais:** o artigo inclui `resultados_20260908.tex`
em `tabela_horario.tex:347`; a dissertação inclui o correspondente em
`capitulos/ch4-avaliacao.tex:3`. O relator depende de `estudo_20260908`, `perfil_20260908`
e `transferencia_20260908`. Esses experimentos registram pesos históricos diferentes
em VIX (sala 2, horário 3, demais 1), enquanto ALG usa a ponderação hoje unificada.
A data 08/09 sozinha não identifica a política de pesos: houve campanhas distintas
no mesmo dia. São evidência histórica, não amostra uniforme da configuração atual.

Mudar pesos e reavaliar uma grade antiga permite uma comparação **daquela grade sob
outro avaliador**; não reproduz a trajetória que uma busca executada com os novos
pesos teria seguido. Não renomear tais resultados como uma nova campanha equivalente.
Uma mudança apenas editorial também não invalida automaticamente um experimento.

## 8. Estrutura mínima proposta

Durante a execução, preservar arquivos independentes por worker:

```text
outputs/campanhas/<id>/
  manifesto.json
  fontes.zip                         # código, entradas, TOML, pesos, lock
  fontes/                            # cópia de trabalho temporária
  iniciais/<instância>.json
  rodadas/<instância>/<run_id>.json
  logs/<run_id>.log                   # enquanto executa / diagnóstico
  resumo.csv                         # derivado consolidado ao concluir
  excel/<instância>.xlsx              # somente quando solicitado
```

Após validar completude, empacotar sem perda em uma campanha fechada:

```text
outputs/arquivo/<id>.zip              # manifesto, fontes, iniciais e TODAS as rodadas
outputs/results/<id>/resumo.csv       # acesso rápido para análise
outputs/results/<id>/...              # apenas figuras/tabelas/Excel escolhidos
```

Essa é uma proposta, **não está implementada**. Não é necessário adotar banco de dados
agora. Um arquivo único compartilhado por todos os workers acrescentaria problemas de
concorrência/recuperação; um ZIP final resolve a quantidade de arquivos visíveis sem
mudar o funcionamento científico. Também é possível guardar os resumos dentro do ZIP
e manter fora somente os arquivos usados no dia a dia.

Critérios para encerrar e arquivar:

1. Manifesto identifica matriz prevista, versões e dependências.
2. Todas as rodadas têm resultado ou erro registrado; falhas não somem do resumo.
3. Factibilidade/orçamento e pares comparáveis foram verificados.
4. Resumo reconcilia com as rodadas; tabelas publicadas identificam a campanha.
5. Pacote passa por teste de integridade e restauração; campanhas/processos não usam
   mais os diretórios que serão movidos.
6. Só então mover derivados redundantes para `to_delete/` ou acervo `legacy/`, conforme
   a orientação do projeto. Não remover permanentemente nesta etapa.

## 9. Plano recomendado, sem mudar algoritmos

1. **Organizar acervo e Git:** registrar campanha oficial/histórica/diagnóstico/em
   andamento, preservar tabelas publicadas e dependências; corrigir a política de
   rastreamento de saídas. Não escolher o que descartar somente pela idade.
2. **Criar fechamento de campanha:** validação, resumo e ZIP com todas as rodadas.
   Compressão dá o maior ganho imediato com o menor risco metodológico.
3. **Tornar diagnósticos opcionais:** prévias/inspeções da comparação UFES e retenção
   de logs/perfis; manter avisos de falha e orçamento na evidência relevante.
4. **Separar exportação de execução:** comando que lê JSON salvo e gera Excel/CSV/PDF
   sem executar novamente o ALNS. Evita rodadas desnecessárias só para visualizar.
5. **Remover repetição de metadados por campanha:** iniciais e avaliações construtivas
   uma vez, referenciadas por hash. Preservar um pacote autocontido e migrador de formato.
6. **Unificar checkpoints e resumos:** JSON canônico para recuperação e CSV/XLSX como
   derivados sob demanda; consolidar os dois scripts de orçamento.
7. **Arquivar exportadores desacoplados:** funções antigas da tabela da seção 4,
   mantendo helpers ainda ativos e os contratos de instrumentação.
8. **Generalizar o relatório científico:** retirar datas, números e protocolo fixos de
   `relatar_estudo.py`; ler dados congelados da campanha escolhida. Preservar o gerador
   histórico com suas fontes para rastrear os textos já produzidos.
9. **Completar proveniência do irace:** congelar código/entradas/iniciais/cenário junto
   dos pesos; reutilizar o mecanismo de campanha, sem gravar milhares de Excel/grades.

Não há motivo para guardar indefinidamente todas as tentativas exploratórias como
arquivos soltos. Há motivo para manter, em pacote pequeno, as campanhas que sustentam
resultados ou decisões e a evidência das falhas relevantes. O núcleo atual atende ao
registro por rodada; falta principalmente a gestão de campanha e de seu ciclo de vida.
