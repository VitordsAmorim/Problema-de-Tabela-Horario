# Orientações para agentes

## Objetivo
Projeto de dissertação de mestrado da UFES sobre tabela-horário universitária.
Priorizar correção do modelo, rastreabilidade e validade experimental.

## Estrutura
- `timetable/cli.py`: entrada principal.
- `timetable/problems/ufes/`: instâncias, domínios, restrições, FO e soluções UFES.
- `timetable/problems/ufes/referencia_institucional.py`: grade institucional e comparação.
- `timetable/solver/construtivos/ufes/` e `solver/alns/ufes/`: algoritmos UFES.
- `timetable/solver/alns/selecao/`: seleção reativa dos operadores, não um problema.
- `timetable/core/`: caminhos e envelope de resultado; não contém regras UFES.
- `timetable/problems/itc2007/cb_ctt/`: modelo, parser, avaliação e CLI CB-CTT/UD2.
- `timetable/solver/construtivos/itc2007/`: construção inicial ITC independente.
- `timetable/solver/alns/mecanismos.py`: mecanismos comuns sem regras de domínio.
- `timetable/solver/alns/itc2007/`: estado incremental, operadores e busca CB-CTT/UD2.
- `timetable/solver/brkga/`: motor clássico e decodificadores independentes UFES/ITC.
- `timetable/solver/cplex/ufes/`: MILP UFES via DOcplex, dependência opcional.
- `timetable/experiments`: execução, persistência e comparação antes/depois.
- `config/ufes/`, `data/instances/ufes/`: configurações e entradas UFES.
- `scripts/{dados,experimentos,analises,manutencao}/`: executores por finalidade.
- `tests/`, `tuning/irace/`: testes e sintonia.
- `Artigo_Dissertacao/`, `docs/`: formulação e documentação.
- `outputs/`: resultados; implementações históricas removidas estão no histórico Git.

## Comandos — PowerShell, na raiz
Usar Python 3.11.9, a versão do experimento. O pacote declara `requires-python`
>=3.11 desde 09/09/2026: a trajetória do ALNS não é invariante entre 3.10 e 3.11
(na medição histórica com parâmetros da regressão: FO 35 em 3.11 e 25 em 3.10).
Não misture registros de versões diferentes na mesma análise. A CLI atual também
produz FO 25 em Python 3.11.9, mas com resfriamento diferente: `razao_declinio=None`,
taxa 0,97 e piso 0,05. O controle congelado usa `razao_declinio=0.0476` e produz
FO 35. Ambos usam Toy, sementes 42 e 740 iterações; FO isolada não identifica o ambiente.

Não use `py -3.11`: o launcher não existe nesta máquina, porque o 3.11.9 aqui é
o build da Microsoft Store. Resolva o interpretador pelo caminho.

    $py311 = "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0\python.exe"
    & $py311 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
    .\.venv\Scripts\python.exe -m pip install --no-deps -e .
    $env:PYTHONHASHSEED = "0"
    .\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa construir --seed 42
    .\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt --etapa alns --seed 42
    .\.venv\Scripts\python.exe scripts/analises/gerar_planilha_parametros.py
    .\.venv\Scripts\python.exe -m pytest -q

Instale do `requirements-lock.txt`. As dependências diretas são declaradas no
`pyproject.toml`; o `requirements.txt` duplicado foi removido. Chamar o `python.exe`
da `.venv` pelo caminho, em vez de
ativar, não depende da política de execução do PowerShell e deixa registrado qual
interpretador rodou.

O ALNS exige uma construção salva compatível. Não reconstruir implicitamente.
Compatibilidade da reorganização: somente o par exato de assinaturas registrado em
`timetable/problems/ufes/compatibilidade.py` aceita as iniciais anteriores.
Mudança posterior no modelo invalida o par; nunca acrescentar uma assinatura para
contornar uma divergência de validação. Preservar os bytes dos artefatos anteriores.

## Modelo e factibilidade UFES
Uma solução factível aloca todas as aulas exatamente uma vez e passa pela
validação completa, independentemente dos índices incrementais.

Nunca admitir na solução final:
- conflitos simultâneos de professor, currículo, disciplina ou recurso;
- professor inelegível, recurso inexistente ou período fora do horizonte;
- incompatibilidade de tipo ou capacidade insuficiente;
- violação de indisponibilidade da disciplina ou fixação de período/sala;
- horário fora da união dos turnos dos vínculos obrigatórios.

Aula fixa preserva horário e professor da inicial; sala explícita também é
obrigatória. Sem sala explícita, o ALNS pode trocar apenas o recurso admissível.
Vínculos optativos também participam dos conflitos curriculares.
O ALNS pode explorar estados parciais, mas deve preservar a melhor factível.
min_dias_trabalho é apenas metadado por decisão do autor; não impor mínimo de dias.
FO suave baixa não comprova factibilidade; aulas faltantes são registradas
separadamente. Não alterar a semântica das restrições sem decisão explícita.
Turnos têm intervalos disjuntos. Sobrecarga significa manhã e noite no mesmo
dia ou noite e manhã no dia seguinte, uma unidade por evento/professor/dia,
com o mesmo peso, sem fechamento circular. Identificar pelos nomes Mat/M/
Matutino/Manhã e Not/N/Noturno/Noite (sem distinção de caixa ou acentos), nunca
pelos extremos do horizonte; vespertino não é noturno.
Produção usa variante periodos_vagos, chave janelas_professor e peso 50: conta
cada período vazio entre aulas consecutivas do professor no mesmo dia, inclusive
entre turnos, sem isenções implícitas. Zero/uma aula custa zero. Versões numeradas
foram retiradas da árvore ativa; não reinterpretar registros v3 como a nova métrica.
Alocar/desalocar verificam todas as chaves antes de mutações e rejeitam
conflitos ou propriedade inconsistente sem alterações parciais.

## Modelo ITC-2007 / CB-CTT
Adaptação autorizada em 19/09/2026: modelo independente Track 3/UD2 e construtivo próprio.
Capacidade de sala é soft; mínimo de dias é soft obrigatório. Pesos oficiais fixos
1/5/2/1 para capacidade, mínimo de dias, compactação curricular e estabilidade de sala.
Professor é dado pela disciplina. Não importar regras de turnos, fixações, elegibilidade,
tipos de sala ou FO UFES. Conferir as oito parcelas com o validador oficial preservado
em `tests/fixtures/itc2007/`; os testes exigem g++ no PATH. Manter bytes das 21 entradas.
Não publicar inicial incompleta nem reconstruir ao carregar. Iniciais são objetos
únicos com identificador e hash, e seed de construção separada da futura seed ALNS.
Extrações do ALNS devem passar por `tests/solver/test_protecao_ufes.py`: solução,
trajetória, FO, factibilidade e ordem de todos os sorteios primitivos. Não atualizar
esse controle para mascarar mudanças. Consulte `docs/ITC2007.md`.
Continuação autorizada: `--problema itc` seleciona o fluxo próprio; UFES segue padrão.
ALNS-ITC exige manifesto de iniciais, não reconstrói. Penalidade interna por faltantes
é separada da FO oficial; só publicar a melhor factível após avaliação completa.
O irace ITC tem target e espaço próprios em `tuning/irace/itc2007/`. Respeitar a divisão
fixada em `config/itc2007/cb_ctt/protocolo.toml`: comp01–07 treino, comp08–14 validação,
comp15–21 avaliação final. Testes de correção nas 21 não são dados de escolha de parâmetros.
Não selecionar parâmetros por resultados do conjunto final nem promover piloto a conclusão
competitiva. Guardar o Rdata e distinguir testes de checkout de campanha commitada.

## Código e preservação
Seguir o estilo existente: snake_case, anotações de tipo e linhas de até
100 caracteres. Preferir checagens e avaliações canônicas a duplicações.
Preservar trabalhos existentes. Mover arquivos retirados para `legacy/`
ou `to_delete/`, em vez de apagá-los definitivamente.
Exceção autorizada em 16/09/2026: remover definitivamente os caches do projeto,
`tmp/node_modules`, os três validadores pontuais de `tmp/`,
`scripts/baseline_pre_unificacao.py`, o notebook de alpha, o cenário futuro
ALNS-SBPO, `legacy/`, `data/solucoes_cpp`, exemplos de template e auxiliares/builds
antigos de LaTeX. Preservar PDFs finais, figuras usadas e anotações da orientação.
Autorização complementar em 16/09/2026: remover os doze módulos sem consumidores
listados em `docs/ACERVO_RESULTADOS.md` e o `requirements.txt` duplicado.
O exportador da comparação UFES foi migrado para Python, substituindo o script
Node dependente do runtime do Codex. Campanhas e iniciais permanecem preservadas.
Exceção autorizada em 10/09/2026: testes rápidos usam `outputs/testes/`, com
sobrescrita por padrão. Apenas slots identificados pelo gerenciador de armazenamento
podem ser substituídos/excluídos, sem gerar quarentenas sucessivas. Preservar a última
execução concluída até a nova terminar; conservar somente a última falha.
Pilotos relevantes, campanhas, baselines e iniciais científicas continuam preservados.
Limpeza autorizada em 12/09/2026: resultados anteriores de outputs foram reunidos
em ZIP externo e conferidos por SHA-256 antes da remoção. Não restaurar pastas
históricas implicitamente. Consultar `docs/ACERVO_RESULTADOS.md`. Entradas UFES ficam
em `data/pacotes_instancias/ufes/`; controle Toy em `tests/fixtures/regressao_toy_740/`.
Não editar fontes/planos congelados para atualizar caminhos; corrigir os consumidores.
Construtivos citáveis novos usam `<campanha>/construtivos/<instancia>/melhor.json`
e `construtivos/manifesto.json`. Apenas as iniciais de produção e seu manifesto são
versionados no Git; cópias de campanhas/pilotos ficam locais e nos pacotes verificados.
Descartáveis ficam em testes.
Produção aponta para `outputs/ufes/iniciais/iniciais_producao_20260909/construtivos`.
Exceção adicional autorizada em 17/09/2026: versionar integralmente a campanha
`outputs/campanhas/irace_final_vix_01/`, mantendo seus 209 arquivos, fontes e iniciais
originais. Não normalizar finais de linha nem promover suas iniciais ao padrão atual.
Outras campanhas e pilotos continuam ignorados. Caches Python permanecem descartáveis.
Reorganização autorizada em 17/09/2026: os cinco itens do plano de outputs foram
implementados. A campanha VIX foi movida, preservando bytes, para
`outputs/completas/ufes/alns/irace_final_vix_01/`; a exceção Git acompanha o novo caminho.
`irace_oficial_2400` fica em `outputs/parciais/ufes/alns/` (uma rodada encerrada e outra
sem encerramento). Manifestos/fontes antigos permanecem intocados. Consulte
`outputs/migracao_layout_20260917.json`, `outputs/README.md` e `docs/OUTPUTS_COMPACTOS.md`.
Novas campanhas declaram matriz antes de executar e são classificadas pelo catálogo.
Testes usam slots finitos `outputs/testes/<problema>/<algoritmo>/<finalidade>/`;
finalidades: sanidade, desempenho, diagnostico. Categorias não abrem pastas ilimitadas.
Registros ALNS V2 são lidos por `ler_registro`, inclusive ponteiros após consolidação;
não copiar o JSON isolado sem a coleção e não ler ponteiros como envelopes completos.
Preservar bytes, conferir manifesto e separar a semente da construção da seed ALNS.
Reorganização autorizada em 18/09/2026: os caminhos atuais seguem
`outputs/<ufes|itc>/<metodo>/<completas|parciais|em_andamento|testes>/`.
Construções isoladas usam `iniciais` no lugar do método; conjuntos compartilhados
ficam em `outputs/<problema>/iniciais/<conjunto>/`. As exceções Git de produção e
VIX acompanham os novos caminhos. Os caminhos citados nos registros datados acima
permanecem históricos; não reescrever manifestos, fontes ou inventários anteriores.
O inventário de 18/09 foi consultado na reorganização original. Manter aliases de leitura antigos.
Atualização de 22/09/2026: por decisão do autor, os inventários de migração de 18/09 e
22/09 foram removidos. O de 17/09 permanece. O índice de campanhas é opcional e só deve
ser gerado sob demanda; fechamento de pacotes não publica automaticamente em `results/`.
Não criar ambientes virtuais nem instalar dependências dentro de `outputs/`.
Usar `.venv` na raiz. Para testes genéricos, usar `scripts/manutencao/teste_rapido.py` e `{saida}`.

Atualização autorizada em 19/09/2026: novas campanhas não guardam `fontes/` nem
`fontes.zip`. Executam revisão Git commitada em cache temporário compartilhado fora
de outputs. Iniciais são compartilhadas por conteúdo e referenciadas com hash;
`construtivos/manifesto.json` V2 não implica a existência de `melhor.json` na campanha.
Resultados novos usam `colecao.sqlite3`; identificadores de execução são lógicos.
Usar `listar_registros`, `ler_registro` e `registro_existe`, sem exigir um JSON físico.
Os ZIPs de outputs foram explicitamente autorizados para exclusão, inclusive o da VIX;
consultar `docs/REGISTRO_REMOCAO_ZIPS_20260919.json`. Preservar os demais históricos.
Não criar commits automaticamente para contornar a exigência de revisão commitada.

## BRKGA

Implementação autorizada em 19/09/2026: `--metodo brkga`, com UFES como problema padrão.
Motor clássico de uma população: elites, cruzamento enviesado e mutantes, sem busca local.
Decodificadores determinísticos, dois genes por aula (prioridade e escolha na RCL).
Não usar sorteios dentro da decodificação. Compartilhar operações canônicas de cada
problema, não importar o motor/operadores ALNS para o BRKGA. UFES conserva suas seis
softs e capacidade hard; ITC conserva os quatro componentes oficiais UD2.
Classificar factibilidade, outras violações, faltantes e FO separadamente. Publicar somente
a melhor completamente factível; se nenhuma existir, guardar métricas sem grade final.
UFES com fixações exige `--referencia-fixas`: preserva período e docente da referência
salva, sala explícita obrigatória; não converte essa grade em população implicitamente.
Seeds da referência e do BRKGA são distintas. Registrar gerações, avaliações e tempo,
sem chamar gerações de iterações ALNS. Coleção compacta comum, envelope próprio.
Guia: `docs/BRKGA.md`. Configurações iniciais não são parâmetros sintonizados.

## Pesos UFES

CPLEX autorizado em 19/09/2026: `--problema ufes --metodo cplex`, configuração
`config/ufes/cplex.toml`, extensão `config/ufes/requirements-cplex-lock.txt`.
ALNS/BRKGA não importam DOcplex/CPLEX. A referência salva das fixações é obrigatória
quando há aulas fixas e não implica início MIP. `--inicio-mip` é uma variante explícita,
com hash e custo de origem registrados. Não relaxar hard para caber na licença.
As seis penalidades são exatas também com peso zero; toda incumbente publicada passa
pelo avaliador canônico e pela comparação dos componentes do modelo. Community resolveu
os casos pequenos, mas recusou a Toy completa e as quatro instâncias reais por tamanho.
Não declarar esses marcos resolvidos nem desempenho comparativo sem licença adequada.
Tempo limite, licença insuficiente e ausência de solução não provam inviabilidade.
Consulte `docs/CPLEX_UFES.md` para formulação, comandos e protocolo do piloto.

Fonte operacional obrigatória: config/ufes/pesos_soft.toml, seis nomes explícitos.
TXT/CTT mantêm pesos somente para registro. Não preencher ausências com padrões.
Congelar conteúdo e hash por campanha; mudanças valem para campanhas novas.

## Reprodutibilidade
Preservar e registrar sementes da construção e do ALNS, PYTHONHASHSEED,
instância, inicial salva, pesos, parâmetros, orçamento, versões e código.
Não sobrescrever linhas de base nem iniciais usadas por campanhas em curso.
Nunca modificar vários algoritmos simultaneamente durante um experimento
comparativo. Alterar um fator por vez, mantendo os demais controlados.
O estudo de operadores usa planejamento fatorial destrutivo x reparo, com
fatores explícitos e código congelado. Não confundir pares fixos com contribuição
marginal dentro do portfólio reativo. Usar "estudo fatorial" ou "sensibilidade".

## Conclusão de uma alteração
Para documentação, conferir caminhos e comandos contra o código e executar
`scripts/manutencao/verificar_consistencia_docs.py` e os testes documentais.
Usar [docs/README.md](docs/README.md) como índice dos guias. Registros datados,
manifestos e fontes congeladas não devem ser reescritos como se fossem o estado atual.

Executar testes pertinentes e, quando afetar o fluxo, uma rodada Toy_UFES.
Comparar com a linha de base; registrar FO por componente, factibilidade,
mudanças na solução, tempos e orçamento efetivamente executado.
Não ajustar expectativas para ocultar defeitos. Informar falhas existentes
e novas; não declarar a suíte aprovada quando houver falhas.
Atualizar documentação e formulação quando necessário e explicar o que
mudou, como foi validado e quais limitações permanecem.
