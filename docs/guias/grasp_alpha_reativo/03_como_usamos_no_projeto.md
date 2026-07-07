# Como usamos isso no projeto

O método de melhoria do projeto é o **ALNS** (destruição + reparo adaptativos),
documentado em [docs/alns.md](../../alns.md). A cada iteração, o ALNS precisa
decidir **qual** operador de destruição e **qual** operador de reparo aplicar —
e é exatamente nessa escolha que entra o **GRASP com α reativo**.

As ideias de GRASP aparecem em **dois pontos independentes** do código, e é fácil
confundi-los; vale separar bem. O foco deste material é o segundo (seleção de
operadores).

## 1. GRASP na construção: o construtivo `fo_elite`

Em [`timetable/solver/construtivo.py`](../../../timetable/solver/construtivo.py),
a função `construir_solucao_fo_elite` (Construtivo 4) segue a lógica da Fase 1 do
GRASP descrita em [01_o_que_e_grasp.md](01_o_que_e_grasp.md): para a aula da vez,
ordena os candidatos viáveis pelo impacto na FO, monta a "elite" = os
`percentual_elite × 100%` melhores (equivalente à RCL, com `percentual_elite` no
papel do α) e sorteia dentro dela.

**Hoje esse parâmetro é fixo** (padrão `0.5`, ajustável via `--elite`): não há
recálculo de probabilidades nem histórico por valor de `percentual_elite` — ou
seja, **não é reativo**. Tornar o `fo_elite` reativo é um passo futuro
(ver "Próximos passos").

## 2. α reativo na seleção de operadores do ALNS — o foco deste material

A mecânica do α reativo (candidatos com probabilidades que se ajustam pelo
desempenho médio observado) foi **reaproveitada para outro conjunto de
candidatos**: em vez de valores de α, os candidatos são os **operadores de
destruição e de reparo** do ALNS.

Implementação: [`timetable/solver/selecao/grasp_reativo.py`](../../../timetable/solver/selecao/grasp_reativo.py),
classe `SelecaoGraspReativa`, instanciada **duas vezes** dentro de `alns_search`
([`timetable/solver/alns.py`](../../../timetable/solver/alns.py)):

- uma instância para o conjunto de **16 destrutivos** (`A` = destrutivos);
- outra, independente, para o conjunto de **13 reparos** (`A` = reparos).

Ou seja: há **duas distribuições de probabilidade reativas rodando em paralelo**,
uma para "qual destrutivo usar" e outra para "qual reparo usar", cada uma
atualizada com o próprio histórico.

### Como ativar e parametrizar

Em [`timetable/solver/config.py`](../../../timetable/solver/config.py):

- `SELECAO_OPERADOR = "grasp_reativo"` — liga o modo;
- `grasp_reativo_b` (B, padrão **100**) — a cada quantas iterações as
  probabilidades são recalculadas;
- `grasp_reativo_delta` (δ, padrão **2.0**) — agressividade da fórmula
  `qᵢ = (1/Mᵢ)^δ`.

### Fluxo dentro de uma iteração do ALNS

Detalhado com pseudocódigo em
[pseudocodigo_grasp_reativo.tex](pseudocodigo_grasp_reativo.tex)/`.pdf`. Em resumo,
a cada iteração:

1. **Seleção**: `sel_grasp_d.escolher()` e `sel_grasp_r.escolher()` sorteiam um
   destrutivo e um reparo (warm-up enquanto houver operador nunca usado; depois,
   sorteio pela distribuição `Pᵢ`).
2. **Destrutivo**: remove `k` aulas de uma **cópia** da solução corrente.
3. **Reparo**: reinsere as aulas removidas (e quaisquer outras pendentes).
4. Avalia a FO da candidata, `f(s')`.
5. **Registro**: `sel_grasp_d.registrar(destrutivo, f(s'))` e
   `sel_grasp_r.registrar(reparo, f(s'))` guardam essa FO no histórico do
   segmento. Quando `iteração % grasp_reativo_b == 0`, chama-se
   `sel_grasp_d.atualizar()` e `sel_grasp_r.atualizar()` — **é aqui que as
   probabilidades são recalculadas** (Eqs. 3.19/3.20; ver
   [02_alpha_reativo.md](02_alpha_reativo.md)).
6. O critério de aceitação (Simulated Annealing) decide se a candidata vira a
   nova solução corrente.

> Detalhe importante: a **mesma** FO `f(s')` é creditada tanto ao destrutivo
> quanto ao reparo daquela iteração (ambos participaram de produzi-la).

### Nota sobre o modo `uniforme`

O código ainda oferece `SELECAO_OPERADOR = "uniforme"`: sorteia cada operador
com a **mesma chance**, sem histórico nem adaptação. Serve apenas como
**baseline** de comparação (mostra o ganho de adaptar as probabilidades) — não é
o método de seleção deste trabalho.

## Distinção rápida

| | Construtivo `fo_elite` | Seleção de operadores do ALNS |
|---|---|---|
| Papel do "α" | `percentual_elite` (tamanho da elite/RCL) | probabilidade de escolha de cada destrutivo/reparo |
| É reativo? | **Não** — valor fixo | **Sim** — `SelecaoGraspReativa` |
| Onde está o código | `timetable/solver/construtivo.py` | `timetable/solver/selecao/grasp_reativo.py` + `timetable/solver/alns.py` |

## Próximos passos (jul/2026)

- [ ] Aplicar α reativo ao construtivo `fo_elite` (tornar `percentual_elite`
  reativo, em vez de fixo).
- [ ] Avaliar o ganho da seleção reativa contra o baseline `uniforme` (mesmo
  tempo/seed, múltiplas sementes, testes estatísticos).
