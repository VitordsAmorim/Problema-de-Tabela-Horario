# Referência de regressão Toy

`referencia.json` foi copiado sem alterar bytes da execução de controle
`outputs/referencias/validacao_irace_740_20260910/outputs/execucoes/toy_UFES/antes.json`.
É um dado de teste, não um resultado para publicação da nova campanha.

`scripts/manutencao/validar_fluxo_acervo.py` compara a solução final e toda a trajetória com
esta referência: Python 3.11.9, PYTHONHASHSEED=0, seed 42, 740 iterações, FO 40 → 35.
O JSON conserva os parâmetros e caminhos originais para rastreabilidade; o consumidor
localiza a entrada preservada e a inicial de produção pelos hashes correspondentes.
Não atualizar a expectativa automaticamente quando uma regressão falhar.

`toy_UFES.ctt` preserva os bytes históricos antes guardados nas fontes da campanha
`irace_final_vix_01`, agora em `outputs/arquivo/irace_final_vix_01.zip`.
SHA-256: `c080b09a0cab419a9afff625fdf25314ad7866f83984dee9df1dd6ac66e0999b`,
igual ao campo `instancia_sha256` da referência e da inicial de produção Toy.
A entrada corrente em `data/instances/ufes/toy_UFES.ctt` é diferente e não a substitui.
