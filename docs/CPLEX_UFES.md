# CPLEX para UFES

Implementação de 19/09/2026: MILP próprio, sem mudar os motores ALNS/BRKGA nem
as regras canônicas UFES. A extensão opcional resolve casos pequenos e valida suas
seis parcelas contra o avaliador Python. **Resolver a Toy completa e comparar desempenho
nas instâncias reais permanece pendente de um runtime acadêmico/comercial.**
Os limites da licença não justificam relaxar restrições, remover aulas ou alterar a FO.

## Ambiente e instalação

Usar a `.venv` da raiz com Python **3.11.9**, após instalar o lock principal:

```powershell
.\.venv\Scripts\python.exe -m pip install -r config/ufes/requirements-cplex-lock.txt
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
```

Versões verificadas: DOcplex 2.32.264, pacote cplex 22.1.2.1, runtime nativo
22.1.2.0. Essa diferença entre versão de distribuição e runtime é registrada.
O registro de ambiente conserva `cplex` e `docplex` como dependências fora do lock
principal e identifica suas versões e o hash do lock opcional. Uma distribuição fora
do principal só gera aviso quando sua versão não está coberta pelo lock opcional.
ALNS/BRKGA continuam executáveis sem essas dependências. A distribuição instalada
no desenvolvimento é Community e recusou modelos acima de 1.000 variáveis ou
1.000 restrições, erro 1016. Versão do pacote não identifica licença.
Consulte as [edições e acesso acadêmico IBM](https://www.ibm.com/products/ilog-cplex-optimization-studio/pricing)
e a [configuração oficial DOcplex](https://ibmdecisionoptimization.github.io/docplex-doc/getting_started.html)
para conectar o runtime licenciado à mesma `.venv`. Reinstalar o lock Community
após configurar o runtime completo pode substituir essa configuração.
O diagnóstico registra o runtime efetivamente carregado; importar `cplex` não prova
que a licença aceita a instância.

## Formulação exata

Cada aula atômica `a` tem um conjunto de candidatos admissíveis `D_a`, formado por
período, recurso e professor. Os domínios e `violacoes_hard` canônicos filtram
capacidade, tipo, indisponibilidades, elegibilidade e união dos turnos obrigatórios.
Se há aulas fixas, a referência validada preserva período e professor; sala explícita
permanece fixa, e sem sala explícita só o recurso admissível pode variar.

Para cada candidato `k ∈ D_a`, criar `x[a,k] ∈ {0,1}` e impor
`sum_k x[a,k] = 1`. Para cada período, as somas por recurso, professor, disciplina
e currículo são no máximo um. Currículos optativos participam desses conflitos.
Domínio vazio torna o modelo inviável; não existe variável de aula faltante.
Não exigir um professor único por disciplina nem mínimo de dias de trabalho.

Auxiliares booleanas são definidas em ambas as direções: `z = OR(v)` por
`z >= v_i` e `z <= sum(v)`; `z = AND(v)` por `z <= v_i` e
`z >= sum(v) - |v| + 1`. Isso evita depender da minimização para dar significado
aos componentes, inclusive com peso zero.

| Componente | Expressão e equivalência |
|---|---|
| Estabilidade de sala | OR de uso por disciplina/sala; somar salas usadas menos uma por disciplina. |
| Estabilidade de horário | Contar aulas por disciplina/índice de horário. Para `n` aulas, `M >= contagem_h`, `M <= contagem_h + n(1-s_h)`, `sum(s)=1`. Logo `M` é o máximo exato e a penalidade é `n-M`. Não depende do dia nem escolhe um horário arbitrário. |
| Janelas do professor | Ocupação binária por professor/dia/período. Prefixos e sufixos OR indicam aula estritamente antes/depois. Cada vazio com ambos vale um, inclusive entre turnos; zero/uma aula vale zero. |
| Compactação curricular | Por currículo/dia/período, AND da ocupação e ausência nos dois vizinhos. Fora do dia significa ausência; nunca atravessa a fronteira entre dias. |
| Optativas no turno | Coeficiente por aula/período obtido de `optativas_no_turno` canônico. Soma por vínculo optativo aplicável; a exceção de disciplina obrigatória em algum currículo continua válida. |
| Sobrecarga | OR das ocupações de manhã/noite por professor/dia, depois AND manhã/noite do mesmo dia e noite/manhã do seguinte. Uma unidade por evento; sem fechamento circular, sem confundir vespertino com noturno. |

A FO minimiza a soma ponderada dessas seis penalidades, usando exclusivamente
`config/ufes/pesos_soft.toml`. Não há aproximação de janelas ou estabilidade de horário.
`ModeloUFES.extrair` verifica integralidade, aloca cada aula uma vez, valida toda
a grade e confronta cada parcela bruta e a FO ponderada com o avaliador canônico.
Uma divergência impede publicar a solução.

## Execução e referência

Exemplo com a **entrada histórica correspondente à inicial de produção**:

```powershell
$instancia = "outputs/ufes/alns/completas/sintonia/irace_final_vix_01/fontes/data/instances/toy_UFES.ctt"
$referencia = "outputs/ufes/iniciais/iniciais_producao_20260909/construtivos/toy_UFES/melhor.json"
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo cplex `
    $instancia --referencia-fixas $referencia --seed-referencia 42 --montar-apenas

# Exige runtime sem a restrição de tamanho da Community:
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo cplex `
    $instancia --referencia-fixas $referencia --seed-referencia 42 `
    --tempo-max-s 60 --threads 1 --seed 7
```

Não substituir essa entrada pela Toy atual mantendo a inicial antiga: seus bytes
divergem. Para outra entrada, preparar explicitamente uma referência compatível.
`--referencia-fixas` não fornece a grade como início MIP. `--inicio-mip CAMINHO`
aceita explicitamente uma inicial salva ou registro lógico ALNS/BRKGA/CPLEX,
validando instância, modelo, pesos, hash e fixações. Guarda sua procedência e os
tempos/orçamentos de origem; esse custo deve compor o protocolo da variante.
Sem fixações, a referência é dispensável.
O teste recusa referências no próprio slot que ele substituiria, evitando apagar
a procedência do início MIP. Use uma origem preservada ou outro slot de diagnóstico.

A configuração é `config/ufes/cplex.toml`: tempo, threads, semente, gaps relativo
e absoluto e teto de memória da árvore. O teto de memória não limita toda a memória
do processo. Arquivos de árvore em disco estão desativados. `--diagnostico` exporta
LP/MPS e, na resolução, log; esses arquivos não são produzidos no perfil padrão.
Excel e CSV são reexportações sob demanda pelo fluxo comum.

`--preservar NOME` executa revisão Git commitada, usando o cache temporário comum,
sem `fontes/` ou ZIP. Instância e configuração devem pertencer a essa revisão.
A referência pode ser compartilhada por hash. Não criar commit implicitamente.
O checkout corrente é apenas teste descartável. `--montar-apenas` não é campanha
de resolução e não pode ser combinado com `--preservar`.

## Registros e interpretação

Saídas em `outputs/ufes/cplex/`, com manifesto e `resultados/colecao.sqlite3`.
Identificadores de execução são lógicos: usar `listar_registros` e `ler_registro`,
sem exigir um JSON físico. Só guardar grade mínima de incumbente completamente
factível. Registros sem incumbente continuam contendo diagnóstico e orçamento.
Configurações/grades iguais compartilham objetos; não copiar a referência por campanha.

Registrar montagem, resolução/validação, preparação e total antes da persistência;
variáveis, restrições, nós, melhor FO, limite inferior, gaps, motivo de parada,
versões, parâmetros, pesos e hash do lock opcional. Eventos de melhoria não são
iterações ALNS nem gerações BRKGA. `pico_rss_processo_mb` é pico do processo Windows,
incluindo Python; não representa só a árvore nem apenas o solver.

| Status | Interpretação |
|---|---|
| `otimo_comprovado` | CPLEX declarou ótimo e a grade extraída foi validada, às tolerâncias numéricas registradas. |
| `otimo_por_tolerancia` | Término pelo gap; não rotular como prova de gap zero. |
| `factivel_sem_prova` | Há grade válida, sem prova de ótimo; conferir tempo/memória/interrupção. |
| `sem_solucao_encontrada` | Não há incumbente válida; não comprova inviabilidade. |
| `inviavel_comprovado` | Status explícito de inviabilidade do modelo integral; não é mero tempo limite. |
| `limite_licenca` | Runtime recusou o tamanho; FO, bound e gaps permanecem ausentes. |
| `modelo_montado` | Apenas diagnóstico de montagem, sem resolução. |

Limite inferior sem incumbente pode existir; gap só tem significado quando há uma
solução. Status ambíguo de inviável/ilimitado não vira certificado de inviabilidade.
Após interrupção Python, tenta recuperar a incumbente nativa e revalidá-la, sem
inventar bound ou certificado. Erros inesperados conservam a falha na área gerenciada.
Referência dos [critérios IBM](https://www.ibm.com/docs/en/icos/22.1.1?topic=optimizer-terminating-mip-optimization).

## Validação e dimensionamento

`tests/solver/test_cplex_ufes.py` cobre contas manuais, pesos zero, grade fixada,
enumeração completa de instância minúscula, conflitos e fixações. Os testes da
CLI exercitam coleção, exportação, início MIP, revisão commitada e erro de licença.
Na ausência da extensão, esses testes nativos são pulados explicitamente;
o teste de importação confirma a independência dos outros algoritmos.

O controle anterior/posterior ao CPLEX preservou solução, trajetória, componentes
e sorteios: ALNS Toy com FO 35 e 46.098 sorteios primitivos; BRKGA Toy com FO 60,
população 6, duas gerações e 548 sorteios. Os 1.251 arquivos científicos/históricos
conferidos mantiveram seus hashes. Essas FO pertencem a controles de preservação,
com orçamentos distintos, e não comparam qualidade dos métodos.

Diagnóstico de 19/09/2026 nas cinco entradas históricas compatíveis, em processos
separados, seed 7, uma thread, teto de resolução 1 s:

| Entrada | Variáveis | Restrições | Montagem (s) | Pico do processo (MiB) |
|---|---:|---:|---:|---:|
| Toy | 1.200 | 3.088 | 0,124 | 83,5 |
| ALG 2023/2 | 5.110 | 9.633 | 0,308 | 93,7 |
| ALG 2024/1 | 4.360 | 8.288 | 0,322 | 91,7 |
| VIX 2023/2 | 4.312 | 6.871 | 0,221 | 91,0 |
| VIX 2024/1 | 4.278 | 7.001 | 0,306 | 91,3 |

Todas foram recusadas pela licença, antes da otimização. Esses tempos e memória
não caracterizam branch-and-bound nem qualidade de soluções. Evidência descartável
em `outputs/ufes/cplex/testes/desempenho/atual/`; novas execuções substituem o slot.

```powershell
# Somente dimensionamento, sem otimização:
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py
# Após configurar licença completa, resolver primeiro a Toy:
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py `
    --resolver --instancias toy_UFES --tempo-max-s 60 --seeds 7
# Piloto dos três métodos (não é conclusão competitiva):
.\.venv\Scripts\python.exe scripts/experimentos/cplex_piloto.py `
    --resolver --comparar --tempo-max-s 60 --seeds 7 11 19
```

O executor declara previamente parâmetros, hashes e matriz, usa processos sequenciais
com uma thread e alterna a ordem ALNS/BRKGA. Bloqueio de licença interrompe as sementes
restantes daquela instância e impede sua comparação. O teto comum incide sobre busca;
preparação e montagem são reportadas separadamente. ALNS mantém também seu horizonte
de iterações e pode encerrar antes; BRKGA contabiliza a população e decodificações.
Logo não afirmar igualdade de tempo efetivo nem equivalência de gerações/iterações.

Depois do marco Toy: medir instâncias reais, repetição por semente, taxa de factibilidade,
FO por componente, gap, memória e tempos totais. Escolher previamente um protocolo
que contabilize construção ALNS e eventual MIP start. A comparação competitiva deve
usar revisão commitada, recursos controlados e parâmetros definidos antes da avaliação.
