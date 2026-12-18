# Orientações para agentes

Dissertação de mestrado (PPGI/UFES) e artigo para o ICCSA 2027 sobre tabela-horário
universitária. A pesquisa compara ALNS e BRKGA para a UFES e o ITC-2007 CB-CTT/UD2,
com modelos separados e com os orçamentos de cada coleta. O projeto também oferece
MILP (CPLEX, HiGHS ou GLPK). Prioridade: correção do modelo,
rastreabilidade e validade experimental. O índice dos guias é a seção Guias do
[README](README.md#guias); este arquivo traz só as regras que um agente não pode quebrar.

## Branches e worktrees

- As branches permanentes são `development` e `main`. Desenvolver e validar na `development`.
- Quando uma entrega estiver pronta, recomendar sua promoção à `main`. Informar o hash do
  commit, resumir o que mudou e indicar quais verificações foram feitas e seus resultados.
  Promover esse commit somente após aprovação explícita do autor.
- Na Brisingr, usar o checkout principal para o desenvolvimento diário. Preservar os
  worktrees `brkga-api-hibrida`, `brkga-coleta` e `construtivos-treino-100` com seus
  resultados locais.
- Antes de criar qualquer outra branch, local ou remota, ou qualquer worktree adicional
  (inclusive em HEAD destacado), explicar a necessidade e aguardar aprovação explícita
  do autor para esse caso. A regra também se aplica a ferramentas que os criam automaticamente.
- Conferir a branch e o estado do checkout antes de editar. Se houver trabalho de outro
  agente ou uma campanha em execução, preservar o checkout e combinar como prosseguir.

## Contexto de trabalho

- Duas máquinas usam o repositório: brisingr (desenvolvimento) e VIXNBK235659 (campanhas).
  Campanhas ignoradas pelo Git são transferidas à parte. Outro agente pode estar editando o
  mesmo checkout: conferir `git status` antes de começar e reler um arquivo antes de reescrevê-lo.
  A comparação de chaves BRKGA também admite coleta na Brisingr, em checkout preparado,
  com perfil e sementes próprios; não reunir seus tempos com os da VIXNBK235659.
- Antes de planejar ou iniciar trabalho experimental na VIX, consultar o
  [registro central de pendências](docs/PENDENCIAS.md) e o [plano ICCSA](docs/campanha_iccsa/README.md).
  Conferir a ocupação da máquina e registrar nas pendências decisões de outros chats que
  alterem o protocolo, a disponibilidade da VIX ou o próximo passo de uma coleta.
- Caminhos confirmados: Brisingr usa
  `C:\Users\Vitor\Documents\Mestrado UFES\Problema-de-Tabela-Horario`; VIX usa
  `C:\Users\vitors\Documents\Git Projects\Problema-de-Tabela-Horario`.
  Não enviar o caminho da Brisingr em comandos destinados à VIX; scripts devem resolver
  a raiz a partir do próprio arquivo.
- Na VIX, houve bloqueio por política de grupo ao BAT abrir `powershell.exe`.
  Não presumir que um PowerShell interativo funcional autoriza esse executável filho.
  Para a sequência de cinco dias, usar `scripts/experimentos/iniciar_irace_ufes_5dias.bat`,
  que chama diretamente a `.venv\Scripts\python.exe`; aceita `conferir` e `status`.
  Não recomendar `ExecutionPolicy Bypass` para bloqueio de programa nem alterar políticas
  corporativas. Se Python, R ou compilador forem bloqueados, solicitar liberação ao administrador.

## Estrutura

Modelo e avaliadores em `timetable/problems/{ufes,itc2007/cb_ctt}/`; métodos em
`timetable/solver/`; execução/persistência em `timetable/experiments/`; dados e
configurações em `data/` e `config/`; protocolos e índices no [README](README.md#guias).

Em todo pedido, criar arquivos já no diretório correspondente à sua finalidade.
Consultar o índice de [scripts](scripts/README.md) antes de adicionar um lançador BAT
ou script Python. Usar `scripts/experimentos/` para comandos de execução,
`scripts/analises/` para consultas e tabelas e os pacotes de `timetable/` para lógica
reutilizável. Guardar resultados conforme o [layout de saídas](outputs/README.md).
Antes de criar outra pasta ou um arquivo na raiz, verificar onde o projeto já mantém
material da mesma natureza. Esta orientação vale para todos os chats deste repositório.

## Ambiente e comandos (PowerShell, na raiz)

Python **3.11.9** na `.venv` da raiz, com `requirements-lock.txt`; R 4.6.1 e irace 4.4.3 só
para sintonia. Não há launcher `py`: o 3.11.9 desta máquina é da Microsoft Store e se chama
pelo caminho. A trajetória do ALNS muda entre versões de Python (no controle Toy, FO 35 em
3.11 e 25 em 3.10): não misturar versões numa análise nem comparar resultados de ALNS
obtidos fora dessa `.venv`.

```powershell
$py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
& $py311 -m venv .venv    # só se a .venv não existir
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
$env:PYTHONHASHSEED = "0"; $env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa construir --seed 42
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa alns --seed 42 `
    --seed-construcao 42 --criterio-parada iteracoes --iters 740 --solucao-inicial outputs/ufes/solucoes_construtivas/testes/atual/iniciais/toy_UFES/melhor.json
.\.venv\Scripts\python.exe scripts/manutencao/validar_fluxo_acervo.py      # regressão Toy congelada
.\.venv\Scripts\python.exe scripts/analises/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_consistencia_docs.py
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q -m rapido
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Iters 2 -Parallel 2 -Check
```

Toy com sementes 42 e configuração térmica legada explícita de 740 iterações
(modo auto, fração 0,05, taxa 0,97, piso 0,05): FO 40 a 25. Essa não é a configuração
absoluta padrão. A CLI padrão do ALNS e os lotes temporais de metaheurísticas UFES usam
180 s por execução e não param por iterações nem por ausência de melhoria.
A regressão congelada (`razao_declinio=0.0476`) vai de 40 a 35. São configurações diferentes;
não alterar uma para coincidir com a outra. Instalação completa, segundo computador e
consulta de resultados: [docs/EXECUCAO_WINDOWS.md](docs/EXECUCAO_WINDOWS.md).

## Invariantes do código

**Assinatura do modelo.** `timetable/experiments/artefatos.py::assinatura_modelo` faz hash dos
bytes de `timetable/problems/ufes/{models,parsing,expansion,domain,constraints,evaluation,solution}/*.py`,
`timetable/core/*.py` e `timetable/solver/construtivos/ufes/{construtivo,candidatos,explosao,config}.py`.
As iniciais de produção têm a assinatura anterior à reorganização e só carregam porque a atual
é exatamente `MODELO_REORGANIZADO` (`timetable/problems/ufes/compatibilidade.py`). Qualquer byte
alterado nesses arquivos, inclusive comentário ou fim de linha (são LF pelo `.gitattributes`),
torna as iniciais incompatíveis e exige novo conjunto de iniciais e nova campanha. Não fazer limpeza editorial nesses arquivos; mudanças requerem decisão explícita
do autor sobre renovar iniciais e campanha. Nunca acrescentar assinatura em `compatibilidade.py` para contornar.

**Iniciais.** O ALNS exige inicial salva e compatível e nunca reconstrói implicitamente.
As quatro iniciais da amostra histórica de treino estão em
`outputs/ufes/solucoes_construtivas/iniciais_fo_gulosa_treino_100/construtivos/`,
selecionadas do estudo de 100 sementes de `fo_gulosa_cpp`, por menor FO factível e
menor semente no empate: ALG_20232=1035, ALG_20241=1086, VIX_20232=1010, VIX_20241=1035.
O treino corrente inclui também ALG_20251 e VIX_20251, por decisão do autor.
O plano-base `config/ufes/alns_irace_11.json` conserva os quatro caminhos, sementes e hashes.
A preparação das referências do treino corrente seleciona explicitamente iniciais de
ALG_20251 e VIX_20251 por `fo_gulosa_cpp` no estudo de 100 sementes e quatro métodos.
Não substituir essas iniciais por testemunhas nem importar calibração de outro conjunto.
Para a sequência VIX preservada de cinco dias, consultar as iniciais, sementes e remedições
de custos registradas na [preparação da campanha](docs/EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix).
As testemunhas de factibilidade não são iniciais oficiais. Para crédito temporal,
exigir sempre medição na máquina da campanha.
O conjunto preservado `outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/`
continua como evidência histórica, não como inicial compatível com as entradas reais atuais.
Manter `manifesto_iniciais_obrigatorio = true`; gerar novos conjuntos em etapa explícita
para campanhas novas. Nunca editar `melhor.json` nem `manifesto.json` para aceitar
divergência. Sementes de construção, ALNS e irace são campos distintos.

**Proteção do ALNS UFES.** `tests/solver/test_protecao_ufes.py` e
`tests/fixtures/regressao_toy_740/` conferem solução, trajetória, FO por componente,
factibilidade e a sequência completa de sorteios do RNG. Mudar a ordem de chamadas ao RNG muda
a trajetória. Nunca atualizar esse controle para esconder uma mudança.

**Estilo.** snake_case, anotações de tipo, linhas de até 100 caracteres. Usar as checagens e o
avaliador canônicos em vez de duplicá-los; preferir avaliação incremental (delta) com conferência
contra a avaliação completa nos testes.

## Modelo UFES

Solução factível: todas as aulas alocadas exatamente uma vez e aprovadas pela validação
completa, independente dos índices incrementais. Nunca admitir na solução final:

- conflito simultâneo de professor, currículo (inclusive vínculo optativo), disciplina ou recurso;
- professor inelegível, recurso inexistente, tipo incompatível ou capacidade insuficiente;
- período fora do horizonte, indisponibilidade da disciplina ou fixação violada;
- horário fora da união dos turnos dos vínculos obrigatórios.

Aula fixa preserva horário e professor da inicial; sala explícita também é obrigatória, e sem
ela só o recurso admissível pode mudar. `min_dias_trabalho` é metadado: não impor mínimo de dias.
O ALNS pode explorar estados parciais, mas preserva a melhor factível; FO baixa não comprova
factibilidade e faltantes são registrados à parte. Alocar e desalocar verificam as chaves antes
de mutar e não deixam alteração parcial.

FO: seis componentes com pesos de `config/ufes/pesos_soft.toml`, arquivo obrigatório com os seis
nomes explícitos; pesos nos TXT/CTT são só registro; não preencher ausências com padrão; congelar
conteúdo e hash por campanha. Janelas: variante `periodos_vagos`, cada período vazio entre aulas
do professor no dia, inclusive entre turnos, sem isenções; registros v3 não são essa métrica.
Sobrecarga: manhã e noite no mesmo dia ou noite e manhã no dia seguinte, uma unidade por evento,
sem fechamento circular, identificando turnos pelos nomes (Mat/M/Matutino/Manhã,
Not/N/Noturno/Noite, sem caixa ou acento), nunca pelos extremos do horizonte; vespertino não é
noturno. Não mudar a semântica de restrição ou componente sem decisão do autor. Detalhes:
[docs/MODELO_E_ALGORITMO.md](docs/MODELO_E_ALGORITMO.md).

## ITC-2007, BRKGA e CPLEX

**ITC** ([guia](docs/ITC2007.md)). Modelo independente Track 3/UD2: capacidade e mínimo de dias
são soft; pesos oficiais fixos 1/5/2/1 (capacidade, mínimo de dias, compactação, estabilidade de
sala); professor dado pela disciplina. Não importar regras nem FO da UFES. Conferir as oito parcelas
com o validador oficial em `tests/fixtures/itc2007/` (exige `g++`); preservar os bytes das 21
entradas. Iniciais ITC são objetos com hash, nunca incompletas nem reconstruídas ao carregar.
A penalidade interna por faltantes não entra na FO oficial. Para o ICCSA, respeitar
`config/itc2007/cb_ctt/protocolo_iccsa.toml`: comp01 a comp14 para piloto, sintonia
e seleção no treino, comp15 a comp21 para teste. O piloto histórico mantém seu próprio
`protocolo.toml` e as partições de origem. Testes de
correção nas 21 não escolhem parâmetros. O piloto de sintonia não é conclusão competitiva.

**BRKGA** ([guia](docs/BRKGA_E_CPLEX.md#brkga)). Motor clássico sem busca local; decodificadores
determinísticos, sem sorteio. UFES e ITC usam uma chave compartilhada por aula por padrão.
Duas chaves são uma opção explícita de comparação. No ITC, a comparação usa a API C++
com decodificação e avaliação em Python nas duas versões. Com duas chaves, a primeira
desempata a prioridade da aula e a segunda escolhe a inserção na lista restrita.
No diagnóstico preservado de 42 execuções, as 21 do BRKGA usaram uma chave.
Planos e sintonias já congelados conservam a representação declarada; não reinterpretar
os registros antigos. Não importar motor nem operadores do ALNS.
Classificar factibilidade, outras violações, faltantes e FO; publicar só a melhor factível.
UFES com fixas exige `--referencia-fixas`, que não vira população. Gerações não são iterações.
Configurações iniciais não são parâmetros sintonizados.

**MILP** ([guia](docs/BRKGA_E_CPLEX.md#cplex-ufes)). `--metodo milp --solver cplex|highs|glpk`;
`--metodo cplex` é o nome anterior e equivale a `--solver cplex`. Uma formulação só: nunca
duplicar o modelo por solver. Extensão opcional (`config/ufes/requirements-cplex-lock.txt`,
inclui highspy e swiglpk); ALNS e BRKGA não importam esses solvers. Penalidades
exatas também com peso zero; toda incumbente passa pelo avaliador canônico. A licença Community
recusa a Toy e as quatro instâncias reais: não relaxar hard para caber, não declarar resolução nem
desempenho comparativo sem licença adequada. Limite de tempo ou de licença não prova inviabilidade.
Comparar solvers só com mesmo modelo, início, máquina, threads e limite. Com GLPK,
usar uma thread e sem início MIP. Comparar FO e certificados: ótimos podem ter grades distintas.
Na campanha de referência UFES, CPLEX, HiGHS e GLPK têm até 3.600 s por solver e instância
e encerram antes por prova de ótimo ou de inviabilidade. A referência fornece ótimo, limite
inferior e gap para avaliar a qualidade do ALNS reativo e do BRKGA.

## Experimentos

Estado, protocolo, comandos e decisões em aberto: [docs/EXPERIMENTOS.md](docs/EXPERIMENTOS.md);
parâmetros e domínios: [docs/espaco_de_busca.md](docs/espaco_de_busca.md).

- Novo espaço temporal UFES: `alns_ufes_11` (11 parâmetros conjuntos, reais lineares),
  com T0/Tmin absolutos e taxa geométrica derivada do horizonte. O plano-base
  `config/ufes/alns_irace_11.json` depende dos pilotos e de iniciais compatíveis.
  Reprodução preservada: `alns_reativo_740_4inst` (10 parâmetros, 740 iterações). Treino:
  ALG_20232, ALG_20241, ALG_20251, VIX_20232, VIX_20241, VIX_20251.
  Teste: ALG_20252, ALG_20261, ALG_20262, VIX_20252, VIX_20261, VIX_20262,
  conforme `config/ufes/protocolo.toml`: três instâncias de cada campus em cada grupo.
  Os manifestos preservam as partições e o alcance de cada campanha e calibração.
  Delimitar a interpretação dos resultados conforme a procedência efetiva de cada configuração.
  Novas campanhas usam nomes e pastas próprios, sem retomar o acervo com outra divisão.
  Aprovações valem por hash; auditar uso anterior nas duas máquinas. Não avaliar finalmente
  as seis de treino nem usar as seis reservadas para escolher parâmetros ou orçamento.
  Segundo o autor, os lotes ALNS antigos serviram à conferência de dados e cálculos;
  as decisões da nova coleta seguem os protocolos atuais.
  `config/ufes/alns_selecionado.json` congela a escolha no treino a 740 iterações; não é
  sintonia para comparação por tempo. O ALNS UFES e o ITC usam exclusivamente seleção reativa. O ALNS ITC encerra por tempo (180 s por padrão) e usa temperaturas absolutas.
- Comparação principal usa ALNS sintonizado por tempo. Calibrar B, horizonte térmico
  e população BRKGA com pilotos na VIXNBK235659, sem MILP ou outras cargas intensivas.
  O piloto local ALNS dos onze parâmetros também está autorizado na Brisingr, com as
  quatro iniciais selecionadas. Sua calibração não se transfere para a VIXNBK235659.
  Plano local confirmado: `config/ufes/alns_irace_11_brisingr.json`, 180 s totais,
  paralelismo 1, B=80–140 e H=3.667. O autor limita a primeira versão a 24 h e a segunda
  a duas semanas; propostas com margem em `config/ufes/orcamentos_irace_11_brisingr.json`.
  Primeira versão autorizada na VIX: `config/ufes/alns_irace_11_vix_24h.json`,
  360 avaliações e todas as elites/referência em três sementes por instância de treino.
  `scripts/experimentos/irace_ufes_vix_24h.ps1` remede as sementes construtivas sem aceitar
  outra grade, calibra e confirma localmente antes do racing. Não reutilizar calibração
  da Brisingr na revisão integrada nem executar as seis reservadas neste fluxo.
  A sensibilidade de ruído, penalidade e 1480 iterações permanece no treino, com sementes
  inéditas; não fixar parâmetros antes de analisar candidatas e trajetória. Um segundo
  bloco de seleção exige pergunta concreta de estabilidade no mesmo protocolo.
- Metaheurística é estocástica: várias sementes, com média, desvio, melhor e pior; teste pareado
  não paramétrico (Wilcoxon para dois métodos, Friedman com pós-teste para vários); mesmo
  orçamento, hardware e instâncias; gap contra limite inferior ou melhor valor conhecido quando
  existir. Registrar semente, commit, parâmetros e ambiente de todo resultado.
- Para novas avaliações oficiais pareadas de ALNS e BRKGA na UFES e no ITC, usar
  10 execuções por instância e método, com as mesmas dez sementes inéditas nos dois métodos.
  Na campanha ICCSA, usar 480 s totais por execução no piloto UFES e 78 s por execução
  na sintonia, seleção no treino e avaliação ITC na VIXNBK235659.
- Campanha preservada roda revisão Git commitada: `timetable/experiments/revisoes.py` recusa
  mudanças não commitadas em `timetable`, `scripts`, `tuning/irace`, `config`, `data/instances`,
  lock e `pyproject.toml`. Não criar commit para contornar, não mudar código nem dependências
  durante a campanha e não retomar campanha antiga com o código atual.
  Executar no checkout preparado da revisão declarada; não copiar código ao iniciar.
- Alterar um fator por vez. Pares fixos destrutivo × reparo são "estudo fatorial" ou
  "sensibilidade", não contribuição marginal no portfólio reativo. Piloto não é conclusão.
- O estudo dos construtivos usa as mesmas 100 sementes (1001–1100) nos quatro métodos e
  seis instâncias de treino: 2.400 construções, sem ALNS e sem seed 42 extra por padrão.
  O estudo preservado nas quatro originais conserva suas 1.600 construções.
  A consulta Excel com `r03_c374` nas doze reais e Toy é exploratória autorizada, não
  seleção de parâmetros nem avaliação final; não substituir evidências científicas por ela.
- O executor temporal devolve ao irace a melhor FO factível dentro do orçamento total,
  ou $10^{12}$ sem incumbente factível no prazo (`comparacao/adaptadores.py`). O target
  histórico mantém $FO+10^6\cdot$faltantes, ou $10^{12}$ com violação hard
  (`tuning/irace/target_runner.py`). Ambos são distintos da penalidade interna sintonizada.

## Dados

`data/instances/`, `config/ufes/pesos_soft.toml` e `data/pacotes_instancias/ufes/` são entradas
com bytes preservados (conversão de texto desligada no `.gitattributes`): não normalizar fim de
linha. Não inferir pesos, turnos, capacidades ou vínculos. VIX_20232 e VIX_20241 estão congeladas;
as seis de teste têm aprovação do autor por hash ([dados UFES](data/pacotes_instancias/README.md)).
Geradores de `scripts/dados/` reescrevem instâncias: não usá-los como teste nem durante campanha.

## Outputs e Git

- Em todos os chats deste projeto, entregar os artefatos solicitados localmente.
  Uma autorização para uma operação específica no Drive se encerra com essa operação.
  Não criar, enviar, converter,
  substituir, atualizar, mover ou excluir arquivos e pastas no Google Drive sem permissão
  explícita prévia do autor para a operação e o destino. Um pedido de arquivo, planilha,
  PDF, documento ou revisão não autoriza uma cópia no Drive. Quando faltar essa permissão,
  preparar e conferir o resultado localmente, explicar o que seria gravado e solicitar
  autorização antes de executar qualquer escrita no Drive; aguardar a resposta afirmativa.
  A existência de uma conexão ou de cópias anteriores não autoriza novos envios.
  Quando autorizado, usar a subpasta do assunto na pasta
  [Tabela-horário — ALNS, irace e algoritmos](https://drive.google.com/drive/folders/1D5z7F_GYXdZvYi5VDixtBNzm6Vk74Mrp):
  01 parâmetros, 02 resultados, 03 documentação, 04 dados ou 05 referências compartilhadas.
  O Drive é destino de consulta; não substitui registros canônicos, pacotes e evidências
  locais exigidos pelo protocolo.

- Layout `outputs/<problema>/<metodo>/{testes,campanhas,irace}/`, descrito em
  [outputs/README.md](outputs/README.md). Testes dos algoritmos usam `testes/{atual,falha}/`.
  Ferramentas internas usam `.tmp/testes/<problema>/<metodo>/`, com slots substituíveis
  (`sanidade`, `desempenho`, `diagnostico`) pelo gerenciador `scripts/manutencao/teste_rapido.py`
  e o marcador `{saida}`; não guardar dado científico único em slot de teste.
- Ler registros com `listar_registros`, `ler_registro` e `registro_existe`; identificadores são
  lógicos e não se copia ponteiro sem a coleção. Não criar ambiente virtual nem instalar nada em
  `outputs/`. Não apagar evidência única. Cópias expandidas idênticas a pacotes íntegros podem
  ser removidas após conferir hashes e consumidores. Não acumular versões de derivados.
- No Git ficam, de `outputs/`, o README, o inventário de 17/09, as iniciais históricas
  e o conjunto `iniciais_fo_gulosa_treino_100`,
  `acervo/indice.json` (índice histórico, cujos pacotes podem estar ausentes), a referência Manual em
  `ufes/referencia_ufes/` e as procedências/selecionados nominais de derivados do acervo,
  conforme as exceções do `.gitignore`. Planilhas derivadas continuam fora do Git.
  Não reescrever manifestos, fontes congeladas (`fontes/`) nem inventários de campanhas antigas;
  corrigir os consumidores. `scripts/rodar_campanha.ps1` preserva bytes recebidos: não editar e não
  usar seu padrão para retomar `irace_final_vix_01`.
  Por decisão do autor, o único ZIP mantido localmente é
  `outputs/acervo/itc/legacy/alns/irace/orcamentos_360_720_1440_2880_s101_211_307_anterior.zip`.
  As coletas anteriores do ITC têm finalidade exclusivamente histórica em
  `outputs/acervo/itc/legacy/`. Novas campanhas usam plano, nome e pasta próprios.
  Não declarar reprodução de resultados históricos sem conferir a presença das fontes.

## Testes

Cada teste pertence a exatamente um grupo, `rapido`, `integracao` ou `regressao`, declarado por
marcador; a coleta recusa grupo ausente ou duplicado. Arquivos `test_*.py` não importam outros
testes nem `conftest.py`; auxiliares ficam em `tests/apoio/` e fixtures congeladas em
`tests/fixtures/`. A CI (`.github/workflows/windows.yml`) roda os três grupos em Python 3.11.9.
Localmente, testes ITC exigem `g++`, os de CPLEX são pulados sem a extensão e a auditoria com irace
exige `Rscript`; skip não valida a integração. Comandos em [tests/README.md](tests/README.md).

## Documentação

Em toda sessão neste repositório, tratar o **ICCSA 2027, workshop Computational
Optimization and Applications (COA 2027)**, como o destino do artigo. O prazo
publicado é **23 de março de 2027**. O nome histórico da pasta foi preservado. Usar o
[template oficial LNCS e as instruções de submissão](Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md).
Ao encontrar um Markdown vigente que ainda aponte o SBPO como destino, corrigir a
indicação. O diretório `Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/` é acervo da versão
anterior. Seu fonte, sua classe de formatação e suas regras de submissão ficam restritos
ao SBPO. Preservar os links que identificam procedência de dados e verificações históricas.

Antes de qualquer alteração no artigo ICCSA ou na dissertação, ler o
[estudo comparativo do ICCSA 2025](docs/referencias/comparacao_iccsa_2025.md).
Isso inclui versões em português e inglês, tabelas compartilhadas, figuras e bibliografia.
Conferir o diagnóstico com os fontes atuais e aplicar as recomendações pertinentes ao pedido.
Os exemplos publicados orientam a escrita. As regras de submissão, os protocolos e os
registros validados do projeto prevalecem sobre os exemplos.

Para alterar o artigo ou a dissertação, editar sempre os fontes LaTeX correspondentes.
Quando ambos publicarem a mesma tabela, atualizar os dados em `Artigo_Dissertacao/tabelas/`
e conferir a inclusão nos dois textos. Depois de cada alteração, recompilar cada documento
afetado e entregar seu PDF atualizado. Executar os comandos no diretório de cada documento:

- Artigo ICCSA, em `Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/`, desenvolver primeiro
  o [rascunho em português](Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/rascunho_pt.tex).
  Identificar a coleta de cada resultado e marcar o que aguarda a campanha ICCSA.
  Compilar com `latexmk -pdf -interaction=nonstopmode -halt-on-error rascunho_pt.tex`.
  Manter o [texto em inglês](Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/modelo_en.tex)
  alinhado ao português. Para recompilá-lo, usar o mesmo comando com `modelo_en.tex`.
- Dissertação, em `Artigo_Dissertacao/dissertacao_mestrado/`:
  `latexmk -pdf dissertacao-vitor_amorim.tex`.

Conferir as referências cruzadas e verificar no PDF em `build/` se a alteração aparece
por inteiro e com dados e legendas legíveis. Esta orientação vale para todos os assistentes.

Guias vigentes: `docs/` (execução, modelo, experimentos, espaço de busca, ITC, BRKGA e CPLEX),
`outputs/README.md`, `data/pacotes_instancias/README.md` e `docs/referencias/README.md`.
Quando o comportamento mudar, atualizar o guia do assunto e conferir comandos e caminhos contra o
código; integrar decisões novas no guia existente, reunir duplicações e remover roteiros
substituídos, atualizando seus links. Não abrir relatório datado, backlog geral nem documento
paralelo; preservar manifestos, fontes e registros históricos. PDFs no Drive são derivados
de consulta dos guias, não outra base de conhecimento para manter em paralelo. Rodar
`scripts/manutencao/verificar_consistencia_docs.py`: ele confere números dos guias, do parágrafo
de limitações da versão preservada do SBPO e dos comentários dos cenários, os links locais
e a existência de uma única ficha de parâmetros em `docs/`. Os guias descrevem o estado
atual. Decisões importantes sobre mudanças, datas de refatoração e valores anteriores
ficam em `CHANGELOG.md`; documentos descontinuados são removidos. Não
alterar os pseudocódigos de referência em
`Artigo_Dissertacao/pseudocodigos/`; ajustes de texto vão para o artigo.

## Ao concluir uma alteração

- Rodar os testes pertinentes e, se o fluxo for afetado, a Toy e a regressão congelada.
- Comparar com a linha de base: FO por componente, factibilidade, aulas alteradas, tempo e
  orçamento executado.
- Não ajustar expectativas para esconder defeitos. Informar falhas antigas e novas; não declarar
  a suíte aprovada quando houver falha ou quando ela não foi executada.
- Atualizar guias e formulação quando necessário e dizer o que mudou, como foi validado e quais
  limitações permanecem.
