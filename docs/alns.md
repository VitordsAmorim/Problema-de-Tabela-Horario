# ALNS no projeto Problema-de-Tabela-Horario

Documento consolidado do mecanismo de **Adaptive Large Neighborhood
Search** (ALNS) implementado no projeto. Serve como ponto único de
acompanhamento: arquitetura, parâmetros, modos de execução, saídas,
histórico de mudanças e referências cruzadas.

Documentos relacionados:

- [`docs/analises.md (seção Auditoria do ALNS)`](analises.md#auditoria-do-alns) — auditoria contra a
  literatura (estado anterior às correções; útil como baseline
  histórico).
- [`timetable/solver/alns.py`](../timetable/solver/alns.py) — código.
- [`timetable/solver/config.py`](../timetable/solver/config.py) —
  parâmetros (dict `PARAMETROS_ALNS`).
- [`config/experimento.toml`](../config/experimento.toml) — configuração da
  execução (variante/modo do ALNS, instâncias; sobreponível por args de CLI
  como `--alns-variante` e `--alns-modo`).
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

**16 destrutivos ativos** (variante `"proposto"`, antes `"atual"`), detalhados em
`docs/guias/catalogo_alns.xlsx` e
`docs/guias/destrutivos_artigo_vs_codigo.docx`:

1. `random_destroy` · 2. `worst_destroy` · 3. `worst_curso_destroy` ·
4. `related_destroy` · 5. `random_penalty_destroy` · 6. `random_period_destroy` ·
7. `room_day_destroy` · 8. `isolation_capacity_destroy` · 9. `spread_stability_destroy` ·
10. `curriculum_destroy` · 11. `teacher_destroy` · 12. `unassigned_focused_destroy` ·
13. `worst_turno_destroy` · 14. `janelas_professor_destroy` ·
15. `sobrecarga_professor_destroy` · 16. `optativas_turno_destroy`.

Itens 1–11 reproduzem Kiefer et al. (2017), §3.2; 12–16 são adaptações do projeto
(turnos e softs próprias). A família `worst_<soft>_destroy` (6 operadores) está
**desativada** (comentada em `DESTROY_OPS_DISPONIVEIS`) por redundância de propósito
com os dedicados; o `worst_curso_turno_destroy` foi **removido**. Cada destrutivo pode
ser ligado/desligado por `DESTROY_OPS_ATIVOS` (ver §3).

**11 reparos ativos.** Genéricos (escolhem a posição pela FO inteira / arrependimento /
2 estágios — os de arrependimento, ruído e 2 estágios vêm de Kiefer et al., 2017,
Algoritmos 4 e 5): `greedy_repair`, `best_insertion_repair`, `regret_repair`,
`greedy_noise_repair`, `regret_noise_repair`, `2stage_best_repair`,
`2stage_best_noise_repair`.

> **Nota (2026-07-15):** as variantes `2stage_mean_repair` e
> `2stage_mean_noise_repair` foram **removidas**. No artigo, best/mean diferem
> apenas na estimativa da penalidade de capacidade de sala — restrição *soft*
> no CB-CTT, mas **hard** no COMP-UFES; sem essa penalidade, o mean não tem
> contraparte teórica (a aproximação anterior, custo/η, não alterava nenhuma
> escolha). Na mesma data, o **estágio 2** dos 2-stage (troca de sala
> pós-inserção) foi **ativado** — estava inerte por bug. Motivos e impacto no
> oráculo de regressão: ver CHANGELOG.

**Soft-específicos** (subpacote [`timetable/solver/reparos/`](../timetable/solver/reparos/) —
reinserem cada aula na posição viável que minimiza UMA soft, desempate pela FO; espelho dos
destrutivos dedicados): `sobrecarga_professor_repair` (soft `sobrecarga_professor`),
`compactacao_curriculo_repair` (soft `compactacao_curriculo`),
`janelas_professor_repair` (soft `janelas_professor`, peso 50) e
`optativas_turno_repair` (soft `optativas_turno`, peso 100). Diferem dos genéricos por
terem objetivo dirigido a uma única soft (nenhum reparo genérico faz isso).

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

**Modo de seleção do operador** (`SELECAO_OPERADOR`):

> **Decisão de 2026-08-12 (padrão) + 2026-08-13 (escopo).** O default é
> **`"selecao_reativa"`**: é *o* mecanismo da versão-base da dissertação — o
> pseudocódigo aprovado com a orientação monta o laço do ALNS em torno dele, não
> como modo opcional. `"roleta_pesos"` e `"uniforme"` continuam implementados,
> mas a comparação entre os três está **adiada** e fora do escopo atual
> (inclusive do irace): ver [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md).

- **`"selecao_reativa"`** (**default — método da dissertação**): probabilidades no estilo do GRASP com α reativo
  (Prais & Ribeiro, 2000; adaptação de Souza, 2024), aplicadas à escolha dos
  operadores. Módulo: [`timetable/solver/selecao/selecao_reativa.py`](../timetable/solver/selecao/selecao_reativa.py).
  - O conjunto de candidatos `A` são os **operadores** — uma distribuição para
    destruição e outra para reparo (escolhidos separadamente por iteração).
  - Início uniforme: `Pᵢ = 1/n`. A cada `selecao_reativa_b` (B) iterações, recalcula
    a partir do desempenho do segmento:
    `Mᵢ = média da FO das soluções produzidas com o operador i`;
    `qᵢ = (1/Mᵢ)^δ` (Eq. 3.20) e `Pᵢ = qᵢ / Σⱼ qⱼ` (Eq. 3.19).
    Como é minimização, operador com FO média menor recebe `Pᵢ` maior.
  - **Warm-up:** enquanto houver operadores nunca escolhidos, força a seleção de
    um deles (sem reposição), garantindo ≥1 observação de cada antes de a
    preferência concentrar; depois, a escolha é 100% pelas probabilidades.
  - Operadores não usados num segmento recebem `Mᵢ` = média global do segmento
    (neutro), evitando probabilidade nula.
  - Parâmetros: `selecao_reativa_b` (B, default 100) e `selecao_reativa_delta`
    (δ, default 2.0).
- **`"roleta_pesos"`** (*tratamento de comparação — adiado*): roleta proporcional
  ao peso (esquema de pesos adaptativos do ALNS de **Ropke & Pisinger, 2006**;
  também usado no artigo SBPO 2024). Detalhes em §2.3 acima (atualização dos pesos).
- **`"uniforme"`** (*tratamento de comparação — adiado*): todos os operadores com
  a MESMA probabilidade (`rng.choice`). Os pesos continuam sendo atualizados; muda
  apenas o critério de ESCOLHA — seria o baseline do comparativo.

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
| `destroy_ops_ativos` | `None` | `None` = todos os 16 destrutivos; ou lista de nomes p/ subconjunto (constante `DESTROY_OPS_ATIVOS`) |
| `selecao_operador` | `"selecao_reativa"` | **default e método da dissertação**: `"selecao_reativa"` (probabilidades reativas). Alternativas adiadas: `"roleta_pesos"` (roleta por peso adaptativo, Ropke & Pisinger 2006) e `"uniforme"` (chance igual); constante `SELECAO_OPERADOR` |
| `selecao_reativa_b` | 100 | só no modo `"selecao_reativa"`: nº de iterações entre recálculos das probabilidades (B) |
| `selecao_reativa_delta` | 2.0 | só no modo `"selecao_reativa"`: expoente δ de `qᵢ=(1/Mᵢ)^δ` (agressividade) |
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
| `peso_minimo` | 0.0 | piso de peso por operador (0.0 = fiel ao artigo; operadores sem score decaem a ~0) |
| `max_iters_sem_melhoria` | 500 | parada por estagnação; `None` desliga |
| `tempo_max_s` | `None` | orçamento de tempo (s); `None` desliga |
| `worst_sample_size` | 12 | amostra de aulas avaliada no `worst_destroy` |
| `debug` | `False` | imprime progresso |
| `debug_intervalo` | 10 | a cada N iters quando debug=True |
| `checar_regras_de_dominio` | `True` | aplica regras extras de domínio no repair |

---

## 4. Como executar

### 4.1 Ligar o ALNS

Em [`config/experimento.toml`](../config/experimento.toml) (seção `[alns]`;
desde 2026-07-15 substitui as constantes do `cli.py`) ou por argumentos de CLI:

```toml
variante = "proposto"   # "proposto" (ALNS do projeto, 16 destrutivos; alias "atual") | "sbpo" | "ambos" | "nenhum"
modo     = "unico"      # "todos" | "focado" | "unico"
```

Em [`timetable/solver/config.py`](../timetable/solver/config.py) (constantes / dict `PARAMETROS_ALNS` — sobreponíveis pela tabela `[parametros.alns]` do TOML):

```python
DESTROY_OPS_ATIVOS = None         # None = todos os 16; ou lista de nomes p/ subconjunto
SELECAO_OPERADOR   = "selecao_reativa" # PADRÃO (método da dissertação)
                                       # alternativas adiadas: "roleta_pesos" (Ropke & Pisinger 2006) | "uniforme"
```

E rodar (todas as instâncias do TOML, ou uma só):

```bash
python -m timetable.cli
python -m timetable.cli data/instances/toy_UFES.ctt         # teste rápido
python -m timetable.cli --alns-variante proposto --alns-modo unico   # CLI sobrepõe o TOML
```

> **Atenção (mudança de comportamento, 2026-07-15):** o runner antigo omitia
> várias chaves de `PARAMETROS_ALNS` ao chamar `alns_search` (`reheat_*`,
> `usar_scores_kiefer`, `penalidade_adaptativa`, `destroy_limit_decrescente`,
> `normalizar_pesos_por_tempo`, `repair_*`) — elas rodavam com defaults
> `False`. Agora todas as chaves do dict são honradas; para reproduzir um run
> antigo, desligue essas chaves via `[parametros.alns]`.

Com a variante `"proposto"`, cada instância gera também
`outputs/analises/destrutivos/<instancia>__destrutivos.csv` com as métricas por
destrutivo: `chamadas, aceitos, melhorias, taxa_melhora_pct, ganho_fo_total,
ganho_fo_medio, peso_final`. O **espelho por reparo** é gravado em
`outputs/analises/reparos/<instancia>__reparos.csv` (mesmas colunas; uma linha
por reparo — genéricos e soft-específicos), permitindo comparar empiricamente os
dois grupos. Gerados por `timetable/experiments/destrutivos_stats.py` e
`timetable/experiments/reparos_stats.py`.

### 4.2 Modos de execução (`modo` no TOML / `--alns-modo`)

| Modo | Quantas rodadas ALNS por instância? | Quando usar |
|---|---|---|
| `"todos"` | `n_variantes × n_construtivos` (ex.: 12) | análise comparativa entre construtivos como semente do ALNS |
| `"focado"` | `n_variantes` (ex.: 3) | iteração rápida; quando o objetivo é só medir o ganho do ALNS na melhor solução por variante |
| `"unico"` | 1 (melhor par global) | **modo ativo** (`config/experimento.toml`): roda o ALNS só no melhor par `(variante × construtivo)` global da instância |

Critério de "melhor" nos modos focado/único (em ordem):
viabilidade (`hard_ok=True`) → menos `nao_alocadas` → menor `FO`.

### 4.3 Saídas atualizadas pelo ALNS

> **Nota (15/07/2026):** os exports em Excel de log/comparativo
> (`comparativo_instancias.xlsx`, `experimento.xlsx`,
> `comparativo_alns_metodos.xlsx`, `avaliacao_operadores.xlsx`,
> `alns_metricas*.xlsx`) foram **removidos** na limpeza de artefatos —
> eram saídas não consumidas. As saídas por execução do ALNS hoje são:

- `outputs/logs/runs/<inst>.json` — resumo da execução (FO, ganho,
  iterações, aceitos, melhorias do best, tempo, por variante × construtivo).
- `outputs/analises/destrutivos/<inst>__destrutivos.csv` e
  `outputs/analises/reparos/<inst>__reparos.csv` — eficiência por operador.
- `outputs/instancias/<inst>/pos_alns/01_horarios.xlsx` + PDFs — solução
  pós-ALNS para inspeção visual.

---

## 5. Histórico de mudanças

| Data | Mudança | Arquivo(s) | Motivo |
|---|---|---|---|
| ~11/05/2026 | Implementação inicial do ALNS clássico | `alns.py` | base do trabalho |
| 13/05/2026 | Auditoria contra Ropke & Pisinger 2006 | `docs/analises.md (seção Auditoria do ALNS)` | rastrear lacunas |
| 13/05/2026 | ALNS movido para dentro do loop `(variante × construtivo)` | `runner.py`, `comparativo_exporter.py` | rodar ALNS partindo de cada construtivo, expor métricas no Excel |
| 13/05/2026 | T₀ adaptativo (modo `"auto"`) | `alns.py`, `config.py` | escalar T₀ à magnitude da FO (recom. literatura) |
| 13/05/2026 | Critério híbrido de parada (`max_iters_sem_melhoria`, `tempo_max_s`) | `alns.py`, `config.py`, `runner.py` | evitar varrer iterações estéreis e dar limite de tempo |
| 13/05/2026 | Atualização adaptativa de pesos por segmentos | `alns.py`, `config.py` | conformidade com Ropke & Pisinger 2006 §5.5 |
| 13/05/2026 | Flag `ALNS_MODO` (`"todos"` / `"focado"`) | `cli.py`, `runner.py` | controlar custo da execução |
| ~30/06/2026 | Revisão dos 16 destrutivos vs. artigo + documentação (Excel/Word) | `alns_destroy_ops.py`, `docs/` | alinhar código ↔ artigo (reunião UFES) |
| ~30/06/2026 | `worst_curso_turno_destroy` removido; família `worst_<soft>` desativada | `alns_destroy_ops.py` | enxugar portfólio (redundância de propósito) |
| ~30/06/2026 | `random_period` documentado como (dia, horário); plano B (random) mantido conforme artigo | `alns_destroy_ops.py`, `docs/` | corrigir terminologia; evitar iterações vazias |
| ~30/06/2026 | `DESTROY_OPS_ATIVOS` (liga/desliga destrutivos) + CSV por instância | `config.py`, `alns.py`, `runner.py`, `destrutivos_stats.py` | avaliar eficiência por operador |
| ~30/06/2026 | `SELECAO_OPERADOR` (`"adaptativa"`/`"uniforme"`) | `config.py`, `alns.py`, `runner.py` | comparar roleta adaptativa vs. seleção uniforme |
| ~30/06/2026 | `ALNS_VARIANTE="atual"` ativada (SBPO inativa) | `cli.py` | passar a rodar a variante Kiefer com os 16 destrutivos |
| ~30/06/2026 | Só a variante de janelas `v3` (v1/v2 desativadas por flag) | `cli.py` | decisão com orientador: v3 como formulação padrão |
| ~01/07/2026 | Modo de seleção `"selecao_reativa"` (probabilidades reativas + warm-up) | `solver/selecao/selecao_reativa.py`, `alns.py`, `config.py`, `runner.py` | seleção de operadores estilo GRASP com α reativo (adaptação) |
| ~01/07/2026 | Renomeado modo de seleção `"adaptativa"` → `"roleta_pesos"` (ref. Ropke & Pisinger 2006) | `config.py`, `alns.py`, `runner.py`, `docs/` | nome mais descritivo + referência ao artigo |
| ~01/07/2026 | 2 reparos soft-específicos: `sobrecarga_professor_repair`, `compactacao_curriculo_repair` | `solver/reparos/`, `alns.py` | reparo dirigido a uma soft (nicho não coberto pelos reparos genéricos) |
| ~01/07/2026 | +2 reparos soft-específicos: `janelas_professor_repair` (soft `janelas_professor`, peso 50), `optativas_turno_repair` (soft `optativas_turno`, peso 100) → 13 reparos ativos | `solver/reparos/soft.py`, `solver/reparos/__init__.py`, `alns.py` | completar os reparos dirigidos das softs de maior peso ainda descobertas |
| ~01/07/2026 | CSV por reparo (`<instancia>__reparos.csv`, espelho do de destrutivos) | `experiments/reparos_stats.py`, `experiments/runner.py` | avaliar empiricamente reparos genéricos × soft-específicos |
| ~01/07/2026 | Planilha de avaliação/ranking de operadores (`avaliacao_operadores.xlsx`) | `experiments/avaliacao_operadores_xlsx.py` | consolidar os CSVs num ranking de eficiência (destrutivos e reparos) |
| ~01/07/2026 | Variante `"atual"` renomeada para `"proposto"` (com alias de compat.) | `cli.py`, `experiments/runner.py`, `utils/comparativo_alns_exporter.py`, `config.py`, docs | "atual" superdimensionava a fidelidade a Kiefer (a réplica fiel virou o `alns_kiefer` arquivado); "proposto" = ALNS do projeto |
| ~01/07/2026 | Contagens corrigidas (16 destrutivos / 13 reparos) e `CATALOGO_REPAIR` completado; linha do modo `"unico"` | `alns.py`, `config.py`, `alns_destroy_ops.py`, `alns_metrics_exporter.py`, `docs/alns.md` | alinhar comentários/catálogos ao portfólio atual |
| ~01/07/2026 | Análise de sensibilidade + subpacote `alns_kiefer` **arquivados** e desplugados | `legacy/analise_sensibilidade/` (de `scripts/` e `solver/alns_kiefer/`), `config.py`, `docs/analises.md (seção análise de sensibilidade)` | eliminar implementação paralela do código principal; retomar depois sobre o ALNS de produção |
| 15/07/2026 | **Limpeza de artefatos Excel**: removidos os xlsx não consumidos (`experimento.xlsx`, `comparativo_instancias.xlsx`, `comparativo_alns_metodos.xlsx`, `avaliacao_operadores.xlsx`, `alns_metricas*.xlsx`, `sensibilidade_alns.xlsx`, `comparativo_cpp_vs_python.xlsx`, resultados alpha) e o código gerador (`experiment_exporter.py`, `comparativo_exporter.py`, `comparativo_alns_exporter.py`, `alns_metrics_exporter.py`, `avaliacao_operadores_xlsx.py`, `gerar_xlsx_alns_metrics.py`, `sensibilidade_alns.py`) | `runner.py`, `cli.py`, `instance_readme.py`, `timetable/utils/`, `scripts/`, `legacy/` | diagnóstico mostrou que nenhum código lia esses xlsx; fontes canônicas: JSONs de `logs/runs/` e CSVs de operadores. Mantidos: `01_horarios.xlsx` (avaliação visual) e `catalogo_alns.xlsx` |

---

## 6. Pendências: onde elas ficam

**Este arquivo não tem mais backlog** (desde 2026-09-03). A lista "Próximos passos
(jul/2026)" que ficava aqui era o terceiro de quatro backlogs paralelos do repositório, e
tinha itens entregues havia semanas. Trabalho em aberto fica **só** em
[`PENDENCIAS.md`](PENDENCIAS.md); decisões, em [`decisoes.md`](decisoes.md); o histórico com o
porquê de cada mudança, no `CHANGELOG.md`.

**O que a lista de julho pedia e já foi entregue**, conferido contra o código em 2026-09-03:

| Item de julho | Onde está hoje |
|---|---|
| Operador `regret-k repair` (k=2,3) | Implementado e **sintonizado**: `repair_k_regret`, domínio inteiro (2, 8) no `parameters.txt` |
| Ruído no repair (noised greedy / noised regret) | Implementado e sintonizado: `repair_noise_insercao` (0,0 a 0,20) e `repair_noise_prioridade` (1 a 12) |
| Operador `Shaw/related destroy` | Implementado: `related_destroy`, na lista de 16 destrutivos de `alns_destroy_ops.py` |
| Novos reparos soft-específicos | `janelas_professor_repair` e `optativas_turno_repair` entregues em ~01/07 |
| CSV por reparo | `experiments/reparos_stats.py`, saída em `outputs/analises/reparos/` |
| Tuning por Plackett-Burman ou Latin Hypercube | **Superado pela sintonia por irace** (iterated racing), decidido em 25/08. O papel de triagem de fatores que aqueles desenhos teriam fica com o harness de sensibilidade (`scripts/sensibilidade_operadores.py`) |

**O que foi migrado para o `PENDENCIAS.md`**, com a ressalva de cada um registrada lá:
aleatorização de `k` por iteração entre `[k_min, k_max]` (hoje `k` é determinístico dado
`|s|`), restart ao best global após N iterações sem melhora, otimização do `deepcopy` por
backup preguiçoso, GRASP com α reativo no construtivo (`percentual_elite` reativo), e os dois
reparos soft-específicos restantes (`estabilidade_horario_repair`,
`estabilidade_sala_repair`).

**O que ficou estacionado, e por quê:**

- **Comparar os 3 modos de seleção** (`roleta_pesos`, `uniforme`, `selecao_reativa`): adiado
  em 2026-08-13, porque a versão-base roda só `selecao_reativa`. Protocolo completo
  preservado em [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md).
- **Zerar o `reward_reject` ou justificar o valor positivo** (hoje 0,5, contra 0 no
  canônico de Ropke e Pisinger): o parâmetro pertence ao esquema de pesos por recompensa
  $\sigma$, que é o modo `roleta_pesos`, **desligado na versão-base**. Enquanto a comparação
  entre modos estiver adiada, o valor não afeta nenhum resultado reportado. Retomar junto com
  o item acima, não antes.
- **Descontinuar o `unassigned_focused_destroy`** ("quase sempre cai no plano B"): não se
  decide por argumento. A triagem de sensibilidade mede a contribuição de cada operador e
  responde; item em `PENDENCIAS.md`.

> **Nota:** este arquivo estava truncado no meio da última linha da seção antiga ("Latin
> Hype"), o que sugere edição interrompida em algum momento. O conteúdo perdido, se havia
> algum além do nome do desenho experimental, não foi recuperado.
