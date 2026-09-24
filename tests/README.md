# Organização dos testes

Comandos por grupo, suíte completa, dependências e validação no GitHub:
[guia principal de execução](../docs/EXECUCAO_WINDOWS.md#testes).
Destino e substituição dos logs/XML: [armazenamento de testes](../outputs/README.md#testes).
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

O controle `test_protecao_ufes.py` protege a Toy de 740 iterações, incluindo a sequência
de sorteios. `test_refatoracao_alns.py` acrescenta nove cenários capturados antes da
extração de 23/09/2026: configurações opcionais, inicial parcial, orçamento, métricas e
callbacks. Sua referência registra o SHA-256 do algoritmo anterior e usa relógio
artificial para verificar também a ordem das medições de tempo. Não atualizar esses
valores esperados para acomodar divergências numa refatoração.

Arquivos `test_*.py` não importam outros arquivos de teste nem `conftest.py`.
Fixtures são solicitadas pelos argumentos dos testes. O teste de organização
verifica essa regra. Ao extrair auxiliares, preservar parâmetros, sementes e asserts.
