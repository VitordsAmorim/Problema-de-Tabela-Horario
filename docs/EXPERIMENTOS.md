# Protocolo experimental

Comandos para a raiz do projeto, depois de definir o protocolo; ler este guia não inicia
campanha. Instalação: [Windows](EXECUCAO_WINDOWS.md). Parâmetros e domínios:
[espaço de busca](espaco_de_busca.md). Onde os resultados ficam: [outputs](../outputs/README.md).
Fontes de verdade: `config/ufes/pesos_soft.toml`, `config/ufes/experimento.toml`,
`tuning/irace/scenarios/alns_reativo_740_4inst/` e, no ITC, `config/itc2007/cb_ctt/protocolo.toml`.

## Estado

UFES:

- [x] Cenário vigente `alns_reativo_740_4inst`: 10 parâmetros, 740 iterações, quatro
  instâncias de treino, 10.000 avaliações por rodada.
- [x] Piloto de racing `piloto_740_4inst_20260919_000406`: 1.200 avaliações, 740 iterações,
  quatro processos, 4h32 no host VIXNBK235659. Arquivado em
  `outputs/acervo/ufes/piloto_740_4inst_20260919_000406.zip` (versionado, sem certificação).
- [ ] Registrar a análise desse piloto (eliminações, factibilidade, orçamento por instância).
- [ ] Declarar o conjunto de teste reservado (ver decisões em aberto).
- [ ] Campanha: três rodadas de 10.000 avaliações, sementes irace 2001 a 2003.
- [ ] Reavaliar as elites com 15 sementes e escolher a configuração.
- [ ] Avaliação final no conjunto reservado.

ITC ([guia](ITC2007.md)):

- [x] Piloto de sintonia: 84 avaliações irace e 28 de validação; perfil `piloto_sintonizado.toml`.
- [ ] Iniciais científicas preservadas: hoje só existe o slot de testes em `outputs/itc/solucoes_construtivas/`.
- [x] Executor de campanha completa e paralela em
  `timetable.experiments.comparacao.cli`, com rodadas, tentativas e retomada separadas.
  O executor do piloto mantém seus limites próprios.
- [x] Partições ITC definidas: treino comp01–07, validação comp08–14 e avaliação
  comp15–21, com a equivalência comp03/comp15 declarada no relatório.
- [ ] Executar sintonia, seleção na validação e avaliação final nas instâncias reservadas.

Comum: a CLI Python reúne conferência, preparação, execução, status, retomada e análise
para ALNS/BRKGA nos dois problemas. Os planos temporais dependem de orçamento e partições
aprovados; os comandos e o protocolo estão em
[Campanhas comparáveis](#campanhas-comparáveis-de-alns-e-brkga).

## Separação das instâncias

| Papel | UFES | ITC |
|---|---|---|
| Treino e escolha de parâmetros | ALG_20232, ALG_20241, VIX_20232, VIX_20241 | comp01 a comp07 |
| Validação | Reavaliação das elites no próprio treino | comp08 a comp14, sementes 31 e 47 |
| Teste reservado | **Não declarado** | comp15 a comp21 |
| Verificação funcional | toy_UFES | Não se aplica |
| Fora da campanha | ALG_20261, ALG_20262, VIX_20251, VIX_20252, VIX_20261, VIX_20262 | |

A coluna ITC coincide com `protocolo.toml`. Por decisão do autor, comp15 integra a
avaliação final mesmo sendo equivalente a comp03 sob UD2. Essa exposição ao treino fica
declarada; a comparação inclui o conjunto completo e uma análise de sensibilidade sem comp15.

As quatro instâncias UFES congeladas estão todas no treino. As candidatas restantes são
preliminares ([dados](../data/pacotes_instancias/README.md)). Não usar o conjunto reservado
para escolher intervalos, portfólio, horizonte ou configuração. `train.txt` e `test.txt`
pertencem ao cenário `alns_reativo_740` (duas instâncias); `confrontar_configuracoes.py` exige
`--instancias-de` explícito para não usá-los por engano. Repetir sementes nas mesmas
instâncias mede robustez à aleatoriedade, não generalização.

## Cenário UFES vigente

O cenário vigente é `alns_reativo_740_4inst`, com dez parâmetros e 740 iterações
por avaliação, teto de segurança de 2.400 s e `max_iters_sem_melhoria=741` (desativado).
Não há parâmetros condicionais: as 10 declarações são exercitadas conforme os operadores escolhidos.
`selecao_reativa_b` fica em 80 a 140 (5 a 9 atualizações úteis). O custo devolvido ao
irace está em [modelo](MODELO_E_ALGORITMO.md#alns).

Racing: `train_4inst.txt` com seis blocos das quatro instâncias, `blockSize=4`,
`firstTest=3`, `mu=12` (primeiro teste após 12 avaliações por configuração),
`sampleInstances=1`, Friedman, elitismo e pós-seleção ligados, `deterministic=0`,
`capping=0`, `nbIterations`, `nbConfigurations` e `minNbSurvival` automáticos, teste
automático de elites desligado (`testNbElites=0`, `testIterationElites=0`), seis processos
por padrão. No irace 4.4.3, `elitist_init_instances` reordena avaliações antigas nas corridas
seguintes: não presumir três avaliações de cada instância nos 12 primeiros casos de toda
corrida, nem balanceamento por instância em cada eliminação.

Plano em `[campanha]` do `protocolo.toml`: três rodadas de 10.000 avaliações, reserva de
até 3.000 para seleção (não gasta automaticamente) e 15 sementes de reavaliação por
instância. São aproximadamente 1000 avaliações por parâmetro por rodada, por divisão
aritmética, sem garantia de suficiência. Pilotos têm orçamento separado.

Outros cenários: `alns_reativo_1480` (uso futuro explícito, B de 80 a 290),
`alns_reativo_740` (protocolo de `irace_final_vix_01`) e `alns_proposto` (nove parâmetros,
usado só por `smoke_toy`).

## Teste curto do irace

Integração com o cenário vigente, sem racing (deve terminar com `Check successful`):

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Iters 2 -Parallel 2 -Check
```

Racing pequeno com ALNS real na Toy, em cópia temporária com inicial compatível:

```powershell
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py `
    --categoria irace --finalidade diagnostico -- python -m pytest -q `
    tests/experiments/test_irace_colecao.py::test_racing_real_grava_tres_arquivos_e_resumos_verificaveis
```

O teste exige R/irace e confere conclusão, elites, zero cortes de orçamento e correspondência
entre Rdata e SQLite. Usa `smoke_toy`, orçamento de 300 avaliações, duas iterações ALNS por
chamada, quatro workers e semente irace 2001; não avalia qualidade. A preparação ocorre na
cópia de teste: a inicial histórica de produção não é substituída pela da Toy corrente.
`-TempoMaxS` é por chamada ALNS, não por rodada. `piloto_racing.ps1` usa runner sintético,
sem ALNS, só para estudar o racing. Para consultar uma tentativa existente, usar
`scripts/analises/consultar_irace.py PASTA_DA_TENTATIVA`.

## Piloto de parâmetros

12 configurações (referência mais 11 sorteadas), cinco sementes pareadas e as quatro
instâncias de treino: 240 avaliações a 740 iterações, construção em semente 42. As sementes
padrão são 20260910 a 20260914.

```powershell
$nomePiloto = "piloto_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --nome $nomePiloto --configs 12 --sementes 5 --parallel 4 --preparar
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --executar "outputs/ufes/alns/campanhas/$nomePiloto"
$pastaPiloto = .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py --localizar $nomePiloto
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --resumir $pastaPiloto
```

O plano congela fontes, entradas, iniciais, parâmetros, sementes e dependências. Falhas são
investigadas, nunca tratadas como observação completa. `--teste` é ensaio descartável na Toy.

## Piloto de racing

O mínimo medido no irace 4.4.3 com estes blocos é 960 avaliações; o piloto usa 1.200.

```powershell
# Técnico, descartável, 20 iterações (não escolhe parâmetros):
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Teste `
    -MaxExperiments 1200 -Iters 20 -Parallel 4 -Seed 6001
```

Para julgar qualidade: campanha nomeada com `-Rodadas 1 -MaxExperiments 1200 -Iters 740
-Seed 6001 -Preparar`; depois repetir sem `-Preparar`. Examinar eliminações, factibilidade,
orçamento e desempenho por instância antes da campanha. Mudanças posteriores exigem nome novo.

## Campanha

Preparar sem iniciar a busca:

```powershell
$nomeCampanha = "irace_740_4inst_$(Get-Date -Format yyyyMMdd_HHmmss)"
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Campanha $nomeCampanha `
    -Rodadas 3 -Seed 2001 -Iters 740 -TempoMaxS 2400 -Parallel 4 `
    -MaxExperiments 10000 -Preparar
if ($LASTEXITCODE -ne 0) { throw "Falha na preparação da campanha." }
```

Executar as três rodadas em sequência:

```powershell
foreach ($rodada in 1..3) {
    .\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Campanha $nomeCampanha `
        -Rodadas 3 -Rodada $rodada -Seed (2000 + $rodada) `
        -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 10000
    if ($LASTEXITCODE -ne 0) { throw "Falha na rodada $rodada. Preserve os logs." }
    $pastaCampanha = .\.venv\Scripts\python.exe scripts/manutencao/organizar_outputs.py `
        --localizar $nomeCampanha
    $pastaRodada = "$pastaCampanha/rodada_{0:D2}" -f $rodada
    $resultado = .\.venv\Scripts\python.exe scripts/analises/consultar_irace.py $pastaRodada | ConvertFrom-Json
    if ($null -eq $resultado.avisos_orcamento -or $resultado.avisos_orcamento -ne 0) {
        throw "Rodada $rodada com avisos ou resumo incompleto."
    }
}
```

Os valores da preparação devem se repetir nas rodadas; mudar código, ambiente ou protocolo
exige campanha nova. O executor exige código, tuning, pesos, entradas e lock commitados e
roda a revisão num cache temporário fora de outputs; nenhum commit é criado automaticamente.
Não rodar rodadas simultâneas sem dimensionar a concorrência. As três rodadas compartilham
as quatro iniciais e diferem na semente do configurador: não são três sementes ALNS de
avaliação final. Cada rodada guarda log, metadados, `irace.Rdata`, resumos de todas as
avaliações e a melhor grade elegível por instância; uma pasta de rodada não é sobrescrita.

Retomar uma rodada que falhou (a tentativa seguinte fica em `rodada_01/tentativa_02/`):

```powershell
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Campanha $nomeCampanha `
    -Rodadas 3 -Rodada 1 -Seed 2001 -Iters 740 -TempoMaxS 2400 -Parallel 4 -MaxExperiments 10000 `
    -Recuperar "$pastaCampanha/rodada_01/irace.Rdata"
```

`-Recuperar auto` não é aceito. Conferir processos após queda abrupta antes de tratar
`em_uso.lock`. Retomar não cria réplica independente. No Bash, as variáveis equivalentes
(`TT_IRACE_CAMPANHA`, `TT_IRACE_RODADA`, `TT_IRACE_SEED`, `TT_IRACE_RECUPERAR` etc.)
estão em `run_irace.sh`.

## Reavaliação das elites e escolha

### Seleção conjunta das rodadas UFES

`tuning/irace/bin/selecionar_elites.py` reúne todas as elites finais das rodadas concluídas
do cenário `alns_reativo_740_4inst` e a referência histórica. Deduplica valores idênticos,
preservando todas as origens e identificadores como `r01_c336`. A finalidade é `sintonia`,
com alcance `validacao_no_treino`, em `outputs/ufes/alns/irace/<nome>/`.

O executor é congelado no commit da preparação; o solver, parâmetros fixos, pesos e entradas
vêm do commit do racing. Atualizações do checkout não mudam esses dois commits. As iniciais
compartilhadas são carregadas pelos hashes esperados, sem reconstrução ou cópias por campanha.
`--conferir` valida fontes, Rdata, ambiente, sementes e iniciais com o avaliador histórico,
sem criar campanha nem executar ALNS. A preparação exige o executor commitado e o checkout
limpo no escopo experimental. Python e dependências devem corresponder ao manifesto do racing.

Na raiz do outro computador, depois de sincronizar o código:

```powershell
git pull --ff-only
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_RSCRIPT = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"
$campanha = "irace_ufes_4inst_10000_20260920_003026"
$nome = "selecao_irace_10000_bloco01"
$plano = "outputs/ufes/alns/irace/$nome"

.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --conferir $campanha
if ($LASTEXITCODE -ne 0) { throw "Corrigir a verificação antes de preparar." }
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --preparar $campanha `
    --nome $nome --sementes 15 --semente-base 20261001 --parallel 4
if ($LASTEXITCODE -ne 0) { throw "A preparação não foi concluída." }
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --executar $plano
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --resumir $plano
```

O nome da campanha é localizado tanto no layout atual quanto nos layouts históricos
conhecidos; também se aceita o caminho explícito. Campanhas ignoradas pelo Git não vêm com
`git pull`: manter a campanha original no computador de execução ou transferi-la inteira.
As iniciais de produção estão no Git. Não é preciso copiar o cache temporário das revisões.
Com a campanha de três rodadas acima, a prévia deve informar 16 configurações, quatro
instâncias, 15 sementes e **960 avaliações**. Sementes irace 3001–3003 são distintas das
sementes ALNS usadas nessa seleção. `--excluir-sementes PLANO` pode ser repetido para excluir
também sementes de pilotos anteriores. A reserva do segundo bloco passa pela mesma checagem.

Uma interrupção encerra os workers antes de liberar a campanha. Repetir `--executar` só
executa tarefas sem registro; não repete resultados válidos. Registros incompletos ou
infactíveis são preservados e impedem continuação automática até investigação. Após queda
abrupta, não remover `em_uso.lock` sem conferir os processos. Falhas deixam diagnóstico
em `falhas.log`; uma execução bem-sucedida não gera um log por avaliação.

`resumo.json` contém média, desvio, mediana, extremos, componentes e tempo por configuração
e instância, além das diferenças pareadas contra a referência. O ranking só aparece quando
toda a matriz está válida: ranks com empates por par instância-semente, agregados com peso
igual por instância. Não há média única de FOs brutas nem aplicação automática da vencedora.
A frequência de primeiro lugar em 1.000 reamostragens dos blocos de sementes mede estabilidade
descritiva no treino; não é p-valor, probabilidade de superioridade ou evidência de generalização.
Os testes confirmatórios pareados e a inspeção dos efeitos continuam necessários na análise.

Se a escolha continuar instável, o plano já reserva 20261016–20261030 para um segundo bloco
com as mesmas candidatas. A decisão de executá-lo é explícita:

```powershell
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --segundo-bloco $plano `
    --nome selecao_irace_10000_bloco02
if ($LASTEXITCODE -ne 0) { throw "Segundo bloco não preparado." }
$plano2 = "outputs/ufes/alns/irace/selecao_irace_10000_bloco02"
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --executar $plano2
.\.venv\Scripts\python.exe tuning/irace/bin/selecionar_elites.py --resumir $plano2
```

O primeiro bloco permanece imutável. O segundo tem mais 960 avaliações; seu resumo inclui
também o campo `acumulado`, com 30 sementes e 1.920 avaliações. Para transferir a seleção,
levar os dois diretórios se houver segundo bloco, preservando a coleção SQLite de cada um,
os planos e hashes. A cópia do segundo bloco depende do plano e resultados do primeiro.

### Reavaliação de uma rodada com checkout equivalente

`tuning/irace/bin/reavaliar_elites.py` reavalia as elites finais e a referência com
**15 sementes ALNS novas por instância de treino**, iguais para todas. Lê do Rdata as
instâncias usadas no racing, exclui sementes já reservadas e não usa instâncias de teste.
Custo: $(\text{elites}+1)\times\text{instâncias}\times 15$; com cinco elites, 360 execuções UFES
por rodada (630 no ITC, com sete instâncias).

```powershell
$rodada = "outputs/ufes/alns/irace/NOME_DA_CAMPANHA/rodada_01"
.\.venv\Scripts\python.exe tuning/irace/bin/reavaliar_elites.py --preparar `
    --rodada $rodada --nome reavaliacao_elites_15 --sementes 15 --parallel 4
```

Depois, `--executar CAMINHO_DO_PLANO` e `--resumir CAMINHO_DO_PLANO`. Com piloto anterior,
`--piloto CAMINHO` exclui suas sementes; colisão exige outra `--semente-base`. No resumo,
`diferenca_media` é FO da elite menos FO da referência, pareada por instância e semente
(negativo favorece a elite); `n_pares` deve ser 15 e `completo` verdadeiro. Não somar FOs de
instâncias diferentes numa média única.

Escolher a configuração só com treino e validação, por critério declarado antes de ver o
teste. `tuning/irace/bin/extrair_melhor.R` e `tuning/irace/aplicar_config.py` materializam a
escolha (CSV, TOML aplicado e `.origem.json`); o conversor recusa sobrescrita.

## Avaliação final

Comparar a configuração escolhida com referências identificadas: o `default.txt` do irace
usa $\rho=0{,}0476$; o padrão da CLI usa taxa 0,97 e piso 0,05. Não são a mesma configuração.
Construção fixa em semente 42, sementes ALNS novas e pareadas, 20 a 30 repetições como ponto
de partida (ajustar à variância e ao efeito relevante), mesmo orçamento, hardware e instâncias.

Relatório por instância: média, desvio, melhor e pior, mediana, FO por componente,
factibilidade, orçamento efetivo e tempo. Significância com teste pareado não paramétrico
(Wilcoxon signed-rank para dois métodos; Friedman com pós-teste para vários). Gap contra
limite inferior ou melhor valor conhecido quando existir: no ITC há valores publicados; na
UFES depende do bound do CPLEX com licença completa ou de limitante próprio. Separar custo
de sintonia, de construção e de execução; não misturar tempos de máquinas diferentes.

## Duração estimada

Estimativa por proporcionalidade à vazão medida, não medição da campanha:
$t = \text{avaliações previstas}/\text{avaliações por hora}$, com o paralelismo do lote medido.

| Etapa | UFES (4 processos, host VIXNBK235659) | ITC (1 processo, brisingr) |
|---|---:|---:|
| Medição de base | Piloto: 1.200 avaliações em 4h32 | Racing: 84 avaliações em 26min07s |
| Uma rodada de 10.000 | $4{,}534\times 10.000/1.200\approx 37{,}8$ h | $1.566{,}67\ \text{s}\times 10.000/84\approx 51{,}8$ h |
| Três rodadas | ≈ 113 h | ≈ 155 h |
| Reserva de 3.000, se usada | ≈ 11 h | ≈ 16 h |

Configurações sintonizadas podem ser mais caras que as do piloto. Não rodar UFES e ITC
simultaneamente contando duas vezes os mesmos núcleos.

## Estudos opcionais

Fatorial destrutivo × reparo: `(16*11+1)*2*5 = 1770` execuções com duas instâncias e cinco
sementes. Efeito de destrutivo é a média da linha menos a média geral, dentro de cada bloco
instância/semente; não estima a contribuição marginal no portfólio reativo. Se for usado
para escolher o portfólio, fazê-lo no treino antes da sintonia.

```powershell
$saida = "outputs/ufes/alns/campanhas/fatorial_treino_novo"
.\.venv\Scripts\python.exe scripts/experimentos/sensibilidade_operadores.py --modo triagem --iters 740 `
    --seeds 42 43 44 45 46 --processos 4 --saida $saida --somente-planejar
.\.venv\Scripts\python.exe scripts/experimentos/sensibilidade_operadores.py `
    --executar-manifesto "$saida/manifesto.json"
```

`scripts/experimentos/estudo_reprodutivel.py` oferece `--modo perfil` e `--modo orcamentos`
(`--iters 200 740 1500`, `--workers`). Esses scripts exigem saída nova e iniciais salvas.

## Decisões em aberto

**1. Conjunto de teste UFES.** Hoje não existe: as quatro instâncias congeladas são treino.

- (a) Congelar uma ou duas instâncias novas (VIX_20261, VIX_20262) após confirmar os perfis
  pendentes. Dá teste UFES real; custa depender de confirmação institucional.
- (b) Reparticionar as quatro instâncias permite análise interna, mas não cria teste
  independente: todas já participaram da sintonia. Não usar essa opção como avaliação final.
- (c) Usar só o ITC como evidência externa. Não testa a configuração UFES: é outro problema,
  com sintonia própria.
- **Recomendação: (a), declarada antes da campanha**, com o ITC como evidência complementar
  do método.

**2. Horizonte 740 ou 1480.** Piloto `piloto_horizonte_treino_c110` (config 110 de
`irace_final_vix_01`, 10 sementes, Wilcoxon exato bilateral; `outputs/acervo/ufes/`): em ALG_20232, 1480 venceu 740 por 7 a 0 com 3 empates,
p = 0,0156, FO média 1324,5 → 1311,5 (0,98%), tempo por semente nas duas instâncias
198 s → 381 s; em VIX_20232 não houve diferença (p = 1,0). ALG_20232 não saturou até 2960;
VIX satura bem antes de 740. O autor voltou a 740 por custo.

- Manter 740: campanha de ≈ 113 h; declarar como limitação que um horizonte único favorece
  as instâncias pequenas.
- Adotar 1480 (cenário pronto): ≈ 2× o tempo, estimativa por proporcionalidade.
- **Recomendação: manter 740 nesta campanha** e declarar a limitação.

**3. Piso de `razao_declinio`.** Nas 50 elites de `irace_final_vix_01`, 45 têm $\rho<0{,}01$,
8 estão no piso ($\rho\le 0{,}0002$, piso 0,0001) e a mediana é 0,000708 contra o default
0,0476. Sugere domínio truncado e, talvez, SA contribuindo pouco ($\rho\to 0$ aproxima descida
pura). Na mesma campanha, `penalidade_nao_alocada` variou quase duas ordens de grandeza com
desvio maior que a média: pouco identificável, porque as iniciais não têm aulas ausentes.

- Alargar o piso para $10^{-6}$ antes da campanha nova: remove um limite que 16% das elites
  tocaram; a campanha nova já não é comparável à antiga (treino mudou de duas para quatro
  instâncias). A alternativa comentada está em `alns_reativo_1480/parameters.txt`.
- Manter: preserva a tabela atual; a campanha herda o limite suspeito.
- **Recomendação: alargar o piso e estreitar ou fixar `penalidade_nao_alocada`** antes de
  iniciar, e testar a contribuição do SA num estudo próprio. Exige atualizar
  `parameters.txt`, `default.txt` e a tabela do espaço de busca juntos.

**4. Ablação da seleção reativa.** A contribuição central não está demonstrada sem um braço
de comparação (seleção uniforme); Kiefer et al. (2017, Tabela 11) mediram essa ablação no
CB-CTT. A produção aceita só `selecao_reativa`:
`uniforme` é rejeitada na entrada (`solver/alns/ufes/config.py`), então a ablação exige
implementar a variante. **Recomendação:** fazer antes da campanha, com mesmo orçamento,
mesmas iniciais e sementes pareadas, porque o resultado pode mudar título e contribuições.

**5. Critério de escolha entre rodadas.** Não está registrado. **Recomendação:** menor posto
médio por instância nas 15 sementes pareadas da reavaliação, com empate decidido pela menor
mediana da diferença pareada; registrar no `protocolo.toml` antes de rodar.

## Campanhas comparáveis de ALNS e BRKGA

A entrada `python -m timetable.experiments.comparacao.cli` atende UFES/ITC e
ALNS/BRKGA. Ela cria planos, executa matrizes, retoma tentativas, coordena rodadas irace,
coleta elites e gera resumos e curvas. A seleção UFES histórica de 960 avaliações continua
usando `selecionar_elites.py`: seus resultados e o horizonte de 740 iterações não são
convertidos em uma campanha temporal.

### Protocolo antes da execução

1. **Auditar dados e definir partições.** `auditar` lê as entradas sem modificá-las.
   O plano ITC usa comp01–07 para treino, comp08–14 para validação e comp15–21
   para avaliação, conforme decisão do autor. A equivalência UD2 entre comp03 e comp15
   é conferida pelo parser, ignorando nomes de salas, e registrada em
   `equivalencias_declaradas`. O relatório principal conserva comp15 e informa a exposição
   ao treino; apresenta também uma análise sem ela. Outros pares equivalentes são recusados.
   Na UFES, as quatro instâncias já usadas são treino; as seis novas são preliminares.
   Retirar uma instância já observada do treino não a transforma em teste independente.
2. **Preparar iniciais explícitas.** ALNS carrega a inicial salva e validada. BRKGA-UFES
   recebe a referência das fixações, que não vira indivíduo; BRKGA-ITC dispensa inicial.
   Informar a semente de construção separadamente das sementes do algoritmo e do irace.
3. **Medir piloto no treino.** Escolher o tempo por execução, o horizonte do resfriamento,
   os domínios e o paralelismo antes da sintonia. Um orçamento que não paga a preparação
   e a construção é recusado. Medir sem concorrer com outra campanha na mesma máquina.
   Os modelos JSON deixam o orçamento em aberto, em vez de pressupor uma medição.
4. **Sintonizar separadamente cada combinação.** `max_experiments` limita chamadas do
   target por rodada; `seeds_irace` determina as rodadas independentes. Não é obrigatório
   realizar dez rodadas: distinguir repetições da sintonia de sementes do solver.
   O irace escolhe automaticamente a organização das corridas; capping e seleção posterior
   interna estão desativados. As avaliações têm limite de tempo individual.
5. **Selecionar fora do treino.** Todas as elites finais das rodadas são deduplicadas pelos
   parâmetros efetivos e reunidas à referência. O comando `selecao` produz um novo plano
   com instâncias de validação e sementes inéditas. Sem partição de validação, o comando
   recusa a seleção externa; reavaliar no treino permanece estudo interno.
6. **Congelar e avaliar.** `final` exige seleção completa e vencedor factível sem empate
   no primeiro posto. Produz um plano com uma configuração por método, novas sementes
   e instâncias reservadas. Aprovar os dados explicitamente; executar sequencialmente,
   com mesma máquina, revisão, orçamento, instâncias e sementes nos dois métodos.
   Não usar resultados finais para ajustar parâmetros.
7. **Comparar.** `comparar` exige matrizes completas. Publica factibilidade, média,
   mediana, desvio, extremos, IC bootstrap descritivo e curvas da melhor factível por
   tempo. Iterações ALNS e gerações BRKGA permanecem grandezas distintas.

### Orçamento temporal

O novo modo mantém o resfriamento geométrico. O
`horizonte_resfriamento_iteracoes` determina a taxa derivada de `razao_declinio`;
atingir esse horizonte não encerra o modo temporal, que continua com o piso térmico.
Isso é diferente do protocolo histórico que encerra em 740 iterações.

O orçamento é `tempo_total_s`: preparação da execução + construção creditada + busca.
No ALNS, credita-se o tempo registrado da inicial; na UFES, a soma dos construtivos
executados para escolher a inicial, não só o vencedor. No BRKGA, a busca inclui a população
inicial. A referência das fixações é entrada do problema, não uma construção de população.
A avaliação final exige declarar que o tempo da construção foi medido na mesma máquina.
Iniciais antigas sem essa procedência precisam ser preparadas novamente para comparação
temporal final; não editar seus metadados para aceitação.

A construção é creditada, não executada novamente a cada semente: os resultados do ALNS
são condicionados à inicial escolhida. O tempo de encerramento/validação e eventual
operação já iniciada pode exceder o limite; o tempo realizado é registrado. Não atribuir
qualidade obtida depois do limite à curva naquele limite. Persistência e inicialização
do interpretador não integram o orçamento algorítmico.

O target devolve a FO da melhor factível; sem incumbente factível, devolve custo de seleção
`1e12`, separado da FO publicada. Falha técnica ou interrupção aborta a avaliação e não
recebe esse custo. O ranking interno ordena factibilidade antes de FO. Médias de FO com
falhas são explicitamente condicionadas às execuções factíveis; a inferência entre métodos
é recusada se a matriz tiver execuções inviáveis.

### Comandos

Executar na revisão que contém esta infraestrutura, com o ambiente Python/R do projeto:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:TT_RSCRIPT = "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"

.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli auditar --problema itc2007_cbctt
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli auditar --problema ufes
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli modelo --problema itc2007_cbctt --metodo brkga --saida plano.json
# Preencher orçamento, entradas, partições, etapa e sementes em plano.json.
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli conferir plano.json
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli preparar plano.json
```

`preparar` imprime a pasta congelada. Usar essa pasta nos comandos seguintes:

```powershell
# Exemplo de pasta; usar o nome efetivamente preparado.
$pasta = "outputs/itc/brkga/campanhas/piloto_itc2007_cbctt_brkga"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli executar $pasta
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli status $pasta
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli resumir $pasta

# Separadamente, preparar um plano com etapa="sintonia".
# Substituir pelo caminho impresso ao prepará-lo:
$pastaSintonia = "outputs/itc/brkga/irace/NOME_DA_SINTONIA"
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli irace $pastaSintonia
# Após completar todas as rodadas, gerar o plano da seleção:
.\.venv\Scripts\python.exe -m timetable.experiments.comparacao.cli selecao $pastaSintonia --nome selecao_nova --sementes 4001 4002 4003 --saida selecao.json
```

Três sementes no comando são exemplo de sintaxe, não quantidade recomendada para conclusão.
O número final depende da dispersão e do custo medidos no piloto. Para acrescentar sementes
ou orçamento, criar outro plano; o manifesto congelado não é editável.

Campanhas preservadas exigem código e entradas commitados. O desenvolvimento e os testes
devem ser revisados antes de registrar a revisão científica; não criar commit apenas para
contornar a proteção de campanha. Retomadas importam a revisão original e conferem entradas
e ambiente. Cada tentativa ocupa diretório próprio; conclusão verificada é reutilizada e
tentativa falha permanece como diagnóstico.

### Inferência e referências

A comparação agrega as sementes por instância antes dos testes entre métodos. Para dois
métodos, usa Wilcoxon pareado por troca de sinais dos postos, exato até 20 diferenças
não nulas; para amostras maiores, Monte Carlo com semente declarada. Para vários métodos,
usa a estatística de postos de Friedman com distribuição por permutação e comparações
pareadas com Holm. A validade do Wilcoxon pressupõe simetria das diferenças sob a hipótese
nula. Poucas instâncias limitam a potência; muitas sementes não resolvem essa limitação.

`config/itc2007/cb_ctt/referencias_publicadas.json` contém LB/UB históricos da Tabela 13 de
[Ceschia, Di Gaspero e Schaerf](https://doi.org/10.1016/j.ejor.2022.07.011).
Não certifica recordes atuais nem equivalência de hardware/tempo. Preserva a discrepância
publicada entre comp03/comp15, em vez de corrigir silenciosamente a fonte.
O comando `referencias RESUMO_JSON REGISTRO_JSON --saida GAP_JSON` calcula diferenças e
gaps; referência zero gera diferença absoluta, sem divisão por zero.
Fontes mais recentes devem ser acrescentadas com variante, data, tipo do valor e contexto
experimental verificados. Um melhor valor conhecido não é prova de ótimo.

`comparar PASTA_ALNS PASTA_BRKGA --saida DIRETORIO` produz JSON, CSV e gráficos SVG/PNG por
instância. A comparação entre métodos mede tempo na mesma máquina; comparação com a
literatura precisa também considerar o protocolo/calibrador de tempo da publicação.


### Piloto de orçamento na máquina de execução

`scripts/experimentos/pilotos_comparacao.ps1` mede os dois métodos apenas no treino.
Usa o Python 3.11.9 da `.venv`; em um worktree, localiza a `.venv` no checkout principal.
R e irace não são necessários nesta etapa. A conferência é somente leitura.
Executar quando a máquina estiver livre da campanha anterior.

O padrão é uma semente (101), 60 segundos de orçamento total e execução sequencial.
São 14 buscas no ITC (sete instâncias × dois métodos) e oito na UFES (quatro × dois),
cerca de 14 e oito minutos nominais, mais construção das iniciais, encerramento e escrita.
O tempo total do ALNS desconta a construção medida e a preparação; o BRKGA inclui a
população inicial. Se a construção esgotar o orçamento, o script para com diagnóstico.

```powershell
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Conferir

# Primeiro ITC; conferir o resumo antes da etapa seguinte.
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Executar -Problema itc
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Resumir -Problema itc

# As quatro UFES de treino; as seis preliminares não são acessadas.
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Executar -Problema ufes
.\scripts\experimentos\pilotos_comparacao.ps1 -Etapa Resumir -Problema ufes
```

`-TempoTotalS` altera o limite; `-Sementes @(101,211,307)` permite repetir depois da
primeira inspeção. `-Instancias comp01`, junto com `-Problema itc`, restringe o piloto
a uma instância de treino; validação e avaliação final são recusadas.

O script prepara iniciais novas no próprio slot de diagnóstico, com construção em
semente 42. Não altera as iniciais de produção. Os resultados ficam em
`.tmp/testes/<itc|ufes>/alns/desempenho/atual/`, com ambos os métodos na mesma pasta:
`resumo.json`, `medicoes.csv`, `eventos_melhoria.csv`, iniciais e registros canônicos.
O gerenciador mantém a última conclusão e a última falha; uma nova conclusão substitui
o slot anterior. Os caminhos impressos durante a execução usam `em_execucao` e passam
a `atual` ao concluir.

Esse fluxo é diagnóstico descartável e admite código ainda em revisão. Não produz
campanha científica preservada nem seleciona parâmetros. Registra os hashes das fontes,
entradas e ambiente; uma mudança durante o piloto invalida a conclusão. Campanhas
preservadas continuam exigindo revisão commitada. Não editar código enquanto o piloto roda.

A leitura inicial verifica factibilidade, custo de preparação/construção, passos completos,
avaliações BRKGA e última melhoria. A FO nos marcos de 25%, 50% e 100% do tempo vem da
mesma execução; não são três repetições. Uma semente não mede estabilidade. Depois dessa
inspeção, definir um segundo piloto com novas sementes e orçamento adequado antes de
escolher limites do irace ou fazer afirmações comparativas.


Para executar uma cópia de diagnóstico em outro computador, transferir o código e as
entradas do piloto para uma pasta separada e informar `-Python` com o caminho da
`.venv/Scripts/python.exe` do projeto nessa máquina. O script define o caminho de
importação para a pasta do piloto. Não copiar a `.venv`, não sobrepor a pasta da
campanha em andamento e não misturar os tempos medidos em computadores diferentes.
