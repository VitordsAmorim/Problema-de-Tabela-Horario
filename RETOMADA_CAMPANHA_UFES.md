# Execução da campanha ALNS UFES por tempo

- [ ] **Campanha a executar.** `ufes_20_sementes_180s_20261109`: configuração `r03_c374`
  selecionada pelo irace, **180 segundos de busca por execução**, **10 instâncias reais da
  UFES** e **20 sementes por instância** (20261201 a 20261220). São **200 execuções**, cerca de
  10 horas só de busca (200 x 180 s), mais construção e avaliação. O único critério automático
  de parada é o tempo; o valor **740** serve exclusivamente para calcular o resfriamento.

- Motivo da campanha nova: em 09/11/2026 o `LabGrad2` passou de 30 para 40 lugares nas quatro
  VIX novas (ver [CHANGELOG](CHANGELOG.md)). Existe uma única versão das instâncias, aprovada por
  hash em `config/ufes/protocolo.toml`; as iniciais e campanhas anteriores usaram a versão de
  30 lugares e não entram em comparações com a versão atual.
- Máquina: BRISINGR, `.venv` da raiz, Python 3.11.9.
- Iniciais: conjunto novo `iniciais_ufes_20261109`, construtivo com semente 42, para as dez
  instâncias (quatro de treino e seis de avaliação). A Toy-UFES não integra o lote.

## Comandos (PowerShell)

Executar na ordem, numa janela dedicada, sem outras cargas pesadas na máquina. Não alterar
código, dados ou dependências durante a campanha.

```powershell
# 0. Pasta do projeto e ambiente
Set-Location "C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario"
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"

# 1. Revisão limpa e commitada nos caminhos experimentais (saída vazia)
git status --short -- timetable scripts tuning/irace config data/instances requirements-lock.txt pyproject.toml

# 2. Testes das instâncias e do lote
.\.venv\Scripts\python.exe -m pytest -q tests/ufes tests/experiments/test_lote_ufes.py
if ($LASTEXITCODE -ne 0) { throw "Testes falharam" }

# 3. Iniciais novas (construtivo, semente 42), preservadas
$instancias = "ALG_20232","ALG_20241","VIX_20232","VIX_20241","ALG_20261","ALG_20262","VIX_20251","VIX_20252","VIX_20261","VIX_20262"
$argsInstancias = $instancias | ForEach-Object { "--instancia"; "data/instances/ufes/$_.txt" }
.\.venv\Scripts\python.exe -m timetable.cli --etapa construir --seed 42 --preservar iniciais_ufes_20261109 @argsInstancias
if ($LASTEXITCODE -ne 0) { throw "Construção falhou" }
$iniciais = "outputs/ufes/solucoes_construtivas/campanhas/iniciais_ufes_20261109/construtivos"

# 4. Conferência somente leitura: lista as 10 instâncias com inicial factível e FO inicial
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --conferir --dir-iniciais $iniciais

# 5. Congela o plano (sem busca) e executa; o mesmo --executar retoma após interrupção
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --preparar ufes_20_sementes_180s_20261109 --dir-iniciais $iniciais
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --executar ufes_20_sementes_180s_20261109

# 6. Resumo (CSV/JSON) a qualquer momento, sem executar buscas
.\.venv\Scripts\python.exe scripts/experimentos/executar_alns_ufes.py --resumir ufes_20_sementes_180s_20261109
```

Uma retomada pula somente execuções completas do mesmo plano. Tentativas interrompidas são
preservadas e refeitas desde a inicial, com a mesma semente e outro identificador. Atingir
180 s é conclusão normal. O prazo é cooperativo: operações em andamento podem causar uma
pequena ultrapassagem.

## Coluna Manual (grades publicadas pela UFES)

Independente da campanha; pode rodar antes ou depois dela.

```powershell
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py
git add outputs/ufes/referencia_ufes
git commit -m "Recalcula a FO das grades UFES no ambiente Windows"
```

## Resultados anteriores

`outputs/ufes/alns/campanhas/ufes_20_sementes_1480/` (por iterações) e
`outputs/ufes/alns/campanhas/ufes_20_sementes_180s/` (parcial) usaram a versão das VIX com
`LabGrad2` de 30 lugares. Permanecem como registro; não alterar seus planos, manifestos ou
registros. Neste checkout a retomada delas é recusada por entrada alterada, e seus resultados
não contam como execuções do lote atual. A leitura exige o checkout da revisão declarada no
plano antigo, conforme o guia de execução.

O lote registra plano, sementes, parâmetros, revisão, ambiente, histórico da FO, tempo de
cada melhoria e motivo de parada. As saídas incluem `execucoes.csv`, `eventos_fo.csv` e
`resumo.json`/`resumo.csv`. O artigo precisa ser atualizado a partir dos resultados reais;
não é atualizado automaticamente.

Referências: [experimentos](docs/EXPERIMENTOS.md) e
[execução no Windows](docs/EXECUCAO_WINDOWS.md).
