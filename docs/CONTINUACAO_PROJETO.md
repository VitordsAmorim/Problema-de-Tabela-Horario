# Continuação do projeto — estado atual e próximos passos

> Documento de *handoff* para retomar o trabalho numa nova conversa (inclusive em
> outra conta). Escrito em ~jul/2026. Leia também [`docs/alns.md`](alns.md)
> (documento consolidado do ALNS) e o `CHANGELOG.md` da raiz.

## 0. O que dizer na nova conversa (cole isto)

> "Projeto de mestrado (PPGI/UFES): timetabling CB-CTT resolvido com ALNS
> (variante 'proposto' — ALNS do projeto, base Kiefer et al. 2017, estendido).
> Já revisamos os operadores de
> destruição/reparo, os modos de seleção e a documentação. Leia
> `docs/CONTINUACAO_PROJETO.md` e `docs/alns.md` para o estado atual e os
> próximos passos, e vamos continuar de onde paramos: [DIGA AQUI O QUE QUER —
> ex.: 'implementar os reparos janelas_professor_repair e optativas_turno_repair',
> ou 'montar a aba de avaliação dos destrutivos a partir dos CSVs', ou
> 'comparar os 3 modos de seleção com testes estatísticos']."

Aviso de ambiente (importante p/ qualquer assistente): o espelho Linux deste
ambiente **trunca arquivos .py grandes** (`alns.py`, `alns_destroy_ops.py`,
`config.py`, `runner.py`) ao lê-los via shell — por isso não é possível
compilar/rodar esses arquivos de forma confiável aqui. Editar via ferramentas de
arquivo funciona; para conferir sintaxe use `tr -d '\000' < arquivo.py > /tmp/x.py`
e então `python -c "import ast; ast.parse(open('/tmp/x.py').read())"`. **Rodar de
verdade só na máquina do usuário (Windows).**

## 1. Como está hoje (estado atual)

**Solver de melhoria:** ALNS. Há duas variantes no código, escolhidas pela flag
`ALNS_VARIANTE` em `timetable/cli.py`:
- `"proposto"` (ALNS do projeto — base Kiefer et al. 2017, estendido) — **ATIVA**
  (é a que estamos usando). O nome antigo `"atual"` é aceito como **alias**.
- `"sbpo"` (réplica do artigo SBPO 2024) — inativa.
- `"ambos"` — roda as duas e compara.

**Configurações-chave já fixadas:**
- `timetable/cli.py`: `ALNS_VARIANTE = "proposto"`, `ALNS_MODO = "unico"`,
  `VARIANTES_JANELAS = ["v3"]` (v1/v2 desativadas — decisão com o orientador:
  v3 = penaliza aula isolada só quando o professor tem 2+ aulas no dia).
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

**Instrumentação:** com `ALNS_VARIANTE="proposto"`, cada instância gera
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
Parâmetros do ALNS são editados no código (cli.py / config.py), não por CLI.

## 3. Mapa de arquivos

- `timetable/cli.py` — flags de execução (variante, modo, janelas, construtivos).
- `timetable/solver/config.py` — `PARAMETROS_ALNS`, `DESTROY_OPS_ATIVOS`, `SELECAO_OPERADOR`.
- `timetable/solver/alns.py` — ALNS "proposto" (laço, aceitação SA, pesos, reparos genéricos, dispatcher).
- `timetable/solver/alns_destroy_ops.py` — os destrutivos.
- `timetable/solver/selecao/` — modos de seleção (grasp_reativo).
- `timetable/solver/reparos/` — reparos soft-específicos.
- `timetable/experiments/destrutivos_stats.py` — CSV de eficiência por destrutivo.
- `timetable/experiments/runner.py` — orquestra os experimentos.
- Documentação: `docs/alns.md`, `docs/resumo_destrutivos_softs_construtivo.xlsx`,
  `docs/doc_destrutivos_artigo_vs_codigo.docx`,
  `Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex`.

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
   reparos). Motivação e protocolo em `docs/nota_analise_sensibilidade.md`.

## 6. Como validar (checklist para quem retomar)

- [ ] Rodar `toy_UFES` na variante `"proposto"` e confirmar que roda ponta a ponta.
- [ ] Conferir que o CSV `outputs/analises/destrutivos/toy_UFES__destrutivos.csv`
      é gerado com as 16 linhas de destrutivos.
- [ ] Testar `SELECAO_OPERADOR="grasp_reativo"` e `"uniforme"` (além do default).
- [ ] Rodar as 5 instâncias (INSTANCIAS em cli.py) para os experimentos finais.
