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

## 7. Fundamentação e limites

Destruição: `k=min(|s|, max(m, round(f*|s|)))`, com piso m=3. `worst_sample_size=12`
limita a remoção do pior destrutivo amostrado, independentemente de pedidos maiores.
`floor(n*U**kappa)` favorece índices iniciais: E[U^kappa]=1/(kappa+1).

Temperatura: T0=X*F0/ln(2), Tt=T0*rho^(t/I), com piso rho*T0. A inicial completa
exclui faltantes de F0; a penalidade interna atua nas candidatas parciais e no sinal
reativo. Nenhum valor finito garante factibilidade: ela vem da incumbente validada.
Domínio de rho não garante busca fria ao final; concentração no piso exige estudo novo.

Ruído de inserção: escala operacional 550, sem interpretação de limite superior da FO.
Alternativas ausentes do regret recebem essa escala. Ruído de prioridade depende da
regra e só atua no reparo que o utiliza; as dez declarações não são dez efeitos em
cada iteração. Probabilidades reativas obedecem Pi/Pj=(Mj/Mi)^delta. B=80–140 fornece
5–9 atualizações úteis a 740 passos, mas probabilidades pequenas deixam operadores
sem novas observações. Warm-up ocorre no começo, não em todo segmento.

Os domínios são escolhas experimentais, não intervalos ótimos publicados. Kiefer,
Hartl e Schnell (2017) ancoram valores de kappa, beta, ruído e regret, com mecanismos
que diferem desta implementação. Røpke e Pisinger (2006) fundamentam destruição e SA
em outro problema. O manual irace não garante suficiência por avaliações/parâmetro.

- [Kiefer et al.](https://doi.org/10.1007/s10479-016-2151-2).
- [Røpke e Pisinger](https://doi.org/10.1287/trsc.1050.0135).
- [Manual irace](https://mlopez-ibanez.github.io/irace/irace-package.pdf).

## 11. Domínios para campanhas temporais comparáveis

Estes intervalos são propostas para piloto, não parâmetros validados. A comparação
principal usa ALNS e BRKGA sintonizados por tempo; a ficha de dez parâmetros UFES descreve
o estudo complementar de 740 iterações. Orçamento e horizonte térmico são fatores do
protocolo, fixados antes do irace.

| Caso | Parâmetro | Domínio |
|---|---|---|
| BRKGA UFES/ITC | população | derivado do custo medido; mínimo 3 |
| BRKGA UFES/ITC | fração elite | 0,10–0,35 |
| BRKGA UFES/ITC | fração mutantes | 0,05–0,30 |
| BRKGA UFES/ITC | probabilidade de herança elite | 0,55–0,90 |
| BRKGA UFES/ITC | tamanho da RCL | inteiro 1–8 |
| ALNS ITC | fração máxima removida | 0,04–0,20 |
| ALNS ITC | kappa | 1–10 |
| ALNS ITC | regret-k | inteiro 2–8 |
| ALNS ITC | ruído | 0–0,20 |
| ALNS UFES/ITC | B da seleção reativa | derivado da vazão medida |
| ALNS ITC | delta da seleção reativa | 0,5–4 |
| ALNS ITC | fração de piora inicial | log, 0,01–0,30 |
| ALNS ITC | razão de declínio | log, 0,001–0,10 |
| ALNS ITC | penalidade interna por faltante | log, 100–10000 |

Arquivos executáveis em `tuning/irace/comparacao/`. B e população dos arquivos-base
são substituídos pelo domínio congelado em `calibracao_temporal` do plano. Sintonia
preservada recusa ausência de piloto e mudança de máquina, código, entradas, orçamento
ou paralelismo. As outras nove declarações UFES mantêm o espaço histórico; ruído e
penalidade interna continuam ativos até os estudos específicos justificarem fixá-los.

O piloto compara perfis leve, referência e ampla, no treino, com limites e sementes
declarados. Registra preparação, construção, avaliações/decodificação/validação,
população inicial, gerações completas, memória por processo e FO por tempo. Para B,
exige cinco observações uniformes esperadas por destrutivo e pelo menos cinco segmentos:
`B_min=5*n_destrutivos`, `B_max=floor(min_iteracoes/5)`. Um intervalo vazio ou com
limites iguais pede maior orçamento ou revisão explícita desse critério.
São expectativas, não garantias de
observação após adaptação. O horizonte térmico sugerido é a mediana das iterações medidas.

Para a população, usa o maior custo de avaliação completa observado em todos os perfis,
reservando 10% do tempo de busca ao overhead e tempo para população inicial mais cinco
gerações. O teto deve superar 3 e não excede a maior população testada; o irace exige
limites distintos também neste domínio inteiro. Avaliações interrompidas são
censuradas: ausência de avaliação completa impede calibração. Confirmar a referência com
o domínio e horizonte sugeridos antes do racing; as margens não garantem cinco gerações.

O modo temporal UFES é opção de execução, não um novo parâmetro do mapeamento histórico
`PARAMETROS_ALNS`. A validação BRKGA exige população com descendentes e pais não elite;
os intervalos acima preservam essa condição mesmo com arredondamento.

### Escolha opcional da seleção UFES

`alns_ufes_selecao_parameters.txt` acrescenta `selecao_operador` categórico
`{uniforme, selecao_reativa}`. Mantém as outras declarações numéricas do cenário de 740;
δ e B só são ativos na reativa. São 11 declarações, nove ativas na uniforme.
Esse espaço é separado e optativo; não modifica a sintonia concluída nem demonstra
contribuição marginal. A ablação mantém os demais parâmetros iguais entre os controles.
Antes de sintonia temporal, os intervalos precisam de piloto no orçamento escolhido.
