# Métodos de comparação: BRKGA e CPLEX

Dois métodos implementados para comparar com o ALNS. Nenhum foi sintonizado ou usado em
avaliação científica; implementação correta não implica competitividade. A CLI seleciona
problema e método de forma independente: o padrão continua UFES com ALNS.
Preparar ambiente e terminal pelo [guia principal de execução](EXECUCAO_WINDOWS.md).
Pastas, consulta e exportação seguem o [guia de armazenamento](../outputs/README.md).

| Método | Problemas | Seleção | Configuração |
|---|---|---|---|
| BRKGA clássico | UFES e ITC | `--metodo brkga` | `config/ufes/brkga.toml`, `config/itc2007/cb_ctt/brkga.toml` |
| MILP via DOcplex | Só UFES | `--problema ufes --metodo cplex` | `config/ufes/cplex.toml` |

## BRKGA

Motor clássico de uma população, sem busca local, múltiplas populações, path relinking ou
hibridização.

| Módulo em `timetable/` | Responsabilidade |
|---|---|
| `solver/brkga/motor.py` | População, classificação, elitismo, cruzamento, mutantes, orçamento |
| `solver/brkga/ufes.py` | Decodificação com domínios e avaliação canônicos UFES |
| `solver/brkga/itc2007.py` | Decodificação com domínio e custos CB-CTT/UD2 |
| `problems/itc2007/cb_ctt/operacoes.py` | Ocupação, domínios e deltas de inserção ITC |
| `experiments/brkga.py`, `brkga_cli.py`, `brkga_registros.py` | Execução, procedência e registro na coleção SQLite |

Reutiliza avaliador, domínios, operações de solução e persistência de cada problema; não
reutiliza seleção reativa, SA, destrutivos ou reparos do ALNS.

Diferenças de modelo que os decodificadores respeitam:

| Aspecto | UFES | ITC-2007 CB-CTT/UD2 |
|---|---|---|
| Capacidade da sala | Hard; sala insuficiente não entra no domínio | Soft, peso 1 por aluno excedente por aula |
| Mínimo de dias | Apenas metadado | Soft, peso 5 por dia faltante por disciplina |
| Professor | Elegibilidade; docente da referência para fixas | Dado pela disciplina |
| Turnos, tipo de recurso e fixações | Hard | Ausentes |
| Compactação curricular | Componente UFES | Peso 2 por aula isolada por currículo |
| Estabilidade de sala | Peso UFES | Peso 1 por sala adicional por disciplina |
| Outras softs | Estabilidade de horário, janelas, sobrecarga, optativas | Ausentes |

**Cromossomo.** $2n$ chaves reais em $[0,1)$ para $n$ aulas, em ordem estável por
identificador: o primeiro bloco dá prioridades; o segundo escolhe a posição na lista restrita
de candidatos (RCL, tamanho inicial 3) da mesma aula. Empates por identificador e horário,
sem sorteio na decodificação. O ITC escolhe a disciplina mais restrita (folga de períodos,
grau de conflito, prioridade) e considera todas as salas livres; a RCL tem as inserções de
menor delta UD2. A UFES prioriza fixas e menor domínio, com RCL pelo avaliador incremental.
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
# ITC não exige inicial:
.\.venv\Scripts\python.exe -m timetable.cli --problema itc --metodo brkga `
    data/instances/itc2007/cb_ctt/comp01.ctt --seed 7 --populacao 12 --geracoes 5
# UFES com aulas fixas exige referência compatível:
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo brkga `
    data/instances/ufes/toy_UFES.ctt --seed 7 --populacao 12 --geracoes 5 `
    --referencia-fixas outputs/ufes/solucoes_construtivas/testes/atual/iniciais/toy_UFES/melhor.json `
    --seed-referencia 42 --excel
```

A referência é validada e mantida: período e professor das fixas vêm dela, sala explícita é
obrigatória, sala não explícita pode mudar no domínio. Ela não vira indivíduo da população.
`--excel` (só UFES) grava `BRKGA_<instancia>.xlsx` com a melhor factível; `--dir-excel`
escolhe outra pasta. `--criterio-parada tempo --tempo-max-s 60` roda até o limite de tempo;
com critério `geracoes`, o tempo é teto de segurança e atingi-lo registra orçamento
incompleto e retorna falha. Ctrl+C conserva a melhor factível validada.

**Registros.** Testes em `outputs/<ufes|itc>/brkga/testes/atual/`. `--preservar NOME`
exige revisão commitada; campanhas preservadas usam `finalidade=piloto` por padrão
(`--finalidade avaliacao_final` é explícito). A coleção guarda configurações, resultados,
componentes e grade mínima por execução factível; `--perfil-saida diagnostico` acrescenta
trajetória por geração e melhor cromossomo. Gerações e avaliações têm campos próprios, não
são iterações ALNS. `scripts/experimentos/brkga_piloto.py` é piloto de integração (Toy e
comp01/02, sementes 7/11/19), sem equivalência de tempo nem conclusão de superioridade.

## CPLEX UFES

MILP próprio, sem alterar ALNS, BRKGA nem as regras UFES. **Resolver a Toy completa e as
instâncias reais depende de runtime acadêmico ou comercial**: a distribuição Community
instalada recusa modelos acima de 1.000 variáveis ou 1.000 restrições (erro 1016). Limite
de licença não justifica relaxar restrições, remover aulas ou mudar a FO.

**Instalação**, na `.venv` da raiz, depois do lock principal:

```powershell
.\.venv\Scripts\python.exe -m pip install -r config/ufes/requirements-cplex-lock.txt
```

Versões verificadas: DOcplex 2.32.264, pacote cplex 22.1.2.1, runtime nativo 22.1.2.0. O
registro de ambiente identifica essas versões e o hash do lock opcional. ALNS e BRKGA não
dependem da extensão. Para um runtime licenciado, ver as
[edições IBM](https://www.ibm.com/products/ilog-cplex-optimization-studio/pricing) e a
[configuração DOcplex](https://ibmdecisionoptimization.github.io/docplex-doc/getting_started.html);
reinstalar o lock Community depois pode desfazer essa configuração.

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

### Execução

A inicial de produção Toy corresponde à entrada preservada em
`tests/fixtures/regressao_toy_740/`; a Toy de `data/instances/ufes/` tem outros bytes.

```powershell
$instancia = "tests/fixtures/regressao_toy_740/toy_UFES.ctt"
$referencia = "outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json"
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo cplex `
    $instancia --referencia-fixas $referencia --seed-referencia 42 --montar-apenas
# Exige runtime sem a restrição da Community:
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo cplex `
    $instancia --referencia-fixas $referencia --seed-referencia 42 `
    --tempo-max-s 60 --threads 1 --seed 7
```

`--referencia-fixas` não é início MIP; `--inicio-mip CAMINHO` aceita explicitamente uma
inicial ou registro ALNS/BRKGA/CPLEX validado e registra sua procedência e custo de origem.
`config/ufes/cplex.toml` define tempo, threads, semente, gaps e teto de memória da árvore
(não limita a memória do processo). `--diagnostico` exporta LP/MPS e log. `--preservar NOME`
exige revisão commitada; `--montar-apenas` não combina com `--preservar`.

### Status e registros

Saídas em `outputs/ufes/cplex/`, com coleção SQLite; só incumbente completamente factível tem
grade. Registra variáveis, restrições, nós, melhor FO, limite inferior, gaps, motivo de parada,
versões, parâmetros, pesos e tempos de montagem, resolução e total. `pico_rss_processo_mb` é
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

Tamanho dos modelos (19/09/2026, montagem sem otimização; todas recusadas pela Community):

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
# Com licença completa, primeiro a Toy; depois o piloto dos três métodos:
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py --resolver --instancias toy_UFES --tempo-max-s 60 --seeds 7
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py --resolver --comparar --tempo-max-s 60 --seeds 7 11 19
```

O piloto roda processos sequenciais com uma thread e alterna a ordem ALNS/BRKGA; o teto comum
incide sobre a busca, e preparação e montagem são reportadas à parte. Não afirma igualdade de
tempo efetivo. Os testes (`tests/solver/test_cplex_ufes.py`) cobrem contas manuais, pesos
zero, fixações e enumeração completa de instância minúscula; sem a extensão, são pulados.

## Comparação científica, quando houver

Congelar código e protocolos; várias sementes, mesmo ambiente e limite de tempo; contabilizar
preparação, construção de iniciais, população e eventual início MIP; comparar factibilidade,
FO por componente, distribuição, curvas de melhoria e, no CPLEX, bound e gap. No ITC, manter
comp01 a comp07 para treino, comp08 a comp14 para validação e comp15 a comp21 só para a
avaliação final. O protocolo estatístico está em [experimentos](EXPERIMENTOS.md#avaliação-final).

## Sintonia e comparação do BRKGA

A infraestrutura comum atende BRKGA-UFES e BRKGA-ITC com targets separados por problema,
sem importar operadores ALNS. Os cinco parâmetros de sintonia são população, fração elite,
fração de mutantes, probabilidade de herança elite e tamanho da RCL. Os intervalos iniciais
estão na [ficha de parâmetros](espaco_de_busca.md); ainda precisam ser avaliados em piloto.
A ausência de incumbente factível é registrada separadamente, e não desaparece das estatísticas.

Planos, orçamento incluindo a população inicial, retomada e comparação seguem
[Campanhas comparáveis](EXPERIMENTOS.md#campanhas-comparaveis-de-alns-e-brkga).
Disponibilidade do executor não significa que a sintonia já foi realizada.
