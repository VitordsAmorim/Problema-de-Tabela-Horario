# Executores do projeto

Executar a partir da raiz, usando `.venv/Scripts/python.exe`.

| Pasta | Finalidade |
|---|---|
| `dados/` | Gerar e validar instâncias e referências institucionais UFES |
| `experimentos/` | Estudos congelados, orçamentos e estudo fatorial |
| `analises/` | Comparação institucional, planilhas, figuras e reexportação |
| `manutencao/` | Ambiente, acervo, verificações e gerenciador de testes rápidos |

`teste_rapido.py` e `validar_fluxo_acervo.py` na raiz desta pasta são entradas
de compatibilidade; encaminham aos executores em `manutencao/`.

A comparação institucional usa
`scripts/analises/avaliar_referencia_ufes.py INSTANCIA REFERENCIA
--resultado-alns ... --saida ...xlsx`. Ela reavalia os dois horários com o mesmo
modelo UFES e exporta a tabela, sem iniciar uma busca.
