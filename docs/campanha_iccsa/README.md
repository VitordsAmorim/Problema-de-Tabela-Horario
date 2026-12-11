# Plano experimental do ICCSA 2027 na VIX

Na UFES, a pergunta é quanto o ALNS reativo e o BRKGA de uma chave ganham ao prolongar
a busca com as configurações já selecionadas. O professor Edmar indicou **480 s**, pensando
especialmente no BRKGA. Adotar o mesmo limite total para os dois permite comparar a qualidade
que cada método entrega pelo mesmo tempo de máquina. No ITC-2007 CB-CTT/UD2, a pergunta
principal compara esses dois métodos após sintonia própria a **78 s**. O estudo secundário
pergunta qual BRKGA entrega melhores grades após sintonizar cada representação, de uma e de
duas chaves por aula, com o mesmo esforço computacional disponível.

O autor executou o benchmark duas vezes na VIXNBK235659 e obteve 78 s nas duas vezes.
O limite vale para **uma execução em uma instância**, inclusive quando o irace a solicita.
As avaliações oficiais usam **dez sementes de busca inéditas por instância e método**,
comuns aos métodos comparados. O andamento e a ocupação da VIX são coordenados entre
os chats pelo [registro central de pendências](../PENDENCIAS.md).
[Registro do benchmark](../ITC2007.md#orçamento-do-itc-na-vix).

## Entregas e intervenções no terminal

| Entrega | Atividade | Resultado para o autor |
|---|---|---|
| [1 · Preparação](01-preparacao.md) | Inventariar o acervo nas duas máquinas, testar o executor e publicar a revisão. Preparar a instalação limpa na VIX após conferir o que já chegou à Brisingr. | Inventário enxuto e identificação da revisão, entradas, ambiente e máquina. |
| [2 · Piloto UFES](02-piloto-ufes.md) | Executar os dois métodos no treino com as configurações selecionadas e três sementes comuns. Ler cada trajetória em 180, 360 e 480 s. | Ganho de qualidade e de factibilidade por intervalo e por método. |
| [3 · Sintonia ITC](03-sintonia-itc.md) | Fixar os domínios e a janela a partir do piloto de vazão. Encadear os três cenários do irace e reavaliar os finalistas no treino com novas sementes. | Três configurações congeladas, com custo e procedência da escolha. |
| [4 · Avaliação oficial](04-avaliacao.md) | Executar os dois métodos na UFES e as três configurações no ITC com as dez sementes. Validar grades e consolidar as comparações previstas. | Resultados por instância e semente, magnitudes dos efeitos e referências. |
| [5 · Tabelas e manuscrito](05-artigo.md) | Substituir no ICCSA as tabelas provisórias pelos resultados validados e atualizar as tabelas compartilhadas com a dissertação. | Tabelas rastreáveis e PDFs conferidos. |

**Operação na VIX.** A coleta aguarda o fechamento dos itens de preparação no
[registro de pendências](../PENDENCIAS.md). Após a liberação, a primeira chamada,
`scripts\experimentos\pilotos_iccsa_vix.bat executar`, reúne a
conferência do ambiente, o piloto UFES e as medições do treino ITC. Ao terminar, apresenta
as curvas UFES e as medições de vazão do ITC para dimensionar o custo do irace.
Nesse ponto o autor pode confirmar o prazo
UFES e o esforço de sintonia que cabe na janela da máquina, antes de conhecer resultados
de teste. A segunda chamada percorre ALNS, BRKGA de uma chave e BRKGA de duas chaves em
sequência, seleciona as configurações e executa as avaliações oficiais autorizadas. Empate
sem vencedor pela regra registrada, ausência de configuração elegível ou falha irrecuperável
devolvem a decisão ao autor. Recibos por etapa permitem retomar o trabalho concluído.
A [segunda chamada](../../scripts/experimentos/fila_iccsa_vix.bat) recebe a pasta das
decisões tomadas após os pilotos. A VIX poderá trabalhar por 12, 24, 48 ou até 60 horas
ininterruptas. O autor determinará o teto de sintonia ao conhecer a vazão e dimensionar a
reavaliação das elites. A disponibilidade está confirmada e o início continua suspenso.
O comando de pilotos encerra após o relatório de treino.
As instruções de sincronização e conferência estão na [entrega 1](01-preparacao.md).

## Instâncias e escolha de parâmetros

| Problema | Treino | Teste |
|---|---|---|
| UFES | 2023/2, 2024/1 e 2025/1 em Alegre e Vitória. Piloto com as duas elites herdadas. | 2025/2, 2026/1 e 2026/2 nos dois campi. |
| ITC | `comp01`–`comp14` para piloto, irace e seleção das elites. | `comp15`–`comp21` para as três configurações congeladas. |

O ITC tem duas partições. No **treino**, o irace elimina candidatas e as elites disputam
com a configuração de referência nas mesmas 14 instâncias, com sementes novas comuns.
Essa reavaliação mede estabilidade às sementes dentro do treino. No **teste**, as
configurações já estão congeladas. Essa separação responde à
pergunta do artigo sobre o desempenho após a sintonia e mantém as sete instâncias finais
fora das decisões sobre domínio, orçamento e configuração. Apresentar resultados por
instância e declarar o alcance desse recorte ao comparar com artigos que usaram as 21.
[Partição UFES](../../config/ufes/protocolo.toml) · [Partição ITC do ICCSA](../../config/itc2007/cb_ctt/protocolo_iccsa.toml).

**Walace de Souza Rocha (2013).** Para escolher parâmetros, usou três ou quatro instâncias
que representassem graus de dificuldade fácil, intermediário e difícil. O trecho metodológico
não identifica seus números. O irace aparece nos testes iniciais do *simulated annealing*
isolado. Na comparação final, executou cada variante dez vezes em cada uma das 21 instâncias,
com sementes distintas e limite de **324 s** indicado pelo benchmark de sua máquina.
[Dissertação, seções 5.3–5.4, pp. 50–52](<../referencias/Dissertação-Wallace Souza Rocha.pdf#page=51>).

**Kiefer, Hartl e Schnell (2017).** Variaram um parâmetro por vez e compararam a penalidade
média de cinco execuções por instância nas 21 `comp`. Repetiram o ajuste até estabilizar a
escolha. Na avaliação do ALNS, usaram **dez execuções em cada uma das mesmas 21 instâncias**
e **480 s** dados pelo benchmark do equipamento deles.
Adotamos dos dois trabalhos as dez repetições e a relação entre prazo e máquina.
A divisão entre treino e teste é uma decisão deste estudo.
[Artigo, seções 4.1–4.3, especialmente p. 272](../referencias/ALNS_Kiefer.pdf#page=18) ·
[DOI](https://doi.org/10.1007/s10479-016-2151-2).

## Custo de máquina

| Bloco | Quantidade de buscas | Prazo por busca | Tempo nominal sequencial |
|---|---:|---:|---:|
| Piloto UFES, seis instâncias e três sementes | 36 | 480 s | 4 h 48 min |
| Piloto de vazão ITC, 14 instâncias, três perfis e duas sementes por braço | 252 | 78 s | 5 h 27 min 36 s |
| Irace ITC, três cenários, proposta de duas rodadas por cenário | Até 6 × N chamadas | 78 s | Até 6 × N × 78 s |
| Seleção no treino ITC, 14 instâncias e cinco sementes propostas | 70 × C | 78 s | 1 h 31 min × C |
| Oficial UFES, dois métodos | 120 | 480 s | 16 h |
| Oficial ITC, ALNS e BRKGA de uma chave | 140 | 78 s | 3 h 02 min |
| Oficial ITC, BRKGA de duas chaves | 70 adicionais | 78 s | 1 h 31 min |
| **Total das avaliações oficiais** | **330** | | **20 h 33 min** |

`N` é o teto por rodada, igual nos três cenários,
e `C` soma as configurações de cada cenário que chegam à seleção, incluindo as referências
e removendo duplicatas dentro de cada cenário. Com **200 chamadas por rodada**, por
exemplo, os seis racings têm teto nominal de **26 h**. O número efetivo será fixado
conforme a vazão, os requisitos do irace e a janela disponível na VIX. O total oficial
mais os dois pilotos soma **30 h 48 min 36 s**. O comando dos pilotos reúne **288 buscas**
e ocupa **10 h 15 min 36 s nominais**. Acrescentar racing, seleção,
validação externa, gravação e eventuais retomadas ao reservar a máquina. As 70 buscas do BRKGA de
uma chave no ITC alimentam os dois contrastes.
