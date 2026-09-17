# Executores do projeto

Executar a partir da raiz, usando `.venv/Scripts/python.exe`.

| Pasta | Finalidade |
|---|---|
| `dados/` | Gerar e validar instâncias e referências institucionais UFES |
| `experimentos/` | Estudos congelados, orçamentos e estudo fatorial |
| `analises/` | Comparação institucional, planilhas, figuras e reexportação |
| `manutencao/` | Ambiente, acervo, verificações e gerenciador de testes rápidos |

| Tarefa | Entrada | Guia |
|---|---|---|
| Construir e executar ALNS | `python -m timetable.cli` | [Windows](../docs/EXECUCAO_WINDOWS.md) |
| Comparar a referência institucional | `analises/avaliar_referencia_ufes.py` | [Dados](../docs/DADOS_E_REFERENCIAS.md) |
| Validar a regressão Toy | `manutencao/validar_fluxo_acervo.py` | [Controle Toy](../docs/EXECUCAO_WINDOWS.md#conferir-a-toy) |
| Verificar documentação | `manutencao/verificar_consistencia_docs.py` | [Documentação](../docs/README.md) |
| Executar sintonia | `../tuning/irace/bin/run_irace.ps1` | [Experimentos](../docs/EXPERIMENTOS.md) |
| Fechar ou transferir resultados | `manutencao/fechar_campanha.py`, `manutencao/acervo.py` | [Acervo](../docs/ACERVO_RESULTADOS.md) |

`teste_rapido.py` e `validar_fluxo_acervo.py` na raiz desta pasta são entradas
de compatibilidade; encaminham aos executores em `manutencao/`.

A comparação institucional usa
`scripts/analises/avaliar_referencia_ufes.py INSTANCIA REFERENCIA
--resultado-alns ... --saida ...xlsx`. Ela reavalia os dois horários com o mesmo
modelo UFES e exporta a tabela, sem iniciar uma busca.

Geradores em `dados/` reescrevem instâncias e derivados; validadores conferem os
arquivos existentes. Não executar geradores como teste de sanidade durante uma campanha.
