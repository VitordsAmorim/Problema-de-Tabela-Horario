# Entrega 2 · Ganho de qualidade entre 180 e 480 s na UFES

O professor Edmar indicou **480 s**, especialmente para explorar o BRKGA. Dar o mesmo
orçamento total ao ALNS e ao BRKGA permite medir quanto cada método ganha com os três
minutos adicionais de 180 a 360 s e os dois minutos adicionais de 360 a 480 s.

| Campo | Configuração do piloto |
|---|---|
| Máquina | VIXNBK235659 dedicada, uma thread e uma execução por vez |
| Treino | `ALG_20232`, `ALG_20241`, `ALG_20251`, `VIX_20232`, `VIX_20241`, `VIX_20251` |
| Avaliação reservada para a entrega final | `ALG_20252`, `ALG_20261`, `ALG_20262`, `VIX_20252`, `VIX_20261`, `VIX_20262` |
| Sementes de busca propostas para o piloto | `76381011`, `76381012`, `76381013`, comuns aos dois métodos. Conferir com os manifestos das duas máquinas antes de congelar o lote |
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
4. Manter **480 s para ambos** como prazo proposto para a avaliação oficial. Se o tempo
   até o piso e as curvas motivarem um teste de horizonte diferente no ALNS, declarar a
   hipótese, usar sementes novas no treino e registrar o horizonte escolhido antes de
   consultar as reservadas. O lote principal usa as dez sementes de avaliação acordadas,
   distintas das sementes deste piloto.

**Saída.** Um relatório de treino com a cobertura das 36 buscas, trajetórias, parâmetros
efetivamente usados, hashes das iniciais, tempos debitados e a decisão sobre o prazo e o
horizonte. As tabelas históricas a 180 s continuam identificadas com sua revisão, máquina
e sementes de origem. Os novos ganhos entre marcos vêm das 36 trajetórias do mesmo lote.
