# Pendências do projeto

**Ocupação da VIX.** A seleção do BRKGA de duas chaves começou em 17/12/2026 às
11h30min58s (Brasília) em `b61c3076`. Antes de liberar a máquina, conferir os
630 recibos, o resumo e a ausência de processos da seleção. Os registros da
seleção de uma chave já estão na Brisingr. A coleta terminou sem vencedora
elegível. O autor aprovou refazer o treino de uma chave com RCL 3–8.
Preservar o checkout atual da VIX até a liberação da máquina (itens 7c e 7g).
Às 00h27 de 18/12/2026 (Brasília), a VIX confirmou 526/630 buscas concluídas, zero erros e
36/36 grades factíveis em `comp05`. O observador da transição para `0166e80d` estava ativo
com PID 22740. A [fila pós-treino](campanha_iccsa/04-avaliacao.md#continuação-na-vix)
usa outra revisão após o encerramento do treino RCL 3–8.

Este é o arquivo único para acompanhar o que falta. Cada caixa indica a etapa em
que precisa ser fechada e a evidência necessária. Os cinco [guias da campanha](campanha_iccsa/README.md)
descrevem como executar cada etapa. Os resultados de treino e de teste terão seus próprios
recibos. Ao fechar um item, registrar aqui a decisão e a revisão, o teste ou o recibo que a sustenta.

## Prioridades e decisões para as próximas campanhas

### Antes do primeiro piloto

- [x] **1. Primeiro instante na temperatura mínima do ALNS UFES.** Cada nova busca
  temporal registra a iteração e o instante em que chega ao piso, na escala de tempo
  total da execução. A elite do piloto tem temperatura mínima de **1,895995**.
  O resumo distingue piso atingido, não atingido e ausência de medição nos
  registros antigos. A Toy preservou a trajetória congelada, os 46.098 sorteios,
  as seis parcelas e a mudança de FO de 40 para 35 em 740 iterações. O valor para cada
  instância real será medido pelo piloto. [Objetivo do piloto](campanha_iccsa/02-piloto-ufes.md) ·
  [Trajetória do ALNS](../timetable/solver/alns/ufes/acompanhamento.py) ·
  [Medição por busca](../timetable/experiments/comparacao/piloto.py) ·
  [Resumo por marco](../timetable/experiments/resumo_pilotos_iccsa.py).
- [x] **2a. Disponibilidade da VIX confirmada pelo autor.** Há janelas de 12, 24, 48
  ou até 60 horas ininterruptas, conforme a necessidade. Os dois pilotos somam
  **10 h 15 min 36 s** nominais e estão concluídos.
- [x] **2b. Ambiente dos pilotos conferido na VIX.** Na saída enviada pelo autor,
  o [lançador](../scripts/experimentos/pilotos_iccsa_vix.bat) confirmou a revisão
  `2477d81f2994c231b82c3a3791dbe45a26251962` na VIXNBK235659. Passaram as
  verificações da venv Python 3.11.9, das dependências, da configuração de uma thread
  e da disponibilidade de `g++`. A matriz mostrou 36 buscas UFES previstas a 480 s
  e 252 ITC a 78 s, com zero recibos publicados em ambos os grupos.
- [ ] **2c. Confirmar a ocupação ao iniciar a janela dedicada.** Em 11/12/2026, o autor
  verificou na VIXNBK235659, na revisão `2477d81`, que não havia experimento em
  execução naquele momento. Quando o autor liberar o início, conferir novamente se a
  máquina está livre de outros lotes e cargas intensivas.
  [Preparação na VIX](campanha_iccsa/01-preparacao.md).
- [x] **3a. Cinco sementes conferidas no acervo da Brisingr, zero colisões.** Na UFES,
  `76381011`, `76381012` e `76381013` foram conferidas em 3.538 arquivos de metadados,
  em 6.485 registros (6.085 buscas) e em três CSVs do irace com 432 linhas de sementes.
  No ITC, `862601` e `862602` foram conferidas
  em 34 arquivos e 330 registros de busca. O registro histórico que referenciava uma
  grade ausente contém a semente 11 nos próprios metadados verificados. A conferência
  dos [oito ZIPs transferidos](campanha_iccsa/01-preparacao.md#entregas-compactadas)
  também deu zero colisões, inclusive nas 5.226 buscas registradas em SQLite e nos
  arquivos de rodadas do irace. Há cópias entre os ZIPs e o checkout.
- [x] **3b. Cinco sementes conferidas no checkout da VIX, zero colisões.** O modo
  `auditar-sementes` examinou 31 arquivos de metadados UFES e 6 ITC. Nos dois grupos,
  encontrou zero registros de execução e zero CSVs de rodadas do irace nessa raiz.
  Os hashes das listas coincidem com as sementes do item 3a. Na UFES, o SHA-256 é
  `e504c9c02c611c97a2691edf933f9adc2446298ebd56ad9ab63bc9d68c5f53f2`.
  No ITC, é `6b3e743e8f343fb7d5e89d232911b2f74e72ca040dc5cab0891ffa48066dab55`.
  [Inventário da Brisingr](campanha_iccsa/01-preparacao.md#acervo-conferido-na-brisingr) ·
  [Auditoria de sementes](../timetable/experiments/perfil_vix_24h.py).

### Preparar a avaliação final antes de ocupar a máquina

- [x] **4. Alegre 2025/2 habilitada na avaliação UFES.** O modo prospectivo aceita
  `ALG_20252` pelo hash aprovado, junto às outras cinco reservadas. A conferência local
  aceitou as seis entradas e a matriz de 60 buscas por método. O plano associa a elite
  à sua origem e registra o prazo decidido a partir do piloto. Os pilotos usam só o treino.
  [Aprovação](../config/ufes/protocolo.toml) · [Validação do plano](../timetable/experiments/comparacao/protocolo.py) ·
  [Regra de exposição](../timetable/experiments/comparacao/exposicao.py) ·
  [Testes de aprovação e recusa](../tests/experiments/test_protocolo_cientifico.py).
- [x] **5. Segunda chamada pronta para receber as decisões posteriores ao piloto.** O
  [lançador](../scripts/experimentos/fila_iccsa_vix.bat) encadeia os três cenários ITC,
  a seleção e as duas avaliações. O ensaio local com dados de teste conferiu a parada
  antes do teste quando a seleção é inconclusiva, a retomada, a ordem pareada e a
  distinção das duas representações do BRKGA. O cálculo dos planos reais depende do
  item 7. A fila confere também as versões de R e irace na VIX antes da sintonia.
  [Sintonia ITC](campanha_iccsa/03-sintonia-itc.md) · [Avaliação pareada](campanha_iccsa/04-avaliacao.md).

## Decisões em aberto

- [x] **6a. Entradas e metadados das reservadas conferidos na Brisingr.** As seis
  entradas UFES correspondem aos hashes aprovados. O inventário local encontrou 27
  ocorrências para `ALG_20252` e 24 para cada uma das outras cinco, sem erros de leitura.
  Uma coleta pode aparecer em vários registros. No ITC, as 21 entradas já apareceram
  em coletas históricas e `comp15` é equivalente a `comp03` por renomeação de salas.
- [x] **6b. Histórico das reservadas conferido na VIX.** O relatório `vix-6b.json`
  do único checkout listado pelo Git na VIX (`development`, revisão `2477d81`)
  contém 12 entradas UFES e zero erros de auditoria. Para Alegre e Vitória em
  2025/2, 2026/1 e 2026/2, os seis hashes SHA-256 coincidem com os do protocolo
  e com os arquivos da Brisingr. Cada reservada tem zero usos registrados no
  acervo consultado na VIX. O autor confirmou que todo o material externo já foi
  conferido ou transferido para a Brisingr. O inventário consolidado mantém as
  ocorrências documentadas no item 6a.
  Na publicação, manter o resultado ITC completo e a análise de sensibilidade sem
  `comp15`. [Protocolo UFES](../config/ufes/protocolo.toml) ·
  [Registro experimental](EXPERIMENTOS.md#estado-e-revisão-científica) · [Modelo e referências ITC](ITC2007.md).
- [x] **7a. Registrar os limites e os domínios iniciais.** Piloto UFES a 480 s para
  os dois métodos. ITC a 78 s, ALNS com período reativo 60–140 e horizonte 5.738,
  populações 3–16 e 3–40 para os BRKGAs de uma e duas chaves. Cada braço terá duas
  rodadas de 300 chamadas solicitadas e seleção com cinco sementes novas. O orçamento
  nominal de racing é 39 h e cada finalista distinta custa 1 h 31 min no treino.
  A VIX conferiu os três certificados sem grade de `comp05` e registrou os hashes
  de `p074`, `p200` e `p206` em `certificados_piloto.json` do estudo térmico.
  [Domínios e dimensionamento](campanha_iccsa/03-sintonia-itc.md).
- [x] **7b. Horizonte UFES congelado em 4.757.** Na revisão `b61c3076`, 36/36
  grades factíveis a 480 s. Ao dobrar H, o ganho mediano atingiu 5% em 0/6 instâncias
  e a mediana das seis medianas foi 0%. A Brisingr reconstruiu a decisão pelos
  recibos e reavaliou as 36 grades. [Resultados por instância](campanha_iccsa/02-piloto-ufes.md#resultado-do-estudo-térmico).
- [ ] **7c. Conferir a seleção de duas chaves e resolver a de uma chave no ITC.**
  O ALNS já tem vencedora no treino. Em uma chave, `r02_elite003` ficou em
  primeiro lugar, com 65/70 grades factíveis. Só a referência alcançou 70/70,
  em nono lugar. Preservar a seleção inconclusiva. Conferir a mesma regra
  nas 630 buscas do BRKGA de duas chaves e registrar a cobertura de `comp05`.
  [Comandos e sequência](campanha_iccsa/README.md#execução-a-partir-dos-pilotos-concluídos).
- [x] **7d. Conferir na Brisingr as 34 sementes do novo protocolo.** O checkout, os
  quatro worktrees, três entregas externas expandidas e onze ZIPs distintos deram
  zero colisões nos acervos disponíveis. O registro identifica duplicatas, cobertura
  de SQLite e sorteios do irace, e quatro ZIPs externos ausentes nos caminhos anteriores.
  A VIX fará sua auditoria com os dados locais antes de cada bloco.
  [Auditoria da Brisingr](../outputs/acervo/ufes/derivados/pilotos_iccsa_vix/selecionados/auditoria_sementes_brisingr.json).
- [x] **7e. Investigar as buscas sem grade do BRKGA de uma chave em `comp05`.**
  No racing, as 16 buscas sem solução factível ocorreram exclusivamente em `comp05`.
  Na primeira rodada, com a semente `757141676`, as 16 configurações com lista
  restrita de tamanho 2 terminaram sem grade, inclusive as quatro elites. As quatro
  configurações com lista de tamanho 3 entregaram grades factíveis. A segunda rodada
  não visitou essa instância. Na seleção, as oito elites ficaram sem grade nas
  cinco sementes de `comp05` (0/40). A referência obteve 5/5. Nas outras 13
  instâncias, as nove candidatas obtiveram 585/585. Nenhum dos 26 prefixos
  alcançáveis com uma chave e RCL 2 usa os dois períodos exclusivos de `Bibgra`.
  A Brisingr confirmou exemplos factíveis para RCL 3–8 e conferiu as sete novas
  sementes no acervo ITC local e nos quatro worktrees, sem colisões.
  [Demonstração e decisão](campanha_iccsa/03-sintonia-itc.md#revisão-de-uma-chave-após-comp05).
- [ ] **7f. Comparar no treino UFES as configurações do professor e da VIX após os
  experimentos atuais do ITC.** A entrega de 14 dias (revisão `1ebd5862`) foi
  conferida na Brisingr, com 5.275 avaliações e hashes íntegros. Na VIX livre,
  comparar o ALNS `r02_elite004` e o BRKGA de uma chave `r02_elite002` da VIX
  com as respectivas vencedoras do professor, ambas chamadas `r02_elite002`.
  Identificar cada configuração pela campanha e pelo hash dos parâmetros.
  O autor aprovou 240 buscas a 480 s, com dez sementes comuns nas seis instâncias.
  Comparar cobertura e depois as medianas pareadas por instância. Prosseguir se ambos
  os métodos elegerem a mesma campanha. Empate ou divergência devolve a escolha ao autor.
  [Critério prospectivo](campanha_iccsa/02-piloto-ufes.md#escolha-da-campanha-e-do-prazo-no-treino).
  A comparação serve apenas à decisão interna do autor sobre qual campanha levar
  ao artigo. Registrar a escolha antes de abrir as seis reservadas da UFES.
  A [continuação](../timetable/experiments/continuidade_iccsa.py) congela os cinco
  planos oficiais antes de executar a UFES e depois o ITC.
  [Estudo do professor](EXPERIMENTOS.md#sintonia-de-14-dias-no-computador-da-ufes) · [Piloto UFES](campanha_iccsa/02-piloto-ufes.md).
- [ ] **7g. Repetir a sintonia e a seleção somente do BRKGA de uma chave no ITC.**
  A decisão está tomada e a execução continua pendente. Elevar o mínimo da lista
  restrita de 2 para 3, mantendo o máximo de 8. Em duas chaves, manter a sintonia
  com lista de 2 a 8. Após liberar a VIX e sincronizar a revisão publicada,
  conferir ambiente, 630 recibos e resumo
  de duas chaves. Auditar as sete sementes na VIX. Rodar apenas a revisão com RCL
  3–8 em duas rodadas de 300 chamadas solicitadas a 78 s, seguidas de 70 buscas
  por candidata distinta. Conferir os sorteios e o resumo. Manter o teste fechado
  se faltar vencedora única com 70/70. Antes da avaliação, integrar as origens
  das três seleções sem retomar as campanhas antigas em revisão diferente.
  [Conferência e execução](campanha_iccsa/README.md#novo-treino-de-uma-chave-no-itc).
- [ ] **7h. Reavaliar o limite de tempo da UFES no treino.** Nas seis instâncias
  de treino, medir as 36 trajetórias aprovadas até 960 s. Comparar 480, 720 e 960 s
  pela cobertura e pelo ganho mediano de pelo menos 5% em duas instâncias para um
  mesmo método, conforme a regra do guia de treino. **Fecha com** o limite comum justificado e os planos conferidos antes
  da avaliação. Os 480 s continuam como referência do [piloto](campanha_iccsa/02-piloto-ufes.md).
- [ ] **8. Consolidar as configurações definitivas e congelar os planos (essencial).** Registrar as
  três configurações selecionadas no ITC, o custo de construção medido na VIX, as iniciais
  e referências de fixações, os hashes, a revisão, a ordem e as dez sementes inéditas comuns
  aos métodos em cada problema.
- [ ] **8.1. Executar e incorporar as 330 buscas oficiais (essencial).** Conferir
  as 120 buscas da UFES e as 210 do ITC. Preservar os recibos de todas as tentativas,
  a melhor grade factível de cada execução com
  suas exportações aplicáveis e registros separados
  de ausência de grade, falha e interrupção. As mesmas 70 buscas do BRKGA de uma chave no ITC
  servem aos dois contrastes. Em `ALG_20262`, o BRKGA ficou sem grade em 40/40 tentativas
  históricas a 180 s por uma restrição na construção. Essa observação justifica relatar a
  cobertura mesmo quando não houver FO. Ela não autoriza ajustar o método nessa reservada.
  [Matriz e critérios de análise](campanha_iccsa/04-avaliacao.md) ·
  [Diagnóstico da construção](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/resultados_ufes_pt.tex).

### Pendências de escrita e melhoria do trabalho

- [ ] **8a. Estudo de sensibilidade do número de chaves no BRKGA ITC para a dissertação.**
  Investigar quanto muda a factibilidade e a qualidade ao variar apenas a representação.
  Planejar um estudo complementar em `comp01`–`comp14`, separado da escolha das elites
  e da avaliação oficial. Fixar previamente valores comuns de população, frações de
  elite e de mutantes, probabilidade de herança e RCL na faixa compartilhada de 3 a 8.
  Parear as duas versões por instância e sementes inéditas, com a mesma API, máquina,
  uma thread e 78 s por busca. Comparar cobertura no prazo, tempo até a primeira
  grade factível e FO das grades factíveis, com dispersão e resultados por instância.
  **Fecha com** plano prévio, registros identificados e análise pareada. É um estudo
  opcional, independente da análise oficial sem `comp15`, sem nova sintonia de duas
  chaves ou condição adicional para o ICCSA.
  [Justificativa e limites da comparação](campanha_iccsa/03-sintonia-itc.md#justificativa-para-manter-a-sintonia-de-duas-chaves).
- [ ] **9. Reconciliar as tabelas do artigo e da dissertação com a coleta oficial.**
  Comparar qualidade com a referência Manual, os certificados MILP e as referências UD2
  aplicáveis. Mostrar cobertura, dispersão, diferenças por instância e evolução da FO.
  Fazer inferência conforme a cobertura e as unidades de comparação previstas. **Fecha com**
  cada célula ligada a execuções ou certificados, resumo e conclusão coerentes com os
  resultados e PDFs dos dois textos conferidos. As etapas antigas D1–D5 ficam cobertas
  pelos itens 6, 8 e 9. [Entrega dos textos](campanha_iccsa/05-artigo.md).
  As referências manuais de Alegre são factíveis com um docente por disciplina, conforme
  orientação de Edmar. Pelo primeiro nome da instância, a FO é 12.835 em 2023/2 e 9.175
  em 2024/1. A comparação com a oferta histórica deve identificar as escolhas de docência
  e os ajustes de horário e sala como decisões de reconstrução.
  [Fontes e avaliação dos dois semestres](../outputs/ufes/referencia_ufes/README.md#grades-recebidas-de-alegre).
- [ ] **9a. Decidir sobre a Figura 5.** O autor avaliará posteriormente se vale
  acrescentar um diagrama com dois painéis para os bloqueios do decodificador em
  `comp05` e `ALG_20262`. Preservar a distinção entre o treino do ITC e a coleta
  histórica da UFES. A análise das 26 sequências já está concluída (item 7e).
  [Análise das sequências](campanha_iccsa/03-sintonia-itc.md#por-que-a-construção-fica-bloqueada).
- [ ] **9b. Realizar a análise estatística das buscas oficiais (essencial).**
  Verificar cobertura e usar as médias por instância. Seguir o [plano de análise](campanha_iccsa/04-avaliacao.md)
  a 5%, incluindo os dois contrastes do ITC com correção de Holm. Se faltar
  cobertura completa, limitar a análise do respectivo problema à descrição.
- [ ] **9c. Atualizar a magnitude dos efeitos (essencial).** Relatar diferenças
  pareadas em pontos, reduções percentuais quando definidas, dispersão, distância
  ao ótimo e significado prático das parcelas por instância na avaliação oficial.
- [ ] **9d. Avaliar isoladamente a estratégia reativa (muito desejável).**
  Planejar um estudo controlado no treino em que só mude a regra de seleção dos
  operadores. Fixar iniciais, operadores, sementes, orçamento e ambiente. A comparação
  entre ALNS e BRKGA mede os métodos completos.
- [ ] **10. Fechar a revisão autoral e a submissão ao COA 2027.** Conferir contribuições,
  fontes, descrição dos métodos, limitações e linguagem em português e inglês.
  Confirmar categoria no ESS, autoria, ordem, afiliações, correspondente, ORCIDs e declarações
  de assistência de IA e conflitos. **Fecha com** texto revisado pelos autores e PDF LNCS
  definitivo dentro do limite da categoria. Na dissertação, a ficha catalográfica fica para
  o depósito. [Rascunho em português](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/build/rascunho_pt.pdf) ·
  [Orientações editoriais e modelo](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).

## Situação da sequência VIX e próximos passos

### O que já tem evidência de conclusão

As reuniões anteriores também já produziram a publicação das entradas no repositório, o
exemplo passo a passo das chaves, a comparação UFES de representações em Python a 120 s
e o confronto do modelo ITC com a dissertação de Walace de Souza Rocha. A ampliação
bibliográfica e a organização do capítulo de avaliação estão entregues. A revisão de
cada afirmação e sua fonte fica no item 10. [Exemplo da Toy](../notebooks/brkga_toy/brkga_toy_passo_a_passo.ipynb) ·
[Correspondência dos modelos](ITC2007.md#correspondência-com-a-dissertação-de-walace-de-souza-rocha).

| Assunto | Evidência conferida e consequência |
| --- | --- |
| Instâncias e referências UFES | Divisão de seis para treino e seis para teste, três por campus. As duas Alegre de 2025 têm testemunhas factíveis. Há seis iniciais oficiais de treino, oito grades manuais reconstruídas (duas de Alegre e seis de Vitória) e ótimos MILP certificados nas 12 instâncias reais. [Cadastro e hashes](../data/pacotes_instancias/README.md) · [Inventário](campanha_iccsa/01-preparacao.md#acervo-conferido-na-brisingr). |
| Escolha das configurações UFES | O ALNS completou duas rodadas com 889 e 835 avaliações e seleção com 330 buscas factíveis, escolhendo `r02_elite004` a 180 s. O BRKGA de uma chave concluiu a seleção de `r02_elite002` a 600 s. O piloto mantém essas elites. [Seleção ALNS](../config/ufes/alns_r02_brisingr.json) · [Seleção BRKGA](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_irace_uma_chave_600s.json). |
| Benchmark e validação ITC | Duas medições deram 78 s na VIX. A divisão do ICCSA é `comp01–14` para treino e `comp15–21` para teste. O catálogo já registra limites e soluções para as 21 instâncias, com 17 ótimos comprovados. Isso resolve a caixa antiga ainda visível no manifesto de origem. O validador oficial confere quatro parcelas rígidas e quatro de custo. [Partição](../config/itc2007/cb_ctt/protocolo_iccsa.toml) · [Catálogo](../config/itc2007/cb_ctt/referencias_publicadas.json) · [Testes do validador](../tests/itc2007/README.md). |
| Lançador do piloto | O BAT, a matriz de 288 buscas, os três braços ITC, as identidades das representações e a retomada por recibos já estão implementados. Nesta revisão, 14 testes rápidos passaram na Brisingr e dois testes adicionais confirmaram a proteção das reservadas. [BAT](../scripts/experimentos/pilotos_iccsa_vix.bat) · [Testes de pareamento](../tests/experiments/test_bracos_comparacao.py). |
| Artigo e procedência histórica | As duas versões do artigo para o COA 2027 têm 18 páginas LNCS. As tabelas identificam os 40 pares de sementes por instância da campanha UFES de 48 h, o diagnóstico ITC de uma semente e o estudo das chaves. A dissertação também descreve lotes diferentes, como o de 24 h e o recorte de cinco sementes. A procedência histórica e os prazos das elites estão identificados. [Artigo ICCSA](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md) · [Capítulo de avaliação](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch4-avaliacao.tex). |

### Pedidos antigos que saem da fila da campanha

| Pedido de origem | Destino e condição para retomar |
| --- | --- |
| Aumentar a sintonia UFES, rever bordas de parâmetros ou retomar 740/1.480 iterações | O piloto combinado usa elites fixas. Estabilidade das elites, evolução do racing e bordas de kappa e regret só motivam outro estudo se houver uma pergunta no treino. A seleção concluída permanece válida para sua configuração e seu orçamento. [Espaço de busca](espaco_de_busca.md). |
| Completar o BRKGA UFES de duas chaves, comparar configurações 3 e 7 ou trocar a API | A sintonia antiga ficou parcial com 487 avaliações. O ICCSA usa uma chave na UFES e compara duas representações no ITC. A alternativa de fitness escalar exigiria outro desenho. O estudo do seletor do ALNS está no item 9d. [Métodos](BRKGA_E_CPLEX.md) · [Objetivos da dissertação](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch1-introducao.tex). |
| Refazer campanhas de 20 sementes ou exportar Excel do lote antigo | A avaliação oficial adotou dez sementes por método e instância. A inspeção em Excel de um caso de Alegre e outro de Vitória no lote ALNS antigo continua sem comprovação. As planilhas da campanha de 48 h pertencem a outro lote. Retomar a exportação histórica se houver demanda de apresentação. [Coletas e orçamentos](EXPERIMENTOS.md). |
| Completar o Manual dos demais semestres de Alegre, alterar entradas ou inferir aceitação institucional | Para os semestres além de 2023/2 e 2024/1, o cálculo depende da grade institucional correspondente. As imputações EPR em Vitória 2025/1, o recorte e os tipos de sala de Vitória 2026/2 e as premissas de Alegre 2026/1 permanecem documentados. Fonte institucional nova pode justificar outra versão por hash. A aceitação da grade por pessoas exigiria avaliação própria. [Premissas dos dados](../data/pacotes_instancias/README.md#premissas-a-revisar-se-houver-alteração-das-entradas). |
| Recuperar o acervo antigo, limpar a VIX ou aguardar os 14 dias do professor | Há lacunas identificadas no acervo histórico do ITC. Recuperar se uma análise exigir essas fontes. O estudo de 14 dias no computador do professor tem protocolo e destino próprios, com entrega ainda sem comprovação neste checkout. A limpeza da VIX é uma operação separada. [Acervo conferido](campanha_iccsa/01-preparacao.md#acervo-conferido-na-brisingr) · [Estudo do professor](EXPERIMENTOS.md#sintonia-de-14-dias-no-computador-da-ufes). |
| Atualizar PDFs de consulta ou continuar escrevendo para o SBPO | O guia 01 já descreve uma chave como padrão. Na próxima reedição do guia 03, corrigir a p. 2 para seis instâncias de treino e seis reservadas. O pacote de origem dos guias está ausente aqui. O SBPO fica como acervo. [Documentos para consulta](../outputs/README.md#documentos-para-consulta). |

A revisão partiu do registro e dos arquivos de reunião, dos guias de dados, métodos e experimentos,
do código e seus testes, do acervo local e dos textos acadêmicos da revisão `662c80dc`.
A [versão anterior do registro](https://github.com/VitordsAmorim/Problema-de-Tabela-Horario/blob/662c80dc/docs/PENDENCIAS.md)
preserva as justificativas bibliográficas sobre irace, caminhos de coletas antigas e os checklists originais.
