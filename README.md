# Tabela-horário universitária — COMP-UFES

> **Pesos unificados — 08/09/2026:** todas as execuções, inclusive Toy, usam
> `config/pesos_soft.toml`: sala=5, horário=5, janelas=50, compactação=100,
> optativas=100 e sobrecarga=1000. Os TXT/CTT contêm registros informativos.
> Perfil ausente/incompleto/duplicado/inválido é erro. Iniciais da política
> anterior não são reutilizáveis; o diretório atual é
> `outputs/campanhas/iniciais_producao_20260909/construtivos`.
> Ver [migração e pendências](docs/PESOS_UNIFICADOS_20260908.md).

Projeto de dissertação com construção de soluções e ALNS com seleção reativa.
A produção utiliza apenas o ALNS proposto. Tabu, busca local, Ruin & Recreate e
ALNS-SBPO estão preservados em [legacy/solvers](legacy/solvers).

## Instalar no Windows

Python 3.11.9 é a versão do experimento, e o pacote declara `requires-python`
>=3.11 desde 09/09/2026. Medido: a trajetória do ALNS não é invariante entre
3.10 e 3.11 (Toy, semente 42, 740 iterações, FO final 35 contra 25), então a
versão do interpretador faz parte do contrato de reprodutibilidade, junto com
`PYTHONHASHSEED=0`. Instale sempre do `requirements-lock.txt`, nunca do
`requirements.txt`, que lista só as diretas com `>=`.

```powershell
# `py -3.11` nao funciona nesta maquina: o 3.11.9 e o build da Microsoft Store e
# a Store nao registra o launcher. Resolva pelo caminho.
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
```

Em outra máquina, ou para recriar a `.venv` do zero, veja
[como descobrir o interpretador e o passo a passo](docs/EXECUCAO_WINDOWS.md#instalação).

## Executar

Por padrão, a CLI faz um **teste com saída substituível** em `outputs/testes/`.
Repetições não criam pastas por data. Para conservar uma execução, use
`--preservar NOME`; para pilotos, use `--nome NOME`. O piloto de 120 avaliações
já existente continua preservado. [Política e comandos](docs/ARMAZENAMENTO_RESULTADOS.md).

No ambiente Python do projeto, a partir da raiz:

```powershell
# 1. Executar os quatro construtivos uma vez e salvar o melhor por instância
python -m timetable.cli --etapa construir --seed 42

# 2. Rodar somente o ALNS, carregando o melhor construtivo já salvo
python -m timetable.cli --etapa alns --seed 42

# Nova semente ALNS reutiliza a MESMA inicial; não refaz os construtivos
python -m timetable.cli --etapa alns --seed 43
```

Para uma instância e uma rodada curta:
```powershell
python -m timetable.cli data/instances/toy_UFES.ctt --etapa construir
python -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --iters 30
```

A configuração padrão é [config/experimento.toml](config/experimento.toml).
Use `--config` para outro TOML. O ALNS não executa construtivos como fallback:
se faltar uma inicial, execute a primeira etapa. `--construtivos` e `--elite`
controlam a construção; `--solucao-inicial` permite indicar um JSON para uma
instância e `--dir-construtivos` altera o diretório das iniciais.

Para reproduzir este experimento, use as versões do lock. O extra `[dev]` no
pyproject descreve as dependências de desenvolvimento sem congelar suas versões.
Fixe `PYTHONHASHSEED` antes de iniciar o Python.

## Arquivos de saída

As iniciais citáveis e seus manifestos são versionados para uso entre computadores.
Consulte [construtivos descartáveis e citáveis](docs/INICIAIS_CITAVEIS.md).

A raiz de `outputs` está organizada por finalidade. Consulte o
[índice da migração](docs/MIGRACAO_OUTPUTS_20260910.md) para localizar resultados
antigos, iniciais e históricos compactados; não é necessário refazer os experimentos.

Para novas campanhas de orçamento ou estudo fatorial, use `--fechar` nos scripts
`estudo_reprodutivel.py` e `sensibilidade_operadores.py`. Ao terminar, as rodadas
são revalidadas, reunidas em `outputs/arquivo/<campanha>.zip` e resumidas em
`outputs/results/<campanha>/resumo.csv`. Os originais vão para `to_delete/campanhas`,
sem exclusão definitiva. Repetir o fechamento não cria cópias extras.
Veja [comandos, retenção e limites](docs/FECHAMENTO_CAMPANHAS.md).

- `outputs/testes/construtivo/atual/iniciais/<instância>/melhor.json`: última construção
  de teste. A construção padrão não altera as iniciais científicas.
- `outputs/testes/alns/atual/resultados/<instância>/ultimo.json`: último teste ALNS.
- `outputs/campanhas/<nome>/resultados/`: registros CLI com `--preservar NOME`.
  Os scripts científicos continuam preservando cada rodada e seu formato canônico.

O registro contém `antes`, `depois`, `comparacao`, configuração efetiva e
trajetória. A comparação informa FO, redução por componente, penalidades puras,
aulas que mudaram de período/sala/professor e ocorrências resolvidas ou novas.
Os detalhes completos ficam nos dois estados. Não se produzem TXT ou planilhas
paralelas no runner. A solução final é sempre a mesma usada em todas as
avaliações do registro.

O arquivo inicial é revalidado ao carregar; alterações na instância, pesos,
variante ou código de construção/FO/validação exigem nova construção.
O ALNS pode explorar soluções parciais, mas preserva a melhor admissível.
Se não encontrar uma, o registro declara `sem_solucao_admissivel`; não se deve
interpretar uma FO baixa de solução parcial como ganho de qualidade viável.

## Orçamento e estudos

Mantidos 740 passos e teto de segurança de 1500 segundos como referência.
Um orçamento maior precisa justificar ganho nas curvas de convergência.
O perfil opcional abaixo permite testar 1500 passos com teto de 3600 segundos:

```powershell
python -m timetable.cli --config config/avaliacao_1500.toml --etapa alns
python scripts/avaliar_orcamentos.py --instancias data/instances/toy_UFES.ctt --orcamentos 740 1500 --sementes 42 43 44
```

O registro declara o orçamento realmente executado e eventuais cortes pelo teto.
Não confundir o teto com o orçamento científico em iterações.

O target runner do irace e os programas de confronto, estudo fatorial, SNR,
paralelismo e perfilamento carregam as iniciais salvas. Prepare previamente as
instâncias de treino e avaliação e não substitua as iniciais durante a campanha.

## Modelo e validade

Aulas atômicas são alocadas em período, recurso e professor elegível. Restrições
duras incluem completude, conflitos, indisponibilidades de disciplina, fixações,
tipo/capacidade do recurso e turnos dos vínculos obrigatórios.

A FO é a soma ponderada de seis componentes: estabilidade de sala, estabilidade
de horário, compactação curricular, períodos vagos entre aulas do professor, optativas por
turno e sobrecarga. A penalidade por aulas faltantes pertence à pontuação
transitória da busca, não à FO suave reportada.

Para entrar no projeto, ou passar o contexto para outra pessoa ou outra IA, o
atalho é [docs/HANDOFF_20260909.md](docs/HANDOFF_20260909.md): contrato de
reprodutibilidade, números medidos com procedência, armadilhas conhecidas do
repositório e o plano priorizado. É registro datado de 09/09/2026; o backlog
corrente é o [docs/PENDENCIAS.md](docs/PENDENCIAS.md).

As decisões de modelagem estão no
[capítulo de proposta](Artigo_Dissertacao/dissertacao_mestrado/capitulos/ch3-proposta.tex).
As correções e pendências estão em
[docs/ATUALIZACAO_20260908.md](docs/ATUALIZACAO_20260908.md).

**Pendências de dados mantidas:** recursos de CC_20262 e confirmação dos pesos e
demais informações das instâncias. O campo de dias mínimos continua como
metadado; não foi introduzida uma restrição nova sem decisão de modelagem.

## Testar

```powershell
# Gera o catálogo derivado exigido pela verificação documental em um clone novo
python scripts/gerar_planilha_parametros.py
python -m pytest -q
```

A suíte cobre os contraexemplos de validade, explosão, operadores, preservação da
incumbente e o fluxo completo salvar/carregar/ALNS/registro.
Os testes históricos de trajetória foram preservados em
`legacy/pipeline_20260907`; não são referências válidas para operadores corrigidos.

O README anterior está preservado em `legacy/pipeline_20260907/README_original.md`.
Documentos históricos em `docs` podem descrever o pipeline anterior; este README
e a nota de implementação acima definem o fluxo vigente.

## Progresso, interrupção e avaliação incremental

A CLI mostra a inicial e o progresso entre iterações. Ctrl+C durante o ALNS
restaura e grava a incumbente com `execucao_status="interrompida"` e motivo
`interrupcao`; o processo termina com código 130. A grade fica preservada, mas
não há retomada exata do estado interno. O teto de tempo é verificado entre
iterações e pode ser ultrapassado pela iteração em curso.

O cálculo incremental está ativo por padrão. Para uma comparação controlada,
use `avaliacao_incremental = false` em `[parametros.alns]` de um TOML separado.
Os testes comparam as seis penalidades e trajetórias com o modo completo.

## Estudos com fontes congeladas

Cada comando exige uma pasta nova; preserva fontes, dependências, iniciais,
comando, sementes, resultados individuais e resumo por instância. Os processos
de busca importam a cópia congelada, protegendo a campanha de edições posteriores.

```powershell
$env:PYTHONHASHSEED = "0"
python scripts/estudo_reprodutivel.py --modo perfil --instancias ALG_20232 VIX_20232 --saida outputs/campanhas/novo_perfil
python scripts/estudo_reprodutivel.py --modo orcamentos --saida outputs/campanhas/novo_estudo --workers 4
```

O padrão usa sementes 42–46, inicial de semente 42 e horizontes 200/740/1500.
Instâncias 2023/2 são treino; 2024/1 são teste. O resumo é descritivo por
instância, sem tratar sementes como novas instâncias independentes.

## Executar irace

Prepare as iniciais com o código atual antes de abrir uma nova campanha.
Não substitua arquivos de construção utilizados por uma campanha em andamento.

```powershell
python -m timetable.cli --etapa construir --seed 42
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto -Iters 2 -Parallel 2 -Check
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_proposto
```

R/irace são necessários apenas para a sintonia, não para executar o solver.
`config/transferencia_historica_137.toml` identifica uma elite histórica,
separada do padrão; sua existência não significa sintonia nova do modelo corrigido.

A validação Windows está em `.github/workflows/windows.yml`. Logs de testes e
estudos desta atualização estão descritos em `docs/ATUALIZACAO_20260908.md`.

O diretório das iniciais é definido por `[execucao].dir_construtivos` em
`config/experimento.toml` e compartilhado pelo target-runner do irace; hoje é
`outputs/construtivos/avaliacao_20260909`. Este README não repete o literal, para
não divergir do TOML. As pastas de iniciais de campanhas anteriores foram
mantidas intactas.

## Atualização: aulas fixas e estudo fatorial

Fixas sem sala explícita podem trocar de sala no ALNS, preservando período
e docente inicial. Salas explicitamente indicadas continuam obrigatórias.
Para esta versão, gere iniciais compatíveis em uma pasta nova e use
`--dir-construtivos`; preserve as pastas das campanhas anteriores.
Veja [regras, testes e comandos de estudo fatorial no treino](docs/ESTUDO_FATORIAL_E_AVALIACAO_20260909.md).
