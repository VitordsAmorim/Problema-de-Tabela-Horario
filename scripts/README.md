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

`rodar_campanha.ps1` preserva o orquestrador fornecido pelo autor após a execução
da campanha VIX. Foi mantido no caminho original, pois resolve a raiz do projeto
a partir dessa localização. Seu conteúdo é idêntico ao anexo recebido, sem alterações
de lógica. Ele prepara a campanha, percorre as rodadas e registra um transcript.
O padrão aponta para `irace_final_vix_01`, já concluída com fontes anteriores à
reorganização: não usar esse padrão para tentar retomá-la com o código atual.
Sua presença não comprova compatibilidade de reprodução nem dispensa a validação
dos registros; o script usa a existência de `resultado_irace.json` para pular rodadas.
Para campanhas novas, seguir o [protocolo vigente](../docs/EXPERIMENTOS.md).

A comparação institucional usa
`scripts/analises/avaliar_referencia_ufes.py INSTANCIA REFERENCIA
--resultado-alns ... --saida ...xlsx`. Ela reavalia os dois horários com o mesmo
modelo UFES e exporta a tabela, sem iniciar uma busca.

Geradores em `dados/` reescrevem instâncias e derivados; validadores conferem os
arquivos existentes. Não executar geradores como teste de sanidade durante uma campanha.
