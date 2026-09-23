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
| Executar pilotos e sintonia ITC | `experimentos/itc_piloto_sintonia.py` | [ITC](../docs/ITC2007.md) |
| Comparar a integração BRKGA/ALNS na Toy e comp01/02 | `experimentos/brkga_piloto.py` | [BRKGA](../docs/BRKGA.md) |
| Medir modelos UFES e preparar piloto CPLEX/ALNS/BRKGA | `experimentos/cplex_piloto.py` | [CPLEX](../docs/CPLEX_UFES.md) |
| Exportar solução oficial ITC | `analises/consultar_resultado.py --exportar-itc` | [ITC](../docs/ITC2007.md) |
| Fechar ou transferir resultados | `manutencao/fechar_campanha.py`, `manutencao/acervo.py` | [Acervo](../docs/ACERVO_RESULTADOS.md) |
| Localizar campanhas e reconstruir índice | `manutencao/organizar_outputs.py --indice` | [Outputs](../outputs/README.md) |
| Ler registros V1/V2 sem nova busca | `analises/consultar_resultado.py REGISTRO` | [Formato compacto](../docs/OUTPUTS_COMPACTOS.md) |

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

## Horários das melhores execuções do irace

`analises/gerar_horarios_irace.py` lê os `irace.Rdata` de uma campanha concluída,
seleciona o menor custo observado **por instância de treino** e exporta o layout
tradicional: salas com capacidade, aulas com número de alunos, professores e
currículos, com cores por disciplina. Usa Python/openpyxl/pandas já presentes no
lock e `Rscript` para ler Rdata. Não depende de Node nem do runtime do Codex.

```powershell
.\.venv\Scripts\python.exe scripts/analises/gerar_horarios_irace.py `
    outputs/ufes/alns/completas/sintonia/irace_final_vix_01 `
    --saida outputs/ufes/alns/completas/sintonia/irace_final_vix_01/derivadas/irace_final_vix_01_20260917/02_horarios_e_restricoes.xlsx `
    --sobrescrever
```

Se R não estiver no PATH, informar `--rscript "C:/Program Files/R/R-4.6.1/bin/Rscript.exe"`.
Para um relatório novo, usar outro destino e omitir `--sobrescrever`.
O modo de atualização exige as mesmas alocações e componentes da FO, conserva as
demais abas e guarda uma cópia anterior em `evidencias/historico/`. Relatórios novos
incluem resumo da FO, alocações e análise detalhada por instância.

O comando confere fontes, iniciais e Rdata por SHA-256. Campanhas novas exportam a grade
original capturada, sem executar o solver. Em campanhas antigas, reutiliza as reproduções
compatíveis de `evidencias/reproducao_<instancia>.json`, reavaliando-as com o código
congelado. Se ausentes, executa uma reprodução por instância, com orçamento e
semente históricos, no Python exigido pela campanha; não executa novo racing nem
reconstrói iniciais. Recusa custo divergente, incompletude e violação dura.
A procedência e hashes do Excel/gerador ficam em `evidencias/exportacao_horarios.json`.

Empates usam rodada, ID da configuração, semente e par em ordem crescente. O menor
custo individual não identifica a configuração com melhor média. Grades originais
não armazenadas pelo target-runner não podem ser recuperadas a partir do custo:
o arquivo identifica explicitamente as reproduções. A campanha congelada não muda.

## Destinos de saída

Execuções seguem `outputs/<ufes|itc>/<metodo>/<estado>/<campanha>/`.
`organizar_outputs.py --por-problema` planeja a migração; somente
`--executar --processos-conferidos` move arquivos e confere hashes.
`--indice` reconstrói o catálogo.
Diagnósticos de custo, SNR e confronto usam slots gerenciados por padrão; `--saida`
continua permitindo um destino explicitamente escolhido. O renderizador de documentação
gera HTML/PDF em `docs/gerados/`, fora dos resultados experimentais.
