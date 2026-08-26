# Pendências do projeto — Problema de Tabela-Horário

> Lista **única e rastreável** do que ainda **não** foi feito, no desenvolvimento do
> algoritmo (ALNS + seleção reativa de operadores) e na dissertação.
>
> **Este arquivo contém apenas trabalho em aberto.** Item concluído sai daqui; o registro
> histórico, com o porquê de cada decisão, fica no `CHANGELOG.md`, que é o arquivo de
> memória do projeto. Decisões ainda não tomadas ficam em
> [`decisoes_abertas.md`](decisoes_abertas.md).
>
> **Prioridade:** `[ALTA]` `[MÉDIA]` `[BAIXA]`. **Origem** = de onde o item veio, para
> rastreabilidade.

## 0. Escopo da versão-base (contexto, não é pendência)

Fixado para evitar que as pendências abaixo sejam lidas fora de contexto:

- **Método único:** a versão-base roda **só** com `SELECAO_OPERADOR = "selecao_reativa"`.
  `roleta_pesos` e `uniforme` permanecem no código, mas **não são executados nem
  sintonizados**.
- **irace:** campanha de um único modo; `selecao_operador` está fora do espaço de busca.
- **Espaço de busca:** **13 parâmetros**. As features que a versão-base declara desligadas
  não são grau de liberdade do tuning: limite de destruição decrescente e penalidade
  adaptativa são fixados em 0 pelo `target-runner`.
- **Orçamento:** contado em **tempo**. Tuning a 60 s por avaliação, `maxExperiments = 3600`.
  Avaliação final a até 20 min por rodada. Iterações registradas como grandeza observada.
- **Instâncias:** o experimento roda sobre **4 instâncias reais**, duas de treino
  (`ALG_20232`, `VIX_20232`, ambas 2023/2) e duas de teste (`ALG_20241`, `VIX_20241`,
  2024/1). A separação é **temporal**. A `toy_UFES` não conta: serve só ao smoke test.
  Fora do experimento: **`CC_20262`** (sem salas nem laboratórios informados; 0 de 76
  aulas alocadas) e **`ALG_20261`** (inviável; 1e12 em 3 sementes de 20 min).

## 1. Avaliação experimental

- [ ] **[BLOQUEANTE] Instalar o R e o pacote irace na máquina do experimento.**
  Verificado em 2026-08-26: `R --version` e `Rscript` **não existem** no PATH do Windows.
  O irace **é** um pacote R; sem ele não há campanha de sintonia, e toda a infraestrutura
  em `tuning/irace/` (montada desde 12/08) permanece inexecutável do lado do R. O
  `smoke_test.py` valida o encanamento Python e passa, o que mascarou a ausência.

      # 1. instalar o R para Windows (CRAN) e reabrir o terminal
      # 2. instalar o pacote:
      Rscript -e "install.packages('irace', repos='https://cloud.r-project.org')"
      # 3. validar o cenário:
      irace --scenario tuning/irace/scenarios/alns_proposto/scenario.txt `
            --target-runner tuning/irace/target-runner.bat --check

  Se o executável `irace` não entrar no PATH (comum no Windows, ele fica em
  `<lib>/irace/bin/`), a via alternativa é
  `Rscript -e "library(irace); irace_cmdline('...')"`.
  Alternativa a avaliar, se instalar o R na máquina não for viável: rodar a campanha em
  ambiente Linux, assumindo a troca de ambiente e declarando-a.
  *Origem: sessão de 2026-08-26.*
- [ ] **[ALTA] Rodar a triagem de sensibilidade e decidir os cortes.** O harness já existe
  (`scripts/sensibilidade_operadores.py`, criado em 26/08 e validado em smoke test). Falta
  executar e ler o resultado:

      python scripts/sensibilidade_operadores.py --modo triagem --processos 4

  60 s por rodada, 3 sementes, **só as 2 instâncias de treino**: 168 rodadas, 2,8 h de CPU,
  cerca de 0,7 h de parede em 4 processos. Sai um `resumo.csv` ordenado por contribuição,
  com delta pareado por operador. Critério de corte a aplicar: delta médio próximo de zero
  **e** número baixo de pares em que a remoção piorou.

  Depois disso: (a) campanha do irace sobre o portfólio enxuto; (b) medição definitiva com
  `--modo definitiva` sobre a configuração sintonizada (300 s, 5 sementes, as 4 instâncias:
  560 rodadas, 46,7 h de CPU, 11,7 h de parede), que é a que vai para a dissertação e
  responde PP1.

  **A triagem usa só o treino** porque ela *altera o algoritmo*: decidir a remoção olhando
  o desempenho no teste faria o conjunto de teste influenciar o desenho do método, a mesma
  contaminação que a regra "instâncias do tuning não entram na avaliação final" evita.

  Nota: o conjunto de operadores **não** faz parte do `parameters.txt`, então cortar
  operador não reduz os 13 parâmetros nem o `maxExperiments`; o ganho é o portfólio menos
  diluído para a seleção reativa.
  *Origem: sessão de 2026-08-25, decisão D8.*
- [ ] **[ALTA] Validar a transferência da configuração sintonizada.** O tuning roda a 60 s
  por avaliação e a avaliação final a 20 min. Ao fim da campanha, comparar `default` ×
  `sintonizado` **a 20 min**, 10 sementes, por Wilcoxon pareado, nas 2 instâncias de teste
  (40 rodadas, 13,3 h de CPU, 3,3 h de parede em 4 processos). Se o sintonizado não vencer,
  o resultado é reportável: significa que os parâmetros ótimos dependem do orçamento.
  *Origem: sessão de 2026-08-26, decisão D1.*
- [ ] **[MÉDIA] Teste de significância agregado no conjunto de teste — ADIADO.** A tabela
  final reporta **por instância** (média, desvio, melhor, pior, gap sobre as sementes). O
  teste agregado entre instâncias entra quando o conjunto de teste crescer, o que depende
  da regeneração da `CC_20262` e da verificação da `ALG_20261`. Declarar como trabalho
  futuro no texto. Não afeta o `testType = "friedman"` do racing, que opera sobre os 12
  pares (instância, semente) do treino.
  *Origem: sessão de 2026-08-26, decisão D7.*
- [ ] **[MÉDIA] Declarar a limitação do treino no texto.** 2 instâncias reais repetidas 6
  vezes medem robustez a **semente**, não generalização entre **instâncias**. Declarar
  junto com o que compensa: a separação treino/teste é temporal. Não afirmar generalização
  entre instâncias arbitrárias.
  *Origem: sessão de 2026-08-26, decisão D5.*
- [ ] **[MÉDIA] Levar à coordenação as três perguntas sobre a `ALG_20261`:** o noturno tem
  mesmo 2 horários por dia (três currículos saturam 100% do turno)? `REDESCOMP` tem mesmo
  40 alunos, ou caberia em `lab2` (30)? As aulas fixas de `PROG1MAT` em (2,4) e (4,4) são
  imutáveis? Sem isso a instância não volta ao experimento.
  *Origem: sessão de 2026-08-26, decisão D6.*
- [ ] **[MÉDIA] `CC_20262`: obter as salas e laboratórios com a coordenação.** As seções
  `SALAS:` e `LABS:` contêm apenas comentários `PENDENTE UFES`. Enquanto isso, a instância
  fica fora do experimento. Ver `CC_20262_pendencias_ufes.md`.
  *Origem: 2026-08-13.*
- [ ] ⏸️ **[ADIADO — 2026-08-13] Comparar os 3 modos de seleção de operadores**
  (`roleta_pesos` × `uniforme` × `selecao_reativa`) sob mesmo orçamento e mesmas sementes,
  com testes estatísticos e `uniforme` como baseline. **Fora do escopo atual**: protocolo,
  justificativa e passos de reativação preservados em
  [`comparacao_modos_selecao.md`](comparacao_modos_selecao.md).
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 2).*
- [ ] **[BAIXA] Sincronizar `tuning/irace/PARAMETROS_IRACE.xlsx`** com os 13 parâmetros; a
  planilha ainda descreve o espaço anterior.
  *Origem: sessão de 2026-08-25.*

## 2. Redação e consistência com os pseudocódigos

- [ ] **[ALTA] Separar os dois esquemas de adaptação na redação**, sem misturar
  terminologia: (a) FO média por operador, com $P_i = (1/M_i)^{\delta} / \sum_j$, estilo
  GRASP reativo, pseudocódigo A1 — **é o que está em uso**; (b) recompensa $\sigma$
  ($\sigma_1$/$\sigma_2$/$\sigma_3$) com pesos por média móvel exponencial $\rho$, estilo
  Ropke e Pisinger, laço principal do A2 — presente no código, **não usado** na versão-base.
  São mecanismos distintos no sinal (média da FO × evento discreto), na memória (zera a cada
  segmento × memória indefinida) e no viés.
  *Origem: divergencias, Ponto 3.*
- [ ] **[MÉDIA] Alinhar o pseudocódigo A2** (`Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex`),
  que ainda descreve o esquema de pesos de Ropke e Pisinger no laço principal, enquanto o A1
  e o `pseudocodigo_selecao_reativa.tex` descrevem a seleção reativa. É a divergência mais
  visível entre texto e código hoje.
  *Origem: resto aberto do item de nomenclatura resolvido em 2026-08-12.*
- [ ] **[MÉDIA] Corrigir a contagem de reparos em `docs/CONTINUACAO_PROJETO.md`.** O
  documento diz "13 reparos (9 genéricos + 4 soft-específicos)" em três pontos. O
  `REPAIR_OPERATOR_STATES` em `timetable/solver/alns.py` tem **11** (7 genéricos + 4),
  porque o commit `c3aa67a` removeu as variantes `2stage_mean`. O `README.md` e o
  `roteiro_dissertacao.md` já dizem 11.
  *Origem: sessão de 2026-08-25.*
- [ ] **[BAIXA] Conferir o nome da variável do conjunto de operadores candidatos** na classe
  da seleção reativa (ex.: `operadores` / `operadores_candidatos`, alinhado a $\mathcal{O}$),
  sem reaproveitar o nome usado para as aulas removidas.
  *Origem: divergencias, Ponto 9.*

## 3. Melhorias no algoritmo

- [ ] **[MÉDIA] Tornar `percentual_elite` reativo** no construtivo `fo_elite` (hoje é valor
  fixo), aplicando a mesma lógica reativa da seleção de operadores.
  **Ressalva registrada:** o mecanismo reativo precisa de média sobre várias construções, e
  o construtivo roda uma vez por instância. Só faz sentido dentro de um multi-start, que
  muda o construtivo, quando a contribuição declarada da dissertação está no ALNS.
  Candidato natural a trabalho futuro, não a escopo atual.
  *Origem: selecao_reativa_operadores.md (Próximos passos, item 1).*
- [ ] **[BAIXA] Reparos soft-específicos restantes:** `estabilidade_horario_repair` e
  `estabilidade_sala_repair`.
  **Ressalva registrada:** são as softs de menor peso (na linha `PESOS:` da `ALG_20232` os
  dois menores valem 5, contra 50, 100 e 1000 dos demais) e a estabilidade de sala já é
  parcialmente coberta pelo estágio 2 dos reparos `2stage`. Decidir **depois** da análise de
  sensibilidade: adicionar o 12º e o 13º reparo antes de saber se os 11 atuais se pagam é
  aumentar o portfólio com operadores de peso baixo.
  *Origem: CONTINUACAO §5 item 1.*

## 4. Higiene e versionamento

- [ ] **[BAIXA] Decidir o destino dos artefatos versionados em `outputs/`.** O `git status`
  mostra `outputs/analises/*.csv` e `outputs/config_snapshot_ultimo.json` como modificados,
  ou seja, estão no índice apesar de o `.gitignore` tentar excluir `outputs/`. Decidir se
  entram nos commits (e viram ruído a cada rodada) ou se saem do índice com
  `git rm --cached`.
  *Origem: sessão de 2026-08-26.*
