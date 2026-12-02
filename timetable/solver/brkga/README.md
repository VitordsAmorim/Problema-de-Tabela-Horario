# BRKGA

`motor.py` implementa população, elites, cruzamento enviesado e mutantes.
Os dois decodificadores são determinísticos. A UFES usa uma chave compartilhada por aula
nas novas execuções e admite duas por escolha explícita. O ITC usa exclusivamente uma chave por aula.

`hibrido.py` conecta a API C++ de Toso e Resende aos decodificadores Python da UFES e do ITC.
Compilação explícita: `python -m timetable.solver.brkga.compilar_api`.
A CLI ITC usa `api_cpp` por padrão. A CLI UFES seleciona a API com `--motor-brkga api_cpp`.
Sem busca local nem operadores ALNS; publicar somente a melhor factível.

[Guia](../../../docs/BRKGA_E_CPLEX.md#brkga).
