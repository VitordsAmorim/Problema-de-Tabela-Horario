# Roteiro da dissertação — ALNS para o COMP-UFES

> Guia de execução (PPGI/UFES). Consolida os próximos passos para transformar o
> projeto num texto de mestrado defensável. Baseado em: artigo ERI-ES 2024
> (COMP-UFES, base do trabalho), Kiefer et al. (2017) (padrão metodológico do
> ALNS para CB-CTT), dissertação de F. G. A. de Souza (estrutura + GRASP com α
> reativo) e nos benchmarks do ITC (2007/2019).
>
> Escrito em ~jul/2026. Complementa `docs/CONTINUACAO_PROJETO.md` (estado do
> código) e `docs/alns.md` (mecânica do ALNS).

---

## 1. Contribuição central e perguntas de pesquisa

O artigo ERI-ES 2024 já publicou "**COMP-UFES** + ALNS básico (2 destruições + 2
reparos)". Portanto o *delta* da dissertação **não** é "aplicar ALNS ao PTHU da
UFES" — é o que foi acrescentado sobre aquela base. A contribuição candidata:

> Um **ALNS proposto** para o COMP-UFES com (i) um **portfólio ampliado de
> operadores dirigidos às restrições fracas específicas da UFES** (16 destruições
> + 11 reparos, incluindo reparos *soft-específicos* para janelas de professor,
> optativas no turno, sobrecarga e compactação de currículo) e (ii) a **comparação
> de três estratégias de seleção de operadores** — roleta adaptativa por pesos
> (Ropke & Pisinger, 2006), seleção uniforme (baseline) e **GRASP com α reativo**
> (adaptação de Souza) — avaliadas em instâncias reais de três campi.

**Perguntas de pesquisa (sugestão).** Toda a parte experimental existe para
respondê-las com evidência:

- **PP1.** Operadores dirigidos a uma restrição fraca (soft-específicos) melhoram
  a FO frente aos operadores genéricos (por-FO)?
- **PP2.** A seleção de operadores por GRASP-α-reativo supera a roleta adaptativa
  e a seleção uniforme, sob o mesmo orçamento?
- **PP3.** O método é robusto entre campi e semestres (Alegre × Vitória; 2023/2 ×
  2024/1)?
- **PP4 (opcional, validade externa).** O ALNS proposto é competitivo nas
  instâncias-padrão do ITC-2007 (CB-CTT)?

**Ação:** escrever essas perguntas na Introdução e amarrar cada experimento a uma
delas. Este é o passo que dá unidade à dissertação.

---

## 2. Estado atual (o que já está pronto)

Boa parte da infraestrutura já existe (não precisa reconstruir):

- Formulação **COMP-UFES**: 8 restrições fortes (RFt1–8) e 6 fracas (RFc1–6), com
  pesos ajustáveis por campus (ERI-ES 2024).
- **5 instâncias** reais no padrão ITC: toy_UFES, ALG_20232, ALG_20241, VIX_20232,
  VIX_20241.
- **ALNS proposto** (`timetable/solver/alns.py`): 16 destruições + 11 reparos,
  aceitação SA, pesos adaptativos (R&P 2006), critério de parada híbrido.
- **Seleção de operadores** (`SELECAO_OPERADOR`): `selecao_reativa` é o **método
  da versão-base**; `roleta_pesos` e `uniforme` seguem implementados como
  tratamentos de comparação **adiados** (ver `comparacao_modos_selecao.md`).
- **Variante SBPO** (`alns_sbpo.py`) para comparação metodológica (hoje desligada).
- **Instrumentação:** CSV por destrutivo e por reparo
  (`outputs/analises/{destrutivos,reparos}/`).
- **Reprodutibilidade:** seeds, `config_snapshot`, hashes de instância.

Pendências de método já mapeadas em `docs/CONTINUACAO_PROJETO.md` §5: comparar os
3 modos de seleção; GRASP-α no construtivo; avaliar descontinuar
`unassigned_focused_destroy`.

---

## 3. Roteiro priorizado (checklist)

### Fase 0 — Fechar o que está solto (curto)

- [ ] Rodar `toy_UFES` ponta a ponta após a renomeação `"proposto"` e confirmar CSVs.
- [ ] Commitar o trabalho pendente (reparos, instrumentação, avaliação, renomeação).
- [ ] Semear um `tests/` mínimo (smoke test do `alns_search`; unit dos reparos).

### Fase 1 — Análise de sensibilidade sobre o ALNS de produção

- [ ] Portar/refazer a análise de sensibilidade (arquivada em `legacy/analise_sensibilidade/`) para
      rodar sobre `alns_search` (ver `docs/analises.md (seção análise de sensibilidade)`).
- [ ] **Tabela de operadores** (estilo Kiefer, Tabela 10): remover 1 operador por vez
      (cada um dos 16 destrutivos e 11 reparos) e medir a deterioração da FO média.
- [ ] **Tabela de features** (estilo Kiefer, Tabela 11): desligar 1 feature por vez
      (ruído, `destroy_limit` decrescente, reheats, aceitar inviáveis, seleção uniforme).
- [ ] Isso responde **PP1** e justifica manter/aposentar operadores (parcimônia).

### Fase 2 — Campanha experimental (coração da dissertação)

- [ ] Definir os **fatores**: {3 modos de seleção} × {com/sem reparos soft-específicos}.
- [ ] **Orçamento fixo** e idêntico entre configs (mesmo tempo *e* — se possível — mesmas
      iterações; reportar os dois).
- [ ] **Múltiplas sementes** por config/instância (mín. 10; ideal 30). Guardar todas.
- [ ] Coletar **best, média e desvio/IC 95%** da FO; tempo; iterações; nº de não-alocadas.
- [ ] **Baselines internos:** solução manual dos coordenadores, construtivo, e o ALNS
      2+2 do ERI-ES (mostra a evolução do método).

### Fase 3 — Análise estatística

- [ ] **Wilcoxon pareado** (dois métodos, por instância).
- [ ] **Friedman + pós-teste (Nemenyi ou Holm)** para os 3 modos simultaneamente
      (como Kiefer §4.5). Responde **PP2**.
- [ ] Robustez entre campi/semestres: comparar distribuições por instância. Responde **PP3**.
- [ ] Opcional: gráficos **Time-to-Target (TTT)** (como Souza) por instância representativa.

### Fase 4 — Calibração de parâmetros (tuning)

- [ ] Calibrar formalmente (**irace** ou **Optuna/TPE**) os principais parâmetros
      (`fracao_destroy`, `taxa_resfriamento`, `reaction_factor`, `tamanho_segmento`,
      `selecao_reativa_b/δ`).
- [ ] Reportar o **protocolo** de tuning e o *budget*; usar instâncias de treino ≠ teste.
- [ ] Refazer a campanha final (Fase 2/3) com a configuração calibrada.

### Fase 5 — Benchmark ITC (decisão de posicionamento) — ver §5

- [ ] Decidir: rodar (ou não) os operadores genéricos nas 21 instâncias `comp` do
      ITC-2007 para comparar com o estado da arte. Responde **PP4**.

### Fase 6 — Escrita

- [ ] Redigir seguindo a estrutura de capítulos (§6), amarrando cada resultado a uma PP.
- [ ] Capítulo/apêndice de reprodutibilidade (seeds, snapshots, hashes, ambiente).

---

## 4. Protocolo experimental (detalhado)

Referência de rigor: Kiefer et al. (2017) usam 21 instâncias, **10 execuções**,
reportam best+média, e comparam com o estado da arte por **Friedman + Holm/Hochberg**.

| Item | Definição sugerida |
|---|---|
| Instâncias | 5 do COMP-UFES (toy + 4 reais); + 21 `comp` do ITC-2007 se Fase 5 |
| Fatores | seleção **fixa em `selecao_reativa`** (decisão de 2026-08-13; o fator {roleta_pesos, uniforme, selecao_reativa} está adiado — ver `comparacao_modos_selecao.md`) × reparos {com, sem soft-específicos} |
| Sementes | ≥ 10 por (config × instância); registrar cada seed |
| Orçamento | mesmo `tempo_max_s` para todos; opcional espelhar por iterações |
| Métricas | FO best, FO média, desvio/IC 95%, tempo, iterações, nº não-alocadas, hard_ok |
| Repetibilidade | `config_snapshot` + hash da instância por execução |
| Testes | Wilcoxon (par a par) — Friedman + Nemenyi/Holm só se o comparativo entre os 3 modos for retomado |
| Figuras | convergência da FO por iteração; boxplots de FO por config; TTT (opcional) |
| Tabelas | resultados por instância; ranking de operadores (sensibilidade); *gaps* vs. baselines |

**Métricas de *gap* (como no ERI-ES):**
`gapC = |f_ALNS − f_construtivo| / f_construtivo` e
`gapM = |f_ALNS − f_manual| / f_manual`.

---

## 5. Decisões em aberto (alinhar com a orientação)

1. **Benchmark ITC-2007: sim ou não?**
   - *Prós de sim:* validade externa; comparação direta com Kiefer e o estado da
     arte; usa um benchmark público consolidado (instâncias `comp01–21`, Udine).
   - *Contras:* COMP-UFES difere do CB-CTT (turnos, aulas-fixas, laboratórios,
     obrigatórias/optativas, pesos ajustáveis, RFt5–8 próprias); rodar exigiria usar
     só os operadores genéricos e mapear a formulação.
   - *Recomendação:* se houver tempo, rodar ao menos os operadores genéricos nas
     `comp` como **validação externa**; senão, **justificar explicitamente** a opção
     por instâncias reais e sustentar com baselines internos fortes.
2. **Escopo da contribuição:** a novidade central é o *portfólio de operadores
   dirigidos* (PP1), a *seleção reativa* (PP2), ou ambos com peso igual? Isso define
   ênfase do texto e dos experimentos.
3. **GRASP-α no construtivo:** entra na dissertação (item pendente #5 do handoff) ou
   fica como trabalho futuro? Impacta o escopo da Fase 2.
4. **Nº de sementes** (10 vs. 30) — trade-off tempo × robustez estatística.
5. **`unassigned_focused_destroy`:** manter ou descontinuar? A Fase 1 dá a resposta empírica.

---

## 6. Estrutura sugerida da dissertação

Segue o padrão de trabalhos do PPGI (e a organização da dissertação de Souza):

1. **Introdução** — problema (PTHU/CB-CTT), motivação (realidade UFES), objetivos
   geral e específicos, **contribuições**, organização.
2. **Referencial teórico e revisão** — CB-CTT e o ITC (2007/2019); metaheurísticas;
   **ALNS** (Ropke & Pisinger 2006; Kiefer et al. 2017); GRASP e α reativo; trabalhos
   de PTHU em universidades brasileiras.
3. **Formulação COMP-UFES** — restrições fortes (RFt1–8) e fracas (RFc1–6), função
   objetivo, pesos por campus; **o que herda do CB-CTT e o que muda** (turnos, aulas-
   fixas, laboratórios, obrigatórias/optativas).
4. **Método** — construtivo (MRV: menos timeslots primeiro); **ALNS proposto**:
   operadores de destruição (16) e reparo (13), operadores soft-específicos, critério
   de aceitação (SA), esquema adaptativo de pesos e os **3 modos de seleção**.
5. **Experimentos e resultados** — instâncias; protocolo (§4); calibração; resultados
   por instância; **análise de sensibilidade** (remoção um-a-um); **testes estatísticos**;
   discussão por pergunta de pesquisa; (se Fase 5) resultados no ITC-2007.
6. **Conclusão e trabalhos futuros** — respostas às PPs; limitações; extensões
   (GRASP-α no construtivo, ITC-2019, reparos de peso 5, novas instâncias).
7. **Apêndices** — formato das instâncias; reprodutibilidade (seeds, snapshots, hashes);
   tabelas completas.

---

## 7. Referências-chave

- Di Gaspero, McCollum, Schaerf (2007). *The Second International Timetabling
  Competition (ITC-2007): Curriculum-based Course Timetabling (Track 3).*
- Kiefer, Hartl, Schnell (2017). *Adaptive large neighborhood search for the
  curriculum-based course timetabling problem.* Annals of OR 252(2):255–282.
- Ropke, Pisinger (2006). *An adaptive large neighborhood search heuristic for the
  pickup and delivery problem with time windows.* Transportation Science 40(4).
- Müller (2009). *ITC-2007 solver description: a hybrid approach.* Annals of OR 172(1).
- Lima, Maciel, Boeres, Kampke (2024). *Algoritmo ALNS aplicado ao Problema de
  Tabela-Horário para Cursos de Computação da UFES* (ERI-ES). — base COMP-UFES.
- Souza, F. G. A. de. *Algoritmos para o Problema da Árvore Geradora com Quantidade
  Mínima de Vértices Branch.* — estrutura de texto e GRASP com α reativo.
- Müller, Rudová et al. (2023). *Real-world university course timetabling at the
  International Timetabling Competition 2019.* Journal of Scheduling.
- Benchmark CB-CTT (Udine): http://satt.diegm.uniud.it/ctt/ · ITC-2019: https://www.itc2019.org/

---

## 8. Resumo de uma linha

Comparar execuções e fazer testes **é o núcleo**, mas não basta: a dissertação se
sustenta em **contribuição/perguntas bem definidas → campanha com múltiplas sementes
e orçamento fixo → testes estatísticos não-paramétricos → análise de sensibilidade →
calibração → (decisão) benchmark ITC → escrita** amarrando tudo às perguntas.
