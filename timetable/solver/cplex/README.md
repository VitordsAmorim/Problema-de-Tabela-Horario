# MILP UFES

`ufes/modelo.py` contém a formulação única e sua representação linear canônica.
Backends: CPLEX em `ufes/busca.py`, HiGHS em `ufes/highs.py`, GLPK em `ufes/glpk.py`.
Dependências opcionais carregadas ao selecionar `--metodo milp`.
Toda incumbente passa pelo avaliador canônico.
GLPK: uma thread, sem início MIP, semente configurável ou gap absoluto; limitações registradas.

[Guia](../../../docs/BRKGA_E_CPLEX.md#cplex-ufes).
