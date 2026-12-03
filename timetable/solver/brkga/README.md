# BRKGA

`motor.py` implementa população, elites, cruzamento enviesado e mutantes.
Os decodificadores da UFES e do ITC são determinísticos. Ambos usam uma chave
compartilhada por aula por padrão e aceitam `--genes-por-aula 2` para comparação.
No ITC, a primeira chave desempata aulas com igual número de pares período/sala
admissíveis e a segunda escolhe entre as inserções da lista restrita, ordenadas pela FO UD2.

`hibrido.py` conecta a API C++ de Toso e Resende aos decodificadores Python da UFES e do ITC.
Compilação explícita: `python -m timetable.solver.brkga.compilar_api`.
A CLI ITC usa `api_cpp` por padrão e exige esse motor para duas chaves. Para comparar
as duas representações, execute `.\scripts\experimentos\comparar_chaves_itc.bat comp01`
na raiz. A CLI UFES seleciona a API com `--motor-brkga api_cpp`.
Sem busca local nem operadores ALNS; publicar somente a melhor factível.

[Guia](../../../docs/BRKGA_E_CPLEX.md#brkga).
