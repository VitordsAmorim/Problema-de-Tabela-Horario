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

## Execução a partir dos pilotos concluídos

A VIX concluiu as 288 buscas na revisão `2477d81`. A Brisingr recebeu o manifesto,
os três resumos ITC e o consolidado. Os quatro arquivos do ZIP estão nas pastas de
campanha indicadas no inventário. A VIX conserva as tentativas e os certificados.
[Procedência e SHA-256](../../outputs/acervo/ufes/derivados/pilotos_iccsa_vix/origem.json) ·
[Diagnóstico por busca e instância](../../outputs/acervo/ufes/derivados/pilotos_iccsa_vix/selecionados/diagnostico_pilotos.json).

Na revisão de execução `b61c3076`, a VIX concluiu o estudo térmico UFES e as duas
rodadas do racing do ALNS no ITC. O horizonte UFES ficou em **4.757**. O ALNS ITC
tem **nove candidatas** para a seleção. Os registros das duas etapas e as iniciais
de treino do ITC já estão na Brisingr.
[Estudo térmico](02-piloto-ufes.md#resultado-do-estudo-térmico) ·
[Rodadas do ALNS](03-sintonia-itc.md#resultado-do-racing-do-alns).

**Próxima janela na VIX.** Com a máquina disponível, usar o mesmo checkout
`b61c3076` e colar a linha abaixo no **CMD**. O segundo racing começa quando o
primeiro termina com sucesso. Os dois somam 1.200 chamadas solicitadas de 78 s,
ou 26 h nominais, mais a inicialização e a gravação. Cada rodada publica a
quantidade de chamadas que o irace efetivamente usou.

```cmd
cd /d "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario" && ".venv\Scripts\python.exe" -m timetable.experiments.pos_pilotos_iccsa racing --braco brkga_uma_chave && ".venv\Scripts\python.exe" -m timetable.experiments.pos_pilotos_iccsa racing --braco brkga_duas_chaves
```

Depois dos dois racings, somar as candidatas distintas de cada braço e reservar
**1 h 31 min por candidata**. A parcela do ALNS já soma 13 h 39 min. Na raiz do
checkout, a seleção dos três braços usa o comando abaixo. A etapa aceita também
`--braco alns`, `--braco brkga_uma_chave` ou `--braco brkga_duas_chaves` para
dividir a seleção entre janelas, depois de concluídos os três racings.

```cmd
".venv\Scripts\python.exe" -m timetable.experiments.pos_pilotos_iccsa selecao
```

Uma retomada usa o comando da etapa na mesma revisão. A avaliação
(`pos_pilotos_iccsa avaliacao`) exige uma vencedora única com 70/70 grades
factíveis no treino em cada braço. Empate no primeiro posto ou cobertura
incompleta devolve a decisão ao autor. Os recibos da preparação e a comparação
com os pilotos estão no [histórico da revisão](01-preparacao.md#ordem-de-execução-na-vix).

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
| Estudo do horizonte UFES, seis instâncias e três sementes | 36 | 480 s | 4 h 48 min |
| Irace ITC, três cenários e duas rodadas | 6 × 300 chamadas solicitadas | 78 s | 39 h nominais |
| Seleção ITC, 14 instâncias e cinco sementes | 70 × C | 78 s | 1 h 31 min × C |
| Oficial UFES, dois métodos | 120 | 480 s | 16 h |
| Oficial ITC, ALNS e BRKGA de uma chave | 140 | 78 s | 3 h 02 min |
| Oficial ITC, BRKGA de duas chaves | 70 adicionais | 78 s | 1 h 31 min |
| **Total das avaliações oficiais** | **330** | | **20 h 33 min** |

Os pilotos somaram 10 h 15 min 36 s nominais. Com o estudo térmico e o racing do
ALNS concluídos, faltam **26 h** de racing BRKGA, **13 h 39 min** de seleção ALNS
e **20 h 33 min** de avaliação oficial, além de **1 h 31 min por candidata
distinta de cada BRKGA**, incluindo sua referência. A fila informa a quantidade ao
terminar os racings. Os valores são nominais. Medir separadamente chamadas efetivas,
validação, gravação, inicialização de processos e tempo de parede.
