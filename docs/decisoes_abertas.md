# Decisões abertas

> **Este arquivo contém apenas decisões que ainda não foram tomadas.** Decisão tomada sai
> daqui e vira uma entrada no `CHANGELOG.md`, que é o registro histórico do projeto, com o
> porquê de cada escolha. O trabalho que a decisão gera vai para
> [`PENDENCIAS.md`](PENDENCIAS.md).
>
> Cada item traz as opções, a recomendação e a origem de cada número (arquivo, linha ou
> comando). Nenhum número aqui é estimado sem marcação explícita.
>
> Os identificadores (D1, D2, ...) são **estáveis e não reaproveitados**: um número usado
> por uma decisão já tomada não volta a ser usado por outra. D1 a D8 foram fechadas em 25 e
> 26 de agosto de 2026 e D9 em 2 de setembro de 2026, todas registradas no `CHANGELOG.md`;
> a próxima decisão registrada aqui será **D10**.

---

## Decisões em aberto

**Nenhuma no momento** (verificado em 2026-09-02).

**D9 foi aberta e fechada em 2026-09-02**, no mesmo dia: cronograma de resfriamento do SA
parametrizado pela **razão de declínio** $\rho = T_{final}/T_0$, da qual `taxa_resfriamento`
e `temperatura_minima` passam a ser derivados pelo orçamento em iterações
($T_{min} = \rho T_0$, $\beta = \rho^{1/I}$). As duas alternativas descartadas (reduzir os
domínios; ligar o resfriamento adaptativo de Kiefer) e os números que sustentam a escolha
estão na entrada do `CHANGELOG.md` de 2026-09-02. Implementação concluída; o que resta é
execução e está em [`PENDENCIAS.md`](PENDENCIAS.md).

---

## Decisões fechadas anteriormente

As oito decisões abertas quando este arquivo foi criado, em 25/08, foram todas fechadas:
orçamento e sua unidade, formulação de janelas no artigo, onde executar as rodadas, origem
das instâncias de treino, destino da `ALG_20261`, forma de reportar o confronto final e
ordem entre análise de sensibilidade e sintonia. O registro completo de cada uma, com o
motivo e as alternativas descartadas, está no `CHANGELOG.md`, nas entradas de 2026-08-25 e
2026-08-26.

O que resta é **execução**, não escolha: a lista está em [`PENDENCIAS.md`](PENDENCIAS.md) e
a ordem sugerida na próxima seção.

---

## Ordem de execução sugerida

Atualizada em 2026-08-26, depois de fechar o Bloco 1. Os itens estão em
`PENDENCIAS.md`; aqui fica só a ordem e a dependência entre eles.

**Bloco 1: destravar. CONCLUÍDO em 26/08.** Pipeline corrigido, tempos dos construtivos
medidos no Windows e levados ao artigo, teste de ponta a ponta na suíte, suíte verde,
R 4.6.1 e irace 4.4.3 instalados, cenário migrado para a série 4.x e `--check` passando.
Os commits ainda não foram feitos, ver Bloco 2 item 1.

**Bloco 2: fechar o encanamento.**

1. Commits separados: (a) launchers e cenário do irace migrados para a série 4.x, mais a
   resolução do `Rscript`; (b) harness de sensibilidade e teste de ponta a ponta;
   (c) artigo; (d) documentação (`CHANGELOG.md`, `PENDENCIAS.md`, este arquivo).
2. Piloto do irace: `run_irace.ps1 alns_proposto -Iters 10 -MaxExperiments 750`. O 750 é o **piso** que o irace exige com `mu = 20` e `firstTest = 10`, medido em 03/09; abaixo disso ele recusa com "Insufficient budget".
   Único trecho nunca exercitado de ponta a ponta é R → wrapper → Python → JSON.

**Bloco 3: preparar a evidência.**

3. Triagem de sensibilidade: 60 s, 3 sementes, só nas 2 instâncias de treino (168 rodadas,
   0,7 h de parede em 4 processos). Cortar operador sem contribuição, com evidência
   registrada. Só no treino, porque a triagem altera o algoritmo.

**Bloco 4: campanha.**

4. Campanha: 60 s por avaliação, `maxExperiments = 3600`, `parallel = 4`. Custo medido de
   65 s por avaliação, logo cerca de **16,3 h de parede**, não as 15 h antes estimadas.
5. `aplicar_config.py` → `config/experimento_tuned_alns_proposto.toml`.

**Bloco 5: resultado.**

6. Validação de transferência: `default` × `sintonizado` a 20 min, 10 sementes, nas 2
   instâncias de teste (40 rodadas, 3,3 h de parede), Wilcoxon pareado sobre as sementes.
7. Medição definitiva de sensibilidade sobre a configuração sintonizada: 5 min, 5 sementes,
   4 instâncias (560 rodadas, 11,7 h de parede).
8. Tabela final por instância (média, desvio, melhor, pior, gap). Teste agregado declarado
   como trabalho futuro.
