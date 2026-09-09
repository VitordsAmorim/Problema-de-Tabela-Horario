# to_delete/

Pasta de retirada. **Nada aqui é apagado automaticamente**; a exclusão definitiva
é decisão manual do autor. A regra está no `AGENTS.md`: arquivo retirado vai para
`legacy/` ou `to_delete/`, nunca é apagado.

Diferença entre as duas pastas, como o projeto as usa:

- `legacy/`: código e documentos **arquivados que ainda têm papel**, citados por
  documento vigente ou por experimento. Exemplo: `legacy/solvers/` guarda Tabu,
  busca local, Ruin & Recreate e ALNS-SBPO, e `legacy/evaluation_janelas/` guarda
  as variantes v1 e v2 de `janelas_professor`, que a auditoria de restrições de
  09/09/2026 recomenda usar como tratamento comparativo.
- `to_delete/`: material **sem papel previsto**, mantido só para não haver perda
  irreversível.

`to_delete/campanhas/` é o destino automático de
`scripts/fechar_campanha.py --mover-originais`, e é a única subpasta que o
`.gitignore` ignora. O resto daqui é versionado de propósito, para que a retirada
apareça no histórico.

## Conteúdo

| Item | Retirado em | Motivo |
|---|---|---|
| `banco_dados.md` | 09/09/2026 | 809 linhas sobre uma persistência futura em banco que não entra na dissertação nem no artigo. Nada no código referenciava o documento. |
| `campanhas/` | contínuo | Originais de campanha já fechada, verificada e empacotada em `outputs/arquivo/<campanha>.zip`, com resumo em `outputs/results/`. Ignorado pelo git. |

## Relacionado, fora do repositório

O projeto da interface web, `tabela-horario-app`, foi retirado em 09/09/2026 para
`~/Documents/Mestrado UFES/to_delete/tabela-horario-app_20260909/`, **fora deste
repositório** de propósito: ele traz uma `.venv` própria, e uma pasta dessas aqui
dentro apareceria como não rastreada em todo `git status` e poderia entrar nos
`fontes.zip` de campanha. O `LEIA-ME.md` daquela pasta registra a verificação da
direção da dependência e como restaurar.
