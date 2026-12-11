# Entrega 1 · Acervo e preparação da VIX

Esta entrega prepara a revisão que rodará na VIXNBK235659 e identifica as evidências que
continuarão disponíveis na Brisingr. A preparação dos lançadores e a substituição do
checkout da VIX são atividades futuras. A janela de uso da VIX e o andamento das entregas
ficam no [registro do projeto](../PENDENCIAS.md).

## Acervo para estruturar o artigo

1. Inventariar as campanhas encerradas nas duas máquinas, inclusive as entregas recebidas
   fora do checkout da Brisingr. Para cada lote, identificar máquina, problema, método,
   revisão, sementes, orçamento, caminho da coleção e hash do manifesto ou dos arquivos.
   Usar o commit no Git como referência do código de cada coleta.
2. Manter na Brisingr as tabelas e resultados antigos usados como material provisório de
   edição, com uma observação nas tabelas de trabalho do ICCSA, por exemplo “Dados da
   campanha anterior do SBPO, usados para estruturar a tabela. Aguardando a coleta ICCSA”.
   As dez novas sementes comporão outra amostra. Identificar as quarenta sementes da
   comparação anterior pela campanha de origem.
3. Preservar os caminhos ainda consumidos pelo projeto para a referência Manual, os
   certificados MILP, as iniciais oficiais, os manifestos e as duas elites UFES.
   Identificar o que pode sair da área de trabalho pelos índices já existentes em
   `outputs/acervo/ufes/legacy/` e `outputs/acervo/itc/legacy/`. Quando houver
   necessidade de mover uma coleção, levar juntos índices, registros e objetos referenciados,
   conferir os hashes na Brisingr e verificar a leitura de uma solução de cada coleção.
   O inventário e o commit dispensam réplicas do código por campanha.

[Layout de saídas e acervo](../../outputs/README.md) ·
[Destino e modelo do artigo ICCSA](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).

## Publicação da revisão e instalação na VIX

1. Na Brisingr, desenvolver os lançadores na `development` e revisar o estado do
   checkout antes do commit. Testar a preparação do ambiente, a contabilidade do prazo,
   a retomada de uma interrupção e a distinção das representações do BRKGA. Rodar os
   controles Toy pertinentes, a regressão congelada e a verificação documental. Registrar
   o hash do commit e os resultados. Enviar a `development` ao remoto e apresentar o
   commit ao autor para aprovação da promoção à `main`.
2. Após a aprovação do hash, promover à `main`, publicar e conferir que o remoto contém
   a revisão destinada à campanha. Abrir a substituição da VIX somente com essa revisão
   disponível e com as evidências necessárias já conferidas na Brisingr.
3. Na VIX, identificar o checkout pelo caminho absoluto
   `C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario`, conferir o remoto,
   os trabalhos em andamento, alterações locais, arquivos ignorados e dependências ainda
   necessárias. Mostrar ao autor o alvo exato e o inventário antes da operação destrutiva.
   A pasta irmã `Timetabling\benchmark_machine`, os demais projetos e as instalações de
   Python, R e compilador ficam fora do alvo. Substituir o checkout confirmado por uma
   instalação limpa do commit publicado, inclusive com a remoção local dos lotes antigos
   já inventariados. Disponibilizar as entradas e iniciais que viajam fora do Git.
4. Preparar a `.venv` Python 3.11.9 a partir do lock, conferir R e irace para a sintonia,
   compilar e identificar a API C++ do BRKGA e o validador ITC. Conferir os hashes dos
   perfis, das entradas, dos pesos e das iniciais. No ITC, registrar as duas medições do
   benchmark informadas pelo autor na própria VIX, ambas de **78 s**. Na UFES, os custos
   creditados à construção devem ter comprovação local aplicável às iniciais utilizadas.

**Interação prevista.** Um lançamento de preparação na VIX deverá reunir as verificações
repetíveis e emitir um recibo com máquina, commit, versões, hashes e estado das referências.
A aprovação da promoção e a confirmação do alvo da limpeza são decisões distintas das
verificações automáticas. A saída desta entrega é o inventário referenciado na Brisingr e
o recibo de prontidão da VIX para o piloto.
