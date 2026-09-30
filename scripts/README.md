# Executores do projeto

Este índice localiza os executores. Ambiente e comandos comuns ficam no
[guia principal de execução](../docs/EXECUCAO_WINDOWS.md); pastas, leitura e exportação
ficam no [guia principal de armazenamento](../outputs/README.md).

| Pasta | Finalidade |
|---|---|
| `dados/` | Gerar e validar instâncias e referências institucionais UFES |
| `experimentos/` | Estudos congelados, orçamentos e estudo fatorial |
| `analises/` | Comparação institucional, planilhas, figuras e reexportação |
| `manutencao/` | Ambiente, acervo, verificações e gerenciador de testes rápidos |

| Tarefa | Entrada | Guia |
|---|---|---|
| Construir e executar ALNS | `python -m timetable.cli` | [Windows](../docs/EXECUCAO_WINDOWS.md) |
| Comparar a referência institucional | `analises/avaliar_referencia_ufes.py` | [Dados](../data/pacotes_instancias/README.md) |
| Validar a regressão Toy | `manutencao/validar_fluxo_acervo.py` | [Controle Toy](../docs/EXECUCAO_WINDOWS.md#conferir-a-toy) |
| Verificar documentação | `manutencao/verificar_consistencia_docs.py` | [Documentação](../README.md#guias) |
| Executar sintonia | `../tuning/irace/bin/run_irace.ps1` | [Experimentos](../docs/EXPERIMENTOS.md) |
| Selecionar conjuntamente elites de várias rodadas UFES | `../tuning/irace/bin/selecionar_elites.py` | [Seleção no treino](../docs/EXPERIMENTOS.md#seleção-conjunta-das-rodadas-ufes) |
| Executar pilotos e sintonia ITC | `experimentos/itc_piloto_sintonia.py` | [ITC](../docs/ITC2007.md) |
| Comparar a integração BRKGA/ALNS na Toy e comp01/02 | `experimentos/brkga_piloto.py` | [BRKGA](../docs/BRKGA_E_CPLEX.md#brkga) |
| Medir modelos UFES e preparar piloto CPLEX/ALNS/BRKGA | `experimentos/cplex_piloto.py` | [CPLEX](../docs/BRKGA_E_CPLEX.md#cplex-ufes) |
| Exportar solução oficial ITC | `analises/consultar_resultado.py --exportar-itc` | [Exportação ITC](../outputs/README.md#exportar-solução-itc) |
| Exportar os melhores horários do irace | `analises/gerar_horarios_irace.py` | [Horários irace](../outputs/README.md#horários-das-melhores-execuções-do-irace) |
| Fechar ou transferir resultados | `manutencao/fechar_campanha.py`, `manutencao/acervo.py` | [Acervo](../outputs/README.md) |
| Localizar campanhas e reconstruir índice | `manutencao/organizar_outputs.py --indice` | [Outputs](../outputs/README.md) |
| Migrar uma cópia de layout histórico | `manutencao/migrar_outputs_historicos.py` | [Outputs](../outputs/README.md) |
| Migrar para caminhos estáveis e soluções construtivas | `manutencao/reorganizar_outputs.py --aplicar` | [Migração](../outputs/README.md#migrar-outro-checkout) |
| Ler registros (inclusive V1/V2) sem nova busca | `analises/consultar_resultado.py REGISTRO` | [Registros](../outputs/README.md#registros) |
| Consultar metadados ou avaliações do irace | `analises/consultar_irace.py PASTA` | [Registros](../outputs/README.md#registros) |
| Guardar explicitamente um slot temporário em ZIP | `manutencao/exportar_teste.py DESTINO.zip` | [Testes](../outputs/README.md#testes) |

`teste_rapido.py` e `validar_fluxo_acervo.py` na raiz desta pasta são entradas
de compatibilidade; encaminham aos executores em `manutencao/`.

`rodar_campanha.ps1` é o orquestrador fornecido pelo autor, preservado byte a byte neste
caminho (necessário à resolução da raiz). Seu padrão aponta para `irace_final_vix_01`, já
arquivada: não usá-lo para retomá-la com o código atual. O teste de existência de
`resultado_irace.json` nesse script não valida a rodada. Campanhas novas seguem o
[protocolo vigente](../docs/EXPERIMENTOS.md).

Geradores em `dados/` reescrevem instâncias e derivados; validadores conferem os
arquivos existentes. Não executar geradores como teste de sanidade durante uma campanha.

## Destinos de saída

A estrutura por problema, método e uso (`testes`, `campanhas`, `irace`) é definida no
[guia principal de armazenamento](../outputs/README.md). Ali também estão os comandos
para consultar registros, exportar horários, localizar campanhas e migrar layouts antigos.
Diagnósticos de custo, SNR e confronto usam [slots gerenciados](../outputs/README.md#testes)
por padrão; `--saida` permite um destino explicitamente escolhido. O renderizador de
documentação gera HTML/PDF em `docs/gerados/`, fora dos resultados experimentais.

## Planos de sintonia e comparação

A CLI de módulo `python -m timetable.experiments.comparacao.cli --help` coordena os
quatro casos ALNS/BRKGA × UFES/ITC. Inclui auditoria de entradas, geração de modelo de plano,
conferência, preparação, execução/retomada, irace, seleção, avaliação congelada e análise.
O [protocolo e os comandos](../docs/EXPERIMENTOS.md#campanhas-comparaveis-de-alns-e-brkga)
explicam as decisões ainda necessárias antes de uma campanha preservada.


Para medir o orçamento antes do irace, `experimentos/pilotos_comparacao.ps1` oferece
`-Etapa Conferir/Executar/Resumir` e `-Problema itc/ufes/ambos`. Executa ALNS e BRKGA
sequencialmente, só no treino, com iniciais de diagnóstico e saídas descartáveis no
slot `desempenho`. O padrão é 60 segundos e uma semente. Ver
[piloto de orçamento](../docs/EXPERIMENTOS.md#piloto-de-orcamento-na-maquina-de-execucao).
