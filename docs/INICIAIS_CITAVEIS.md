# Construtivos descartáveis e citáveis

Há duas categorias de armazenamento. A duração da execução não determina a categoria.

| Categoria | Destino | Retenção |
| --- | --- | --- |
| Descartável | `outputs/testes/construtivo/atual/iniciais/<instancia>/melhor.json` | Substituído após o próximo teste bem-sucedido. |
| Citável | `outputs/campanhas/<nome>/construtivos/<instancia>/melhor.json` | Preservado; não sobrescrever. |

Pilotos preservados seguem a mesma convenção interna:
`outputs/pilotos/<nome>/construtivos/<instancia>/melhor.json`.
Os scripts científicos aceitam `--saida`; a pasta citável dentro dela sempre se
chama `construtivos`. `--dir-construtivos` continua permitindo uma origem/destino
explícito. Os arquivos congelados de campanhas anteriores conservam seu formato.

## Uso habitual

Na raiz do projeto, PowerShell:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"

# Descartável: repetir substitui o último teste de construção.
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42

# Citável individual: o nome deve ser novo.
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42 --preservar construcao_toy_01

# ALNS citável: conserva uma cópia da inicial utilizada, além do resultado.
.\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 99 --iters 740 --preservar avaliacao_toy_01
```

O último comando usa a inicial científica configurada no TOML. O registro guarda
separadamente `seed_alns=99` e a semente 42 da construção. Para usar uma construção
com outra semente, informar sua origem e a expectativa por `--seed-construcao`.
Essa opção confere uma inicial existente; não executa construção nem muda a seed ALNS.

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

As cópias nos caminhos anteriores permanecem como histórico. Não há migração dos
arquivos congelados do piloto de 120 avaliações: seu plano e resultados continuam
intactos. Novos pilotos usam a versão 2 do plano e o diretório unificado.

## Rodadas do irace

Com `-Campanha NOME`, a primeira rodada prepara `outputs/campanhas/NOME/construtivos`.
As demais reutilizam esse conjunto, sem regravar. Mudança das iniciais entre rodadas
é recusada. Cada rodada registra o hash do manifesto e o target verifica esse hash
e a identidade da inicial antes de executar a busca. Assim, dez sementes do irace
não exigem dez construções nem dez cópias do mesmo conjunto.

Sem nome de campanha, cada corrida independente recebe seu próprio conjunto.
O `--check` usa uma cópia descartável na área de testes. O congelamento das iniciais
não substitui o congelamento do código/ambiente necessário à campanha final.

## Git e segundo computador

Os cinco arquivos vigentes somam aproximadamente 1,61 MiB. A exceção no `.gitignore`
inclui somente `construtivos/manifesto.json` e `construtivos/*/melhor.json` nas
pastas citáveis. Testes, logs, fontes copiadas e resultados brutos continuam ignorados.
As regras históricas de arquivos já versionados são mantidas.

Os caminhos citáveis usam `-text` em `.gitattributes` para preservar bytes nos
checkouts. Após commit, push e pull, as iniciais e o manifesto ficam disponíveis
na segunda máquina. Ainda é necessário usar código, entradas, pesos e ambiente
compatíveis; não ignorar uma falha de validação por ter obtido o arquivo pelo Git.

```powershell
.\scripts\preparar_segundo_computador.ps1 -SomenteVerificar
```

O piloto histórico completo continua ignorado: para analisar suas 120 avaliações
na outra máquina, transferir a pasta inteira. Versionar iniciais não transfere
automaticamente os resultados dos experimentos.
