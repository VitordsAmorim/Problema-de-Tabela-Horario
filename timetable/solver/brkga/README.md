# BRKGA

`motor.py` implementa população, elites, cruzamento enviesado e mutantes.
`hibrido.py` conecta a API C++ de Toso e Resende ao decodificador UFES Python.
Compilação explícita: `python -m timetable.solver.brkga.compilar_api`.
Seleção opcional na CLI: `--motor-brkga api_cpp`; padrão `python`.
`ufes.py` e `itc2007.py` decodificam deterministicamente dois genes por aula.
Sem busca local nem operadores ALNS; publicar somente a melhor factível.

[Guia](../../../docs/BRKGA_E_CPLEX.md#brkga).
