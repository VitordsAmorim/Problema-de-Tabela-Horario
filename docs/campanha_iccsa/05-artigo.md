# Entrega 5 · Das buscas às tabelas do ICCSA

O artigo do ICCSA receberá os resultados da nova campanha. Enquanto as buscas estão
pendentes, as tabelas do SBPO podem orientar o formato, os rótulos e a ordem das
instâncias. Identificar qualquer número aproveitado provisoriamente com a campanha de
origem e a indicação de substituição pendente. Guardar o manuscrito do SBPO como
referência da coleta que ele descreve.
[Pasta do artigo ICCSA](../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).

## Tabelas a preparar e conferir

| Tabela | Conteúdo que a nova coleta deve fornecer |
|---|---|
| Configurações e custo | Elites herdadas UFES e prazos de sua seleção. Nos três métodos ITC, parâmetros selecionados, números de chamadas, instâncias e sementes de cada fase. Máquina, corte temporal e regra de cobrança da inicialização. |
| Piloto de tempo UFES | Por instância e método, cobertura de factibilidade em 180, 360 e 480 s e redução da FO entre os marcos. Indicar as três sementes piloto na legenda ou no material de reprodução. |
| Avaliação UFES | Para cada instância dos dois campi, resumir as dez execuções de ALNS e BRKGA. Mostrar a referência Manual e os certificados MILP aplicáveis à mesma instância, versão do modelo e pesos. Identificar ótimo, limite inferior e eventual distância à referência. |
| Avaliação ITC | Para as sete instâncias finais, resumir factibilidade e FO das dez buscas por método em 78 s. Usar as mesmas linhas de BRKGA de uma chave para o contraste principal e para o contraste entre representações. |
| Síntese para o texto | Relatar efeitos por instância, dispersão entre sementes, cobertura e incerteza. Identificar nas comparações com a literatura o conjunto de instâncias, a medida publicada e o benchmark de cada máquina. |

Ao descrever o treino no artigo e na dissertação, recuperar a
[justificativa para manter a sintonia de duas chaves](03-sintonia-itc.md#justificativa-para-manter-a-sintonia-de-duas-chaves).
Relatar a seleção inconclusiva, o diagnóstico de `comp05` no treino e o custo
adicional efetivamente incorrido na revisão de uma chave. Distinguir o orçamento
de 78 s por busca do esforço acumulado de ajuste de cada versão.

## Fechamento da entrega

1. Conferir os 120 registros oficiais da UFES e os 210 do ITC contra o plano congelado.
   Revisar faltas de factibilidade e falhas técnicas com a classificação da
   [entrega de avaliação](04-avaliacao.md). Cada célula agregada deve remeter a um
   conjunto identificável de execuções ou a um certificado independente.
2. Listar as tabelas de resultados do artigo anterior e marcar seu destino no novo
   texto. Identificar as que serão atualizadas, as que servem de referência e as que
   pertencem exclusivamente à campanha antiga. Conferir resumo, discussão e conclusão
   contra os valores efetivamente publicados.
3. Gerar as tabelas LaTeX usadas em comum pelo ICCSA e pela dissertação no
   [diretório compartilhado de tabelas](../../Artigo_Dissertacao/tabelas/). Ao substituir
   dados, conferir também quais documentos incluem cada arquivo para preservar a edição
   histórica do SBPO. Atualizar os fontes do ICCSA e da dissertação onde couber,
   recompilar os documentos afetados e inspecionar tabelas, legendas e referências nos PDFs.
4. Entregar os PDFs e o índice de procedência com a revisão Git, a identificação das
   campanhas, as sementes e os hashes das entradas e configurações. Conferir que todo
   valor provisório no manuscrito de submissão foi resolvido e cada referência Manual
   ou MILP continua vinculada à fonte correta.

[Resumo da campanha](README.md) · [Análise prevista](04-avaliacao.md#análise-definida-antes-dos-resultados).
