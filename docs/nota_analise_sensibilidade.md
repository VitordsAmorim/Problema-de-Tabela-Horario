# Nota — Análise de sensibilidade do ALNS (a fazer)

> Lembrete metodológico. A análise de sensibilidade foi **arquivada** em
> `legacy/analise_sensibilidade/` (ver o README de lá) porque rodava sobre uma
> implementação paralela do ALNS. Esta nota registra **por que** vale retomá-la
> e **como** fazê-lo corretamente sobre o ALNS de produção.

## Por que fazer (importância)

Em nível de mestrado, não basta ter um portfólio de operadores e um conjunto de
*features* no ALNS: é preciso **evidência** de que cada peça contribui. A análise
de sensibilidade (ablation study) fornece exatamente isso e sustenta decisões de
projeto na dissertação:

- **Justifica o portfólio de operadores.** Mostrar a deterioração da FO ao
  remover cada um dos **16 destrutivos** e **13 reparos** evidencia quais operadores
  realmente importam — e dá base empírica para *manter*, *aposentar* ou destacar
  operadores (ex.: os reparos soft-específicos novos; o `unassigned_focused_destroy`,
  candidato a descontinuação).
- **Justifica as *features*.** Quantificar o impacto de ruído nos reparos, redução
  progressiva do `destroy_limit`, *reheats* de temperatura, aceitação de inviáveis e
  do modo de seleção adaptativo vs. uniforme mostra que o método está bem calibrado
  e não carrega complexidade inútil.
- **Alinha com a literatura.** Replica as Tabelas 10 e 11 de Kiefer et al. (2017),
  facilitando comparação direta com o artigo base.
- **Antecede o *tuning*.** É o passo natural antes de calibração formal (irace /
  Optuna): primeiro entender o que importa, depois otimizar os parâmetros do que importa.

## Como fazer (corretamente)

Rodar a sensibilidade **sobre o ALNS de produção** (`timetable/solver/alns.py`,
`alns_search`, com `PARAMETROS_ALNS` de `config.py`) — e **não** sobre a
implementação arquivada. Caso contrário, mede-se um algoritmo diferente do que
gera os resultados principais (inconsistência metodológica).

Protocolo sugerido:

- **Baseline:** ALNS completo (16 destrutivos + 13 reparos, seleção `roleta_pesos`).
- **Ablation de operadores (Tabela 10):** para cada operador, rodar com a lista
  sem ele (`DESTROY_OPS_ATIVOS` para destrutivos; análogo para reparos) e medir a
  deterioração da FO média.
- **Ablation de features (Tabela 11):** desligar uma por vez — ruído
  (excluir reparos `*_noise`), `destroy_limit` decrescente, *reheats*, aceitar
  inviáveis, e `SELECAO_OPERADOR="uniforme"`.
- **Estatística:** múltiplas seeds por variante, mesmo orçamento de tempo; reportar
  FO média (± IC 95%) e `deterioration_pct` vs. baseline; idealmente testes
  não-paramétricos entre variantes.
- **Instâncias:** as 5 do projeto (toy_UFES, ALG_20232/20241, VIX_20232/20241).

O ponto de partida de código (a portar) está em
`legacy/analise_sensibilidade/sensibilidade_alns.py`; o README daquele diretório
detalha o mapa de tradução dos parâmetros/resultados do `alns_kiefer` para o
`alns_search` de produção.

## Referência

Kiefer, A., Hartl, R. F., & Schnell, A. (2017). *Adaptive large neighborhood
search for the curriculum-based course timetabling problem.* Annals of Operations
Research, 252(2), 255–282. (Tabelas 10 e 11.)
