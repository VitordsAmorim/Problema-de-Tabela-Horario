# MILP UFES

Para acompanhar uma aula desde a entrada até a grade, começo em `construir()`.
O objeto `contexto` já traz as aulas, as opções de período e recurso e os pesos da UFES.
Carrego a biblioteca do solver ao selecionar o método MILP.

| O que procuro no código | Onde leio |
|---|---|
| Quais opções uma aula pode usar? | Em [modelo.py](ufes/modelo.py), `construir()` forma `candidatos`. Em [alocacao.py](../../problems/ufes/constraints/alocacao.py) confiro as regras locais, como capacidade, tipo de sala e turno. |
| Como impeço aulas faltantes e choques de horário? | Em `construir()`, procuro `aula_{aid}` para a escolha única e `ocup_{grupo}_{numero}` para os conflitos de professor, espaço, disciplina e currículo. |
| Como obtenho o custo da grade? | Ainda em `construir()`, acompanho cada expressão de `penalidades` até `m.minimize(...)`. Multiplico cada contagem pelo peso definido em [pesos_soft.toml](../../../config/ufes/pesos_soft.toml). |
| Onde peço a resolução? | Na função `buscar()` de cada solver, chamo `m.solve()` no [CPLEX](ufes/busca.py) e `h.solve()` no [HiGHS](ufes/highs.py). No [GLPK](ufes/glpk.py), sigo `resolver_convertido()` até `glp_simplex` para a relaxação linear e `glp_intopt` para a busca inteira. |
| Como confiro o resultado? | Em `ModeloUFES.extrair()`, reconstruo as alocações e comparo cada contagem e a FO com o [avaliador da UFES](../../problems/ufes/evaluation/avaliador.py). |

Para seguir a mesma FO nas metaheurísticas, leio como o [ALNS](../alns/ufes/algoritmo.py)
avalia uma candidata e como o [BRKGA](../brkga/ufes.py) avalia a grade de um cromossomo.
Nos horários factíveis, posso comparar os custos de cada componente entre os três métodos.

Para conferir **janelas de professor** no avaliador, sigo `_fn_janelas` até a função
selecionada por `variante_janelas`. Com `periodos_vagos`, conto cada horário livre
entre a primeira e a última aula do professor no dia, inclusive entre turnos. Por
exemplo, com aulas apenas nos períodos 2 e 5, conto duas janelas, nos períodos 3 e 4.
O comentário sobre isolamento junto à chamada de `_fn_janelas` descreve uma regra antiga.

As configurações dos solvers, as capacidades de cada biblioteca e as equações estão no
[guia do MILP UFES](../../../docs/BRKGA_E_CPLEX.md#cplex-ufes).
