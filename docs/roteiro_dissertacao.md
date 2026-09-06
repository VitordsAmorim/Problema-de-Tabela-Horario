# Roteiro da dissertação: ALNS para o COMP-UFES

> Guia de execução (PPGI/UFES). Consolida os próximos passos para transformar o
> projeto num texto de mestrado defensável. Baseado em: artigo ERI-ES 2024
> (COMP-UFES, base do trabalho), Kiefer et al. (2017) (padrão metodológico do
> ALNS para CB-CTT), dissertação de F. G. A. de Souza (estrutura + GRASP com α
> reativo) e nos benchmarks do ITC (2007/2019).
>
> Escrito em ~jul/2026. Complementa `docs/CONTINUACAO_PROJETO.md` (estado do
> código) e `docs/alns.md` (mecânica do ALNS).
>
> **Este arquivo é narrativa, não backlog** (desde 2026-09-03). O checklist de fases que
> ficava na §3 foi aposentado: ele era o segundo de quatro backlogs paralelos do repositório e
> boa parte dele já estava feita ou vencida. Trabalho em aberto fica **só** em
> [`PENDENCIAS.md`](PENDENCIAS.md); decisões, abertas e fechadas, em
> [`decisoes.md`](decisoes.md). Aqui ficam a contribuição, as perguntas de pesquisa, o
> protocolo e a estrutura do texto.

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
- **Instâncias no padrão ITC:** 4 reais no experimento, `ALG_20232` e `VIX_20232` de
  2023/2 (treino) contra `ALG_20241` e `VIX_20241` de 2024/1 (teste), separação temporal;
  mais a `toy_UFES`, sintética, que serve só ao smoke test. Fora do experimento:
  `ALG_20261`, inviável, e `CC_20262`, sem salas nem laboratórios informados.
- **ALNS proposto** (`timetable/solver/alns.py`): 16 destruições + 11 reparos,
  aceitação SA com cronograma derivado da razão de declínio (decisão D9), seleção reativa de
  operadores, critério de parada híbrido. O esquema de pesos de Ropke e Pisinger segue no
  código, mas **não é o mecanismo da versão-base**.
- **Seleção de operadores** (`SELECAO_OPERADOR`): `selecao_reativa` é o **método
  da versão-base**; `roleta_pesos` e `uniforme` seguem implementados como
  tratamentos de comparação **adiados** (ver `comparacao_modos_selecao.md`).
- **Variante SBPO** (`alns_sbpo.py`) para comparação metodológica (hoje desligada).
- **Instrumentação:** CSV por destrutivo e por reparo
  (`outputs/analises/{destrutivos,reparos}/`).
- **Reprodutibilidade:** seeds, `config_snapshot`, hashes de instância.

Pendências de método, todas em [`PENDENCIAS.md`](PENDENCIAS.md): comparar os 3 modos de
seleção (adiado, protocolo preservado em `comparacao_modos_selecao.md`); GRASP-α no
construtivo; avaliar descontinuar `unassigned_focused_destroy`, que a triagem de
sensibilidade responde empiricamente.

---

## 3. Roteiro: estado das fases

O checklist que ficava aqui foi aposentado em 2026-09-03. O que sobrou dele em aberto está em
[`PENDENCIAS.md`](PENDENCIAS.md), com a ordem e as dependências na seção 0.1 daquele arquivo.
Abaixo fica só o estado de cada fase, para leitura do roteiro.

| Fase | Estado em 2026-09-03 |
|---|---|
| 0. Fechar o que está solto | **Concluída.** Renomeação para "proposto" feita, suíte de testes existe e está verde (31 passed, 1 xfailed), commits em dia (`cd430f0` a `a1a6f6d`). |
| 1. Análise de sensibilidade sobre o ALNS de produção | **Harness pronto** (`scripts/sensibilidade_operadores.py`), execução pendente. A triagem roda só no treino, porque altera o algoritmo (decisão D8). |
| 2. Campanha experimental | **Redesenhada.** O fator "3 modos de seleção" saiu: a versão-base roda só `selecao_reativa` (decisão de 2026-08-13). Sobra o fator dos reparos soft-específicos, e a campanha do irace é o evento principal. |
| 3. Análise estatística | **Definida:** Wilcoxon pareado para dois métodos; Friedman com pós-teste só se o comparativo entre os 3 modos for retomado. Teste agregado entre instâncias adiado (decisão D7). |
| 4. Calibração de parâmetros | **Em andamento.** irace 4.4.3 instalado, cenário validado, encanamento exercitado, orçamento e teste calibrados por piloto. Falta rodar as ~73 h da campanha, e antes dela a medição de SNR que valida o desenho. |
| 5. Benchmark ITC | **Decisão em aberto**, registrada como D10 em [`decisoes.md`](decisoes.md). |
| 6. Escrita | **Em andamento.** Artigo do SBPO 2026 em revisão; capítulos 2 e 4 da dissertação receberam as primeiras seções em 02/09. |

**Nota sobre a Fase 4 e o `parameters.txt`.** A lista de parâmetros que esta fase citava
(`taxa_resfriamento`, `selecao_reativa_b`, `selecao_reativa_delta`) está vencida:
`taxa_resfriamento` saiu na D9, substituído por `razao_declinio`; `selecao_reativa_b` saiu em
01/09 e segue fixado pelos wrappers; `selecao_reativa_delta` saiu em 01/09 e **voltou ao
espaço em 04/09**. O espaço vigente tem 9 parâmetros e a fonte de verdade é
`tuning/irace/scenarios/alns_proposto/parameters.txt`.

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

## 5. Decisões em aberto

Migradas em 2026-09-03 para [`decisoes.md`](decisoes.md), que é o registro único das decisões
do projeto, com as opções, os trade-offs e uma recomendação por item. São elas: **D10**
benchmark ITC-2007, **D11** escopo da contribuição (portfólio dirigido, seleção reativa ou
ambos), **D12** GRASP-α no construtivo, e **D13** número de sementes na campanha final.

A quinta pergunta que estava aqui, manter ou descontinuar o `unassigned_focused_destroy`, não
é decisão a tomar por argumento: a triagem de sensibilidade responde, e o item está em
[`PENDENCIAS.md`](PENDENCIAS.md).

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
4. **Método**: construtivo (MRV, menos timeslots primeiro); **ALNS proposto**:
   operadores de destruição (16) e reparo (**11**), operadores soft-específicos, critério
   de aceitação (SA com cronograma pela razão de declínio, D9) e a **seleção reativa** como
   mecanismo da versão-base, com os outros dois modos descritos e adiados.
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
