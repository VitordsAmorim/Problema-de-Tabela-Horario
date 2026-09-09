# Aulas fixas e ablação de operadores — 08/09/2026

> **Registro datado de 08/09/2026. Não atualizar.** A política de aulas fixas
> continua vigente; as contagens de teste (57, 258 mais 1 xfail) são daquele dia.
> Estado atual: [EXECUCAO_WINDOWS](EXECUCAO_WINDOWS.md). O estudo fatorial de 09/09
> está em [ESTUDO_FATORIAL_E_AVALIACAO_20260909](ESTUDO_FATORIAL_E_AVALIACAO_20260909.md).

## Política confirmada pelo autor

Em qualquer TXT/CTT, uma entrada de `AULAS_FIXAS` preserva dia e horário.
Se o campo de sala estiver preenchido, o recurso indicado também é obrigatório.
Se estiver ausente, o ALNS pode trocar a sala, respeitando tipo, capacidade,
ocupação e todas as demais restrições. Isso inclui as 17 salas explícitas de
VIX_20232: continuam obrigatórias. Os arquivos de instância não foram alterados.

O professor da aula fixa é o escolhido na solução inicial salva e permanece
inalterado durante o ALNS. A escolha é por aula atômica. O formato não possui
um campo docente na linha de fixação; quando há docentes elegíveis alternativos,
a construção escolhe um deles. Uma fixa inicialmente ausente com um só docente
usa essa referência; com vários docentes, o ALNS exige completar a construção,
pois não existe uma escolha inicial a preservar.

A indisponibilidade implementada é a da disciplina no período, como especificada
na entrada. Não foi criada uma nova restrição de calendário individual de sala.

## Implementação e verificação

- `models/aula.py` e `expansion/expandir_aulas.py`: preservam a sala explicitamente
  indicada na aula atômica (`sala_fixa`).
- `solution/fixacoes.py::vincular_professores_fixos`: estabelece referências
  docentes e rejeita tentativa de redefinir uma referência existente.
- `solver/alns.py::alns_search`: vincula o docente antes de iniciar a busca.
- `solver/alns_destroy_ops.py::_eh_removivel`: libera uma fixa sem sala explícita
  somente depois de estabelecer sua referência docente. O construtivo continua
  protegendo fixas durante explosões; a ampliação é apenas no ALNS.
- `constraints/hard_checks.py::violacoes_hard` e
  `evaluation/avaliador.py::Avaliador.checar_hard`: verificam a referência docente;
  período e sala explícita continuam sendo verificados pela regra canônica
  `constraints/alocacao.py::violacoes_alocacao`.
- `utils/solution_serializer.py` e `experiments/artefatos.py`: persistem e validam
  `professores_fixos`, inclusive quando a aula foi removida temporariamente.
- `tests/test_fixas_mobilidade_sala.py`: 40 casos, incluindo os 16 destrutivos,
  os 11 reparos, swap/relocate, indisponibilidade, recursos, docente alternativo,
  persistência e equivalência exata dos seis deltas e da trajetória.
- `tests/test_sensibilidade_operadores.py`: 17 casos sobre isolamento de um fator,
  parâmetros do TOML, separação treino/teste e rejeição de pares incomparáveis.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
python -m pytest tests/test_fixas_mobilidade_sala.py tests/test_sensibilidade_operadores.py -q
```

Resultado: **57 testes aprovados**. A suíte completa anterior à inclusão dos
últimos 33 casos terminou com **258 aprovados e 1 xfail** em 58,68 s. Os 33 casos
adicionais foram depois executados no conjunto de 57 acima. O xfail continua
sendo VIX_20262 sem salas/laboratórios. Nenhuma expectativa de restrição foi
relaxada para ocultar falhas.

Evidências em `outputs/validacao_fixas_20260908/`:
`suite.xml`, `novos_final.xml`, `verificacao.json`, `toy_seed42_iters740.json`.
Na Toy, semente 42, construção escolhida `fo_gulosa_cpp`, FO inicial 6, final 5,
740 iterações completas, zero violações duras e 11 aulas alteradas. O custo de
estabilidade de horário caiu de 6 para 5; os outros cinco custos ficaram em zero.
Geotec#1 e Geotec#2 mudaram de rC para rA preservando período e professor.
O ALNS levou aproximadamente 7,2 s nesta validação local. Tempos obtidos enquanto
outros processos executam não constituem um perfil exclusivo de desempenho.
A trajetória mudou em relação à versão que protegia a alocação inteira: trata-se
de uma nova versão do algoritmo, ainda que a FO final da Toy tenha empatado.

## Ablação disponível

`scripts/sensibilidade_operadores.py` já existia e foi corrigido. Sua versão
anterior foi preservada em `legacy/analise_sensibilidade/antes_20260908/`.

A triagem compara a base com cada remoção individual, exclusivamente em
ALG_20232 e VIX_20232. O padrão completo contém 16 destrutivos e 11 reparos:
28 configurações. Com cinco sementes e duas instâncias, são **280 rodadas**.

O script agora:

- lê `--config` e o diretório de iniciais atual ou `--dir-construtivos`;
- reutiliza o melhor construtivo salvo, sem reconstruir a cada rodada;
- aceita sementes explícitas com `--seeds`, sem duplicatas;
- preserva os parâmetros da base e altera somente um operador em cada variante;
- aplica o mesmo orçamento e desativa a parada antecipada por estagnação;
- congela fontes, instâncias e iniciais antes de iniciar os workers;
- registra hashes, comando, parâmetros, ambiente e Git (incluindo alterações);
- salva JSON canônico antes/depois e log por rodada;
- atualiza `rodadas.json` e `rodadas.csv` após cada resultado, inclusive erros;
- resume por instância, sem misturar escalas de FO distintas;
- exclui pares sem base, com inicial diferente, FO não finita, inviabilidade,
  interrupção ou orçamento incompleto; informa quantos pares foram excluídos;
- termina com código 2 se a campanha não produzir todas as comparações válidas;
- nunca remove operadores automaticamente e não implementa retomada exata.

A seleção reativa permanece ativa. Não é necessário instalar R para a ablação.
Apenas o irace utiliza R.

## Comandos da campanha de treinamento

Execute depois de terminar a baseline atual. As fontes desta baseline já estão
congeladas: foram conferidos os hashes dos 107 arquivos e do ZIP, sem diferenças.
Não sobrescreva suas iniciais. As iniciais antigas do checkout deixam de passar
pela assinatura de compatibilidade do modelo novo; gere outras em pasta nova.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
$campanha = "$env:COMPUTERNAME-$(Get-Date -Format yyyyMMdd_HHmmss)"
$iniciais = "outputs/construtivos_fixas_$campanha"

python -m timetable.cli --etapa construir --seed 42 --dir-construtivos $iniciais --instancia data/instances/ALG_20232.txt --instancia data/instances/VIX_20232.txt

python scripts/sensibilidade_operadores.py --modo triagem --config config/experimento.toml --iters 740 --seeds 42 43 44 45 46 --processos 4 --dir-construtivos $iniciais --saida "outputs/ablacao_$campanha"
```

Saídas em `outputs/ablacao_<campanha>/`: `manifesto.json`, `fontes.zip`,
`fontes/`, `dependencias.txt`, `logs/`, `outputs/execucoes/`, `rodadas.csv`,
`rodadas.json`, `resumo.csv` e `resumo.json`. Se houver erro, preserve a pasta;
uma nova campanha deve usar outro nome. Não iniciar irace em paralelo à triagem.

O resumo usa **delta = FO sem operador - FO base**, no mesmo par instância/semente:
positivo significa que retirar piorou; negativo significa que retirar melhorou;
zero é empate. Considerar dispersão, empates, tempo e número de pares completos.
Cinco sementes são uma triagem inicial; não certificam significância ou
irrelevância de um operador. Remoções simultâneas precisam de nova avaliação,
porque os operadores podem interagir. O modo `definitiva` inclui também teste
para relatar um algoritmo já fechado, nunca para decidir novos cortes.

## Validação curta do executável

Executada neste desenvolvimento: 28/28 rodadas Toy, duas iterações, semente 42,
um processo; todas factíveis e completas. A campanha de treinamento pesada
**não foi iniciada pelo agente**. A validação curta não mede contribuição real.

```powershell
python -m timetable.cli data/instances/toy_UFES.ctt --etapa construir --seed 42 --dir-construtivos outputs/construtivos_fixas_20260908
python scripts/sensibilidade_operadores.py --modo verificacao --iters 2 --seeds 42 --processos 1 --dir-construtivos outputs/construtivos_fixas_20260908 --saida "outputs/ablacao_toy_$(Get-Date -Format yyyyMMdd_HHmmss)"
```

Evidência já produzida: `outputs/ablacao_verificacao_20260908/resumo.json`.
Os resultados anteriores do artigo/dissertação continuam sendo da versão
anterior; não foram reclassificados como experimentos da política nova. Falta
executar a triagem, decidir o portfólio, confirmar orçamento, fazer nova sintonia
com irace e incorporar os experimentos correspondentes aos textos acadêmicos.
