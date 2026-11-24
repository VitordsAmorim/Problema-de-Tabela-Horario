# Espaço de busca e parâmetros fixos do ALNS proposto

> Sintonia temporal UFES: `alns_ufes_11`, com 11 parâmetros conjuntos em escala linear.
> O plano-base está em `config/ufes/alns_irace_11.json`. A sequência VIX de cinco dias
> calibrou o espaço nas seis instâncias de treino e selecionou `r02_elite004` a 180 s.
> [Protocolo e registros da sequência VIX](EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix).
> Reprodução a 740 iterações: `alns_reativo_740_4inst`.
> Dos 51 parâmetros
> que o solver aceita na configuração `PARAMETROS_ALNS_LEGADOS`, **10 são sintonizados**
> nesse cenário de reprodução.
> O cenário `alns_proposto` (nove parâmetros) é usado só pelo `smoke_toy`.

As seções 1 a 7 descrevem o cenário de reprodução a 740 iterações. A seção 8 descreve
o espaço temporal implementado: **11 parâmetros juntos**, todos os reais em escala
linear, com faixas sujeitas aos pilotos indicados. `PARAMETROS_ALNS` contém 46 campos;
os cinco campos térmicos retirados são aceitos somente pela representação legada
explícita. Novas configurações usam temperaturas inicial e mínima absolutas.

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
A referência histórica de sintonia difere do controle legado com taxa 0,97 e piso 0,05.
Na Toy de controle, isso distingue FO final 35 (rho=0,0476) de FO 25 (outro controle legado),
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
| Fixos e ativos | 9 |
| Derivados do cronograma | 2 |
| Orçamento | 3 |
| Inertes ou sem sobreposição na configuração de reprodução | 27 |
| **Total em `PARAMETROS_ALNS_LEGADOS`** | **51** |
| Só na assinatura, invisíveis ao `config.py` | 3 |

**Dos 51 parâmetros do dicionário, 27 não têm efeito como valores fixos de busca
no protocolo de reprodução** (inclui features desligadas, diagnósticos e None para
estimar a escala de ruído). A classificação refere-se aos valores da configuração,
não à afirmação de que todos esses nomes seriam incapazes de alterar outro método.
`checar_regras_de_dominio` é argumento de compatibilidade: as regras de domínio
são verificadas incondicionalmente, inclusive quando o argumento é `false`.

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

## 8. Matriz dos 51 parâmetros e decisão para o próximo irace

A sintonia temporal UFES usa **11 parâmetros explorados conjuntamente**, sem
rodadas separadas para controle geral e operadores. O autor aprovou as faixas
exploratórias abaixo, com confirmação pelos pilotos indicados. Os pilotos validam
custo, vazão, limites e comportamento; não constituem etapas de sintonia por blocos.
O espaço `alns_ufes_11` usa a parametrização térmica absoluta. Cada plano calibrado
congela o orçamento, o horizonte e o domínio temporal de B a partir do seu piloto.
O cenário de reprodução a 740 iterações continua com dez parâmetros.

A coluna de referência descreve `r03_c374`, selecionada a 740 iterações, incluindo
valores registrados que são ignorados ou derivados. Ela não declara que essa
configuração esteja sintonizada para 180 segundos. Os 51 nomes preservam o inventário
aceito, inclusive as cinco entradas térmicas exclusivas de compatibilidade legada.

**Próximo irace: recomendação** registra a avaliação técnica consolidada com as
decisões do autor. **SIM** identifica os 11 parâmetros da sintonia conjunta;
**NÃO** mantém a chave fora, como valor fixo, derivação, fator de protocolo ou entrada
substituída. As faixas são exploratórias, não intervalos ótimos já demonstrados.
Uma faixa fixa não deve virar declaração numérica de extremos iguais no `parameters.txt`.

**Todos os parâmetros reais do próximo irace usarão escala linear.** Não haverá
exploração logarítmica. As faixas indicam mínimo e máximo; conjuntos entre chaves
são pontos de piloto, não categorias do espaço principal. Os tipos seguem a
[documentação oficial do irace](https://mlopez-ibanez.github.io/irace/reference/readParameters.html).

<!-- matriz-parametros-inicio -->
| Grupo | Parâmetro | Faixa de exploração proposta | Próximo irace: recomendação | Efeito e condição de uso | Referência r03_c374 (740) | Justificativa para incluir ou manter fora | Origem da proposta |
|---|---|---|---|---|---|---|---|
| Destruição | `fracao_destroy` | Real linear 0,05–0,40 | SIM — manter | Solicita k=max(mínimo, round(fração × aulas alocadas)), limitado às aulas alocadas; a remoção efetiva depende do operador e das fixações. | 0,171160 | Controla a intensidade da perturbação em vários operadores. Manter a faixa e medir o custo por tempo; o worst pode saturar na amostra. | Faixa mantida na decisão de sintonia conjunta |
| Destruição | `minimo_destroy` | Fixo 3 | NÃO — manter fixo | Piso do pedido de remoção; só atua quando supera a parcela definida pela fração. | 3 | Manter o piso e sintonizar a fração reduz dimensões sem retirar a proteção para pedidos pequenos. Não há sensibilidade adicional prevista nesta revisão. | Fixação confirmada pelo autor |
| Destruição | `destroy_ops_ativos` | Fixo None = catálogo completo | NÃO — manter fixo | Seleciona os destrutivos disponíveis; None usa os 16 do catálogo. | None (16 destrutivos) | Preservar o portfólio aprovado. Uma eventual exclusão de operadores exige ablação própria e revisão de B; não entra nesta sintonia. | Manutenção aprovada pelo autor |
| Destruição | `worst_sample_size` | Inteiro 12–48; piloto prévio {12, 24, 48} | SIM — adicionar após piloto | Tamanho da amostra avaliada pelo worst_destroy; também limita sua quantidade de remoções. | 12 | Altera alcance e custo, além de quais candidatos disputam as posições mesmo com k menor que 12. Confirmar custo, vazão e faixa no piloto antes de congelar o cenário temporal. | Inclusão e faixa aprovadas, com piloto prévio |
| Destruição | `destroy_kappa` | Real linear 1–10; piloto de borda {10, 15, 20}, incluindo a referência | SIM — manter | Favorece posições iniciais dos rankings por floor(n × U^kappa); 1 corresponde a sorteio uniforme por posição. | 9,645645 | Atua em vários destrutivos. A referência próxima de 10 motiva testar a borda, mas a ampliação depende do piloto; 1–20 não está aprovado. | Faixa 1–10 aprovada; piloto antes de ampliar |
| Destruição | `destroy_beta` | Fixo 1 | NÃO — manter fixo | Pondera a semelhança do número de alunos no related_destroy, somada ao termo de conflitos. | 1 | Manter a ponderação atual por decisão do autor. Não incluir no irace nem programar sensibilidade nesta rodada. | Fixação aprovada pelo autor |
| Destruição | `destroy_limit_decrescente` | Fixo false | NÃO — manter fixo | Quando ligado, sorteia k entre mínimo e limite decrescente, substituindo o pedido pela fração fixa. | false | Mecanismo desligado por decisão do autor. Sua remoção do código fica para depois, sem abrir uma variante nesta sintonia. | Desligamento confirmado; remoção de código adiada |
| Destruição | `destroy_pct_inicial` | Fixo 0,30, inativo | NÃO — manter fixo | Define o limite inicial da destruição decrescente; None reutiliza fracao_destroy. | 0,30 (inativo) | Não atua com destroy_limit_decrescente=false. Manter fora do irace e preservar o código por enquanto. | Condicional desligado por decisão do autor |
| Destruição | `destroy_delta` | Fixo 3, inativo | NÃO — manter fixo | Controla a queda do limite de destruição e seu piso aproximado n0/delta; o código usa inteiro de pelo menos 2. | 3 (inativo) | Não é o expoente da seleção reativa. Sem destruição decrescente, abrir seu domínio produz configurações equivalentes; remoção do código adiada. | Condicional desligado por decisão do autor |
| Reparo | `repair_ops_ativos` | Fixo None = catálogo completo; ablação por exclusão individual | NÃO — manter fixo | Seleciona os reparos disponíveis; None usa os 11 do catálogo. | None (11 reparos) | Há motivação para investigar greedy_repair, mas ausência de melhorias atribuídas não prova benefício da retirada. Preservar o portfólio até ablação. | Protocolo e diagnóstico de operadores |
| Reparo | `repair_k_regret` | Inteiro 2–8; piloto de borda {8, 10, 12} | SIM — manter | Número de alternativas no regret; alternativas ausentes acrescentam repair_p_max_noise ao cálculo. | 8 | A referência está no teto. Investigar 10 e 12 antes de ampliar; separar efeito das alternativas reais e do preenchimento das ausentes. A faixa 2–12 não está aprovada. | Faixa 2–8 aprovada; piloto antes de ampliar |
| Reparo | `repair_noise_insercao` | Real linear 0–0,20; piloto {0; 0,001; 0,005} além da referência | SIM — manter | Ruído uniforme de amplitude mu × pmax nos reparos com ruído; zero desliga os sorteios desse ruído. | 0,000985 | Manter livre e confirmar a faixa no piloto. Ruído pequeno pode desempatar custos iguais; proximidade de zero não prova irrelevância nem justifica estreitar a faixa. | Faixa e escala linear aprovadas, com piloto |
| Reparo | `repair_p_max_noise` | Manter None, estimativa atual 550 | NÃO — manter escala atual | None estima 550; escala a amplitude do ruído e preenche alternativas ausentes do regret, inclusive sem ruído. | None (estimativa 550) | Acopla amplitude do ruído e alternativas ausentes do regret. Manter a escala atual evita acrescentar uma dimensão sem pergunta experimental específica; não é limite provado da FO. | Manutenção na decisão de sintonia conjunta |
| Reparo | `repair_noise_prioridade` | Inteiro 0–12 | SIM — manter | Soma ruído inteiro uniforme entre -nu e +nu à prioridade das aulas no 2stage_best_noise_repair; depende da regra de prioridade sorteada. | 5 | Inclui ausência da perturbação adicional e valores ao redor da referência. Zero não elimina a escolha aleatória da regra de prioridade. | Faixa mantida na decisão de sintonia conjunta |
| Reparo | `checar_regras_de_dominio` | Fixo true | NÃO — manter fixo | Argumento mantido por compatibilidade; as regras de domínio são verificadas mesmo com false. | true (sem efeito como chave) | Excluir da sintonia: não altera o mecanismo e não permite relaxar regras hard. A validação canônica permanece obrigatória. | Implementação atual em hard_checks.py |
| Seleção | `selecao_operador` | Fixo selecao_reativa; controle separado {uniforme, selecao_reativa} | NÃO — manter fixo | Escolhe adaptação reativa ou probabilidades uniformes; ambas preservam aquecimento inicial sem reposição. | selecao_reativa | Usar uniforme em ablação com parâmetros iguais. O cenário opcional de 11 declarações escolhe variante e responde outra pergunta; não é necessário à sintonia principal. | Controle implementado e cenário opcional |
| Seleção | `selecao_reativa_b` | Inteiro 80–140 como referência; confirmar no piloto temporal | SIM — manter | Iterações por segmento de atualização; na uniforme delimita métricas sem adaptar probabilidades. | 85 | O domínio definitivo depende da vazão no orçamento e na máquina escolhidos. O piloto verifica observações por operador e segmentos completos; 80–140 não se transfere automaticamente ao tempo. | Referência 80–140 aprovada, sujeita ao piloto |
| Seleção | `selecao_reativa_delta` | Real linear 0,5–12 | SIM — manter | Concentra probabilidades conforme médias de pontuação: Pi/Pj=(Mj/Mi)^delta; sem efeito na uniforme. | 0,705920 | Controla adaptação suave ou forte. Avaliar junto de B e da penalidade, observando concentração e operadores sem novas amostras. | Faixa aprovada com exploração linear |
| Temperatura | `temperatura_inicial_modo` | Somente compatibilidade legada | NÃO — fora da configuração ativa | Seleciona inicialização automática ou absoluta somente em configurações legadas explícitas. | auto | A configuração nova tem um único mecanismo absoluto. O novo espaço rejeita esta chave; registros históricos continuam legíveis. | Simplificação implementada |
| Temperatura | `temperatura_inicial` | Real linear 10–500; confirmar no piloto | SIM — incluir | Fornece diretamente T0 para a aceitação SA, sem depender da FO da inicial. | 5 (ignorado na referência legada) | Controla a aceitação inicial em unidades da pontuação interna. Efeitos devem ser confirmados no piloto e em conjunto com penalidade e operadores. | Faixa aprovada; mecanismo absoluto implementado |
| Temperatura | `fracao_piora_inicial` | Somente compatibilidade legada | NÃO — substituído por temperatura_inicial | No caminho legado, calcula T0=X × max(pontuação inicial, 1e-9)/ln(2). | 0,028856 | A configuração nova usa T0 absoluto. O espaço de 11 rejeita X; a leitura legada preserva a reprodução dos controles. | Substituição implementada |
| Temperatura | `razao_declinio` | Somente compatibilidade legada | NÃO — substituído por temperatura_minima | No caminho legado, define Tmin/T0 e deriva a taxa geométrica pelo horizonte I. | 0,000586 | A configuração nova usa Tmin absoluto e deriva internamente a razão entre extremos. A razão permanece no registro efetivo, sem ser entrada sintonizada. | Substituição implementada |
| Temperatura | `taxa_resfriamento` | Derivada: (Tmin/T0)^(1/H), sem entrada própria | NÃO — derivado | Fator geométrico derivado das temperaturas e do horizonte H fixado no protocolo. | 0,97 registrado; efetivo derivado | Preserva duas dimensões térmicas. O resfriamento continua por iteração, com piso Tmin; a taxa efetiva é registrada. Entrada direta somente para reprodução legada. | Derivação implementada |
| Temperatura | `temperatura_minima` | Real linear 0,001–5; confirmar no piloto | SIM — incluir | Na parametrização aprovada, fornece o piso térmico absoluto e participa da derivação de toda a curva de resfriamento. | 0,05 registrado; efetivo derivado | Controla a aceitação no final e a trajetória térmica. Exigir 0 < Tmin < T0; as faixas aprovadas já satisfazem essa condição. | Faixa e parametrização absoluta aprovadas |
| Temperatura | `resfriamento_modo` | Geométrico como regra única, sem entrada configurável | NÃO — fora da configuração ativa | Multiplica T pela taxa derivada após cada iteração, respeitando Tmin. | geometrico | O autor escolheu um único mecanismo. A chave é aceita somente em configurações legadas; o novo espaço rejeita modos alternativos. | Simplificação implementada |
| Penalidade | `penalidade_nao_alocada` | Real linear 100–10000; piloto {1000, 5000} além da referência | SIM — manter | Lambda na pontuação interna FO + lambda × faltantes; afeta aceitação e sinal reativo, sem alterar a FO oficial. | 8419,777983 | Analisar frequência e qualidade das candidatas parciais no piloto e na sintonia conjunta. A factibilidade final vem da incumbente validada; a penalidade externa do irace é distinta. | Faixa e escala linear aprovadas; adaptativa desligada |
| Penalidade | `penalidade_adaptativa` | Fixo false | NÃO — manter fixo | Ligada, substitui lambda fixo por penalidade variável, inicialmente max(1, FO inicial/número de aulas). | false | Manter a penalidade constante para que lambda seja a dimensão sintonizada. A adaptação muda o mecanismo e permanece desligada. | Desligamento confirmado pelo autor |
| Penalidade | `penalidade_alpha` | Fixo 1,001; sem faixa liberada enquanto adaptação estiver desligada | NÃO — manter fixo | Na adaptação, divide a penalidade por alpha após aceitar completa e multiplica após aceitar parcial, respeitando pisos/teto. | 1,001 (inativo) | Não atua com penalidade constante. Não gastar avaliações em uma dimensão inativa; a escala futura depende da frequência de atualizações. | Condicional de mecanismo desligado |
| Penalidade | `penalidade_p_max` | Fixo None; sem domínio próprio na versão-base | NÃO — manter fixo | Teto da penalidade adaptativa; None estima 550 a partir de três pesos e fator 5. | None (inativo) | Não limita lambda constante. A estimativa é operacional e não prova dominância sobre toda a FO; estudar somente junto da variante adaptativa. | Condicional de mecanismo desligado |
| Reaquecimento | `reheat_ativo` | Fixo false | NÃO — manter fixo | Ativa atribuição de nova temperatura após estagnação, sem restaurar a solução nem reiniciar o orçamento. | false | Reaquecimento foi excluído da base. Estudar como variante separada antes de sintonizar seus parâmetros. | Mecanismo excluído da versão-base |
| Reaquecimento | `reheat_iters` | Fixo 1500; sem faixa liberada enquanto reaquecimento estiver desligado | NÃO — manter fixo | Número de iterações sem novo melhor global para acionar o mecanismo. | 1500 (inativo) | Além de desligado, 1500 não dispararia a 740. Faixa futura dependeria do horizonte/vazão; não reutilizar esse número como escolha validada. | Condicional de mecanismo desligado |
| Reaquecimento | `reheat_psi` | Fixo 0,04; sem faixa liberada enquanto reaquecimento estiver desligado | NÃO — manter fixo | Ao disparar, T recebe max(psi × max(FO corrente,1e-9)/ln(2), Tmin), seguida do resfriamento normal. | 0,04 (inativo) | Usa FO corrente e não garante aumento sobre a temperatura anterior. Sem ativação não tem efeito; sua hipótese precisa ser separada da piora inicial X. | Condicional de mecanismo desligado |
| Orçamento | `iters` | Piloto 740/1480; no temporal, horizonte pela vazão medida | NÃO — fixar no protocolo | Limita passos no modo iterações; no modo tempo atua como horizonte térmico e não encerra a busca. | 740 | Fator de protocolo, fora do irace. Separar extensão com taxa preservada de mudança do resfriamento; fixar I antes da sintonia temporal. | Estudo preparado e calibração temporal |
| Orçamento | `tempo_max_s` | 180 s nos perfis vigentes; pilotos calibram vazão e horizonte nesse orçamento | NÃO — fixar no protocolo | Teto de segurança no estudo por iterações; duração da busca no regime temporal, com verificação cooperativa. | 2400 s (segurança) | Fora do irace: variar duração por configuração torna o orçamento desigual. Calibrar na máquina do experimento; lote 180 s não equivale a sintonia por tempo. | Protocolo temporal; exemplos não aprovam novo orçamento |
| Orçamento | `max_iters_sem_melhoria` | Fixo/desligado: 741 a 740 iterações; None no temporal | NÃO — manter fixo | Interrompe após passos sem melhoria global quando habilitado no modo por iterações. | 741 (desativado) | Desligar para cumprir orçamento comum. No temporal deve ser None: CLI/adaptadores desativam a parada e a API recusa valor diferente. Estagnação não comprova saturação. | Protocolo vigente |
| Avaliação | `avaliacao_incremental` | Fixo true | NÃO — manter fixo | Usa avaliação incremental das inserções para reduzir custo; resultado final continua validado pelo avaliador completo. | true | Decisão de implementação. Conferir equivalência em testes; sintonizar liga/desliga misturaria eficiência computacional com escolha do método. | Implementação validada por controles próprios |
| Avaliação | `debug` | Fixo false em campanha; true só para diagnóstico | NÃO — manter fixo | Habilita logs diagnósticos; checkpoints e trajetória são registrados independentemente dessa chave. | false | Não é escolha científica de qualidade. Sob tempo comum, overhead pode reduzir passos; manter igual entre execuções. | Instrumentação |
| Avaliação | `debug_intervalo` | Fixo 10 | NÃO — manter fixo | Frequência dos logs periódicos quando debug está ativo. | 10 (inativo) | Sem debug não atua; com debug controla observabilidade e custo, não o mecanismo de busca. | Instrumentação |
| Histórico RP | `reaction_factor` | Não aplicável; manter 0,20 | NÃO — manter fixo | Sem efeito atual; historicamente misturava pesos anteriores e novas recompensas do esquema RP. | 0,20 (inativo) | O motor atual não consome o grupo histórico. Adicionar ao irace não restaura o mecanismo. | Compatibilidade histórica |
| Histórico RP | `tamanho_segmento` | Não aplicável; manter 100 | NÃO — manter fixo | Sem efeito atual; era o intervalo de atualização dos pesos RP. | 100 (inativo) | Não confundir com selecao_reativa_b, que governa a seleção vigente. Nenhum domínio útil no motor atual. | Compatibilidade histórica |
| Histórico RP | `peso_minimo` | Não aplicável; manter 0 | NÃO — manter fixo | Sem efeito atual; era o piso dos pesos da antiga roleta RP. | 0 (inativo) | Não impõe piso às probabilidades reativas atuais. Introduzir um piso real seria mudar o mecanismo, não ajustar esta chave. | Compatibilidade histórica |
| Histórico RP | `reward_best` | Não aplicável; manter 8 | NÃO — manter fixo | Sem efeito atual; recompensa simples por nova melhor solução global. | 8 (inativo) | A seleção reativa atual usa médias da pontuação, não esta recompensa. | Compatibilidade histórica |
| Histórico RP | `reward_improve` | Não aplicável; manter 4 | NÃO — manter fixo | Sem efeito atual; recompensa simples por melhora aceita da solução corrente sem novo melhor global. | 4 (inativo) | Não é lido no cálculo de probabilidades vigente; sua variação não cria contraste experimental útil. | Compatibilidade histórica |
| Histórico RP | `reward_accept` | Não aplicável; manter 1,5 | NÃO — manter fixo | Sem efeito atual; recompensa simples por aceitação sem melhoria. | 1,5 (inativo) | Não é lido no cálculo de probabilidades vigente. Excluir do espaço evita dimensão sem efeito. | Compatibilidade histórica |
| Histórico RP | `reward_reject` | Não aplicável; manter 0,5 | NÃO — manter fixo | Sem efeito atual; recompensa simples atribuída a movimento rejeitado. | 0,5 (inativo) | Não é lido no cálculo de probabilidades vigente. Rejeições já entram no sinal definido pelo mecanismo atual. | Compatibilidade histórica |
| Histórico RP | `usar_scores_kiefer` | Não aplicável; manter true | NÃO — manter fixo | Sem efeito atual; escolhia recompensas sigma em lugar das recompensas simples. | true (inativo) | True não ativa esse esquema no motor atual. Tratar como compatibilidade, sem domínio booleano no irace. | Compatibilidade histórica |
| Histórico RP | `sigma1` | Não aplicável; manter 30 | NÃO — manter fixo | Sem efeito atual; recompensa histórica por nova melhor global no esquema Kiefer. | 30 (inativo) | O esquema de recompensas não está conectado ao motor atual. | Compatibilidade histórica |
| Histórico RP | `sigma2` | Não aplicável; manter 15 | NÃO — manter fixo | Sem efeito atual; recompensa histórica por solução aceita, inédita e melhor que a corrente. | 15 (inativo) | O esquema de recompensas não está conectado ao motor atual. Não confundir seu significado com reward_improve sem a condição histórica de ineditismo. | Compatibilidade histórica |
| Histórico RP | `sigma3` | Não aplicável; manter 18 | NÃO — manter fixo | Sem efeito atual; recompensa histórica por solução aceita e inédita sem melhorar a corrente. | 18 (inativo) | O esquema de recompensas não está conectado ao motor atual; rejeições/repetidas recebiam zero naquele esquema. | Compatibilidade histórica |
| Histórico RP | `normalizar_pesos_por_tempo` | Não aplicável; manter true | NÃO — manter fixo | Sem efeito atual; normalizava recompensa média de reparos pela razão tempo de referência/tempo do operador. | true (inativo) | Não torna a seleção atual sensível ao custo temporal. Instrumentar e incorporar eficiência por tempo seria alteração do método. | Compatibilidade histórica |
| Histórico RP | `operador_referencia_tempo` | Não aplicável; manter 2stage_best_repair | NÃO — manter fixo | Sem efeito atual; identificava o reparo usado como referência temporal na normalização histórica. | 2stage_best_repair (inativo) | A normalização histórica não é consumida. Nenhuma escolha categórica útil na versão-base. | Compatibilidade histórica |
<!-- matriz-parametros-fim -->

A decisão é um espaço de **11 parâmetros para o próximo irace, todos juntos**:
conservar oito dimensões do cenário histórico, substituir `fracao_piora_inicial` e
`razao_declinio` por `temperatura_inicial` e `temperatura_minima`, e adicionar
`worst_sample_size`. A amostra governa tanto a abrangência quanto o custo do worst;
a sintonia por tempo avalia esse equilíbrio. Não haverá rodada separada para
parâmetros gerais e parâmetros dos operadores, pois seus efeitos interagem.

A parametrização térmica aprovada tem apenas T0 e Tmin como entradas de temperatura.
O resfriamento geométrico deriva `gamma=(Tmin/T0)^(1/H)` e aplica
`T=max(Tmin, gamma*T)` após cada iteração. H é fixado pelo protocolo e pelo piloto,
fora do irace; não é uma mudança para resfriamento pelo relógio. Os modos térmicos,
X, rho e a taxa como entrada ficam fora da configuração ativa. Configurações que
declaram explicitamente esses campos usam o caminho legado, preservado para os
controles das seções 1 a 7. O novo espaço rejeita esses campos e conflitos com os
valores fixos. Os extremos 50 e 0,05 são apenas referência exploratória inicial.

`minimo_destroy=3` e `destroy_beta=1` ficam fixos, sem sensibilidade adicional
prevista nesta revisão. `repair_p_max_noise=None` conserva a estimativa atual 550.
Os portfólios permanecem completos. Destruição decrescente, penalidade adaptativa e
reaquecimento ficam desligados; a remoção do código da destruição decrescente e de
seus dependentes foi adiada. `iters` e `tempo_max_s` são fatores do protocolo, fora
do irace. Os pilotos de borda de kappa e regret não aprovam novos tetos; devem
incluir a referência e sementes pareadas no treino. A confirmação das faixas,
especialmente B no regime temporal, precede o congelamento do novo cenário.

O estudo preparado de ruído/penalidade usa quatro treinos, três sementes e oito
controles. Novos controles da matriz exigem plano e sementes próprios, sem usar as
seis instâncias reservadas para escolher faixas. Antes de executar, conferir os
hashes das entradas e iniciais: os dados atuais de treino divergem das iniciais
históricas apontadas pelo diagnóstico. Preservar as campanhas e iniciais antigas.

Na [ficha corrente](parametros_espaco_busca_alns_proposto_atual.xlsx), a aba
**Revisão dos 51** apresenta esta matriz e três colunas editáveis:
**Decisão do autor**, **Faixa aprovada** e **Observação do autor**. Esses campos
registram as decisões sobre as faixas e os pilotos associados. Preenchê-los não altera
o solver ou os cenários. O gerador preserva essa aba nas regenerações. As demais
abas continuam descrevendo o cenário de reprodução a 740 iterações. A matriz e as
faixas são conferidas contra `tuning/irace/comparacao/alns_ufes_11_parameters.txt`;
o plano calibrado congela orçamento, horizonte, B, sementes, código e entradas.

Fontes da matriz: [parâmetros tipados](../timetable/solver/alns/ufes/parametros.py),
[valores-base](../timetable/solver/alns/ufes/config.py),
[configuração selecionada](../config/ufes/alns_selecionado.json),
[preparação](../timetable/solver/alns/ufes/preparacao.py),
[destrutivos](../timetable/solver/alns/ufes/destrutivos.py),
[reparos](../timetable/solver/alns/ufes/reparacao.py),
[mecanismos](../timetable/solver/alns/mecanismos.py),
[checagens hard](../timetable/problems/ufes/constraints/hard_checks.py) e
[plano de sensibilidade](../config/ufes/diagnostico_alns.toml).
A proposta histórica de amostras 12/24/48 está no Git:
`c84dcd5:docs/AVALIACAO_PARAMETROS_IRACE_20260910.md`.
Os significados das recompensas históricas podem ser consultados em
`4048630^:timetable/solver/alns.py`; o grupo atual é de compatibilidade.

## 11. Domínios para campanhas temporais comparáveis

Estes intervalos descrevem os arquivos-base executáveis para calibração, não
parâmetros validados. A comparação principal usa ALNS e BRKGA sintonizados por tempo;
as abas técnicas da ficha de dez parâmetros UFES descrevem o estudo complementar de
740 iterações. A seção 8 registra o espaço UFES implementado de 11 parâmetros.
Orçamento e horizonte térmico são fatores do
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

O perfil específico `brkga_api_ufes` mantém dois genes por aula e usa RCL inteira 2–8:
com RCL 1, o gene de escolha não influencia a alocação. Nesse perfil, a população tem
mínimo 20 e teto medido, no máximo 100, sob 180 segundos totais. As outras três faixas
BRKGA da tabela permanecem iguais. O domínio e os comandos dos perfis de 6 horas,
24 horas e uma semana estão no [guia BRKGA](BRKGA_E_CPLEX.md#sintonia-da-api-6-horas-24-horas-e-uma-semana).

Arquivos executáveis em `tuning/irace/comparacao/`. B e população dos arquivos-base
são substituídos pelo domínio congelado em `calibracao_temporal` do plano. Sintonia
preservada recusa ausência de piloto e mudança de máquina, código, entradas, orçamento
ou paralelismo. `alns_ufes_11_parameters.txt` já contém as onze dimensões, temperaturas
absolutas e reais lineares da seção 8; o plano-base usa esse espaço. Arquivos da
representação legada e da escolha opcional uniforme/reativa permanecem separados.
Ruído e penalidade interna integram a sintonia conjunta.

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
`PARAMETROS_ALNS_LEGADOS`. A validação BRKGA exige população com descendentes e pais não elite;
os intervalos acima preservam essa condição mesmo com arredondamento.

### Escolha opcional da seleção UFES

`alns_ufes_selecao_parameters.txt` acrescenta `selecao_operador` categórico
`{uniforme, selecao_reativa}`. Mantém as outras declarações numéricas do cenário de 740;
δ e B só são ativos na reativa. São 11 declarações, nove ativas na uniforme.
Esse espaço é separado e optativo; não modifica a sintonia concluída nem demonstra
contribuição marginal. A ablação mantém os demais parâmetros iguais entre os controles.
Antes de sintonia temporal, os intervalos precisam de piloto no orçamento escolhido.
