# Sintonia com irace — fluxo vigente em 08/09/2026

> **08/09/2026 — perfil de pesos obrigatório:** os launchers congelam
> `config/pesos_soft.toml` em cada campanha (`pesos_soft.toml` e `pesos_soft.json`).
> O target usa essa cópia e rejeita alterações no hash durante a corrida.
> Retomadas exigem o mesmo perfil; campanhas antigas sem perfil congelado não
> podem ser retomadas pelo launcher novo. Preserve o checkout antigo para elas.
> O congelamento é dos pesos; mantenha também fontes, instâncias e iniciais
> inalteradas no computador que executa o irace. Gere novas iniciais para a
> política unificada. Não misture os resultados com as antigas ponderações VIX.

O cenário de produção é `alns_proposto`, com seleção reativa e nove parâmetros.
Tabu e ALNS-SBPO não integram a execução. O README anterior foi preservado em
`legacy/documentos_antes_20260908/tuning/irace/README.md`.

## Preparar no Windows

Ambiente validado: Python 3.11.9, R 4.6.1 e irace 4.4.3.
Na raiz do projeto, com o ambiente virtual ativo:

```powershell
python -m pip install -r requirements-lock.txt
python -m pip install --no-deps -e .
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
python -m timetable.cli --etapa construir --seed 42
```

O R precisa ter o pacote irace instalado. O lançador localiza `Rscript.exe` no
PATH ou na instalação usual de R. Para instalar o pacote em uma biblioteca R
já configurada: `Rscript -e "install.packages('irace', repos='https://cloud.r-project.org')"`.

A construção executa quatro métodos uma vez por instância e grava o melhor.
CLI e target-runner consultam `execucao.dir_construtivos` em
`config/experimento.toml`, atualmente `outputs/construtivos_20260908`.
Não substitua essas iniciais nem edite código durante uma campanha.
A inicial ausente ou incompatível causa erro; o target não reconstrói a grade.

## Verificar e executar

```powershell
# Verificação curta do encanamento, com três avaliações reais
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 2 -Parallel 2 -Check

# Campanha destinada ao horizonte de produção
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 740

# Exploração mais curta; exige revalidar as elites em 740 iterações
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 200
```

Sem `-Iters`, o lançador mantém o padrão histórico de 200 iterações. O teto de
segurança padrão é 2400 segundos por avaliação, ajustável por `-TempoMaxS`.
O período reativo é 100; uma campanha com 200 passos tem somente uma atualização
que influencia escolhas posteriores. Não tratar 200 e 740 como equivalentes.

`parallel` e `maxExperiments` vêm do `scenario.txt`, salvo opções explícitas
`-Parallel` e `-MaxExperiments`. O cenário atual permite seis processos e 2400
avaliações, o que pode exigir muitas horas. São aproximadamente 267 avaliações por parâmetro
por divisão aritmética, não uma alocação uniforme do racing. Não há parâmetros
condicionais: as 9 declarações são exercitadas. `-Check` não executa essa campanha.
O check de 08/09/2026 terminou com `Check successful`; veja
`outputs/validacao_20260908/irace_check.log`.

## Integração e saídas

`run_irace.ps1` → R/irace → `target-runner.bat` → `target_runner.py` → inicial
salva → `SOLVERS["alns_proposto"]`. O alvo imprime somente `<custo> <tempo_s>`.
Erros retornam código diferente de zero e diagnóstico; não se mascaram exceções
como resultados ruins. O lançador preserva o log completo, inclusive erros dos
processos paralelos. O progresso da CLI não contamina a saída numérica do alvo.

Uma avaliação não factível recebe `CUSTO_INVIAVEL=1e12`; para uma avaliação
factível, o custo usa a FO e a parcela externa por aulas ausentes. Como a
certificação completa exige todas as aulas, essa parcela é zero no caso factível.
Isso é uma convenção de custo finito, não uma prova de ordenação lexicográfica
para pesos arbitrariamente grandes.

Cada campanha cria `outputs/tuning/irace/alns_proposto/<data_hora_rotulo>/`,
com `irace.Rdata`, `irace.stdout.log` e manifesto de execução. Consulte também
os avisos de corte do orçamento gerados pelo target-runner.

```powershell
# Extrair e aplicar a elite de uma campanha concluída em um TOML separado
Rscript tuning/irace/bin/extrair_melhor.R outputs/tuning/irace/alns_proposto/PASTA/irace.Rdata outputs/tuning/irace/alns_proposto/PASTA/extraidas
python tuning/irace/aplicar_config.py outputs/tuning/irace/alns_proposto/PASTA/extraidas/melhores_configuracoes.csv --saida config/experimento_tuned_novo.toml --iters 740 --tempo-max-s 2400
```

Confira `python tuning/irace/aplicar_config.py --help` para as opções. Preserve
o TOML padrão até avaliar o resultado em sementes pareadas e instâncias de teste.
`-Recuperar CAMINHO` retoma uma campanha do irace; use somente o mesmo código,
entradas, iniciais e orçamento. Isso não retoma o estado interno de um ALNS
interrompido por Ctrl+C.

## Validade experimental

Treino: ALG_20232 e VIX_20232. Teste temporal: ALG_20241 e VIX_20241. As
repetições dos arquivos `instances/train.txt` e `test.txt` representam sementes,
não novas instâncias. Toy serve à regressão; CC_20262 e ALG_20261 continuam fora
por pendências já documentadas. Não alterar essa separação após observar resultados.

A elite 137 da campanha histórica foi reavaliada no solver corrigido, em
`outputs/transferencia_20260908`; isso não é uma nova sintonia. O estudo de
orçamentos está em `outputs/estudo_20260908`. Comandos, evidências e limitações:
[atualização do projeto](../../docs/ATUALIZACAO_20260908.md).
