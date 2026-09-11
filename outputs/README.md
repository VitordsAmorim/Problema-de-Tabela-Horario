# Resultados por finalidade

Desde 11/09/2026, o [acervo](../docs/ACERVO_RESULTADOS.md) inclui fechamento de
pilotos/irace, reexportação, publicação seletiva, cópia e restauração. O índice
`results/indice_acervo.json` identifica os ZIPs e seus hashes. O piloto
`irace_740_20260910` também está fechado em `arquivo/irace_740_20260910.zip`, com
resumo em `results/irace_740_20260910/`; os originais continuam preservados.

Organização concluída em 10/09/2026. A raiz contém somente sete categorias:

| Pasta | Conteúdo |
| --- | --- |
| `testes/` | Último teste concluído e última falha por categoria; substituíveis. |
| `pilotos/` | Pilotos preservados, incluindo `irace_740_20260910` (120 avaliações). |
| `campanhas/` | Estudos científicos e rodadas irace; históricos consultados em `historicas/`. |
| `construtivos/` | Iniciais históricas por protocolo. |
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
As iniciais citáveis vigentes e seu manifesto entram no Git. O piloto completo
continua ignorado e precisa ser copiado para analisar seus resultados em outra máquina.

Política das iniciais atuais: [descartáveis e citáveis](../docs/INICIAIS_CITAVEIS.md).
