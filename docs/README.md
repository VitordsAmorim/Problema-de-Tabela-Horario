# Documentação do projeto

Revisada em 12/09/2026. Cada assunto tem um guia principal; os registros antigos de
desenvolvimento podem ser consultados no histórico Git, sem manter cópias paralelas em Markdown.

| Preciso de… | Documento |
|---|---|
| Instalar, verificar ou usar o segundo computador | [Execução no Windows](EXECUCAO_WINDOWS.md) |
| Entender o modelo, os construtivos e o ALNS | [Modelo e algoritmo](MODELO_E_ALGORITMO.md) |
| Entender os parâmetros e justificar seus intervalos | [Espaço de busca](espaco_de_busca.md) |
| Preparar pilotos, irace e avaliação científica | [Experimentos](EXPERIMENTOS.md) |
| Salvar, exportar, fechar, copiar ou localizar resultados antigos | [Acervo](ACERVO_RESULTADOS.md) |
| Consultar premissas institucionais e a comparação com a UFES | [Dados e referências](DADOS_E_REFERENCIAS.md) |
| Consultar a reorganização UFES e sua validação | [Migração UFES](MIGRACAO_UFES.md) |
| Encontrar a bibliografia local | [Referências bibliográficas](referencias/README.md) |

## Como manter

Atualizar o guia do assunto quando o comportamento mudar, conferindo os comandos contra o código.
Não abrir outro relatório datado para repetir a orientação operacional. Medições precisam de
data, parâmetros e procedência; resultados experimentais ficam nos manifestos e pacotes em
`outputs`, com os resumos selecionados em `outputs/results`.

Fontes de verdade: `config/ufes/pesos_soft.toml` para pesos, `config/ufes/experimento.toml` para execução,
`tuning/irace/scenarios/alns_reativo_740/` para sintonia e os manifestos para cada experimento.
Documentação descritiva não substitui esses arquivos.

## Consolidação

Os antigos guias de arquitetura, ALNS, construtivos, reparos e contratos foram reunidos no guia
do modelo. Os roteiros, decisões e estudos foram consolidados em experimentos e espaço de busca.
Armazenamento, iniciais, fechamento, auditoria de artefatos e migração estão no acervo.
Preparação da segunda máquina está no guia Windows; questões institucionais estão no guia de dados.
O arquivo `PENDENCIAS.md` foi removido a pedido do autor, sem criar outro backlog geral.

Relatórios de correções concluídas, auditorias superadas e mensagens antigas foram retirados.
Para recuperar um documento versionado: `git log --all -- docs/NOME.md`, seguido de
`git show REVISAO:docs/NOME.md` com a revisão anterior à remoção.
Na limpeza posterior de outputs, o acervo anterior e o manifesto de migração foram
preservados em ZIP externo; entradas necessárias foram separadas dos resultados. As subpastas `guias/` e `historico/` ainda podem conter
artefatos não Markdown; sua presença não significa documentação operacional paralela.
