# A seleção reativa no projeto

O método de melhoria é o **ALNS**. A cada iteração ele decide **qual** operador de
destruição e **qual** de reparo aplicar — é aí que entra a **seleção reativa dos
operadores**.

A ideia reativa aparece em **dois pontos independentes** do código; vale separá-los.
O foco deste material é o segundo.

## 1. Construção: o construtivo `fo_elite`

`construir_solucao_fo_elite` (`timetable/solver/construtivo.py`) segue a **construção**
do GRASP: ordena os candidatos viáveis pela FO, monta a "elite" (= RCL, com
`percentual_elite` no papel de α) e sorteia dentro dela. **Hoje esse parâmetro é fixo**
(padrão 0.5, ajustável via `--elite`) — não há recálculo por histórico, ou seja, **não
é reativo**. Torná-lo reativo é um passo futuro.

## 2. Seleção reativa dos operadores do ALNS (foco)

A mecânica reativa (probabilidades que se ajustam pelo desempenho médio) é aplicada aos
**operadores de destruição e de reparo**. Mantêm-se **duas distribuições independentes**,
instanciadas dentro de `alns_search` (`timetable/solver/alns.py`):

- uma para os **16 destrutivos**;
- outra para os **13 reparos**.

Cada iteração: escolhe destrutivo e reparo pelas distribuições (warm-up no início),
aplica destruição + reparo, avalia `f(s')` e credita essa FO a **ambos**; a cada `B`
iterações as probabilidades são recalculadas (ver
[02_mecanica_selecao_reativa.md](02_mecanica_selecao_reativa.md)).

### Ativação e parâmetros

Em `timetable/solver/config.py`:

- `SELECAO_OPERADOR = "grasp_reativo"` — liga o modo;
- `grasp_reativo_b` (B, padrão **100**) — a cada quantas iterações recalcular;
- `grasp_reativo_delta` (δ, padrão **2.0**) — agressividade de `qᵢ = (1/Mᵢ)^δ`.

> **Nota (rename pendente).** Os identificadores de código — a classe
> `SelecaoGraspReativa` (`timetable/solver/selecao/grasp_reativo.py`), o valor
> `"grasp_reativo"` e os parâmetros `grasp_reativo_b` / `grasp_reativo_delta` — ainda
> carregam o nome antigo. A renomeação para refletir *seleção reativa* está prevista
> para uma etapa posterior (Parte 2) e não altera o comportamento.

## Distinção rápida

| | Construtivo `fo_elite` | Seleção de operadores do ALNS |
|---|---|---|
| Papel do "α" | `percentual_elite` (tamanho da elite/RCL) | probabilidade de escolha de cada operador |
| É reativo? | **Não** — valor fixo | **Sim** |
| Onde está o código | `timetable/solver/construtivo.py` | `timetable/solver/selecao/grasp_reativo.py` + `timetable/solver/alns.py` |

## Próximos passos

- [ ] Aplicar a lógica reativa ao construtivo `fo_elite` (tornar `percentual_elite` reativo).
- [ ] Avaliar a seleção reativa contra o baseline `uniforme` (mesmo tempo/seed, múltiplas sementes, testes estatísticos).
- [ ] Renomear os identificadores de código (`SelecaoGraspReativa`, `grasp_reativo*`) para *seleção reativa* — Parte 2.
