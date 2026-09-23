# Documentação do projeto

Revisada em 18/09/2026. Começar pelo [README do projeto](../README.md).
Cada assunto tem um guia principal. Registros datados descrevem a revisão em que
foram produzidos; seus caminhos e resultados não são instruções para a versão atual.

## Guias operacionais

| Preciso de… | Documento |
|---|---|
| Instalar, verificar ou usar o segundo computador | [Execução no Windows](EXECUCAO_WINDOWS.md) |
| Entender o modelo, os construtivos e o ALNS | [Modelo e algoritmo](MODELO_E_ALGORITMO.md) |
| Usar o modelo, construção, ALNS e sintonia ITC-2007 | [CB-CTT/UD2](ITC2007.md) |
| Executar BRKGA e entender os decodificadores UFES/ITC | [BRKGA](BRKGA.md) |
| Instalar CPLEX opcional, conferir a formulação e executar UFES | [CPLEX UFES](CPLEX_UFES.md) |
| Conferir a validação da integração ALNS ITC | [Registro de 19/09/2026](ITC2007_VALIDACAO_ALNS_20260919.md) |
| Entender os parâmetros e justificar seus intervalos | [Espaço de busca](espaco_de_busca.md) |
| Preparar pilotos, irace e avaliação científica | [Experimentos](EXPERIMENTOS.md) |
| Planejar a sintonia UFES/ITC na segunda máquina, com etapas e prazos | [Plano de sintonia](PLANO_SINTONIA_UFES_ITC.md) |
| Entender coleções, revisões e retenção dos outputs | [Outputs compactos](OUTPUTS_COMPACTOS.md) |
| Salvar, exportar, fechar, copiar ou localizar resultados antigos | [Acervo](ACERVO_RESULTADOS.md) |
| Consultar premissas institucionais e a comparação com a UFES | [Dados e referências](DADOS_E_REFERENCIAS.md) |
| Encontrar a bibliografia local | [Referências bibliográficas](referencias/README.md) |
| Localizar executores por finalidade | [Scripts](../scripts/README.md) |
| Entender cenários atuais e testes curtos | [irace](../tuning/irace/README.md) |
| Localizar fontes dos dados UFES | [Pacotes institucionais](../data/pacotes_instancias/README.md) |

## Registros de validação e apoio à escrita

| Documento | Uso |
|---|---|
| [Migração UFES](MIGRACAO_UFES.md) e [evidências](validacao_migracao_ufes.json) | Estrutura entregue, compatibilidade e equivalência dos controles |
| [Decisões do projeto](../CHANGELOG.md) | Histórico metodológico; não é um guia de execução |
| [Auditoria do artigo de 15/09](auditoria_artigo_sbpo2026_20260915.md) | Diagnóstico daquela edição, preservado para revisão científica |
| [Ressalvas do pseudocódigo](RESSALVAS_PSEUDOCODIGO_ARTIGO.md) | Diferenças identificadas na edição de 15/09 |
| [Pseudocódigos](../Artigo_Dissertacao/pseudocodigos/README.md) | Fontes LaTeX e anotações da orientação |
| [Guia de citações](referencias/GUIA_CITACOES_ARTIGO.md) | Revisão bibliográfica local de 14/09 e limites das citações |
| [Manifesto CB-CTT](../data/instances/itc2007/cb_ctt/MANIFESTO.md) | Procedência histórica dos 21 dados ITC preservados |
| [Controle Toy](../tests/fixtures/regressao_toy_740/README.md) | Referência congelada de solução e trajetória |

## Como manter

Atualizar o guia do assunto quando o comportamento mudar, conferindo os comandos contra o código.
Não abrir outro relatório datado para repetir a orientação operacional. Medições precisam de
data, parâmetros e procedência; resultados experimentais ficam nos manifestos e pacotes em
`outputs`, classificados em completas/parciais/em_andamento. O índice opcional é gerado
com `scripts/manutencao/organizar_outputs.py --indice` quando necessário.
`outputs/results` só aparece mediante publicação explícita de pacotes antigos.

Fontes de verdade UFES: `config/ufes/pesos_soft.toml` para pesos, `config/ufes/experimento.toml` para execução,
`tuning/irace/scenarios/alns_reativo_740_4inst/` para sintonia e os manifestos para cada experimento.
Documentação descritiva não substitui esses arquivos.

Conferir a documentação com `.\.venv\Scripts\python.exe
scripts/manutencao/verificar_consistencia_docs.py` e os testes em
`tests/experiments/test_consistencia_docs.py`. Conferir também os links dos READMEs
locais ao mover pastas. Não alterar a referência Toy ou manifestos para ajustar a prosa.

## Consolidação

Os antigos guias de arquitetura, ALNS, construtivos, reparos e contratos foram reunidos no guia
do modelo. Os roteiros, decisões e estudos foram consolidados em experimentos e espaço de busca.
Armazenamento, iniciais, fechamento e auditoria de artefatos estão no acervo.
A migração estrutural tem seu próprio registro de equivalência.
Preparação da segunda máquina está no guia Windows; questões institucionais estão no guia de dados.
O arquivo `PENDENCIAS.md` foi removido a pedido do autor, sem criar outro backlog geral.

Relatórios redundantes de correções concluídas e mensagens antigas foram retirados.
As auditorias acadêmicas listadas acima permanecem porque contêm análises distintas.
Para recuperar um documento versionado: `git log --all -- docs/NOME.md`, seguido de
`git show REVISAO:docs/NOME.md` com a revisão anterior à remoção.
Na limpeza posterior de outputs, o acervo anterior e o manifesto de migração foram
preservados em ZIP externo; entradas necessárias foram separadas dos resultados. As subpastas `guias/` e `historico/` ainda podem conter
artefatos não Markdown; sua presença não significa documentação operacional paralela.
Em 17/09, a instalação foi concentrada no guia Windows e o roteiro completo do irace
no guia de experimentos. O README principal passou a apresentar o projeto e seu teste Toy.
