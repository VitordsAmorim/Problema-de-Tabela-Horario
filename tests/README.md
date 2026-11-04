# Testes

[Comandos e dependências](../docs/EXECUCAO_WINDOWS.md#testes);
[slots e logs](../outputs/README.md#testes).

| Grupo exclusivo | Cobertura |
|---|---|
| `rapido` | Configuração, contratos, caminhos e documentação |
| `integracao` | CLI, subprocessos, iniciais, persistência e validador ITC |
| `regressao` | Valores científicos, soluções, trajetórias e RNG |

A coleta exige exatamente um marcador por teste. `test_*.py` não importa outro teste
nem `conftest.py`; auxiliares ficam em `apoio/` e referências congeladas em `fixtures/`.
Não atualizar expectativas para esconder divergências.

O controle UFES usa Python 3.11.9, PYTHONHASHSEED=0, sementes 42 e 740 iterações:
FO 40→35, componentes, grade, trajetória e 46.098 chamadas primitivas ao RNG.
A CLI com `--criterio-parada iteracoes --iters 740` chega a 25 com outro resfriamento.
O padrão temporal da CLI é verificado separadamente, com relógio controlado.
`test_refatoracao_alns.py` cobre nove
cenários adicionais com relógio artificial. Nenhum controle é conclusão de desempenho.

ITC exige `g++`; MILP exige a extensão opcional; auditorias irace exigem R/irace.
Skip não valida integração. Executar a suíte antes de registrar revisão científica.
