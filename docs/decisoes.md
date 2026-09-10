# Decisões do projeto

> Registro das decisões metodológicas, abertas e fechadas. Substitui o
> `decisoes_abertas.md`, aposentado em 2026-09-03: ele já não tinha nenhuma decisão em
> aberto e o que restava nele era uma ordem de execução com números vencidos, que
> contradiziam o `PENDENCIAS.md` por um fator de 4,5 na parede da campanha.
>
> **Divisão de papéis entre os arquivos de documentação:**
>
> | Arquivo | Contém |
> |---|---|
> | `decisoes.md` (este) | O que foi decidido, quando, o que foi descartado. Índice por identificador. |
> | `CHANGELOG.md` | O porquê completo, com os números medidos e as alternativas. Registro cronológico. |
> | `PENDENCIAS.md` | O trabalho em aberto que as decisões geram. **Fonte única de backlog.** |
>
> **Convenção de identificadores.** D1, D2, ... são estáveis e **não reaproveitados**: um
> número usado por uma decisão fechada não volta a ser usado por outra. D1 a D9 estão
> fechadas; D10 a D14 estão abertas; D15 está fechada; a próxima decisão é **D16**.
>
> Cada decisão em aberto traz as opções, a recomendação e a origem de cada número (arquivo,
> linha ou comando). Nenhum número aqui é estimado sem marcação explícita.

---

## Decisões em aberto

Quatro, todas migradas em 2026-09-03 da seção 5 do `roteiro_dissertacao.md`, onde estavam
desde julho sem identificador e fora do registro de decisões. A correção importa: até esta
data o `decisoes_abertas.md` declarava "nenhuma decisão em aberto", o que era falso.

### D14: orçamento por avaliação

**Aberta em 2026-09-03, e reescrita em 2026-09-04 depois de a evidência mudar duas vezes.**
Em 03/09 o orçamento subiu de 100 para 200 iterações, sob a premissa de que o SNR cresceria
com o horizonte. Na mesma noite, uma medição com n = 5 sugeriu o contrário (que o SNR cai) e
eu registrei isso como conclusão. **A varredura de 300 avaliações com n = 10 não sustenta
nenhuma das duas leituras:** os intervalos de bootstrap sobre as sementes se sobrepõem em
todos os cinco horizontes, nas duas instâncias. Os números estão no
[`PENDENCIAS.md`](PENDENCIAS.md).

**Por que a decisão está travada: o motivo MUDOU em 04/09.** O diagnóstico original era o
artefato de `PYTHONHASHSEED`, que respondia por 64% da variância residual da `ALG_20232` a 100
iterações, e a ordem prescrita era fixar a variável, refazer a medição e só então decidir.
**As duas primeiras etapas foram cumpridas e não destravaram nada:** a variável está fixada nos
dois wrappers e nos dois launchers desde 04/09, e a segunda varredura, com 180 avaliações já
sob `PYTHONHASHSEED=0`, manteve todos os intervalos de bootstrap sobrepostos. O bloqueio migrou
de instrumento para desenho: com as **3 configurações fixas** do `medir_snr.py`, o
$\sigma_{config}$ tem **2 graus de liberdade** e salta entre execuções, então a curva de SNR
não separa horizontes por falta de configurações, não por ruído de hash nem por falta de
sementes. Destravar a D14 depende do item `[ALTA]` de amostra aleatória de configurações no
`medir_snr.py`, promovido no mesmo dia por essa evidência.

**Opções, quando a medição vier.** (a) 100 iterações, que é o valor anterior e o único já
exercitado numa campanha completa. (b) O horizonte de SNR máximo, se a curva limpa mostrar um.
(c) Manter 200, com justificativa de proximidade ao regime de 20 min da avaliação final, não
de SNR.

**Trade-off.** A parede é linear no horizonte, agora com custo por iteração medido em cinco
pontos (2,06 a 2,29 s por iteração por avaliação): 2400 avaliações custam ~73 h a 200
iterações, ~37 h a 100 e ~18 h a 50. Contra os horizontes curtos, o risco é sintonizar num
regime que a avaliação final não vive, e a `VIX_20232` mostra o problema espelhado: ela
**satura** em FO 11 com o `default` em 10 de 10 sementes a partir de 200 iterações, então
horizonte longo mata o sinal dela, enquanto horizonte curto mata a semelhança com o regime
final.

**Recomendação: (a), 100 iterações, a menos que a medição limpa aponte um máximo claro em
outro ponto.** Razão: é o horizonte com campanha completa já rodada, custa metade da parede de
(c), e (c) perdeu a justificativa com que foi adotado. A escolha de (b) exige antes fechar a
saturação da `VIX_20232`, porque senão se estará escolhendo o horizonte que agrada a uma
instância que já não discrimina.

**Contrapartida que entra no texto de qualquer forma.** O `\sigma_{config}` da `VIX_20232` cai
de 1,91 em 25 iterações para 0,40 em 400, e as dez sementes convergem para o mesmo valor. Isso
é resultado sobre a instância, não sobre o método: ela é fácil demais para discriminar
configurações no orçamento longo.

### D10: rodar ou não o benchmark ITC-2007

**Opções.** (a) Rodar os operadores genéricos nas 21 instâncias `comp` do ITC-2007 como
validação externa. (b) Não rodar, e justificar explicitamente a opção por instâncias reais,
sustentando com baselines internos.

**Trade-off.** A favor de (a): validade externa, benchmark público consolidado, comparação
direta com a literatura de CB-CTT. Contra: o COMP-UFES **difere** do CB-CTT (turnos, aulas
fixas, laboratórios, obrigatórias e optativas, pesos ajustáveis por campus, as restrições
próprias RFt5 a RFt8), então rodar exigiria restringir o método aos operadores genéricos e
mapear a formulação, e o que se mede passa a ser uma versão amputada do método proposto.

**Recomendação: (b)**, com duas ressalvas registradas no texto. Primeira, a razão é de
orçamento e de validade: só a campanha de sintonia consome ~73 h de máquina, e uma rodada
sobre 21 instâncias com múltiplas sementes é outra campanha inteira, sobre um método que não
é o proposto. Segunda, se (a) for adotada, **nenhum valor de literatura para `comp01` a
`comp21` pode ser citado sem verificação na fonte primária**, e o gap tem de ser reportado
contra o melhor valor conhecido ou o limite inferior, não contra número lembrado.

**Quem decide:** a orientação. Responde a PP4.

### D11: qual é o escopo da contribuição central

**Opções.** (a) O portfólio de operadores dirigidos ao COMP-UFES (PP1). (b) A seleção reativa
de operadores (PP2). (c) As duas com peso igual.

**Trade-off.** Define a ênfase do texto e o desenho dos experimentos: (a) põe a análise de
sensibilidade no centro; (b) exige o comparativo entre modos de seleção, que está adiado, e
sem ele a afirmação fica sem evidência; (c) é o caminho mais confortável de escrever e o mais
fraco de defender, porque duas contribuições parciais competem pelo mesmo espaço.

**Recomendação: decidir depois da triagem de sensibilidade**, não antes. É ela que diz se o
portfólio dirigido tem contribuição mensurável. Decidir agora é escolher a narrativa antes da
evidência, que é exatamente o que a triagem existe para evitar. Se a triagem mostrar
contribuição clara dos operadores dirigidos, (a); se não, (b) passa a exigir a reativação do
comparativo entre modos.

### D12: GRASP com α reativo no construtivo entra na dissertação

**Opções.** (a) Implementar `percentual_elite` reativo no construtivo `fo_elite` e incluir no
escopo. (b) Declarar como trabalho futuro.

**Recomendação: (b)**, pela ressalva já registrada no `PENDENCIAS.md`: o mecanismo reativo
precisa de média sobre várias construções para estimar qualidade por escolha, e o construtivo
roda **uma vez** por instância. Só faz sentido dentro de um multi-start, o que muda o
construtivo, quando a contribuição declarada está no ALNS.

### D13: número de sementes na campanha final

**Opções.** (a) 10 sementes. (b) 30 sementes.

**Trade-off.** Com 10, o Wilcoxon pareado ainda alcança significância (o menor $p$ atingível
com $n = 10$ é da ordem de $10^{-3}$), mas o poder para efeitos pequenos é baixo e o
intervalo de confiança da média fica largo. Com 30, o custo triplica: a medição definitiva de
sensibilidade já é de 11,7 h de parede com 5 sementes, e a validação de transferência, de
3,3 h com 10.

**Recomendação: (a), ratificando o que já se pratica.** As dez sementes já estão adotadas de
fato na Tabela 3 do artigo (sementes 42 a 51) e no protocolo da validação de transferência.
Ratificar e registrar, com duas exigências: reportar tamanho de efeito junto com o $p$, e
declarar no texto que $n = 10$ limita o poder do teste. Subir para 30 só na comparação que
sustentar a conclusão principal, se ela ficar no limiar.

### Não é decisão: `unassigned_focused_destroy`

Manter ou descontinuar o operador estava listado como decisão no roteiro. Não é: a triagem de
sensibilidade mede a contribuição dele e responde empiricamente. O item está em
[`PENDENCIAS.md`](PENDENCIAS.md).

---

## Histórico das decisões fechadas

| ID | Data | Decisão | Entrada no `CHANGELOG.md` | Atestação do identificador |
|---|---|---|---|---|
| D1 | 2026-08-26 | Orçamento da campanha em 60 s por avaliação, com validação de transferência a 20 min por Wilcoxon pareado | "Orçamento de tuning fixado em 60 s, com validação de transferência" | Citada como D1 no `PENDENCIAS.md` |
| D2 | 2026-08-26 | Unidade do orçamento: tempo de parede, com o número de iterações registrado no log | "Orçamento contado em tempo, com iterações registradas" | Reconstruída por posição |
| D3 | 2026-08-25 | Artigo A3 reduzido à formulação V3 de janelas | "Artigo A3 reduzido à formulação V3 de janelas" | Reconstruída por posição |
| D4 | 25 ou 26/08 | Onde executar as rodadas: máquina Windows do autor | Registrada retroativamente em 2026-09-06, na entrada de 01/09 | Só a menção em prosa; **data não atestável** |
| D5 | 2026-08-26 | Conjunto de treino: 2 instâncias reais de 2023/2, separação treino/teste temporal, limitação declarada no texto | "Instâncias de treino: limitação aceita, e uma afirmação falsa corrigida" e "Conjuntos de treino e teste do irace, separação temporal" (25/08) | Citada como D5 no `PENDENCIAS.md` |
| D6 | 2026-08-26 | `ALG_20261` retirada do conjunto de teste por inviabilidade medida (1e12 em 3 sementes de 20 min) | "`ALG_20261` retirada do conjunto de teste por inviabilidade medida" | Citada como D6 no `PENDENCIAS.md` |
| D7 | 2026-08-26 | Confronto final reportado por instância (média, desvio, melhor, pior, gap); teste agregado adiado para quando o conjunto de teste crescer | "Reporte do confronto final: descritivo agora, teste agregado adiado" | Citada como D7 no `PENDENCIAS.md` |
| D8 | 2026-08-25 | Triagem de sensibilidade **antes** da sintonia, e a triagem só sobre o treino, porque ela altera o algoritmo | **Não localizada por título**; a justificativa está no item de triagem do `PENDENCIAS.md` | Citada como D8 no `PENDENCIAS.md` |
| D9 | 2026-09-02 | Cronograma de resfriamento do SA parametrizado pela razão de declínio $\rho = T_{final}/T_0$, da qual `taxa_resfriamento` e `temperatura_minima` passam a ser derivadas pelo orçamento em iterações: $T_{min} = \rho T_0$ e $\beta = \rho^{1/I}$ | "D9: cronograma de resfriamento parametrizado pela razão de declínio" | **ID explícito no título da entrada** |

**Alternativas descartadas na D9**, para não se perderem: reduzir os domínios de
`taxa_resfriamento` e `temperatura_minima` em vez de reparametrizar, e ligar o resfriamento
adaptativo de Kiefer. As duas estão registradas com os números na entrada do `CHANGELOG.md`.

---

## Rastreabilidade dos identificadores: ressalva

**Só a D9 carrega o identificador no próprio registro histórico.** As demais foram
reconstruídas em 2026-09-03, e a coluna de atestação acima diz como, uma por uma:

- **D1, D5, D6, D7 e D8** são seguras: o `PENDENCIAS.md` cita o número junto à origem do
  item ("decisão D1", "decisão D5", e assim por diante), e o conteúdo casa com a entrada
  correspondente do `CHANGELOG.md`.
- **D2 e D3** são inferência por posição. A única enumeração das oito decisões é a lista em
  prosa da versão de 26/08 do `decisoes_abertas.md` (recuperável com
  `git show 4234fd4:docs/decisoes_abertas.md`), que nomeia sete temas para oito
  identificadores: "orçamento e sua unidade" cobre dois deles. A ordem da prosa casa com a
  ordem dos números nos pontos verificáveis (D5 a D8), o que sustenta a inferência, mas ela
  **não é atestada por nenhum registro explícito**.
- **D4** não tinha registro localizável. O tema ("onde executar as rodadas") aparece só
  naquela lista em prosa, e o mais próximo de um registro é o rótulo "(máquina do usuário,
  Windows)" no bloco 1 da ordem de execução da mesma versão. **Registrada retroativamente em
  2026-09-06**, pelo que vigora: máquina Windows do autor, i5-1334U, 16 GB, Windows 11, Python
  3.11, `parallel = 6` e `PYTHONHASHSEED = 0`. A **data** segue não atestável, 25 ou 26/08, e
  isso fica declarado em vez de arbitrado.

**Regra a partir da D10:** a entrada do `CHANGELOG.md` que fecha uma decisão leva o
identificador no título, como a da D9 leva. Custa quatro caracteres e evita esta
reconstrução.

---

## Decisões fechadas que foram depois revistas

Decisão fechada não é imutável. Quando a evidência muda, a revisão vira nova entrada no
`CHANGELOG.md` e uma linha aqui. Estas foram revistas:

| O que a decisão fixou | Valor original | Valor vigente em 2026-09-05 | Quando mudou |
|---|---|---|---|
| Unidade do orçamento (D2) | Tempo de parede | **Iterações** | 2026-09-01 |
| Orçamento por avaliação (D1) | 60 s | **200 iterações**, com teto de segurança de 2400 s | 100 iterações em 01/09, 200 em 03/09 |
| `maxExperiments` (D1) | 3600 | **2400** | 1200 em 01/09, 2400 em 03/09 |
| `parallel` | 4 | **6** | não registrado |
| Parede estimada da campanha | 15 h | **~73 h**, calculada sobre 316 s por avaliação medidos no log de 01/09 | 03/09 |
| `mu` e `firstTest` | 20 e 5 | **20 e 10** | 03/09 |
| Tamanho do espaço de busca | 13 parâmetros | **10 parâmetros** | 4 saíram em 01/09, 2 na D9 e entrou `razao_declinio`; `selecao_reativa_delta` voltou ao espaço em 04/09 |

A revisão do orçamento não invalida a D1: o que ela fixou foi o **método** (sintonizar em
orçamento curto e validar a transferência para o orçamento final por teste pareado), e esse
método segue valendo. O que mudou foram os valores, e por medição.

---

## Lacunas conhecidas no registro histórico

Eram três, **todas fechadas em 2026-09-06** pela entrada retroativa do `CHANGELOG.md` na posição cronológica de 01/09. Ficam listadas porque a natureza de cada uma importa para quem auditar o registro:

1. **As decisões de 2026-09-01 não têm entrada no `CHANGELOG.md`.** Orçamento contado em
   iterações e saída de `selecao_reativa_b`, `selecao_reativa_delta`,
   `temperatura_inicial_modo` e `temperatura_inicial` do espaço de busca estão documentadas
   **apenas** nos comentários de `parameters.txt`, `scenario.txt` e `target_runner.py`. As
   justificativas ali são completas e com números medidos; falta a entrada no registro. Já
   reconhecido como "Nota de rastreabilidade" na entrada de 2026-09-02 do `CHANGELOG.md`.
2. **A queda de `maxExperiments` de 3600 para 1200 não tem entrada.** É um parâmetro do
   protocolo experimental que mudou por um fator de 3 sem registro. Presumivelmente parte do
   mesmo lote de 01/09, pela mudança de unidade, mas isso é leitura por contexto, não
   registro.
3. **A D4 não tem registro**, como a ressalva acima detalha.

## D15 — Sintonia a 740 iterações (10/09/2026, aprovada)

Aprovado pelo autor: novo cenário alns_reativo_740 com dez parâmetros; piso fixo
em 3, entrada de B=80–140 e kappa=1–10, prioridade 0–12, fração de piora em log.
O cenário de nove parâmetros fica preservado. Preparar 120 avaliações de treino
(12 configurações, cinco sementes, duas instâncias), sem iniciar a campanha pelo
agente. Código e iniciais congelados no piloto; análise de limites e avaliação
temporal aguardam seus resultados. Fundamentação no parecer de 10/09/2026.
