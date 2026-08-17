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
│   ├── train.txt                    ← instâncias do racing
│   └── test.txt                     ← instâncias de validação (nunca vistas)
├── PARAMETROS_IRACE.xlsx            ← catálogo dos parâmetros + orçamento
├── scenarios/
│   ├── alns_proposto/               ← ÚNICO CENÁRIO ATIVO
│   │   ├── parameters.txt           ← espaço de busca (18 parâmetros)
│   │   ├── scenario.txt             ← orçamento, racing, caminhos
│   │   ├── default.txt              ← config atual do projeto como candidata
│   │   └── forbidden.txt            ← combinações inválidas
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

```bash
# R + irace
R -e 'install.packages("irace", repos="https://cloud.r-project.org")'
irace --version
```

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

# 2. piloto curto: reduza maxExperiments para ~300 no scenario.txt e rode
bash tuning/irace/bin/run_irace.sh alns_proposto 30 4

# 3. campanha real (tempo_max_s=60 por rodada, 8 processos paralelos)
bash tuning/irace/bin/run_irace.sh alns_proposto 60 8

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

O passo 5 **não toca em `timetable/solver/config.py`**. Aquele arquivo guarda os
defaults de referência (inclusive os do artigo SBPO); sobrescrevê-lo apagaria a
linha de base e quebraria a rastreabilidade dos experimentos já rodados. A
camada de override por TOML já existe exatamente para este caso.

---

## 5. Decisões metodológicas embutidas (e que precisam ir para a dissertação)

**Treino ≠ teste.** `train.txt` tem ALG_20232, ALG_20241 e VIX_20232;
`test.txt` tem VIX_20241, ALG_20261 e CC_20262. Reportar desempenho no conjunto
de treino é *overfitting de parâmetros* e não passa em revisão.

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
`max_iters_sem_melhoria` não são sintonizados — são o *budget*, fixado via
`--tempo-max-s`. Sintonizá-los faria o irace simplesmente escolher "rodar mais".

**Construtivo fixo.** Toda rodada parte de `fo_gulosa_cpp`. O objeto da sintonia
é o ALNS; variar o construtivo confundiria os dois efeitos.

---

## 5b. Tamanho do espaço de busca

| Data | Parâmetros | `maxExperiments` | Parede @8 núcleos |
|---|---|---|---|
| versão inicial | 34 | 6.800 | 14,2 h |
| **atual (2026-08-12)** | **18** | **3.600** | **7,5 h** |

A redução veio de duas decisões registradas em
`docs/divergencias_codigo_vs_pseudocodigo.md`: o mecanismo de seleção saiu do
espaço (acima) e os 11 parâmetros dos pesos Ropke & Pisinger deixaram de ter
efeito na versão-base — só rodam com `selecao_operador="roleta_pesos"`.
Mantê-los seria sintonizar ruído: para qualquer valor, a FO sairia idêntica.

## 6. Limitações conhecidas — resolver antes da campanha final

1. **Poucas instâncias (3 de treino).** O `train.txt` repete cada instância 6×
   (o irace atribui uma seed diferente a cada ocorrência) para alimentar o
   racing, mas isso mede robustez a seed, não generalização entre instâncias.
   Saídas, em ordem de preferência:
   - gerar instâncias sintéticas/perturbadas a partir das reais (variar nº de
     turmas, salas, disponibilidade) — a base para isso já existe em
     `scripts/gerar_instancia_cc_20262.py`;
   - usar instâncias públicas **ITC-2007 / CB-CTT** (`comp01..comp21`, Udine),
     que o `parser_ctt` já lê, como treino, mantendo as da UFES só no teste.

2. **Custo computacional.** 18 parâmetros → ~3.600 experimentos pela regra dos
   200×. A 60 s cada, são ~60 h de CPU (~7,5 h de parede em 8 núcleos). Se
   precisar reduzir mais, o caminho é fixar os parâmetros que a análise de
   sensibilidade mostrar pouco sensíveis (ver `legacy/analise_sensibilidade/` e
   `docs/analises.md`) — não cortar o orçamento por experimento.

3. **`toy_UFES` está fora do treino.** Ele é resolvido trivialmente (FO ≈ 5),
   então favoreceria configurações agressivas que não escalam. Serve só para
   smoke test.

4. **`tempo_max_s` como orçamento torna o resultado dependente da máquina.**
   Registre o `manifesto.txt` (o `run_irace.sh` já grava host, commit e versões)
   e rode a campanha inteira no mesmo hardware. Alternativa mais robusta para
   reprodutibilidade: usar `iters` como orçamento em vez de tempo.

---

## 7. Adicionar ao `.gitignore`

Os resultados da campanha são artefatos pesados; versione apenas a configuração.

```gitignore
# ---------- irace ----------
outputs/tuning/
tuning/irace/**/*.Rdata
tuning/irace/**/*.stdout.log
```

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
