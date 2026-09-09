# Períodos vagos entre aulas do professor — produção em 09/09/2026

## Regra aprovada

Por professor e dia, ordenar os índices ocupados distintos `h1 < ... < hn`:

    G = soma(h[i+1] - h[i] - 1, i=1..n-1)

Zero ou uma aula custa zero. Cada período vazio interno custa uma unidade,
inclusive entre turnos. Não há desconto implícito para almoço ou pausas.
A unidade é período da instância, não minuto nem número de intervalos.

| Ocupados | Vazios | Custo com peso 50 |
|---|---|---:|
| 3 | nenhum | 0 |
| 0, 1, 3, 5 | 2, 4 | 100 |
| 0, 3, 4, 6 | 1, 2, 5 | 150 |
| 0, 1, 4, 5 | 2, 3 | 100 |
| 0, 5 | 1, 2, 3, 4 | 200 |

## Implementação e compatibilidade

- `evaluation/periodos_vagos_professor.py::periodos_vagos_professor` enumera
  intervalos e períodos vazios. O JSON registra `metrica`, `unidade`,
  `periodos_vagos`, `intervalos` e a contagem `gaps` por professor/dia.
- A variante de produção chama-se `periodos_vagos`. CLI, pipeline, irace e
  utilitários de sintonia usam essa variante. V3 é rejeitada em configurações
  novas; não é um alias silencioso para a nova fórmula.
- A chave `janelas_professor` e o peso 50 no perfil obrigatório foram preservados.
  Conteúdo/hash dos pesos não mudaram nesta etapa; a variante e o hash do modelo
  distinguem a nova semântica. Todos os arquivos de entrada foram preservados.
- `evaluation/incremental.py` usa amplitude inclusiva menos quantidade de
  períodos distintos ocupados, confrontada com a enumeração do cálculo completo.
- `evaluation/atribuicao.py` divide o custo de cada intervalo entre suas duas
  aulas delimitadoras. É atribuição contábil, não efeito marginal da remoção.
- O destrutivo docente considera professores/dias com custo positivo e as
  extremidades reais da agenda, respeitando fixações. Os reparos dirigidos e
  os operadores de pior custo consomem a nova avaliação canônica.
- A comparação antes/depois e a referência UFES apresentam eventos por período
  vazio. O Excel mostra a lista de períodos, a quantidade e o custo. Exportação
  e comparação de execução exigem o mesmo hash de modelo, mesmo se a FO coincidir.
- A implementação de aulas isoladas foi movida integralmente para
  `legacy/evaluation_janelas/janelas_professor_v3.py`. V1/V2 continuam arquivadas.
  Registros históricos não foram recalculados ou sobrescritos.

## Verificação

Python 3.11.9 da `.venv`, `PYTHONHASHSEED=0`, `PYTHONUTF8=1`.

    .\.venv\Scripts\python.exe -m pytest -q --junitxml=outputs/periodos_vagos_20260909/testes_final.xml

**559 testes aprovados em 90,45 s.** Incluem os 128 subconjuntos possíveis de
um dia com sete períodos, sondando inserções admissíveis no mesmo dia e em
outro dia, remoção/restauração, isolamento de professores/dias, ordem de
inserção, custos atribuídos, ocorrências resolvidas, fixações e nomes no Excel.
O teste de trajetória completa versus incremental por 740 iterações também passou.

Na primeira rodada, 557 testes passaram e um ainda esperava duas aulas isoladas
em `0,2`. Foi atualizado para um período vago (`1`), com conta explícita de
todas as componentes. Não se alterou a nova regra para reproduzir o resultado antigo.

## Novas iniciais

Executado o comando abaixo, com os quatro construtivos e semente 42 para cada
instância configurada:

    .\.venv\Scripts\python.exe -m timetable.cli --etapa construir --seed 42

As iniciais estão em `outputs/construtivos_periodos_vagos_20260909`, selecionado
em `config/experimento.toml`. O vencedor foi `fo_gulosa_cpp` em todas:

| Instância | FO inicial | Factível |
|---|---:|---|
| ALG_20232 | 1685 | sim |
| ALG_20241 | 400 | sim |
| VIX_20232 | 565 | sim |
| VIX_20241 | 285 | sim |
| toy_UFES | 40 | sim |

Cada `melhor.json` preserva as avaliações dos quatro métodos. As iniciais têm
hash de modelo `4bfa8e645cca5bebca7b92f8e36154795098c07bb1b467eea5afe628acb8726c`.
Os tempos de preparação foram coletados com outras validações no computador;
não constituem comparação controlada de velocidade.

## Rodada ALNS da Toy

    .\.venv\Scripts\python.exe -m timetable.cli data/instances/toy_UFES.ctt --etapa alns --seed 42 --iters 740

- Sementes da construção e do ALNS: 42; seleção reativa; orçamento 740/740.
- FO inicial 40; final 25; redução 15 (37,5%).
- Custos ponderados inicial -> final: horário 40 -> 25; sala, períodos vagos,
  compactação, optativas e sobrecarga 0 -> 0.
- Penalidades brutas de horário: 8 -> 5; demais componentes zero.
- Inicial e final: 16/16 aulas, zero violações duras; 12 aulas alteradas.
- Tempo ALNS: 2,1686 s; não executou Busca Local independente ou Busca Tabu.
- Registro canônico:
  `outputs/execucoes/toy_UFES/20260909_173525_906906_seed42.json`.

As FOs 350 -> 35 da etapa anterior e 40 -> 25 desta etapa pertencem a modelos
e iniciais diferentes. Não são uma medida de ganho do algoritmo por si só.
Na referência projetada VIX_20262, a nova contagem tem 17 períodos vagos e a FO
continua 6615; a igualdade numérica com a etapa anterior é circunstancial.

## Próximas execuções

As iniciais configuradas já estão prontas; não é necessário reconstruí-las.

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
# Uma rodada ALNS para cada uma das cinco instâncias; um Excel final por instância:
.\.venv\Scripts\python.exe -m timetable.cli --etapa alns --seed 42 --dir-excel outputs/excel_periodos_vagos_01
```

Escolher outro nome de pasta se os Excel já existirem. Para construções com
outra semente, usar outra pasta com `--dir-construtivos` nas duas etapas, para
preservar as iniciais desta linha de base.

Campanhas antigas congeladas continuam com seus próprios fontes e pesos.
Novas campanhas devem congelar os fontes atuais, usar novas iniciais e repetir
a sintonia/experimentos relevantes. O orçamento 740 permanece como referência;
não se afirmou que ele é ótimo para a nova métrica. ALG_20261 e VIX_20262
continuam fora das cinco instâncias configuradas para produção experimental.

O artigo e a dissertação receberam a nova fórmula e aviso explícito de que
as tabelas antigas usam aulas isoladas. Não foram executados experimentos
definitivos nem substituídas as séries históricas nesta etapa.
