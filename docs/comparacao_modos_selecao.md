# Comparação dos modos de seleção de operadores: **experimento ADIADO**

> **Status: ADIADO em 2026-08-13.** Não faz parte da versão-base da dissertação
> nem da campanha de sintonia atual. Este documento preserva o **protocolo** e a
> **justificativa** para que o experimento possa ser retomado sem redesenho.
>
> **Decisão que o adiou:** a **seleção reativa de operadores** é o método
> defendido na dissertação (`SELECAO_OPERADOR = "selecao_reativa"`, padrão desde
> 2026-08-12). Os modos `roleta_pesos` e `uniforme` continuam implementados e
> testados, mas **não serão executados nem sintonizados por enquanto**.

## 1. O que o experimento compararia

Três mecanismos de escolha do par (destroy, repair) a cada iteração do ALNS
proposto, com o **mesmo** conjunto de 16 destrutivos + 11 reparos e a **mesma**
mecânica de destruição/reparo/aceitação:

| Modo | Mecanismo | Papel no experimento | Referência |
|---|---|---|---|
| `selecao_reativa` | `Pᵢ` recalculadas a cada `B` iterações a partir da FO média `Mᵢ` do operador no segmento: `qᵢ=(1/Mᵢ)^δ`, `Pᵢ=qᵢ/Σqⱼ` | **tratamento proposto** | Prais & Ribeiro (2000); Souza (2024) |
| `roleta_pesos` | roleta proporcional ao peso adaptativo (recompensa σ + média móvel exponencial `ρ`) | tratamento de referência da literatura | Ropke & Pisinger (2006) |
| `uniforme` | todos os operadores com a mesma probabilidade | **baseline**, isola o efeito de *haver* adaptação | - |

O contraste que importa: `uniforme` responde "adaptar ajuda?"; `roleta_pesos`
responde "a forma reativa de adaptar é melhor que a forma clássica?".

> **Atenção metodológica.** `selecao_reativa` e `roleta_pesos` são esquemas
> **genuinamente distintos**, não variações do mesmo: o primeiro usa a FO média
> por operador (`Mᵢ`, estilo GRASP reativo, Alg. A1); o segundo usa recompensa
> σ (`σ1`/`σ2`/`σ3`) com pesos por média móvel exponencial (Ropke/Kiefer, laço
> A2). Ao redigir, descrever os dois separadamente e não misturar a
> terminologia. Nos três modos os pesos continuam sendo atualizados no código;
> muda apenas o critério de **escolha**.

## 2. Protocolo

| Item | Definição |
|---|---|
| Fator | modo de seleção ∈ {`selecao_reativa`, `roleta_pesos`, `uniforme`} |
| Instâncias | as 5 do COMP-UFES: toy_UFES, ALG_20232, ALG_20241, VIX_20232, VIX_20241 (VIX_20262 fora, instância ainda em construção) |
| Sementes | ≥ 10 por (modo × instância), **as mesmas** nos três modos; registrar cada seed |
| Orçamento | **mesmo `tempo_max_s` para os três**, definido no valor oficial (ver §4), não comparar sob tempos diferentes |
| Demais parâmetros | idênticos entre os modos, salvo `selecao_reativa_b` / `selecao_reativa_delta`, que só existem no modo reativo |
| Métricas | FO best, FO média, desvio/IC 95 %, nº de não-alocadas, `hard_ok`, tempo até a melhor solução, iterações executadas |
| Testes | Friedman entre os 3 modos + pós-teste (Nemenyi ou Holm); Wilcoxon pareado para os confrontos par a par |
| Figuras | boxplot de FO por modo/instância; convergência média da FO por iteração; evolução das `Pᵢ` no modo reativo |
| Rastreabilidade | `config_snapshot` + hash da instância por execução |

## 3. Se for retomado com irace: o erro a evitar

**Não** colocar `selecao_operador` no espaço de busca de uma única campanha. O
irace minimiza custo **no treino**, sem orçamento igual por método, sem conjunto
de teste e sem teste de significância: usá-lo para *escolher* o mecanismo
responderia a pergunta errada e poderia devolver `roleta_pesos`, contradizendo o
método declarado no texto.

A forma correta é **uma campanha irace por modo**: mesmo orçamento, mesmas
instâncias de treino, e só então o confronto final no **conjunto de teste**, com
os testes estatísticos da §2. Cada modo entra na comparação com seus próprios
parâmetros sintonizados, o que é o confronto justo.

Consequência prática já aplicada: os 11 parâmetros dos pesos Ropke & Pisinger
(`reaction_factor`, `tamanho_segmento`, `peso_minimo`, `normalizar_pesos_por_tempo`,
`usar_scores_kiefer`, `sigma1..3`, `reward_*`) **saíram** do `parameters.txt` do
cenário `alns_proposto`, só rodam sob `roleta_pesos` e seriam ruído puro na
campanha atual. Retomar o comparativo exige recolocá-los no cenário do modo
`roleta_pesos`.

## 4. Dependências antes de retomar

1. **Orçamento de tempo oficial** ainda não definido. O `tempo_max_s` baixo em
   uso hoje é **provisório**, para validar o encanamento do irace: não serve
   para o experimento (na rodada completa, ALG_20232 bateu o teto de 1200 s e
   ALG_20241 usou 740 s; a 300 s as duas são cortadas antes de convergir).
2. **Correção de modelagem das instâncias VIX** (RFt2 sobre placeholders de
   departamento + Sala201 duplicada): enquanto não aplicada, VIX_20232 e
   VIX_20241 permanecem inviáveis por construção e os três modos empatam no piso.

## 5. Onde mexer para reativar

- `timetable/solver/config.py` → `SELECAO_OPERADOR` (constante) e a chave
  `selecao_operador` de `PARAMETROS_ALNS`.
- `config/experimento.toml` → tabela `[parametros.alns]`, override por execução.
- `timetable/solver/alns.py` → `alns_search(selecao_operador=...)`; modos não
  reativos passam por `_selecionar_operador`.
- `tuning/irace/target_runner.py` → switch `--selecao-operador` (hoje fixa o
  modo, fora do espaço de busca).
- `tuning/irace/scenarios/` → um cenário por modo, se o comparativo for feito
  com parâmetros sintonizados.

## 6. Origem

Item `[ALTA]` de `docs/PENDENCIAS.md` §1 e da lista de próximos passos de
`docs/alns.md`; nasceu em `docs/guias/selecao_reativa_operadores.md`
("Próximos passos", item 2) e em `docs/historico/CONTINUACAO_PROJETO.md` §5 (arquivado em 09/09/2026).
Rebaixado a **adiado** por decisão de escopo em 2026-08-13.
