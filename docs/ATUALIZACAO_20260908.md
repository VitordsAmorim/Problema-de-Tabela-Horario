# Correções e avaliação — 08/09/2026

> **Registro datado de 08/09/2026. Não atualizar.** Os números aqui descrevem
> aquele momento, inclusive a contagem de testes (234) e a suíte de então.
> Estado atual: [README](../README.md) e [EXECUCAO_WINDOWS](EXECUCAO_WINDOWS.md);
> pendências em [PENDENCIAS](PENDENCIAS.md).

Escopo autorizado: itens 1–7, 9 e 10. Dados e decisões institucionais (8),
ablação/expansão do portfólio e manutenção ampliada (11) permanecem excluídos.
Nenhuma instância ou peso suave foi alterado.

## Alterações implementadas

| Item | Alteração | Implementação e evidência |
|---|---|---|
| 1 | Rejeição de vínculos curriculares repetidos | `validar_instancia`, `timetable/parsing/validacao.py`; contratos do parser |
| 2 | Identidade global de recurso | Interseção SALAS/LABS rejeitada pelo mesmo validador |
| 3 | Leitura estrita e validação de campos | `load_ctt`, UTF-8/BOM, seções, números, turnos, pesos suaves, referências e quantidade de fixações; `tests/test_validacao_entrada.py` |
| 4 | Progresso e salvamento por Ctrl+C | `alns_search`, `run_instance` e `cli.main`; `tests/test_interrupcao.py` |
| 5 | Deltas de seis penalidades | `InsercaoIncremental`, `_custo_insercao_alns` e melhor inserção; `tests/test_incremental_real.py` |
| 6 | Comparação de horizontes e transferência | `scripts/estudo_reprodutivel.py`; 200/740/1500, iniciais e sementes controladas |
| 7 | Linha de base nas quatro instâncias | JSON por repetição, manifesto, fontes congeladas, agregação por instância |
| 9 | Textos coerentes com a implementação | Artigo e capítulos 1–5; números gerados por `scripts/relatar_estudo.py` |
| 10 | Dependências e identidade da execução | `requirements-lock.txt`, hashes no snapshot, `.github/workflows/windows.yml` |

O cálculo incremental verifica um snapshot de tamanho linear e só calcula os
deltas das entidades atingidas. Não se reivindica custo constante global.
A avaliação completa continua responsável por verificar as candidatas e a grade final.
No modo de referência, uma inserção temporária é removida em `finally`.

O tratamento de interrupção cobre o reparo, o fim da iteração e a cópia de uma
nova incumbente. A avaliação publicada corresponde à grade realmente restaurada.
`execucao_status` descreve a execução; `status` descreve a factibilidade da grade.
O processo sai com 130 e não inicia a instância seguinte. Não há retomada exata
do RNG, temperatura e distribuições. O teto de tempo é verificado entre iterações.

## Validação do ambiente e do comportamento

- Python 3.11.9, Windows; `PYTHONHASHSEED=0`.
- Suíte no ambiente do projeto: 233 aprovados e 1 xfail antes do teste adicional
  de interrupção durante a cópia. Os quatro testes de interrupção passaram depois.
- Instalação nova em `outputs/ambientes/validacao_20260908`, a partir do lock e
  `pip install --no-deps -e .`: **234 aprovados, 1 xfail**; `pip check` sem problemas.
- O xfail é exclusivamente `VIX_20262.txt`, sem salas/laboratórios; é uma pendência
  institucional preservada, não um teste desabilitado para esconder regressão.
- A primeira coleta de testes teve uma importação incorreta no teste novo;
  foi corrigida para `timetable.models.problema`. O log da falha foi preservado.

Evidências:

- `outputs/validacao_20260908/{pytest.log,junit.xml}`;
- `outputs/validacao_20260908/{ambiente_limpo.log,ambiente_limpo.xml}`;
- `outputs/ambientes/{instalacao_20260908.log,pacote_20260908.log}`.

A CI foi configurada e seus passos de instalação/testes foram executados
localmente no Windows. Não foi disparada execução remota no GitHub.

## Regressão Toy

Comandos executados na raiz:

```powershell
$env:PYTHONHASHSEED = "0"
python -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42 --dir-construtivos outputs/validacao_20260908/iniciais
python -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42 --dir-construtivos outputs/validacao_20260908/iniciais
```

Foi utilizado o executável `.venv/Scripts/python.exe`.
Resultado: **FO 6 → 5**, 740 iterações, oito aulas alteradas e zero violações
duras. Inicial, final e trajetória coincidem exatamente com o JSON da linha de
base de 07/09. A comparação está em
`outputs/validacao_20260908/comparacao_baseline_toy.json`.
O tempo observado foi 19,2 s, com estudos paralelos em execução; não se usa esse
tempo para estimar aceleração contra a linha de base anterior.

## Perfil pareado

```powershell
python scripts/estudo_reprodutivel.py --modo perfil --instancias ALG_20232 VIX_20232 --saida outputs/perfil_20260908 --workers 1
```

| Instância | Completo (s) | Incremental (s) | Razão |
|---|---:|---:|---:|
| ALG_20232 | 121,93 | 15,14 | 8,05 |
| VIX_20232 | 104,79 | 14,50 | 7,23 |

São 20 iterações, semente 42, mesmo estado inicial e cProfile ligado em ambos
os tratamentos. Trajetórias e estados completos coincidiram. Os arquivos `.prof`,
logs, JSONs e fontes estão em `outputs/perfil_20260908`. Esses fatores são
medições perfiladas locais, não uma garantia de aceleração em qualquer instância.

## Experimentos ampliados

```powershell
python scripts/estudo_reprodutivel.py --modo orcamentos --saida outputs/estudo_20260908 --workers 4
python scripts/estudo_reprodutivel.py --modo orcamentos --config config/transferencia_historica_137.toml --instancias ALG_20232 VIX_20232 --seeds 42 43 44 --saida outputs/transferencia_20260908/treino --workers 2
python scripts/estudo_reprodutivel.py --modo orcamentos --config config/transferencia_historica_137.toml --instancias ALG_20241 VIX_20241 --seeds 42 43 44 --iters 740 --saida outputs/transferencia_20260908/teste --workers 2
python scripts/relatar_estudo.py
```

A matriz principal contém quatro instâncias × cinco sementes × três horizontes.
Inicial fixa de semente 42, ALNS 42–46, treino 2023/2, teste 2024/1.
As buscas utilizam uma cópia congelada: a formatação e o tratamento adicional
de interrupção no checkout após o início não alteraram os processos em andamento.
Nenhum tratamento do estudo interrompe voluntariamente a busca.

A elite histórica 137 foi extraída do Rdata da campanha de 04/09, concluída em
07/09. CSV, resumo da extração e TOML separado preservam sua origem.
O Rscript emitiu avisos de locale `C.UTF-8`, mas concluiu a extração e seus nove
valores coincidem com a elite 137 do log. Não se trata de uma nova sintonia do
solver corrigido. O padrão de produção não foi substituído pela elite histórica.

As tabelas são geradas por `scripts/relatar_estudo.py`, que reavalia cada estado
inicial/final e rejeita matrizes incompletas no modo final. Os tempos da matriz
são de parede com concorrência; conclusões de qualidade usam pares de sementes.
A consolidação final é produzida em `outputs/estudo_20260908/analise_validada.json`.
A comparação pareada das configurações fica em `transferencia_validada.json`
no mesmo diretório. O gerador também confere os prefixos das trajetórias entre
200/740 e 1500 iterações: mesma inicial, semente, operadores e decisões até o corte.

## Documentos e preservação

Os textos anteriores foram copiados para `legacy/documentos_antes_20260908`.
Foram removidas do texto corrente as alegações de comparação manual indisponível,
ablação não executada, reaquecimento ativo e resultados construtivos históricos
apresentados como resultados do novo solver. Exemplos do template da dissertação
foram substituídos por conteúdo do projeto; conteúdo pessoal existente foi preservado.

A referência de Kiefer foi conferida no
[registro primário da Universidade de Viena](https://ucrisportal.univie.ac.at/en/publications/adaptive-large-neighborhood-search-for-the-curriculum-based-cours/):
primeiro nome Alexander, DOI `10.1007/s10479-016-2151-2`.
As referências de seleção reativa e sintonia foram conferidas no
[periódico da INFORMS](https://pubsonline.informs.org/doi/pdf/10.1287/ijoc.12.3.164.12639)
e na [página dos autores do irace](https://mlopez-ibanez.github.io/irace/).

O MiKTeX não iniciou dentro do sandbox de arquivos; a compilação funcionou ao
permitir acesso ao cache local de fontes. Não houve mudança da lógica do solver
para contornar esse erro de ambiente.


## Verificação final do fluxo Windows

- Mais 14 testes de fluxo/interrupção/documentação passaram após a inclusão do
  progresso por construtivo; 13 testes de irace/fluxo/documentação passaram após
  centralizar o diretório das iniciais.
- As cinco iniciais padrão foram preparadas em `outputs/construtivos_20260908`.
  O diretório anterior não foi modificado. CLI, target-runner e carregador padrão
  das ferramentas consultam o caminho da configuração.
- `run_irace.ps1 -Cenario alns_proposto -Iters 2 -Parallel 2 -Check` concluiu com
  `Check successful`: três avaliações reais, log em
  `outputs/validacao_20260908/irace_check.log`.
- A comparação estrutural dos fontes confirmou os mesmos mecanismos de decisão
  nos nove módulos centrais da matriz congelada e do checkout final. Foram
  desconsiderados docstrings, imports/anotações e a guarda adicional de avaliação
  após interrupção. É uma conferência de diferenças, não uma prova formal:
  `outputs/validacao_20260908/equivalencia_fontes_estudo.json`.


## Conferência documental e comandos adicionais

A suíte completa foi repetida após a integração documental: **234 aprovados,
1 xfail em 98,22 s**, no ambiente limpo. Logs finais:
`outputs/validacao_20260908/ambiente_limpo_final.{log,xml}`.

A reescrita do README do irace fez falhar seis âncoras textuais antigas, e uma
mudança de comentário do cenário tornou a ficha derivada anterior desatualizada
pela verificação de data. O JUnit dessa falha foi preservado em
`outputs/validacao_20260908/documentacao_final.xml`. As âncoras passaram a verificar
as afirmações da nova redação; o catálogo foi regenerado pelo programa existente,
com o anterior movido para `legacy/documentos_antes_20260908/docs`.
Os cinco testes de documentação/irace passaram depois; não houve alteração das
expectativas de restrições ou de trajetória para aceitar um resultado incorreto.

A CI gera o catálogo antes da suíte, pois arquivos XLSX gerados não são versionados.
O README e AGENTS registram essa preparação para clones novos. Se já existir uma
ficha de outra data em `docs`, arquive a anterior antes de gerar a nova; o
verificador rejeita duas fichas correntes concorrentes.

O script simplificado de orçamento foi verificado com:

```powershell
python scripts/avaliar_orcamentos.py --instancias data/instances/toy_UFES.ctt --sementes 42 --orcamentos 2 --teto-s 60
```

Ele carregou a inicial configurada, cumpriu 2/2 iterações e preservou FO 6 e
factibilidade. Registro `outputs/execucoes/toy_UFES/20260908_014331_988134_seed0_s42_i2.json`.

Equipamento: Intel Core i5-1334U, dez núcleos, doze processadores lógicos e cerca
de 16 GB de RAM. Consulta de hardware em `outputs/validacao_20260908/hardware.json`.
O acesso WMI foi bloqueado no sandbox e funcionou com a permissão de leitura do
ambiente; não foi necessário alterar o projeto para essa consulta.


## Resultados finais e decisão de orçamento

**84 execuções reais concluídas e revalidadas:** 60 da matriz principal e 24 de
transferência. Todas as iniciais/finais foram factíveis e todos os orçamentos
foram cumpridos. Os 40 pares de prefixos de trajetória (200/740 contra 1500)
coincidiram em todos os campos registrados, incluindo escolhas e aceitação.
Os quatro perfis completos/incrementais são evidências adicionais separadas.

A tabela abaixo usa as cinco sementes da configuração corrente, com 740 iterações:

| Instância | FO inicial | FO final média | Melhor FO final | Redução média |
|---|---:|---:|---:|---:|
| ALG_20232 | 1635 | 1277 | 1250 | 21.90% |
| VIX_20232 | 18 | 11 | 11 | 38.89% |
| ALG_20241 | 400 | 132 | 120 | 67.00% |
| VIX_20241 | 22 | 12 | 12 | 45.45% |

Mantidos **740 passos** como referência de produção. No treino ALG_20232, a
média passou de 1277 para 1267 com 1500 passos (ganho adicional de 0,78%); em
VIX_20232 permaneceu 11. O perfil de 1500 passos fica disponível, sem alegação
de que 740 seja ótimo ou suficiente para qualquer instância.

A elite histórica 137 reduziu a FO média pareada em 6,67 pontos no treino
ALG_20232 e em 10 pontos no teste ALG_20241, com 740 passos; empatou nas duas
instâncias VIX nesse horizonte. Houve também sementes com piora e somente três
sementes por instância no confronto. Ela foi mantida no TOML separado. Não foi
executada uma nova campanha completa de irace; o comando recomendado para
uma campanha voltada à produção é `run_irace.ps1 -Cenario alns_proposto -Iters 740`.
O check real de integração e a reavaliação histórica não são apresentados como
substitutos de uma nova sintonia completa.

## PDFs finais

- Artigo: **8 páginas**, incluindo referências; limite solicitado: 14.
- Dissertação: **26 páginas** nesta versão, incluindo elementos iniciais.
- Compilações concluídas com código zero, sem referências indefinidas nem
  caixas ultrapassando as margens. Avisos de pacotes antigos do template continuam
  registrados; não houve migração ampla do template.
- Todas as páginas foram renderizadas e conferidas com Poppler. A prévia do
  PDFium omitia alguns cabeçalhos; a confirmação com Poppler mostrou o PDF correto.
- Ficha catalográfica e dedicatória foram separadas; a ficha continua explicitamente
  provisória até a confirmação da biblioteca. Não se criou uma aprovação fictícia.
- Contagens e hashes dos PDFs entregues:
  `outputs/pdfqa_20260908/final_poppler/verificacao.json`.

Comandos executados em cada diretório LaTeX:

```powershell
latexmk -pdf -interaction=nonstopmode -halt-on-error tabela_horario.tex
latexmk -pdf -interaction=nonstopmode -halt-on-error dissertacao-vitor_amorim.tex
```

Os textos e resultados já refletem o método corrente. A validação institucional
dos dados (8), ablação/manutenção ampliada (11) e a finalização acadêmica junto
à orientação continuam distintas das correções implementadas nesta atualização.
