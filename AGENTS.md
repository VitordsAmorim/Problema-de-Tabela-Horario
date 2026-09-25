# Orientações para agentes

Dissertação de mestrado (PPGI/UFES) e artigo SBPO sobre tabela-horário universitária:
problema UFES com construtivos e ALNS com seleção reativa, ITC-2007 CB-CTT/UD2 como problema
separado, e BRKGA e MILP CPLEX como métodos de comparação. Prioridade: correção do modelo,
rastreabilidade e validade experimental. O índice dos guias é a seção Guias do
[README](README.md#guias); este arquivo traz só as regras que um agente não pode quebrar.

## Contexto de trabalho

- Duas máquinas usam o repositório: brisingr (desenvolvimento) e VIXNBK235659 (campanhas).
  Campanhas ignoradas pelo Git são transferidas à parte. Outro agente pode estar editando o
  mesmo checkout: conferir `git status` antes de começar e reler um arquivo antes de reescrevê-lo.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `timetable/cli.py` | Entrada única: `--problema ufes/itc`, `--metodo alns/brkga/cplex`, `--etapa construir/alns` |
| `timetable/problems/ufes/` | Modelo, parser, expansão, domínios, restrições, FO, solução e referência institucional |
| `timetable/problems/itc2007/cb_ctt/` | Modelo, parser, avaliação oficial e CLI próprios do ITC |
| `timetable/solver/construtivos/{ufes,itc2007}/` | Construtivos de cada problema |
| `timetable/solver/alns/{ufes,itc2007,selecao}/`, `mecanismos.py` | ALNS por problema; seleção reativa e mecanismos comuns sem regra de domínio |
| `timetable/solver/brkga/`, `timetable/solver/cplex/ufes/` | Motor BRKGA com decodificadores UFES/ITC; MILP UFES opcional |
| `timetable/experiments/` | Execução, iniciais, persistência, campanhas e revisões Git |
| `timetable/core/` | Caminhos e envelope de resultado; sem regras de problema |
| `config/ufes/`, `config/itc2007/cb_ctt/` | Execução, pesos, protocolos e configurações |
| `data/instances/`, `data/pacotes_instancias/ufes/` | Entradas e fontes institucionais |
| `tuning/irace/` | Cenários UFES, target, executores e sintonia ITC em `itc2007/` |
| `scripts/{dados,experimentos,analises,manutencao}/` | Executores por finalidade ([índice](scripts/README.md)) |
| `tests/` | Testes em três grupos ([como rodar](tests/README.md)) |
| `docs/` | Guias de execução, modelo, experimentos, parâmetros, ITC e métodos de comparação |
| `Artigo_Dissertacao/` | Artigo, dissertação e pseudocódigos de referência |
| `outputs/` | Resultados ([organização](outputs/README.md)) |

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
    --seed-construcao 42 --iters 740 --solucao-inicial outputs/ufes/solucoes_construtivas/testes/atual/iniciais/toy_UFES/melhor.json
.\.venv\Scripts\python.exe scripts/manutencao/validar_fluxo_acervo.py      # regressão Toy congelada
.\.venv\Scripts\python.exe scripts/analises/gerar_planilha_parametros.py
.\.venv\Scripts\python.exe scripts/manutencao/verificar_consistencia_docs.py
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py --categoria pytest --finalidade diagnostico -- python -m pytest -q -m rapido
.\tuning\irace\bin\run_irace.ps1 -Cenario alns_reativo_740_4inst -Iters 2 -Parallel 2 -Check
```

Toy com sementes 42 e 740 iterações: a CLI padrão (taxa 0,97, piso 0,05) vai de FO 40 a 25;
a regressão congelada (`razao_declinio=0.0476`) vai de 40 a 35. São configurações diferentes;
não alterar uma para coincidir com a outra. Instalação completa, segundo computador e
consulta de resultados: [docs/EXECUCAO_WINDOWS.md](docs/EXECUCAO_WINDOWS.md).

## Invariantes do código

**Assinatura do modelo.** `timetable/experiments/artefatos.py::assinatura_modelo` faz hash dos
bytes de `timetable/problems/ufes/{models,parsing,expansion,domain,constraints,evaluation,solution}/*.py`,
`timetable/core/*.py` e `timetable/solver/construtivos/ufes/{construtivo,candidatos,explosao,config}.py`.
As iniciais de produção têm a assinatura anterior à reorganização e só carregam porque a atual
é exatamente `MODELO_REORGANIZADO` (`timetable/problems/ufes/compatibilidade.py`). Qualquer byte
alterado nesses arquivos, inclusive comentário ou fim de linha (são LF pelo `.gitattributes`),
torna as iniciais incompatíveis e exige novo conjunto de iniciais e nova campanha. Só mexer neles
com decisão explícita do autor. Nunca acrescentar assinatura em `compatibilidade.py` para contornar.

**Iniciais.** O ALNS exige inicial salva e compatível e nunca reconstrói implicitamente.
Produção: `outputs/ufes/solucoes_construtivas/iniciais_producao_20260909/construtivos/`, com
`manifesto_iniciais_obrigatorio = true`. Nunca editar `melhor.json` nem `manifesto.json` para
aceitar divergência. Sementes de construção, ALNS e irace são campos distintos.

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
A penalidade interna por faltantes não entra na FO oficial. Respeitar `config/itc2007/cb_ctt/protocolo.toml`:
comp01 a comp07 treino, comp08 a comp14 validação, comp15 a comp21 avaliação final. Testes de
correção nas 21 não escolhem parâmetros. O piloto de sintonia não é conclusão competitiva.

**BRKGA** ([guia](docs/BRKGA_E_CPLEX.md#brkga)). Motor clássico sem busca local; decodificadores
determinísticos, sem sorteio, dois genes por aula. Não importar motor nem operadores do ALNS.
Classificar factibilidade, outras violações, faltantes e FO; publicar só a melhor factível.
UFES com fixas exige `--referencia-fixas`, que não vira população. Gerações não são iterações.
Configurações iniciais não são parâmetros sintonizados.

**CPLEX** ([guia](docs/BRKGA_E_CPLEX.md#cplex-ufes)). Extensão opcional
(`config/ufes/requirements-cplex-lock.txt`); ALNS e BRKGA não importam DOcplex. Penalidades
exatas também com peso zero; toda incumbente passa pelo avaliador canônico. A licença Community
recusa a Toy e as quatro instâncias reais: não relaxar hard para caber, não declarar resolução nem
desempenho comparativo sem licença adequada. Limite de tempo ou de licença não prova inviabilidade.

## Experimentos

Estado, protocolo, comandos e decisões em aberto: [docs/EXPERIMENTOS.md](docs/EXPERIMENTOS.md);
parâmetros e domínios: [docs/espaco_de_busca.md](docs/espaco_de_busca.md).

- Cenário UFES vigente: `alns_reativo_740_4inst` (10 parâmetros, 740 iterações). Treino:
  ALG_20232, ALG_20241, VIX_20232, VIX_20241. **Não há conjunto de teste UFES declarado**:
  não rodar avaliação final nessas quatro. Instância usada na sintonia nunca entra na avaliação
  final; se o pedido implicar isso, avisar o autor antes de executar.
- Metaheurística é estocástica: várias sementes, com média, desvio, melhor e pior; teste pareado
  não paramétrico (Wilcoxon para dois métodos, Friedman com pós-teste para vários); mesmo
  orçamento, hardware e instâncias; gap contra limite inferior ou melhor valor conhecido quando
  existir. Registrar semente, commit, parâmetros e ambiente de todo resultado.
- Campanha preservada roda revisão Git commitada: `timetable/experiments/revisoes.py` recusa
  mudanças não commitadas em `timetable`, `scripts`, `tuning/irace`, `config`, `data/instances`,
  `data/instances_historicas`,
  lock e `pyproject.toml`. Não criar commit para contornar, não mudar código nem dependências
  durante a campanha e não retomar campanha antiga com o código atual.
- Alterar um fator por vez. Pares fixos destrutivo × reparo são "estudo fatorial" ou
  "sensibilidade", não contribuição marginal no portfólio reativo. Piloto não é conclusão.
- O custo devolvido ao irace é $FO+10^6\cdot$faltantes, ou $10^{12}$ com violação hard
  (`tuning/irace/target_runner.py`), distinto da penalidade interna sintonizada.

## Dados

`data/instances/`, `config/ufes/pesos_soft.toml` e `data/pacotes_instancias/ufes/` são entradas
com bytes preservados (conversão de texto desligada no `.gitattributes`): não normalizar fim de
linha. Não inferir pesos, turnos, capacidades ou vínculos. VIX_20232 e VIX_20241 estão congeladas;
as instâncias novas são preliminares ([dados UFES](data/pacotes_instancias/README.md)).
Geradores de `scripts/dados/` reescrevem instâncias: não usá-los como teste nem durante campanha.

## Outputs e Git

- Layout `outputs/<problema>/<metodo>/{testes,campanhas,irace}/`, descrito em
  [outputs/README.md](outputs/README.md). Testes dos algoritmos usam `testes/{atual,falha}/`.
  Ferramentas internas usam `.tmp/testes/<problema>/<metodo>/`, com slots substituíveis
  (`sanidade`, `desempenho`, `diagnostico`) pelo gerenciador `scripts/manutencao/teste_rapido.py`
  e o marcador `{saida}`; não guardar dado científico único em slot de teste.
- Ler registros com `listar_registros`, `ler_registro` e `registro_existe`; identificadores são
  lógicos e não se copia ponteiro sem a coleção. Não criar ambiente virtual nem instalar nada em
  `outputs/`. Evidência científica não é apagada por idade ou tamanho; campanhas retiradas vão para
  `to_delete/campanhas/` pelo `--mover-originais`.
- No Git ficam, de `outputs/`, só o README, o inventário de 17/09, as iniciais de produção,
  `acervo/indice.json` e os ZIPs `acervo/ufes/irace_final_vix_01.zip` e
  `acervo/ufes/piloto_740_4inst_20260919_000406.zip`, além de `acervo/ufes/apoio_tmp.zip`
  (acervo auxiliar, sem certificação científica; exceções nominais do `.gitignore`).
  Não reescrever manifestos, fontes congeladas (`fontes/`) nem inventários de campanhas antigas;
  corrigir os consumidores. `scripts/rodar_campanha.ps1` preserva bytes recebidos: não editar e não
  usar seu padrão para retomar `irace_final_vix_01`.

## Testes

Cada teste pertence a exatamente um grupo, `rapido`, `integracao` ou `regressao`, declarado por
marcador; a coleta recusa grupo ausente ou duplicado. Arquivos `test_*.py` não importam outros
testes nem `conftest.py`; auxiliares ficam em `tests/apoio/` e fixtures congeladas em
`tests/fixtures/`. A CI (`.github/workflows/windows.yml`) roda os três grupos em Python 3.11.9.
Localmente, testes ITC exigem `g++`, os de CPLEX são pulados sem a extensão e a auditoria com irace
exige `Rscript`; skip não valida a integração. Comandos em [tests/README.md](tests/README.md).

## Documentação

Guias vigentes: `docs/` (execução, modelo, experimentos, espaço de busca, ITC, BRKGA e CPLEX),
`outputs/README.md`, `data/pacotes_instancias/README.md` e `docs/referencias/README.md`.
Quando o comportamento mudar, atualizar o guia do assunto e conferir comandos e caminhos contra o
código; não abrir relatório datado, backlog geral nem documento paralelo. Rodar
`scripts/manutencao/verificar_consistencia_docs.py`: ele confere números dos guias, do parágrafo
de limitações do artigo e dos comentários dos cenários, os links locais e a existência de uma
única ficha de parâmetros em `docs/`. Os guias descrevem só o estado atual: não acrescentar
narrativa de mudanças, datas de refatoração nem valores antigos. Histórico de decisões e
documentos retirados ficam no Git (o antigo `CHANGELOG.md` está na revisão `464d1c3`). Não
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
