# Análises pontuais do projeto

> Documento consolidado em 2026-07-15 a partir de arquivos separados (historico completo no git).

## Auditoria do ALNS

Análise crítica da implementação atual contra o padrão canônico do
*Adaptive Large Neighborhood Search* (ALNS) descrito em Ropke & Pisinger
(2006), Pisinger & Ropke (2007, 2010, 2019) e variantes para problemas
de horário acadêmico (Curriculum-Based Course Timetabling, CB-CTT).

> Escopo: avaliar **conformidade metodológica** e **justificativa dos
> parâmetros**, sinalizando lacunas em relação à literatura. Não inclui
> reescrita de código — apenas o diagnóstico.

---

### 1. Resumo executivo

A implementação atual cobre o **esqueleto canônico do ALNS** (destroy +
repair com seleção por roleta, aceitação por *Simulated Annealing* (SA) e
atualização adaptativa de pesos), porém apresenta **divergências relevantes**
em relação ao padrão Ropke & Pisinger (2006) que merecem ser revistas
antes de qualquer rodada experimental com peso de tese:

| # | Item | Status | Severidade |
|---|------|--------|-----------|
| 1 | Atualização de pesos por iteração (EMA) em vez de por *segmento* | divergente | **alta** |
| 2 | Recompensa positiva também em rejeição | divergente | média |
| 3 | Ausência de operador *regret-k* (repair) | lacuna | **alta** |
| 4 | Ausência de operador *Shaw/related removal* (destroy) | lacuna | média |
| 5 | Ausência de ruído ("noising") no repair | lacuna | média |
| 6 | T₀ fixo em valor absoluto, não calibrado pela escala da FO | divergente | **alta** |
| 7 | `k` de destruição determinístico (sem aleatorização entre k_min e k_max) | divergente | baixa |
| 8 | Sem mecanismo de *restart* / reinicialização ao melhor encontrado | lacuna | baixa |
| 9 | Sem busca local complementar pós-repair | lacuna | média |
| 10 | `iters = 200` é muito baixo para o regime típico de ALNS | divergente | **alta** |
| 11 | `deepcopy` integral da solução a cada iteração | desempenho | média |

Há ainda **pontos sólidos** que devem ser preservados:

- Penalidade explícita por aulas não alocadas no critério de aceitação,
  evitando que SA aceite trajetórias que sacrificam completude;
- Restauração do *best global* ao final (linha 1026-1030), evitando que
  oscilações SA contaminem o resultado reportado;
- Métricas por operador (uso, aceites, melhorias, peso final) integradas
  ao `OperatorMetricsCollector`, viabilizando análise post-mortem;
- Cache de violações *hard* e checagem opcional de regras de domínio,
  garantindo viabilidade em todo o trajeto.

---

### 2. Mapeamento ALNS canônico × implementação atual

#### 2.1 Loop principal

| Etapa canônica (Ropke & Pisinger 2006) | Local em `alns.py` | Conformidade |
|---|---|---|
| (1) Inicialização: T₀, pesos uniformes | linhas 712, 715-716 | ✅ |
| (2) Seleção por roleta ponderada (destroy + repair) | `_escolher_por_roleta` (l. 194) | ✅ |
| (3) Destroy sobre cópia da solução | l. 757-779 | ✅ |
| (4) Repair sobre a solução destruída | l. 782-794 | ✅ |
| (5) Critério de aceitação SA | l. 845-854 | ⚠ ver §3.4 |
| (6) Atualização dos pesos (por *segmento*) | l. 995-1006 | ❌ ver §3.1 |
| (7) Resfriamento da temperatura | l. 1009 | ✅ |
| (8) Restauração do best global ao fim | l. 1026-1030 | ✅ |

#### 2.2 Catálogo de operadores

| Operador na literatura | Implementado? | Comentário |
|---|---|---|
| Random destroy / removal | ✅ `_random_destroy` | OK |
| Worst destroy / worst removal | ✅ `_worst_destroy` (com amostragem) | amostra muito pequena (12) — ver §3.7 |
| **Shaw / related removal** | ❌ | **ausência relevante**; ver §3.3 |
| Cluster removal (por grupo) | ❌ | opcional |
| History-based removal | ❌ | opcional |
| Greedy insertion | ✅ `_repair_greedy` | OK |
| Best insertion | ✅ `_repair_best_insertion` | OK |
| **Regret-2, Regret-3, Regret-k insertion** | ❌ | **ausência relevante**; ver §3.2 |
| Noised greedy / noised regret | ❌ | recomendado na literatura para diversificação |

O operador `unassigned_focused_destroy` (l. 457-506) é uma adaptação do
projeto para problemas com aulas não alocadas — não é exatamente um dos
operadores canônicos do R&P, mas é defensável e útil aqui dado que o
construtivo pode terminar com aulas pendentes. Vale documentar essa
escolha na dissertação como contribuição metodológica menor.

---

### 3. Divergências em relação à literatura

#### 3.1 Atualização de pesos: EMA por iteração vs. segmentos

**Padrão canônico (R&P 2006, §5.5).** A busca é particionada em
*segmentos* de tamanho fixo (tipicamente 100 iterações). Dentro de cada
segmento, cada operador `i` acumula um *score* `π_i` (soma das
recompensas que recebeu) e um contador `θ_i` (vezes usado). Ao final do
segmento, o peso é atualizado por:

```
w_i^{s+1} = (1 - r) · w_i^{s} + r · (π_i / max(θ_i, 1))
```

e `π_i, θ_i` são zerados.

**Implementação atual (l. 995-1006).** O peso é atualizado **a cada
iteração**, diretamente com a recompensa da iteração:

```python
operador.peso = max(peso_minimo,
                    (1 - reaction_factor) * operador.peso
                    + reaction_factor * recompensa)
```

**Efeito prático.** Com `r = 0.20`, a meia-vida de uma recompensa é
≈ 3 iterações — o peso oscila muito mais do que a literatura prevê. Em
problemas pequenos (200 iterações), isso amplifica ruído. Em problemas
maiores, dificulta a interpretação experimental de qual operador "ganhou".

**Sugestão.** Migrar para segmentação clássica (sugerido: 100 iterações
por segmento), o que dá ~2 atualizações no regime atual de 200 iters
— já é um indício de que `iters` precisa subir junto (§3.6).

#### 3.2 Falta de operador *regret-k*

Repair guloso e *best insertion* são ambos míopes: o primeiro insere a
primeira aula viável encontrada, o segundo escolhe a inserção
localmente ótima. A literatura recomenda **regret-k**:

- Para cada aula pendente, calcule o custo da melhor inserção,
  da 2ª melhor, ..., da k-ésima melhor.
- O *regret* é a diferença entre as melhores opções: aulas com regret
  alto devem ser inseridas primeiro (pois adiá-las pode forçar uma
  inserção muito pior depois).

`regret-2` e `regret-3` são padrão na maioria dos ALNS de VRP e CTT
(ver Bartolini & Dunke 2014; Lü et al. 2010 para CB-CTT).

#### 3.3 Falta de *Shaw/related removal*

Shaw (1997) removal: remove aulas "relacionadas" entre si (mesma
disciplina/professor/currículo/janela temporal). A intuição é que
remover aulas inter-relacionadas abre espaço para reorganizações
estruturais que `random_destroy` não consegue induzir.

Para CB-CTT, "relacionado" pode usar:
- mesmo professor,
- mesmo currículo,
- mesmo período (mesma faixa de dia/horário),
- mesma sala-tipo.

#### 3.4 Temperatura inicial não-adaptativa

`temperatura_inicial = 5.0` é absoluto e não escala com a magnitude da
FO. A prática-padrão (Ropke & Pisinger 2006; Kirkpatrick et al. 1983
generalizado para SA) é definir T₀ tal que **uma piora de X% sobre a
solução inicial seja aceita com probabilidade 0.5**:

```
T₀ = -(X · f(s₀)) / ln(0.5)
```

Com `X = 0.05` (5% de piora aceita com prob 50%) e `f(s₀) = 30`
(magnitude típica observável):

```
T₀ ≈ -(0.05 × 30) / ln(0.5) ≈ 2.16
```

Para `f(s₀) = 100`: T₀ ≈ 7.21. Conclusão: o valor 5.0 *pode* estar
plausível para instâncias com FO em torno de 70-90, mas é **arbitrário**
no estado atual. Recomenda-se calcular T₀ dinamicamente a partir da FO
inicial do construtivo.

#### 3.5 Recompensa em rejeição

R&P 2006 (Tabela 1) usa `σ₁=33, σ₂=9, σ₃=13` e **nada** é somado ao
score em rejeição (i.e., σ₄ = 0). Aqui temos
`reward_reject = 0.5` (l. 637), um valor *positivo*. O efeito é
inflar pesos de operadores que falham repetidamente. Pode esconder
operadores ruins.

**Recomendação.** Ou zerar `reward_reject` (forma canônica), ou
adotar a forma "score só acumula em aceitação" (R&P) e usar o
`peso_minimo` como guarda-corpo contra zeragem.

#### 3.6 Número de iterações

A literatura típica em CB-CTT usa **milhares** de iterações ALNS
(Lü et al. 2010: 50k; Kostuch 2005: orçamento de tempo). `iters=200`
está mais para *prototype run* do que execução experimental publicável.

**Recomendação.** Adotar critério de parada **híbrido**:
- limite de iterações (e.g., 5.000) **ou**
- limite de iterações sem melhora do best global (e.g., 1.500) **ou**
- limite de tempo (e.g., 300 s para comparabilidade com a competição
  ITC-2007/2011).

#### 3.7 `worst_sample_size = 12`

A amostragem evita custo `O(N)` por iteração, mas 12 é uma fração
ínfima quando há centenas de aulas alocadas. Recomenda-se valor
proporcional, e.g., `min(64, max(12, N // 8))`.

#### 3.8 `deepcopy` da solução por iteração (l. 757)

Custo `O(N)` em memória e CPU. Para escalas maiores, considerar
*lazy backup*: salvar apenas as alocações afetadas pelo destroy e
revertê-las em caso de rejeição.

---

### 4. Tabela parâmetro-a-parâmetro

| Parâmetro | Valor atual | Faixa típica na literatura | Justificativa observada | Recomendação |
|---|---|---|---|---|
| `iters` | 200 | 1.000–100.000 (ALNS de CB-CTT roda em milhares) | baseline curto | subir para 5k+ ou usar critério híbrido |
| `fracao_destroy` | 0.18 | 0.10–0.40 | dentro da faixa | manter; calibrar via tuner |
| `minimo_destroy` | 3 | 2–5 | razoável | manter |
| `temperatura_inicial` | 5.0 | calibrar p/ aceitar 5–10% de piora c/ p ≈ 0.5 | arbitrário | derivar de `f(s₀)` |
| `taxa_resfriamento` | 0.97 | 0.99–0.9999 (lento), 0.95–0.99 (rápido) | dentro da faixa | manter; pareou bem com `iters` curto |
| `temperatura_minima` | 0.05 | depende da FO | absoluto | escalar com `f(s₀)` |
| `penalidade_nao_alocada` | 1000.0 | >> max(FO) p/ dominar | razoável | manter |
| `reaction_factor` | 0.20 | 0.1–0.3 (R&P usa 0.1) | dentro da faixa | manter |
| `reward_best / improve / accept / reject` | 8 / 4 / 1.5 / 0.5 | 33 / 13 / 9 / 0 (R&P) | aproximadamente proporcional, mas reject ≠ 0 | zerar reject ou justificar |
| `peso_minimo` | 0.2 | comum 0.05–0.2 | razoável | manter |
| `worst_sample_size` | 12 | proporcional a N | muito baixo | `min(64, max(12, N//8))` |

---

### 5. Recomendações priorizadas

**Prioridade alta** (antes de qualquer experimento "para tese"):

1. Aumentar `iters` para a escala da literatura **ou** introduzir
   critério de parada por estagnação/tempo.
2. Derivar T₀ a partir da FO inicial.
3. Migrar a atualização de pesos para o regime de *segmentos*.
4. Adicionar pelo menos um operador *regret-k* (sugiro `regret-2`).
5. Adicionar *Shaw/related removal* (afinidade por professor/currículo).

**Prioridade média:**

6. Zerar `reward_reject` (ou justificar metodologicamente o valor atual).
7. Aleatorizar `k` entre `[k_min, k_max]` por iteração.
8. Adicionar busca local barata pós-repair (e.g., swaps locais).
9. Aumentar `worst_sample_size` proporcionalmente.

**Prioridade baixa:**

10. Otimizar `deepcopy` (lazy backup).
11. Mecanismo de *restart* ao best global após N iterações sem melhora.
12. Operadores adicionais (cluster removal, history-based, noised greedy).

---

### 6. Métodos de tuning de parâmetros (sem implementação)

Para calibrar `PARAMETROS_ALNS` de modo metodologicamente defensável,
em ordem de adequação ao tipo de espaço e ao orçamento de tempo:

#### 6.1 Recomendado — irace (R)
- **Referência:** López-Ibáñez et al. (2016), *Operations Research Perspectives* 3.
- **Por quê:** padrão-ouro para configuração automática de
  metaheurísticas; baseia-se em *F-Race* (testes de Friedman para
  eliminar configurações ruins cedo). Statistical test built-in,
  amplamente usado em publicações de OR.
- **Insumos:** `parameters.txt` (definição do espaço), `scenario.txt`
  (orçamento, target runner, instâncias de treino), `target-runner.sh`
  (script Python que roda 1 instância com 1 configuração).
- **Custo:** ~1.000–10.000 execuções do solver com instâncias
  reduzidas/representativas.

#### 6.2 Alternativa Python — Optuna (TPE)
- **Referência:** Akiba et al. (2019), *KDD*.
- **Por quê:** otimização bayesiana com *Tree-structured Parzen
  Estimator*; nativo Python, integra trivialmente ao pipeline
  existente; suporta *pruning* (parar ensaios ruins cedo); painéis
  prontos via `optuna-dashboard`.
- **Custo:** centenas de ensaios; bom *trade-off* qualidade × esforço.

#### 6.3 Alternativa robusta para muitos parâmetros — SMAC3
- **Referência:** Lindauer et al. (2022), *JMLR* 23.
- **Por quê:** *Sequential Model-Based Algorithm Configuration*
  baseado em random forest. Maduro em ML/OR.
- **Custo:** comparável ao irace; curva de aprendizado maior.

#### 6.4 Análise de sensibilidade antes do tuning — DoE
- **Plackett-Burman / Fractional Factorial** (Montgomery, *Design and
  Analysis of Experiments*) para identificar **quais parâmetros importam**
  com poucas execuções, antes de tunar os relevantes.
- **ANOVA** sobre os resultados, com efeitos principais e interações de
  2ª ordem.
- **Custo:** ~12–32 execuções para 7–8 parâmetros (PB).
- **Recomendado** como passo zero — restringe o espaço para o tuner.

#### 6.5 Caminho mínimo viável (notebook exploratório)
- Latin Hypercube Sampling de 50–100 pontos no espaço de parâmetros.
- Rodar cada ponto em 3–5 instâncias com 3 seeds.
- Análise por regressão (random forest com feature importance) +
  parallel coordinates plot.
- Útil para "primeira passada" antes de irace/Optuna.

#### 6.6 Métricas de comparação
Reportar para cada configuração:
- FO best e média sobre seeds (com IC 95%);
- nº médio de iterações até best;
- tempo médio;
- fração de iterações em SA-accept;
- distribuição final de pesos por operador (revela quais foram úteis).

---

### 7. Bibliografia mínima

- Ropke, S.; Pisinger, D. (2006). *An Adaptive Large Neighborhood
  Search Heuristic for the Pickup and Delivery Problem with Time
  Windows.* Transportation Science 40(4): 455–472.
- Pisinger, D.; Ropke, S. (2007). *A general heuristic for vehicle
  routing problems.* Computers & OR 34: 2403–2435.
- Pisinger, D.; Ropke, S. (2019). *Large Neighborhood Search.* In:
  *Handbook of Metaheuristics*, 3rd ed., Springer.
- Shaw, P. (1997). *A new local search algorithm providing high
  quality solutions to vehicle routing problems.* Technical report,
  University of Strathclyde.
- Kirkpatrick, S.; Gelatt, C. D.; Vecchi, M. P. (1983). *Optimization
  by Simulated Annealing.* Science 220: 671–680.
- Lü, Z.; Hao, J.-K. (2010). *Adaptive Tabu Search for course
  timetabling.* European Journal of Operational Research 200:
  235–244. (referência forte para CB-CTT).
- López-Ibáñez, M. et al. (2016). *The irace package: Iterated racing
  for automatic algorithm configuration.* Operations Research
  Perspectives 3: 43–58.
- Akiba, T. et al. (2019). *Optuna: A Next-generation Hyperparameter
  Optimization Framework.* KDD '19.
- Lindauer, M. et al. (2022). *SMAC3: A Versatile Bayesian Optimization
  Package for Hyperparameter Configuration.* JMLR 23.
- Birattari, M. (2009). *Tuning Metaheuristics: A Machine Learning
  Perspective.* Springer (livro-base, especialmente para F-Race).
- Montgomery, D. C. (2017). *Design and Analysis of Experiments.* 9ª
  ed., Wiley (referência para DoE/ANOVA/Plackett-Burman).

## Conflito das instâncias VIX (aulas não-alocadas)

> Resumo do diagnóstico da inviabilidade estrutural de `VIX_20232` (4 aulas
> não-alocadas) e `VIX_20241` (6 não-alocadas). Complementa a nota do
> `CHANGELOG` ("Instâncias VIX — falhas estruturais de alocação").

### Método do diagnóstico

Para cada instância: parsing (`load_ctt`), expansão das aulas (`expandir_aulas`)
e construção dos domínios sob restrições fortes (`domain.dominios`); em seguida,
verificação de **conflitos entre as aulas-fixas** (RFt5) — pares de aulas fixadas
no mesmo horário que compartilham professor (choque de RFt2) ou sala (choque de
RFt3). Reproduzível a partir da raiz do projeto com o parser/domínio do próprio
código (nenhuma dependência do solver).

### Resultado: a inviabilidade está nos DADOS das aulas-fixas

O construtivo aciona a **explosão** uma vez por aula que não
cabe, mas obtém **0 sucessos** (profundidade ilimitada). O motivo: as aulas
envolvidas são **fixas** (RFt5) e estão pré-fixadas em **conflito direto** entre
si — não há como movê-las nem abrir espaço. O número de conflitos coincide
exatamente com o número de aulas não-alocadas observado na execução.

#### VIX_20232 — 4 não-alocadas (21 aulas fixas)

Quatro conflitos embutidos nas aulas-fixas:

| Tipo | Restrição | Recurso | Horário (dia, período) | Aulas fixadas em choque |
|---|---|---|---|---|
| Professor | RFt2 | DPTELE | (0, 2) | DAC, SEMB1 |
| Professor | RFt2 | DPTELE | (2, 0) | FISEX, AMSD |
| Sala | RFt3 | Sala201 | (1, 0) | ALGLIN, CELE2 |
| Sala | RFt3 | Sala201 | (3, 0) | ALGLIN, CELE2 |

→ 2 (professor) + 2 (sala) = **4 aulas impossíveis de coexistir** = as 4 não-alocadas.

#### VIX_20241 — 6 não-alocadas (35 aulas fixas)

Seis conflitos de professor embutidos nas aulas-fixas (as colisões de "sala" ali
são sobre aulas-fixas **sem sala definida** — a sala é atribuída livremente pelo
solver — portanto não são o gargalo; o gargalo binding é o professor):

| Restrição | Professor | Horário (dia, período) | Aulas fixadas em choque | Excesso |
|---|---|---|---|---|
| RFt2 | DPTMAT | (0, 1) | CALC1_EC, CALC4_EC | 1 |
| RFt2 | DPTMAT | (2, 1) | CALC1_EC, CALC4_EC | 1 |
| RFt2 | DPTELE | (3, 0) | PLAB, EB1, SREAL | 2 |
| RFt2 | DPTELE | (4, 0) | CLOG, SS | 1 |
| RFt2 | DPTELE | (1, 0) | EB1, SREAL | 1 |

→ **6 aulas de professor em excesso** = as 6 não-alocadas.

### Causa-raiz e observação de modelagem

Os "professores" em conflito são **placeholders de departamento** (DPTELE =
Elétrica, DPTMAT = Matemática), e não docentes individuais. Como o modelo aplica
RFt2 ("aulas do mesmo professor não podem sobrepor") a esse placeholder, **duas
disciplinas distintas de um mesmo departamento fixadas no mesmo horário** viram
um choque de professor — mesmo que, na realidade, sejam lecionadas por docentes
diferentes. Ou seja, parte da inviabilidade é um **artefato de modelagem**
(departamento tratado como um único professor), não necessariamente um erro de
horário real.

### Verificação: os choques são reais ou artefato de modelagem?

Não há no projeto nenhum arquivo que mapeie as disciplinas de departamento a
docentes individuais (o `data/` contém apenas os `.txt` das instâncias e as
soluções C++). A verificação foi feita sobre a própria instância, e o resultado
**separa os 10 choques em dois grupos**:

**(a) Choques de PROFESSOR = artefato de modelagem (8 dos 10).** Evidências:

- A instância **nomeia docentes individuais** para a maioria das disciplinas
  (ex.: ANDRE, BOERES, GIOVANNI, ROSANE, RODOLFO, ZAMBOM…). Os placeholders
  `DPTELE`/`DPTMAT`/`DPTFIS`/`DPSEST` são usados só para um **subconjunto** — ou
  seja, o departamento é uma abstração deliberada quando o docente não foi
  especificado.
- Cada placeholder "leciona" muitas aulas: **DPTELE = 11** (VIX_20232);
  **DPTMAT = 16** e **DPTELE = 15** (VIX_20241) — impossível para um único
  docente. Isso confirma quantitativamente que são **agregados de departamento**,
  não pessoas.
- As disciplinas em choque são **cursos distintos** sob o mesmo departamento
  (DAC×SEMB1, FISEX×AMSD, CALC1_EC×CALC4_EC…). Aplicar RFt2 (mesmo docente não
  sobrepõe) a elas trata o departamento inteiro como um professor só — o que
  quase certamente **não corresponde a um choque real** (o departamento tem vários
  docentes).

**(b) Choques de SALA = conflito genuíno de dados (2 dos 10, só VIX_20232).**
ALGLIN (DPTMAT) e CELE2 (DPTELE) — cursos de **departamentos diferentes** — estão
fixados na **mesma Sala201, no mesmo horário**, em dois dias. Isso é uma **dupla
reserva de sala real** (RFt3): independe de docente e não é artefato — é um erro
nos dados das aulas-fixas que precisa ser corrigido.

**Conclusão:** dos 10 choques, **8 são artefato de modelagem** (departamento
tratado como docente único) e **2 são erro de dado real** (sala 201 duplicada).
Ambos são corrigíveis; nenhum indica limitação do algoritmo.

### Saídas metodológicas (para a dissertação)

1. **Corrigir os dados das aulas-fixas** de VIX_20232/20241 (remover os choques
   de horário) — se forem erros de digitação/coleta.
2. **Refinar o modelo de professor:** não aplicar RFt2 entre disciplinas distintas
   que compartilham apenas um placeholder de departamento; usar o docente real
   quando houver, ou marcar o placeholder como "não-exclusivo".
3. **Relaxar RFt5 (aulas-fixas)** apenas para as aulas em conflito, permitindo ao
   solver reposicioná-las.
4. **Reportar como inviável** sob a formulação atual, com esta análise como
   justificativa — é um resultado legítimo (a explosão com profundidade
   ilimitada acionou N vezes e obteve 0 sucessos porque o conflito está nos dados).

Recomendação: seguir com (2) e/ou (1); ambas transformam VIX em instâncias
viáveis e removem um artefato que hoje mascara a qualidade do método nessas duas
instâncias.

### Resolução aplicada (~jul/2026)

Após confirmação com os professores, as duas correções foram aplicadas **nos
arquivos de instância** (`data/instances/VIX_20232.txt`, `VIX_20241.txt`).
Resultado: **ambas as VIX agora são viáveis** (VIX_20232: 65/65 aulas alocadas,
hard_ok=True; VIX_20241: 79/79, hard_ok=True). As instâncias ALG/toy **não têm
placeholders de departamento** e não foram tocadas.

**(1) Professores sintéticos (artefato de modelagem — os 8 choques de professor).**
Cada disciplina cujo professor era um placeholder de departamento recebeu um
docente **único e rastreável**, numerado por departamento e por instância:
`DPTMAT` → `DPTMAT_prof_01`, `DPTMAT_prof_02`, …; idem `DPTELE`, `DPTFIS`,
`DPTSTA`, `DPSEST`. Assim RFt2 (mesmo docente não sobrepõe) deixa de ligar
disciplinas distintas que só compartilhavam o rótulo do departamento. Alterado
apenas o campo de professor na seção `CURSOS:` (11 disciplinas em VIX_20232, 16
em VIX_20241; renomeação determinística, sequencial na ordem do arquivo).

**(2) Sala201 (erro de dado real — os 2 choques de sala, só VIX_20232).**
`ALGLIN` e `CELE2` estavam **fixadas na mesma Sala201, no mesmo horário** (dias 1
e 3, período 0). Removeu-se a **fixação de sala** dessas 4 entradas em
`AULAS_FIXAS:` (mantendo o horário fixo); o solver passa a escolher salas livres.
As demais fixações em Sala201 (FIS1, CALC2_EC, DAC), em horários distintos, foram
preservadas.

> Nota de reprodutibilidade: quem usar versões antigas dessas instâncias verá 4/6
> aulas não-alocadas — é o estado *pré-correção*. As instâncias corrigidas estão
> versionadas no repositório.

## Nota sobre a análise de sensibilidade do ALNS (a fazer)

> Lembrete metodológico. A análise de sensibilidade foi **arquivada** em
> `legacy/analise_sensibilidade/` (ver o README de lá) porque rodava sobre uma
> implementação paralela do ALNS. Esta nota registra **por que** vale retomá-la
> e **como** fazê-lo corretamente sobre o ALNS de produção.

### Por que fazer (importância)

Em nível de mestrado, não basta ter um portfólio de operadores e um conjunto de
*features* no ALNS: é preciso **evidência** de que cada peça contribui. A análise
de sensibilidade, por remoção um-a-um (leave-one-out), fornece exatamente isso e sustenta decisões de
projeto na dissertação:

- **Justifica o portfólio de operadores.** Mostrar a deterioração da FO ao
  remover cada um dos **16 destrutivos** e **11 reparos** evidencia quais operadores
  realmente importam — e dá base empírica para *manter*, *aposentar* ou destacar
  operadores (ex.: os reparos soft-específicos novos; o `unassigned_focused_destroy`,
  candidato a descontinuação).
- **Justifica as *features*.** Quantificar o impacto de ruído nos reparos, redução
  progressiva do `destroy_limit`, *reheats* de temperatura, aceitação de inviáveis e
  do modo de seleção adaptativo vs. uniforme mostra que o método está bem calibrado
  e não carrega complexidade inútil.
- **Alinha com a literatura.** Replica as Tabelas 10 e 11 de Kiefer et al. (2017),
  facilitando comparação direta com o artigo base.
- **Antecede o *tuning*.** É o passo natural antes de calibração formal (irace /
  Optuna): primeiro entender o que importa, depois otimizar os parâmetros do que importa.

### Como fazer (corretamente)

Rodar a sensibilidade **sobre o ALNS de produção** (`timetable/solver/alns.py`,
`alns_search`, com `PARAMETROS_ALNS` de `config.py`) — e **não** sobre a
implementação arquivada. Caso contrário, mede-se um algoritmo diferente do que
gera os resultados principais (inconsistência metodológica).

Protocolo sugerido:

- **Baseline:** ALNS completo (16 destrutivos + 11 reparos, seleção `selecao_reativa`).
- **Sensibilidade por operador (Tabela 10):** para cada operador, rodar com a lista
  sem ele (`DESTROY_OPS_ATIVOS` para destrutivos; análogo para reparos) e medir a
  deterioração da FO média.
- **Sensibilidade por feature (Tabela 11):** desligar uma por vez — ruído
  (excluir reparos `*_noise`), `destroy_limit` decrescente, *reheats*, aceitar
  inviáveis, e `SELECAO_OPERADOR="uniforme"`.
- **Estatística:** múltiplas seeds por variante, mesmo orçamento de tempo; reportar
  FO média (± IC 95%) e `deterioration_pct` vs. baseline; idealmente testes
  não-paramétricos entre variantes.
- **Instâncias:** as 5 do projeto (toy_UFES, ALG_20232/20241, VIX_20232/20241).

O ponto de partida de código (a portar) era
`legacy/analise_sensibilidade/sensibilidade_alns.py` — **apagado em 15/07/2026**
na limpeza de artefatos (recuperável no histórico do git). O README de
`legacy/analise_sensibilidade/` detalha o mapa de tradução dos
parâmetros/resultados do `alns_kiefer` para o `alns_search` de produção.

### Referência

Kiefer, A., Hartl, R. F., & Schnell, A. (2017). *Adaptive large neighborhood
search for the curriculum-based course timetabling problem.* Annals of Operations
Research, 252(2), 255–282. (Tabelas 10 e 11.)
