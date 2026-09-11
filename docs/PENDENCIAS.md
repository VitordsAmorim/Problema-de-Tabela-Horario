# Situação do desenvolvimento, 09/09/2026

> **11/09/2026 — ciclo de vida dos resultados implementado.** Congelamento do
> irace, fechamento de pilotos/irace, reexportação sem solver, diagnósticos
> opcionais, publicação seletiva e comandos de cópia/restauração estão em
> [ACERVO_RESULTADOS.md](ACERVO_RESULTADOS.md). JSONs canônicos preservados.
> Falta escolher o destino externo e fazer a primeira cópia independente; não
> houve exclusão de originais nem transferência para a nuvem. Formatos históricos
> não compatíveis com o fechamento novo continuam conservados como históricos.

> **Decisão posterior: períodos vagos adotados em produção.** A fórmula agora
> conta cada período vazio entre aulas consecutivas do professor, por dia;
> zero/uma aula custa zero. A variante é `periodos_vagos`, com a chave
> `janelas_professor` e peso 50 preservados. V3 foi movida para `legacy`.
> A discussão de isenção do horário 2 foi encerrada pela aprovação da fórmula.
> Novas iniciais usam `outputs/campanhas/iniciais_producao_20260909/construtivos`.
> Ver [migração e validação](PERIODOS_VAGOS_20260909.md).

> **Correções autorizadas em 09/09/2026:** turnos sobrepostos agora são
> rejeitados; sobrecarga usa manhã/noite por nome (sem substituir noite por
> tarde); horário modal desempata pelo menor índice; alocar/desalocar protegem
> as chaves de ocupação antes de qualquer mutação. A nomenclatura da métrica
> docente passou a "Aulas isoladas do professor"; a fórmula de períodos vagos
> continua em discussão. Ver [contratos e validação](CONTRATOS_DOCENTES_20260909.md).

> **Atualização de 09/09/2026, auditorias e reprodutibilidade.** Três auditorias
> de leitura foram feitas em 09/09 e nenhuma delas alterou o repositório. Este
> arquivo é o ponto único de backlog; as auditorias são a evidência.
> Ver a seção "Achados de 09/09/2026" abaixo.
>
> **Entrando no projeto agora, ou passando o contexto para outra pessoa ou outra
> IA?** Leia [docs/HANDOFF_20260909.md](HANDOFF_20260909.md): contrato de
> reprodutibilidade, números medidos com procedência, armadilhas do repositório,
> achados técnicos que mudam o texto e o plano P1 a P5, num arquivo só. É registro
> datado; as pendências correntes continuam sendo as deste arquivo.

> **Atualização de 08/09/2026, pesos e recursos:** perfil único obrigatório
> `config/pesos_soft.toml` adotado; os sete arquivos registram os mesmos pesos.
> VIX_20262 recebeu 10 salas e 4 laboratórios. A ausência de recursos deixou
> de ser pendência, mas a instância permanece em construção e fora dos estudos.
> `min_dias_trabalho` não será exigido, por decisão explícita do autor.
> As próximas campanhas precisam usar novas iniciais e a ponderação unificada.
> [Detalhamento](PESOS_UNIFICADOS_20260908.md).

O backlog anterior foi preservado em
[legacy/documentos_antes_20260908/docs/PENDENCIAS.md](../legacy/documentos_antes_20260908/docs/PENDENCIAS.md).
Resultados e afirmações desse arquivo pertencem às versões indicadas em cada registro.

## Escopo desta atualização

1. Vínculos curriculares repetidos: rejeitados pelo leitor.
2. Identificadores globais de recursos: colisões entre sala e laboratório rejeitadas.
3. Validação estrutural e numérica: implementada, com testes de entradas inválidas.
4. Progresso e Ctrl+C: incumbente salva como execução interrompida; retomada exata ainda não implementada.
5. Avaliação incremental: seis deltas e comparação com o cálculo completo; perfis pareados preservados.
6. Orçamento e transferência: estudo concluído de 200/740/1500; referência mantida em 740; elite histórica reavaliada separadamente.
7. Linha de base ampliada: 60 rodadas em quatro instâncias, cinco sementes e três horizontes; todas factíveis e sem cortes. Mais 24 rodadas pareadas de transferência concluídas.
9. Artigo e dissertação: reescritos e compilados, com tabelas geradas dos JSONs; artigo com 8 páginas (limite 14), dissertação com 26.
10. Dependências e verificação: `requirements-lock.txt`, hashes dos fontes no JSON e CI Windows.

Os resultados executados, comandos, contagens de testes e limitações ficam em
[ATUALIZACAO_20260908.md](ATUALIZACAO_20260908.md).
A existência de um workflow não significa que já foi executado no GitHub.

## Pendências e reabertura do item 11

- **Item 8 — dados e decisões institucionais.** Não alterar pesos, vínculos ou
  instâncias por inferência. A oferta VIX_20262 recebeu recursos, mas ainda tem dados institucionais pendentes;
  ALG_20261 mantém as pendências de capacidade, turnos e fixações já documentadas.
  Os responsáveis precisam confirmar essas informações antes de inclusão no estudo.
- **Item 11 — reaberto pelo autor.** Implementada a mobilidade de sala das aulas
  fixas sem sala explícita, preservando horário e docente da inicial. Salas
  explícitas continuam obrigatórias em todas as instâncias. O script de ablação
  foi corrigido e validado na Toy; a campanha de treinamento ainda está pendente.
  Ver [política, testes e comandos](FIXAS_E_ABLACAO_20260908.md).
  Ampliação do portfólio, seleção alternativa e limpeza abrangente continuam
  adiadas. Não promover várias alterações no mesmo experimento comparativo.
- **Próximos experimentos:** a ordem passou a ser a do plano P1 a P5 da auditoria
  do solver de 09/09, porque P1 (custo por iteração) destrava as decisões de
  orçamento: **P1** reduzir o custo por iteração; **P2** instrumentação e sinal de
  crédito da seleção reativa; **P3** integridade do que vai à tabela (gap contra
  melhor valor conhecido, teste pareado, defaults de `alns_search`); **P4** limpeza
  do código morto, com o repositório congelado antes; **P5** formulação formal e
  dados. Só depois: ablação no treino, decisão do portfólio, confirmação do
  orçamento, nova sintonia e experimentos definitivos. Atualizar os textos
  distinguindo os resultados anteriores dos obtidos com a política nova.
- **Comparação com a grade oficial da UFES:** o procedimento e as limitações
  metodológicas estão implementados, mas salas oficiais,
  efeito da malha de duas horas, validação institucional das ocorrências e análise
  com múltiplas sementes permanecem pendentes. Ver
  [registro específico](COMPARACAO_REFERENCIA_UFES.md#pendências-para-retomada-futura).
  A decisão semântica já está tomada: somente `MATUTINO` + `NOTURNO` formam os
  extremos; `VESPERTINO` não pode ser usado como substituto de `NOTURNO`.

## Protocolo de sintonia vigente

**Espaço de busca:** **10 parâmetros** no cenário `alns_reativo_740`.
Nenhum parâmetro condicional: as 10 declarações pertencem à configuração.
O período B agora varia entre 80 e 140; kappa entre 1 e 10. Piso fixo em 3,
ruído de prioridade inclui zero e fração de piora é logarítmica.
O espaço hoje está em **10 parâmetros** (eram 9 até 10/09).
Piloto preparado: 12 configurações, cinco sementes, duas instâncias de treino,
740 iterações. Aguardar a execução pelo autor para avaliar limites, custo e sinal.
O cenário antigo e as campanhas históricas foram preservados.
Ver `tuning/irace/README.md` e `docs/AVALIACAO_PARAMETROS_IRACE_20260910.md`.

## Limitações que permanecem explícitas

- Poucas instâncias; variação de sementes não comprova generalização entre instituições.
- A comparação é condicionada à construção salva; ainda não mede várias iniciais.
- O teto de tempo é verificado entre iterações, não é um prazo rígido.
- Ctrl+C preserva a incumbente; não salva o estado inteiro para retomada exata.
- A verificação automatizada é evidência de correção, não uma prova formal.

## Achados de 09/09/2026

Três auditorias de leitura, nenhuma alteração de algoritmo. Registros completos no
projeto do Claude (`claude/auditoria_solver_20260909.md`,
`claude/auditoria_restricoes_20260909.md`, `claude/runbook_windows_20260909.md`,
`claude/auditoria_documentacao_20260909.md`). O que muda o texto:

- **`janelas_professor` não mede janela, mede isolamento.** A v3 conta aulas
  isoladas, então um ou dois horários ociosos entre dois blocos custam **zero**.
  Está fixado em teste (`CASOS_SOFT`, `[(0,0),(0,1),(0,4),(0,5)] -> 0`), logo é
  especificação e não defeito, mas o nome e o peso 50 apontam para outra coisa.
  Renomeada para "Aulas isoladas do professor" em função, texto e planilhas;
  os identificadores históricos são preservados. A alternativa da pasta
  `legacy/evaluation_janelas/` chama-se "Períodos vagos entre aulas do professor".
  **Resolvido:** adotada a contagem linear de períodos vagos, inclusive entre
  turnos, sem isenções implícitas. Falta executar os experimentos definitivos
  sob a nova FO; os registros anteriores permanecem históricos.
- **`P_i` e `M_i` exportados têm escopos temporais diferentes** (`prob` do último
  segmento, `fo_media` do run inteiro), então a tabela de operadores não reproduz
  as equações da seleção reativa e a ordenação chega a se inverter. É
  instrumentação, não busca. Parte já tratada no commit `cd65713`.
- **80% do tempo por iteração está em avaliação completa evitável**, com o
  incremental medido 20,5 vezes mais barato. Base do P1; parte já tratada no
  commit `cd65713`, que preservou a trajetória (verificado: 14 séries idênticas).
- **Nenhum gap contra melhor valor conhecido ou limite inferior** em `timetable`,
  `scripts` ou `tuning`. Todos os resultados são custo absoluto.
- **Turnos sobrepostos: corrigido.** O leitor rejeita intervalos sobrepostos,
  inclusive fronteiras compartilhadas e intervalos contidos. As sete entradas
  atuais passam. Sobrecarga identifica Mat/M/Matutino/Manhã e Not/N/Noturno/Noite
  pelos nomes, sem distinção de caixa e acentos, sem inferência pela posição.
- **`periodo_modal`: corrigido.** Menor horário entre as modas empatadas;
  a penalidade permanece igual. Teste compara a mesma grade em ordens distintas.
- **Índices de ocupação: corrigido.** Alocar verifica todas as ocupações e
  desalocar verifica seus proprietários; rejeições não deixam mutações parciais.
  A certificação independente continua detectando corrupção externa à API.

### Reprodutibilidade

- **A versão do interpretador faz parte do contrato, e não estava declarada
  assim.** Medido na Toy, semente 42, 740 iterações, commit `f7148ea`: CPython
  3.11 dá FO final 35 com 12 aulas alteradas, CPython 3.10.12 dá 25 com 13. Os
  quatro construtivos são idênticos nos dois, logo a divergência está dentro do
  ALNS. Não misturar registros de 3.10 e 3.11. **Decisão pendente:** estreitar
  `requires-python` de `>=3.10` para `>=3.11`.
- **`--fechar` está quebrado em Python 3.10.** A reavaliação congelada roda o
  subprocesso com `-I`, que corta o user site-packages, e em 3.10 o pacote
  depende de `tomli`. Cinco testes de `tests/test_fechamento_campanha.py` falham
  por isso, e por nada mais. Resolvido junto com a decisão acima.
- **O commit não identifica o código executado; o `fontes_digest` identifica.**
  Nos 28 registros de `outputs/execucoes/`: `dirty = true` em 26, `null` em 2 e
  `false` em nenhum. No commit `d95e8f0` existem **3 digests de fontes distintos**
  e em `3b9fa77`, 2. Recomendações: promover `fontes_digest` a identidade primária
  do código; estender `fontes_sha256` além de `timetable/**/*.py`, que hoje não
  cobre `config/`, `scripts/` nem `tuning/`; e distinguir limpo, sujo e
  indeterminado em vez de gravar `dirty = null` quando `git status` estoura o
  timeout de 5 s (medido: 11,02 s neste repositório).
- **15 dos 28 registros não têm `fontes_digest`** (schema antigo, os mesmos com
  `dependencias` vazio): código não identificável. **Levantar, antes de escrever
  resultados, se algum deles alimenta tabela do artigo.**
- **O campo `dependencias` não descrevia o lock.** A `.venv` tinha 74
  distribuições contra 36 do `requirements-lock.txt`, 27 das quais na árvore do
  `streamlit 1.57.0`, e nenhum pacote do lock dependia de qualquer excedente.
  A interface web foi aposentada e a `.venv` foi recriada a partir do lock em
  09/09/2026. Recomendação em aberto: gravar no snapshot `sys.executable`,
  `sys.prefix`, `sys.base_prefix`, `lock_sha256` e a lista de dependências fora
  do lock, com aviso quando não estiver vazia.

### Documentação

- `docs/EXECUCAO_WINDOWS.md`, `README.md` e `docs/FECHAMENTO_CAMPANHAS.md`
  corrigidos em 09/09: contagem de testes, FO da Toy e o caminho das iniciais,
  que estava com três literais diferentes em três arquivos. O caminho agora é
  citado como `[execucao].dir_construtivos` do `config/experimento.toml`, não
  repetido.
- Seis registros datados receberam cabeçalho "Não atualizar", para separar
  registro de documento vivo.
- `docs/CONTINUACAO_PROJETO.md` foi arquivado em `docs/historico/`.
- **Feito em 09/09/2026.** Suíte reexecutada na `.venv` recriada, CPython 3.11.9,
  commit `cd65713`: **352 aprovados e 1 skip**, 77,3 s. O skip é
  `tests/test_irace_windows.py`, que exige `pwsh.exe`, o PowerShell 7, ausente
  nesta máquina; instalá-lo fecha em 353 e é recomendável antes da próxima
  campanha de irace, porque o lançador o usa. As cinco falhas de
  `test_fechamento_campanha.py` desapareceram, confirmando na prática que eram
  artefato do Python 3.10.
- **Feito em 09/09/2026.** `.venv` recriada do lock com o CPython 3.11.9 da
  Microsoft Store, que é o mesmo interpretador dos registros anteriores.
  Conferido no registro: `dependencias` com 39 entradas,
  `dependencias_fora_do_lock` vazio, `streamlit` ausente. Descoberta ao recriar:
  **o launcher `py` não existe nesta máquina**, porque a Store não o registra, e
  o bloco de instalação dos documentos dependia dele. Corrigido no README, no
  AGENTS.md e no `docs/EXECUCAO_WINDOWS.md`, que agora resolvem o interpretador
  pelo caminho. Nenhum lançador do projeto usa `py`.
- **Pendente, decisão:** estender `scripts/verificar_consistencia_docs.py` para
  conferir a contagem de testes. O docstring do próprio script exclui números de
  medição do seu escopo, então isso é mudança de escopo e não correção.
- **Decidido em 09/09/2026:** `docs/banco_dados.md` foi retirado para
  `to_delete/banco_dados.md`. Eram 809 linhas sobre uma persistência futura em
  banco que não entra na dissertação nem no artigo, e nada no código referenciava
  o documento. Preservado, não apagado.
- **Decidido em 09/09/2026:** `requires-python` estreitado de `>=3.10` para
  `>=3.11`, e `tomli` saiu das dependências. Os fallbacks `tomllib -> tomli` que
  restam em seis arquivos são ramo morto e ficam para a limpeza P4, porque editar
  `timetable/**/*.py` muda o `fontes_digest` gravado nos registros.
- **Decidido em 09/09/2026:** `timetable/utils/config_snapshot.py` passou a
  gravar `estado_working_tree` (`limpo`, `sujo`, `indeterminado`) com `motivo`,
  timeout de git de 60 s parametrizável por `TIMETABLE_GIT_TIMEOUT_S`, e no bloco
  `ambiente` o interpretador, os prefixos, `em_virtualenv`, `lock_sha256`,
  `dependencias_fora_do_lock` e `timetable_instalado`, com aviso em stderr quando
  a verificação não fecha. `dirty` continua gravado, derivado, para os 28
  registros antigos seguirem legíveis.
- **Atenção, consequência do item acima:** o patch altera um arquivo de
  `timetable/`, logo altera o `fontes_digest`. A campanha
  `outputs/campanhas/fatorial_treino_planejado_20260909` foi planejada em 09/09
  15:52 e **não tem rodada gravada**; ela executa a cópia congelada em `fontes/`
  (verificado: o script congelado se relança com `RAIZ = <campanha>/fontes`),
  então não quebra. Mas o `dependencias.txt` dela foi congelado com a `.venv`
  contaminada, 72 linhas, `streamlit` incluído. **Replaneje essa campanha depois
  de recriar a `.venv`**, para que o ambiente congelado corresponda ao que roda.
