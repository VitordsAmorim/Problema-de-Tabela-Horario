# Sintonia com irace — cenário de 10/09/2026

**Armazenamento:** `-Check` reutiliza `outputs/testes/irace_check/atual` (duas
iterações por padrão). `piloto_parametros.py --teste` reutiliza um ensaio Toy
curto; `--nome NOME` prepara um piloto preservado em `outputs/pilotos/NOME`.
Campanhas nomeadas usam `-Campanha NOME -Rodada N -Seed S`; nunca sobrescrevem
uma rodada. [Política completa](../../docs/ARMAZENAMENTO_RESULTADOS.md).

O cenário vigente é `alns_reativo_740`, com seleção reativa e dez parâmetros.
`alns_proposto` preserva os nove parâmetros anteriores. A descrição anterior foi
preservada em `legacy/irace_antes_20260910/tuning/irace/README.md`.

## Piloto preparado para o treino

Na raiz, em PowerShell, use o Python da venv pelo caminho:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --saida outputs/pilotos/irace_740_20260910 --preparar
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --executar outputs/pilotos/irace_740_20260910
```

Se a pasta já estiver preparada, execute somente o último comando. O preparador
recusa sobrescrever pastas. A configuração padrão faz **120 avaliações**:
referência do irace + 11 configurações sorteadas, cinco sementes (20260910 a
20260914), ALG_20232 e VIX_20232, 740 iterações, teto de 2400 s e seis processos.
Use `--parallel 4` ao preparar para reduzir concorrência. O limite de tempo é
verificado entre iterações; não é prazo rígido de parede.

O preparo valida e copia as iniciais de `execucao.dir_construtivos` do TOML de
produção, atualmente `outputs/campanhas/iniciais_producao_20260909/construtivos`. Copia fontes,
pesos, entradas e protocolo, grava hashes, plano, parâmetros efetivos e versões.
O executor verifica os hashes e roda o código copiado, sem reconstruir iniciais.
Python precisa ser 3.11.9, inclusive ao executar um plano já preparado.

Saídas na pasta escolhida:

- `plano.json`: configurações, sementes, orçamento, tarefas e hashes;
- `fontes/`: código, dados, pesos e iniciais congelados;
- `dependencias.txt`: versões instaladas;
- `logs/`: progresso e erros por execução;
- `outputs/execucoes/`: JSON canônico por configuração, instância e semente;
- `resumo.json`: FO, dispersão, componentes, tempos, factibilidade, remoções,
  candidatas incompletas e aceitação de pioras no último quinto da busca.

Os registros canônicos incluem soluções antes/depois, mudanças, trajetória e
estatísticas dos operadores. O resumo separa execuções completas das truncadas.
O comando `--executar` pula registros existentes; não sobrescreve uma rodada
incompleta. Se houver falhas, os logs devem ser examinados antes de nova campanha.
Não inicia testes temporais, racing ou escolha automática de elite.

```powershell
# Atualizar o resumo de resultados já salvos, sem executar ALNS
.\.venv\Scripts\python.exe tuning/irace/bin/piloto_parametros.py --resumir outputs/pilotos/irace_740_20260910
```

## Cenário e parâmetros

As fontes são `scenarios/alns_reativo_740/parameters.txt`, `default.txt` e
`protocolo.toml`. Não há parâmetros condicionais: as 10 declarações são exercitadas
conforme os operadores escolhidos. Piso de destruição fixo em 3; B=80–140 e
kappa=1–10 sintonizados; ruído de prioridade admite zero; piora inicial usa log.
Os wrappers não sobrescrevem B. O protocolo rejeita conflitos com valores fixos.

O cenário permite seis processos e 2400 avaliações de racing. São aproximadamente
240 avaliações por parâmetro por divisão aritmética, sem garantia de suficiência
ou distribuição uniforme. Não usar a regra de 200 por parâmetro como certificação.
Friedman, mu=20 e firstTest=10 permanecem; o mínimo de orçamento deve ser conferido
pela versão instalada ao preparar um piloto de racing.

## Depois da análise do piloto

Os passos de ajustar limites, escolher elites e avaliar generalização ficam para
quando o piloto terminar. O cenário novo não consulta automaticamente o teste.
O conjunto temporal continua ALG_20241 e VIX_20241; não usar seus resultados para
escolher parâmetros ou limites. As cinco sementes do piloto não são teste final.

```powershell
# Somente verificação do encanamento R/irace, sem campanha de racing
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 2 -Parallel 2 -Check

# Campanha de racing, SOMENTE depois da análise do piloto
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740 -Iters 740
```

Sem `-Iters`, o novo cenário usa 740; o cenário antigo usa 200. As execuções curtas
com `-Check` verificam integração, não qualidade nem adaptação reativa.
O launcher registra Python/R/irace e congela pesos. Antes do racing definitivo,
congelar também todo o código e as iniciais e não retomar campanhas de outro modelo.

A referência `default.txt` usa rho=0,0476; não é o mesmo cronograma do padrão de
produção beta=0,97/Tmin=0,05. Incluir o padrão entre candidatos não garante que o
vencedor supere esse padrão fora da amostra. Preservar ambas as referências no
confronto final. [Fundamentação](../../docs/AVALIACAO_PARAMETROS_IRACE_20260910.md).
