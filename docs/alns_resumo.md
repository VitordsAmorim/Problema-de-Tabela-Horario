# ALNS — Resumo da Implementação e Parâmetros

> Documento de referência rápida sobre o **Adaptive Large Neighborhood
> Search** (ALNS) usado neste projeto. O foco é explicar a *lógica* do
> algoritmo e *justificar* cada parâmetro definido em
> `timetable/solver/config.py`.
>
> Para a auditoria crítica detalhada (lacunas vs. R&P 2006, recomendações
> de melhoria e tuning), ver `docs/alns_auditoria.md`.

---

## 1. O que é o ALNS

O ALNS (Ropke & Pisinger, 2006) é uma metaheurística baseada em
*destruição parcial e reconstrução* da solução, com duas características
centrais:

1. **Múltiplos pares de operadores `destroy` e `repair`** atuam sobre a
   solução corrente. A cada iteração escolhe-se *um* par por roleta
   ponderada.
2. **Os pesos da roleta são adaptados** ao longo da busca conforme o
   desempenho dos operadores: quem encontra boas soluções é escolhido
   com mais frequência (daí o "*Adaptive*").

Ele se diferencia de uma busca local clássica (Tabu/SA) por trabalhar
em vizinhanças **grandes** — destrói várias aulas de uma vez — e por
aceitar soluções piores via um critério de Simulated Annealing.

## 2. Fluxo de uma iteração

```
loop iters:
    1. seleciona destroy_i e repair_j por roleta (pesos atuais)
    2. sol_candidata = destroy_i(copia de sol)
    3. sol_candidata = repair_j(sol_candidata)        # respeita hard
    4. avalia(sol_candidata)  →  score (FO + penalidade_nao_alocada)
    5. critério SA:
         aceita sempre se melhorou
         aceita c/ prob exp(-Δ/T) se piorou
    6. atualiza pesos dos operadores conforme o resultado
    7. T ← max(T_min, T × taxa_resfriamento)
fim
restaura best global
```

## 3. Operadores implementados (`timetable/solver/alns.py`)

### Destroy

| Nome | Função | Quando ajuda |
|------|--------|--------------|
| `random_destroy` | Remove `k` aulas alocadas, escolhidas uniformemente | Diversificação pura; baseline |
| `worst_destroy` | Avalia o impacto de remover cada aula (amostra) e remove as mais "caras" para a FO | Intensificação: desfaz más alocações |
| `unassigned_focused_destroy` | Conta bloqueadores (sala/professor/currículo/curso) das aulas que ficaram fora; remove os bloqueadores mais frequentes | Específico do projeto: ataca aulas que o construtivo não conseguiu alocar |

> O operador `unassigned_focused_destroy` é uma contribuição metodológica
> do projeto. Justifica-se porque o construtivo MRV+LCV pode terminar
> com aulas pendentes, e a literatura clássica (R&P 2006) trata
> problemas em que toda solução é sempre completa.

### Repair

| Nome | Função | Trade-off |
|------|--------|-----------|
| `greedy_repair` | Reinsere aulas por MRV, escolhendo o primeiro candidato viável | Rápido, determinístico, míope |
| `best_insertion_repair` | Para cada aula, testa todos os candidatos viáveis e escolhe o de menor FO imediata | Mais lento; busca local na inserção |

Em ambos, a ordenação das aulas pendentes é por: domínio mais restrito
primeiro (MRV), depois currículos/alunos (impacto), depois `id_aula`
para determinismo.

## 4. Critério de aceitação (Simulated Annealing)

O *score* comparado **não** é a FO pura — é:

```
score = FO + penalidade_nao_alocada × (qtd_aulas - qtd_alocadas)
```

Isso garante que o ALNS nunca prefira uma solução com FO baixa às
custas de jogar aulas fora. Vital aqui, porque a literatura clássica
assume completude obrigatória.

Probabilidade de aceitação em piora:

```
p = exp(-Δ / T)
```

A temperatura cai geometricamente a cada iteração: `T ← T × ρ`.

## 5. Atualização adaptativa dos pesos

Dois esquemas estão implementados, controlados por `tamanho_segmento`:

**(a) Por segmentos — padrão R&P 2006 (atual):**

```
dentro do segmento (s iterações):
    π[op] += recompensa   # acumula score
    θ[op] += 1            # conta usos
ao fim do segmento:
    w_novo[op] = (1-r) · w_atual[op] + r · (π[op] / max(θ[op], 1))
    zera π e θ
```

**(b) EMA por iteração — legado (quando `tamanho_segmento = 0`):**

```
w_novo = (1-r) · w_atual + r · recompensa
```

A recompensa por iteração é:

| Caso | Valor (atual) | Significado |
|------|---------------|-------------|
| Melhorou best global | `reward_best = 8.0` | Encontrou novo ótimo |
| Melhorou corrente | `reward_improve = 4.0` | Aceito por melhora |
| Aceito SA sem melhora | `reward_accept = 1.5` | Movimento de diversificação |
| Rejeitado | `reward_reject = 0.5` | Fracassou |

> **Nota.** O R&P canônico usa σ₄ = 0 em rejeição. Mantemos 0.5 porque
> garante que nenhum operador zere (combinado com `peso_minimo`); a
> auditoria recomenda revisar.

## 6. Parâmetros — valores atuais e justificativa

> Bloco `PARAMETROS_ALNS` em `timetable/solver/config.py`.

### 6.1 Orçamento de busca

| Parâmetro | Valor | Por quê |
|-----------|-------|---------|
| `iters` | **1500** | Compromisso entre o "baseline curto" inicial (200) e a literatura (50k em Lü & Hao 2010). Com `tamanho_segmento=100` dá 15 segmentos — suficiente para os pesos da roleta convergirem. |
| `max_iters_sem_melhoria` | **500** | Para a busca cedo quando o best global estagna. Evita gastar tempo após convergência. |
| `tempo_max_s` | `None` | Não há limite de tempo — todas as instâncias rodam até `iters` ou estagnação. Pode ser ativado para comparabilidade com ITC-2007/2011 (≈ 300 s). |

### 6.2 Tamanho da vizinhança destruída

| Parâmetro | Valor | Por quê |
|-----------|-------|---------|
| `fracao_destroy` | **0.18** | Faixa típica na literatura é 0.10–0.40. 0.18 destrói ~1/5 da solução — perturbação significativa sem inviabilizar o repair. |
| `minimo_destroy` | **3** | Garante perturbação mínima em instâncias pequenas. R&P usa 2–5. |
| `worst_sample_size` | **12** | Amostra usada por `worst_destroy` para evitar O(N) por iteração. Hoje é fixo — a auditoria sugere `min(64, max(12, N//8))`. |

### 6.3 Critério de aceitação (SA)

| Parâmetro | Valor | Por quê |
|-----------|-------|---------|
| `temperatura_inicial_modo` | **`"auto"`** | Calcula T₀ a partir da FO inicial via Kirkpatrick generalizado: `T₀ = -X · f(s₀) / ln(0.5)`. Evita escolher T₀ arbitrariamente — ele escala com a magnitude da instância. |
| `fracao_piora_inicial` | **0.05** | X na fórmula acima. Significa: uma piora de 5% sobre a FO inicial deve ser aceita com p ≈ 0.5 no começo. Valor típico (R&P sugerem 0.05). |
| `temperatura_inicial` | 5.0 | Só usado se modo for `"fixo"`. Mantido como fallback. |
| `taxa_resfriamento` | **0.97** | Resfriamento "moderadamente rápido". Para 1500 iters dá T_final ≈ T₀ × 0.97¹⁵⁰⁰ ≈ T₀ × 10⁻²⁰ → praticamente determinístico no fim. Faixa literária: 0.95–0.999. |
| `temperatura_minima` | **0.05** | Piso para evitar overflow em `exp(-Δ/T)` no fim da busca. |
| `penalidade_nao_alocada` | **1000.0** | Muito maior que a FO típica (~30–100). Garante que o score nunca trate "remover aula" como vantagem. |

### 6.4 Adaptação dos pesos (R&P §5.5)

| Parâmetro | Valor | Por quê |
|-----------|-------|---------|
| `tamanho_segmento` | **100** | Esquema canônico R&P. Dentro do segmento acumula score e contagem; atualiza pesos só no fim. Suaviza ruído da EMA por iteração. |
| `reaction_factor` | **0.20** | α na média ponderada `(1-α)·w + α·score_médio`. R&P usa 0.1; 0.2 adapta mais rápido — apropriado para nosso `iters` ainda relativamente baixo. |
| `reward_best` | **8.0** | σ₁: encontrou novo best global. |
| `reward_improve` | **4.0** | σ₂: melhorou a corrente. |
| `reward_accept` | **1.5** | σ₃: aceito sem melhora (diversificação SA). |
| `reward_reject` | **0.5** | σ₄: rejeitado. R&P usa 0; mantemos pequeno positivo combinado com `peso_minimo` para evitar zeragem. |
| `peso_minimo` | **0.2** | Garante que mesmo operadores ruins mantenham chance > 0 de serem escolhidos. Evita "morte" prematura. |

### 6.5 Runtime / debug

| Parâmetro | Valor | Por quê |
|-----------|-------|---------|
| `checar_regras_de_dominio` | **True** | Validação extra das restrições hard além do cache. Custo pequeno, segurança alta. |
| `debug` | False | Logs verbosos por iteração. Ligado pontualmente em desenvolvimento. |
| `debug_intervalo` | 10 | Quando `debug=True`, imprime a cada 10 iterações. |

## 7. Onde o ALNS se encaixa no pipeline

1. **Parsing** da instância CTT.
2. **Expansão** de aulas e construção de **domínios**.
3. **Construtivos** (MRV+LCV, aleatório, FO gulosa, FO elite) geram
   soluções iniciais para cada variante de janelas (v1, v2, v3).
4. **ALNS** roda sobre cada solução construída, conforme `ALNS_MODO`:
   - `"todos"` → todos os pares (variante × construtivo).
   - `"focado"` → só o melhor construtivo por variante.
5. **Comparativo** consolida as linhas (com colunas dedicadas ao ALNS:
   `fo_pos_alns`, `alns_ganho_abs`, `alns_ganho_pct`, `alns_iters`,
   `alns_aceitos`, `alns_melhorias_best`, `alns_tempo_s`).

## 8. Pendências (curto prazo)

Da auditoria, em ordem de impacto:

1. Adicionar **regret-2** ou **regret-3** repair.
2. Adicionar **Shaw / related removal** destroy.
3. Considerar zerar `reward_reject` (alinhar com R&P).
4. Aleatorizar `k` entre `[k_min, k_max]`.
5. Busca local pós-repair (swaps baratos).

## 9. Referências

- Ropke, S.; Pisinger, D. (2006). *An Adaptive Large Neighborhood
  Search Heuristic for the Pickup and Delivery Problem with Time
  Windows.* Transportation Science 40(4): 455–472.
- Pisinger, D.; Ropke, S. (2019). *Large Neighborhood Search.* In:
  Handbook of Metaheuristics, 3rd ed., Springer.
- Kirkpatrick, S.; Gelatt, C. D.; Vecchi, M. P. (1983). *Optimization
  by Simulated Annealing.* Science 220: 671–680.
- Lü, Z.; Hao, J.-K. (2010). *Adaptive Tabu Search for course
  timetabling.* European Journal of Operational Research 200: 235–244.
