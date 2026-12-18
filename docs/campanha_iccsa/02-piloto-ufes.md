# Entrega 2 · Ganho de qualidade entre 180 e 480 s na UFES

O professor Edmar indicou **480 s**, especialmente para explorar o BRKGA. Dar o mesmo
orçamento total ao ALNS e ao BRKGA permite medir quanto cada método ganha com os três
minutos adicionais de 180 a 360 s e os dois minutos adicionais de 360 a 480 s.

| Campo | Configuração do piloto |
|---|---|
| Máquina | VIXNBK235659 dedicada, uma thread e uma execução por vez |
| Treino | `ALG_20232`, `ALG_20241`, `ALG_20251`, `VIX_20232`, `VIX_20241`, `VIX_20251` |
| Avaliação reservada para a entrega final | `ALG_20252`, `ALG_20261`, `ALG_20262`, `VIX_20252`, `VIX_20261`, `VIX_20262` |
| Sementes de busca do piloto concluído | `76381011`, `76381012`, `76381013`, comuns aos dois métodos e auditadas nas duas máquinas |
| Configurações herdadas | ALNS reativo `r02_elite004` (seleção a 180 s), BRKGA de uma chave `r02_elite002` (seleção a 600 s) |
| Tamanho e custo | 6 instâncias de treino × 3 sementes × 2 métodos = **36 buscas**. A 480 s, **4 h 48 min nominais**, mais verificações e persistência |

[Partições da UFES](../../config/ufes/protocolo.toml) · [Guia de experimentos](../EXPERIMENTOS.md).

## Um lançamento para o piloto

O [lançador dos pilotos](../../scripts/experimentos/pilotos_iccsa_vix.bat) congela revisão,
parâmetros e sementes e executa os dezoito pares em sequência. Cada método começa nove pares. Em cada instância,
alternar a ordem entre sementes e contrabalançar qual método começa entre as seis instâncias.
Uma retomada deve aproveitar os pares já certificados e manter a ordem prevista.

No ALNS, usar o mesmo objeto de inicial factível em cada uma das três sementes da
instância. Debitar a preparação e o custo da construção medido na VIX. A elite parte
de **30,362505**, tem temperatura mínima de **1,895995** e horizonte de **4.757 iterações**.
Manter esses parâmetros para que nesta
passagem só mude o tempo disponível. O ALNS registra a primeira vez que a temperatura
efetiva iguala o piso. A iteração zero identifica uma busca já iniciada no piso.
Para cada semente, `marcos_ufes.csv` informa a iteração e o instante no relógio total,
incluindo preparação e construção creditada. A coluna `situacao_piso` distingue o
alcance dentro e fora do prazo, o piso nunca atingido e os registros antigos sem
essa medição. O instante exato da expiração já conta como fora do prazo da busca.

No BRKGA, usar a referência de aulas fixas correspondente à mesma instância, a API C++ e
uma chave por aula. A preparação e a formação da população inicial consomem parte do
orçamento. Em ambos, a busca continua até o prazo e conserva os eventos da melhor grade factível.

## Leitura do ganho e decisão

1. Para cada busca, recuperar a menor FO factível disponível no relógio total até
   **180, 360 e 480 s**, inclusive. Contar como sem incumbente o marco em que ainda não
   havia grade factível. Verificar a factibilidade completa das grades guardadas e a
   concordância das seis parcelas da FO. Documentar falhas técnicas e execuções incompletas.
2. Para cada método, instância e contraste de tempo, contar as sementes que passaram a
   ter grade factível. Entre as que já tinham grade nos dois marcos, mostrar a redução
   absoluta de FO e sua mediana. Com FO inicial positiva, calcular também o ganho percentual
   `100 × (FO_anterior − FO_posterior) / FO_anterior`. Mostrar os pares disponíveis e as
   melhorias em 180 → 360, 360 → 480 e 180 → 480 s. Os três valores de uma semente
   pertencem a uma única trajetória.
3. Levar ao autor uma tabela por instância com cobertura e ganhos e uma curva por método.
   Como critério descritivo proposto, destacar se em ao menos duas das seis instâncias
   algum método obtém factibilidade adicional ou redução mediana de pelo menos 5% no
   último intervalo. Para o critério percentual, exigir duas sementes comparáveis em cada
   instância. Mostrar os valores individuais inclusive quando ficarem abaixo do limiar.
4. Usar os **480 s** do piloto como referência. Antes de fixar o limite comum da
   avaliação, testar tempos maiores nas seis instâncias de treino. Definir previamente
   os marcos e o que será considerado um ganho relevante. Medir o ganho adicional
   entre marcos na mesma trajetória e a cobertura por método e instância. Preservar
   as dez sementes da avaliação, distintas das usadas no treino.

**Saída.** Um relatório de treino com a cobertura das 36 buscas, trajetórias, parâmetros
efetivamente usados, hashes das iniciais, tempos debitados e a decisão sobre o prazo e o
horizonte. As tabelas históricas a 180 s continuam identificadas com sua revisão, máquina
e sementes de origem. Os novos ganhos entre marcos vêm das 36 trajetórias do mesmo lote.

## Resultado do piloto e hipótese térmica

As 36 buscas da revisão `2477d81` chegaram a uma grade factível. Aos 480 s, o ALNS
obteve FO menor nos 18 pares de treino. Entre 360 e 480 s houve melhora em 2/18 buscas
do ALNS e em 11/18 do BRKGA. Nenhum método atingiu o limiar descritivo de ganho mediano
de 5% em duas instâncias nesse intervalo. O orçamento comum de 480 s permite contabilizar
as melhorias tardias observadas. [Resultados por marco e instância](../../outputs/acervo/ufes/derivados/pilotos_iccsa_vix/selecionados/diagnostico_pilotos.json).

As células mostram a mediana da FO nas três sementes. As 36 buscas já tinham
grade factível aos 180 s. O ganho percentual é calculado dentro de cada semente
antes de tomar a mediana. No último intervalo, a maior mediana do BRKGA foi
4,26%, em Alegre 2024/1. As seis medianas do ALNS foram zero.

| Treino | ALNS 180 s | 360 s | 480 s | BRKGA 180 s | 360 s | 480 s |
|---|---:|---:|---:|---:|---:|---:|
| ALG_20232 | 1.315 | 1.305 | 1.295 | 1.570 | 1.555 | 1.550 |
| ALG_20241 | 115 | 115 | 115 | 230 | 220 | 215 |
| ALG_20251 | 730 | 725 | 720 | 960 | 930 | 930 |
| VIX_20232 | 135 | 135 | 135 | 300 | 270 | 265 |
| VIX_20241 | 35 | 30 | 30 | 200 | 185 | 180 |
| VIX_20251 | 530 | 530 | 530 | 755 | 725 | 720 |

As 18 buscas do ALNS atingiram o piso de 1,895995 na iteração 4.758. O primeiro piso
ocorreu entre 134,92 e 200,65 s, com mediana de 173,03 s e 11 ocorrências até 180 s.
O piloto mediu um único horizonte. Uma explicação possível para as poucas melhorias
tardias é que resfriar mais devagar favoreça a exploração no tempo restante. A comparação
interna abaixo mede diretamente o efeito de mudar esse parâmetro.

## Comparação pareada de horizontes no treino

Na VIX dedicada, executar 36 buscas de ALNS a 480 s, com a elite `r02_elite004`,
nas seis instâncias de treino. Comparar **H = 4.757 e H = 9.514** iterações. Usar as
mesmas três sementes novas (`76382011`, `76382012`, `76382013`) nos dois braços.
Cada horizonte começa nove dos dezoito pares. Somente H e a taxa geométrica dele derivada
mudam entre os braços. As seis grades de partida seguem as receitas e os hashes de
alocações do piloto. A revisão nova mede novamente a construção na VIX e debita o
mesmo custo aos dois horizontes em cada instância. A busca usa uma thread. Reservar
**4 h 48 min nominais**, mais a preparação e a certificação.

A decisão usa a melhor FO factível até 480 s. Em cada um dos dezoito pares, calcular
`100 × (FO_4757 − FO_9514) / FO_4757`. Obter a mediana das três diferenças percentuais
em cada instância. Escolher 9.514 somente quando as 36 buscas tiverem FO factível,
as 18 FO de referência forem positivas, pelo menos duas medianas atingirem 5% e a mediana
das seis medianas for estritamente positiva. Nos demais resultados completos, conservar
4.757. Informar diferenças absolutas também quando uma FO for zero. Ausência de medição
ou falha técnica requer recuperar a busca antes de aplicar a regra. Esse limiar é uma
decisão prática de treino. Com três sementes por instância, a escolha não constitui
uma estimativa confirmatória de superioridade.

Relatar os dezoito pares, a cobertura de cada horizonte, a FO aos 180/360/480 s e o
primeiro piso por execução. Um piso não atingido no prazo é uma observação censurada;
o instante de chegada fica indisponível para aquela busca. As curvas completas de
incumbentes, o custo debitado, a composição da FO e a validação ficam nos registros
individuais. As seis reservadas só entram na comparação oficial após o congelamento.
[Plano e auditoria da Brisingr](../../config/ufes/iccsa_horizontes.json).

Com a revisão de execução publicada e os pilotos preservados nos caminhos originais,
o Python da própria instalação aciona o estudo na raiz do checkout da VIX.

```powershell
.\.venv\Scripts\python.exe -m timetable.experiments.horizontes_iccsa conferir
.\.venv\Scripts\python.exe -m timetable.experiments.horizontes_iccsa executar
```

O modo `conferir` lê os arquivos e verifica a matriz. O modo `executar` ajusta as
variáveis de ambiente relançando o mesmo Python quando necessário, verifica a revisão
e o ambiente, audita as sementes no acervo da VIX e grava os resultados em
`outputs/ufes/alns/campanhas/horizontes_iccsa_vix/`. Uma retomada usa o mesmo comando,
preserva cada tentativa e confere os hashes dos recibos existentes. O relatório
`resumo_horizontes.json` identifica a decisão, o manifesto e a revisão do estudo.
O [executor](../../timetable/experiments/horizontes_iccsa.py) também aceita
`auditar-sementes` para consultar o acervo local e `status` para contar recibos publicados.

### Resultado do estudo térmico

A VIX executou os 18 pares na revisão `b61c3076`. As 36 grades passaram pela
reavaliação completa na Brisingr. A decisão congelada para o orçamento de 480 s
mantém **H = 4.757**. A tabela mostra a mediana da função objetivo (FO)
das três sementes em cada marco. A última coluna usa o ganho de H = 9.514, calculado
separadamente em cada par antes de tomar a mediana. FO menor indica melhor grade.

| Treino | H = 4.757 aos 180 / 360 / 480 s | H = 9.514 aos 180 / 360 / 480 s | Ganho pareado mediano aos 480 s |
|---|---:|---:|---:|
| ALG_20232 | 1.295 / 1.290 / 1.290 | 1.315 / 1.290 / 1.290 | 0,00% |
| ALG_20241 | 120 / 120 / 115 | 120 / 120 / 120 | −4,35% |
| ALG_20251 | 735 / 730 / 725 | 740 / 730 / 725 | 0,00% |
| VIX_20232 | 135 / 135 / 135 | 135 / 135 / 135 | 0,00% |
| VIX_20241 | 35 / 30 / 30 | 35 / 35 / 35 | 0,00% |
| VIX_20251 | 530 / 530 / 530 | 530 / 530 / 530 | 0,00% |

As 18 FO de referência foram positivas. H = 9.514 melhorou a FO em cinco pares,
empatou em seis e piorou em sete. Nenhuma instância atingiu o limiar de ganho
mediano de 5%, e a mediana das seis medianas foi 0%. Em VIX_20241, por exemplo,
duas sementes empataram e a terceira passou de 30 para 35.

Todas as buscas chegaram à temperatura mínima dentro do prazo. Dobrar H adiou
esse instante de 167,74 s para 338,89 s em mediana, sem o ganho de FO exigido pela
regra de treino. Os 18 pares e os marcos individuais permitem conferir a decisão.
[Dados do estudo térmico](../../outputs/acervo/ufes/derivados/pos_pilotos_iccsa_vix/selecionados/horizontes_ufes.json).

## Escolha da campanha e do prazo no treino

Em 18/12/2026, o autor aprovou dois lotes sequenciais nas seis instâncias de treino
da UFES. No primeiro, comparar as elites da VIX e do professor no ALNS e no BRKGA
de uma chave. São 240 buscas a 480 s, com dez sementes comuns (76384101–76384110)
e alternância da ordem das quatro configurações. Cada uma tem a procedência e o
hash dos parâmetros registrados. Medir na VIX o custo das mesmas iniciais e manter
o horizonte do ALNS em 4.757. O orçamento nominal do lote é de 32 horas.

Em cada método, vence a origem com mais grades factíveis nas 60 buscas. Se as
coberturas empatarem, calcular em cada instância a mediana das diferenças pareadas
de FO (professor menos VIX), usando as sementes em que as duas grades são factíveis.
Cada instância conta uma vez. Vence a origem favorecida em mais instâncias.
Mediana zero é empate naquela instância. Se faltar um par factível em alguma
instância para esse desempate, houver empate na contagem ou os métodos escolherem
origens diferentes, a fila registra o resultado e aguarda a decisão do autor.

Havendo acordo, a mesma campanha fornece as duas elites do segundo lote.
São 36 buscas a 960 s, com três outras sementes comuns (76384201–76384203),
totalizando 9 h 36 min nominais. Para cada método e instância, comparar o ganho
entre 480 e 720 s e entre 720 e 960 s na mesma trajetória. O intervalo qualifica
a instância se a cobertura aumentar ou se a redução percentual mediana da FO for
de pelo menos 5%, com ao menos dois pares com FO inicial positiva para essa mediana.
O prazo comum é o último marco que qualificar pelo menos duas instâncias para um
mesmo método. Se nenhum intervalo atender ao critério, adotar 480 s. Os recibos
preservam os dados por instância e semente.

[Elites do professor](../../config/ufes/iccsa_elites_professor.json) ·
[Executor do treino](../../timetable/experiments/treino_ufes_iccsa.py) ·
[Continuação e avaliação oficial](04-avaliacao.md#continuação-na-vix).
