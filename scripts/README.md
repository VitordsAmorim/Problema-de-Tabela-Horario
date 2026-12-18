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
| Teste integrado dos métodos ITC na Toy com validador oficial | [testar_metodos_itc.bat](manutencao/testar_metodos_itc.bat) |
| Diagnóstico das 21 instâncias ITC, 180 s para ALNS e BRKGA, validação e CSV | [diagnostico_itc_21.bat](experimentos/diagnostico_itc_21.bat) com `conferir` ou `executar` |
| Diagnóstico dos pilotos ICCSA no treino | `python scripts/analises/diagnosticar_pilotos_iccsa.py` lê os resumos e o manifesto. Com `--certificados`, confere na VIX as tentativas originais sem grade. Com `--salvar`, grava o diagnóstico no acervo de derivados. |
| Comparação BRKGA ITC de uma e duas chaves, 21 instâncias e seis sementes pareadas | `.\scripts\experimentos\comparar_chaves_itc.bat todas` inicia ou retoma 252 execuções, com 180 s por versão. Para um par isolado, use `comp01` no lugar de `todas`. [Parâmetros e CSV](../docs/ITC2007.md#comparação-de-uma-e-duas-chaves-no-brkga-itc) |
| Sintonia de 14 dias na UFES | No Ubuntu, [preparar as dependências](manutencao/preparar_irace_professor.sh) e executar [rodar_irace.py](experimentos/rodar_irace.py) com `python3`. No Windows, [preparar o ambiente](manutencao/preparar_irace_professor.bat) e usar o [BAT](experimentos/irace_professor_ufes.bat). [Guia usado na sintonia](https://github.com/VitordsAmorim/Problema-de-Tabela-Horario/blob/irace-ufes-14dias-python/docs/IRACE_PROFESSOR.md) |
| Campanhas ALNS/BRKGA | `python -m timetable.experiments.comparacao.cli --help` |
| Continuação na VIX após o treino ITC RCL 3–8 | `python -B -m timetable.experiments.continuidade_iccsa status` consulta o estado. `executar` inicia ou retoma os treinos UFES e, após as decisões, as avaliações oficiais. [Revisões e ordem dos lotes](../docs/campanha_iccsa/04-avaliacao.md#continuação-na-vix) |
| Transição e campanha após os pilotos ICCSA | [Conferir o checkout original](manutencao/conferir_transicao_iccsa.py) e usar o Python da venv com `-m timetable.experiments.pos_pilotos_iccsa`. [Comandos por janela](../docs/campanha_iccsa/README.md#execução-a-partir-dos-pilotos-concluídos) |
| Pilotos ICCSA na VIX, UFES a 480 s e ITC a 78 s | [pilotos_iccsa_vix.bat](experimentos/pilotos_iccsa_vix.bat) com `conferir`, `auditar-sementes`, `executar` ou `status`. [Ordem de sincronização e execução](../docs/campanha_iccsa/01-preparacao.md) |
| Comparação UFES de 24 h na VIX, ALNS e BRKGA pareados | [comparacao_ufes_vix_24h.bat](experimentos/comparacao_ufes_vix_24h.bat) com `conferir`, `preparar`, `executar`, `status`, `consolidar` ou `empacotar`. [Protocolo e resultados](../docs/EXPERIMENTOS.md#avaliação-comparativa-do-brkga-com-20-sementes) |
| Sequência VIX: ALNS → BRKGA API, cinco dias por método | `experimentos/iniciar_irace_ufes_5dias.bat`; aceita `conferir`, `status` ou `executar` (padrão), chamando diretamente o Python local |
| ALNS histórico selecionado no irace VIX, dez instâncias na Brisingr | `experimentos/rodar_alns_pos_irace.ps1 -Etapa Conferir` |
| ALNS `r02_elite004`, coleta provisória nas doze instâncias na Brisingr | `experimentos/rodar_alns_pos_irace.ps1 -Perfil r02-brisingr -Etapa Conferir` |
| irace BRKGA API: 24h ou semana, 180 s totais | `experimentos/irace_brkga_api.ps1 -Perfil 24h -Etapa Conferir` |
| Sintonia temporal UFES, 11 parâmetros conjuntos | `python -m timetable.experiments.comparacao.cli`, plano `config/ufes/alns_irace_11.json` |
| Reprodução da sintonia UFES a 740 iterações | `tuning/irace/bin/run_irace.ps1` |
| Seleção histórica UFES no treino | `tuning/irace/bin/selecionar_elites.py` |
| Diagnóstico pareado UFES no treino | `python -m timetable.experiments.diagnostico_alns --help` |
| Medir orçamento | `experimentos/pilotos_comparacao.ps1` |
| Estudo dos quatro construtivos, 100 sementes no treino | `experimentos/estudo_construtivos_ufes.py --conferir` |
| Comparação BRKGA UFES de uma ou duas chaves no treino | `experimentos/comparacao_chaves_brkga.ps1 -Etapa Conferir` |
| Lançador da coleta BRKGA em checkout isolado | `experimentos/iniciar_comparacao_chaves_brkga.bat` |
| Consulta visual ALNS UFES: doze reais e Toy | `experimentos/iniciar_consulta_excel_ufes.bat` |
| Factibilidade UFES, sem ALNS e sem reescrever entradas | `dados/verificar_factibilidade_ufes.py --help` |
| Avaliar os TXT manuais de Alegre com a FO da UFES | [avaliar_manual_ufes.py](analises/avaliar_manual_ufes.py) |
| Caracterização UFES compartilhada pelos textos | `analises/gerar_tabela_instancias_ufes.py --conferir` |
| Dispersão da FO na campanha histórica UFES de 48 h (artigo ICCSA) | `python scripts/analises/gerar_dispersao_ufes_iccsa.py` gera o PDF vetorial em português a partir dos CSVs locais das execuções e dos ótimos certificados. Com `--idioma en`, produz a figura em inglês em arquivo separado. |
| Curvas de FO por tempo nas 12 instâncias UFES (Figuras 2 e 3 da versão SBPO) | `python scripts/analises/gerar_curvas_temporais_artigo.py alns` ou `python scripts/analises/gerar_curvas_temporais_artigo.py brkga --raiz-dados ../brkga_api_uma_chave_r02_vix_180s_5sementes`. O gerador mantém o caminho de saída da versão SBPO. A raiz indicada contém a pasta `outputs/` do pacote transferido. |
| Lote legado ALNS UFES: 20 sementes, 180 s de busca, térmico de 740 | `experimentos/executar_alns_ufes.py --conferir` |
| Lote MILP: CPLEX/HiGHS/GLPK | `experimentos/milp_lote.py` |
| Referência exata UFES na Toy e nas doze reais, até 1 h por solver e instância | [executar_referencias_exatas_ufes.bat](experimentos/executar_referencias_exatas_ufes.bat) com `conferir` ou `executar` |
| Tempo até o ótimo, 14 pares HiGHS/GLPK na Brisingr, 3 h por par | O mesmo BAT com `conferir --complementar` ou `executar --complementar` |
| Executar os três solvers exatos na Toy, 180 s por solver | `experimentos/executar_exatos_ufes.bat`; `--conferir` apenas valida ambiente e referência |
| Consultar registro / irace | `analises/consultar_resultado.py`, `analises/consultar_irace.py` |
| Exportar Excel/CSV | `analises/reexportar_resultado.py` |
| Horários irace | `analises/gerar_horarios_irace.py` |
| Regressão Toy | `manutencao/validar_fluxo_acervo.py` |
| Conferir documentação | `manutencao/verificar_consistencia_docs.py` |
| Atualizar o caderno BRKGA UFES no volume 01 local | `analises/consolidar_guias.py --somente-brkga` |
| Ficha de parâmetros | `analises/gerar_planilha_parametros.py` |
| Catálogo opcional de operadores e pesos | `analises/gerar_catalogo_alns.py --saida ARQUIVO.xlsx` |
| Testes gerenciados | `manutencao/teste_rapido.py` |
| Localizar campanha | `manutencao/organizar_outputs.py --localizar NOME` |
| Fechar / transferir | `manutencao/fechar_campanha.py`, `manutencao/acervo.py` |

Protocolos e exemplos: [experimentos](../docs/EXPERIMENTOS.md).
Os BAT iniciam buscas por duplo clique; para apenas conferir, usar as opções dos
executores descritas nos guias. A referência Manual tem seus scripts e instruções
concentrados em [referencia_ufes](../outputs/ufes/referencia_ufes/README.md).
`rodar_campanha.ps1` é um executor congelado, não uma entrada para campanha nova.
Entradas de compatibilidade encaminham aos scripts correntes; não são implementações
duplicadas. Não executar geradores como teste nem editar código durante campanhas.
