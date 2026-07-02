# Arquivo — Análise de sensibilidade do ALNS (desativada)

> **Status:** arquivado / desplugado do código principal em ~01/07/2026.
> Nada aqui é importado pelo pipeline de produção. Guardado para avaliação
> futura (ver `docs/analises/nota_sensibilidade.md`).

## O que tem aqui

- `sensibilidade_alns.py` — *driver* que replicava as **Tabelas 10 e 11** de
  Kiefer et al. (2017):
  - **Tabela 10 (operadores):** remove **um operador de cada vez** da roleta
    (cada destrutivo e cada reparo), roda o ALNS sem ele e mede a piora da FO
    média vs. o baseline (ALNS completo) → contribuição individual de cada operador.
  - **Tabela 11 (features):** desliga **uma feature de cada vez** — sem ruído,
    sem redução progressiva do `destroy_limit`, sem *reheats*, sem aceitar
    inviáveis, seleção uniforme, e uniforme + sem ruído.
  - Métrica: `deterioration_pct = (FO_média_variante − FO_média_baseline) / baseline × 100`.
  - Saída: XLSX com abas `Baseline`, `Tabela10_Operadores`, `Tabela11_Features`.
- `alns_kiefer/` — implementação **modular** do ALNS-Kiefer (algoritmo, aceitação,
  destroy, repair, seleção, estado, parâmetros, exportador, runner). Era o **motor**
  usado pelo driver acima (`alns_kiefer_search`, `PARAMETROS_ALNS_KIEFER`).
  - **Papel:** réplica **fiel ao *método*** do artigo (parâmetros da **Tabela 3**),
    concebida como **referência metodológica** — não para reproduzir os *números*
    do artigo, mas o método. **Nunca esteve plugada ao `runner.py`** (o pipeline de
    experimentos); o único consumidor era o driver de sensibilidade acima. Portanto
    não gerava nenhum resultado "oficial" de comparação — servia só de baliza/motor
    da ablation.

## Por que foi arquivado

O `alns_kiefer/` é uma implementação **paralela** e distinta do ALNS de
**produção** (`timetable/solver/alns.py`, com **16 operadores de destruição +
13 de reparo**). A análise de sensibilidade rodava sobre essa implementação
paralela — logo, mediria a contribuição de operadores/features de um ALNS
**diferente** do que gera os resultados principais da dissertação (conjunto de
operadores distinto, `variante_janelas` default `v1` em vez de `v3`, e pesos soft
de *fallback* diferentes). Isso é uma **inconsistência metodológica**: o certo é a
sensibilidade incidir sobre a mesma implementação dos resultados.

Para evitar essa armadilha e enxugar o projeto, tudo foi movido para cá e
desconectado do código principal. A decisão de como reaproveitar fica para depois.

## Acoplamento antigo

`sensibilidade_alns.py` importava:

```python
from timetable.solver.alns_kiefer import ResultadoALNSKiefer, alns_kiefer_search
from timetable.solver.alns_kiefer.parametros import PARAMETROS_ALNS_KIEFER
```

Como `alns_kiefer/` saiu de `timetable/solver/`, **o script não roda a partir
daqui** sem um dos passos abaixo.

## Como reativar (dois caminhos)

**A) Portar para o ALNS de produção — recomendado.**
Reescrever `sensibilidade_alns.py` para chamar `timetable.solver.alns.alns_search`
com `PARAMETROS_ALNS` (de `timetable/solver/config.py`). Assim a sensibilidade
mede a MESMA implementação dos resultados principais. Pontos de tradução:

- Conjunto de operadores: a Tabela 10 passa a iterar sobre os **16 destrutivos**
  (`DESTROY_OPS_DISPONIVEIS` / `DESTROY_OPS_ATIVOS`) e os **13 reparos**
  (`REPAIR_OPERATOR_STATES`); remover um operador = rodar com a lista sem ele.
- Features (Tabela 11): mapear para as flags de produção — ex.: seleção uniforme
  → `SELECAO_OPERADOR="uniforme"`; "sem ruído" → excluir os reparos `*_noise`;
  reheats / destroy decrescente / aceitar inviáveis → flags equivalentes em
  `PARAMETROS_ALNS` / `alns_features.py`.
- Resultado: trocar `res.avaliacao_best_global.objetivo` e
  `res.iteracoes_executadas` pelos campos correspondentes do `ResultadoALNS`
  de produção.

**B) Reproduzir os números antigos — rápido.**
Reverter os `mv`: devolver `alns_kiefer/` para `timetable/solver/alns_kiefer/` e
`sensibilidade_alns.py` para `scripts/`. Serve só para re-rodar o experimento
antigo; **não** resolve a inconsistência metodológica acima.

## Referência

Kiefer, A., Hartl, R. F., & Schnell, A. (2017). *Adaptive large neighborhood
search for the curriculum-based course timetabling problem.* Annals of
Operations Research, 252(2), 255–282. (Tabelas 10 e 11.)
