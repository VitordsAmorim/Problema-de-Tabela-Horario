# Continuação do projeto — estado atual e próximos passos

> Documento de *handoff* para retomar o trabalho numa nova conversa (inclusive em
> outra conta). Escrito em ~jul/2026. Leia também [`docs/alns.md`](alns.md)
> (documento consolidado do ALNS) e o `CHANGELOG.md` da raiz.

## 0. O que dizer na nova conversa (cole isto)

> "Projeto de mestrado (PPGI/UFES): timetabling CB-CTT resolvido com ALNS
> (variante 'proposto' — ALNS do projeto, base Kiefer et al. 2017, estendido).
> Já revisamos os operadores de
> destruição/reparo, os modos de seleção e a documentação. Leia
> `docs/CONTINUACAO_PROJETO.md` (em especial a seção **0.1**) e `docs/alns.md`
> para o estado atual e os próximos passos, e vamos continuar de onde paramos:
> [DIGA AQUI O QUE QUER — ex.: 'avaliar o projeto inteiro (estrutura de código,
> organização de pastas, métricas, melhorias)', ou 'tratar a inviabilidade das
> instâncias VIX (ver docs/analises/conflito_vix.md)', ou 'comparar os 3 modos de
> seleção com testes estatísticos', ou 'seguir o docs/roteiro_dissertacao.md']."

Aviso de ambiente (importante p/ qualquer assistente): são **dois ambientes
distintos**. (1) O **usuário roda em Windows nativo** — venv em `.venv\Scripts`,
Python 3.11.9 da Microsoft Store, PowerShell (NÃO é WSL). (2) O **assistente
(shell/bash) roda num sandbox Ubuntu remoto** com a pasta do projeto apenas
*montada*. Essa montagem **trunca arquivos .py grandes** (`alns.py`,
`alns_destroy_ops.py`, `config.py`, `runner.py`) na leitura via shell e **atrasa
a sincronização de escritas recentes** — por isso `ast.parse`/`import` no sandbox
podem dar falso-negativo logo após uma edição. Editar via ferramentas de arquivo
(host) funciona e é confiável; para conferir sintaxe use
`tr -d '\000' < arquivo.py > /tmp/x.py` e `python -c "import ast; ast.parse(open('/tmp/x.py').read())"`,
mas **valide relendo o host**. Módulos pequenos (parsing, domínio) importam bem no
sandbox; os grandes, não. **Rodar de verdade só na máquina do usuário (Windows).**

## 0.1 Briefing da sessão ~01–02/jul (para o modelo avaliador)

> Contexto para quem vai **avaliar o projeto inteiro** (melhorias, correções,
> organização de pastas/arquivos, métricas, estrutura do código). Documentos de
> apoio: [`docs/roteiro_dissertacao.md`](roteiro_dissertacao.md) (próximos passos
> da dissertação), [`docs/analises/conflito_vix.md`](analises/conflito_vix.md)
> (inconsistência dos dados VIX), [`docs/analises/nota_sensibilidade.md`](analises/nota_sensibilidade.md),
> [`docs/alns.md`](alns.md) e `CHANGELOG.md`.

**(a) O que mudou nesta sessão.**
- +2 reparos soft-específicos: `janelas_professor_repair` e `optativas_turno_repair`
  → **13 reparos** ativos. CSV por reparo (`experiments/reparos_stats.py`) espelhando
  o de destrutivos. Planilha de ranking de operadores
  (`experiments/avaliacao_operadores_xlsx.py` → `outputs/analises/avaliacao_operadores.xlsx`).
- Contagens corrigidas (16 destrutivos / 13 reparos) em código e docs;
  `CATALOGO_REPAIR` completado.
- Variante `"atual"` **renomeada para `"proposto"`** (com alias de compatibilidade).
- Coluna da soft `sobrecarga_professor` adicionada ao comparativo
  (`utils/comparativo_exporter.py`) — antes a FO de Alegre parecia inconsistente
  porque essa 6ª soft (que domina Alegre) não tinha coluna. **Só aparece numa nova rodada.**
- Análise de sensibilidade + subpacote `alns_kiefer` **arquivados** em
  `legacy/analise_sensibilidade/` (eram uma implementação paralela, distinta da de
  produção; desplugados do código principal).

**(b) Como o código está se comportando** (rodada completa: 5 instâncias, ~54,7 min,
teto ALNS que estava em `tempo_max_s=1200`s; **agora baixado para 300s (5 min)** para
desenvolvimento). ALNS roda só no melhor construtivo por instância (`ALNS_MODO="unico"`),
que é sempre o `fo_gulosa_cpp`:

| Instância | FO inicial → pós-ALNS | Ganho | Viável? | Tempo ALNS |
|---|---|---|---|---|
| ALG_20232 | 1635 → 1295 | −20,8% | sim | 1200s (bateu o teto) |
| ALG_20241 | 400 → 140 | −65% | sim | 740s |
| VIX_20232 | 21 → 16 | −23,8% | **NÃO** (4 não-alocadas) | 561s |
| VIX_20241 | 29 → 20 | −31% | **NÃO** (6 não-alocadas) | 616s |
| toy_UFES | 6 → 5 | −16,7% | sim | 24s |

- **Operadores:** os reparos soft-específicos novos contribuem de fato (`optativas_turno`
  e `janelas_professor` entre os melhores em ganho/peso). `greedy_repair` é **peso morto**
  (0 melhorias e 0 ganho nas 5 instâncias) → candidato a corte, a confirmar na sensibilidade.
  Os mais fortes são `regret`, `best_insertion`, `2stage_best` (coerente com Kiefer).
- **Alerta do teto de 5 min:** ALG_20232 usava 1200s e ALG_20241 740s → a 5 min elas
  serão cortadas antes e o ganho cai. 5 min é confortável só para VIX/toy.

**(c) Inconsistência nos dados de origem que impede a VIX de alocar tudo**
(detalhe completo em [`docs/analises/conflito_vix.md`](analises/conflito_vix.md)):
- VIX_20232 (4 não-alocadas) e VIX_20241 (6) são **inviáveis por conflitos embutidos
  nas aulas-fixas (RFt5)**: aulas fixadas no mesmo horário compartilhando **professor**
  (viola RFt2) ou **sala** (viola RFt3). Os números batem exato (4 e 6).
- A **cadeia de ejeção (explosão)** aciona 1×/aula e obtém **0 sucessos** (profundidade
  ilimitada) — porque as aulas são fixas e o conflito é irremovível pelo solver.
- **Verificação:** 8 dos 10 choques são **artefato de modelagem** (placeholders de
  departamento `DPTELE`/`DPTMAT` — que acumulam 11–16 aulas — tratados como um único
  professor por RFt2); 2 são **erro de dado real** (Sala201 duplicada em VIX_20232).
  **Nenhum é falha do algoritmo.** Correção recomendada: não aplicar RFt2 entre
  disciplinas que só compartilham placeholder de departamento; e corrigir a Sala201.

**(d) Higiene / pendências de versionamento.**
- O trabalho desta sessão **ainda NÃO foi commitado**. No Windows: apagar
  `.git/index.lock` e `.git/_probe_write` (ficaram presos; o sandbox não deleta em
  `.git/`), depois `git add -A` + commit. `.gitignore` já ganhou `.claude/` e `*.bkp*`.
- ~~**Sem testes automatizados** (não há `tests/`)~~ — **resolvido em
  2026-07-15**: suíte pytest em `tests/` (parser, modelo, regressão de FO,
  registro SOLVERS).
- Arquivos `runner.py.bkp_*` ainda rastreados (remover com `git rm --cached`).
- `scripts/gerar_pdf_alns.py` ainda tem "17 destroy" (tabela própria; passada dedicada pendente).

## 1. Como está hoje (estado atual)

**Solver de melhoria:** ALNS. Há duas variantes no código, escolhidas pela
chave `variante` do `config/experimento.toml` ou pelo argumento
`--alns-variante` (desde 2026-07-15 a configuração é externa, não mais
constante do `cli.py`):
- `"proposto"` (ALNS do projeto — base Kiefer et al. 2017, estendido) — **ATIVA**
  (é a que estamos usando). O nome antigo `"atual"` é aceito como **alias**.
- `"sbpo"` (réplica do artigo SBPO 2024) — inativa.
- `"ambos"` — roda as duas e compara.

**Configurações-chave já fixadas:**
- `config/experimento.toml` (substitui as constantes do `cli.py`; precedência
  defaults do código < TOML < args de CLI): variante `"proposto"`, modo
  `"unico"`, `variantes_janelas = ["v3"]` — só a v3 existe em produção; v1/v2
  foram **arquivadas** em `legacy/evaluation_janelas/` (decisão com o
  orientador: v3 = penaliza aula isolada só quando o professor tem 2+ aulas
  no dia).
- `timetable/solver/config.py`: `DESTROY_OPS_ATIVOS = None` (todos),
  `SELECAO_OPERADOR = "roleta_pesos"`, `PARAMETROS_ALNS` (com `selecao_operador`,
  `grasp_reativo_b=100`, `grasp_reativo_delta=2.0`).

**Destrutivos: 16 ativos** (módulo `timetable/solver/alns_destroy_ops.py`):
random, worst, worst_curso, related, random_penalty, random_period, room_day,
isolation_capacity, spread_stability, curriculum, teacher, unassigned_focused,
worst_turno, janelas_professor, sobrecarga_professor, optativas_turno.
- A família `worst_<soft>_destroy` (6) está **comentada** em
  `DESTROY_OPS_DISPONIVEIS` (redundância de propósito). `worst_curso_turno` foi
  **removido**. `random_period` = (dia, horário) = "um período" (nome corrigido).
- Plano B (completar/fallback com `random_destroy`) foi **mantido**, conforme o
  artigo (evita iterações vazias).

**Reparos: 13 ativos** (em `timetable/solver/alns.py` + subpacote
`timetable/solver/reparos/`):
- 9 genéricos: greedy, best_insertion, regret, greedy_noise, regret_noise,
  2stage_best, 2stage_mean, 2stage_best_noise, 2stage_mean_noise.
- 4 soft-específicos: `sobrecarga_professor_repair`,
  `compactacao_curriculo_repair`, `janelas_professor_repair` (soft
  `janelas_professor`, peso 50) e `optativas_turno_repair` (soft
  `optativas_turno`, peso 100) — reinserem na posição viável que minimiza UMA
  soft (desempate pela FO).

**Modos de seleção de operadores** (flag `SELECAO_OPERADOR`, valem p/ destruição
e reparo, mesma mecânica):
- `"roleta_pesos"` (default) — roleta proporcional ao peso adaptativo
  (Ropke & Pisinger, 2006).
- `"uniforme"` — todos com a mesma probabilidade.
- `"grasp_reativo"` — probabilidades estilo GRASP com α reativo (Souza 2024;
  Prais & Ribeiro 2000): A = operadores; Pi=1/n; a cada B iters recalcula
  `Mi = média da FO das soluções do operador`, `qi=(1/Mi)^δ`, `Pi=qi/Σqj`; com
  **warm-up** (cada operador ≥1 vez antes de a preferência concentrar). Módulo:
  `timetable/solver/selecao/grasp_reativo.py`.

**Instrumentação:** com a variante `"proposto"`, cada instância gera
`outputs/analises/destrutivos/<instancia>__destrutivos.csv` com, por destrutivo:
`chamadas, aceitos, melhorias, taxa_melhora_pct, ganho_fo_total, ganho_fo_medio,
peso_final`. (Gerado por `timetable/experiments/destrutivos_stats.py`.)
Há o **espelho para reparos** em
`outputs/analises/reparos/<instancia>__reparos.csv` (mesmas colunas; uma linha
por reparo — os 9 genéricos e os 4 soft-específicos), gerado por
`timetable/experiments/reparos_stats.py`. Ambos são escritos no mesmo ponto do
`runner.py` (só na execução representativa: `av=="proposto"` e par de referência).

## 2. Como rodar

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

python -m timetable.cli data/instances/toy_UFES.ctt   # teste rápido
python -m timetable.cli                                # todas as instâncias
```
Configuração em `config/experimento.toml` (versionado); args de CLI sobrepõem
o TOML: `--config`, `--instancia` (repetível), `--construtivos a,b`,
`--alns-variante {proposto,sbpo,ambos,nenhum}`, `--alns-modo {todos,focado,unico}`,
além de `--seed`, `--elite`, `--visualizar-construcao`, `--log-level`. As
tabelas `[parametros.alns]`/`[parametros.alns_sbpo]`/`[parametros.tabu]` fazem
override parcial dos dicts de `timetable/solver/config.py`.

Testes: `pytest` (PowerShell: `$env:PYTHONHASHSEED="0"; pytest` para a
regressão bit-a-bit do ALNS na toy_UFES).

## 3. Mapa de arquivos

- `config/experimento.toml` — configuração da execução (instâncias, variante,
  modo, janelas, construtivos, overrides de parâmetros).
- `timetable/cli.py` — ponto de entrada; args de CLI que sobrepõem o TOML.
- `timetable/experiments/config_io.py` — loader do TOML (chave desconhecida = erro).
- `timetable/experiments/pipeline.py` — `ContextoPipeline` / `montar_contexto()`
  (montagem canônica: parse → expansão → domínios → cache hard → Avaliador) e
  `PESOS_SOFT_PADRAO`.
- `timetable/models/problema.py` — dataclasses do problema (Problema, Curso,
  Sala, Laboratorio, Turno, Curriculo, AulaFixa, Indisponibilidade); o
  `parser_ctt.py` só contém o `load_ctt()` (com re-export de compatibilidade).
- `timetable/solver/base.py` — `ResultadoSolver` + registro `SOLVERS`
  (`alns_proposto`, `alns_sbpo`, `tabu`) com assinatura uniforme.
- `timetable/solver/config.py` — `PARAMETROS_ALNS`, `DESTROY_OPS_ATIVOS`, `SELECAO_OPERADOR`.
- `timetable/solver/alns.py` — ALNS "proposto" (laço, aceitação SA, pesos, reparos genéricos, dispatcher).
- `timetable/solver/alns_destroy_ops.py` — os destrutivos.
- `timetable/solver/selecao/` — modos de seleção (grasp_reativo).
- `timetable/solver/reparos/` — reparos soft-específicos.
- `timetable/experiments/destrutivos_stats.py` — CSV de eficiência por destrutivo.
- `timetable/experiments/reparos_stats.py` — CSV de eficiência por reparo (espelho).
- `timetable/experiments/avaliacao_operadores_xlsx.py` — planilha de ranking (destrutivos + reparos).
- `timetable/experiments/runner.py` — orquestra os experimentos.
- `timetable/utils/comparativo_exporter.py` — `comparativo_instancias.xlsx` (tem a coluna de sobrecarga agora).
- `legacy/analise_sensibilidade/` — análise de sensibilidade + `alns_kiefer` (arquivados; ver README de lá).
- `legacy/evaluation_janelas/` — variantes v1/v2 da soft `janelas_professor` (arquivadas; só a v3 em produção).
- `tests/` — suíte pytest (parser, modelo, regressão de FO na toy_UFES, registro SOLVERS).
- Documentação (`docs/`): `alns.md` (ALNS consolidado), `analises/auditoria_alns.md`
  (auditoria histórica vs. literatura), `guias/construtivos.md`,
  `guias/arquitetura.md` (visão geral do código),
  `roteiro_dissertacao.md`, `analises/conflito_vix.md`,
  `analises/nota_sensibilidade.md`, `guias/catalogo_alns.xlsx`,
  `guias/destrutivos_artigo_vs_codigo.docx`.
- **Referências** (artigos + trabalhos de IC) em `docs/referencias/` (Kiefer 2017,
  ERI-ES 2024, TCC Souza) — ver `docs/referencias/README.md`.
- Pseudocódigos: `Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex`.

## 4. Decisões metodológicas (com o orientador / UFES)

- Variante de janelas: **v3** (padrão).
- **Plano B mantido** (conforme o artigo) — não remover o random_destroy.
- **Parcimônia de operadores:** não manter, para a mesma soft, um operador
  "dedicado" E um "worst_<soft>" (por isso a família worst foi desativada).
- Reparos soft-específicos só valem quando **não há** outro reparo com o mesmo
  objetivo (os 9 genéricos são todos por-FO, então os soft-específicos são um
  nicho novo).

## 5. Próximos passos recomendados (em ordem de prioridade)

1. **Reparos soft-específicos restantes** (mesma mecânica do subpacote `reparos/`),
   pois nenhum reparo genérico cobre esses objetivos:
   - ~~`janelas_professor_repair` → soft `janelas_professor` (peso 50)~~ **feito** (~01/07/2026).
   - ~~`optativas_turno_repair` → soft `optativas_turno` (peso 100)~~ **feito** (~01/07/2026).
   - Baixa prioridade (peso 5 e/ou já parcialmente coberto pelo estágio 2 do
     2-stage): `estabilidade_horario_repair`, `estabilidade_sala_repair`.
2. ~~**Instrumentar um CSV por REPARO** (espelho do de destrutivos) para avaliar
   empiricamente os reparos genéricos × soft-específicos.~~ **Feito** (~01/07/2026):
   `outputs/analises/reparos/<instancia>__reparos.csv`
   (`timetable/experiments/reparos_stats.py`).
3. ~~**Aba de avaliação no Excel** a partir dos CSVs de destrutivos (ranking de
   eficiência: chamadas × ganho de FO × taxa de melhora × peso final); depois a
   mesma coisa para reparos.~~ **Feito** (~01/07/2026):
   `timetable/experiments/avaliacao_operadores_xlsx.py` gera
   `outputs/analises/avaliacao_operadores.xlsx` com abas de detalhe + ranking
   para destrutivos e reparos (escore = média min-max de ganho_fo_total,
   taxa_melhora_pct e peso_final; pesos ajustáveis em `PESOS_ESCORE`). Rodar:
   `python -m timetable.experiments.avaliacao_operadores_xlsx`. As abas de reparo
   preenchem quando existirem os CSVs de `outputs/analises/reparos/`.
4. **Comparar os 3 modos de seleção** (`roleta_pesos` × `uniforme` ×
   `grasp_reativo`) sob **mesmo tempo/seed**, com múltiplas sementes e testes
   não-paramétricos (Wilcoxon pareado; Friedman + Nemenyi entre métodos).
5. **GRASP com α reativo no CONSTRUTIVO** (não só na seleção de operadores):
   usar `fo_elite` com `percentual_elite` = α reativo. Já existe pseudocódigo/plano;
   falta o módulo `grasp_reativo_search` + hook.
6. **Avaliar descontinuar `unassigned_focused_destroy`** (item 12): com o
   construtivo+explosão alocando tudo, ele quase sempre cai no plano B (random).
7. Possível variação do `janelas_professor_destroy`: remover só UMA das aulas
   extremas do dia (hoje remove as duas).
8. **Análise de sensibilidade (Tabelas 10/11 de Kiefer)** — ablation por operador
   e por *feature*. Foi **arquivada** em `legacy/analise_sensibilidade/` (rodava
   sobre a implementação paralela `alns_kiefer`, distinta da de produção). Ao
   retomar, **rodar sobre o `alns_search` de produção** (16 destrutivos + 13
   reparos). Motivação e protocolo em `docs/analises/nota_sensibilidade.md`.
9. **Reheat no critério de aceitação (SA)** — reincorporar o *reheat* (reaquecimento
   de `T` após estagnação) à descrição/pseudocódigo do ALNS. Ele **existe no código**
   (`reheat_ativo`, `reheat_iters`, `reheat_psi` em `timetable/solver/config.py`), mas
   foi **omitido do pseudocódigo**
   `docs/guias/selecao_reativa_operadores/pseudocodigo_selecao_reativa.tex` por decisão de
   reunião (jul/2026): ali o resfriamento aparece só como geométrico
   (`T ← max(T_min, γ·T)`). Melhoria futura: descrever e avaliar o reheat explicitamente.
10. **Renomear os identificadores de código do modo reativo (Parte 2)** — a doc já foi
   rebrandizada para *seleção reativa dos operadores* (pasta
   `docs/guias/selecao_reativa_operadores/`, rotina `SelecaoReativa` no pseudocódigo),
   mas o código ainda usa `Seleca