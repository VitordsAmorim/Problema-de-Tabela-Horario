# Espaço de busca e parâmetros fixos do ALNS proposto

> Revisado em 10/09/2026. Cenário vigente: `alns_reativo_740`.
> Dos 51 parâmetros
> que o solver aceita em `PARAMETROS_ALNS`, **10 são sintonizados**.
> O cenário `alns_proposto` preserva seus nove parâmetros históricos.
> A descrição anterior está em `legacy/irace_antes_20260910/docs/espaco_de_busca.md`.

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
A fundamentação completa está no [parecer](AVALIACAO_PARAMETROS_IRACE_20260910.md).

## 2. Derivados em tempo de execução: 2 parâmetros

`taxa_resfriamento = rho^(1/I)` e `temperatura_minima = rho*T0`.
A escala de ruído `repair_p_max_noise=None` usa a estimativa operacional 550;
None representa ausência de sobreposição, não ausência de ruído.
A referência de sintonia difere da produção com taxa 0,97 e piso absoluto 0,05.

## 3. Orçamento: 3 parâmetros

I=740; teto de segurança=2400 s; `max_iters_sem_melhoria=741`, desativado.
O launcher sem `-Iters` lê 740 do protocolo novo; o cenário antigo mantém 200.
O orçamento em iterações não iguala trabalho nem tempo. Avaliações truncadas
precisam ser investigadas e não entram como execuções completas.

## 4. Parâmetros fixos

Piso de destruição 3, `worst_sample_size=12`, `destroy_beta=1` e portfólio completo:
16 destrutivos e 11 reparos. O pior destrutivo amostrado remove no máximo 12 aulas.
Seleção reativa, temperatura automática, resfriamento geométrico, avaliação
incremental. Reaquecimento, penalidade adaptativa e destruição decrescente desligados.
B e kappa não são sobrescritos pelos wrappers. Um conflito com os parâmetros
fixos do protocolo gera erro, em vez de registrar um valor e executar outro.

O limite B=80–140 fornece 5–8,75 observações uniformes esperadas por destrutivo e
5–9 atualizações úteis em 740 passos. Esses critérios não garantem precisão das
médias: as probabilidades adaptadas deixam de ser uniformes.

## 5. Piloto e referências

12 configurações = referência mais 11 sorteadas; 5 sementes novas; 2 instâncias
de treino (ALG_20232 e VIX_20232): 120 avaliações a 740 iterações.
As iniciais são carregadas e copiadas, nunca reconstruídas implicitamente.
Código, parâmetros, pesos, entradas, iniciais e plano ficam congelados e têm hash.
O piloto usa Python 3.11.9 e PYTHONHASHSEED=0, e exclui o conjunto de teste.
[Comandos](../tuning/irace/README.md).

## 10. Contagem para rastreabilidade

| Classe | Quantidade |
|---|---:|
| Sintonizados pelo irace | **10** |
| Fixos e ativos | 10 |
| Derivados do cronograma | 2 |
| Orçamento | 3 |
| Inertes ou sem sobreposição na configuração vigente | 26 |
| **Total em `PARAMETROS_ALNS`** | **51** |
| Só na assinatura, invisíveis ao `config.py` | 2 |

**Dos 51 parâmetros do dicionário, 26 não têm efeito como valores fixos de busca
no protocolo vigente** (inclui features desligadas, diagnósticos e None para
estimar a escala de ruído). A classificação refere-se aos valores da configuração,
não à afirmação de que todos esses nomes seriam incapazes de alterar outro método.
