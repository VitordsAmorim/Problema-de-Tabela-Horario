# Avaliação dos parâmetros do irace — 10/09/2026

Parecer sobre o código no commit `2fbb9c09bac18e06aa17e91786337bfc8c308da8`.
Proposta para uma campanha nova; não altera o solver nem os arquivos operacionais do irace.

**Recomendação:** o espaço atual é razoável, mas eu o revisaria antes da campanha longa.
Para avaliações de **740 iterações**, recomendo dez parâmetros: retirar
`minimo_destroy` da sintonia, fixando-o em 3; incluir `destroy_kappa` e
`selecao_reativa_b`; incluir zero no ruído de prioridade; amostrar a fração de piora
inicial em escala logarítmica. Os demais intervalos podem ser mantidos para o piloto.
Isso é uma proposta fundamentada, não uma demonstração de que esse espaço é ótimo.

## 1. Base atual, conferida no código e nas iniciais

O cenário tem nove parâmetros, 2.400 avaliações, Friedman, `mu=20`, `firstTest=10`,
`parallel=6`, `testNbElites=3` e `testIterationElites=1`.
O launcher ainda usa **200 iterações se `-Iters` for omitido**. A referência de
produção em `config/experimento.toml` é 740. A sintonia usa a construção salva,
independentemente da semente do ALNS; não reconstrói a cada avaliação.

Recarreguei e reavaliei pelo caminho canônico as duas iniciais de treino e a Toy,
com Python 3.11.9, `PYTHONHASHSEED=0` e variante `periodos_vagos`:

| Instância | Aulas alocadas/total | Removíveis na inicial | FO inicial | Factível |
|---|---:|---:|---:|---|
| VIX_20232 | 65/65 | 48 | 565 | Sim |
| ALG_20232 | 94/94 | 94 | 1.685 | Sim |
| toy_UFES | 16/16 | 16 | 40 | Sim |

Componentes na ordem estabilidade de sala, janelas, estabilidade de horário,
compactação, optativas e sobrecarga: VIX = (5, 0, 60, 500, 0, 0);
ALG = (20, 350, 115, 200, 0, 1000); Toy = (0, 0, 40, 0, 0, 0).
As iniciais usam semente de construção 42 e hash de pesos
`239a6a0082b4ba65b7b6233841b28c4eeb9ae3db9f3ad269434e2c810d8490b6`.
Diagnóstico salvo em `outputs/avaliacao_parametros_irace_20260910/diagnostico_iniciais.json`.

**Os números antigos de FO 19 versus 1.790 e a separação próxima de 100 vezes
não descrevem essas iniciais.** A razão atual é aproximadamente 2,98. As evidências
antigas continuam válidas para suas campanhas, mas não justificam quantitativamente
a nova. A mudança de pesos também não foi uma simples multiplicação uniforme da FO.

## 2. Espaço recomendado

| Parâmetro | Atual | Proposta | Fundamentação e limite da recomendação |
|---|---|---|---|
| `minimo_destroy` | inteiro 1–10 | Fixo em 3 | Reduz sobreposição com a fração e preserva o piso padrão. Não prova que pisos 1 ou 2 sejam inferiores. |
| `fracao_destroy` | real 0,05–0,40 | Manter | Inclui destruição pequena e extensa; referências publicadas próximas, mas com regras distintas. |
| `fracao_piora_inicial` | real 0,01–0,30 | Mesmos limites, log | Explora proporcionalmente regimes de aceitação; contém 0,04 de Kiefer e 0,05 de Røpke–Pisinger. |
| `razao_declinio` | log 0,0001–0,1 | Manter no piloto | Calibração dimensional coerente com orçamento; verificar junto com a temperatura inicial. |
| `penalidade_nao_alocada` | log 100–10.000 | Manter no piloto | Abrange 0,1 a 10 vezes o peso atual da sobrecarga; a penalidade é interna à busca. |
| `repair_k_regret` | inteiro 2–8 | Manter | Inclui regret-5 publicado; as alternativas viáveis, não o número de aulas, determinam sua interpretação. |
| `repair_noise_insercao` | real 0–0,20 | Manter | Inclui ausência de ruído e 0,04 publicado; escala efetiva calculada abaixo. |
| `repair_noise_prioridade` | inteiro 1–12 | Inteiro 0–12 | Permite remover ruído da prioridade mantendo o ruído de inserção do mesmo operador. |
| `selecao_reativa_delta` | log 0,5–12 | Manter no piloto | Cobre concentração fraca e forte; não encontrei precedente verificado para esses limites exatos. |
| `destroy_kappa` | Fixo em 5 | **Adicionar: real 1–10** | Governa oito destrutivos ativos; 1 corresponde a seleção uniforme no ranking e 5 é o valor de Kiefer. |
| `selecao_reativa_b` | Fixo em 100 | **Adicionar: inteiro 80–140, para I=740** | Compromisso explícito entre observações por segmento e atualizações úteis. Não aplicar automaticamente a I=200. |

O espaço passa de 9 para 10 dimensões. Um candidato inicial coerente mantém os
valores atuais, incluindo B=100 e kappa=5, retirando apenas a coluna do piso.
Manter o padrão entre os candidatos ajuda a comparação, mas **não garante que o
vencedor supere o padrão fora da amostra**.

Eu não reintroduziria parâmetros de pesos Røpke–Pisinger, reaquecimento,
penalidade adaptativa ou destruição decrescente: os primeiros estão inativos no
método atual; os demais alterariam o algoritmo declarado. Também não sintonizaria
os seis pesos da FO para melhorar artificialmente o custo reportado.

## 3. Destruição: dimensão redundante e dimensão ausente

O pedido de destruição é

\[
k=\min\{|s|,\max(m,\operatorname{round}(f|s|))\}.
\]

Com f=0,18, as iniciais de treino pedem k=12 e k=17. Todos os valores m=1,…,10
produzem o mesmo pedido. Quando m domina, é a fração que perde efeito localmente.
A regra proibida `(minimo_destroy > 8) & (fracao_destroy < 0.10)` elimina apenas
parte dessas regiões; duplicidade de comportamento não é inviabilidade.
Fixar m=3 simplifica o espaço sem mudar o piso padrão.

Em VIX, f=0,40 pede 26 aulas, equivalentes a **54% das 48 removíveis** na inicial;
em ALG pede 38. Portanto 40% do total já é destruição expressiva. Não aumentaria o
teto antes de medir tempo e sucesso dos reparos. Se o piloto concentrar elites no
limite inferior, testaria 0,02 antes de congelar a campanha; isso é expansão
exploratória própria, não intervalo publicado.

O pedido não garante remoção igual para todos os operadores. Em particular,
`worst_destroy` seleciona entre uma amostra de tamanho `worst_sample_size=12` e
remove no máximo essa quantidade. Na inicial ALG, f=0,18 pede 17, mas esse operador
remove no máximo 12. Variações de f acima desse patamar não ampliam sua remoção.

Logo **`worst_sample_size` é parâmetro de método e custo, não apenas orçamento**.
Eu o manteria em 12 nesta primeira proposta enxuta, declarando o limite, e faria
uma sensibilidade separada com 12, 24 e 48 no treino, com demais valores fixos.
Só o incluiria na campanha se essa comparação mostrar ganho que justifique outra
dimensão. Esses valores são uma proposta de duplicação progressiva, sem precedente
bibliográfico específico verificado. Não mudaria silenciosamente a semântica do operador.

Para kappa, o código sorteia índice `floor(n * U**kappa)`. Se U é uniforme,

\[
E[U^\kappa]=\frac1{\kappa+1},\qquad
P(U^\kappa<a)=a^{1/\kappa}.
\]

Antes do arredondamento, a chance de escolher no primeiro décimo do ranking vai
de 10% em kappa=1 para 63,1% em 5 e 79,4% em 10. O parâmetro modifica diretamente
diversificação/intensificação e afeta mais operadores que os ruídos de reparo.
Por isso considero sua inclusão mais prioritária que ampliar `destroy_beta`,
que só afeta `related_destroy`. Manter beta=1 também tem precedente em Kiefer.

## 4. Temperatura e penalidade

Com F0 sendo a pontuação inicial e X a fração de piora:

\[
T_0=\frac{XF_0}{\ln 2},\quad T_t=T_0\rho^{t/I},\quad
P_t(\Delta)=2^{-\Delta/(XF_0\rho^{t/I})}.
\]

A expressão de T_t descreve a temperatura após t resfriamentos; a iteração
seguinte usa essa temperatura. Isso evita confundir o índice com a primeira aceitação.

Para uma piora de 5% de F0, a aceitação inicial é 3,125%, 50% ou 89,09% quando
X vale 0,01, 0,05 ou 0,30. O domínio atual já cobre políticas bastante distintas.
A escala log evita dedicar a maior parte da amostragem inicial a frações grandes:
em escala linear, aproximadamente 86% do intervalo está acima de 0,05.

Com X=0,05, T0 é 40,76 em VIX e 121,55 em ALG. As duas iniciais são completas,
portanto **a penalidade por não alocação não participa de T0 nessa campanha**.
Ela participa das candidatas parciais e do sinal da seleção reativa.

O intervalo de rho atravessa três ordens de magnitude e conserva uma interpretação
ao mudar I. Isso não conserva a trajetória nem garante transferência de qualidade.
O canto X=0,30 e rho=0,1 termina em T=24,45/72,93, aceitando uma piora de 5 pontos
com aproximadamente 81,5%/93,4%. Portanto **rho<=0,1 não garante busca fria no fim**.
O domínio é aceitável para explorar esse regime, mas o piloto deve medir aceitação
na cauda; não vender o limite como garantia matemática de congelamento.

A penalidade interna usa F(s)=FO(s)+lambda*u(s), com u aulas ausentes. Remover uma
aula que evita custo suave g pode reduzir F se g>lambda. Isso pode ser exploração
válida de estados parciais. Com lambda=100 e sobrecarga de peso 1.000, esse regime
é plausível; com lambda=10.000, a exploração tende a ser muito mais restritiva.
Nenhum valor finito sozinho garante factibilidade sob aceitação probabilística.
A garantia deve continuar vindo da preservação e validação da melhor factível.
A função `_custo` do runner usa penalização externa fixa, não lambda sintonizado.

## 5. Reparo e seleção reativa

No código, a escala do ruído é `p_max_noise=5*(5+5+100)=550`. Assim,
mu=0,04 adiciona ruído uniforme entre -22 e 22; mu=0,20, entre -110 e 110.
Dois custos podem inverter sua ordem pelo ruído somente se sua diferença não
exceder 2*mu*550 (até 220 no teto). É uma escala plausível para componentes 5,
50 e 100; não domina diferenças de 1.000. O nome `p_max` não deve sugerir limite
superior provado: sua estimativa omite sobrecarga e não é tal limite no modelo atual.

Regret-k usa a soma dos excessos de custo das alternativas sobre a melhor.
No código, alternativas faltantes acrescentam `p_max_noise`; esse detalhe difere
da descrição de Kiefer, que usa a penalidade corrente por não alocação para custos
de alternativas faltantes. Regret-5 é uma referência de ordem, não prova de
equivalência integral entre as implementações. Manter k=2,…,8 é defensável.

O ruído de prioridade só atua em `2stage_best_noise_repair`. Na implementação,
LD é número de currículos mais número de professores elegíveis. Nas aulas de VIX
esse valor é sempre 2; em ALG é 2 em 89 aulas e 3 nas outras cinco. Portanto
nu=6 já domina diferenças LD; valores altos podem ser quase equivalentes nessa
regra. SD depende do estado e pode responder de outro modo. Incluir nu=0 fornece
um controle necessário; não há evidência para retirar o parâmetro inteiro agora.

Para a seleção reativa,

\[
\frac{P_i}{P_j}=\left(\frac{M_j}{M_i}\right)^\delta.
\]

Se a razão de médias é 1,1, delta=2 produz razão de probabilidades 1,21; delta=12
produz 3,14. Para razão de médias 2, delta=12 produz 4.096. O mesmo expoente pode
ser moderado ou extremo conforme as candidatas, inclusive suas aulas ausentes.
Manter o intervalo, mas verificar concentração e observações por operador.
Adicionar um piso de probabilidades mudaria o método e exige estudo próprio.

Com P=16 destrutivos, a aproximação uniforme dá B/P observações por operador.
O número de atualizações que ainda podem afetar escolhas é floor((I-1)/B).

| B | B/16 | Atualizações úteis com I=740 |
|---:|---:|---:|
| 80 | 5,00 | 9 |
| 100 | 6,25 | 7 |
| 140 | 8,75 | 5 |

Daí a proposta B=80,…,140. **Cinco observações e cinco atualizações são critérios
de projeto, não teoremas nem garantias de precisão estatística.** Depois da
adaptação, E[N_i]=B*P_i, e um operador com Pi=0,001 fica sem observação em um
segmento de 100 com probabilidade aproximada (0,999)^100=90,5%. O warm-up do código
garante primeira observação de cada operador apenas no começo; não se repete por
segmento. B e delta precisam ser avaliados conjuntamente.

Com I=200 e B=100 existe apenas **uma** atualização que afeta escolhas futuras.
A atualização ao final da iteração 200 não influencia aquela execução. A antiga
exclusão de B por orçamento curto não é impedimento matemático para I=740.

## 6. Literatura: valores publicados versus ranges propostos

**Kiefer, Hartl e Schnell (2017), Annals of Operations Research 252, 255–282.**
Conferidos o PDF local, páginas 271–272, seção 4.2 e Tabela 3: piora inicial 4%,
kappa=5, beta=1, ruído de prioridade 6, ruído de inserção 0,04; regret-5 descrito
na página 271. Limites iniciais de destruição 30%/25% para instâncias pequenas/grandes.
O artigo usa destruição decrescente e outros mecanismos ausentes da versão-base.
Relata ajustes de valores vizinhos, não os ranges completos do seu `parameters.txt`.
Referência: [DOI](https://doi.org/10.1007/s10479-016-2151-2);
cópia consultada: `docs/referencias/ALNS_Kiefer.pdf`.

**Røpke e Pisinger (2006), Transportation Science 40, 455–472.** Na versão anterior
ao artigo disponível no repositório DTU, seção 4.3.2, Tabela 2, o limite relativo
de destruição foi testado de 0,05 a 0,50, em passos de 0,05, com 0,40 escolhido.
Eles sorteiam a quantidade removida entre um piso e um teto; aqui a fração determina
um pedido fixo. É precedente próximo, não transferência direta de um ótimo.
Também reportam fração de piora 0,05 e ruído 0,025.
[Texto primário na DTU](https://backend.orbit.dtu.dk/ws/portalfiles/portal/3154899/An%20adaptive%20large%20neighborhood%20search%20heuristic%20for%20the%20pickup%20and%20delivery%20problem%20with%20time%20windows_TechRep_ropke_pisinger.pdf).

**Manual oficial do irace**, seções 5.1, 7, 10.1 e 10.7: fundamenta domínios,
escala log, testes separados, escolha de Friedman e dimensionamento da campanha.
O orçamento depende do problema; o manual não certifica suficiência por uma regra
de 200 avaliações por parâmetro. Friedman trabalha com postos, então não é correto
afirmar que a instância de FO maior necessariamente domina o racing pela escala.
[Manual consultado em 10/09/2026](https://mlopez-ibanez.github.io/irace/irace-package.pdf).

Formulação defensável para a dissertação: os valores publicados ancoram os
domínios; seus limites são escolhas experimentais justificadas pela interpretação
matemática, escala da instância e piloto no treino. Não atribuir intervalos
inteiros a artigos que publicam apenas valores finais.

## 7. Ajustes de protocolo antes da campanha longa

1. **Escolher 740 iterações por avaliação**, se esse é o uso pretendido, e medir
   custo atual. Uma corrida com mais avaliações do irace, mas ALNS de 200 passos,
   não resolve a diferença de horizonte. Usar 200 por economia continua possível,
   mas exige validar transferência no treino antes de congelar a escolha.
2. **Preparar um cenário novo**, preservando os antigos. Ao incluir B, remover a
   sobreposição final `--selecao-reativa-b` nos dois wrappers, atualizar default,
   planilha e documentação. Testar que dois valores distintos chegam ao solver;
   apenas aparecerem no CSV do irace não comprova isso. Remover a regra proibida
   ligada ao piso quando esse parâmetro sair do espaço.
3. **Separar as referências.** O default do irace com rho=0,0476 usa, em 740,
   beta=0,995894 e Tmin=1,94/5,79. O default de produção usa beta=0,97 e piso 0,05,
   alcançado após cerca de 221/256 resfriamentos. São políticas distintas.
   Comparar com a referência do irace e com o padrão real de produção, identificados.
4. **Piloto no treino:** 10–12 configurações do espaço proposto, incluindo a
   referência, por 5 sementes novas em cada uma das duas instâncias. Isso dá
   100–120 execuções a 740 iterações. Incluir verificações dirigidas dos extremos
   que a amostra não cobrir; contrastes de um fator por vez servem para diagnóstico,
   sem tratar resultados como ótima escolha conjunta.
5. **Medir** FO por componente, factibilidade completa, faltantes nas candidatas,
   iterações cumpridas, tempo, remoções pedidas/efetivas, sucesso do reparo,
   aceitação na cauda e observações/probabilidades por operador. Elites no limite
   indicam possível expansão; empate de desempenho não prova irrelevância.
6. **Executar um piloto do racing** após o piloto de comportamento. O launcher
   documenta 750 avaliações como mínimo para o cenário antigo; com dez parâmetros,
   confirmar o mínimo aceito pela versão instalada, sem presumir que permanece 750.
   O cenário de piloto deve evitar avaliação automática no conjunto de teste.
7. **Congelar campanha:** código, iniciais, pesos/hash, instâncias, Python 3.11.9,
   R/irace, sementes e orçamento. Rodar `--check`, testes pertinentes do runner e
   uma Toy após implementar mudanças. Calibrar o paralelismo e o teto pelo custo
   atual; qualquer avaliação truncada exige investigação. O teto é verificado
   entre iterações, portanto não é limite rígido de parede.
8. **Rodar a campanha completa.** 2.400 avaliações é um orçamento inicial
   admissível, não garantia de convergência. Se houver recursos, repetir o irace
   com outra semente para medir estabilidade da seleção. Estimar tempo por
   N_avaliacoes * tempo_medio / paralelismo, acrescentando sobrecarga, desequilíbrio
   e validações, com medições atuais da máquina.
9. **Escolher no treino/validação e avaliar no teste.** O teste automático atual
   avalia elites intermediárias e finais; isso não causa vazamento por si só.
   Usá-lo para escolher ranges ou a elite final transforma-o em validação.
   Cinco sementes por instância são evidência preliminar; recomendo 20–30 sementes
   novas e pareadas para a comparação final, com diferença média/mediana, intervalo
   de confiança e teste pareado adequado por instância. O tamanho amostral ideal
   depende da variância e do efeito relevante, não de uma regra universal de 30.

Apenas duas instâncias de treino e duas de teste limitam a generalização;
sementes adicionais não criam novas instâncias. Não escolher ranges usando o teste.
Instâncias em que a heurística não achou solução não estão, só por isso, provadas
inviáveis. Resultados antigos com pesos/semântica diferentes não são baselines
numéricas da campanha nova.

## 8. Escopo desta avaliação

Foram inspecionados parâmetros, wrappers, runner, seleção, destrutivos, reparos,
pesos, iniciais e referências primárias. As três iniciais foram revalidadas sem
reconstrução. Não foi executado ALNS, racing, teste de desempenho ou suíte completa;
portanto não há aqui medição de ganho nem previsão atualizada de duração da campanha.
Os arquivos operacionais e as campanhas anteriores permanecem preservados.
