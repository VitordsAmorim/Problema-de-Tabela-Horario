# BRKGA

`motor.py` implementa população, elites, cruzamento enviesado e mutantes.
Os dois decodificadores são determinísticos. A UFES usa uma chave compartilhada por aula
nas novas execuções e admite duas por escolha explícita. O ITC usa dois genes por aula.

`hibrido.py` conecta a API C++ de Toso e Resende ao decodificador UFES Python.
Compilação explícita: `python -m timetable.solver.brkga.compilar_api`.
Seleção opcional na CLI: `--motor-brkga api_cpp`; padrão `python`.
Sem busca local nem operadores ALNS; publicar somente a melhor factível.

[Guia](../../../docs/BRKGA_E_CPLEX.md#brkga).
