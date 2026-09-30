# Espaço de busca e parâmetros fixos do ALNS proposto

> Cenário vigente: `alns_reativo_740_4inst`, com horizonte operacional de 740.
> Dos 51 parâmetros
> que o solver aceita em `PARAMETROS_ALNS`, **10 são sintonizados**.
> O cenário `alns_proposto` (nove parâmetros) é usado só pelo `smoke_toy`.

## 1. O que o irace sintoniza: 10 parâmetros

| Parâmetro | Tipo | Domínio | Referência |
|---|---|---|---|
| fracao_destroy | real | 0,05–0,40 | 0,18 |
| fracao_piora_inicial | real, log | 0,01–0,30 | 0,05 |
| razao_declinio | real, log | 0,0001–0,1 | 0,0476 |
| penalidade_nao_alocada | real, log | 100–10.000 | 1.000 |
| repair_k_regret | inteiro | 2–8 | 5 |
| repair_noise_insercao | real | 0–0,20 | 0,04 |
| repair_noise_prioridade | inteiro | 0–12 | 6 |
| selecao_reativa_delta | real, log | 0,5–12 | 2 |
| destroy_kappa | real | 1–10 | 5 |
| selecao_reativa_b | inteiro | 80–140 | 100 |

**Nenhum parâmetro condicional.** As 10 declarações pertencem a toda configuração.
O uso efetivo em cada execução depende dos operadores sorteados.
O piso `minimo_destroy` é fixado em 3 pelo `protocolo.toml`; não há regra forbidden.
A fundamentação matemática e bibliográfica está nas seções abaixo.

## 2. Derivados em tempo de execução: 2 parâmetros

`taxa_resfriamento = rho^(1/I)` e `temperatura_minima = rho*T0`.
A escala de ruído `repair_p_max_noise=None` usa a estimativa operacional 550;
None representa ausência de sobreposição, não ausência de ruído.
A referência de sintonia difere da produção com taxa 0,97 e piso absoluto 0,05.
Na Toy de controle, isso distingue FO final 35 (rho=0,0476) de FO 25 (CLI padrão),
com o mesmo Python 3.11.9, sementes 42 e 740 iterações. Os parâmetros completos
e a trajetória, não apenas a FO, identificam a referência.

## 3. Orçamento: 3 parâmetros

> Horizonte operacional de 740 iterações, por custo. `alns_reativo_1480` (I=1480,
> B de 80 a 290) fica para uso futuro; evidência e decisão em
> [experimentos](EXPERIMENTOS.md#decisões-em-aberto).

I=740; teto de segurança=2400 s; `max_iters_sem_melhoria=741`, desativado.
O launcher sem `-Iters` lê 740 do `protocolo.toml` do cenário (`alns_proposto` usa 200).
O orçamento em iterações não iguala trabalho nem tempo. Avaliações truncadas
precisam ser investigadas e não entram como execuções completas.

## 4. Parâmetros fixos

Piso de destruição 3, `worst_sample_size=12`, `destroy_beta=1` e portfólio completo:
16 destrutivos e 11 reparos. O pior destrutivo amostrado remove no máximo 12 aulas.
Seleção reativa, temperatura automática, resfriamento geométrico, avaliação
incremental. Reaquecimento, penalidade adaptativa e destruição decrescente desligados.
B e kappa não são sobrescritos pelos wrappers. Um conflito com os parâmetros
fixos do protocolo gera erro, em vez de registrar um valor e executar outro.

O limite B=80-140 fornece 5-8,75 observações uniformes esperadas por destrutivo e
5-9 atualizações úteis em 740 passos. Esses critérios não garantem precisão das
médias: as probabilidades adaptadas deixam de ser uniformes.

## 5. Piloto e referências

Plano, sementes e comandos do piloto estão em
[experimentos](EXPERIMENTOS.md#piloto-de-parâmetros). As iniciais são carregadas,
nunca reconstruídas; código, parâmetros, pesos, entradas, iniciais e plano ficam
congelados e com hash, e o conjunto de teste é excluído.

## 6. Contagem para rastreabilidade

| Classe | Quantidade |
|---|---:|
| Sintonizados pelo irace | **10** |
| Fixos e ativos | 10 |
| Derivados do cronograma | 2 |
| Orçamento | 3 |
| Inertes ou sem sobreposição na configuração vigente | 26 |
| **Total em `PARAMETROS_ALNS`** | **51** |
| Só na assinatura, invisíveis ao `config.py` | 3 |

**Dos 51 parâmetros do dicionário, 26 não têm efeito como valores fixos de busca
no protocolo vigente** (inclui features desligadas, diagnósticos e None para
estimar a escala de ruído). A classificação refere-se aos valores da configuração,
não à afirmação de que todos esses nomes seriam incapazes de alterar outro método.

As contas abaixo usam as iniciais científicas: VIX_20232 tem 65 aulas, 48 removíveis e FO 565;
ALG_20232 tem 94 aulas removíveis e FO 1685. Semente de construção 42 e pesos operacionais
do modelo `periodos_vagos`. ALG_20241 (FO 400) e VIX_20241 (FO 285), que entraram no
treino depois, não estão nessas contas. Os cálculos justificam escolhas de projeto; propostas de
sensibilidade abaixo não são mudanças aprovadas nem prova de que os limites sejam ótimos.

## 7. Fundamentação da destruição

O pedido de destruição é

\[
k=\min\{|s|,\max(m,\operatorname{round}(f|s|))\}.
\]

Com f=0,18, as iniciais de treino pedem k=12 e k=17. Todos os valores m=1,…,10
produzem o mesmo pedido. Quando m domina, é a fração que perde efeito localmente.
Por isso o cenário vigente fixa m=3 e dispensa regra forbidden: duplicidade de
comportamento não é inviabilidade.

Em VIX, f=0,40 pede 26 aulas, equivalentes a **54% das 48 removíveis** na inicial;
em ALG pede 38. Portanto 40% do total já é destruição expressiva. Não aumentar o
teto antes de medir tempo e sucesso dos reparos. Se o piloto concentrar elites no
limite inferior, testar 0,02 antes de congelar a campanha; isso é expansão
exploratória própria, não intervalo publicado.

O pedido não garante remoção igual para todos os operadores. Em particular,
`worst_destroy` seleciona entre uma amostra de tamanho `worst_sample_size=12` e
remove no máximo essa quantidade. Na inicial ALG, f=0,18 pede 17, mas esse operador
remove no máximo 12. Variações de f acima desse patamar não ampliam sua remoção.

Logo **`worst_sample_size` é parâmetro de método e custo, não apenas orçamento**.
Fica fixo em 12, declarando o limite. Uma sensibilidade separada com 12, 24 e 48 no
treino, com os demais valores fixos, decidiria se vale outra dimensão na campanha.
Esses valores são uma proposta de duplicação progressiva, sem precedente bibliográfico
específico verificado. Não mudar silenciosamente a semântica do operador.

Para kappa, o código sorteia índice `floor(n * U**kappa)`. Se U é uniforme,

\[
E[U^\kappa]=\frac1{\kappa+1},\qquad
P(U^\kappa<a)=a^{1/\kappa}.
\]

Antes do arredondamento, a chance de escolher no primeiro décimo do ranking vai
de 10% em kappa=1 para 63,1% em 5 e 79,4% em 10. O parâmetro modifica diretamente
diversificação/intensificação e afeta mais operadores que os ruídos de reparo.
Por isso é sintonizado, enquanto `destroy_beta`, que só afeta `related_destroy`,
fica fixo. Manter beta=1 também tem precedente em Kiefer.

## 8. Temperatura e penalidade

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

## 9. Reparo e seleção reativa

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

Daí a escolha vigente B=80,…,140. **Cinco observações e cinco atualizações são critérios
de projeto, não teoremas nem garantias de precisão estatística.** Depois da
adaptação, E[N_i]=B*P_i, e um operador com Pi=0,001 fica sem observação em um
segmento de 100 com probabilidade aproximada (0,999)^100=90,5%. O warm-up do código
garante primeira observação de cada operador apenas no começo; não se repete por
segmento. B e delta precisam ser avaliados conjuntamente.

## 10. Literatura e limites das justificativas

Referências conferidas em 10/09/2026.

**Kiefer, Hartl e Schnell (2017), Annals of Operations Research 252, 255-282.**
No PDF local, páginas 271-272, seção 4.2 e Tabela 3: piora inicial 4%,
kappa=5, beta=1, ruído de prioridade 6, ruído de inserção 0,04; regret-5 descrito
na página 271. Limites iniciais de destruição 30%/25% para instâncias pequenas/grandes.
O artigo usa destruição decrescente e outros mecanismos ausentes da versão-base.
Relata ajustes de valores vizinhos, não os ranges completos do seu `parameters.txt`.
Referência: [DOI](https://doi.org/10.1007/s10479-016-2151-2);
cópia consultada: `docs/referencias/ALNS_Kiefer.pdf`.

**Røpke e Pisinger (2006), Transportation Science 40, 455-472.** Na versão anterior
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

## 11. Domínios para campanhas temporais comparáveis

Esses domínios são propostas operacionais para piloto; não são parâmetros já sintonizados.
O protocolo fixa tempo total e horizonte térmico antes do irace. Eles não fazem parte do
espaço de configurações. A ficha histórica de dez parâmetros UFES permanece válida para
a campanha de 740 iterações.

| Caso | Parâmetro | Domínio |
|---|---|---|
| BRKGA UFES/ITC | população | inteiro 20–200 |
| BRKGA UFES/ITC | fração elite | 0,10–0,35 |
| BRKGA UFES/ITC | fração mutantes | 0,05–0,30 |
| BRKGA UFES/ITC | probabilidade de herança elite | 0,55–0,90 |
| BRKGA UFES/ITC | tamanho da RCL | inteiro 1–8 |
| ALNS ITC | fração máxima removida | 0,04–0,20 |
| ALNS ITC | kappa | 1–10 |
| ALNS ITC | regret-k | inteiro 2–8 |
| ALNS ITC | ruído | 0–0,20 |
| ALNS ITC | B da seleção reativa | inteiro 20–120 |
| ALNS ITC | delta da seleção reativa | 0,5–4 |
| ALNS ITC | fração de piora inicial | log, 0,01–0,30 |
| ALNS ITC | razão de declínio | log, 0,001–0,10 |
| ALNS ITC | penalidade interna por faltante | log, 100–10000 |

Arquivos executáveis em `tuning/irace/comparacao/`. ALNS UFES reaproveita o domínio
de dez parâmetros do cenário vigente, com referência de razão 0,0476 e orçamento
temporal declarado no plano. Isso não equivale ao default absoluto da CLI.

O modo temporal UFES é opção de execução, não um novo parâmetro do mapeamento histórico
`PARAMETROS_ALNS`. A validação BRKGA exige população com descendentes e pais não elite;
os intervalos acima preservam essa condição mesmo com arredondamento.
