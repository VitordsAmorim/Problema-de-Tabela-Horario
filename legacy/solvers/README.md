# Solvers arquivados em 07/09/2026

Busca local, Busca Tabu (pura/híbrida), Ruin & Recreate e ALNS-SBPO foram
retirados da produção por decisão do autor. Não há adaptadores nem opções
para executá-los no pipeline atual. Os arquivos preservam implementações
históricas; não são certificados contra o modelo corrigido.

Defeitos conhecidos antes do arquivamento: filtro de realocação inclui a própria
aula, chave de retorno Tabu incorreta e reconstrução parcial comparada apenas
pela FO. Não usar estes solvers como baseline sem corrigir e validar tais pontos.
O arquivo config.py e os adaptadores base.py são cópias históricas.
