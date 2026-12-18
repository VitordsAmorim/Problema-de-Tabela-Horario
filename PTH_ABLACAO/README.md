# Ablação do ALNS na VIXNBK235659

O estudo mede o efeito da escolha de operadores e do reaquecimento no treino ITC e UFES.
A ablação entra no fim da fila da **VIXNBK235659**. A campanha de reserva docente no
servidor da UFES tem cronograma e resultados independentes.

## Como rodar tudo

1. Extraia `PTH_ABLACAO.zip` em um diretório local novo fora do checkout em uso.
   O exemplo abaixo supõe que o BAT extraído ficou em `C:\Estudos\PTH_ABLACAO\`.
2. Na VIX, abra o **Prompt de Comando** na raiz do repositório que contém a fila atual.
   O lançador usa o CPython 3.11.9 da `.venv` dessa raiz. O validador oficial exige `g++`
   no PATH ou em `C:\Strawberry\c\bin`. Mantenha a VIX ligada à energia, com pelo menos
   2 GiB livres. O executor mantém o Windows ativo durante as buscas.
3. Indique o executável original do benchmark da VIX. Na primeira instalação, informe os
   PIDs dos dois processos confirmados na fila atual da VIX. Os números abaixo correspondem
   à fila em andamento no momento da preparação. O segundo argumento do BAT identifica a
   raiz da fila. Se você escolheu outra pasta para o pacote, ajuste o caminho do BAT.

```bat
set "ITC_BENCHMARK=%CD%\..\Timetabling\benchmark_machine\benchmark_my_windows_machine.exe"
set "VIX_ABLACAO_ESPERAR_PIDS=22740 9300"
"C:\Estudos\PTH_ABLACAO\iniciar_ablacao_alns.bat" aguardar "%CD%"
```

Mantenha o processo aberto. O modo `aguardar` confere a conclusão da fila e espera o fim
dos dois processos que a acompanham na VIX. Cada processo é identificado pelo PID e pela
hora de criação. Em seguida, o lançador confere as sementes e inicia o piloto e o estudo.
Para consultar o andamento, use o mesmo comando com `status` no lugar de `aguardar`.
Após uma interrupção, repita `aguardar` na mesma pasta. O lançador usa as identidades salvas em
`outputs/ablacao_vix_01/fila/observadores.json` e reaproveita as buscas com recibo válido.
O ZIP contém o motor, as entradas, os pesos, as iniciais UFES e o fonte do validador.
O executável do benchmark fica com seus arquivos auxiliares na VIX. [Benchmark](benchmark/LEIA-ME.txt).

| Modo | O que faz |
|---|---|
| `aguardar` | Entrada da campanha na VIX. Acompanha a fila a partir da raiz informada e inicia a coleta quando liberada. |
| `testar` | Executa testes descartáveis em `.tmp/`, sem benchmark e sem publicar buscas. |
| `completo` ou `retomar` | Equivalem a `aguardar` no BAT, com a mesma raiz da fila como segundo argumento. |
| `conferir` | Diagnóstico manual após liberar a máquina. Confere ambiente, hashes, espaço, carga, benchmark e compilador. |
| `piloto` | Exige liberação da fila e auditoria das sementes. Mede o benchmark, prepara as iniciais e executa o piloto. |
| `executar` | Execução manual após a liberação da máquina e a aprovação do piloto. Conclui o estudo e gera relatórios. |
| `status` | Mostra a situação da fila e os recibos do piloto e do estudo, inclusive durante a coleta. |
| `relatorio` | Recalcula os relatórios a partir dos recibos do estudo, com o executor parado. |

A execução é sequencial. A trava de processo pertence à pasta. Não iniciar cópias paralelas
ou outra campanha no computador. Cada busca validada publica um recibo atômico com hash.
Uma busca interrompida é refeita por inteiro. Um recibo divergente interrompe o fluxo.
Preserve a pasta inteira, inclusive `outputs/`. Não edite o protocolo para forçar retomada.
Os resultados não são enviados a outros computadores, ao GitHub ou ao Drive.

## Plano prévio

| Problema | Treino | Sementes do estudo | Sementes do piloto | Limite total |
|---|---|---|---|---|
| ITC-2007 UD2 | comp01 a comp14 | 197423001 a 197423010 | 197423021 a 197423023 | benchmark remedido na VIX |
| UFES | ALG e VIX de 20232, 20241 e 20251 | 197423101 a 197423110 | 197423121 a 197423123 | 480 s |

O benchmark tem de indicar o mesmo limite nas duas novas medições na VIX. Com os 78 s
observados anteriormente nessa máquina, as 840 buscas ITC
e as 360 da UFES somam **66 h 12 min**. O piloto acrescenta **2 h 47 min 24 s** com esse
limite, além da preparação e das validações. A soma nominal é de **68 h 59 min 24 s**.
Separe aproximadamente quatro dias se a medição for semelhante. O tempo de construção
da inicial, medido uma vez no computador da campanha, é debitado de cada limite total.
O ITC constrói com semente 42 e verifica as oito parcelas e o total com o validador oficial.
Na UFES o construtivo fo_gulosa_cpp deve reproduzir a grade e os custos do manifesto.
A revisão do motor e os hashes dos arquivos estão em `integridade.json`.

Cada bloco de instância e semente contém U, U+, K, K+, R e R+. As seis ordens de Williams
alternam as posições das variantes. Cada posição aparece uma ou duas vezes por variante
nas dez sementes de cada instância. A ordem é independente do desempenho observado.
O piloto usa comp05 e ALG_20251, com três sementes por variante, totalizando 36 buscas.
Uma grade inválida, um erro de prazo ou a ausência de disparos em todo o piloto impede
o início do estudo. O piloto não participa das inferências nem escolhe parâmetros.

- **U** sorteia independentemente com reposição em cada grupo.
- **K** é uma adaptação da seleção de Kiefer et al. ao nosso portfólio. Começa com pesos
  unitários. A cada 100 iterações, aplica 84% do peso anterior e 16% da recompensa média.
  Um novo recorde recebe 30 pontos. Uma grade aceita pela primeira vez recebe 15 se
  melhorar a corrente ou 18 se piorar. Os demais casos recebem zero. A grade inicial
  integra o histórico. As aulas indistinguíveis do ITC são comparadas por disciplina,
  sala, dia e período. No reparo, multiplica-se a recompensa média pela razão entre o
  tempo da referência e o do operador. Os tempos usam a primeira média positiva do
  segmento e suavização de 0,16 nas seguintes. A razão vale 1 até haver os dois tempos.
  O peso de um operador sem uso é mantido. Referências temporais são greedy_repair no
  ITC e 2stage_best_repair na UFES.
- **R** usa integralmente a seleção reativa original, incluindo sorteios iniciais sem
  reposição e pontuação das candidatas rejeitadas. O [perfil](perfil.json) documenta
  as configurações r01_elite004 do ITC e r02_elite004 da UFES e os horizontes de
  5.738 e 4.757 iterações. Compartilhar parâmetros sintonizados para R pode favorecê-la.
- **+** habilita um único reaquecimento entre 40% e 80% do tempo disponível à busca
  após descontar a construção. Exige 20% dessa duração sem melhorar a incumbente.
  A temperatura passa para √(T₀ × T) após o resfriamento da iteração. A taxa seguinte,
  o tamanho de remoção, os seletores e as grades são preservados. A regra difere da de
  Kiefer, que também restaura o limite de remoção.

## Resultados e interpretação

`outputs/ablacao_vix_01/` contém ambiente, benchmark, preparo, ordens, aprovação do piloto,
protocolo e comprovante final (`conclusao.json`). Em `outputs/<itc ou ufes>/alns/campanhas/ablacao_vix_01/`,
`piloto/recibos/` e `estudo/recibos/` são independentes. Cada recibo contém a grade,
a trajetória de melhorias, os custos, os tempos, os movimentos, as frequências, as
probabilidades iniciais e de cada atualização, além do eventual reaquecimento.
A medição de tempo até a melhor solução inclui o custo da construção.

Cada pasta `estudo/` recebe `buscas.csv`, `analise.json` e `relatorio.md`. A análise por
problema usa as médias das dez sementes por instância. O custo menor é preferível.
O teste global de Friedman usa 20 mil permutações dentro das instâncias. O Wilcoxon
bilateral exato exclui diferenças nulas e pressupõe simetria sob a hipótese nula.
Aplica-se Holm a 5% dentro de cada uma das três famílias, separadamente por problema.

1. Contrastes principais de R com U, R com K e R+ com R.
2. Contrastes complementares de U+ com U, K+ com K e R+ com K+.
3. Diferenças de ganhos com reaquecimento entre R e U, R e K, K e U.

Os relatórios trazem magnitude e direção dos efeitos. Na UFES, com seis instâncias,
o menor p bilateral pareado possível é 0,03125, superior ao primeiro limiar de Holm
de 0,01667. Não há como obter significância pareada ajustada a 5% nessa família com
esse desenho. Mais sementes reduzem a incerteza das médias. Não aumentam a quantidade
de instâncias. Com cobertura incompleta, a análise se limita à descrição dos casos
factíveis. Trata-se de sensibilidade no treino. As instâncias reservadas ficam fora do pacote.

## Como reconstruir o pacote

O [montador](montar.py) lê os blobs da revisão `0a29b5f4012098c882625630df7cd1fdcf8eaca8`.
Uma cópia dos fontes exportada por `git archive` também pode ser montada fora do checkout.
Para isso, a partir da raiz do repositório no Prompt de Comando, execute
`".venv\Scripts\python.exe" "C:\Estudos\PTH_ABLACAO\montar.py" --repositorio "%CD%"`.
O montador consulta os blobs no repositório e gera `motor/`, `integridade.json` e o ZIP
ao lado de `montar.py`. A entrega extraída do ZIP já está pronta para o lançador.
Os dois pontos de integração do ALNS ficam na
cópia do motor. Os modelos, avaliadores, pesos e arquivos de instâncias mantêm os bytes
da revisão. Uma mudança futura no projeto exige revisão explícita do pacote e nova
validação antes da coleta. Não mescle resultados de pacotes ou computadores distintos.
