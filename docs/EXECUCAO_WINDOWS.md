# Configuração e execução no Windows, revisado em 09/09/2026

> **Atualização de 08/09/2026:** o arquivo obrigatório `config/pesos_soft.toml`
> governa a ponderação de todas as instâncias, inclusive Toy. Os pesos das
> instâncias são informativos. Use iniciais novas, geradas depois da unificação;
> o diretório vigente é o de `[execucao].dir_construtivos` em
> `config/experimento.toml`. Campanhas irace novas congelam
> o perfil e verificam seu hash; fontes/dados/iniciais ainda não devem ser
> modificados no checkout do irace em execução.
> [Detalhes](PESOS_UNIFICADOS_20260908.md).

## Avaliação manual em Excel

Na raiz, com a `.venv` ativa, o bloco abaixo prepara os quatro construtivos
e executa uma rodada ALNS por instância configurada. Cria somente um Excel
da solução final por instância, com abas Salas, Curriculos, Professores e
Análise FO. Os JSONs continuam sendo os registros canônicos da execução.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
python -m timetable.cli --etapa construir --seed 42

if ($LASTEXITCODE -eq 0) {
    python -m timetable.cli --etapa alns --seed 42 --iters 740 --excel
    if ($LASTEXITCODE -eq 0) { Invoke-Item "outputs/testes/alns/atual/excel" }
}
```

O bloco reutiliza as áreas de teste; para preservar uma avaliação, use
`--preservar NOME`. Veja [armazenamento por finalidade](ARMAZENAMENTO_RESULTADOS.md).
`--dir-excel` só é aceito em `--etapa alns`. Uma planilha existente no destino
é rejeitada antes de iniciar a busca. A planilha representa a mesma solução
`depois` do JSON e é revalidada antes de exportar. Caso a execução seja
interrompida e exista uma melhor solução factível, a análise identifica a
interrupção. Não é um editor que recalcula automaticamente a FO ao mover aulas.

Ambiente validado por instalação nova: **CPython 3.11.9**, Windows, dependências
congeladas em `requirements-lock.txt`. O pacote declara `requires-python` >=3.11
desde 09/09/2026, e a reprodução deste experimento usa 3.11.9. O relatório de 07/09 foi preservado em
`legacy/documentos_antes_20260908/docs/EXECUCAO_WINDOWS.md`.

## Instalação

No PowerShell, na raiz de um checkout completo. **Não use `py -3.11`**: medido em
09/09/2026, o launcher `py` não existe na máquina do experimento, porque o
CPython 3.11.9 dali é o build da Microsoft Store e a Store não registra o
launcher. Resolva o interpretador pelo caminho, o que também deixa explícito qual
build está sendo usado.

```powershell
# Interpretador do experimento nesta máquina (CPython 3.11.9 da Microsoft Store).
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 -V                       # esperado: Python 3.11.9

& $py311 -m venv .venv            # se falhar, tente: & $py311 -m venv --copies .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
```

Em outra máquina, descubra o 3.11 antes: `Get-Command python, python3, py -All`,
mais o registro em `HKLM:\SOFTWARE\Python\PythonCore` e
`HKCU:\SOFTWARE\Python\PythonCore`, mais os caminhos usuais
(`$env:LOCALAPPDATA\Programs\Python\Python311`, `$env:ProgramFiles\Python311`)
e a pasta `PythonSoftwareFoundation.Python.3.11_*` em
`$env:LOCALAPPDATA\Microsoft\WindowsApps`. Qualquer build de **3.11.9** serve: o
runbook de 09/09 mostrou que 3.11.9 no Windows e 3.11.15 no Linux produzem a
mesma trajetória bit a bit, então o fornecedor do build não muda resultado. O que
muda é a versão menor, ver a subseção seguinte.

Não use o python do `miniconda3` para criar esta `.venv`, mesmo quando a versão
bater: amarra o ambiente do experimento à instalação do conda e o
`requirements-lock.txt` foi resolvido sobre CPython puro. É uma variável a mais
para explicar sem ganho nenhum.

Chamar `.\.venv\Scripts\python.exe` direto, em vez de ativar, é deliberado:
não depende da política de execução do PowerShell e deixa registrado no histórico
do terminal qual interpretador rodou.

Os lançadores do projeto não dependem do `py`. O `tuning/irace/bin/run_irace.ps1`
resolve `.venv\Scripts\python.exe` e cai para `python` se não achar (linhas 124
e 125), o `target-runner.bat` usa `TT_PYTHON` com default `python`, e o CI usa
`actions/setup-python` com 3.11.9.

Se a ativação for bloqueada pela política do PowerShell, use
`.\.venv\Scripts\python.exe` diretamente. `pyproject.toml` declara dependências e
o lock fixa também as transitivas. O wheel isolado não inclui configurações e
instâncias; mantenha o checkout completo.

**Instale sempre do `requirements-lock.txt`, nunca do `requirements.txt`.** O
`requirements.txt` lista só as sete diretas com `>=` e existe por compatibilidade;
instalar por ele resolve versões novas e desfaz o congelamento do experimento.

### Recriar a `.venv` do zero

Feito em 09/09/2026, para tirar da `.venv` os 38 pacotes que estavam além do lock,
27 deles da árvore do `streamlit 1.57.0`, resíduo da interface web aposentada.
Como `config_snapshot` grava `importlib.metadata.distributions()` sem filtro, esses
pacotes entravam no campo `dependencias` de todo registro de execução.

```powershell
# 0. Descubra quem esta segurando arquivos da .venv. Executavel em uso nao pode
#    ser apagado no Windows: o `Remove-Item` falha em python.exe e ruff.exe com
#    "acesso negado", que e arquivo em uso, nao permissao. Ocorreu em 09/09/2026.
Get-Process | Where-Object { $_.Path -like "*Problema-de-Tabela-Horario\.venv\*" } |
    Select-Object Id, ProcessName, Path

# 1. Antes de matar, veja o que sao. Se a linha de comando citar timetable.cli,
#    estudo_reprodutivel, sensibilidade_operadores ou pytest, e experimento
#    rodando: espere. Se citar pylance, vscode, language_server, debugpy ou
#    ipykernel, e ferramenta de editor e pode ir.
Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='ruff.exe'" |
    Select-Object ProcessId, CommandLine | Format-List

# 2. Feche o VS Code ou Cursor por completo. Nao basta desativar a venv: as
#    extensoes Python e Ruff mantem python.exe e ruff.exe abertos, e com o editor
#    aberto os processos voltam em segundos. Depois abra uma janela NOVA do
#    PowerShell, que nunca ativou a venv, e confirme que a lista saiu vazia.

# 3. Remova a .venv antiga.
Remove-Item -Recurse -Force .venv
Test-Path .venv                    # esperado: False

# 4. Recrie e instale, nesta ordem. Sem `py`, ver a secao Instalacao.
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .

# 3. Confira. A versao tem de sair 3.11.9 e o pip check, silencioso.
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check

# 4. Confira que nao sobrou nada fora do lock. O esperado e listar apenas
#    `timetable`, e nada mais (pip e setuptools nao aparecem no freeze).
$lock = Get-Content requirements-lock.txt |
    Where-Object { $_ -and -not $_.StartsWith('#') } |
    ForEach-Object { ($_ -split '==')[0].Trim().ToLower().Replace('_','-') }
.\.venv\Scripts\python.exe -m pip freeze |
    ForEach-Object { ($_ -split '==|@')[0].Trim().ToLower().Replace('_','-') } |
    Where-Object { $lock -notcontains $_ }
```

Depois de recriar, o campo `dependencias` do snapshot passa a ter 39 entradas:
as 36 do lock mais `timetable`, `pip` e `setuptools`. Se aparecer qualquer outra,
alguma coisa foi instalada na `.venv` do experimento por engano.

Executado em 09/09/2026 e conferido no registro
`outputs/referencias/execucoes_ate_20260910/toy_UFES/20260909_150959_558926_seed42.json`:
`dependencias` com **39** entradas, `dependencias_fora_do_lock` **vazio**,
`streamlit` ausente, `timetable_instalado = true`, `em_virtualenv = true`,
`lock_n_pacotes = 36`, `lock_sha256 = 36cc1112…`, e `pip check` silencioso.
Nenhum aviso `[config_snapshot]` foi emitido, que é o sinal de que o ambiente
corresponde ao lock. Antes da recriação eram 74 entradas, com 38 fora do lock.

Uma pegadinha do `pip freeze` nessa conferência: a instalação editável aparece
como `-e git+ssh://git@…#egg=timetable`, e um filtro que separe o nome em `@`
devolve `-e git+ssh://git` em vez de `timetable`. Prefira
`pip list --format=json`, que dá o nome limpo.

### A versão do interpretador faz parte do contrato de reprodutibilidade

`PYTHONHASHSEED=0` não basta. Medido em 09/09/2026 na Toy, semente 42, 740
iterações, mesmo commit `f7148ea` e mesma inicial:

| Interpretador | FO final | Aulas alteradas |
|---|---|---|
| CPython 3.11.9 (Windows) e 3.11.15 (Linux) | 35 | 12 |
| CPython 3.10.12 (Linux) | 25 | 13 |

Os quatro construtivos dão FO idêntica nos três casos (1530, 2620, 350, 840),
logo a divergência está dentro do ALNS e não na construção. Duas execuções em
3.10, em commits diferentes (`f7148ea` e `cd65713`), concordam entre si e
discordam de 3.11, o que aponta para a versão do interpretador, não para o
código. A causa não foi isolada: a máquina onde a medição em 3.10 foi feita não
tem 3.11 disponível.

Consequência prática: não misture registros de 3.10 e 3.11 na mesma análise.
Por isso o `pyproject.toml` passou a declarar `requires-python = ">=3.11"` em
09/09/2026, e `tomli` saiu das dependências: em 3.11 o leitor de TOML é o
`tomllib` da stdlib. Os fallbacks `tomllib -> tomli` que ainda existem em seis
arquivos viraram ramo morto e serão retirados na limpeza P4, não agora, porque
editar `timetable/**/*.py` muda o `fontes_digest` gravado nos registros.

Efeito colateral esperado: as cinco falhas de `tests/test_fechamento_campanha.py`
que aparecem em Python 3.10 desaparecem em 3.11. Elas vinham do `-I` do
subprocesso de reavaliação congelada, que corta o user site-packages e deixava o
`tomli` fora do alcance.

## Entrada e execução

Entrada principal: `timetable/cli.py:main`, também registrada no comando
`timetable`. Configuração padrão: `config/experimento.toml`; formato de entrada
COMP-UFES em `.txt` ou `.ctt`, com disciplinas, recursos, currículos, turnos,
fixações, indisponibilidades de disciplina e pesos. `toy_UFES.ctt` tem 16 aulas.

```powershell
python -m timetable.cli --help
python -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42
python -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42
```

Sem o caminho da Toy, a CLI usa as cinco instâncias da configuração. A etapa
`construir` executa os quatro construtivos uma vez e salva o melhor. A etapa
`alns` carrega essa inicial, sem reconstrução implícita. Ausência ou incompatibilidade
da inicial exige nova preparação. Use `--dir-construtivos` para separar campanhas.

Produção: seleção reativa, **740 iterações**, teto de segurança de 1500 s.
A configuração `config/avaliacao_1500.toml` permite a avaliação ampliada.
O teto é verificado entre iterações e pode ser ultrapassado pela iteração em curso.

## Saídas e interrupção

- `<dir-construtivos>/<instância>/melhor.json`: inicial, resumos dos quatro
  métodos, tempos, semente e assinaturas. O diretório vigente é o de
  `[execucao].dir_construtivos` em `config/experimento.toml`, hoje
  `outputs/construtivos/avaliacao_20260909`; `--dir-construtivos` recusa iniciais existentes.
  Não sobrescreva o diretório durante uma campanha.
- `outputs/results/execucoes/<instância>/<run_id>.json`: um registro por rodada ALNS com
  inicial/final, seis penalidades brutas e ponderadas, violações duras, mudanças
  nas aulas, ocorrências resolvidas/novas, configuração e trajetória.

A CLI informa o resultado de cada construtivo e o progresso entre iterações do
ALNS. Ctrl+C dentro da busca restaura e salva a incumbente, marca a execução
como interrompida e encerra com código 130. Não permite retomada exata do estado
interno. Busca Local independente e Busca Tabu não são executadas.

## Testes e evidências

```powershell
python scripts/gerar_planilha_parametros.py
python -m pytest -q
```

O primeiro comando gera o catálogo derivado necessário ao teste documental.
Em um clone novo esse arquivo não existe, pois a planilha é uma saída gerada.

A suíte tem **353 testes coletados** (`pytest --collect-only -q`, commit
`cd65713`, 09/09/2026). **Não existe mais nenhum `xfail`**; o da VIX_20262 deixou
de existir quando a instância recebeu recursos, em 08/09.

Três testes de `tests/test_irace_windows.py` têm `skipif(sys.platform != "win32")`,
então em Linux ficam 350 mais 3 skip. No Windows dois deles rodam e **um continua
em skip**, porque exige `pwsh.exe`, o PowerShell 7, que não está instalado nesta
máquina; o PowerShell 5.1 que vem com o Windows não atende. Instalar o
PowerShell 7 é o que faz esse teste rodar. Portanto o máximo alcançável aqui hoje
é **352 aprovados e 1 skip**.

Medido em 09/09/2026, na `.venv` recriada do lock com CPython 3.11.9, commit
`cd65713`: **352 aprovados e 1 skip, em 77,3 s.** A rodada anterior, antes da
correção descrita a seguir, deu 351 aprovados, 1 falha e 1 skip em 73,1 s.

A falha era do verificador documental, não do solver:
`scripts/gerar_planilha_parametros.py` havia gerado a ficha de parâmetros de
09/09 e a de 08/09 continuava em `docs/`, e o verificador recusa duas fichas
convivendo, que é o defeito que ele existe para impedir. Corrigido movendo a
antiga para `docs/historico/`. As duas eram idênticas em conteúdo, com o mesmo
espaço de 9 sintonizados e 51 no dicionário; a comparação está registrada em
[docs/historico/README.md](historico/README.md). **Ao regerar a ficha, mova a
anterior na mesma sessão**, ou a suíte falha na próxima execução.

Nesta rodada as **cinco falhas de `tests/test_fechamento_campanha.py`
desapareceram**, como previsto: elas só ocorrem em Python 3.10, onde o `-I` do
subprocesso de reavaliação congelada deixa o `tomli` fora de alcance. É a
confirmação prática da decisão de estreitar `requires-python` para `>=3.11`.

Registros anteriores, para comparação: `outputs/validacao_fechamento_20260909/junit.xml`
traz 334 testes, zero falhas e zero skip às 11:30 de 09/09, antes do commit
`cd65713`; e `outputs/validacao_20260908/junit.xml` traz os 234 de 08/09, que é o
número que este arquivo declarava como corrente até 09/09.

A Toy com semente 42 e 740 iterações produz **FO 350 → 35**, zero violações
duras e **12 aulas alteradas**. Os quatro construtivos dão 1530
(`guloso_restricao_mrv_lcv`), 2620 (`aleatorio`), 350 (`fo_gulosa_cpp`,
escolhido) e 840 (`fo_elite`).

Medido em 09/09/2026 na `.venv` recriada, CPython 3.11.9, commit `cd65713`,
`fontes_digest` `fc6f0faf`, perfil de pesos `config/pesos_soft.toml`
(sha256 `239a6a00`). Registro:
`outputs/referencias/execucoes_ate_20260910/toy_UFES/20260909_150959_558926_seed42.json`.

A FO final de 35 é **toda** de `estabilidade_horario`: penalidade 7 vezes peso 5,
com as outras cinco componentes em zero. Por curso: ArcTec 2, TecCos 2, Geotec 1,
Prog 1, SceCosC 1. As 16 aulas ficam alocadas.

O par **6 → 5** que este arquivo trazia até 09/09 é do perfil de pesos anterior a
08/09 e não vale mais.

O commit `cd65713` preserva a trajetória do `f7148ea`, verificado de duas formas
em 09/09: comparando dois registros gerados no mesmo interpretador, as 14 séries
da trajetória, a solução final e a avaliação final saíram idênticas, e `cd65713`
só acrescentou a série `pontuacao_candidata`; e a rodada acima, no Windows em
3.11.9, reproduziu exatamente a FO 35 e as 12 aulas alteradas medidas em
`f7148ea`. A afirmação de que a otimização de avaliações preservou trajetórias
está confirmada.

A avaliação incremental também foi confrontada com a completa nas instâncias
reais; veja [resultados e comandos](ATUALIZACAO_20260908.md).

## irace

R 4.6.1 e irace 4.4.3 foram verificados nesta máquina. O lançador usa
`Rscript.exe` e `target-runner.bat`; os processos Python utilizam as iniciais salvas.

```powershell
# Verificação curta, executada com sucesso nesta atualização
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 2 -Parallel 2 -Check

# Campanha futura alinhada ao horizonte de produção
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 740
```

Sem `-Iters`, o padrão histórico ainda é 200; isso exige revalidar a transferência
para 740. O check não é uma campanha completa de sintonia. Veja o
[guia do irace](../tuning/irace/README.md) para parâmetros, extração e logs.

## Atualização: aulas fixas e estudo fatorial

**09/09/2026 — fechamento de campanhas:** os scripts de estudo e estudo fatorial aceitam
`--fechar`. O comando independente `python scripts/fechar_campanha.py <campanha>
--mover-originais` verifica uma campanha do protocolo novo, produz um ZIP e um CSV
consolidado e move os originais para `to_delete/campanhas`. Não apaga dados nem altera
algoritmos. O estudo fatorial só gera os CSVs intermediários com `--exportar-csv`.
Veja [guia de fechamento](FECHAMENTO_CAMPANHAS.md), inclusive as limitações para
campanhas antigas e irace.

Fixas sem sala explícita podem trocar de sala no ALNS, preservando período
e docente inicial. Salas explicitamente indicadas continuam obrigatórias.
Gere iniciais compatíveis em uma pasta nova e use `--dir-construtivos`;
preserve as pastas das campanhas anteriores. A política, os testes e os comandos
ficam nos documentos específicos, não repetidos aqui:
[aulas fixas e ablação](FIXAS_E_ABLACAO_20260908.md) e
[estudo fatorial e avaliação](ESTUDO_FATORIAL_E_AVALIACAO_20260909.md).
