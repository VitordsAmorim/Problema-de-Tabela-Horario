# Fechamento de campanhas

> Ampliação em 11/09/2026: pilotos de parâmetros e campanhas do novo executor irace
> também podem ser fechados. Ver [Acervo de resultados](ACERVO_RESULTADOS.md) para
> comandos, retomadas, arquivamento interrompido e transferência. O procedimento
> abaixo detalha o protocolo original dos estudos, que permanece compatível.

O fechamento não muda o solver. Reavalia as soluções com o código congelado, verifica
completude e proveniência e conserva todas as rodadas em um ZIP. Um único CSV agregado,
com FO, dispersão, sementes, tempo e custos por componente, fica disponível para análise.
Resultados históricos e campanhas em andamento não são reorganizados automaticamente.

## Uso — PowerShell na raiz

Uma campanha nova pode ser fechada automaticamente ao terminar:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$campanha = "outputs/campanhas/orcamentos_$(Get-Date -Format yyyyMMdd_HHmmss)"
python scripts/estudo_reprodutivel.py --modo orcamentos --iters 740 --seeds 42 43 44 45 46 --workers 4 --saida $campanha --fechar
```

Para a estudo fatorial (exige iniciais compatíveis já preparadas):

```powershell
$campanha = "outputs/campanhas/fatorial_$(Get-Date -Format yyyyMMdd_HHmmss)"
python scripts/sensibilidade_operadores.py --modo triagem --iters 740 --seeds 42 43 44 45 46 --processos 4 --saida $campanha --fechar
```

Não é preciso executar outra campanha só para testar o fechamento. Para uma campanha
gerada pelo protocolo novo e já encerrada:

```powershell
python scripts/fechar_campanha.py $campanha --mover-originais
```

Sem `--mover-originais`, cria/verifica o pacote e conserva a pasta de trabalho no lugar.
`--fechar` nos dois scripts equivale a fechar **com movimentação para quarentena**.
Nenhum desses comandos executa novamente o ALNS durante o fechamento.

Resultados, usando o nome da pasta da campanha como identificador:

```text
outputs/arquivo/<campanha>.zip
outputs/results/<campanha>/resumo.csv
to_delete/campanhas/<campanha>/        # originais, se pediu movimentação
```

O ZIP é o registro arquivado; o CSV é uma visão agregada. O pacote contém as rodadas
completas, manifesto, iniciais, logs, resumos preexistentes e `fontes.zip`. A árvore
extraída `fontes/` não entra novamente: seus bytes são conferidos contra o snapshot.
Os metadados `fechamento.json`, dentro do ZIP, registram hashes de todos os membros,
inventário original e hash do resumo externo. Há uma única cópia nova do CSV, fora do ZIP.

Para conferir um pacote após copiar para outro computador:

```powershell
python scripts/fechar_campanha.py "outputs/arquivo/NOME_DA_CAMPANHA.zip" --conferir
```

Conferir verifica integridade e hashes, não reexecuta a avaliação científica. Para
inspecionar as fontes, extraia o ZIP da campanha e depois seu `fontes.zip` em `fontes/`.
Manifestos originais podem conter caminhos absolutos da máquina de origem; esses caminhos
exigem adaptação para reexecução em outra máquina, mantendo os hashes e arquivos originais.

## Como a duplicação é controlada

- Cada rodada continua tendo apenas seu JSON canônico; não cria outra cópia de solução
  para cada formato de apresentação.
- A estudo fatorial mantém um checkpoint `rodadas.json`. Os CSVs antigos de rodadas e resumo
  agora só saem com `--exportar-csv`; não são regravados a cada rodada.
- Repetir o fechamento não cria outro ZIP ou outro CSV. O comando confere os existentes
  e recusa sobrescrever dados alterados ou campanha diferente com o mesmo nome.
- O código congelado entra uma vez, em `fontes.zip`; a árvore de trabalho não é duplicada
  no arquivo final. Não foi modificado o formato dos JSONs antigos, inclusive suas
  redundâncias internas: compressão reduz o volume sem perder compatibilidade.
- Nenhum arquivo é apagado definitivamente. Por orientação do projeto, os originais
  vão para `to_delete/campanhas` quando solicitado. **Isso ainda ocupa espaço em disco**;
  é a cópia de segurança temporária, não outra amostra experimental. A eliminação definitiva
  dessa quarentena depende de uma decisão posterior do autor.
- Campanhas novas, arquivos ZIP e quarentena não entram automaticamente no Git.
  Os CSVs pequenos de `outputs/results` podem ser versionados. Os arquivos antigos já
  rastreados não foram retirados do índice nesta alteração.

## Proteções e limites

O manifesto do estudo agora lista explicitamente todas as rodadas previstas. No estudo fatorial,
o plano vem de `tarefas`. `execucao.json` identifica execução em andamento, término ou falha.
O fechamento exige conclusão, matriz exata (sem faltas/extras/duplicatas), sementes e
orçamentos completos, inicial e instância correspondentes, pesos e fontes com os hashes
esperados, solução final factível e reavaliação de antes/depois pelo snapshot.

Resultados incompletos não são silenciosamente descartados ou promovidos a campanha
concluída. Permanecem na pasta original para investigação. O CSV não mistura configurações,
instâncias, horizontes ou modos completo/incremental.

A campanha não pode ser modificada enquanto fecha. O inventário é conferido antes e
depois da validação/empacotamento e antes de mover os originais. Diretórios com links,
junctions ou destinos fora de `outputs` são recusados. Uma falha de empacotamento pode
deixar `.zip.parcial`; ele é preservado para inspeção, sem sobrescrita automática.

O protocolo atual é para **estudos de orçamento/perfil e estudos de operadores novos**. Não fecha
automaticamente diretórios antigos sem estado de execução/matriz verificáveis, diretórios
de JSONs soltos da CLI nem campanhas irace. Esses formatos precisam de adaptação específica;
o comando os recusa em vez de presumir que terminaram. Em particular, não usar na campanha
irace que ainda esteja executando no outro computador.

O ambiente Python utilizado no fechamento precisa conseguir importar o código congelado
e suas dependências. Se a versão antiga do avaliador não conseguir ser executada nesse
ambiente, o fechamento falha e mantém todos os dados. Não adapta pesos ou expectativas
para obter aprovação.

Arquivos: `scripts/fechar_campanha.py`, `timetable/experiments/fechamento.py` e
`timetable/experiments/campanha.py`. Contratos: `tests/test_fechamento_campanha.py`.

## Validação em 09/09/2026

- Testes direcionados: 42 aprovados; suíte completa: **334 aprovados**, zero
  falhas, zero skip, 168,8 s, em 09/09/2026 11:30, antes do commit `cd65713`.
  Registro: `outputs/validacao_fechamento_20260909/junit.xml`. Número daquele
  momento, não a contagem corrente: `cd65713` acrescentou testes e a suíte passou
  a coletar 353.
- Uma falha inicial de teste revelou a decodificação incorreta do stderr do Python
  isolado no Windows. Corrigida com `-X utf8`; a verificação da FO adulterada passou
  a recusar o registro com a mensagem correta. Nenhuma expectativa científica mudou.
- Ablação de verificação: Toy_UFES, seed 42, 3 iterações, 2 processos, 28 rodadas;
  todas completas e factíveis. Pacote `verificacao_fechamento_20260909.zip`: 569.539 bytes.
- Na rodada base Toy: FO **350 → 145**, oito aulas alteradas, zero violações duras,
  3/3 iterações; ALNS 0,231 s. Custos antes/depois: sala 0/0, horário 50/45,
  janelas 100/0, compactação 200/100, optativas 0/0, sobrecarga 0/0.
  Reproduz a FO da verificação anterior de três iterações; não compara esse resultado
  com as campanhas de 740 iterações. Os quatro construtivos não foram rerodados nessa
  estudo fatorial: foi carregada a inicial compatível já salva, como exige o protocolo.
- Estudo de integração: ALG_20232, seed 42, 3 iterações, 1 worker; os quatro
  construtivos foram preparados pelo script. FO **1635 → 1545**, factível, 3/3 iterações,
  ALNS 0,367 s. Pacote `verificacao_estudo_fechamento_20260909.zip`: 345.044 bytes.
- Os dois comandos usaram `--fechar`; retiraram somente suas pastas de verificação da
  área ativa, preservando-as em `to_delete/campanhas`. A repetição do fechamento manteve
  hashes idênticos, sem novos ZIP/CSV. A conferência independente do ZIP também passou.
- CSVs de acesso rápido: `outputs/results/<nome-da-verificação>/resumo.csv`.
  São verificações de integração, não resultados definitivos para o artigo.
- Tempos medidos com testes concorrentes: não usar como benchmark de desempenho.
- Nenhum arquivo de solver, avaliação, restrições ou operações da solução foi alterado.
