# Plano experimental do ICCSA 2027 na VIX

Na UFES, a pergunta é quanto o ALNS reativo e o BRKGA de uma chave ganham ao prolongar
a busca com as configurações já selecionadas. O professor Edmar indicou **480 s** para
o piloto, pensando especialmente no BRKGA. O autor quer avaliar tempos maiores nas
seis instâncias de treino antes de fixar o mesmo limite para os dois métodos.
No ITC-2007 CB-CTT/UD2, a pergunta
principal compara esses dois métodos após sintonia própria a **78 s**. O estudo secundário
pergunta qual BRKGA entrega melhores grades após sintonizar cada representação, de uma e de
duas chaves por aula, com o mesmo prazo por busca. A revisão de uma chave
acrescenta esforço de sintonia a esse braço, registrado separadamente.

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

**Seleções do BRKGA.** A seleção de uma chave terminou com 630 buscas e 590 grades
factíveis. A primeira colocada obteve 65/70 grades, o que mantém a seleção
[inconclusiva](03-sintonia-itc.md#revisão-de-uma-chave-após-comp05).
A seleção de duas chaves começou em 17/12/2026 na VIX, em `b61c3076`. O comando
abaixo identifica essa execução. Conferir a ocupação em
[Pendências](../PENDENCIAS.md) antes de qualquer retomada.

```cmd
cd /d "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario" && ".venv\Scripts\python.exe" -m timetable.experiments.pos_pilotos_iccsa selecao --braco brkga_duas_chaves
```

Uma retomada usa o comando da etapa na mesma revisão. A avaliação
exige uma vencedora única com 70/70 grades
factíveis no treino em cada braço. Empate no primeiro posto ou cobertura
incompleta devolve a decisão ao autor. Os recibos da preparação e a comparação
com os pilotos estão no [histórico da revisão](01-preparacao.md#ordem-de-execução-na-vix).

## Novo treino de uma chave no ITC

A [revisão de comp05](03-sintonia-itc.md#revisão-de-uma-chave-após-comp05) substitui
apenas a próxima sintonia e seleção de uma chave. Aguardar o encerramento da
seleção de duas chaves em `b61c3076`, conferir seus 630 recibos, o resumo e a
ausência de processos de busca. Com a VIX livre, avançar a `development` até
`0166e80d4177798a76a5ee71f4211836beb43e56`, revisão publicada que corresponde à
tabela de transição. Preservar as pastas originais, a DLL, a venv e os recibos
de transição. A nova coleta usa a calibração original da VIX.

Conferir o ambiente, as origens, o orçamento e as reservas no CMD, sem iniciar buscas.

```cmd
cd /d "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario" && ".venv\Scripts\python.exe" -B -m timetable.experiments.revisao_comp05 conferir
```

Quando houver uma janela dedicada, o comando abaixo repete as conferências e
encadeia apenas o racing e a seleção revisados. Encerra após o resumo do treino.

```cmd
cd /d "C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario" && ".venv\Scripts\python.exe" -B -m timetable.experiments.revisao_comp05 executar
```

Para dividir a janela, usar `racing` e depois `selecao` no lugar de `executar`.
Uma retomada repete o comando na mesma revisão e no mesmo ambiente. Os resultados
ficam em `outputs/itc/brkga/irace/`, nas pastas
`iccsa2027_itc_vix_78s_brkga_uma_chave_rcl3` e
`iccsa2027_itc_vix_78s_brkga_uma_chave_rcl3_selecao`.
O custo adicional nominal é **13 h** de racing mais **1 h 31 min por candidata**
distinta na seleção. Com nove candidatas, seriam 26 h 39 min antes das despesas
operacionais. A quantidade efetiva depende das novas elites.

O [executor](../../timetable/experiments/revisao_comp05.py) recusa buscas fora
da VIX. O modo `conferir` da Brisingr valida os planos e o cenário R local.
O comando antigo `pos_pilotos_iccsa avaliacao` aponta para a seleção inconclusiva.
Após encerrar o treino revisado, a [continuação da campanha](04-avaliacao.md#continuação-na-vix)
conduz o treino da UFES e verifica as três seleções antes de abrir as reservadas.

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
| Oficial UFES, dois métodos | 120 | 480 s (estimativa) | 16 h |
| Oficial ITC, ALNS e BRKGA de uma chave | 140 | 78 s | 3 h 02 min |
| Oficial ITC, BRKGA de duas chaves | 70 adicionais | 78 s | 1 h 31 min |
| **Total das avaliações oficiais** | **330** | | **20 h 33 min** |

Os pilotos somaram 10 h 15 min 36 s nominais. As seis rodadas do irace consumiram
1.776 das 1.800 chamadas solicitadas (591 do ALNS, 599 de uma chave e 586 de duas
chaves). Cada braço tem nove candidatas. Cada seleção exige **630 buscas e
13 h 39 min nominais**. A Brisingr conferiu as seleções do ALNS e do BRKGA
de uma chave. A seleção de duas chaves ocupa uma janela separada.
O total de **20 h 33 min** pressupõe 480 s por busca na UFES. Rever a estimativa
após o estudo no treino. Medir separadamente a
validação, a gravação, a inicialização de processos e o tempo de parede.
