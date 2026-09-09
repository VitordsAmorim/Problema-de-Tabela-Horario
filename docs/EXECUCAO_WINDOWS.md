# Configuração e execução no Windows — 08/09/2026

> **Atualização de 08/09/2026:** o arquivo obrigatório `config/pesos_soft.toml`
> governa a ponderação de todas as instâncias, inclusive Toy. Os pesos das
> instâncias são informativos. Use novas iniciais em
> `outputs/construtivos_pesos_unificados_20260908`. Campanhas irace novas congelam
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
$pasta = "outputs/avaliacao_manual_$(Get-Date -Format yyyyMMdd_HHmmss)"

python -m timetable.cli --etapa construir --seed 42 --construtivos guloso_restricao_mrv_lcv,aleatorio,fo_gulosa_cpp,fo_elite --dir-construtivos "$pasta/iniciais"

if ($LASTEXITCODE -eq 0) {
    python -m timetable.cli --etapa alns --seed 42 --iters 740 --dir-construtivos "$pasta/iniciais" --dir-excel "$pasta/excel"
    if ($LASTEXITCODE -eq 0) { Invoke-Item "$pasta/excel" }
}
```

`--dir-excel` só é aceito em `--etapa alns`. Uma planilha existente no destino
é rejeitada antes de iniciar a busca. A planilha representa a mesma solução
`depois` do JSON e é revalidada antes de exportar. Caso a execução seja
interrompida e exista uma melhor solução factível, a análise identifica a
interrupção. Não é um editor que recalcula automaticamente a FO ao mover aulas.

Ambiente validado por instalação nova: **CPython 3.11.9**, Windows, dependências
congeladas em `requirements-lock.txt`. O pacote declara Python >=3.10, mas a
reprodução deste experimento usa 3.11.9. O relatório de 07/09 foi preservado em
`legacy/documentos_antes_20260908/docs/EXECUCAO_WINDOWS.md`.

## Instalação

No PowerShell, na raiz de um checkout completo:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
python --version
python -m pip check
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
```

Não é necessário recriar uma `.venv` funcional. Se a ativação for bloqueada pela
política do PowerShell, use `.\.venv\Scripts\python.exe` diretamente.
`pyproject.toml` declara dependências e o lock fixa também as transitivas. O
wheel isolado não inclui configurações e instâncias; mantenha o checkout completo.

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

- `outputs/construtivos_20260908/<instância>/melhor.json`: inicial, resumos dos
  quatro métodos, tempos, semente e assinaturas. Não sobrescreva durante uma campanha.
- `outputs/execucoes/<instância>/<run_id>.json`: um registro por rodada ALNS com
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
A suíte final no ambiente limpo terminou com **234 aprovados e 1 xfail**.
O xfail é a instância VIX_20262 sem recursos, mantida fora por pendência institucional.
Log: `outputs/validacao_20260908/ambiente_limpo_final.log`.

A Toy com semente 42 e 740 iterações produziu **FO 6 → 5**, zero violações duras
e oito aulas alteradas. Estados e trajetória coincidiram com a linha de base
anterior. A avaliação incremental também foi confrontada com a completa nas
instâncias reais; veja [resultados e comandos](ATUALIZACAO_20260908.md).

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
algoritmos. A estudo fatorial só gera os CSVs intermediários com `--exportar-csv`.
Veja [guia de fechamento](FECHAMENTO_CAMPANHAS.md), inclusive as limitações para
campanhas antigas e irace.

Fixas sem sala explícita podem trocar de sala no ALNS, preservando período
e docente inicial. Salas explicitamente indicadas continuam obrigatórias.
Para esta versão, gere iniciais compatíveis em uma pasta nova e use
`--dir-construtivos`; preserve as pastas das campanhas anteriores.
Veja [regras, testes e comandos de estudo fatorial no treino](FIXAS_E_ABLACAO_20260908.md).
