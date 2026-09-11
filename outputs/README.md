# Resultados por finalidade

Organização concluída em 10/09/2026. A raiz contém somente sete categorias:

| Pasta | Conteúdo |
| --- | --- |
| `testes/` | Último teste concluído e última falha por categoria; substituíveis. |
| `pilotos/` | Pilotos preservados, incluindo `irace_740_20260910` (120 avaliações). |
| `campanhas/` | Estudos científicos e rodadas irace; históricos consultados em `historicas/`. |
| `construtivos/` | Iniciais por protocolo; produção em `periodos_vagos_20260909/`. |
| `referencias/` | Solução UFES, baselines, execuções antigas e validação irace. |
| `results/` | Resumos, comparações e resultados para consulta. |
| `arquivo/` | Campanhas fechadas, sete ZIPs históricos e manifesto da migração. |

Os conteúdos científicos foram preservados byte a byte. Os sete ZIPs foram
conferidos por SHA-256 antes da remoção das pastas originais. Não é necessário
refazer os experimentos. Documentos e registros históricos podem mencionar os
caminhos antigos; use o [índice da migração](../docs/MIGRACAO_OUTPUTS_20260910.md).

O piloto mantém plano, fontes, iniciais e resultados congelados. Não editar esses
arquivos para atualizar caminhos. Os consumidores operacionais e os comandos atuais
foram atualizados; os nomes originais continuam no manifesto para rastreabilidade.

Política e comandos: [armazenamento](../docs/ARMAZENAMENTO_RESULTADOS.md).
Transferência entre máquinas: [segundo computador](../docs/SEGUNDO_COMPUTADOR.md).
Parte dos resultados é ignorada pelo Git; `git push` não transfere o piloto completo
nem todas as iniciais. Copiar os diretórios preservados quando necessário.
