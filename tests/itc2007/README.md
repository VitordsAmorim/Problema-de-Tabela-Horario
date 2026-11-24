# Testes ITC

Os testes cobrem a leitura e os hashes das 21 entradas, a avaliação completa e
incremental, a construção e a persistência. O validador oficial em C++ compara
as quatro contagens de violações e os quatro custos em casos isolados, grades
parciais e iniciais completas.

Nas 21 instâncias, os testes conferem a saída de uma [busca curta do ALNS](test_alns.py)
e de [um cromossomo decodificado pelo BRKGA](../solver/test_brkga.py). A
[verificação do TXT](test_registros_txt.py) também lê a grade salva e compara
seus custos. A compilação do validador exige `g++` e usa a pasta temporária dos testes.

[Comandos e limites](../../docs/ITC2007.md).
