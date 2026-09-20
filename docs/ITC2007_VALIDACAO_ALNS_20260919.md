# Validação da integração ALNS ITC — 19/09/2026

Registro da implementação independente CB-CTT/UD2. O guia operacional está em
[ITC2007.md](ITC2007.md). Os resultados abaixo são exploratórios, produzidos no
checkout durante o desenvolvimento, sem representar uma campanha científica commitada.

## Correção e preservação

- Suíte completa: **955 testes aprovados**, em 368,18 s, Python 3.11.9 e
  `PYTHONHASHSEED=0`.
- Os 60 pares de operadores ITC (12 remoções × 5 reparos) preservaram as regras
  do modelo. Inserções, remoções e cópias foram confrontadas com avaliação completa.
- Execuções curtas nas 21 instâncias concordaram com o validador oficial, por
  restrição e componente. Os hashes das 21 entradas originais permaneceram válidos.
- Integração cobriu revisão Git isolada, referência à inicial, coleção compacta,
  exportação oficial e rejeição de inicial adulterada ou configuração UFES.
- A penalidade interna de faltantes não foi incorporada à FO oficial. Interrupção
  e limite de tempo conservaram a melhor factível.

Após a suíte, o teste de integração do fechamento R foi acrescentado e executado
com os testes direcionados de protocolo e documentação: **8 aprovados**. Ele exige
que o Rdata conserve avaliações, configurações e elites, e exercita caminhos com espaços.

No controle UFES Toy, as 740 iterações com sementes 42 reproduziram exatamente
solução, trajetória, FO, factibilidade e sequência dos **46.098 sorteios**.
A FO permaneceu **35**, integralmente em `estabilidade_horario`; os outros cinco
componentes permaneceram zero. Os 1.167 arquivos preservados de campanhas e
iniciais UFES mantiveram seus hashes.

O controle antes levou 2,358 s e depois 4,329 s. A máquina também executava o piloto
ITC durante a segunda medição; esses tempos não constituem comparação de desempenho.
As evidências estão em `outputs/ufes/alns/testes/diagnostico/atual/controle_antes.json`
e `controle_depois.json`. São slots substituíveis de diagnóstico.

## Pilotos de orçamento

Inicial explicitamente construída com semente 42; ALNS com semente 7, perfil base,
teto de 120 s, mesma inicial em ambos os horizontes. Todas as finais foram factíveis.
Os tempos abaixo são os do ALNS na execução de 360 iterações, antes da suíte completa.

| Instância de treino | FO inicial | FO em 60 iterações | FO em 360 iterações | Tempo (s) |
|---|---:|---:|---:|---:|
| comp01 | 606 | 136 | 33 | 0,830 |
| comp02 | 327 | 298 | 221 | 3,897 |
| comp03 | 381 | 290 | 204 | 5,774 |
| comp04 | 711 | 229 | 141 | 8,817 |
| comp05 | 3471 | 2436 | 886 | 2,121 |
| comp06 | 988 | 429 | 288 | 8,299 |
| comp07 | 1097 | 431 | 272 | 12,109 |

360 iterações e B=60 permitem seis atualizações reativas e constituem o orçamento
provisório da sintonia piloto. Não foram definidos como orçamento da avaliação final.
Os horizontes têm cronogramas de resfriamento próprios; a rodada de 60 não é um
prefixo da rodada de 360, e a diferença de FO não isola apenas a duração da busca.

## Protocolo da sintonia

O protocolo foi fixado antes de observar as avaliações: treino comp01–comp07,
validação comp08–comp14 e avaliação final comp15–comp21. O irace usa semente 1942;
a comparação base/elite usa sementes 31 e 47, pareadas por inicial e orçamento.
Seu critério é a média das razões FO_elite/max(1, FO_base), menor que 1.

As instâncias finais participam dos testes de correção, mas suas FOs não participam
da escolha de parâmetros. A campanha final competitiva permanece por executar após
congelar revisão, configuração, orçamento e repetições.

## Resultado da validação pareada

As **84 avaliações do irace** e as **28 execuções de validação** completaram o
orçamento e conservaram finais factíveis. A elite venceu 10 dos 14 pares, perdeu
quatro e obteve média das razões elite/base de **0,886343**. Portanto, foi aceita
pelo critério previamente fixado. Essa média de razões não é a razão entre somas
de FO e é sensível aos valores pequenos, como os de comp11; não prova significância.

| Instância | Base, seed 31 | Elite, seed 31 | Base, seed 47 | Elite, seed 47 |
|---|---:|---:|---:|---:|
| comp08 | 134 | 142 | 138 | 117 |
| comp09 | 213 | 194 | 203 | 213 |
| comp10 | 176 | 158 | 194 | 183 |
| comp11 | 4 | 1 | 6 | 4 |
| comp12 | 635 | 670 | 672 | 648 |
| comp13 | 176 | 167 | 161 | 174 |
| comp14 | 158 | 152 | 189 | 146 |

Os parâmetros escolhidos estão em
[`piloto_sintonizado.toml`](../config/itc2007/cb_ctt/piloto_sintonizado.toml),
perfil opcional consumido por `--config`. Ele foi derivado após concluir o estudo;
o perfil base permanece disponível para reproduzir a comparação.

O estudo reúne **126 execuções** (14 pilotos, 84 de sintonia e 28 de validação)
em uma coleção, sem JSON individual por execução. A pasta completa, incluindo os
arquivos da recuperação descrita abaixo, ocupa 926.517 bytes em 18 arquivos.
As 14 iniciais compartilhadas ficam fora dessa contagem e são referenciadas por hash.
Os resultados estão em `outputs/itc/alns/testes/desempenho/atual/`, especialmente
`resumo.json`, `parametros_recomendados.json`, `irace.Rdata` e `resultados/colecao.sqlite3`.
Esse é um slot substituível de testes, não uma campanha científica preservada.

## Recuperação do fechamento do piloto

As 84 avaliações reais terminaram, mas o lançador confundiu o retorno de `irace()`
(tabela de configurações) com o histórico completo e sobrescreveu o primeiro Rdata.
O problema foi corrigido: o arquivo criado pelo próprio irace é conservado e
`getFinalElites()` recebe seu caminho. Dumps de falha passam a ficar na pasta do estudo.

Os 84 envelopes, custos e grades permaneceram íntegros na coleção. O histórico Rdata
foi recuperado por reprodução do racing com esses custos medidos. Cada chamada foi
conferida contra instância, semente e os oito parâmetros efetivamente recebidos pelo
ALNS; a reprodução aceitou exatamente as 84 chamadas, na mesma ordem, e a mesma elite.
Não houve nova busca nessa recuperação. Os tempos do replay medem apenas sua execução,
não o ALNS; os tempos originais continuam nos envelopes e no log da execução real.

A conferência das fontes recompôs o hash anterior desfazendo em memória somente as
correções do lançador e a extração da etapa de validação. Assim, foi possível confirmar
que algoritmo, parâmetros e entradas medidos continuaram inalterados. A recuperação
fica explicitada em `recuperacao.json`, com hashes do código antes/depois e dos custos.
Os arquivos do slot com falha foram movidos para a nova execução, sem duplicar a coleção.

O Rdata recuperado é evidência deste piloto exploratório; a campanha científica deve
ser executada pela revisão commitada corrigida, produzindo seu Rdata diretamente.
