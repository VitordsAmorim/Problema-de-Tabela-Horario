# Scripts

Executar na raiz com a `.venv` de Python 3.11.9.
[Ambiente](../docs/EXECUCAO_WINDOWS.md); [resultados](../outputs/README.md).

| Pasta | Uso |
|---|---|
| `dados/` | Geradores e validadores UFES; geradores reescrevem entradas |
| `experimentos/` | Pilotos, orçamento, fatorial e MILP |
| `analises/` | Consulta, reexportação, referência institucional e derivados do artigo |
| `manutencao/` | Ambiente, slots de teste, integridade e acervo |

| Tarefa | Comando/fonte |
|---|---|
| CLI | `python -m timetable.cli` |
| Campanhas ALNS/BRKGA | `python -m timetable.experiments.comparacao.cli --help` |
| Sintonia UFES | `tuning/irace/bin/run_irace.ps1` |
| Seleção UFES no treino | `tuning/irace/bin/selecionar_elites.py` |
| Diagnóstico pareado UFES no treino | `python -m timetable.experiments.diagnostico_alns --help` |
| Medir orçamento | `experimentos/pilotos_comparacao.ps1` |
| Lote ALNS UFES: 20 sementes, 1480 passos, térmico de 740 | `experimentos/executar_alns_ufes.py --conferir` |
| Lote CPLEX/HiGHS | `experimentos/milp_lote.py` |
| Consultar registro / irace | `analises/consultar_resultado.py`, `analises/consultar_irace.py` |
| Exportar Excel/CSV | `analises/reexportar_resultado.py` |
| Horários irace | `analises/gerar_horarios_irace.py` |
| Regressão Toy | `manutencao/validar_fluxo_acervo.py` |
| Conferir documentação | `manutencao/verificar_consistencia_docs.py` |
| Ficha de parâmetros | `analises/gerar_planilha_parametros.py` |
| Catálogo opcional de operadores e pesos | `analises/gerar_catalogo_alns.py --saida ARQUIVO.xlsx` |
| Testes gerenciados | `manutencao/teste_rapido.py` |
| Localizar campanha | `manutencao/organizar_outputs.py --localizar NOME` |
| Fechar / transferir | `manutencao/fechar_campanha.py`, `manutencao/acervo.py` |

Protocolos e exemplos: [experimentos](../docs/EXPERIMENTOS.md).
`rodar_campanha.ps1` é um executor congelado, não uma entrada para campanha nova.
Entradas de compatibilidade encaminham aos scripts correntes; não são implementações
duplicadas. Não executar geradores como teste nem editar código durante campanhas.
