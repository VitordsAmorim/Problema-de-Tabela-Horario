# Pendências e execução da campanha ALNS UFES

Atualizado em 11/11/2026. Itens resolvidos saem desta lista; o registro fica no
[CHANGELOG](CHANGELOG.md).

## Pendências

- [ ] **Campanha nova a executar.** `ufes_20_sementes_180s_20261111`: configuração `r03_c374`
  selecionada pelo irace, **180 segundos de busca por execução**, **10 instâncias reais da
  UFES** e **20 sementes por instância** (20261201 a 20261220, padrão do lote). São **200
  execuções**, cerca de 10 horas só de busca (200 x 180 s), mais construção e avaliação. O único
  critério automático de parada é o tempo; o valor **740** serve só para o resfriamento.
  Motivo: em 11/11/2026 as quatro VIX de teste passaram à versão turma regular (períodos da
  paridade do semestre, primeira turma de cada curso, sem optativas, um perfil por período),
  e o cadastro de salas de Vitória foi padronizado em todas as VIX (treino e teste), com os
  laboratórios renomeados para `LabGrad1..3`; `S9` = 40 em ALG_20262.
  A campanha `ufes_20_sementes_180s_20261109` e as iniciais `iniciais_ufes_20261109` usaram a
  versão anterior e não se comparam à atual. Por decisão do autor a campanha inteira é refeita,
  inclusive treino e Alegre, para que todas as instâncias tenham a mesma revisão de código e o
  mesmo estado de máquina. Iniciais novas: `iniciais_ufes_20261111` (construtivo, semente 42).
  Teste prévio na VM Linux (11/11, só verificação, nada salvo no repositório): o construtivo
  gera inicial factível nas quatro VIX novas (FO 665, 515, 615 e 815).
- [ ] **Estado da máquina durante a campanha.** Na campanha de 09/11 as iterações por execução
  ficaram em três patamares: sementes 1 e 2 com cerca do dobro das sementes 10 a 20, e sementes
  3 a 9 abaixo das duas (ex.: ALG_20232, médias 3506, 1221 e 1721); ALG_20261 semente 10 fez só
  50 iterações. Com orçamento por tempo, isso mistura aleatoriedade do ALNS com estado do
  hardware. Antes de começar: carregador ligado, plano de energia de alto desempenho, sem
  suspensão e sem outras cargas (passo 1). Ao final: conferir iterações por instância (passo 8)
  e decidir se alguma execução fora do padrão deve ser refeita.
- [ ] **Atualizar o artigo com a campanha nova.** A Tabela 6 já tem a coluna Manual das seis
  VIX na versão atual; as colunas do construtivo e do ALNS de Vitória ainda são das versões
  anteriores das instâncias (marcadas com †) e devem ser substituídas pelos resultados da
  campanha nova (média, desvio, melhor e pior, gap para $f_M$, Wilcoxon pareado onde couber).
- [ ] **Rodar a coluna Manual no `.venv` do Windows** (seção abaixo), para registrar commit e
  ambiente Windows no manifesto.
- [ ] **Recalcular a FO UFES, as planilhas, o Drive, o PDF de links e o artigo com o cadastro
  padronizado de 11/11/2026.** Os valores publicados (VIX_20232 1170, VIX_20241 945, VIX_20251
  1550, VIX_20252 1325, VIX_20261 1295, VIX_20262 1550, todos factíveis) são da versão anterior.
  Teste numa cópia: VIX_20241 volta a ter 1 RFt6 (segunda 11h-13h, três aulas L de 40 alunos
  para LabGrad1 e LabGrad3) e VIX_20251 passa a ter 2 RFt6 (PAP_T01_02 e SO_T01_02, ambas tipo L
  com 45 alunos, na quarta e na sexta 9h-11h, disputam o LabGrad4, único com 45 lugares; as duas
  aulas de PAP ficam em sala comum); as demais não mudam. O construtivo (semente 42) gera inicial
  factível nas dez instâncias.
- [ ] **Grades publicadas de Alegre.** Sem elas não há coluna Manual para ALG_20261 e
  ALG_20262; ALG_20232 e ALG_20241 só têm dados parciais.
- [ ] **Teste com falha anterior a 11/11:** `tests/experiments/test_protocolo_irace.py::
  test_tres_rodadas_e_orcamento_coerentes_com_plano` (KeyError `max_iters_sem_melhoria`).
  Não bloqueia o lote.
- [ ] (Opcional) Sensibilidade da compactação na campanha de 09/11, com
  `--dir-instancias data/instances_historicas/ufes/v20261109`. Na versão turma regular as
  variantes coincidem com a FO oficial por construção.

## Comandos da campanha nova (PowerShell)

Executar na ordem, numa janela dedicada, sem outras cargas pesadas na máquina. Não alterar
código, dados ou dependências durante a campanha. Máquina: BRISINGR, `.venv` da raiz,
Python 3.11.9.

```powershell
# 0. Pasta do projeto e ambiente
Set-Location "C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario"
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"

# 1. Estado da máquina: alto desempenho, sem suspensão na tomada; registra o plano ativo
powercfg /setactive SCHEME_MIN
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /getactivescheme

# 2. Revisão: levar a branch para a main (recomendado) e conferir revisão limpa (saída vazia)
git switch main
git merge --ff-only claude/vix-turma-regular
git status --short -- timetable scripts tuning/irace config data/instances requirements-lock.txt pyproject.toml

# 3. Testes das instâncias e do lote
.\.venv\Scripts\python.exe -m pytest -q tests/ufes tests/experiments/test_lote_ufes.py
if ($LASTEXITCODE -ne 0) { throw "Testes falharam" }

# 4. Iniciais novas (construtivo, semente 42), preservadas
$instancias = "ALG_20232","ALG_20241","VIX_20232","VIX_20241","ALG_20261","ALG_20262","VIX_20251","VIX_20252","VIX_20261","VIX_20262"
$argsInstancias = $instancias | ForEach-Object { "--instancia"; "data/instances/ufes/$_.txt" }
.\.venv\Scripts\python.exe -m timetable.cli --etapa construir --seed 42 --preservar iniciais_ufes_20261111 @argsInstancias
if ($LASTEXITCODE -ne 0) { throw "Construção falhou" }
$iniciais = "outputs/ufes/solucoes_construtivas/campanhas/iniciais_ufes_20261111/construtivos"

# 5. Conferência somente leitura: 10 instâncias com inicial factível e FO inicial
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --conferir --dir-iniciais $iniciais

# 6. Congela o plano (sem busca) e executa; o mesmo --executar retoma após interrupção
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --preparar ufes_20_sementes_180s_20261111 --dir-iniciais $iniciais
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --executar ufes_20_sementes_180s_20261111

# 7. Resumo (CSV/JSON) a qualquer momento, sem executar buscas
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --resumir ufes_20_sementes_180s_20261111

# 8. Iterações por instância (homogeneidade do estado da máquina)
.\.venv\Scripts\python.exe -c "import pandas as pd; d = pd.read_csv('outputs/ufes/alns/campanhas/ufes_20_sementes_180s_20261111/execucoes.csv', encoding='utf-8-sig'); print(d.groupby('instancia')['iteracoes'].agg(['mean', 'std', 'min', 'max']).round(0)); print(d.pivot_table(index='seed_alns', columns='instancia', values='iteracoes'))"
```

Uma retomada pula somente execuções completas do mesmo plano. Tentativas interrompidas são
preservadas e refeitas desde a inicial, com a mesma semente e outro identificador. Atingir
180 s é conclusão normal. O prazo é cooperativo: operações em andamento podem causar uma
pequena ultrapassagem. Para voltar ao plano de energia equilibrado depois:
`powercfg /setactive SCHEME_BALANCED`.

## Coluna Manual (grades publicadas pela UFES)

Independente da campanha; pode rodar antes ou depois dela.

```powershell
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py --avaliar --excel
git add outputs/ufes/referencia_ufes
git commit -m "Recalcula a FO das grades UFES no ambiente Windows"
```

## Resultados anteriores

`outputs/ufes/alns/campanhas/ufes_20_sementes_1480/` (por iterações),
`outputs/ufes/alns/campanhas/ufes_20_sementes_180s/` (parcial) e
`outputs/ufes/alns/campanhas/ufes_20_sementes_180s_20261109/` (200/200 completas e factíveis,
concluída em 10/11/2026) usaram versões anteriores das VIX novas: as duas primeiras com
`LabGrad2` de 30 lugares, a terceira com 40 lugares mas com todos os períodos, perfis A/B e
optativas (cópia em `data/instances_historicas/ufes/v20261109`). Permanecem como registro; não
alterar seus planos, manifestos ou registros. Neste checkout a retomada delas é recusada por
entrada alterada, e seus resultados não contam como execuções do lote atual. A leitura exige o
checkout da revisão declarada no plano antigo, conforme o guia de execução.

O lote registra plano, sementes, parâmetros, revisão, ambiente, histórico da FO, tempo de
cada melhoria e motivo de parada. As saídas incluem `execucoes.csv`, `eventos_fo.csv` e
`resumo.json`/`resumo.csv`. O artigo precisa ser atualizado a partir dos resultados reais;
não é atualizado automaticamente.

Referências: [experimentos](docs/EXPERIMENTOS.md) e
[execução no Windows](docs/EXECUCAO_WINDOWS.md).
