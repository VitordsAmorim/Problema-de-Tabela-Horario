# Pendências do projeto

**As buscas ficam suspensas enquanto fechamos os itens de preparação 1 a 6.**
O próximo experimento previsto é um piloto na VIXNBK235659, o segundo computador usado
pelo projeto. Três itens afetam diretamente esse piloto. É preciso registrar quando o ALNS
atinge sua temperatura mínima, conferir o ambiente e a disponibilidade da máquina e concluir a
verificação das sementes. A auditoria do ITC encontrou um arquivo histórico ausente na Brisingr.
Os itens 4 a 6 tratam da avaliação final e podem ser
resolvidos antes do piloto. A implementação e os testes dos itens 1, 4 e 5 podem
avançar na Brisingr. Os itens 2, 3 e a parte restante da auditoria do item 6 precisam
de informações da VIX. As entregas dos itens 7 a 10 vêm depois.
Na Brisingr, computador de desenvolvimento, a conferência de 11/12/2026 reconheceu
36 buscas UFES e 252 ITC e encontrou zero recibos publicados de ambas. A situação
da VIX ainda é desconhecida. Nenhuma busca foi iniciada nesta revisão.

Este é o arquivo único para acompanhar o que falta. Cada caixa indica a etapa em
que precisa ser fechada e a evidência necessária. Os cinco [guias da campanha](campanha_iccsa/README.md)
descrevem como executar cada etapa. Os resultados de treino e de teste terão seus próprios
recibos. Ao fechar um item, registrar aqui a decisão e a revisão, o teste ou o recibo que a sustenta.

## Prioridades e decisões para as próximas campanhas

### Antes do primeiro piloto

- [ ] **1. Medir quando o ALNS chega à sua temperatura mínima na UFES.** Esse instante diz
  quanto dos oito minutos a busca passou no regime final de aceitação. Hoje há temperaturas
  por iteração e horários das melhorias de custo. Uma melhoria pode ocorrer bem depois de
  se atingir o piso. **Fecha com** uma execução de teste que registre esse instante no relógio
  total, ou indique que a busca terminou antes de atingi-lo, preservando a trajetória e os
  sorteios do algoritmo. O horizonte herdado é de 4.757 iterações. A certificação atual cobre a
  grade final e suas seis parcelas. Nos marcos de 180, 360 e 480 s, o protocolo compara
  cobertura e melhor custo disponível. Qualquer estudo de parcelas intermediárias precisaria
  prever sua captura antes da coleta. [Objetivo do piloto](campanha_iccsa/02-piloto-ufes.md) ·
  [Trajetória do ALNS](../timetable/solver/alns/ufes/acompanhamento.py) ·
  [Medição por busca](../timetable/experiments/comparacao/piloto.py) ·
  [Resumo por marco](../timetable/experiments/resumo_pilotos_iccsa.py).
- [ ] **2. Confirmar que a VIX está pronta e tem uma janela dedicada.** Verificar primeiro
  se há outra campanha ou um lote já iniciado e preservar sua revisão. Em uma janela livre,
  conferir o checkout da revisão preparada, a instalação Python 3.11.9, as dependências,
  o compilador e a execução com uma thread. **Fecha com** identificação da máquina, revisão
  Git, saída da conferência e janela reservada. Os dois pilotos somam **10 h 15 min 36 s**
  nominais, mais construção, compilação, validação e gravação. Na raiz do repositório da
  VIX, `scripts\experimentos\pilotos_iccsa_vix.bat conferir` faz a conferência sem
  disparar buscas. A disponibilidade precisa ser confirmada na máquina. [Preparação na VIX](campanha_iccsa/01-preparacao.md).
- [ ] **3. Concluir a auditoria das cinco sementes nos dois computadores.** Sementes
  são números que identificam as repetições aleatórias. Para este piloto estão propostas
  `76381011`, `76381012` e `76381013` na UFES, e `862601` e `862602` no ITC.
  Na Brisingr a rotina verificou 3.524 arquivos e 6.485 registros UFES, com zero colisões.
  No ITC, a busca textual anterior não encontrou as duas sementes. A leitura completa
  parou no registro histórico `piloto_comp01_comp02/resultados/comp01/alns_seed11.json`.
  Ele referencia uma grade inicial de hash `cce5ebe40566…` ausente no caminho gravado.
  O manifesto desse lote lista 7, 11 e 19. O erro impede atestar o restante da varredura.
  **Fecha com** a auditoria ITC concluída e a conferência das duas listas no acervo próprio
  da VIX. Para o registro incompleto, recuperar o objeto pelo hash ou validar a leitura das
  sementes pelos metadados preservados, com teste que detecte colisões também nesse formato.
  Se houver colisão, substituir a semente e conferir de novo. O modo `conferir` do BAT
  verifica a matriz. A auditoria pode ser chamada separadamente e o lançador exige o recibo
  antes da primeira busca.
  [Inventário da Brisingr](campanha_iccsa/01-preparacao.md#acervo-conferido-na-brisingr) ·
  [Auditoria de sementes](../timetable/experiments/perfil_vix_24h.py).

### Preparar a avaliação final antes de ocupar a máquina

- [ ] **4. Compatibilizar o executor com o teste prospectivo de Alegre 2025/2.**
  O autor aprovou `ALG_20252` entre as seis reservadas e registrou que ela participou da
  sintonia e seleção anteriores do ALNS. O executor de avaliação final recusa a entrada
  marcada como historicamente exposta. **Fecha com** um caminho testado que aceite o caso
  prospectivo aprovado por hash, registre a exposição no resultado e conserve a recusa
  quando se exigir independência ou houver uso não declarado. Os pilotos usam só o treino.
  [Aprovação](../config/ufes/protocolo.toml) · [Validação do plano](../timetable/experiments/comparacao/protocolo.py) ·
  [Regra de exposição](../timetable/experiments/comparacao/exposicao.py) ·
  [Teste que reproduz a recusa](../tests/experiments/test_protocolo_cientifico.py).
- [ ] **5. Preparar e testar a segunda chamada da campanha.** O primeiro BAT termina com
  os relatórios dos pilotos. O código já entende o treino ITC de 14 instâncias, as duas
  representações do BRKGA, o limite de 78 s, a seleção no treino e a retomada por recibos.
  Falta reunir sintonia, reavaliação das finalistas e avaliação autorizada em uma fila.
  **Fecha com** ensaio curto do fluxo e da retomada, com três séries distintas, ordens
  contrabalançadas, registros por tentativa e parada se a seleção empatar ou falhar.
  Conferir R e irace na VIX antes da sintonia. Os planos efetivos dependem do item 7.
  [Sintonia ITC](campanha_iccsa/03-sintonia-itc.md) · [Avaliação pareada](campanha_iccsa/04-avaliacao.md).

## Decisões em aberto

- [ ] **6. Concluir o histórico de uso das reservadas antes da avaliação oficial.**
  As seis entradas UFES conferem com os hashes aprovados. A declaração do autor cobre
  as verificações anteriores de dados e cálculos. Para `ALG_20252`, além das duas rodadas e
  da seleção do ALNS, os manifestos históricos do BRKGA **de duas chaves** citam essa
  entrada no treino de calibração e sintonia parcial. O BRKGA **de uma chave** a 600 s foi
  selecionado com a divisão atual. A consulta local a metadados encontrou 27 ocorrências
  para `ALG_20252` e 24 para cada uma das outras cinco reservadas. Uma mesma coleta
  pode aparecer em mais de um registro. No ITC, as 21 entradas já apareceram em coletas
  históricas e `comp15` é equivalente a `comp03` por renomeação de salas. **Fecha com**
  conferência dos usos dos lotes de novembro e do material exclusivo da VIX que ainda
  não esteja coberto, registrando por instância se houve inspeção, calibração ou escolha
  de parâmetros e o alcance da declaração. Na publicação, manter o resultado ITC completo
  e a análise de sensibilidade sem `comp15`. [Protocolo UFES](../config/ufes/protocolo.toml) ·
  [Registro experimental](EXPERIMENTOS.md#estado-e-revisão-científica) · [Modelo e referências ITC](ITC2007.md).
- [ ] **7. Depois dos pilotos de treino, decidir prazo e orçamento.** Na UFES, avaliar
  a mesma trajetória aos 180, 360 e 480 s, contar novas grades factíveis e medir a redução
  de custo nas sementes comparáveis. A proposta é manter **480 s para ambos**. A resposta
  do treino dirá se vale outro estudo de horizonte. No ITC, os **78 s** já foram medidos
  pelo benchmark na VIX. Faltam as faixas baseadas na vazão de cada método, o tempo de
  máquina disponível e o teto comum de chamadas por rodada. Duas rodadas por cenário e
  cinco sementes novas para reavaliar as finalistas são a proposta. **Fecha com** relatório
  dos dois pilotos e decisão do autor congelada antes de consultar o teste. O exemplo de
  200 chamadas por rodada é apenas uma estimativa de 26 horas de sintonia.
  [Critérios UFES](campanha_iccsa/02-piloto-ufes.md#leitura-do-ganho-e-decisão) ·
  [Custos e seleção ITC](campanha_iccsa/03-sintonia-itc.md).
- [ ] **8. Congelar os planos e executar a avaliação depois da seleção.** Registrar as
  três configurações selecionadas no ITC, o custo de construção medido na VIX, as iniciais
  e referências de fixações, os hashes, a revisão, a ordem e as dez sementes inéditas comuns
  aos métodos em cada problema. **Fecha com** a matriz de 120 buscas UFES e 210 ITC
  conferida, recibos de todas as tentativas, melhor grade factível de cada execução com
  suas exportações aplicáveis e registros separados
  de ausência de grade, falha e interrupção. As mesmas 70 buscas do BRKGA de uma chave no ITC
  servem aos dois contrastes. Em `ALG_20262`, o BRKGA ficou sem grade em 40/40 tentativas
  históricas a 180 s por uma restrição na construção. Essa observação justifica relatar a
  cobertura mesmo quando não houver FO. Ela não autoriza ajustar o método nessa reservada.
  [Matriz e critérios de análise](campanha_iccsa/04-avaliacao.md) ·
  [Diagnóstico da construção](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/resultados_ufes_pt.tex).

### Pendências de escrita e melhoria do trabalho

- [ ] **9. Reconciliar as tabelas do artigo e da dissertação com a coleta oficial.**
  Comparar qualidade com a referência Manual, os certificados MILP e as referências UD2
  aplicáveis. Mostrar cobertura, dispersão, diferenças por instância e evolução da FO.
  Fazer inferência conforme a cobertura e as unidades de comparação previstas. **Fecha com**
  cada célula ligada a execuções ou certificados, resumo e conclusão coerentes com os
  resultados e PDFs dos dois textos conferidos. As etapas antigas D1–D5 ficam cobertas
  pelos itens 6, 8 e 9. [Entrega dos textos](campanha_iccsa/05-artigo.md).
- [ ] **10. Fechar a revisão autoral e a submissão.** Conferir contribuições, fontes,
  descrição dos métodos, limitações e linguagem em português. Depois, o autor prepara o inglês.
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
| Instâncias e referências UFES | Divisão de seis para treino e seis para teste, três por campus. As duas Alegre de 2025 têm testemunhas factíveis. Há seis iniciais oficiais de treino, seis grades manuais de Vitória (456 aulas) e ótimos MILP certificados nas 12 instâncias reais. [Cadastro e hashes](../data/pacotes_instancias/README.md) · [Inventário](campanha_iccsa/01-preparacao.md#acervo-conferido-na-brisingr). |
| Escolha das configurações UFES | O ALNS completou duas rodadas com 889 e 835 avaliações e seleção com 330 buscas factíveis, escolhendo `r02_elite004` a 180 s. O BRKGA de uma chave concluiu a seleção de `r02_elite002` a 600 s. O piloto mantém essas elites. [Seleção ALNS](../config/ufes/alns_r02_brisingr.json) · [Seleção BRKGA](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_irace_uma_chave_600s.json). |
| Benchmark e validação ITC | Duas medições deram 78 s na VIX. A divisão do ICCSA é `comp01–14` para treino e `comp15–21` para teste. O catálogo já registra limites e soluções para as 21 instâncias, com 17 ótimos comprovados. Isso resolve a caixa antiga ainda visível no manifesto de origem. O validador oficial confere quatro parcelas rígidas e quatro de custo. [Partição](../config/itc2007/cb_ctt/protocolo_iccsa.toml) · [Catálogo](../config/itc2007/cb_ctt/referencias_publicadas.json) · [Testes do validador](../tests/itc2007/README.md). |
| Lançador do piloto | O BAT, a matriz de 288 buscas, os três braços ITC, as identidades das representações e a retomada por recibos já estão implementados. Nesta revisão, 14 testes rápidos passaram na Brisingr e dois testes adicionais confirmaram a proteção das reservadas. [BAT](../scripts/experimentos/pilotos_iccsa_vix.bat) · [Testes de pareamento](../tests/experiments/test_bracos_comparacao.py). |
| Artigo e procedência histórica | O rascunho ICCSA em português tem 17 páginas LNCS e modelo separado em inglês. As tabelas identificam os 40 pares de sementes por instância da campanha UFES de 48 h, o diagnóstico ITC de uma semente e o estudo das chaves. A dissertação também descreve lotes diferentes, como o de 24 h e o recorte de cinco sementes. A procedência histórica e os prazos das elites estão identificados. [Artigo ICCSA](../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md) · [Capítulo de avaliação](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch4-avaliacao.tex). |

### Pedidos antigos que saem da fila da campanha

| Pedido de origem | Destino e condição para retomar |
| --- | --- |
| Aumentar a sintonia UFES, rever bordas de parâmetros ou retomar 740/1.480 iterações | O piloto combinado usa elites fixas. Estabilidade das elites, evolução do racing e bordas de kappa e regret só motivam outro estudo se houver uma pergunta no treino. A seleção concluída permanece válida para sua configuração e seu orçamento. [Espaço de busca](espaco_de_busca.md). |
| Completar o BRKGA UFES de duas chaves, comparar configurações 3 e 7 ou trocar a API | A sintonia antiga ficou parcial com 487 avaliações. O ICCSA usa uma chave na UFES e compara duas representações no ITC. A alternativa de fitness escalar e o efeito isolado do seletor do ALNS exigiriam outro desenho se passarem a ser contribuição da dissertação. [Métodos](BRKGA_E_CPLEX.md) · [Objetivos da dissertação](../Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch1-introducao.tex). |
| Refazer campanhas de 20 sementes ou exportar Excel do lote antigo | A avaliação oficial adotou dez sementes por método e instância. A inspeção em Excel de um caso de Alegre e outro de Vitória no lote ALNS antigo continua sem comprovação. As planilhas da campanha de 48 h pertencem a outro lote. Retomar a exportação histórica se houver demanda de apresentação. [Coletas e orçamentos](EXPERIMENTOS.md). |
| Produzir Manual para Alegre, alterar entradas ou inferir aceitação institucional | O cálculo da comparação manual em Alegre depende de uma grade institucional completa do mesmo semestre. As imputações EPR em Vitória 2025/1, o recorte e os tipos de sala de Vitória 2026/2 e as premissas de Alegre 2026/1 permanecem documentados. Fonte institucional nova pode justificar outra versão por hash. A aceitação da grade por pessoas exigiria avaliação própria. [Premissas dos dados](../data/pacotes_instancias/README.md#premissas-a-revisar-se-houver-alteração-das-entradas). |
| Recuperar o acervo antigo, limpar a VIX ou aguardar os 14 dias do professor | Há lacunas identificadas no acervo histórico do ITC. Recuperar se uma análise exigir essas fontes. O estudo de 14 dias no computador do professor tem protocolo e destino próprios, com entrega ainda sem comprovação neste checkout. A limpeza da VIX é uma operação separada. [Acervo conferido](campanha_iccsa/01-preparacao.md#acervo-conferido-na-brisingr) · [Estudo do professor](IRACE_PROFESSOR.md). |
| Atualizar PDFs de consulta ou continuar escrevendo para o SBPO | O guia 01 já descreve uma chave como padrão. Na próxima reedição do guia 03, corrigir a p. 2 para seis instâncias de treino e seis reservadas. O pacote de origem dos guias está ausente aqui. O SBPO fica como acervo. [Documentos para consulta](../outputs/README.md#documentos-para-consulta). |

A revisão partiu do registro e dos arquivos de reunião, dos guias de dados, métodos e experimentos,
do código e seus testes, do acervo local e dos textos acadêmicos da revisão `662c80dc`.
A [versão anterior do registro](https://github.com/VitordsAmorim/Problema-de-Tabela-Horario/blob/662c80dc/docs/PENDENCIAS.md)
preserva as justificativas bibliográficas sobre irace, caminhos de coletas antigas e os checklists originais.
