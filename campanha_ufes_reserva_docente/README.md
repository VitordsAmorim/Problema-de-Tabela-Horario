# Campanha UFES com reserva docente

Esta pasta contém o código, as instâncias, os pesos, os cenários do irace e os fontes de publicação necessários à coleta de ALNS e BRKGA. Pode ser copiada sozinha para a máquina da UFES. A medição usa uma máquina e uma busca por vez. O resultado final fica em `outputs/entrega_ufes.zip` dentro desta pasta.

## Executar na máquina da UFES

Em Ubuntu x86-64, a partir da raiz do repositório ou do diretório que contém a pasta copiada, execute:

```bash
bash campanha_ufes_reserva_docente/iniciar.sh
```

O primeiro uso prepara o Python privado, instala as dependências de `requirements-lock.txt`, confere o irace, verifica a compilação dos dois manuscritos, compila o BRKGA e inicia a campanha. O mesmo comando retoma a partir dos recibos validados. Use um terminal persistente da máquina (por exemplo, uma sessão `tmux`) para uma coleta de vários dias. A janela de 14 dias inclui interrupções a partir da abertura do estado oficial.

A máquina precisa ter Python 3 com suporte a venv, g++, R 4.6.1 (no PATH ou em `/opt/R/4.6.1`), e LaTeX com `latexmk`, BibTeX, abnTeX2, LNCS, português e as fontes dos manuscritos. O primeiro preparo requer acesso aos pacotes Python e R.

Para fazer só a conferência de instalação, use `bash campanha_ufes_reserva_docente/preparar.sh`. Para consultar a coleta, inclusive de outro terminal:

```bash
python3 campanha_ufes_reserva_docente/rodar.py status
```

Os registros de cada etapa ficam em `outputs/logs/`. Depois de iniciar, mantenha o mesmo caminho, a máquina, a venv e o conteúdo da pasta. Os caminhos das novas iniciais e o checkpoint do R pertencem a essa execução. Os SHA-256 de `integridade.json` identificam os arquivos distribuídos. O manifesto de cada inicial identifica a instância, o modelo, os pesos e a semente. A base Git consta de `origem.json`.

## Regra de disponibilidade

Em `INTROINFO 2 Larice Alex 2 2 40 L`, Larice ministra todos os encontros de INTROINFO. Alex fica reservado em cada um desses períodos. Uma aula ministrada por Alex ou outra reserva de Alex no mesmo período inviabiliza a grade. A mesma regra vale para todos os nomes adicionais quando aparecem mais de dois. Janelas e sobrecarga contam apenas as aulas efetivamente ministradas. A sala, os currículos, as fixações, os turnos e as seis parcelas da FO seguem a formulação UFES da revisão de origem.

A restrição está no domínio, na inserção e remoção de aulas e na busca dos dois métodos. O avaliador completo reconstrói a ocupação a partir do cadastro de disciplinas. A FO de uma solução manual só é publicada quando a grade passa por essa validação.

## Protocolo

| Etapa | Execução |
| --- | --- |
| Iniciais de treino | Alegre e Vitória em 2023/2, 2024/1 e 2025/1. Quatro construtivos, 100 sementes (1001 a 1100) por método e instância. Seleção por menor FO factível de `fo_gulosa_cpp` e menor semente no empate. A máquina regenera a grade selecionada e mede seu custo. |
| Piloto local | Uma busca de 180 s por método nas seis de treino. Horizonte térmico pela mediana das iterações observadas. Os limites superiores de B e da população são calibrados com o tempo de busca efetivamente disponível. |
| Sintonia | Para cada método, duas rodadas independentes de irace com orçamento solicitado de 750 avaliações por rodada, 180 s por busca. Todas as elites distintas e a referência histórica são comparadas de novo, sob o modelo corrigido, em seis instâncias e cinco sementes comuns. As 100 h por método incluem racing e esta seleção. O irace registra a quantidade efetiva ao fechar blocos. |
| Confirmação | Duas finalistas por método, cinco novas sementes por instância, até 960 s. Os marcos de 480, 720 e 960 s vêm da mesma trajetória. Mede-se a melhor FO factível disponível até cada marco. |
| Bloco reservado | Depois do congelamento, Alegre e Vitória em 2025/2, 2026/1 e 2026/2. Construção local com a receita e semente pré-declaradas por instância. Dez sementes pareadas por instância e método. A ordem alterna a cada par. Total de 120 execuções. |
| Publicação | CSV, Excel, grades, testes pareados, tabelas LaTeX compartilhadas, PDF do artigo em português e PDF da dissertação. As cópias dos manuscritos apresentam a nova coleta em seção própria e conservam a procedência das anteriores. |

O piloto adota o menor entre 140 e um quinto do mínimo de iterações para o teto de B. O teto de população adota o menor entre 92 e a estimativa conservadora para população inicial mais cinco gerações, com 10% de margem. Os pisos são 80 e 20. Um domínio vazio ou uma inicial sem factibilidade interrompe a coleta e deixa o diagnóstico na etapa correspondente.

Os postos são calculados entre configurações do mesmo método, por instância e semente, com posto médio nos empates. Exige-se cobertura de 30 pares para selecionar. Na confirmação, a vencedora de cada método a 960 s serve para medir o ganho percentual pareado até 960 s. Seleciona-se o menor tempo comum em que ambas mantêm cobertura completa e, para cada método, menos de duas instâncias apresentam ganho mediano de pelo menos 5%. A vencedora definitiva é a de menor posto médio no tempo escolhido. Um empate no corte ou cobertura insuficiente mantém o teste reservado fechado. A instância ALG_20252 é identificada como prospectiva com exposição histórica prévia.

Os registros individuais distinguem a ausência de solução factível no orçamento e a falha técnica. A média e o desvio amostral identificam sua cobertura. O teste pareado de Wilcoxon usa os dez pares completos por instância, com correção de Holm para as seis comparações.

## Estimativa de duração

Com 750 avaliações efetivas em cada uma das quatro rodadas e 20 candidatas distintas na seleção (11 no ALNS e 9 no BRKGA, contando as referências de cada método), o piloto consome 36 min nominais, o racing 150 h, a seleção 30 h e a confirmação 32 h. Cada candidata a mais ou a menos altera a seleção em 1 h 30 min. Os três marcos de confirmação são lidos das mesmas 120 trajetórias de 960 s.

| Tempo comum escolhido no treino | 120 buscas finais | Total nominal das buscas, do piloto ao fim |
| --- | ---: | ---: |
| 480 s | 16 h | 228 h 36 min |
| 720 s | 24 h | 236 h 36 min |
| 960 s | 32 h | 244 h 36 min |

Para agendar a máquina, a previsão é de cerca de 10 dias. Uma reserva de 10 a 11 dias acomoda parte da variação. As 2.400 construções iniciais, a regeneração das grades, a preparação e a publicação têm duração variável. O tempo de relógio também depende das chamadas efetivas do irace, do crédito pelo custo de construção e do tempo de iniciar processos, validar grades e gravar registros. O teto de calendário é de 336 h. Ao esgotá-lo, o executor identifica a etapa interrompida.

## Diagnóstico local

Com o ambiente instalado, dentro desta pasta:

```bash
PYTHONHASHSEED=0 PYTHONUTF8=1 .venv/bin/python -B verificar.py --irace --publicacao
```

O diagnóstico usa grades fornecidas de Alegre, um exemplo pequeno com conflitos e a Toy. Ele verifica inserção, remoção, validação completa, FO de janelas do titular, seleção temporal, integração R/Python, buscas nativas, retomada e publicação. Os testes ficam em `.tmp/`. As instâncias reservadas só entram nas buscas oficiais depois que a seleção no treino estiver registrada.
