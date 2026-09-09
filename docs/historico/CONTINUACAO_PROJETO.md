# Continuação do projeto: estado atual e handoff

> **Arquivado em 09/09/2026, movido de `docs/` para `docs/historico/`.**
> Motivo: o próprio aviso abaixo declara que o conteúdo descreve julho de 2026, e
> quatro caminhos citados no corpo já não existem. Fica como registro de handoff
> daquela fase. Estado atual: [README](../../README.md),
> [EXECUCAO_WINDOWS](../EXECUCAO_WINDOWS.md) e [PENDENCIAS](../PENDENCIAS.md).
>
> Documento de *handoff* para retomar o trabalho numa nova conversa (inclusive em
> outra conta). Escrito em ~jul/2026. Leia também [`docs/alns.md`](../alns.md)
> (documento consolidado do ALNS) e o `CHANGELOG.md` da raiz.
>
> **Atenção ao ler:** as seções 0.1 em diante descrevem o estado de **julho de 2026** e são
> registro daquela sessão, não do estado atual. Muita coisa mudou desde então, em especial na
> sintonia de parâmetros. Para o estado corrente, a ordem de leitura é:
> [`PENDENCIAS.md`](../PENDENCIAS.md) seções 0 e 0.1 (escopo da versão-base e ordem de
> execução), [`decisoes.md`](../decisoes.md) (o que foi decidido e o que está aberto) e as
> entradas de setembro do `CHANGELOG.md`. Revisado em 2026-09-03.

## 0. O que dizer na nova conversa (cole isto)

> "Projeto de mestrado (PPGI/UFES): timetabling CB-CTT resolvido com ALNS
> (variante 'proposto', ALNS do projeto, base Kiefer et al. 2017, estendido).
> O método da versão-base é a **seleção reativa de operadores**
> (`SELECAO_OPERADOR = "selecao_reativa"`); `roleta_pesos` e `uniforme` existem
> no código mas estão **fora do escopo atual**. Já revisamos os operadores de
> destruição/reparo, os modos de seleção e a documentação. Leia
> `docs/CONTINUACAO_PROJETO.md` (em especial a seção **0.1**), `docs/PENDENCIAS.md`
> (seção 0, escopo) e `docs/alns.md` para o estado atual e os próximos passos, e
> vamos continuar de onde paramos:
> [DIGA AQUI O QUE QUER, ex.: 'avaliar o projeto inteiro (estrutura de código,
> organização de pastas, métricas, melhorias)', ou 'rodar a campanha do irace em
> `tuning/irace/`', ou 'regerar os resultados das VIX pós-correção e atualizar o
> artigo', ou 'seguir o docs/roteiro_dissertacao.md']."

**Aviso de ambiente (importante para qualquer assistente).** São **dois ambientes
distintos**. (1) O **usuário roda em Windows nativo**: venv em `.venv\Scripts`, Python 3.11.9
da Microsoft Store, PowerShell, **não** é WSL. R 4.6.1 e irace 4.4.3 também só existem desse
lado, e o `Rscript` **não está no PATH**, por isso o `run_irace.ps1` o resolve sozinho.
(2) O **assistente roda num ambiente Linux remoto**, com a pasta do projeto montada.

Regra prática: **rodar de verdade só na máquina do usuário (Windows).** Toda medição de tempo
publicada tem de vir dessa máquina, sob pena de comparar hardware diferente. O ambiente do
assistente serve para ler, editar e conferir.

Nota histórica: a versão de julho deste aviso descrevia uma montagem que **truncava arquivos
`.py` grandes** na leitura e atrasava a sincronização de escritas, com uma receita de
`tr -d '\000'` para contornar. Esse defeito não se observou nas sessões de setembro de 2026,
em que `alns.py`, `config.py` e `runner.py` foram lidos e editados pelo lado do assistente sem
truncamento. A receita fica registrada aqui como sintoma a reconhecer, caso reapareça, não
como procedimento padrão.

## 0.1 Briefing da sessão ~01-02/jul (para o modelo avaliador)

> Contexto para quem vai **avaliar o projeto inteiro** (melhorias, correções,
> organização de pastas/arquivos, métricas, estrutura do código). Documentos de
> apoio: [`docs/roteiro_dissertacao.md`](../roteiro_dissertacao.md) (próximos passos
> da dissertação), [`docs/analises.md (seção Conflito VIX)`](../analises.md)
> (inconsistência dos dados VIX), [`docs/analises.md (seção análise de sensibilidade)`](../analises.md),
> [`docs/alns.md`](../alns.md) e `CHANGELOG.md`.

**(a) O que mudou nesta sessão.**
- +2 reparos soft-específicos: `janelas_professor_repair` e `optativas_turno_repair`
  → **13 reparos** ativos (contagem daquela data; hoje são **11**, ver §1). CSV por
  reparo (`experiments/reparos_stats.py`) espelhando
  o de destrutivos. Planilha de ranking de operadores
  (`experiments/avaliacao_operadores_xlsx.py` → `outputs/analises/avaliacao_operadores.xlsx`).
- Contagens corrigidas (16 destrutivos / 13 reparos) em código e docs (a de reparos caiu
  para 11 depois, com a remoção das variantes `2stage_mean`);
  `CATALOGO_REPAIR` completado.
- Variante `"atual"` **renomeada para `"proposto"`** (com alias de compatibilidade).
- Coluna da soft `sobrecarga_professor` adicionada ao comparativo
  (`utils/comparativo_exporter.py`): antes a FO de Alegre parecia inconsistente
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
| VIX_20232 | 21 → 16 | −23,8% | **NÃO** (4 não-alocadas) ⚠️ *ver (c)* | 561s |
| VIX_20241 | 29 → 20 | −31% | **NÃO** (6 não-alocadas) ⚠️ *ver (c)* | 616s |
| toy_UFES | 6 → 5 | −16,7% | sim | 24s |

> ⚠️ **Tabela histórica (rodada de ~01-02/jul/2026), anterior à correção das
> instâncias VIX.** Depois da correção (item (c)), VIX_20232 e VIX_20241 são
> **viáveis**: 65/65 e 79/79 aulas alocadas, `hard_ok=True`. Os números de FO
> acima não valem mais para as VIX; regerar numa rodada nova.

- **Operadores:** os reparos soft-específicos novos contribuem de fato (`optativas_turno`
  e `janelas_professor` entre os melhores em ganho/peso). `greedy_repair` é **peso morto**
  (0 melhorias e 0 ganho nas 5 instâncias) → candidato a corte, a confirmar na sensibilidade.
  Os mais fortes são `regret`, `best_insertion`, `2stage_best` (coerente com Kiefer).
- **Alerta do teto de 5 min:** ALG_20232 usava 1200s e ALG_20241 740s → a 5 min elas
  serão cortadas antes e o ganho cai. 5 min é confortável só para VIX/toy.

**(c) Inconsistência nos dados de origem que impedia a VIX de alocar tudo**:
✅ **CORRIGIDA em 2026-07** (ver `CHANGELOG.md`, "Correção da inviabilidade das
instâncias VIX"; detalhe completo em
[`docs/analises.md (seção Conflito VIX)`](../analises.md)). O diagnóstico abaixo
fica como registro do problema original:
- VIX_20232 (4 não-alocadas) e VIX_20241 (6) são **inviáveis por conflitos embutidos
  nas aulas-fixas (RFt5)**: aulas fixadas no mesmo horário compartilhando **professor**
  (viola RFt2) ou **sala** (viola RFt3). Os números batem exato (4 e 6).
- A **explosão** aciona 1×/aula e obtém **0 sucessos** (profundidade
  ilimitada): porque as aulas são fixas e o conflito é irremovível pelo solver.
- **Verificação:** 8 dos 10 choques são **artefato de modelagem** (placeholders de
  departamento `DPTELE`/`DPTMAT` (que acumulam 11-16 aulas) tratados como um único
  professor por RFt2); 2 são **erro de dado real** (Sala201 duplicada em VIX_20232).
  **Nenhum é falha do algoritmo.**
- ✅ **Correção aplicada (2026-07), confirmada com os professores:** (1) cada
  disciplina passou a ter um docente único e rastreável (`DPTMAT_prof_01`, …),
  eliminando o placeholder de departamento como "professor único" na RFt2;
  (2) removida a fixação de **sala** das 4 entradas em conflito da Sala201
  (VIX_20232), mantido o horário. Instâncias corrigidas já versionadas em
  `data/instances/`. **Resultado: ambas as VIX viáveis.**
- ⏳ **Resta:** os resultados de VIX no artigo (A3,
  `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabela_horario.tex`) ainda são os
  antigos, precisam ser regerados a partir de uma rodada pós-correção.

**(d) Higiene / pendências de versionamento.**
- ~~O trabalho desta sessão **ainda NÃO foi commitado**~~: ✅ **commitado e
  enviado ao `origin/main` em 2026-08-13**, após remover o `.git/index.lock`
  preso (o sandbox não deleta em `.git/`; a remoção é feita no Windows).
  `.gitignore` já ganhou `.claude/` e `*.bkp*`.
- ~~**Sem testes automatizados** (não há `tests/`)~~, **resolvido em
  2026-07-15**: suíte pytest em `tests/` (parser, modelo, regressão de FO,
  registro SOLVERS).
- ~~Arquivos `runner.py.bkp_*` ainda rastreados~~: ✅ **nada rastreado** (verificado em
  2026-08-13).
- `scripts/gerar_pdf_alns.py` ainda tem "17 destroy" (tabela própria; passada dedicada pendente).
- **Novo (2026-08-13):** repositório sem `.gitattributes`, diffs de fim de linha poluem os
  commits. Ver `PENDENCIAS.md` §6.

## 1. Como está hoje (estado atual)

**Solver de melhoria:** ALNS. Há duas variantes no código, escolhidas pela
chave `variante` do `config/experimento.toml` ou pelo argumento
`--alns-variante` (desde 2026-07-15 a configuração é externa, não mais
constante do `cli.py`):
- `"proposto"` (ALNS do projeto, base Kiefer et al. 2017, estendido), **ATIVA**
  (é a que estamos usando). O nome antigo `"atual"` é aceito como **alias**.
- `"sbpo"` (réplica do artigo SBPO 2024): inativa.
- `"ambos"`: roda as duas e compara.

**Configurações-chave já fixadas:**
- `config/experimento.toml` (substitui as constantes do `cli.py`; precedência
  defaults do código < TOML < args de CLI): variante `"proposto"`, modo
  `"unico"`, `variantes_janelas = ["v3"]`, só a v3 existe em produção; v1/v2
  foram **arquivadas** em `legacy/evaluation_janelas/` (decisão com o
  orientador: v3 = penaliza aula isolada só quando o professor tem 2+ aulas
  no dia).
- `timetable/solver/config.py`: `DESTROY_OPS_ATIVOS = None` (todos),
  `SELECAO_OPERADOR = "selecao_reativa"` (**padrão desde 2026-08-12**),
  `PARAMETROS_ALNS` (com `selecao_operador`, `selecao_reativa_b=100`,
  `selecao_reativa_delta=2.0`). Os dois últimos **continuam no `config.py`** com esses
  valores, mas **saíram do espaço de busca do irace** em 2026-09-01: são constantes fixadas,
  não graus de liberdade da sintonia.

**Destrutivos: 16 ativos** (módulo `timetable/solver/alns_destroy_ops.py`):
random, worst, worst_curso, related, random_penalty, random_period, room_day,
isolation_capacity, spread_stability, curriculum, teacher, unassigned_focused,
worst_turno, janelas_professor, sobrecarga_professor, optativas_turno.
- A família `worst_<soft>_destroy` (6) está **comentada** em
  `DESTROY_OPS_DISPONIVEIS` (redundância de propósito). `worst_curso_turno` foi
  **removido**. `random_period` = (dia, horário) = "um período" (nome corrigido).
- Plano B (completar/fallback com `random_destroy`) foi **mantido**, conforme o
  artigo (evita iterações vazias).

**Reparos: 11 ativos** (em `timetable/solver/alns.py` + subpacote
`timetable/solver/reparos/`), conferidos contra `REPAIR_OPERATOR_STATES` em 2026-09-03:
- 7 genéricos: greedy, best_insertion, regret, greedy_noise, regret_noise,
  2stage_best, 2stage_best_noise. As variantes `2stage_mean` e `2stage_mean_noise` foram
  **removidas** no commit `c3aa67a`, que também ativou o estágio 2 dos reparos `2stage`.
- 4 soft-específicos: `sobrecarga_professor_repair`,
  `compactacao_curriculo_repair`, `janelas_professor_repair` (soft
  `janelas_professor`, peso 50) e `optativas_turno_repair` (soft
  `optativas_turno`, peso 100), reinserem na posição viável que minimiza UMA
  soft (desempate pela FO).

**Modos de seleção de operadores** (flag `SELECAO_OPERADOR`, valem p/ destruição
e reparo, mesma mecânica):
- `"selecao_reativa"` (**default desde 2026-08-12, método da dissertação**):
  probabilidades reativas (inspiradas no GRASP com α reativo: Souza 2024;
  Prais & Ribeiro 2000): 𝒪 = operadores; Pi=1/n; a cada B iters recalcula
  `Mi = média da FO das soluções do operador`, `qi=(1/Mi)^δ`, `Pi=qi/Σqj`; com
  **warm-up** (cada operador ≥1 vez antes de a preferência concentrar). Módulo:
  `timetable/solver/selecao/selecao_reativa.py`.
- `"roleta_pesos"`: roleta proporcional ao peso adaptativo
  (Ropke & Pisinger, 2006). *Tratamento de comparação, adiado.*
- `"uniforme"`: todos com a mesma probabilidade. *Tratamento de comparação, adiado.*

> **Escopo (decisão de 2026-08-13):** a versão-base trabalha **só** com a
> seleção reativa. O comparativo entre os três modos foi adiado e seu protocolo
> está preservado em [`comparacao_modos_selecao.md`](../comparacao_modos_selecao.md).

**Instrumentação:** com a variante `"proposto"`, cada instância gera
`outputs/analises/destrutivos/<instancia>__destrutivos.csv` com, por destrutivo:
`chamadas, aceitos, melhorias, taxa_melhora_pct, ganho_fo_total, ganho_fo_medio,
peso_final`. (Gerado por `timetable/experiments/destrutivos_stats.py`.)
Há o **espelho para reparos** em
`outputs/analises/reparos/<instancia>__reparos.csv` (mesmas colunas; uma linha
por reparo, os 7 genéricos e os 4 soft-específicos), gerado por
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

- `config/experimento.toml`: configuração da execução (instâncias, variante,
  modo, janelas, construtivos, overrides de parâmetros).
- `timetable/cli.py`: ponto de entrada; args de CLI que sobrepõem o TOML.
- `timetable/experiments/config_io.py`: loader do TOML (chave desconhecida = erro).
- `timetable/experiments/pipeline.py`, `ContextoPipeline` / `montar_contexto()`
  (montagem canônica: parse → expansão → domínios → cache hard → Avaliador) e
  `PESOS_SOFT_PADRAO`.
- `timetable/models/problema.py`: dataclasses do problema (Problema, Curso,
  Sala, Laboratorio, Turno, Curriculo, AulaFixa, Indisponibilidade); o
  `parser_ctt.py` só contém o `load_ctt()` (com re-export de compatibilidade).
- `timetable/solver/base.py`: `ResultadoSolver` + registro `SOLVERS`
  (`alns_proposto`, `alns_sbpo`, `tabu`) com assinatura uniforme.
- `timetable/solver/config.py`: `PARAMETROS_ALNS`, `DESTROY_OPS_ATIVOS`, `SELECAO_OPERADOR`.
- `timetable/solver/alns.py`: ALNS "proposto" (laço, aceitação SA, pesos, reparos genéricos, dispatcher).
- `timetable/solver/alns_destroy_ops.py`: os destrutivos.
- `timetable/solver/selecao/`: modos de seleção (selecao_reativa).
- `timetable/solver/reparos/`: reparos soft-específicos.
- `timetable/experiments/destrutivos_stats.py`: CSV de eficiência por destrutivo.
- `timetable/experiments/reparos_stats.py`: CSV de eficiência por reparo (espelho).
- `timetable/experiments/runner.py`: orquestra os experimentos.
- `legacy/analise_sensibilidade/`: análise de sensibilidade + `alns_kiefer` (arquivados; ver README de lá).
- `legacy/evaluation_janelas/`: variantes v1/v2 da soft `janelas_professor` (arquivadas; só a v3 em produção).
- `tests/`: suíte pytest (parser, modelo, regressão de FO na toy_UFES, registro SOLVERS).
- Documentação (`docs/`): `alns.md` (ALNS consolidado), `analises.md (seção Auditoria do ALNS)`
  (auditoria histórica vs. literatura), `guias/construtivos.md`,
  `guias/arquitetura.md` (visão geral do código),
  `roteiro_dissertacao.md`, `analises.md (seção Conflito VIX)`,
  `analises.md (seção análise de sensibilidade)`, `guias/catalogo_alns.xlsx`,
  `guias/destrutivos_artigo_vs_codigo.docx`.
- **Referências** (artigos + trabalhos de IC) em `docs/referencias/` (Kiefer 2017,
  ERI-ES 2024, TCC Souza): ver `docs/referencias/README.md`.
- Pseudocódigos: `Artigo_Dissertacao/pseudocodigos/pseudocodigos_alns.tex`.

## 4. Decisões metodológicas (com o orientador / UFES)

- Variante de janelas: **v3** (padrão).
- **Plano B mantido** (conforme o artigo): não remover o random_destroy.
- **Parcimônia de operadores:** não manter, para a mesma soft, um operador
  "dedicado" E um "worst_<soft>" (por isso a família worst foi desativada).
- Reparos soft-específicos só valem quando **não há** outro reparo com o mesmo
  objetivo (os 7 genéricos são todos por-FO, então os soft-específicos são um
  nicho novo).

## 5. Próximos passos recomendados

> Consolidados em [`docs/PENDENCIAS.md`](../PENDENCIAS.md): lista **única e rastreável** de
> todas as pendências em aberto (avaliação experimental, decisões metodológicas,
> nomenclatura, consistência dos pseudocódigos, melhorias e higiene). Este documento
> permanece como referência de **estado atual** e **handoff**. 