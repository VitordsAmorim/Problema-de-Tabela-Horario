# Resultados descartáveis e citáveis

Implementado em 11/09/2026. O formato dos JSONs canônicos da construção e do ALNS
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

As entradas oficiais, iniciais científicas e históricos usados no texto continuam
preservados. Um resultado interrompido pode ser citável; a interrupção não autoriza
apagar suas evidências. O limite de versões aplica-se aos testes descartáveis.

## 1. Preparar e executar irace

Na raiz do projeto, PowerShell, com a `.venv` de Python 3.11.9:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
# Prepara fontes e iniciais, sem iniciar a corrida.
.\tuning\irace\bin\run_irace.ps1 -Campanha irace_final_01 -Rodadas 10 -Preparar
# Executar somente quando o protocolo estiver aprovado para a campanha final.
.\tuning\irace\bin\run_irace.ps1 -Campanha irace_final_01 -Rodadas 10 -Rodada 1 -Seed 1001
```

Repetir a segunda chamada para as rodadas 2 a 10 e sementes 1002 a 1010.
Os valores de orçamento e paralelismo precisam ser iguais aos usados na preparação.
Se informar `-Iters`, `-Parallel` ou `-MaxExperiments`, repeti-los em todas as chamadas.
Omitir `-Seed` usa a semente numérica do cenário acrescida de `Rodada - 1`.
Sementes repetidas em corridas independentes são recusadas.

O executor `timetable.experiments.irace_campanha` é compartilhado pelos launchers
PowerShell e Bash. O Bash aceita `TT_IRACE_CAMPANHA`, `TT_IRACE_RODADAS`,
`TT_IRACE_RODADA`, `TT_IRACE_SEED`, `TT_IRACE_PREPARAR=1` e `TT_RSCRIPT`.
Sem nome explícito, o launcher preserva uma campanha de uma rodada com nome datado.
`-Check` continua sendo descartável e não executa o racing.

Cada campanha preserva `fontes.zip`, sua árvore de trabalho, instâncias, configuração,
cenários/parâmetros/divisão treino-teste, pesos, lock de dependências e iniciais.
As rodadas executam o target da cópia congelada. Código, ambiente e protocolo
divergentes exigem outra campanha; documentos fora do conjunto congelado podem mudar.
São registrados Python/R/irace, dependências instaladas, máquina, paralelismo,
comando, semente, estado, log e hash do Rdata. Não se cria uma grade/Excel por
avaliação do racing. As soluções detalhadas vêm das reavaliações das elites pelo runner.

Uma retomada conserva a tentativa anterior dentro da mesma rodada lógica:

```powershell
.\tuning\irace\bin\run_irace.ps1 -Campanha irace_final_01 -Rodadas 10 -Rodada 1 -Seed 1001 `
    -Recuperar outputs/campanhas/irace_final_01/rodada_01/irace.Rdata
```

A tentativa anterior precisa estar marcada como falha. O novo resultado fica em
`rodada_01/tentativa_02/`. Retomar novamente exige apontar para a última tentativa.
A cadeia e os hashes são conferidos no fechamento; retomada não conta como outra
réplica independente. Após queda abrupta, não remova marcadores de execução sem
conferir que os processos terminaram. `-Recuperar auto` não é aceito neste protocolo;
campanhas antigas continuam preservadas e não são convertidas implicitamente.

Para testar o executor completo com orçamento pequeno, existe modo substituível:

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.irace_campanha --teste `
    --cenario smoke_toy --iters 2 --parallel 4 --max-experiments 300 `
    --rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
```

O modo de armazenamento não reduz o orçamento por conta própria.

Ao aplicar uma elite, grave o TOML dentro da campanha antes de fechá-la. Execute
`extrair_melhor.R` sobre o Rdata, depois `aplicar_config.py` sobre o CSV resultante.
O conversor reconhece os metadados novos, usa as entradas congeladas por padrão,
recusa sobrescrita e grava `.origem.json` com os hashes do CSV, TOML e base.
O TOML aplicado na avaliação final deve acompanhar a campanha de avaliação também.

## 2. Fechar, conferir e restaurar

```powershell
.\.venv\Scripts\python.exe scripts/fechar_campanha.py outputs/pilotos/irace_740_20260910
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
    outputs/arquivo/irace_740_20260910.zip
```

Sem destino, usa `outputs/testes/restauracao/atual/pacote`, substituível. Um destino
explícito precisa ser uma pasta nova, sem sobrescrever uma campanha existente.
A restauração confere os arquivos originais e reconstrói `fontes/` quando
necessário. Não executa o conteúdo. Caminhos absolutos antigos nos JSONs continuam
intactos; reexportação aceita uma instância equivalente por hash em outro local.

`--mover-originais` continua opcional: transfere os originais para
`to_delete/campanhas/<nome>/` após validação. Não libera espaço nem apaga os dados.
Não mover campanhas ainda usadas por análises ou outras execuções.

## 3. Exportar somente o que for necessário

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

## 4. Publicar um conjunto pequeno e identificável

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

## 5. Git, cópia independente e retenção

As regras de ignore agora seguem categorias, sem acrescentar uma regra por pasta
datada. São permitidos iniciais/manifestos citáveis, índice, resumos, origem e
arquivos explicitamente publicados em `selecionados/`. Brutos, logs, ZIPs novos e
testes permanecem ignorados. Arquivos históricos já rastreados não foram removidos
do índice; nenhum histórico Git foi reescrito. Os bytes dos resultados selecionados
são preservados por `.gitattributes` para manter os hashes entre máquinas.

Recomendação de cópia: arquivos de trabalho locais; ZIPs fechados também em pasta
sincronizada com histórico de versões, acessível na segunda máquina. Alternativa:
HD externo atualizado regularmente. Outra pasta no mesmo disco não protege de
defeito do disco. Sincronização de pastas ativas propaga alterações/exclusões;
por isso transferir pacotes fechados e conferir seu hash.

```powershell
# Substitua o destino por uma pasta sua, sincronizada ou em outro dispositivo.
.\.venv\Scripts\python.exe scripts/acervo.py copiar `
    outputs/arquivo/irace_740_20260910.zip "D:/AcervoMestrado"
.\.venv\Scripts\python.exe scripts/fechar_campanha.py `
    "D:/AcervoMestrado/irace_740_20260910.zip" --conferir
```

O comando confere origem e destino e recusa um pacote diferente com o mesmo nome.
Nenhum serviço de nuvem foi configurado e nenhuma transferência externa foi feita.

Para originais já movidos à quarentena, `scripts/acervo.py planejar-limpeza PACOTE
--backup COPIA` exige hashes idênticos, confere a quarentena e testa restauração
numa pasta temporária. Produz somente um plano: não apaga arquivos. Antes de uma
remoção definitiva, conferir dependências de consumidores e independência da cópia.
O projeto não elimina evidências científicas automaticamente por idade ou tamanho.

## Validação em 11/09/2026

- Suíte completa: **611 testes aprovados**, em 90,41 s, com Python 3.11.9.
  Após a checagem adicional de semente no fechamento, os oito testes de acervo e
  reexportação também passaram. Sintaxe dos launchers PowerShell/Bash conferida.
- `scripts/validar_fluxo_acervo.py`: Toy, seed 42, 740 iterações e parâmetros
  idênticos à referência. FO **40 → 35**, factível, 11 aulas alteradas e 740/740
  iterações. Solução final e trajetória serializadas idênticas à referência.
  Custo final: estabilidade de horário 35, demais cinco componentes zero.
  ALNS 2,303 s nesta verificação; não é medição comparativa de desempenho.
- Racing real de integração em área substituível: cenário `smoke_toy`, seed 4242,
  duas iterações por avaliação, limite de 300 avaliações, 299 registradas no Rdata
  e cinco elites. Fechamento e restauração conferidos numa cópia temporária.
  Não é uma campanha científica nem evidência da qualidade do ALNS.
- Piloto sintético pelo PowerShell: uma combinação (`mu=5`, cinco blocos,
  ruído 0,1, limite de 300 avaliações, dois processos), concluída em cerca de 64 s
  no modo descartável. Corrigidos caminhos absolutos e passagem de argumentos
  com espaços. Nenhuma execução ALNS nesse teste.
- Piloto real de 120 avaliações: plano, hashes e grades revalidados, sem nova
  busca. ZIP de **6.002.064 bytes (5,72 MiB)**; originais de aproximadamente
  94,95 MiB preservados. Restauração integral e reexportação Excel/CSV com fontes
  históricos verificadas. A cópia de teste foi substituída por um registro pequeno
  da verificação, sem manter outra árvore de 95 MiB.
- Comparação UFES histórica reexportada sem diagnósticos: somente XLSX de
  62.090 bytes; sem NDJSON nem PNGs. A avaliação automática de uma nova comparação
  foi corretamente recusada porque não havia registro VIX_20262 compatível com o
  modelo atual; não se executou ALNS para contornar essa proteção.
- Nenhuma mudança nos arquivos de solver, pesos, restrições ou operações da solução.
  Pacotes novos e testes permanecem ignorados; resumos e origem são versionáveis.
