# Sintonia automática de parâmetros com irace

Campanha de *automatic algorithm configuration* do solver `alns_proposto`
usando **irace** (Iterated Racing, López-Ibáñez et al., 2016). O cenário do
`alns_sbpo` existe, mas está estacionado em `scenarios/_futuro/`.

> **Estado: esqueleto.** Nada do pacote `timetable/` foi modificado. Toda a
> integração acontece por leitura das portas públicas já existentes
> (`montar_contexto`, `construir_solucao`, `SOLVERS`).

---

## 1. Por que uma pasta nova (`tuning/`) e não `timetable/experiments/`

| Camada | O que é | Onde |
|---|---|---|
| `timetable/` | **biblioteca** — código importável, testado, versionado | pacote Python |
| `timetable/experiments/` | orquestração do pipeline *de produção* (roda instância → exporta artefatos) | pacote Python |
| `tuning/` | **campanha experimental externa** — R + configuração declarativa, roda *por cima* da biblioteca | fora do pacote |
| `outputs/tuning/` | resultados da campanha (`.Rdata`, logs, CSVs) | artefatos, não versionados |

A sintonia não é código da biblioteca: é um experimento que a consome. Colocá-la
em `timetable/` acoplaria o wheel a arquivos de R e a caminhos de instância, e
`pyproject.toml` já declara `packages = ["timetable"]` de propósito. `tuning/`
fica ao lado de `scripts/`, `notebooks/` e `legacy/` — o mesmo nível conceitual.

---

## 2. Estrutura

```
tuning/irace/
├── README.md                        ← este arquivo
├── target-runner                    ← wrapper chamado pelo irace (bash)
├── target_runner.py                 ← avalia 1 config × 1 instância × 1 seed
├── aplicar_config.py                ← melhor config → TOML de override
├── instances/
│   ├── train.txt                    ← instâncias do racing (2, temporal)
│   └── test.txt                     ← instâncias de validação (nunca vistas)
├── PARAMETROS_IRACE.xlsx            ← catálogo dos parâmetros + orçamento
├── scenarios/
│   ├── alns_proposto/               ← ÚNICO CENÁRIO ATIVO
│   │   ├── parameters.txt           ← espaço de busca (11 par.) + [global] + [forbidden]
│   │   ├── scenario.txt             ← orçamento, racing, caminhos
│   │   └── default.txt              ← config atual do projeto como candidata
│   ├── smoke_toy/                   ← validação do encanamento (só toy_UFES)
│   └── _futuro/                     ← cenários adiados (ver README de lá)
│       └── alns_sbpo/               ← estacionado em 12/08/2026, 14 parâmetros
└── bin/
    ├── run_irace.sh                 ← lança a campanha com manifesto/carimbo
    ├── smoke_test.py                ← valida o encanamento SEM precisar de R
    └── extrair_melhor.R             ← irace.Rdata → CSVs

outputs/tuning/irace/<cenario>/<AAAAMMDD_HHMMSS>/
├── manifesto.txt                    ← commit, python, irace, host, orçamento
├── irace.Rdata                      ← estado completo (fonte da verdade)
├── irace.stdout.log
├── melhores_configuracoes.csv
└── desempenho_teste.csv             ← o que vai para a tabela da dissertação
```

---

## 3. Como funciona a integração

```
irace (R)
  └─ target-runner  <config_id> <instance_id> <seed> <instancia> --switches...
       └─ target_runner.py
            ├─ montar_contexto(instancia)              # parsing → avaliador
            ├─ construir_solucao("fo_gulosa_cpp", ...)  # solução inicial (fixa)
            ├─ SOLVERS[solver](sol, ctx, params=..., rng=Random(seed))
            └─ print("<custo> <tempo_s>")
```

**Função de custo reportada ao irace:**

```
custo = FO_best + 1e6 × nao_alocadas          (hard violado → 1e12)
```

A penalidade externa (`1e6`) é maior que a interna do SA (`1000`) de propósito:
garante ordenação lexicográfica de fato — qualquer solução incompleta perde para
qualquer solução completa, independentemente da FO soft.

**Tradução de nomes:** o switch `--fracao-destroy` vira a chave `fracao_destroy`
do dict `PARAMETROS_ALNS`. Chave inexistente → erro imediato com a lista de
chaves válidas (mesma proteção anti-typo do `config/experimento.toml`).

---

## 4. Uso

### Pré-requisitos

Versões verificadas na máquina do experimento em 2026-08-26: **R 4.6.1** e
**irace 4.4.3**. Registre as duas no `manifesto.txt` de cada campanha.

No Windows, sem privilégio de administrador, instale numa biblioteca de usuário:

```powershell
# R no PATH (o instalador nao adiciona)
$env:Path += ";C:\Program Files\R\R-4.6.1\bin"

$lib = (Rscript -e "cat(normalizePath(Sys.getenv('R_LIBS_USER'), winslash='/', mustWork=FALSE))")
New-Item -ItemType Directory -Force -Path $lib | Out-Null
Rscript -e "install.packages('irace', repos='https://cloud.r-project.org', lib='$lib')"
Rscript -e "cat('irace', as.character(packageVersion('irace')), '| R', as.character(getRversion()), '\n')"
```

O executável `irace` **não** entra no PATH: ele fica em
`<biblioteca>/irace/bin/`, e no Windows aquela pasta pode não conter um `.exe`.
A via que funciona é chamar pela API do R:

```powershell
Rscript -e "library(irace); irace_cmdline('--scenario tuning/irace/scenarios/alns_proposto/scenario.txt --target-runner tuning/irace/target-runner.bat --check')"
```

**Rodar o `--check` na mão.** É preciso passar `--exec-dir` e `--log-file`, porque o
irace 4 resolve essas duas opções a partir da pasta do arquivo de cenário, e não do
diretório de trabalho (as opções de arquivo de parâmetros e de instâncias, sim, saem do
diretório de trabalho). O `run_irace.sh` já passa as duas; só a chamada manual precisa:

```powershell
Rscript -e "library(irace); irace_cmdline('--scenario tuning/irace/scenarios/alns_proposto/scenario.txt --target-runner tuning/irace/target-runner.bat --exec-dir outputs/tuning/irace/alns_proposto --log-file outputs/tuning/irace/alns_proposto/irace.Rdata --check')"
```

> **irace 4.x removeu duas opções de cenário** que este projeto usava:
> `forbiddenFile` e `digits`. As duas migraram para o arquivo de parâmetros,
> nas seções `[forbidden]` e `[global]`. A migração foi feita em 2026-08-26.
> Se você usar irace 3.x, o `parameters.txt` atual **não** vai funcionar: as
> seções entre colchetes não existem naquele formato.

### Windows — leia antes de rodar

O `target-runner` é um script bash com shebang, e o Windows **não sabe executar
isso**. Sintoma observado em 2026-08-13, rodando o smoke test pelo PowerShell:

```
FileNotFoundError: [WinError 2] O sistema não pode encontrar o arquivo especificado
```

Não era o `target-runner` que faltava — era o **`bash`**, que o script tentava
invocar. O irace esbarraria no mesmo limite ao chamar o wrapper.

Duas saídas, ambas suportadas:

**(a) Nativo, com `target-runner.bat`** (criado em 2026-08-13; mesmas variáveis
de ambiente e mesmo contrato do wrapper bash):

```powershell
# encanamento, sem R — detecta sozinho que não há bash e usa o .bat
python tuning/irace/bin/smoke_test.py --tempo-max-s 5 -n 5

# com o irace, apontando o target-runner nativo
irace --scenario tuning/irace/scenarios/smoke_toy/scenario.txt `
      --target-runner tuning/irace/target-runner.bat --check
```

O `smoke_test.py` aceita `--runner {auto,bash,bat,python}`. Em `auto` ele usa
bash se houver, senão o `.bat`, senão chama o `target_runner.py` direto. O modo
`python` serve para isolar defeito: se ele passa e o wrapper falha, o problema
está no wrapper, não no solver.

**(b) Git Bash ou WSL** — aí o `run_irace.sh` e o wrapper bash funcionam como no
Linux. Nesse caso, exporte o interpretador antes, porque o default é `python3` e
no Windows o executável da venv é `python` (`python3` costuma ser o *stub* da
Microsoft Store, que abre a loja em vez de rodar):

```bash
export TT_PYTHON=python
```

O `.bat` já usa `python` por padrão, então em (a) isso não é necessário.

### Passo a passo

```bash
# 0a. valida o encanamento SEM R: lê o parameters.txt real, sorteia
#     configurações respeitando as condições e chama o target-runner
python tuning/irace/bin/smoke_test.py --tempo-max-s 5 -n 5

# 0b. valida o cenário do lado do R (exige irace instalado)
bash tuning/irace/bin/run_irace.sh smoke_toy --check

# 0c. smoke test completo: campanha mínima só com toy_UFES (~3 min)
bash tuning/irace/bin/run_irace.sh smoke_toy 5 4

# 0d. valida o cenário real
bash tuning/irace/bin/run_irace.sh alns_proposto --check

# 1. teste manual de uma avaliação (deve imprimir "<custo> <tempo>")
TT_IRACE_TEMPO_MAX_S=10 bash tuning/irace/target-runner \
    1 1 42 data/instances/toy_UFES.ctt --fracao-destroy 0.2 --minimo-destroy 3

# 2. piloto curto (o orcamento e -Iters; 750 e o PISO com mu=20 e firstTest=10)
#    No bash o maxExperiments nao tem sobreposicao por linha de comando: use o .ps1
#    ou edite o scenario.txt e reverta depois.
bash tuning/irace/bin/run_irace.sh alns_proposto 600 6

# 3. campanha real: orcamento em ITERACOES desde 2026-09-01, nao em tempo.
#    O 2400 abaixo e o TETO DE SEGURANCA em segundos, nao o orcamento.
TT_IRACE_ITERS=200 bash tuning/irace/bin/run_irace.sh alns_proposto 2400 6

# 4. extrai resultados
Rscript tuning/irace/bin/extrair_melhor.R \
    outputs/tuning/irace/alns_proposto/<carimbo>/irace.Rdata

# 5. gera o TOML de override
python tuning/irace/aplicar_config.py \
    outputs/tuning/irace/alns_proposto/<carimbo>/melhores_configuracoes.csv \
    --solver alns_proposto \
    --saida config/experimento_tuned_alns_proposto.toml

# 6. roda o pipeline normal com a configuração sintonizada
python -m timetable.cli --config config/experimento_tuned_alns_proposto.toml
```

### Windows: use o launcher PowerShell

O `run_irace.sh` é bash e não roda no PowerShell. O equivalente é
`bin/run_irace.ps1`, criado em 2026-08-26, que faz o mesmo (execDir carimbado,
manifesto, variáveis de ambiente do target-runner) com quatro adaptações: `TT_PYTHON`
default `python`, wrapper `target-runner.bat`, irace chamado por
`Rscript -e "irace_cmdline(...)"` e `--log-file` recebendo só o nome do arquivo.

```powershell
.\tuning\irace\bin\run_irace.ps1 alns_proposto -Check                       # valida o encanamento
.\tuning\irace\bin\run_irace.ps1 alns_proposto -Iters 10 -MaxExperiments 750  # piloto (750 e o piso)
.\tuning\irace\bin\run_irace.ps1 alns_proposto -Parallel 6                    # campanha
.\tuning\irace\bin\run_irace.ps1 alns_proposto -Recuperar auto                # retoma a ultima
.\tuning\irace\bin\run_irace.ps1 alns_proposto -Verboso                       # sem filtro de saida
```

O manifesto gravado pelo launcher PowerShell traz, além do que o bash grava, o sistema
operacional e o número de CPUs lógicos. Desde 2026-09-01 o orçamento é contado em
**iterações**, e o tempo entra só como teto de segurança, mas o número de CPUs continua
importando: ele determina a parede e, com ela, quantos experimentos cabem no dia.

> **Atenção ao `-Parallel`.** Os dois launchers passam `--parallel` **sempre**, com default
> **4**, e no irace a linha de comando sobrepõe o `scenario.txt`, que declara `parallel = 6`.
> Sem `-Parallel 6` explícito a campanha roda com 4 processos. Defeito registrado no
> `docs/PENDENCIAS.md`, a resolver antes da campanha.

O passo 5 **não toca em `timetable/solver/config.py`**. Aquele arquivo guarda os
defaults de referência (inclusive os do artigo SBPO); sobrescrevê-lo apagaria a
linha de base e quebraria a rastreabilidade dos experimentos já rodados. A
camada de override por TOML já existe exatamente para este caso.

---

## 5. Decisões metodológicas embutidas (e que precisam ir para a dissertação)

**Treino ≠ teste, e a separação é temporal (revisto em 2026-08-25).** `train.txt`
tem **ALG_20232 e VIX_20232** (semestre 2023/2, um par por campus), cada uma
repetida 6× → 12 pares (instância, semente). `test.txt` tem **VIX_20241,
ALG_20241 e ALG_20261** (semestres posteriores); CC_20262 segue comentada
enquanto a instância estiver em construção. Sintonizar em 2023/2 e medir em
2024/1 e 2026/1 é uma afirmação de generalização mais forte, e mais fácil de
defender, do que um sorteio arbitrário de instâncias. Reportar desempenho no
conjunto de treino é *overfitting de parâmetros* e não passa em revisão.

**Default como candidata inicial.** Cada cenário injeta a configuração atual do
projeto via `configurationsFile`. Isso garante que o irace nunca entregue algo
pior que o default e produz de graça a comparação "default × sintonizado".

**Teste de Friedman, não t-test.** As instâncias têm escalas de FO muito
diferentes (ALG × VIX × CC); Friedman trabalha com postos e é o correto aqui.

**O mecanismo de seleção está FORA do espaço de busca.** Fixado em
`selecao_reativa` pelo `target-runner`. O irace sintoniza os *parâmetros* de um
algoritmo fixo; colocar o mecanismo no espaço faria o irace **escolher o
método** — e ele poderia devolver `roleta_pesos`, contradizendo o método
declarado na dissertação. Além disso, comparar métodos por irace é
metodologicamente incorreto: ele minimiza custo no **treino**, sem orçamento
igual por método, sem teste de significância e sem conjunto de teste. A
comparação entre esquemas de seleção será uma campanha própria — um cenário por
esquema, mesmo orçamento e mesmas instâncias, confronto final no teste.

**O baseline também precisa ser sintonizado — quando chegar a hora.** Comparar
"proposto sintonizado" contra "SBPO com os parâmetros do artigo original"
(calibrados para roteamento florestal) seria enviesado. O cenário `alns_sbpo`
existe para dar o comparativo justo, mas está **estacionado** em
`scenarios/_futuro/` até o pipeline do cenário principal estar validado. O
solver `timetable/solver/alns_sbpo.py` continua intacto e em produção — só a
campanha de sintonia dele foi adiada.

**Orçamento fica fora do espaço de busca.** `iters`, `tempo_max_s` e
`max_iters_sem_melhoria` não são sintonizados: são o *budget*, fixado por ambiente
(`TT_IRACE_ITERS`, `TT_IRACE_TEMPO_MAX_S`). Sintonizá-los faria o irace simplesmente escolher
"rodar mais". Desde 2026-09-01 a unidade é **iterações** (200 por avaliação desde 03/09), e o
tempo entra como teto de segurança (2400 s), não como orçamento: o tempo tornava o resultado
dependente da máquina e da carga.

**Construtivo fixo.** Toda rodada parte de `fo_gulosa_cpp`. O objeto da sintonia
é o ALNS; variar o construtivo confundiria os dois efeitos.

**Features declaradas desligadas não são grau de liberdade do tuning
(2026-08-25).** A versão-base declara desligadas as features adaptativas de
Kiefer et al. (2017) ausentes do pseudocódigo de referência: reheat, taxa de
resfriamento adaptativa, limite de destruição decrescente e penalidade
adaptativa. As duas primeiras já estavam fora do espaço; as duas últimas ainda
estavam dentro, o que permitia ao irace devolver uma configuração que **não
corresponde ao algoritmo descrito nos pseudocódigos A1/A2**. Os dois
interruptores passaram a ser fixados em 0 pelo `target-runner` e os 5 parâmetros
saíram do `parameters.txt` (`destroy_limit_decrescente`, `destroy_pct_inicial`,
`destroy_delta`, `penalidade_adaptativa`, `penalidade_alpha`). Reativar qualquer
uma delas exige reativá-la também no pseudocódigo e no texto.

---

## 5b. Tamanho do espaço de busca

| Data | Parâmetros | `maxExperiments` | Parede |
|---|---|---|---|
| versão inicial | 34 | 6.800 | 14,2 h @8 núcleos (estimada) |
| 2026-08-12 | 18 | 3.600 | 7,5 h @8 núcleos (estimada) |
| 2026-08-25 | 13 | 3.600 | 5,4 h @8 núcleos (estimada) |
| 2026-09-01 | 9 | 1.200 | 13,6 h medidas para 932 experimentos, campanha descartada |
| 2026-09-03 | 8 | 2.400 | ~73 h, calculadas sobre 316 s por avaliação medidos |
| **atual (2026-09-04)** | **9** | **2.400** | **~73 h**; `selecao_reativa_delta` voltou ao espaço |

As paredes das três primeiras linhas eram **estimativas** sobre um custo por avaliação que
nunca se confirmou. O custo real, medido no log da campanha de 01/09 com `parallel = 6` e
`iters = 100`, foi de 447, 426, 187 e 192 s por avaliação nas quatro iterações do racing,
média ponderada de **316 s**. A queda ao longo da campanha é explicada: a iteração 1 amostra
o espaço uniformemente, onde há configurações caras, e as seguintes concentram nas elites,
mais baratas.

A primeira redução veio de duas decisões registradas em
`docs/divergencias_codigo_vs_pseudocodigo.md`: o mecanismo de seleção saiu do
espaço (acima) e os 11 parâmetros dos pesos Ropke & Pisinger deixaram de ter
efeito na versão-base — só rodam com `selecao_operador="roleta_pesos"`.
Mantê-los seria sintonizar ruído: para qualquer valor, a FO sairia idêntica.

A segunda tirou os 5 parâmetros das duas features declaradas desligadas (ver a
seção 5). Como efeito colateral bem-vindo, `fracao_destroy` e
`penalidade_nao_alocada` deixaram de ser condicionais e passaram a ser
sintonizadas em **todas** as avaliações, o que aumenta a informação por
experimento. **Situação em 2026-09-03: nenhum parâmetro condicional.** Os dois do ramo da
temperatura inicial (`temperatura_inicial_modo` e `temperatura_inicial`) saíram do espaço em
01/09, e as 9 declarações são exercitadas em todas as avaliações.

> **`maxExperiments` está em 2.400 (2026-09-03).** Com os 9 parâmetros vigentes desde 04/09,
> são **267 experimentos por parâmetro**, acima dos 200 da regra de bolso pela primeira vez no
> projeto. Eram 300 enquanto o espaço tinha 8. A decisão de
> orçamento que estava aberta foi fechada: ver D1 e D2 em [`docs/decisoes.md`](../../docs/decisoes.md),
> com as revisões posteriores listadas lá. O piso do irace com `mu = 20` e `firstTest = 10` é
> 750, medido em 03/09; abaixo disso ele recusa a rodada.

## 6. Limitações conhecidas, a resolver antes da campanha final

1. **Poucas instâncias (2 de treino).** ⚠️ **LIMITAÇÃO ACEITA E DECLARADA**
   (decisão de 2026-08-26). O `train.txt` repete cada instância 6× (o irace atribui uma
   seed diferente a cada ocorrência) para alimentar o racing, mas isso mede robustez a
   **semente**, não generalização entre **instâncias**: seis repetições da `ALG_20232`
   continuam sendo a mesma grade. A limitação deve ser declarada na dissertação, junto
   com o que a compensa: a separação treino/teste é **temporal** (sintoniza em 2023/2,
   mede em 2024/1), o que já é uma afirmação de generalização, e é a que se
   sustenta com dado real. A `ALG_20261` (2026/1) **saiu** do conjunto de teste em
   2026-08-26, decisão D6, por inviabilidade medida.

   **Correção de 2026-09-03 sobre o que as 12 linhas significam.** As 12 linhas do
   `train.txt` **não** são o teto de blocos do racing: com `deterministic = FALSE` e
   `sampleInstances = TRUE` o irace **estende** a sequência (instância, semente) além do
   arquivo, e na campanha de 01/09 usou os IDs de instância 1 a 19. Quem fixa quantos blocos
   uma configuração recebe é o `mu`, não a contagem de linhas.

   As duas saídas descartadas, e por quê:
   - **ITC-2007 / CB-CTT (`comp01..comp21`, Udine).** ⚠️ **Correção de 2026-08-26:** a
     versão anterior deste texto afirmava que "o `parser_ctt` já lê" essas instâncias.
     **É falso.** O parser reconhece só as seções do formato COMP-UFES (`CURSOS:`,
     `SALAS:`, `LABS:`, `TURNOS:`, `CURRICULA:`, `AULAS_FIXAS:`, `INDISPONIBILIDADES:`,
     `PESOS:`); o CB-CTT usa `COURSES:`, `ROOMS:`, `CURRICULA:`,
     `UNAVAILABILITY_CONSTRAINTS:` e `END.`, e não tem laboratório, turno, aula fixa nem
     pesos por campus. Usá-las exigiria um conversor e, pior, uma decisão sobre qual
     conjunto de softs vale: as quatro do CB-CTT não são as seis do COMP-UFES.
   - **Instâncias sintéticas perturbadas.** Exigiria escrever um gerador paramétrico. O
     `scripts/gerar_instancia_cc_20262.py` constrói **uma** instância a partir de dados
     reais da UFES, não é um gerador.

   Contrapartida positiva do treino menor: menos pares por corrida significa que o
   orçamento de cada iteração cobre **mais configurações**.

2. **Custo computacional.** Situação em 2026-09-05: 9 parâmetros, `maxExperiments = 2400`,
   ou 267 experimentos por parâmetro. Sobre os **316 s por avaliação medidos** (não
   estimados), são ~211 h de CPU e **~73 h de parede** com 6 processos, das quais 69,1 h de
   racing e 4,3 h de teste. Três dias de máquina. Se precisar reduzir, o caminho é fixar os
   parâmetros que a análise de sensibilidade mostrar pouco sensíveis (ver
   `legacy/analise_sensibilidade/` e `docs/analises.md`), **não** cortar o orçamento por
   avaliação: o piloto de calibração de 03/09 mostrou que o racing só elimina quando a razão
   sinal/ruído é suficiente, e encurtar a avaliação piora essa razão.

3. **`toy_UFES` está fora do treino.** Ele é resolvido trivialmente (FO ≈ 5),
   então favoreceria configurações agressivas que não escalam. Serve só para
   smoke test.

3b. **`ALG_20261`: caracterizada e retirada (2026-08-26).** O item anterior pedia rodar os
   construtivos nela antes da campanha. Foi feito: a instância se mostrou **inviável**, com
   FO 1e12 em 3 sementes de 20 min, e saiu do conjunto de teste pela decisão D6. Voltar ao
   experimento depende de três perguntas à coordenação, listadas no `docs/PENDENCIAS.md`.

3c. **O conjunto de teste tem 2 instâncias** (`ALG_20241` e `VIX_20241`), depois da saída da
   `ALG_20261`. É pouco para um teste de Friedman no confronto final. Com o treino fixado em
   instâncias reais (item 1), o caminho honesto no confronto final é **reportar por
   instância**, com média, desvio, melhor, pior e gap sobre as sementes, sem afirmar
   significância global a partir de 2 blocos. Decisão D7.

4. **Unidade do orçamento: resolvido em 2026-09-01.** O item anterior apontava que
   `tempo_max_s` como orçamento torna o resultado dependente da máquina e da carga, e
   recomendava iterações. Foi adotado: o orçamento por avaliação é `TT_IRACE_ITERS` (200 desde
   03/09) e o tempo ficou como **teto de segurança** (2400 s). Continua valendo registrar o
   `manifesto.txt` e rodar a campanha inteira no mesmo hardware.

   **Contrapartida declarada:** orçamento em iterações **não** iguala trabalho. Medido em
   02/09, com a mesma semente e 100 iterações na `VIX_20232`, o custo por avaliação vai de
   13 s (canto frio) a 168 s (canto quente), um fator de 13. O racing compara qualidade sob
   iterações iguais, e configurações caras não pagam por isso. A unidade ideal seria o número
   de avaliações da função objetivo, o que exigiria um contador em
   `timetable/evaluation/avaliador.py`; está listado como trabalho futuro no
   `docs/PENDENCIAS.md`.

5. **Se o teto de segurança cortar avaliações, a campanha não é comparável.** O
   `target_runner` grava uma linha no `avisos_orcamento.log` do execDir sempre que uma
   avaliação bate o teto antes de completar as iterações. Na campanha de 01/09, com teto de
   600 s, foram 31 linhas, 2,6% das avaliações, com mediana de 55 de 100 iterações. O teto
   subiu para 2400 s em 03/09, o que dá 3,9x a média medida por avaliação, mas **conferir o
   arquivo ao fim da campanha é obrigatório**: qualquer linha significa orçamento desigual
   entre avaliações.

---

## 7. O que fica fora do controle de versão (feito em 2026-09-03)

Os resultados da campanha são artefatos pesados: em 03/09 a pasta tinha 7,7 MB em 222
arquivos, 6 MB deles só de pilotos. A regra já está no `.gitignore` da raiz (linha 73):

```gitignore
outputs/tuning/
config/experimento_tuned_*.toml
```

O TOML gerado pelo `aplicar_config.py` também ficou fora, e por um motivo que não é peso: ele
carrega o orçamento e a lista de instâncias **daquela** campanha, e versionar um TOML de
campanha antiga é a forma mais fácil de rodar a avaliação final com a configuração errada.
Regenerar após cada campanha. Os dois `.gitkeep` que dão o esqueleto de
`outputs/tuning/irace/` continuam rastreados, porque ignore não desrastreia arquivo que já
está no índice.

Já `tuning/irace/scenarios/`, `tuning/irace/instances/` e os scripts **devem**
ser versionados — são eles que tornam a campanha reproduzível.

---

## Referências

- López-Ibáñez, M.; Dubois-Lacoste, J.; Pérez Cáceres, L.; Stützle, T.;
  Birattari, M. (2016). *The irace package: Iterated racing for automatic
  algorithm configuration*. **Operations Research Perspectives**, 3, 43–58.
- Birattari, M.; Yuan, Z.; Balaprakash, P.; Stützle, T. (2010). *F-Race and
  Iterated F-Race: An Overview*. In: Experimental Methods for the Analysis of
  Optimization Algorithms. Springer.
- Manual: <https://mlopez-ibanez.github.io/irace/>
