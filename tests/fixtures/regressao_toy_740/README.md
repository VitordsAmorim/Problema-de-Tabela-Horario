# Referência de regressão Toy

`referencia.json` foi copiado sem alterar bytes da execução de controle
`outputs/referencias/validacao_irace_740_20260910/outputs/execucoes/toy_UFES/antes.json`.
É um dado de teste, não um resultado para publicação da nova campanha.

`scripts/validar_fluxo_acervo.py` compara a solução final e toda a trajetória com
esta referência: Python 3.11.9, PYTHONHASHSEED=0, seed 42, 740 iterações, FO 40 → 35.
O JSON conserva os parâmetros e caminhos originais para rastreabilidade; o consumidor
usa as entradas correntes e a inicial de produção com os hashes correspondentes.
Não atualizar a expectativa automaticamente quando uma regressão falhar.
