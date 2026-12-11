# Métodos de comparação: BRKGA e MILP

BRKGA é o método de comparação com ALNS; MILP fornece limites e certificados.
Disponibilidade da implementação não comprova competitividade. A CLI seleciona
problema e método de forma independente: o padrão continua UFES com ALNS.
Preparar ambiente e terminal pelo [guia principal de execução](EXECUCAO_WINDOWS.md).
Pastas, consulta e exportação seguem o [guia de armazenamento](../outputs/README.md).

O protocolo UFES corrente tem seis instâncias de treino, incluindo ALG_20251 e VIX_20251,
e seis de teste, com três de cada campus em cada grupo. ALG_20252 integra o teste
corrente, mas participou da sintonia ALNS preservada. Os estudos históricos de chaves
e a sintonia de seis horas
usaram as quatro instâncias de treino originais. Na sequência de cinco dias da VIX,
o perfil de duas chaves concluiu 48 execuções de calibração no treino ampliado.
A primeira rodada de sintonia de duas chaves foi interrompida. A última sintonia na VIX
usou uma chave por aula nas seis instâncias de treino e 600 s por avaliação. As duas
rodadas e a seleção produziram `r02_elite002`, avaliada depois em cinco sementes por
instância a 180 s. O [protocolo experimental](EXPERIMENTOS.md#sintonia-do-brkga-de-uma-chave-na-vix)
identifica os registros das duas etapas. O perfil alternativo de 180 s para sintonia
prevê duas rodadas de até 900 avaliações e seleção com cinco sementes novas por instância.
[Comandos para sincronizar e iniciar na VIX](EXECUCAO_WINDOWS.md#nova-sintonia-brkga-com-uma-chave-na-vix).

| Método | Problemas | Seleção | Configuração |
|---|---|---|---|
| BRKGA clássico | UFES e ITC | `--metodo brkga` | `config/ufes/brkga.toml`, `config/itc2007/cb_ctt/brkga.toml` |
| MILP via DOcplex: CPLEX, HiGHS ou GLPK | Só UFES | `--problema ufes --metodo milp --solver cplex\|highs\|glpk` | `config/ufes/milp.toml` |

## BRKGA

### Consulta dos ensaios exploratórios da configuração 3

Os registros dos ensaios cfg3 de Brisingr, da preparação correspondente da VIX e
da sintonia BRKGA de seis horas importada não estão disponíveis neste checkout:
as pastas expandidas e seus ZIPs foram removidos por decisão do autor.
As descrições históricas não substituem os registros para revalidação ou retomada.
A comparação com a configuração 7 permanece pendente e exige novas execuções,
com entradas, sementes, revisão, máquina e orçamento em plano próprio.
Os tempos de Brisingr e VIX permanecem separados.

O [notebook didático da Toy UFES](../notebooks/brkga_toy/brkga_toy_passo_a_passo.ipynb)
permite executar codificação, decodificação e evolução por etapas, com prints e conferência
contra o motor real. As instruções de kernel e a alternativa sem Jupyter estão no
[contexto do notebook](../notebooks/brkga_toy/CONTEXTO.md);
o exemplo prepara uma referência temporária de fixações, sem alterar iniciais preservadas.

Motor clássico de uma população, sem busca local ou operadores ALNS.
Decodificadores determinísticos próprios respeitam os modelos UFES/ITC;
avaliadores, domínios e persistência são canônicos.

**Cromossomo.** Na UFES e no ITC, o padrão é $n$ chaves reais em $[0,1)$ para $n$ aulas, em ordem
estável por identificador: a mesma chave participa do desempate da prioridade e escolhe
a posição na lista restrita de candidatos (RCL, tamanho inicial 3). `--genes-por-aula 2`
seleciona explicitamente $2n$ chaves, com o primeiro bloco para desempatar a prioridade e
o segundo para escolher a posição na RCL. No ITC, a próxima aula é a que tem menos pares
período/sala admissíveis. A chave e o identificador resolvem empates. A variação da FO UD2
ordena as inserções nas duas representações. Na UFES, o decodificador prioriza fixas e
menor domínio, com RCL pelo avaliador incremental.
Não há ejeções, reinícios ou reparos ocultos: aula que não cabe fica faltante.

**Classificação e motor.** Ordem lexicográfica (não factível, outras violações hard,
faltantes, FO); a FO não recebe penalidade artificial por faltantes. Toda avaliação concluída
passa pelo verificador completo e a melhor factível é revalidada antes de publicar; sem
factível, o registro tem `depois: null` e estado `sem_solucao_admissivel`. Com população $p$:
$\max(1,\lfloor p\cdot\text{elite}\rfloor)$ elites, $\lfloor p\cdot\text{mutantes}\rfloor$
mutantes uniformes, demais filhos de um pai elite e um não elite, com alelo elite herdado com
probabilidade $\rho>0{,}5$. Cada geração avalia $p-\text{elites}$ indivíduos. Valores
iniciais (não sintonizados): população 30, 30 gerações, elite 0,2, mutantes 0,1, $\rho=0{,}7$.

**Execução.**

Para o exemplo UFES, preparar primeiro a inicial pelo
[exemplo de construção Toy](EXECUCAO_WINDOWS.md#executar-a-cli).

```powershell
# Compilar a API antes da busca ITC. A compilação é uma etapa de preparação.
.\.venv\Scripts\python.exe -m timetable.solver.brkga.compilar_api
# A execução ITC parte de uma grade vazia.
.\.venv\Scripts\python.exe -m timetable.cli --problema itc --metodo brkga `
    data/instances/itc2007/cb_ctt/comp01.ctt --seed 7 --populacao 12 --geracoes 5 --excel
# UFES com aulas fixas exige referência compatível:
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo brkga `
    data/instances/ufes/toy_UFES.ctt --seed 7 --populacao 12 --geracoes 5 `
    --referencia-fixas outputs/ufes/solucoes_construtivas/testes/atual/iniciais/toy_UFES/melhor.json `
    --seed-referencia 42 --excel
```

Para comparar as representações com a API C++ e o decodificador Python no ITC, use
`.\scripts\experimentos\comparar_chaves_itc.bat comp01`. O lançador compara uma e duas
chaves na mesma instância e grava a FO e o tempo até a melhor solução de cada versão.
O padrão é 180 s por versão, semente 7. Na CLI direta, `--genes-por-aula 2` usa o
motor híbrido `api_cpp`. O motor de evolução `python` também está disponível para uma chave.
[Protocolo e saída da comparação ITC](ITC2007.md#comparação-de-uma-e-duas-chaves-no-brkga-itc).

A referência UFES é validada e mantida: período e professor das fixas vêm dela, sala explícita é
obrigatória, sala não explícita pode mudar no domínio. Ela não vira indivíduo da população.
`--excel` (UFES e ITC) grava `BRKGA_<instancia>.xlsx` com a melhor factível;
`--dir-excel PASTA` escolhe outra pasta, sem sobrescrever arquivos existentes.
Ambos usam as quatro abas Salas, Curriculos, Professores e Análise FO, com avaliação
própria de cada modelo. No ITC, dias e períodos são índices iniciados em zero.
`--criterio-parada tempo --tempo-max-s 60` roda até o limite de tempo;
com critério `geracoes`, o tempo é teto de segurança e atingi-lo registra orçamento
incompleto e retorna falha. Ctrl+C conserva a melhor factível validada.
Os perfis base UFES e ITC usam 30 gerações e teto de 180 s; para uma execução
temporal de 180 s, declarar `--criterio-parada tempo --tempo-max-s 180`.

**Registros.** Testes em `outputs/<ufes|itc>/brkga/testes/atual/`. `--preservar NOME`
exige revisão commitada; campanhas preservadas usam `finalidade=piloto` por padrão
(`--finalidade avaliacao_final` é explícito). A coleção guarda configurações, resultados,
componentes e grade mínima por execução factível; `--perfil-saida diagnostico` acrescenta
trajetória por geração e melhor cromossomo. Gerações e avaliações têm campos próprios, não
são iterações ALNS. `scripts/experimentos/brkga_piloto.py` é piloto de integração (Toy e
comp01/02, sementes 7/11/19), sem equivalência de tempo nem conclusão de superioridade.

### Motor híbrido com brkgaAPI C++

`--motor-brkga api_cpp` seleciona a API de Toso e Resende com decodificação em
Python, uma população e uma thread. Esse é o motor padrão do ITC. Na UFES,
o motor padrão da CLI é `python` e `--genes-por-aula 2` funciona com ambos os motores.
Novos planos temporais UFES declaram `genes_por_aula=1`; planos antigos sem esse campo
são interpretados como dois genes. Os perfis de irace já congelados mantêm duas chaves.
O motor híbrido é uma integração experimental; desempenho e sintonia por tempo
exigem campanha própria. A mesma semente não reproduz a trajetória do motor Python:
o RNG é MTRand e a API produz filhos antes de mutantes.

A referência é [Toso e Resende, 2015](https://doi.org/10.1080/10556788.2014.890197).
A [origem fixada](../timetable/solver/brkga/native/origem.json) registra o commit
`c0c6460a37db396eaf9094869a002ece97c61583` da
[biblioteca original](https://github.com/rfrancotoso/brkgaAPI), seus hashes e licenças.
Os bytes recebidos ficam em `native/upstream/`. A compilação gera cópias adaptadas e
`adaptacoes.patch` em `.tmp/brkga_api/`: substitui somente o tipo da fitness por uma
tupla lexicográfica (incluindo cromossomo no desempate), garante pelo menos um elite,
remove sintaxe C++ obsoleta e libera memória quando a inicialização é interrompida.
Os operadores evolutivos e o algoritmo do RNG são os da API. Descrever cientificamente
como **brkgaAPI adaptada**, especificando essas alterações.

**Decisão pendente do autor.** Avaliar se a dissertação deve manter a adaptação com
fitness lexicográfica ou usar a biblioteca original com fitness escalar. A discussão
deve esclarecer o efeito sobre o BRKGA e sobre a justificativa metodológica aos
professores da UFES. A avaliação das alternativas foi adiada a pedido do autor;
não há mudança de implementação ou recomendação definida por esta pendência.

A ponte C usa `ctypes`, da biblioteca padrão; não exige pybind11. OpenMP permanece
desabilitado. Decodificação, validação completa, fixações e seis componentes continuam
nos módulos canônicos Python. Avaliação interrompida não recebe fitness. A melhor
factível já validada é mantida mesmo se a interrupção ocorrer no meio de uma geração.
Erros técnicos do Python são propagados e não viram resultados sem solução.

Preparar Python 3.11.9 e o lock na `.venv` do checkout separado, com g++ no PATH.
Compilar antes da busca, nunca durante a campanha:

```powershell
.\.venv\Scripts\python.exe -m timetable.solver.brkga.compilar_api
$env:PYTHONHASHSEED = '0'; $env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo brkga `
    tests/fixtures/regressao_toy_740/toy_UFES.ctt --motor-brkga api_cpp `
    --referencia-fixas outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json `
    --seed-referencia 42 --seed 7 --populacao 6 --geracoes 2 --perfil-saida diagnostico
```

Esse comando usa a Toy congelada com sua referência compatível. Entradas reais atuais
exigem suas referências próprias. A extensão registra fontes, compilador, flags, hash
do binário e revisão upstream em `configuracao.motor_brkga`. Binário desatualizado ou
adulterado é recusado. Compilar em outra máquina exige novo manifesto; a DLL não é
versionada. O suporte validado é Windows x64 com MinGW; outros ambientes exigem validação.
O piloto de motores e o perfil de sintonia abaixo admitem a API. Planos temporais registram
`motor_brkga`, `genes_por_aula` e `compilacao_api`; ausência do motor mantém Python para
compatibilidade. Não retomar campanhas Python com a API. Seleção e avaliação conservam
a identidade do motor e recusam outra compilação, inclusive com os mesmos parâmetros.

### Sintonia vigente: uma chave na VIX

O fluxo recomendado para a próxima campanha é
[`irace_brkga_uma_chave_vix.json`](../config/ufes/irace_brkga_uma_chave_vix.json):
seis instâncias de treino, três de cada campus, com ALG_20251 e VIX_20251. ALG_20252
fica no teste corrente e não participa dessa sintonia. O fluxo prepara explicitamente
referências compatíveis das fixações, calibra na VIX, executa duas rodadas de até 900
avaliações a 180 s totais e seleciona elites e referência em cinco sementes novas por
instância. As pastas `_treino_3x3` preservam a separação dos acervos anteriores.
O [guia Windows](EXECUCAO_WINDOWS.md#nova-sintonia-brkga-com-uma-chave-na-vix) reúne os
comandos de `iniciar_irace_brkga_uma_chave.bat`, que usa diretamente o Python e evita
o bloqueio conhecido do executável filho PowerShell na VIX. Não iniciar também os
perfis históricos abaixo como se fossem etapas adicionais dessa sequência.

Uma chave determina tanto a prioridade da aula quanto a escolha na lista de candidatos;
duas chaves separam essas decisões. A implementação mantém o mesmo motor C++ e o mesmo
decodificador canônico, com representação explícita nos planos. O padrão e referência
são uma chave; dois genes permanecem disponíveis para comparação futura.

Recomendação para os parâmetros: sintonizar conjuntamente população, fração de elite,
fração de mutantes, probabilidade de herança e tamanho da lista de candidatos no
[espaço de uma chave](../tuning/irace/comparacao/brkga_api_ufes_uma_chave_parameters.txt).
As faixas são população 20–100, elite 0,10–0,35, mutantes 0,05–0,30, herança 0,55–0,90
e lista inteira 2–8; a calibração própria limita a população antes do racing. Lista
de tamanho 1 desativaria a escolha do candidato pela chave. Esses limites não são
parâmetros selecionados, e `cfg3`, obtida com dois genes, não substitui essa sintonia.

### Sintonia da API: 6 horas, 24 horas e uma semana

Estes perfis conservam a amostra histórica de **quatro instâncias**, enquanto o fluxo
vigente acima usa seis. O terminal tem padrão `-GenesPorAula 1`; a opção explícita
`-GenesPorAula 2` preserva a representação, nomes e sementes legados. Os exemplos desta
seção indicam dois genes para consultar os perfis históricos sem mudar sua identidade.
Para uma nova sintonia de uma chave nessa amostra histórica, o
[overlay próprio](../config/ufes/irace_brkga_api_1gene.json) acrescenta `_1gene` ao nome,
antes de `_brisingr` quando aplicável, e 100.000 às sementes de calibração, irace e
seleção. Usa o espaço `brkga_api_ufes_uma_chave`, sem importar calibração de dois genes.
Essa alternativa não substitui automaticamente a campanha vigente de seis instâncias.

O perfil [irace_brkga_api.json](../config/ufes/irace_brkga_api.json) permite VIXNBK235659 ou Brisingr,
Python 3.11.9, R 4.6.1, irace 4.4.3, uma thread e avaliações sequenciais de **180 s totais**.
O terminal usa `-Maquina Auto` por padrão; `-Maquina Brisingr` e `-Maquina VIX` escolhem
explicitamente o destino. A execução recusa uma máquina diferente da selecionada ou um
nome desconhecido na detecção automática. A Brisingr acrescenta `_brisingr` aos nomes das
campanhas e 10.000 às sementes de calibração, irace e seleção do perfil base; assim, os
acervos podem ser reunidos sem colisão de nomes ou sementes. Os domínios e orçamentos são
os mesmos, mas cada máquina mede sua própria calibração. Não reunir as execuções das duas
máquinas como repetições do mesmo experimento nem transportar a calibração entre elas.
Somente ALG_20232, ALG_20241, VIX_20232 e VIX_20241 participam da calibração, racing e seleção.
Com `-GenesPorAula 2`, a API mantém dois genes por aula, uma população e nenhuma busca local. As referências de
fixações são as quatro iniciais selecionadas para o ALNS em `config/ufes/alns_irace_11.json`,
com suas sementes individuais e hashes; já estão no Git e não viram população BRKGA.
O custo de preparar essa referência não é uma construção de indivíduos BRKGA. A remedição
do ALNS conserva essas grades, mantendo as mesmas fixações para ambos os algoritmos.

| Perfil | Rodadas independentes | Orçamento por rodada | Total solicitado | Tempo nominal do racing |
|---|---|---|---|---|
| `6h` (exploração) | 1 | 80 avaliações | 80 | 4 h |
| `24h` | 1 | 400 avaliações | 400 | 20 h |
| `semana` | 3 | 1.000 avaliações | 3.000 | 150 h |

Os nomes indicam reservas aproximadas, não limites rígidos de relógio. Uma avaliação é uma
configuração × instância × semente; não é uma configuração distinta. Acrescentar calibração,
checagem R, inicialização de processos e persistência. O irace pode terminar sem consumir
todo o orçamento ou excedê-lo ao completar blocos. `orcamento_irace.json` registra chamadas
solicitadas e realizadas em cada rodada; o recibo de conclusão protege seu hash.
A seleção posterior é separada. Não executar perfis simultaneamente na mesma máquina;
não concorrer com a campanha ALNS na mesma máquina. A trava compartilhada impede concorrência entre estes
perfis; `-MaquinaOciosa` declara que as demais cargas intensivas já foram encerradas.

**Exploração de aproximadamente 6 horas na Brisingr ou VIX.** O perfil `6h` reserva 32 avaliações
para calibração (1h36), três para verificar o target (9 min) e solicita 80 ao irace (4 h):
**5h45 nominais**, com 15 minutos de margem em relação às 6 horas. A duração não tem corte
rígido e pode ultrapassar essa margem por conclusão de blocos, processos e persistência.
Mantém os cinco parâmetros conjuntos, seus domínios lineares, 180 s por avaliação e as
quatro instâncias de treino. Usa `nbIterations=2` e `minNbSurvival=2` no irace, mantendo
`mu=4`, blocos de quatro, Friedman e elitismo. Esses controles pertencem ao sintonizador,
não às gerações do BRKGA. O mínimo de orçamento calculado pelo irace nesse cenário é
72 avaliações; os controles automáticos dos perfis maiores exigem pelo menos 400.
O escopo reduzido produz candidatas exploratórias, sem selecionar uma configuração definitiva.
`Completo` não executa a reavaliação das elites; `Selecionar` é uma etapa adicional fora das 6 h.

A calibração de `6h` tem sementes próprias e fica em
`outputs/ufes/brkga/campanhas/calibracao_irace_brkga_api_180s_6h_brisingr/`;
o racing fica em `outputs/ufes/brkga/irace/irace_brkga_api_180s_6h_brisingr/`.
Na VIX, os caminhos são `outputs/ufes/brkga/campanhas/calibracao_irace_brkga_api_180s_6h/`
e `outputs/ufes/brkga/irace/irace_brkga_api_180s_6h/`, com sementes próprias.
Os perfis de 24 h e semana mantêm seus controles, sementes e diretórios próprios.
Não reutilizar a calibração exploratória para mudar uma campanha já preparada.

```powershell
.\scripts\experimentos\irace_brkga_api.ps1 -Maquina Brisingr -Perfil 6h -Etapa Conferir -GenesPorAula 2
.\scripts\experimentos\irace_brkga_api.ps1 -Maquina Brisingr -Perfil 6h -Etapa Completo -MaquinaOciosa -GenesPorAula 2
# Em outro terminal, após a preparação do racing:
.\scripts\experimentos\irace_brkga_api.ps1 -Maquina Brisingr -Perfil 6h -Etapa Status -GenesPorAula 2
# Após concluir, lista candidatas e referência sem novas buscas:
.\scripts\experimentos\irace_brkga_api.ps1 -Maquina Brisingr -Perfil 6h -Etapa Resumir -GenesPorAula 2
```

Na VIX, substituir `-Maquina Brisingr` por `-Maquina VIX`. Antes de atualizar uma revisão
após o ALNS, preservar a pasta completa conforme o
[roteiro de transferência](EXECUCAO_WINDOWS.md#transferir-a-campanha-alns-da-vix).

Antes do racing, a calibração mede quatro configurações (população/RCL: 20/2, 30/3, 60/8,
100/8), nas quatro instâncias, com duas sementes: 32 avaliações, 1h36 nominais. Os registros
canônicos e manifestos ficam preservados em
`outputs/ufes/brkga/campanhas/calibracao_irace_brkga_api_180s/` na VIX e
`outputs/ufes/brkga/campanhas/calibracao_irace_brkga_api_180s_brisingr/` na Brisingr.
O teto da população é o menor entre 100 e a estimativa conservadora que permite população
inicial mais cinco gerações, usando a soma dos maiores custos de decodificação e validação,
sem creditar elites e com 10% de margem. É uma estimativa, não garantia sobre toda configuração.
Se não houver intervalo acima de 20, ou alguma execução não produzir solução factível,
o fluxo para antes do irace. A referência de população 30 é reduzida ao teto quando necessário.

O domínio medido substitui a faixa de população do
[arquivo de parâmetros](../tuning/irace/comparacao/brkga_api_ufes_parameters.txt).
Os demais domínios são elite 0,10–0,35, mutantes 0,05–0,30, herança elite 0,55–0,90 e
RCL inteira 2–8. RCL 1 é excluída porque desativa a escolha pela chave do candidato,
compartilhada ou separada conforme a representação.
O racing usa blocos completos das quatro instâncias, `firstTest=1`, `eachTest=1`, `mu=4`,
confiança 0,95, Friedman e elitismo; capping e postselection desligados. O target devolve
a melhor FO factível dentro do prazo, ou `1e12` sem solução factível; falha técnica interrompe
o fluxo. Gerações e estagnação não encerram a busca temporal.

**Terminal na máquina escolhida.** Usar o próprio repositório e sua `.venv`; atualizar a revisão
somente depois de terminar qualquer campanha nesse checkout. Não atualizar código/dependências nem recompilar a DLL
entre calibração, sintonia e seleção. Os perfis exigem código commitado e entradas compatíveis.
Compilar explicitamente e conferir antes da primeira coleta (não iniciam buscas):

```powershell
.\scripts\experimentos\irace_brkga_api.ps1 -Etapa Compilar -GenesPorAula 2
.\scripts\experimentos\irace_brkga_api.ps1 -Perfil 24h -Etapa Conferir -GenesPorAula 2
```

`Conferir` verifica versões, referências, hashes, compilação e revisão; retorna falha se
houver pendências e mostra a máquina e os caminhos de calibração e resultados antes de buscar.
Referências ausentes ou divergentes exigem conferir a revisão recebida;
o fluxo não as reconstrói nem substitui automaticamente.
Quando a máquina estiver livre, escolher o perfil desejado:

```powershell
# Calibra, congela o plano, verifica o target real e inicia somente o racing de 24h:
.\scripts\experimentos\irace_brkga_api.ps1 -Perfil 24h -Etapa Completo -MaquinaOciosa -GenesPorAula 2

# Em outro momento: três rodadas independentes; reutiliza calibração íntegra e compatível:
.\scripts\experimentos\irace_brkga_api.ps1 -Perfil semana -Etapa Completo -MaquinaOciosa -GenesPorAula 2
```

Para indicar explicitamente a Brisingr, acrescentar `-Maquina Brisingr` a cada etapa,
inclusive `Conferir`, `Status` e `Selecionar`; por exemplo:

```powershell
.\scripts\experimentos\irace_brkga_api.ps1 -Maquina Brisingr -Perfil 24h -Etapa Conferir -GenesPorAula 2
.\scripts\experimentos\irace_brkga_api.ps1 -Maquina Brisingr -Perfil 24h -Etapa Completo -MaquinaOciosa -GenesPorAula 2
```

São campanhas separadas, não uma ampliação do manifesto de 24h. A semanal parte da referência
declarada e usa outras sementes irace. Se os resultados de 24h motivarem alteração de domínio,
será necessário outro perfil e nova calibração, preservando as campanhas existentes.
Repetir o comando do mesmo perfil retoma avaliações concluídas pelo cache e o estado do irace,
sem escolher a melhor tentativa, recompilar ou sobrescrever manifestos. Tentativas interrompidas
permanecem registradas. A checagem R usa três chamadas técnicas fora do orçamento do racing.

Também existem etapas separadas: `Calibrar`, `Preparar`, `Verificar` e `Executar`.
`Preparar` somente congela o plano após a calibração; não executa o target.
`Executar` exige verificação R concluída para o mesmo manifesto. Etapas que executam algoritmos
exigem `-MaquinaOciosa`. O padrão, quando `-Etapa` é omitido, é somente `Conferir`.
R pode ser indicado por `-Rscript 'C:/Program Files/R/R-4.6.1/bin/Rscript.exe'`.

```powershell
# Consulta durante a execução, em outro terminal:
.\scripts\experimentos\irace_brkga_api.ps1 -Perfil 24h -Etapa Status -GenesPorAula 2
# Depois de concluir todas as rodadas, consultar elites sem iniciar novas buscas:
.\scripts\experimentos\irace_brkga_api.ps1 -Perfil 24h -Etapa Resumir -GenesPorAula 2
# Etapa adicional: elites distintas + referência, quatro instâncias e 15 sementes novas:
.\scripts\experimentos\irace_brkga_api.ps1 -Perfil 24h -Etapa Selecionar -MaquinaOciosa -GenesPorAula 2
```

Trocar `24h` por `semana` ou `6h` seleciona a outra campanha. `Selecionar` custa 60 avaliações por
candidata (3 h nominais) e não executa as seis instâncias reservadas. Se a semanal for a
sintonia definitiva, pode-se selecionar apenas suas elites. Seleção da configuração e
conclusão estatística sobre métodos são etapas diferentes; empate não vira vencedor forçado.
Na VIX, os resultados ficam em `outputs/ufes/brkga/irace/irace_brkga_api_180s_24h/` e
`outputs/ufes/brkga/irace/irace_brkga_api_180s_semana/`. Na Brisingr, ficam em
`outputs/ufes/brkga/irace/irace_brkga_api_180s_24h_brisingr/` e
`outputs/ufes/brkga/irace/irace_brkga_api_180s_semana_brisingr/`.
A seleção acrescenta `_selecao` ao nome da campanha correspondente.
Conservar pastas completas (Rdata, recibos, coleções SQLite e logs), calibração e referências
ao transferir os dados; não copiar apenas ponteiros de registros nem a DLL/`.venv`.
Nenhum destes comandos preenche automaticamente a tabela do artigo ou inicia avaliação final.

Manter `-GenesPorAula` igual em todas as etapas, inclusive `Status` e `Resumir`.
Sem essa opção o terminal aponta para um gene. Na CLI Python, o equivalente é
`--genes-por-aula 1|2`, com padrão 1. Nomes e sementes preservados não autorizam
retomar manifestos antigos com revisão nova; usar a revisão original ou preparar
outra campanha, preservando a evidência parcial existente.

### Piloto temporal Python versus API híbrida

O [protocolo](../config/ufes/piloto_motores_brkga.json) compara somente o motor evolutivo,
mantendo duas chaves, decoder, pesos, referências, população e parâmetros. É um piloto
exploratório na **VIXNBK235659**, separado da campanha de uma ou duas chaves e da avaliação final.
Rodar depois da campanha atual, sem outras buscas intensivas na máquina. Não combinar
seus tempos com medições na Brisingr.

| Item | Configuração do piloto |
|---|---|
| Treino | ALG_20232, ALG_20241, VIX_20232 e VIX_20241, com hashes congelados |
| Motores | `python` e `api_cpp`, ambos com duas chaves e uma thread |
| Sementes | 2026111601 a 2026111610, iguais nos dois braços |
| Orçamento | 180 s por braço; preparação e população inicial incluídas |
| Parâmetros comuns | População 30, elite 0,2, mutantes 0,1, herança elite 0,7, RCL 3 |
| Referência de fixações | Construção preservada, semente 42; não vira população |
| Matriz | 4 × 10 × 2 = 80 execuções sequenciais; 4h nominais mais overhead |
| Curvas | FO em 45, 90, 135 e 180 s; alvos 1,00/0,90/0,75 da FO da referência |

Com critério `tempo`, o campo `geracoes` não limita a busca. O teto é o tempo total
de preparação mais busca; a compilação, a construção prévia das referências e o
lançamento do processo não consomem esse teto. Verificações finais e persistência podem
prolongar o tempo observado: a FO primária usa somente eventos dentro de 180 s.
A vazão usa avaliações concluídas divididas pelo tempo observado antes da persistência,
incluindo preparação e verificações finais; `execucoes.csv` também informa vazão da busca.

Os blocos instância/semente são embaralhados por RNG exclusivo (semente 2026111698),
sem consumir o RNG da busca. Cada motor vem primeiro em cinco pares por instância;
os dois braços de um par ficam adjacentes e cada um roda em um novo processo. Mesma
semente identifica o bloco, não sorteios idênticos entre motores. As sementes não
coincidem com os perfis de comparação de chaves; auditar também acervos e a outra máquina.

**Segundo computador.** Na VIXNBK235659, obter a `main` em um checkout separado antes
de preparar o piloto; não atualizar o checkout de uma campanha em andamento. Por exemplo,
em uma pasta de trabalho escolhida no segundo computador:

```powershell
git clone --branch main git@github.com:VitordsAmorim/Problema-de-Tabela-Horario.git Problema-de-Tabela-Horario-api
Set-Location Problema-de-Tabela-Horario-api
```

Criar a `.venv` própria com Python **3.11.9**, seguindo a seção Ambiente do
[guia de Windows](EXECUCAO_WINDOWS.md). Não copiar `.venv`, DLL, plano ou resultados da
Brisingr. Instalar o lock e o projeto nessa `.venv`, e disponibilizar g++ x64 no PATH
(por exemplo, MinGW-w64 UCRT64 instalado pelo MSYS2):

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pip check
g++ --version
.\scripts\experimentos\piloto_motores_brkga.ps1 -Etapa Compilar
.\scripts\experimentos\piloto_motores_brkga.ps1 -Etapa Conferir
```

Esses comandos não executam a matriz nem geram referências. A DLL deve ser compilada
no segundo computador, pois o plano registra o compilador e os hashes locais. Conferir
também os acervos de ambas as máquinas para as sementes propostas. Em um clone novo,
a conferência deve apontar referências ausentes até a etapa `Referencias` ou `Completo`.

**Terminal.** Usar a `.venv` Python 3.11.9 deste checkout separado e a revisão commitada,
com escopo experimental limpo. O menu prepara as variáveis de ambiente e as restaura
ao sair. Abrir o menu ou escolher `Conferir` não executa buscas nem compila:

```powershell
.\scripts\experimentos\piloto_motores_brkga.ps1
.\scripts\experimentos\piloto_motores_brkga.ps1 -Etapa Conferir
```

Após revisar e commitar as alterações, com a máquina disponível, a sequência completa
compila a API se ainda não houver manifesto, cria as referências próprias, congela o
plano e executa a matriz. Se o binário já existir e estiver desatualizado, usar a etapa
`Compilar` explicitamente antes de preparar o plano. Não recompilar durante a coleta.

```powershell
.\scripts\experimentos\piloto_motores_brkga.ps1 -Etapa Completo
# Retomar uma campanha já preparada, preservando as tentativas anteriores:
.\scripts\experimentos\piloto_motores_brkga.ps1 -Etapa Executar
# Recriar apenas a análise dos registros existentes:
.\scripts\experimentos\piloto_motores_brkga.ps1 -Etapa Analisar
```

Também há etapas separadas `Compilar`, `Referencias` e `Preparar`. `-Nome` muda o nome
da campanha; manter o mesmo na retomada. O conjunto de referências fica em
`outputs/ufes/solucoes_construtivas/campanhas/iniciais_motores_brkga_vix/construtivos/`.
Nenhuma referência ou plano existente é sobrescrito. O plano congela código, ambiente,
entradas, pesos, referências, configuração, ordem e manifesto de compilação da DLL.
Uma alteração exige outra campanha. Ctrl+C conserva evidências; a retomada repete os
dois braços do par incompleto, sem juntar resultados de tentativas diferentes nem
escolher a melhor tentativa. Usa-se o primeiro par integral válido.

**Resultados.** A pasta padrão é
`outputs/ufes/brkga/campanhas/piloto_motores_brkga_vix_180s/`. `resultados/` contém a
coleção canônica; manter a coleção inteira ao transferir. `analise/` contém `resumo.json`
e CSVs `execucoes`, `grupos`, `pares`, `comparacoes`, `marcos`, `eventos` e `alvos`.
`grupos.csv` informa taxa de factibilidade, média, desvio, mediana, melhor e pior FO
condicional. `pares.csv` mostra **FO API menos FO Python** (negativo favorece API),
somente quando ambos são factíveis, e a razão de vazão API/Python. Pendentes não viram
insucessos, e FO condicional deve ser lida junto da taxa de factibilidade.

Somente com a matriz completa são apresentados Wilcoxon bilateral exato (postos médios,
zeros removidos), Holm por família nas quatro instâncias, McNemar exato para factibilidade
e IC95 bootstrap pareado da diferença média (5.000 réplicas, semente 2026111699, não
simultâneo). FO é primária, vazão e factibilidade são apoio. Wilcoxon pressupõe simetria
sob a hipótese nula. Não interromper por significância nem interpretar ausência dela
como equivalência. Dez sementes são repetições dentro de cada instância, não novas
instâncias; o piloto não sustenta conclusão competitiva nem seleção nas reservadas.

### Material de estudo

Abra `outputs/documentacao/guias/01_brkga_e_api.pdf` e comece pelo caderno de abertura.
Ele acompanha a Toy da leitura da referência de fixações até a avaliação da grade e a reprodução
da população. O exemplo mostra como uma chave por aula participa de duas decisões e como o
motor C++ chama o decoder Python. Os marcadores dão acesso a cada parte e aos quatro
capítulos históricos que vêm em seguida.

O [exercício executável](../notebooks/brkga_toy/estudar_api_ufes.py) também está no painel de
anexos do PDF com o nome `estudar_api_ufes.py`. Ele lê a Toy congelada e sua referência de
fixações já salva. Para reproduzir os cálculos, usar o script na pasta `notebooks/brkga_toy/`
e seguir os comandos de compilação e execução do caderno.
Para explorar a variante com duas chaves no motor Python, o
[notebook complementar](../notebooks/brkga_toy/brkga_toy_passo_a_passo.ipynb) detalha as
alocações nas seções 4 a 6, a evolução nas seções 8 a 13 e os custos na seção 14.

Para atualizar apenas o caderno no volume local, usar Python com ReportLab, pypdf e as fontes
Segoe UI, Consolas e Georgia do Windows. Executar na raiz do projeto com o volume 01 e o
manifesto da coleção presentes.

```powershell
.\.venv\Scripts\python.exe scripts/analises/consolidar_guias.py --somente-brkga
```

O comando confere o volume de origem, conserva as 31 páginas dos capítulos históricos e
atualiza o manifesto. O [layout dos volumes](../outputs/README.md#documentos-para-consulta)
descreve as fontes necessárias para regenerar a coleção completa. O gerador histórico
`scripts/analises/gerar_pdf_brkga_api.py` produz um intermediário de duas chaves em
`.tmp/documentacao/`.

### Comparação de uma e duas chaves com a API

O estudo `comparacao_chaves_api.ps1` compara somente a representação, usando `api_cpp`
nos dois braços. Uma chave é compartilhada entre desempate da ordem das aulas e escolha
na lista restrita de candidatos; duas chaves separam essas decisões. O decodificador,
as regras hard, os seis componentes da FO e os operadores C++ permanecem os mesmos.
Uma chave é o padrão das novas execuções UFES; este estudo executa explicitamente
as duas representações. A sintonia irace congelada conserva duas chaves.

| Condição | Valor |
|---|---|
| Instâncias | ALG_20232, ALG_20241, VIX_20232, VIX_20241; somente treino |
| Repetições | 20 sementes por instância e representação; 80 pares, 160 buscas |
| Orçamento | 180 s totais por busca, incluindo preparação; 8 h nominais mais overhead |
| Motor e execução | API C++, uma população, uma thread, buscas sequenciais |
| Configuração comum | `cfg3`: população 20; elite 0,3061; mutantes 0,105; herança 0,6875; lista 2 |
| Referências | `iniciais_fo_gulosa_treino_100`, sementes 1035, 1086, 1010 e 1035 |
| Brisingr | `comparacao_chaves_api_brisingr.json`; sementes 2026124001–2026124020 |
| VIX | `comparacao_chaves_api_vix.json`; sementes 2026124101–2026124120 |

Os perfis estão em `config/ufes/`. A configuração selecionada tem hash de seu JSON
canônico, independente de fins de linha entre máquinas; as referências preservam
seus hashes originais. O plano congela também os bytes locais dos arquivos utilizados.
Nenhuma inicial é construída implicitamente ou incorporada à população.
Em cada instância, dez pares começam por uma chave e dez por duas, em ordem sorteada
por RNG separado. A mesma semente identifica o par, mas não implica a mesma trajetória
entre representações de comprimentos diferentes. As sementes são auditadas localmente;
acervos da outra máquina precisam conservar sua identidade ao serem transferidos.

`cfg3` foi selecionada usando duas chaves. Assim, o estudo mede o efeito de compartilhar
a chave **sob parâmetros fixos**; não compara as melhores configurações obtidas por
sintonias independentes de cada representação. Não misturar estes registros com os
resultados anteriores de Python a 120 s, nem reunir os tempos das duas máquinas.

Na raiz do checkout atualizado, com `.venv` Python 3.11.9 e `g++` disponíveis:

```powershell
.\scripts\experimentos\comparacao_chaves_api.ps1 -Maquina Brisingr -Etapa Compilar
.\scripts\experimentos\comparacao_chaves_api.ps1 -Maquina Brisingr -Etapa Conferir
# Somente quando desejar iniciar as buscas:
.\scripts\experimentos\comparacao_chaves_api.ps1 -Maquina Brisingr -Etapa Executar
# Consultar os registros salvos:
.\scripts\experimentos\comparacao_chaves_api.ps1 -Maquina Brisingr -Etapa Analisar
```

Na segunda máquina, substituir `Brisingr` por `VIX`. `Conferir` é somente leitura;
`Compilar` produz apenas a DLL. `Preparar` congela o plano sem busca. `Executar` prepara
o plano quando ausente e executa ou retoma os pares. A retomada exige a mesma revisão,
compilação, máquina e arquivos; não atualizar o código durante a campanha. Pares
interrompidos são repetidos integralmente, sem apagar as tentativas anteriores.

Os resultados ficam em `outputs/ufes/brkga/campanhas/chaves_api_cfg3_180s_brisingr/`
ou `chaves_api_cfg3_180s_vix/`, com plano, catálogo, coleção de registros e análise.
Os registros identificam motor, compilação, versão do decoder e `genes_por_aula`;
a análise recusa misturas. O resumo inclui factibilidade, FO, avaliações, gerações,
curvas e comparações pareadas; inferência só com a matriz completa de pares.

### Comparação UFES de uma ou duas chaves por aula

**Padrão vigente: uma chave compartilhada por aula no BRKGA UFES, por escolha do autor.**
O piloto Python abaixo favoreceu duas chaves na FO aos 120 s, sob suas próprias condições.
Esse resultado permanece registrado e não constitui evidência favorável ao novo padrão.
A síntese está em
[resultado e justificativa](#resultado-revisado-e-escolha-da-representação);
o histórico da decisão fica no [CHANGELOG](../CHANGELOG.md).

Este perfil usa o motor Python. O braço `compartilhada` usa a mesma chave para desempatar as aulas e escolher a alocação
na RCL; `duas_chaves` usa uma chave para cada decisão. A comparação altera somente essa
representação, mantendo motor, avaliador, RCL e parâmetros. A pergunta principal é qual
representação entrega menor FO factível em 180 s nas quatro instâncias do perfil histórico de treino.
O estudo também mede avaliações por segundo e tempo até alcançar qualidade comum. Não é
avaliação final, sintonia de população ou comparação com ALNS.

O orçamento vigente é 180 s. As medições preservadas a 120 s continuam com seu
tempo real; não são resultados da nova coleta. Os menus usam nomes terminados em
`_180s`, evitando retomar a campanha anterior com outro limite. Auditar novamente
as sementes antes de preparar a coleta; conflitos com campanhas existentes exigem
sementes inéditas declaradas no perfil, sem alterar os registros anteriores.

Os protocolos executáveis fixam os hashes das entradas, sem modificar o protocolo das seis
instâncias reservadas. O perfil local permite a primeira coleta na Brisingr; o perfil VIX
permite uma coleta separada na VIXNBK235659. Não reunir tempos ou execuções das duas máquinas
em uma mesma amostra, nem retomar uma campanha em outra máquina.

| Perfil | Configuração | Sementes BRKGA | Campanha padrão |
|---|---|---|---|
| Local, Brisingr | [comparacao_chaves_local.json](../config/ufes/comparacao_chaves_local.json) | 2026111501–2026111530 | `chaves_ufes_treino_brisingr_180s` |
| VIXNBK235659 | [comparacao_chaves.json](../config/ufes/comparacao_chaves.json) | 2026111401–2026111430 | `chaves_ufes_treino_vix_180s` |

O menu é [`scripts/experimentos/comparacao_chaves_brkga.ps1`](../scripts/experimentos/comparacao_chaves_brkga.ps1).
Ele chama o [executor Python](../scripts/experimentos/comparacao_chaves_brkga.py), que valida
a máquina prevista no perfil e congela código, entradas, referências, ambiente e cronograma.
Mudanças em entradas, pesos, configuração, referências ou revisão exigem outra campanha;
não reutilizar resultados de versões anteriores das instâncias.

| Item | Definição anterior à coleta |
|---|---|
| Instâncias | ALG_20232, ALG_20241, VIX_20232 e VIX_20241, pelos hashes do protocolo |
| Repetições | 30 sementes por perfil, iguais nos dois braços e distintas entre máquinas |
| Referências de fixações | Conjunto novo, semente de construção 42, comum aos dois braços |
| Parâmetros | População 30; elite 0,2; mutantes 0,1; herança elite 0,7; RCL 3 |
| Orçamento | 180 s por braço, com preparação e população inicial; sem teto de gerações |
| Marcos de qualidade | 45, 90, 135 e 180 s, prefixos da mesma execução |
| Alvos de qualidade | FO menor ou igual a 1,00, 0,90 e 0,75 vezes a FO da referência |
| Máquina | Brisingr ou VIXNBK235659, conforme o perfil; Python 3.11.9 da `.venv` |
| Matriz | 4 instâncias × 30 sementes × 2 braços = 240 execuções sequenciais por máquina |

As sementes são propostas para este protocolo: auditar seu uso anterior nas duas máquinas
antes de congelar a campanha. Mesma semente não produz os mesmos indivíduos ou sorteios
com cromossomos de tamanhos diferentes. O pareamento decorre dos blocos de instância e
semente executados em condições próximas. Um RNG exclusivo de organização, com semente
2026111498, embaralha os blocos; dentro de cada instância, cada braço ocupa a primeira
posição em 15 pares. Os dois braços de um par ficam adjacentes. O cronograma é congelado,
sem consumo do RNG da busca. Cada braço roda em um novo processo Python, para evitar
acúmulo de estado do processo entre execuções.

A coleta requer a máquina sem outras buscas intensivas, ligada à energia, com plano de
energia fixo e suspensão desativada. Registrar mudanças de sessão e acompanhar aquecimento
e queda de vazão. O pareamento reduz a influência da variação da máquina; não garante sua
ausência. Concluir a matriz planejada, sem interromper a coleta por um valor-p favorável.
O orçamento nominal é de oito horas por máquina, acrescido da construção prévia, validações
e gravações. A coleta local é um estudo nas condições da Brisingr; não substitui a coleta
temporal na VIXNBK235659 nem autoriza uso das seis instâncias reservadas para escolher parâmetros.

**Menu e conferência sem execução.** Usar um checkout com a revisão commitada e o escopo
experimental limpo, com Python 3.11.9 na `.venv`. O menu permite escolher uma etapa;
abri-lo não executa buscas. `-Maquina Auto`, o padrão, detecta Brisingr ou VIXNBK235659;
`Local` e `VIX` selecionam explicitamente o perfil. O script prepara as variáveis
`PYTHONHASHSEED=0`, `PYTHONUTF8=1` e OMP/OPENBLAS/MKL/NUMEXPR com uma thread.
Se o checkout de desenvolvimento contiver alterações de outros trabalhos no escopo
experimental, usar um checkout separado da revisão da comparação. Preparar esse checkout
e o acesso à `.venv` antes da campanha; não trocar código nem dependências enquanto ela roda.

**Duplo clique.** Abrir
[`iniciar_comparacao_chaves_brkga.bat`](../scripts/experimentos/iniciar_comparacao_chaves_brkga.bat)
no Explorador executa o fluxo completo com o perfil automático da máquina. A janela permanece
aberta ao concluir ou falhar. Neste checkout de desenvolvimento, o BAT encaminha para
`%USERPROFILE%/.codex/worktrees/brkga-coleta/Problema-de-Tabela-Horario`, preparado na
revisão `bbec0c93a0dd4085b0d12e91c67fe9c288fd1c45`. Os dados ficam no `outputs/` desse
checkout isolado, não no `outputs/` do desenvolvimento. O encaminhador recusa destino
ausente; não copia código nem troca a revisão ao iniciar. Em outra máquina, preparar
o checkout próprio e usar o menu PowerShell com o perfil correspondente.
A execução exige uma revisão experimental limpa. Consultar o estado atual em
`outputs/ufes/brkga/campanhas/<nome>/estado.json` do checkout executor; não iniciar
uma segunda coleta para verificar progresso. A campanha guarda o console em
`execucao_console.log`, acrescentando as retomadas ao mesmo arquivo. Para abrir o menu pelo
terminal, executar o mesmo BAT com `-Etapa Menu`; `-Etapa Conferir` faz a conferência.

```powershell
# Abrir o menu para a primeira coleta nesta Brisingr.
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina Local

# Somente conferir, sem menu, construção ou campanha.
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina Local -Etapa Conferir
```

A conferência só lê e valida o protocolo e relata referências ausentes ou incompatíveis
e condições pendentes. Ela não constrói soluções, não cria campanha e não chama o BRKGA.
O menu oferece `Conferir`, `Referencias`, `Preparar`, `Executar`, `Analisar`, `Completo` e
saída. `-Nome` permite outro nome de campanha; manter o mesmo nas etapas e retomadas.

**Sequência de execução local.** Os comandos seguintes realizam as etapas escolhidas.
`Referencias` constrói o novo conjunto, `Preparar` só congela o plano, `Executar` inicia ou
retoma a matriz e `Analisar` lê os resultados salvos:

```powershell
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina Local -Etapa Referencias
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina Local -Etapa Preparar
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina Local -Etapa Executar
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina Local -Etapa Analisar
```

`-Etapa Completo` realiza essa sequência: gera referências se ainda não existem, prepara
o plano se ausente, executa ou retoma a matriz e analisa. Esse comando inicia buscas;
para apenas revisar as condições, usar `Conferir`.

**Sequência na VIXNBK235659.** Depois de disponibilizar o mesmo commit e preparar a `.venv`
na máquina de campanhas, executar a partir da raiz desse checkout:

```powershell
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina VIX -Etapa Conferir
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina VIX -Etapa Referencias
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina VIX -Etapa Preparar
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina VIX -Etapa Executar
.\scripts\experimentos\comparacao_chaves_brkga.ps1 -Maquina VIX -Etapa Analisar
```

Também é possível abrir o menu com `-Maquina VIX` ou selecionar `-Etapa Completo` para
realizar todas as etapas. Não transportar o plano congelado da Brisingr para executá-lo
na VIX; cada perfil gera sua própria campanha e preserva a identificação da máquina.

Os conjuntos ficam sob `outputs/ufes/solucoes_construtivas/campanhas/`, em
`iniciais_chaves_ufes_local/construtivos/` ou `iniciais_chaves_ufes_atual/construtivos/`.
O script usa somente as quatro instâncias de treino e os quatro construtivos
`guloso_restricao_mrv_lcv`, `aleatorio`, `fo_gulosa_cpp` e `fo_elite`, com semente 42.
O destino automático da CLI inclui o manifesto citável; não acrescentar `--dir-construtivos`.
As referências precisam ser completas, factíveis, compatíveis e ter semente 42. A construção
é custo prévio comum aos braços, declarado separadamente dos 180 s; a referência não vira
indivíduo da população BRKGA. Os alvos são calculados dessa referência antes da coleta,
sem escolhê-los a partir dos resultados dos braços.

As campanhas ficam em `outputs/ufes/brkga/campanhas/<nome>/`. Usar nomes novos e conservar
os conjuntos anteriores. `Preparar` congela protocolo, referências, código, ambiente e
cronograma, sem iniciar buscas. Não criar commit apenas para superar a proteção de revisão
limpa; alterações de outros trabalhos devem permanecer fora da revisão da campanha.

**Alternativa Python.** Os comandos do executor continuam disponíveis para automação.
Selecionar explicitamente o arquivo local na conferência e preparação; para VIX, o arquivo
padrão é `comparacao_chaves.json`. A preparação das variáveis é necessária nessa alternativa:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$env:OMP_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"
.\.venv\Scripts\python.exe scripts/experimentos/comparacao_chaves_brkga.py `
    --config config/ufes/comparacao_chaves_local.json --conferir
.\.venv\Scripts\python.exe scripts/experimentos/comparacao_chaves_brkga.py `
    --config config/ufes/comparacao_chaves_local.json --preparar chaves_ufes_treino_brisingr_180s

# Execução e análise usam o plano já congelado, sem substituir sua configuração.
.\.venv\Scripts\python.exe scripts/experimentos/comparacao_chaves_brkga.py `
    --executar chaves_ufes_treino_brisingr_180s
.\.venv\Scripts\python.exe scripts/experimentos/comparacao_chaves_brkga.py `
    --analisar chaves_ufes_treino_brisingr_180s
```

A retomada usa os pares completos. Se um par ficou incompleto, ambos os braços são
executados novamente em sequência; as tentativas anteriores permanecem preservadas e não
entram como repetições adicionais. Registro ausente ou interrompido é dado pendente, não
fracasso de factibilidade. Uma execução concluída sem grade factível conta como insucesso.
`--analisar` grava na subpasta `analise/` os arquivos `execucoes.csv`, `marcos.csv`,
`alvos.csv`, `alvos_resumo.csv`, `eventos.csv`, `grupos.csv`, `comparacoes.csv` e `resumo.json`.
O resumo dos alvos informa taxa de alcance e tempos limitados ao teto. Os eventos
conservam os pontos reais de melhoria para traçar as curvas; os marcos são consultas a
essas mesmas trajetórias.

**Repetição autorizada por suspensão.** O supervisor
`scripts/experimentos/repetir_pares_suspensao.py` fica no checkout de desenvolvimento e usa
o Python e os trabalhadores do checkout congelado indicado por `--checkout`. O argumento
`--aguardar-pid` identifica o processo PowerShell da coleta e `--campanha` identifica o plano.
Enquanto aguarda e repete, mantém uma solicitação temporária de energia ao Windows para
impedir suspensão automática e apagamento automático da tela. Suspensão manual, fechamento
da tampa e desligamento ainda podem interromper a coleta.

O pedido específico substitui integralmente a tentativa 1 dos pares VIX_20232/2026111526 e
ALG_20241/2026111523 pela tentativa 2, com os mesmos parâmetros e ordem do plano. A regra
independe da qualidade obtida. `repeticao_suspensao/` guarda pedido, hashes dos quatro
registros originais, estado e logs. A coleção conserva ambas as tentativas. A comparação
revisada fica em `analise_repeticao_suspensao/`; usar seus CSVs e `resumo.json` para tabelas
e gráficos desse tratamento. A pasta `analise/` continua representando a seleção original.
O supervisor libera a solicitação de energia ao encerrar e registra falha se a coleta
original terminar incompleta ou se já houver tentativas adicionais dos pares.

**Métricas e análise predefinidas.** A métrica principal é a FO aos 180 s. Publicar taxa de
factibilidade sobre todas as execuções concluídas, contagens de pares discordantes e FO
somente para grades factíveis. Para diferenças pareadas de FO, usar as mesmas sementes em
que ambos os braços tiveram sucesso, identificando que a conclusão é condicional a esse
subconjunto. Não substituir FO ausente por zero nem eliminar falhas das taxas de sucesso.
Relatar média, desvio amostral, mediana, melhor e pior, diferença entre braços e intervalo
de confiança de 95% por bootstrap dos pares, com 5.000 réplicas e semente 2026111499.
Testes e intervalos são produzidos somente após completar todos os pares; os intervalos
são individuais, sem cobertura simultânea das quatro instâncias.

Por instância, o teste de Wilcoxon é bilateral, com postos médios para empates, diferenças
nulas removidas e distribuição exata; corrigir as quatro comparações com Holm. Usar o teste
dos sinais como análise de sensibilidade aos pressupostos do Wilcoxon. Sementes não se
transformam em novas instâncias: a inferência é condicionada a cada problema e ao regime
do protocolo. Os marcos intermediários são descritivos, não quatro amostras independentes.

Para tempo, separar preparação, busca e duração real incluindo verificações posteriores.
O limite de 180 s governa a busca com preparação debitada; a duração real pode ultrapassá-lo
por encerramento e validação. Os tempos são de parede. `total_contabilizado` vai da preparação
interna ao fechamento do resultado, antes da persistência; não inclui início do processo,
auditorias externas do executor nem gravação. Comparar avaliações por segundo e curvas FO × tempo;
o tempo total imposto pelo protocolo não demonstra maior velocidade. Tempo até a primeira factível
mede viabilidade, enquanto tempo até cada alvo mede obtenção de qualidade comum. Alvo não
atingido em execução concluída é censurado aos 180 s: publicar taxa de alcance e média do
tempo limitado ao teto, preservando os insucessos. Falta de diferença significativa não
demonstra equivalência; esse propósito exigiria margem prática predefinida.
O teste principal usa a FO; as famílias secundárias de vazão, tempo limitado até a primeira
factível e factibilidade têm correção de Holm separada nas quatro instâncias. A vazão usa
o tempo total observado; a taxa por segundo de busca também é exportada. Marcos e alvos
permanecem descritivos. Factibilidade é comparada pelas discordâncias dos pares, com o
teste exato de McNemar.

**Executor do piloto preservado.** `scripts/experimentos/piloto_chaves_brkga.py` atende o
piloto com sementes de 1 a 30 e suas próprias referências. Ele exige a revisão e as entradas
declaradas naquele piloto; não retomá-lo com as entradas atuais nem misturá-lo à nova
comparação. Nesse executor, `--sanidade` realiza buscas de 5 s; não é conferência somente leitura.
`execucoes.csv` apresenta FO factível e tempo até a primeira factível; `resumo.csv` usa
todas as execuções concluídas na taxa e só as bem-sucedidas nas estatísticas condicionais.
`fo_media_pareada` usa exclusivamente pares em que ambos os braços obtiveram uma grade.

### Resultado revisado e escolha da representação

O piloto descrito nesta seção favoreceu duas chaves, uma para prioridade e outra para
escolha da alocação. O padrão operacional UFES é uma chave, por escolha do autor.
Uma chave compartilhada é uma representação válida e reduz o cromossomo de `2n` para `n`.
No decodificador UFES, a prioridade só desempata após fixação e número de opções
admissíveis. Reutilizar essa chave na RCL acopla ordem e escolha. Com duas chaves,
esses valores podem variar separadamente. Esse mecanismo é uma explicação plausível
para o resultado, não uma causa isolada ou uma frequência de desempates medida pelo piloto.

**Evidência.** Campanha `chaves_ufes_treino_brisingr`, quatro instâncias de treino,
30 sementes pareadas por instância, 120 s por braço, população 30, RCL 3 e parâmetros
comuns do protocolo acima. O conjunto revisado usa 240 execuções e conserva os 244
registros na coleção, incluindo as quatro tentativas originais substituídas.
Ambas as variantes atingem 30/30 soluções factíveis em cada instância (100%).
FO menor é melhor. O desvio é amostral e o tempo abaixo é a mediana até a primeira factível.

| Instância | Chaves | FO média ± desvio | Melhor FO | Pior FO | 1ª factível (s) |
|---|---|---:|---:|---:|---:|
| ALG_20232 | Uma | 1.711,3 ± 73,3 | 1.560 | 1.830 | 0,775 |
| ALG_20232 | Duas | 1.635,0 ± 61,4 | 1.520 | 1.740 | 0,738 |
| ALG_20241 | Uma | 278,8 ± 27,4 | 235 | 350 | 0,316 |
| ALG_20241 | Duas | 255,7 ± 31,8 | 200 | 325 | 0,313 |
| VIX_20232 | Uma | 372,5 ± 46,1 | 310 | 430 | 0,328 |
| VIX_20232 | Duas | 309,7 ± 25,9 | 280 | 410 | 0,335 |
| VIX_20241 | Uma | 260,8 ± 10,3 | 235 | 275 | 0,403 |
| VIX_20241 | Duas | 226,7 ± 10,5 | 200 | 245 | 0,409 |

| Instância | Redução da FO média com duas chaves | Vitórias / derrotas / empates | p de Wilcoxon com Holm |
|---|---:|---:|---:|
| ALG_20232 | 4,46% | 28 / 2 / 0 | 0,0000268 |
| ALG_20241 | 8,31% | 22 / 8 / 0 | 0,00277 |
| VIX_20232 | 16,87% | 28 / 1 / 1 | 0,00000142 |
| VIX_20241 | 13,10% | 30 / 0 / 0 | 0,00000000745 |

A redução é `100 × (média_uma − média_duas) / média_uma`, calculada por instância.
O teste dos sinais também favorece duas chaves nas quatro instâncias após Holm
(`p ≤ 0,0162`). Não há diferença estatisticamente detectável no tempo até a primeira
factível ou nas avaliações por segundo. Isso não prova equivalência de velocidade.
Não se agrega FO bruta entre instâncias nem se tratam sementes como novas instâncias.

![Distribuição pareada da FO no piloto revisado](figuras/brkga_chaves_ufes.png)

**Alcance da escolha.** O piloto sustenta manter duas chaves nesta configuração e neste
orçamento no treino. Não demonstra superioridade universal da representação, não mede
economia de memória e não substitui calibração temporal na VIXNBK235659 ou avaliação final.
Não há alteração no motor BRKGA, no modelo UFES ou nos parâmetros por esta decisão.

**Localização e rastreabilidade.** A evidência canônica permanece no checkout executor
`%USERPROFILE%/.codex/worktrees/brkga-coleta/Problema-de-Tabela-Horario`, sob
`outputs/ufes/brkga/campanhas/chaves_ufes_treino_brisingr/`.
Usar exclusivamente `analise_repeticao_suspensao/{resumo.json,execucoes.csv,grupos.csv,comparacoes.csv}`
para esta conclusão. `resultados/colecao.sqlite3` conserva todas as tentativas e
`repeticao_suspensao/pedido.json` documenta a substituição integral dos dois pares,
independente da FO. Os hashes dos quatro registros originais foram conferidos e a análise
revisada foi reconstruída com os leitores canônicos.
A revisão experimental é `bbec0c93a0dd4085b0d12e91c67fe9c288fd1c45`, com Python 3.11.9.
O plano tem SHA-256 `87588bd3cf5415648042edb5b17c133a20aea7ee3ef813088fe86063e3142d1e`.
Tabela e figura integram este guia. A explicação de duas páginas para os professores está
no capítulo final de `outputs/documentacao/guias/01_brkga_e_api.pdf`. A seleção de
páginas e o SHA-256 do PDF de origem constam em `outputs/documentacao/guias/manifesto.json`.
Campanha e PDFs gerados são ignorados pelo Git e devem acompanhar a transferência do acervo.

## CPLEX UFES

MILP próprio, sem alterar ALNS, BRKGA nem as regras UFES. **No CPLEX, resolver a Toy completa e as instâncias reais exige licença
acadêmica ou comercial**: a distribuição Community
do PyPI recusa modelos acima de 1.000 variáveis ou 1.000 restrições (erro 1016). Limite
de licença não justifica relaxar restrições, remover aulas ou mudar a FO.

O método se chama `milp`: uma única formulação (`timetable/solver/cplex/ufes/modelo.py`)
resolvida por CPLEX, HiGHS ou GLPK, escolhido por `--solver` (padrão: chave `solver` de
`config/ufes/milp.toml`). `--metodo cplex` continua aceito e equivale a
`--metodo milp --solver cplex`. Os três solvers passam pelo mesmo `ModeloUFES.extrair` e
gravam o mesmo registro; muda só quem resolve.

**Instalação**, na `.venv` da raiz, depois do lock principal:

```powershell
.\.venv\Scripts\python.exe -m pip install -r config/ufes/requirements-cplex-lock.txt
```

Lock: DOcplex 2.32.264, cplex 22.2.0.1, highspy 1.15.1 e swiglpk 5.0.13. O
registro de ambiente identifica essas versões e o hash do lock opcional. ALNS e BRKGA não
dependem da extensão. Para um runtime licenciado, ver as
[edições IBM](https://www.ibm.com/products/ilog-cplex-optimization-studio/pricing) e a
[configuração DOcplex](https://ibmdecisionoptimization.github.io/docplex-doc/getting_started.html);
reinstalar o pacote cplex depois pode desfazer essa configuração.

Com o CPLEX Optimization Studio 22.2.0 acadêmico/comercial instalado, ativar seu runtime
na mesma `.venv`, depois de instalar o lock opcional. Ajustar o caminho se necessário:

```powershell
$cplexStudio = "C:\Program Files\IBM\ILOG\CPLEX_Studio222"
.\.venv\Scripts\docplex.exe config --upgrade $cplexStudio
.\.venv\Scripts\python.exe -c "from timetable.solver.cplex.ufes.busca import ambiente; print(ambiente())"
```

O comando `config --upgrade` copia os runtimes licenciados para o ambiente Python.
O número do pacote Python e o do runtime nativo são registrados separadamente; não precisam
coincidir no quarto campo. A consulta de versões não comprova a licença: executar a Toy
completa pelo exemplo abaixo confirma que o runtime aceita um modelo acima do limite Community.
Manter Python 3.11.9 e concluir campanhas em execução antes de alterar as dependências.

### HiGHS

Solver MIP de código aberto (licença MIT), sem limite de tamanho. Com o CPLEX já ativado,
instalar só o pacote, para não reinstalar o `cplex`:

```powershell
.\.venv\Scripts\python.exe -m pip install highspy==1.15.1
.\.venv\Scripts\python.exe -c "from timetable.solver.cplex.ufes.highs import ambiente; print(ambiente())"
```

`timetable/solver/cplex/ufes/highs.py` converte em memória o modelo DOcplex (variáveis,
restrições lineares e objetivo pelo índice interno, sem LP/MPS intermediário) e devolve a
solução como `SolveSolution`, validada pelo mesmo `extrair`. Colunas inteiras são arredondadas
só dentro de 1e-5; acima disso a solução é recusada. Diferenças registradas: não há teto de
memória da árvore (`memoria_arvore_mb` vai para `parametros_sem_equivalente`) nem tempo
determinístico; o gap relativo é recalculado com a definição do CPLEX,
$|FO-LB|/(10^{-10}+|FO|)$, para as duas execuções serem comparáveis; o início MIP repassa só as
alocações e o HiGHS completa as auxiliares. Modelo com restrição sem variáveis e lado direito
impossível (aula de domínio vazio) é declarado inviável na conversão, porque o HiGHS trata
modelo sem colunas como vazio.

### GLPK

`ufes/glpk.py` usa [swiglpk](https://github.com/opencobra/swiglpk) 5.0.13 (GLPK 5.0).
Converte a mesma representação linear em memória e valida a incumbente pelo `extrair`.
Instalar nesta `.venv`, sem reinstalar o runtime CPLEX licenciado:

```powershell
.\.venv\Scripts\python.exe -m pip install highspy==1.15.1 swiglpk==5.0.13
```

O backend admite uma thread e gap relativo; rejeita início MIP, threads maiores e gap
absoluto não zero. A semente não é aplicada. O backend cronometra os anúncios de nova
incumbente do GLPK, incluindo as soluções das heurísticas, desde o início da relaxação
linear. O tempo até a melhor solução corresponde ao primeiro anúncio com a FO da grade
validada. O campo fica vazio quando falta esse anúncio. Os registros da campanha de uma
hora guardam apenas o resultado final do GLPK. A contagem de nós permanece indisponível.
Em parada antecipada, o limite da relaxação LP inicial fornece um gap conservador.
Um certificado `GLP_OPT` permite usar a FO como limite. O tempo do solver inclui LP e MIP.
Estas diferenças aparecem em `capacidades`, `parametros_sem_equivalente` e
`fonte_limite_inferior`; ausências não são valores zero.

### Formulação

Cada aula atômica $a$ tem o conjunto $D_a$ de candidatos admissíveis (período, recurso,
professor), filtrado pelos domínios e `violacoes_hard` canônicos: capacidade, tipo,
indisponibilidades, elegibilidade e união dos turnos obrigatórios. Com fixações, a referência
validada preserva período e professor; sala explícita fica fixa.

Variáveis $x_{a,k}\in\{0,1\}$ para $k\in D_a$, com $\sum_{k\in D_a}x_{a,k}=1$. Para cada
período, as somas por recurso, professor, disciplina e currículo (inclusive optativos) são
no máximo 1. Domínio vazio torna o modelo inviável; não há variável de aula faltante. Não se
exige professor único por disciplina nem mínimo de dias.

Auxiliares booleanas definidas nas duas direções, para não depender da minimização (vale
também com peso zero): $z=\mathrm{OR}(v)$ por $z\ge v_i$ e $z\le\sum_i v_i$;
$z=\mathrm{AND}(v)$ por $z\le v_i$ e $z\ge\sum_i v_i-|v|+1$.

| Componente | Linearização |
|---|---|
| Estabilidade de sala | OR de uso por disciplina/sala; salas usadas menos uma por disciplina |
| Estabilidade de horário | Contagem $c_h$ por disciplina/índice de horário; $M\ge c_h$, $M\le c_h+n(1-s_h)$, $\sum_h s_h=1$; logo $M=\max_h c_h$ e a penalidade é $n-M$ |
| Janelas do professor | Ocupação por professor/dia/período; prefixos e sufixos OR marcam aula antes e depois; cada vazio com ambos vale 1 |
| Compactação curricular | AND da ocupação com ausência nos dois vizinhos, sem atravessar a fronteira entre dias |
| Optativas no turno | Coeficiente por aula/período de `optativas_no_turno`, com a exceção de disciplina obrigatória |
| Sobrecarga | OR manhã/noite por professor/dia; AND manhã/noite no mesmo dia e noite/manhã no seguinte, sem fechamento circular |

A FO minimiza a soma ponderada das seis penalidades com `config/ufes/pesos_soft.toml`, sem
aproximações. `ModeloUFES.extrair` verifica integralidade, valida a grade e confronta cada
parcela e a FO com o avaliador canônico; divergência impede publicar.

Registrar **“ótimo do modelo com as fixações da inicial”**, identificando instância, pesos
e hash da referência. Iniciais diferentes com as mesmas fixações representam o mesmo
problema. Solvers podem devolver grades distintas com a mesma FO ótima; igualdade da grade
não é condição para validar a formulação.

O registro inclui hash da matriz linear, aulas com domínio vazio e grupos não fixos do mesmo
curso com domínio igual. Esses grupos são indícios para investigar simetria, sem aplicar
restrições novas. Distinguir ausência de incumbente, limite inferior fraco e busca extensa
antes de reformular. Uma quebra de simetria exige provar equivalência de domínios, fixações
e custos, e conferir preservação da FO por enumeração e avaliação canônica.

### Execução

Para executar os três solvers sequencialmente na Toy atual, abrir
[`executar_exatos_ufes.bat`](../scripts/experimentos/executar_exatos_ufes.bat).
O BAT chama diretamente o Python da `.venv`, resolve a raiz pelo próprio arquivo e
fixa uma thread, semente 7, ausência de início MIP e gaps configurados em zero.
O teto padrão é 180 s **por solver**; um certificado pode encerrar a resolução antes.

```powershell
.\scripts\experimentos\executar_exatos_ufes.bat --conferir
.\scripts\experimentos\executar_exatos_ufes.bat --tempo-max-s 180
# Outra instância exige uma referência de fixações compatível explícita:
.\scripts\experimentos\executar_exatos_ufes.bat --instancia CAMINHO_DA_INSTANCIA `
    --referencia-fixas CAMINHO_DA_REFERENCIA --tempo-max-s 180
```

Esse lançador usa `data/instances/ufes/toy_UFES.ctt` e a referência citável de semente 42
em `outputs/ufes/solucoes_construtivas/campanhas/iniciais_brkga_20260922/construtivos/`.
Não reconstrói referências nem modifica os solvers. `--conferir` só lê e valida ambiente
e referência; não otimiza nem cria saídas. Para outra semente dos solvers, usar `--seed`;
no GLPK a semente é registrada, mas não afeta a busca.

O controlador [`comparar_exatos_ufes.py`](../scripts/experimentos/comparar_exatos_ufes.py)
revalida os resultados pelos leitores canônicos e confere que os três receberam a mesma
matriz linear. A saída conjunta fica em `outputs/ufes/milp/testes/atual/`: coleção em
`resultados/`, logs separados, `manifesto.json` e `resumo.json`. O resumo informa FO,
limite inferior, gaps, tamanho do modelo, tempo do solver e tempo total sem persistência.
Uma nova execução concluída substitui esse slot; falhas ficam em `testes/falha/`.
Esse teste funcional não é uma comparação estatística de desempenho.

A inicial de produção Toy corresponde à entrada preservada em
`tests/fixtures/regressao_toy_740/`; a Toy de `data/instances/ufes/` tem outros bytes.

```powershell
$instancia = "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
$referencia = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json"
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo milp --solver cplex `
    $instancia --referencia-fixas $referencia --seed-referencia 42 --montar-apenas
# CPLEX exige runtime sem a restrição da Community; HiGHS não tem limite:
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo milp --solver cplex `
    $instancia --referencia-fixas $referencia --seed-referencia 42 `
    --tempo-max-s 60 --threads 1 --seed 7 --excel
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo milp --solver highs `
    $instancia --referencia-fixas $referencia --seed-referencia 42 `
    --tempo-max-s 60 --threads 1 --seed 7 --excel
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo milp --solver glpk `
    $instancia --referencia-fixas $referencia --seed-referencia 42 `
    --papel referencia --tempo-max-s 60 --threads 1 --excel
```

`--referencia-fixas` não é início MIP; `--inicio-mip CAMINHO` aceita explicitamente uma
inicial ou registro ALNS/BRKGA/MILP validado e registra sua procedência e custo de origem.
`config/ufes/milp.toml` define o solver padrão, tempo, threads, semente, gaps e o teto de
memória da árvore do CPLEX (não limita a memória do processo). `--diagnostico` exporta LP/MPS;
CPLEX e HiGHS também exportam log. `--excel` (ou `--dir-excel PASTA`) exporta
`MILP_<SOLVER>_<instância>.xlsx` com as abas Salas, Curriculos, Professores, Análise FO e
Resumo MILP. `--preservar NOME` exige revisão commitada; `--montar-apenas` não combina com
`--preservar`.

### Referências exatas nas instâncias UFES

O [lançador da campanha](../scripts/experimentos/executar_referencias_exatas_ufes.bat)
abrange a Toy, as seis instâncias de treino e as seis reservadas de Alegre e Vitória.
Cada solver resolve uma vez cada instância, com o mesmo modelo, pesos e fixações,
uma thread e sem início MIP. O limite padrão é de **3.600 s (1 h) por solver e instância**.
Cada solver encerra a sua execução assim que comprova o ótimo ou a inviabilidade.
As 39 resoluções sequenciais somam até 39 h de orçamento de solver. A montagem,
a validação e a gravação acrescentam tempo de parede.

```bat
.\scripts\experimentos\executar_referencias_exatas_ufes.bat conferir
.\scripts\experimentos\executar_referencias_exatas_ufes.bat executar
```

O comando `executar` inicia ou retoma a mesma campanha. O manifesto identifica a
revisão Git, os parâmetros e o ambiente. As execuções concluídas são reaproveitadas.
A campanha padrão se chama `referencia_milp_ufes_3600s`. Uma execução com outro
orçamento aceita `--tempo-max-s` e recebe outro nome por padrão.

O [mapa de fixações](../config/ufes/milp_referencias.json) identifica as 13 entradas,
os pesos e os arquivos de referência por SHA-256. A Toy usa a referência de semente 42
do teste dos solvers. Seis entradas usam as grades da preparação VIX de cinco dias,
incluindo ALG_20252; esse mapa preserva a origem das referências, não define o treino
corrente. Para as outras seis entradas, incluindo VIX_20251, os quatro construtivos
do projeto geraram grades de referência
com a semente 42. A pasta `referencias_fixas_milp_ufes_20261124` em
`outputs/ufes/solucoes_construtivas/campanhas/` guarda a procedência desse preparo.
Ao executar em outra máquina, transferir os conjuntos usados com seus manifestos e
arquivos `melhor.json` para os caminhos relativos listados no mapa.

As tabelas ficam em `outputs/ufes/milp/campanhas/<nome>/analise/`.
Em `execucoes.csv`, consultar FO factível, status, motivo da parada, tempo de solver,
tempo total, limite inferior e gap por execução. Em `referencias.csv`, procurar o ótimo
certificado da instância e o solver que o provou. Quando o prazo termina sem prova,
o maior limite inferior e a menor FO factível disponíveis delimitam o valor ótimo.
Campos sem medição ficam vazios. O GLPK usa o limite da relaxação linear inicial
quando para por tempo.

A campanha `referencia_milp_ufes_3600s` da Brisingr, na revisão `b045f9a`, tem
39 execuções concluídas com grade factível. O CPLEX provou 13 ótimos e o HiGHS
provou 11. O GLPK encerrou por tempo nas 13 instâncias e atingiu a FO ótima na Toy.
Em ALG_20261, o HiGHS registrou 14.936,54 s com limite configurado de 3.600 s.

Para comparar a qualidade do ALNS reativo e do BRKGA, conferir instância, pesos e
fixações e reavaliar a grade. Para um ótimo comprovado positivo $z^*$, calcular o
desvio percentual como $100(FO-z^*)/z^*$. Se $z^*=0$, usar a diferença absoluta.
Manter o gap do próprio solver em coluna separada. Para comparar tempos, indicar a
máquina, o número de threads e o que cada cronômetro inclui. O limite configurado na
campanha MILP é de 3.600 s de solver. Na comparação temporal UFES, o ALNS
reativo e o BRKGA dispõem de 180 s totais por execução. Apresentar os resultados de
treino e reservados separadamente e usar as referências das reservadas após congelar
as decisões de parâmetros e orçamento.

### Campanha complementar de tempo até o ótimo

Na Brisingr, o [plano complementar](../config/ufes/milp_tempo_ate_otimo.json) identifica os
14 pares que terminaram acima da FO certificada pelo CPLEX na campanha de uma hora. O HiGHS
repete ALG_20261 e ALG_20262 (alvos 715 e 1.495). O GLPK repete as 12 instâncias reais.
Na Toy, o GLPK já atingiu a FO ótima 25. A Toy serve para testar o cronômetro.

```bat
.\scripts\experimentos\executar_referencias_exatas_ufes.bat conferir --complementar
.\scripts\experimentos\executar_referencias_exatas_ufes.bat executar --complementar
```

`conferir` reavalia os registros de origem e compara as matrizes, versões dos solvers,
fixações e pesos. Cada resolução começa do zero, sem início MIP, com uma thread e a
semente registrada 7. O ótimo conhecido serve para análise. A busca continua até a
prova ou até 10.800 s de resolução. O orçamento sequencial é de até 42 horas de solver,
além da montagem, validação e gravação. A saída fica em
`outputs/ufes/milp/campanhas/tempo_ate_otimo_milp_ufes_10800s/`. Repetir o comando
`executar --complementar` na revisão congelada retoma os pares pendentes.

O supervisor mantém o Windows ativo e mede a chamada ao solver em um processo separado.
O executor aceita esse relógio nos três solvers. No CPLEX, ele mede a chamada a
`Model.solve()`; no HiGHS, a chamada a `solve()`. No GLPK, inclui o simplex e a busca inteira.
O registro guarda o tempo de parede, o tempo de CPU do processo e os horários UTC de
início e fim. Se a chamada continuar ativa cinco segundos após o teto, o supervisor
interrompe o processo e registra a falha em `supervisao/`. A margem permite o retorno
da chamada nativa. O corte dos resultados permanece em 10.800 s.

Em `analise/execucoes.csv`, `tempo_ate_alvo_s` marca a primeira melhoria que atingiu a
FO ótima dentro do prazo. `tempo_ate_prova_s` marca o término com certificado próprio
dentro do prazo. Para as execuções que esgotaram as três horas antes de atingir o ótimo,
consultar `censurado_ao_limite`, `melhor_fo_no_prazo`, `tempo_melhor_fo_no_prazo_s` e
`desvio_absoluto_alvo`. Uma falha de execução ou um instante desconhecido têm classificação
própria em `situacao_alvo`. A coluna `fo` e a tabela `referencias.csv` descrevem o resultado
final devolvido pelo solver, inclusive quando o retorno ultrapassa o teto. Se a grade
melhorou após o prazo, a FO anterior vem do evento cronometrado. O campo
`fo_no_prazo_confere_com_grade_final` indica quando a FO no prazo coincide com a da
grade final reavaliada.

A campanha complementar da Brisingr, na revisão `873fb76`, concluiu as 14 resoluções
com grades factíveis. O HiGHS atingiu e provou o ótimo em ALG_20261 e ALG_20262.
O GLPK atingiu a FO ótima em VIX_20232, VIX_20241, VIX_20252 e VIX_20262 e encerrou por
tempo nas doze execuções. Das oito execuções acima do alvo, três foram observadas até
10.800 s e cinco retornaram de 0,02 a 0,13 s antes desse corte. A
[tabela da dissertação](../Artigo_Dissertacao/tabelas/tempo_ate_otimo_milp_ufes.tex)
registra o tempo até a melhor FO, até o alvo, até a prova e até o retorno do solver.
A [Tabela 7 da versão SBPO preservada](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/milp_ufes_consolidado.tex)
reúne as 39 execuções da referência e as 14 da complementar. Cada par solver e instância
tem a melhor FO factível obtida e, quando houve certificado próprio, o tempo de otimização
até a prova. O CPLEX certificou as 13 instâncias na referência. O HiGHS certificou 11
na referência e as duas restantes na complementar. O GLPK encerrou todas as execuções
por tempo, inclusive as que igualaram o ótimo da referência.

### Referência e comparação de solvers

`--papel referencia` busca limites e certificados: pode declarar mais tempo, threads e
início MIP nos backends que os admitem. `--papel comparacao_solvers` identifica uma comparação
com modelo, fixações, pesos, início MIP, máquina, threads e limites iguais. A comparação
tripla usa uma thread e nenhum início MIP. Três sementes são piloto; no GLPK são repetições,
pois a semente não modifica a busca. Reservar a VIXNBK235659 sem MILP ou outras cargas
intensivas durante medições de metaheurísticas. Instalação e testes locais não confirmam
o ambiente da outra máquina.

A aba Resumo MILP traz solver e versão, status, motivo de parada, FO validada, limite inferior,
gaps, tempo do solver, tempo até a primeira e até a melhor solução, nós, tamanho do modelo e
parâmetros; a tabela das seis softs (peso, ocorrências, custo ponderado, % da FO e o que foi
infringido); e a evolução da incumbente.

```powershell
# Quatro de treino, três solvers, uma repetição, 30 min por execução:
.\.venv\Scripts\python.exe scripts/experimentos/milp_lote.py `
    --papel comparacao_solvers --solvers cplex highs glpk --tempo-max-s 1800 --threads 1
# Subconjunto, só HiGHS:
.\.venv\Scripts\python.exe scripts/experimentos/milp_lote.py --papel referencia `
    --solvers highs --instancias VIX_20232 VIX_20241 --tempo-max-s 1800 --threads 1
```

O lote tem padrão de 1.800 s, distinto dos 60 s diagnósticos de `milp.toml`; informar
`--tempo-max-s` e conferir o valor efetivo no registro. `--dir-inicios-mip` fornece a mesma
origem para os backends selecionados (CPLEX/HiGHS).
Cada execução roda em subprocesso próprio e a posição inicial dos solvers rotaciona a cada
semente. No modo de teste a saída fica em `.tmp/testes/ufes/milp/desempenho/atual/`, com
registros canônicos e manifesto. `--excel` acrescenta `excel/` e `comparacao_solvers.xlsx`,
com as abas Execuções, Pareamento, Resumo por instância e Protocolo. Falhas ficam em
`falhas.json`. `--preservar NOME` grava campanha em `outputs/ufes/milp/campanhas/` e exige código
commitado e referências citáveis. Instância sem inicial de produção usa uma referência de fixas
construída com semente 42 em `.tmp/testes/ufes/milp/referencias_lote/`, não citável. No
Pareamento, FOs ótimas comprovadas diferentes ou um limite acima da melhor FO geram alerta
de divergência. Há um par para cada combinação de solvers.

### Status e registros

Saídas em `outputs/ufes/milp/` (registros `execucao_cplex` anteriores, de
`outputs/ufes/cplex/`, continuam legíveis), com coleção SQLite; só incumbente completamente
factível tem grade. Registra solver, variáveis, restrições, nós, melhor FO, limite inferior,
gaps, motivo de parada, versões, parâmetros, pesos, eventos de melhoria, tempo do solver e
tempos de montagem, resolução e total. `pico_rss_processo_mb` é
pico do processo inteiro.

| Status | Interpretação |
|---|---|
| `otimo_comprovado` | Ótimo declarado e grade validada, às tolerâncias registradas |
| `otimo_por_tolerancia` | Término pelo gap; não é prova de gap zero |
| `factivel_sem_prova` | Grade válida sem prova de ótimo |
| `sem_solucao_encontrada` | Sem incumbente; não comprova inviabilidade |
| `inviavel_comprovado` | Inviabilidade explícita do modelo integral |
| `limite_licenca` | Runtime recusou o tamanho; FO, bound e gaps ausentes |
| `modelo_montado` | Só diagnóstico de montagem |

Tamanho dos modelos antes do pré-processamento do solver (todos acima do limite Community):

| Entrada | Variáveis | Restrições |
|---|---:|---:|
| Toy | 1.200 | 3.088 |
| ALG 2023/2 | 5.110 | 9.633 |
| ALG 2024/1 | 4.360 | 8.288 |
| VIX 2023/2 | 4.312 | 6.871 |
| VIX 2024/1 | 4.278 | 7.001 |

```powershell
# Dimensionamento, sem otimizar:
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py
# Mesmo dimensionamento, backend GLPK (sem otimizar):
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py --solver glpk
# Com licença completa, primeiro a Toy; depois o piloto dos três métodos:
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py --resolver --instancias toy_UFES --tempo-max-s 60 --seeds 7
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py --resolver --comparar --tempo-max-s 60 --seeds 7 11 19
```

O piloto roda processos sequenciais com uma thread e alterna a ordem ALNS/BRKGA; o teto comum
incide sobre a busca, e preparação e montagem são reportadas à parte. Não afirma igualdade de
tempo efetivo. Os testes (`tests/solver/test_cplex_ufes.py`) cobrem contas manuais, pesos
zero, fixações e enumeração completa de instância minúscula, nos três solvers; um solver
ausente pula só os próprios casos.

## Comparação científica, quando houver

Congelar código e protocolos; várias sementes, mesmo ambiente e limite de tempo; contabilizar
preparação, construção de iniciais, população e eventual início MIP; comparar factibilidade,
FO por componente, distribuição, curvas de melhoria e, no MILP, bound e gap. No ITC, manter
comp01 a comp07 para treino, comp08 a comp14 para validação e comp15 a comp21 só para a
avaliação final. O protocolo estatístico está em [experimentos](EXPERIMENTOS.md#avaliação-final).

## Sintonia e comparação do BRKGA

A infraestrutura comum atende BRKGA-UFES e BRKGA-ITC com targets separados por problema,
sem importar operadores ALNS. Os cinco parâmetros de sintonia são população, fração elite,
fração de mutantes, probabilidade de herança elite e tamanho da RCL. Os intervalos iniciais
estão na [ficha de parâmetros](espaco_de_busca.md); ainda precisam ser avaliados em piloto.
A ausência de incumbente factível é registrada separadamente, e não desaparece das estatísticas.

Planos, orçamento incluindo a população inicial, retomada e comparação seguem
[Campanhas comparáveis](EXPERIMENTOS.md#campanhas-comparáveis-de-alns-e-brkga).
No ITC, um plano declara `genes_por_aula`, `motor_brkga` e `decodificador_brkga`.
O perfil de uma chave usa `itc_chave_compartilhada_mrv_rcl_v2`. Uma comparação
com duas chaves usa `itc_duas_chaves_mrv_posicoes_rcl_v2` e `api_cpp`. A reprodução
de planos históricos usa a revisão que implementa a representação declarada.
Disponibilidade do executor não significa que a sintonia já foi realizada.
