# Resultados e áreas de execução

Os resultados anteriores foram arquivados fora do projeto em 12/09/2026,
com conferência de todos os hashes antes da limpeza. Identidade do pacote e
procedimentos: [acervo](../docs/ACERVO_RESULTADOS.md).

| Categoria | Finalidade |
|---|---|
| `testes/` | Último teste concluído e última falha por categoria; substituíveis. |
| `pilotos/` | Pilotos novos explicitamente preservados. |
| `campanhas/` | Iniciais compatíveis e campanhas nomeadas com fontes congeladas. |
| `arquivo/` | Pacotes de campanhas novas, fechados e verificados. |
| `results/` | Índice e resultados selecionados da nova fase. |

As pastas são criadas sob demanda. Não é necessário conservar subpastas antigas vazias.
As cinco iniciais de `campanhas/iniciais_producao_20260909/construtivos/` e o manifesto
continuam versionados. A data é sua procedência, não uma indicação de incompatibilidade.
As cópias de construtivos e manifestos nas demais campanhas e pilotos são ignoradas pelo
Git, mas devem ser preservadas localmente e nos pacotes completos dos experimentos.
Cada campanha mantém seu próprio manifesto, compartilhado entre suas rodadas; ele não
deve ser apagado nem reescrito para aceitar alterações nas iniciais.

Uma campanha nomeada pode ser apenas um teste funcional, como o racing curto Toy.
Seu nome e sua localização não a tornam evidência científica. Identificar protocolo,
orçamento efetivo, factibilidade e origem antes de usar qualquer resultado.

Entradas institucionais ficam em `data/pacotes_instancias/ufes/`; a referência Toy fica em
`tests/fixtures/regressao_toy_740/`. Não dependem dos resultados antigos.
Não copiar o ZIP histórico sobre esta árvore nem usar as tabelas antigas como resultados
da nova campanha. Preparação e próximos comandos: [experimentos](../docs/EXPERIMENTOS.md).
