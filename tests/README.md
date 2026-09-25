# Organização dos testes

Comandos por grupo, suíte completa, dependências e validação no GitHub:
[guia principal de execução](../docs/EXECUCAO_WINDOWS.md#testes).
Destino e substituição dos logs/XML: [armazenamento de testes](../outputs/README.md#testes).
Os slots dos testes automatizados ficam em `.tmp/testes/`, com uma conclusão e uma falha por grupo/finalidade.
Usar `scripts/manutencao/exportar_teste.py` para preservar explicitamente uma evidência.
Ruff, tipagem e exceções dos arquivos congelados:
[qualidade do código](../docs/EXECUCAO_WINDOWS.md#qualidade-do-código).

Cada teste pertence a exatamente um grupo, declarado por `pytestmark` no módulo
ou por `@pytest.mark` no teste. A coleta recusa grupos ausentes ou sobrepostos.

| Grupo | O que verifica |
|---|---|
| `rapido` | Contratos pequenos, configuração, caminhos e documentação. |
| `integracao` | Persistência, CLI, construção de iniciais, subprocessos e validador ITC. |
| `regressao` | Valores científicos de referência, reprodutibilidade e trajetórias ALNS. |

## Preparações e auxiliares

- `conftest.py`: fixtures compartilhadas, como `repositorio`, `preparada` e `oficial`.
- `apoio/`: caminhos, cenários UFES/ITC e auxiliares de execução. Não contém testes.
- `solver/controle_ufes.py`: captura do controle científico, mantida independente.
- `fixtures/`: entradas e referências congeladas, preservadas sem alterações.

`solver/test_protecao_ufes.py` protege a Toy com Python 3.11.9, PYTHONHASHSEED=0, sementes
42 e 740 iterações: solução e trajetória completas, FO 35 (toda em estabilidade de horário),
factibilidade, as 46.098 chamadas primitivas ao RNG e seu estado final
(`fixtures/regressao_toy_740/protecao_rng_20260919.json`). A entrada usada é
`fixtures/regressao_toy_740/toy_UFES.ctt`, conferida por hash; não é a Toy corrente de
`data/instances/ufes/`. `solver/test_refatoracao_alns.py` acrescenta nove cenários
(configurações opcionais, inicial parcial, orçamento, métricas e callbacks), com relógio
artificial para verificar também a ordem das medições de tempo. Não atualizar esses valores
esperados para acomodar divergências.

Arquivos `test_*.py` não importam outros arquivos de teste nem `conftest.py`.
Fixtures são solicitadas pelos argumentos dos testes. O teste de organização
verifica essa regra. Ao extrair auxiliares, preservar parâmetros, sementes e asserts.
