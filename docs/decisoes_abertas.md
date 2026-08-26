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
> por uma decisão já tomada não volta a ser usado por outra. A numeração vigente foi de D1
> a D8, todas fechadas em 25 e 26 de agosto de 2026; a próxima decisão registrada aqui será
> **D9**.

---

## Decisões em aberto

**Nenhuma no momento** (verificado em 2026-08-26).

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

Atualizada em 2026-08-26. Os itens estão em `PENDENCIAS.md`; aqui fica só a ordem e a
dependência entre eles.

**Bloco 1: destravar (máquina do usuário, Windows).**

1. `python -m timetable.cli --alns-variante nenhum --seed 42` — segundos. Fecha a coluna
   `t(s)` da tabela do artigo, hoje com tempos medidos em VM Linux sob uma declaração de
   ambiente Windows. Os tempos ficam em `outputs/logs/runs/<instancia>.json`, chave
   `tempos_s`.
2. Commits separados: (a) correção do `runner.py` mais o bloco `"alns"` no `summary`;
   (b) mudanças do irace (espaço de busca, wrappers, treino e teste, documentação);
   (c) atualização do artigo.
3. `bash tuning/irace/bin/run_irace.sh alns_proposto --check` — valida o cenário pelo lado
   do R, único trecho do encanamento ainda não exercitado.
4. Teste de ponta a ponta de `run_instance` na suíte.

**Bloco 2: preparar a evidência.**

5. Harness de análise de sensibilidade sobre o `alns_search` de produção.
6. Triagem: 60 s, 3 sementes, só nas 2 instâncias de treino (168 rodadas, 0,7 h de parede).
   Cortar operador sem contribuição, com evidência registrada.

**Bloco 3: campanha.**

7. Piloto curto do irace, para conferir o encanamento com R:
   `run_irace.sh alns_proposto 30 4`.
8. Campanha: 60 s por avaliação, `maxExperiments = 3600`, `parallel = 4`, cerca de 15 h de
   parede.
9. `aplicar_config.py` → `config/experimento_tuned_alns_proposto.toml`.

**Bloco 4: resultado.**

10. Validação de transferência: `default` × `sintonizado` a 20 min, 10 sementes, nas 2
    instâncias de teste (40 rodadas, 3,3 h de parede), Wilcoxon pareado sobre as sementes.
11. Análise de sensibilidade definitiva sobre a configuração sintonizada: 5 min, 5 sementes,
    4 instâncias (560 rodadas, 11,7 h de parede).
12. Tabela final por instância (média, desvio, melhor, pior, gap). Teste agregado declarado
    como trabalho futuro.
