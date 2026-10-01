# Controle Toy

`referencia.json`: Python 3.11.9, PYTHONHASHSEED=0, sementes 42, 740 iterações,
FO 40→35. Confere grade e trajetória; não é resultado científico de desempenho.
`protecao_rng_20260919.json` protege os sorteios; `refatoracao_alns_20260923.json`
protege cenários adicionais. Não regenerar controles para aceitar diferenças.

`toy_UFES.ctt` tem SHA-256
`c080b09a0cab419a9afff625fdf25314ad7866f83984dee9df1dd6ac66e0999b`.
A Toy corrente de `data/instances/ufes/` é diferente. Os consumidores resolvem
referência e inicial pelos hashes, sem alterar os caminhos preservados.
