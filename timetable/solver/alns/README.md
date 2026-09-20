# ALNS

`ufes/` reúne o algoritmo de produção, destrutivos, reparos, movimentos e seus
parâmetros. `selecao/` escolhe os operadores de destruição e reparo; não representa
o ITC. `mecanismos.py` compartilha sua criação, aceitação SA, resfriamento,
orçamento, ordenação e captura da melhor solução, sem importar regras UFES.

O ALNS-ITC ainda não está implementado. O código UFES conserva sua ordem de
operações e os mesmos sorteios da referência anterior à reorganização.

A extração de 19/09/2026 preserva a solução, trajetória e os 46.098 sorteios
primitivos do controle Toy de 740 iterações. O laço que aplica movimentos e
avaliações continua em `ufes/`; os operadores ITC serão implementados separadamente.
Modelo ITC e construção inicial: [guia CB-CTT](../../../docs/ITC2007.md).

Contratos e operadores: [modelo](../../../docs/MODELO_E_ALGORITMO.md).
Execução e regressão: [guia Windows](../../../docs/EXECUCAO_WINDOWS.md).
