# ALNS

`ufes/` reúne o algoritmo de produção, destrutivos, reparos, movimentos e seus
parâmetros. `selecao/` escolhe os operadores de destruição e reparo; não representa
o ITC. `mecanismos.py` compartilha criação, aceitação SA, resfriamento, orçamento,
ordenação e captura da melhor solução, sem importar regras UFES.

`itc2007/` contém o ALNS CB-CTT/UD2, com laço, estado incremental e operadores próprios.
O laço UFES preserva a ordem de sorteios protegida pelo controle Toy de 740 iterações
([testes](../../../tests/README.md)).

Contratos e operadores: [modelo](../../../docs/MODELO_E_ALGORITMO.md).
Modelo ITC e construção inicial: [guia CB-CTT](../../../docs/ITC2007.md).
