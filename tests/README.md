# Testes

O [teste do BRKGA pós-irace](experiments/test_brkga_pos_irace.py) confere as 12
tarefas da configuração exploratória `cfg3` nas seis instâncias fora do treino
original. Cobre os perfis de 40 e 180 segundos, os parâmetros e referências
congelados, a auditoria de sementes, a retomada e a consolidação de FO factível.
O [recorte de 40 segundos preservado na pasta SBPO](../Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/tabelas/brkga_ufes_40s.json)
documenta as 12 execuções desse perfil.

`experiments/test_alns_pos_irace.py` confere a configuração congelada e as 200 tarefas,
separação de partições, orçamento, resumo sem seleção e retomada sem reconstrução.
`test_alns_pos_irace_integracao.py` verifica a factibilidade das iniciais com política fixa
nas seis instâncias restantes e o executor temporal na Toy; não executa ALNS nas reservadas.

[Comandos e dependências](../docs/EXECUCAO_WINDOWS.md#testes);
[slots e logs](../outputs/README.md#testes).

| Grupo exclusivo | Cobertura |
|---|---|
| `rapido` | Configuração, contratos, caminhos e documentação |
| `integracao` | CLI, subprocessos, iniciais, persistência e validador ITC |
| `regressao` | Valores científicos, soluções, trajetórias e RNG |

A coleta exige exatamente um marcador por teste. `test_*.py` não importa outro teste
nem `conftest.py`; auxiliares ficam em `apoio/` e referências congeladas em `fixtures/`.
Não atualizar expectativas para esconder divergências.

O controle UFES usa Python 3.11.9, PYTHONHASHSEED=0, sementes 42 e 740 iterações:
FO 40→35, componentes, grade, trajetória e 46.098 chamadas primitivas ao RNG.
O controle legado com modo auto, fração 0,05, taxa 0,97 e piso 0,05 chega a 25;
`--criterio-parada iteracoes --iters 740` sozinho usa as temperaturas absolutas atuais,
não seleciona esse controle legado. Parâmetros e comandos estão no
[guia de execução](../docs/EXECUCAO_WINDOWS.md#conferir-a-toy).
O padrão temporal da CLI é verificado separadamente, com relógio controlado.
`test_refatoracao_alns.py` cobre nove
cenários adicionais com relógio artificial. Nenhum controle é conclusão de desempenho.

ITC exige `g++`; MILP exige a extensão opcional; auditorias irace exigem R/irace.
Skip não valida integração. Executar a suíte antes de registrar revisão científica.

O motor híbrido exige compilar explicitamente a API antes do grupo `integracao`:
`python -m timetable.solver.brkga.compilar_api` (g++ no PATH).
`solver/test_brkga_api.py` compara a sequência completa com a API original compilada,
confere a ordem lexicográfica, cancelamento, erros Python, fixações e decodificação Toy.
A CI compila a ponte antes desse grupo. Ausência do binário é falha, não skip.

O piloto temporal dos motores tem testes rápidos de desenho balanceado, proveniência,
retomada de pares e análise com censura em `experiments/test_motores_brkga.py`.
`experiments/test_motores_brkga_integracao.py` executa um par real de um segundo na Toy,
confere o orçamento total e revalida as grades persistidas com o avaliador canônico.
Esses testes não executam a matriz de treino nem medem superioridade de um motor.

A sintonia da API tem contratos de orçamento, calibração e identidade do binário em
`experiments/test_irace_brkga_api.py`, além de testes do terminal nos dois PowerShells.
`experiments/test_irace_brkga_api_integracao.py` verifica o target R/irace com a API real
na Toy e os dois calendários de racing com custo sintético; registra orçamento realizado,
inclusive o possível excesso por blocos. Exige R/irace e g++; não inicia campanha no treino.
