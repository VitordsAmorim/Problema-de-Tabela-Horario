# Entrega 3 · Sintonia temporal do ITC na VIX

Esta etapa entrega três configurações selecionadas, cada uma acompanhada do plano,
resultado do irace, reavaliação das elites e identificação da revisão executada. O benchmark da
VIXNBK235659 indicou **78 s por execução nas duas medições** informadas pelo autor.
Esse é o orçamento total de cada chamada do irace, da seleção e da avaliação final do ITC.

## O que precisa estar decidido antes da fila

1. Medir a vazão no treino (`comp01`–`comp14`) na revisão da campanha, a 78 s e com
   uma thread. Usar as iniciais ITC salvas com hash e custo de construção medido na VIX.
   Para o ALNS, estimar o horizonte térmico e a faixa do período de atualização reativa.
   Para **cada** BRKGA, medir decodificações e gerações completas e derivar sua faixa de
   população. Usar a mesma API C++, compilação e decodificação em Python, identificando
   a versão do decodificador de cada representação.
   O piloto cobre as **14 instâncias de treino**, com
   perfis leve, de referência e amplo em cada método e as sementes de busca
   `862601` e `862602` em todos os braços. Conferir as sementes no inventário
   antes do congelamento. São 14 × 3 perfis × 2 sementes × 3 braços = **252 chamadas**,
   ou **5 h 27 min 36 s** nominais. Registrar factibilidade, tempo da primeira grade,
   melhor FO aos 78 s e iterações ou gerações completadas. Usar esses dados para fixar
   os domínios e verificar se a inicialização cabe no prazo de cada instância.
2. Fixar os espaços do ALNS (nove parâmetros) e dos dois BRKGAs (cinco por versão).
   Usar os três resumos de calibração produzidos pelo lançador, um por braço na sua
   pasta. A sintonia precisa usar o mesmo código medido, ambiente e DLL que geraram a
   calibração. O orquestrador posterior pode chamar a revisão preparada na VIX.
   Manter as condições operacionais e o protocolo de racing comparáveis. Congelar o
   número de rodadas, o teto de chamadas por rodada, as sementes do irace e as de seleção.
   A proposta prevê duas rodadas independentes por cenário e cinco sementes novas de busca
   para reavaliar as elites. As dez sementes oficiais ficam reservadas à entrega seguinte.
   Preparar planos novos com 78 s explícitos e conferir o limite efetivo nos recibos.
   A CLI e o arquivo de protocolo do piloto histórico ainda trazem valores padrão de 180 s.
3. Dimensionar a janela **antes do primeiro racing**. Se cada rodada puder fazer
   `N` chamadas, os três cenários com duas rodadas somam `6 × N × 78 s` nominais.
   Por exemplo, 200 chamadas por rodada representam 26 h de racing na fila inteira.
   O teto efetivo depende da janela disponível e da viabilidade do cenário no irace.
   Registrar chamadas solicitadas e realizadas por cenário. Orçar também verificações,
   pilotos, seleção e gravação. Com cinco sementes de seleção, cada configuração distinta
   reavaliada nas 14 instâncias de treino acrescenta 70 execuções, ou 1 h 31 min nominais.
   Se os dois pilotos, a sintonia e as duas avaliações oficiais precisarem caber em uma
   única janela de 60 h, executar as 200 chamadas de cada rodada excede o orçamento
   nominal no cenário de 480 s para a UFES. Os pilotos somam 10 h 15 min 36 s, o racing soma 26 h e as avaliações
   somam 20 h 33 min. Mesmo reavaliando apenas uma configuração por braço, a seleção
   acrescenta 4 h 33 min, totalizando **61 h 21 min 36 s** antes dos custos adicionais.

## Uma chamada de terminal para a fila de sintonia

Após a decisão do autor, o [lançador da VIX](../../scripts/experimentos/fila_iccsa_vix.bat)
recebe uma pasta em `outputs` com dois arquivos JSON. Guarde as decisões junto aos dados
da campanha para preservar a revisão que mediu os pilotos.

- `itc.json` contém `nome` da nova fila, `max_experiments` por rodada, `seeds_irace`
  (uma lista de sementes de rodada para cada chave `alns`, `brkga_uma_chave` e
  `brkga_duas_chaves`), `sementes_selecao` comuns, `sementes_final` com dez valores,
  `decisao_treino` e `justificativa_orcamento`. Os três braços usam o mesmo número
  de rodadas e o mesmo teto. Os resumos do piloto fornecem o domínio de cada braço.
- `ufes.json` contém a decisão sobre o prazo, o horizonte térmico e as dez sementes
  da avaliação, com a justificativa e os hashes do piloto. Consulte a
  [preparação dos planos UFES](04-avaliacao.md).

Na raiz do projeto, `scripts\experimentos\fila_iccsa_vix.bat conferir "pasta das decisões"`
confere as listas de sementes e as rodadas. Antes de preparar a fila, o modo
`auditar-sementes` permite conferir essas novas sementes no acervo de cada computador.
O modo `executar` inicia ou retoma a fila
após conferir ambiente, pilotos e auditoria local. Cada seleção precisa produzir uma
vencedora elegível antes que o executor prepare as referências e abra as matrizes oficiais.
As três sintonias usam a seguinte ordem.

| Ordem | Cenário | O que a seleção produzirá |
|---|---|---|
| 1 | ALNS reativo ITC | Configuração para o contraste principal com BRKGA de uma chave |
| 2 | BRKGA ITC de uma chave por aula | Configuração usada nos dois contrastes |
| 3 | BRKGA ITC de duas chaves por aula | Configuração para o contraste entre representações após sintonia |

Em cada cenário, conferir o manifesto, executar as rodadas previstas em sequência e
guardar o arquivo Rdata do irace, as elites, as sementes e a contagem de chamadas.
Os diretórios de cada cenário e rodada devem ser distintos. O target usa a melhor FO
factível disponível no prazo e atribui o custo externo de $10^{12}$ quando nenhuma grade
factível chega a tempo. A construção creditada do ALNS e a população inicial do BRKGA
consomem parte dos respectivos 78 s.

No treino, o irace **gera, compara e elimina** configurações. Ainda nas mesmas instâncias
de treino, **apenas os finalistas** de cada cenário e sua referência competem
com sementes de busca novas, comuns às candidatas. Reunir as elites das rodadas, eliminar
duplicatas por parâmetros efetivos e selecionar pelo menor posto médio nos blocos
instância–semente. Para congelar a escolha, o fluxo requer vencedor sem empate na primeira
posição e com solução factível em todas as suas reavaliações. Se a regra não produzir
uma vencedora, devolver o diagnóstico antes de acessar as reservadas.

Uma interrupção técnica deve conservar as rodadas e reavaliações concluídas, seus recibos
e todas as tentativas. O mesmo acionamento da fila deve retomar a partir do estado
verificado. O usuário intervém quando o piloto exige uma decisão de domínio ou orçamento,
quando a seleção fica inconclusiva ou quando uma falha impede a retomada. A troca de
algoritmo na fila deve ocorrer automaticamente.

[Fluxo de sintonia e seleção no guia de experimentos](../EXPERIMENTOS.md#campanhas-comparáveis-de-alns-e-brkga) ·
[Partições do ITC no ICCSA](../../config/itc2007/cb_ctt/protocolo_iccsa.toml) ·
[Próxima entrega](04-avaliacao.md)
