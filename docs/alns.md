# ALNS no projeto Problema-de-Tabela-Horario

Documento consolidado do mecanismo de **Adaptive Large Neighborhood
Search** (ALNS) implementado no projeto. Serve como ponto único de
acompanhamento: arquitetura, parâmetros, modos de execução, saídas,
histórico de mudanças e referências cruzadas.

Documentos relacionados:

- [`docs/alns_auditoria.md`](alns_auditoria.md) — auditoria contra a
  literatura (estado anterior às correções; útil como baseline
  histórico).
- [`timetable/solver/alns.py`](../timetable/solver/alns.py) — código.
- [`timetable/solver/config.py`](../timetable/solver/config.py) —
  parâmetros (dict `PARAMETROS_ALNS`).
- [`timetable/cli.py`](../timetable/cli.py) — flags `EXECUTAR_ALNS` e
  `ALNS_MODO`.
- [`timetable/experiments/runner.py`](../timetable/experiments/runner.py)
  — orquestração `(variante × construtivo) → ALNS → comparativo`.

---

## 1. Visão geral

O ALNS é uma metaheurística de busca em vizinhança grande adaptativa
(Ropke & Pisinger, 2006). A cada iteração:

1. **Seleciona** um par destroy + repair por roleta ponderada nos
   pesos atuais dos operadores.
2. **Destroi** parcialmente a solução corrente (remove `k` aulas
   alocadas, ~18 % do total por padrão).
3. **Repara** a solução inserindo as aulas removidas (e eventuais
   aulas pendentes) respeitando todas as restrições hard.
4. **Aceita** ou **rejeita** a candidata pelo critério de *Simulated
   Annealing* (sempre aceita melhoras; aceita pioras com
   `p = exp(-Δ/T)`).
5. **Atualiza pesos** dos operadores conforme seu desempenho.
6. **Esfria** a temperatura geometricamente.

A FO penaliza adicionalmente aulas não alocadas com peso forte
(`penalidade_nao_alocada = 1000`), garantindo que soluções incompletas
sejam dominadas.

---

## 2. Arquitetura

```
        ┌──────────────────────────────────────────┐
        │           run_instance() (runner)         │
        │                                            │
        │  for variante in VARIANTES_JANELAS:        │
        │     ┌─ FASE 1 ──────────────────────────┐  │
        │     │ for construtivo in CONSTRUTIVOS: │  │
        │     │   constroi solucao              │  │
        │     │   buffer_variante[c] = pacote   │  │
        │     └─────────────────────────────────┘  │
        │                                            │
        │     ┌─ FASE 2 ──────────────────────────┐  │
        │     │ se ALNS ativado:                  │  │
        │     │   se modo=='todos':              │  │
        │     │     alns em CADA construtivo     │  │
        │     │   se modo=='focado':             │  │
        │     │     alns no MELHOR construtivo   │  │
        │     │     da variante                   │  │
        │     │ append linha do comparativo      │  │
        │     └─────────────────────────────────┘  │
        └──────────────────────────────────────────┘
```

### 2.1 Operadores

| Tipo | Operador | Descrição |
|---|---|---|
| destroy | `random_destroy` | remove `k` aulas alocadas uniformemente |
| destroy | `worst_destroy` | remove as `k` aulas que mais reduziriam a FO se removidas (amostragem de tamanho `worst_sample_size`) |
| destroy | `unassigned_focused_destroy` | remove aulas que bloqueiam alocação de aulas pendentes (heurística de "abrir espaço") |
| repair | `greedy_repair` | reinsere por MRV, pega o primeiro candidato viável |
| repair | `best_insertion_repair` | reinsere escolhendo a posição de menor FO incremental |

> ⚠ **Lacunas em relação à literatura clássica** (R&P 2006):
> ausência de `regret-k repair` e `Shaw/related destroy`. Listado em
> `alns_auditoria.md` §3 como prioridade média a alta — implementar
> em ciclo futuro.

### 2.2 Critério de aceitação (Simulated Annealing)

- Score acumula `f(s) + penalidade_nao_alocada × n_nao_alocadas`.
- Melhorou → aceita.
- Piorou (`Δ > 0`) → aceita com probabilidade `exp(-Δ / T)`.
- Temperatura cai geometricamente: `T ← max(T_min, T · taxa_resfriamento)`.

### 2.3 Adaptatividade dos pesos

Dois esquemas disponíveis, controlados por `tamanho_segmento`:

- **`tamanho_segmento = 0`** (legado, EMA por iteração):
  `w ← (1 − α) w + α · r_iter` a cada iteração.
- **`tamanho_segmento > 0`** (padrão R&P 2006, **default = 100**):
  acumular `π[op] += r_iter` e `θ[op] += 1` dentro do segmento;
  ao final do segmento, atualizar
  `w ← (1 − α) w + α · (π[op] / max(θ[op], 1))` e zerar π, θ.

### 2.4 Temperatura inicial

Dois modos, controlados por `temperatura_inicial_modo`:

- **`"fixo"`**: usa literalmente o valor `temperatura_inicial`.
- **`"auto"`** (default): calcula
  `T₀ = -fracao_piora_inicial × f(s₀) / ln(0.5)`
  (Kirkpatrick generalizado), garantindo que uma piora de
  `fracao_piora_inicial × f(s₀)` seja aceita com prob ≈ 0.5 no início
  da busca. Recomendado pela literatura porque calibra T₀ à magnitude
  observada da FO.

### 2.5 Critério de parada

Híbrido — **qualquer** um dispara o break:

- `iters` atingido (limite superior absoluto);
- `max_iters_sem_melhoria` iterações consecutivas sem melhorar o
  *best global* (estagnação);
- `tempo_max_s` decorrido desde o início (orçamento de tempo).

`None` em qualquer um desliga o critério correspondente.

---

## 3. Parâmetros — referência rápida

Editar em [`timetable/solver/config.py`](../timetable/solver/config.py)
no dict `PARAMETROS_ALNS`.

| Chave | Default atual | Função / faixa típica |
|---|---|---|
| `iters` | 1500 | limite superior de iterações; literatura usa 1k–100k |
| `fracao_destroy` | 0.18 | fração de aulas destruídas (0.10–0.40) |
| `minimo_destroy` | 3 | piso de aulas destruídas por iteração |
| `temperatura_inicial_modo` | `"auto"` | `"auto"` deriva T₀ da FO inicial; `"fixo"` usa literal |
| `temperatura_inicial` | 5.0 | usado apenas se modo `"fixo"` |
| `fracao_piora_inicial` | 0.05 | X em T₀_auto = −X·f₀/ln(0.5) |
| `taxa_resfriamento` | 0.97 | geométrica por iteração (0.95–0.999) |
| `temperatura_minima` | 0.05 | piso do resfriamento |
| `penalidade_nao_alocada` | 1000.0 | peso por aula fora da solução |
| `reaction_factor` | 0.20 | α na atualização adaptativa (R&P usa 0.1) |
| `tamanho_segmento` | 100 | 0 = EMA por iteração; >0 = R&P clássico |
| `reward_best` | 8.0 | σ₁ — melhorou o best global |
| `reward_improve` | 4.0 | σ₂ — melhorou a corrente |
| `reward_accept` | 1.5 | σ₃ — aceito sem melhoria |
| `reward_reject` | 0.5 | σ₄ — rejeitado (R&P canônico usa 0) |
| `peso_minimo` | 0.2 | piso de probabilidade por operador |
| `max_iters_sem_melhoria` | 500 | parada por estagnação; `None` desliga |
| `tempo_max_s` | `None` | orçamento de tempo (s); `None` desliga |
| `worst_sample_size` | 12 | amostra de aulas avaliada no `worst_destroy` |
| `debug` | `False` | imprime progresso |
| `debug_intervalo` | 10 | a cada N iters quando debug=True |
| `checar_regras_de_dominio` | `True` | aplica regras extras de domínio no repair |

---

## 4. Como executar

### 4.1 Ligar o ALNS

Em [`timetable/cli.py`](../timetable/cli.py):

```python
EXECUTAR_ALNS = True              # liga o ALNS
ALNS_MODO     = "todos"           # ou "focado"
```

E rodar:

```bash
python -m timetable.cli
```

### 4.2 Modos `ALNS_MODO`

| Modo | Quantas rodadas ALNS por instância? | Quando usar |
|---|---|---|
| `"todos"` | `n_variantes × n_construtivos` (ex.: 12) | análise comparativa entre construtivos como semente do ALNS |
| `"focado"` | `n_variantes` (ex.: 3) | iteração rápida; quando o objetivo é só medir o ganho do ALNS na melhor solução por variante |

Critério de "melhor" no modo focado (em ordem):
viabilidade (`hard_ok=True`) → menos `nao_alocadas` → menor `FO`.

### 4.3 Saídas atualizadas pelo ALNS

Por linha de `outputs/comparativo_instancias.xlsx`, aba **"Comparativo
Instancias"** (uma linha por `(instancia, variante, construtivo)`):

- `FO pos-ALNS` — FO após o ALNS aplicado àquele construtivo.
- `Ganho Abs ALNS` — `FO_inicial − FO_pos`.
- `Ganho % ALNS` — `(FO_inicial − FO_pos) / FO_inicial × 100`.
- `ALNS Iters` — iterações efetivamente executadas (pode ser < `iters`
  se um critério de parada antecipada disparou).
- `ALNS Aceitos` — movimentos aceitos (melhora + SA-accept).
- `ALNS MelhBest` — vezes em que o best global foi atualizado.
- `ALNS Tempo (s)` — duração da chamada do ALNS para aquele par.

Quando o ALNS não é executado para uma linha (modo `focado` ou
`EXECUTAR_ALNS=False`), essas colunas ficam **vazias**.

Por instância, o `outputs/instancias/<inst>/02_experimento.xlsx`
continua refletindo o ALNS apenas para o par
`(variante_ref × guloso_restricao_mrv_lcv)`, para preservar a
compatibilidade do schema existente (`solucao_alns`, `comparacao_metodos`,
etc.). Os demais pares contribuem apenas ao comparativo cross-instance.

---

## 5. Histórico de mudanças

| Data | Mudança | Arquivo(s) | Motivo |
|---|---|---|---|
| ~11/05/2026 | Implementação inicial do ALNS clássico | `alns.py` | base do trabalho |
| 13/05/2026 | Auditoria contra Ropke & Pisinger 2006 | `docs/alns_auditoria.md` | rastrear lacunas |
| 13/05/2026 | ALNS movido para dentro do loop `(variante × construtivo)` | `runner.py`, `comparativo_exporter.py` | rodar ALNS partindo de cada construtivo, expor métricas no Excel |
| 13/05/2026 | T₀ adaptativo (modo `"auto"`) | `alns.py`, `config.py` | escalar T₀ à magnitude da FO (recom. literatura) |
| 13/05/2026 | Critério híbrido de parada (`max_iters_sem_melhoria`, `tempo_max_s`) | `alns.py`, `config.py`, `runner.py` | evitar varrer iterações estéreis e dar limite de tempo |
| 13/05/2026 | Atualização adaptativa de pesos por segmentos | `alns.py`, `config.py` | conformidade com Ropke & Pisinger 2006 §5.5 |
| 13/05/2026 | Flag `ALNS_MODO` (`"todos"` / `"focado"`) | `cli.py`, `runner.py` | controlar custo da execução |

---

## 6. Pendências e próximos passos

Curto prazo (do `alns_auditoria.md` §5, prioridade média/baixa):

- [ ] Operador `regret-k repair` (k=2,3).
- [ ] Operador `Shaw/related destroy` (afinidade por professor/currículo/dia).
- [ ] Ruído no repair (noised greedy / noised regret).
- [ ] Aleatorização de `k` entre `[k_min, k_max]`.
- [ ] Mecanismo de *restart* ao best global após N iters sem melhora.
- [ ] Otimização do `deepcopy` (lazy backup).
- [ ] Zerar `reward_reject` ou justificar o valor positivo (canônico = 0).

Tuning de parâmetros (não implementado, ver `alns_auditoria.md` §6):

- [ ] Plackett-Burman / Latin Hypercube exploratório no notebook
  (passo zero).
- [ ] Calibração formal com **irace** (R) ou **Optuna (TPE)** (Python).
- [ ] Reportar IC 95 % sobre seeds para cada configuração.

---

## 7. Glossário rápido

- **FO**: Função Objetivo. Aqui é a soma ponderada de penalidades soft
  (janelas de professor, estabilidade de sala, etc.), mais a penalidade
  por aulas não alocadas no critério de aceitação.
- **best global**: melhor solução já vista durante toda a trajetória
  da busca. Restaurada ao fim do ALNS (substitui a corrente que pode
  ter sido degradada por SA-accepts).
- **σ₁/σ₂/σ₃/σ₄**: recompensas/penalidades nos pesos dos operadores
  (notação Ropke & Pisinger).
- **Segmento**: bloco de `tamanho_segmento` iterações em que os scores
  dos operadores acumulam antes de atualizar os pesos.
