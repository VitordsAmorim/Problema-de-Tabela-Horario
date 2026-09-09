# Correções e fluxo vigente — 07/09/2026

> **Registro datado de 07/09/2026. Não atualizar.**
> Estado atual: [README](../README.md) e [EXECUCAO_WINDOWS](EXECUCAO_WINDOWS.md).

## Decisões implementadas

- Produção: apenas ALNS proposto com seleção reativa.
- Construção separada: executar os quatro construtivos, classificar por
  admissibilidade, faltantes e FO, salvar o melhor e os resumos dos quatro.
- ALNS, target runner do irace, confronto, ablação e perfilamento carregam a
  mesma inicial salva. A semente de construção é independente da semente ALNS.
- Um JSON por rodada reúne configuração, antes, depois, comparação, grades,
  custos/penalidades/detalhes, eventos resolvidos/novos e trajetória.
- A melhor admissível domina qualquer parcial. Na ausência de admissível,
  o registro declara esse estado; a busca não promete viabilidade.
- Explosão considera disciplina, professor, currículo e recurso. Após sucesso,
  toda a varredura de candidatos é reiniciada.
- Validação final independente dos índices: completude, horizonte, recurso
  original, professor elegível, conflitos, fixação, indisponibilidade, tipo,
  capacidade e turno. Cache de regras é construído mesmo quando não fornecido.
- Destrutivos leem penalidades explícitas. Custos compartilhados são distribuídos
  entre aulas participantes, de modo que a soma atribuída coincide com a FO.
  Essa atribuição contábil não deve ser interpretada como efeito causal.
- Optativas usam as violações do avaliador; a ordenação aleatória do reparo
  em dois estágios é embaralhada; com menos de dois turnos a sobrecarga zera.

## Orçamento

Mantidos 740 passos / teto de 1500 s como referência inicial. O número isolado
não prova suficiência: avaliar taxa de melhoria tardia, variabilidade e custo
por instância. Com B=100, sete atualizações influenciam a trajetória de 740 passos.

Perfil opcional config/avaliacao_1500.toml: 1500 passos / teto de 3600 s.
É uma hipótese de avaliação, não uma afirmação de superioridade. O registro
informa iterações solicitadas/executadas, motivo de parada e cronograma efetivo.
Comparações cortadas pelo teto não recebem o rótulo de orçamento completo.
Para estudar 3000 passos, use --iters 3000 --tempo-max-s 7200.

## Arquivamento

legacy/solvers preserva busca local, Tabu, Ruin & Recreate, ALNS-SBPO e
configuração/adaptadores históricos, com defeitos conhecidos documentados.
Não se corrigiu a mecânica Tabu arquivada: a orientação foi removê-la da produção.
legacy/pipeline_20260907 contém o runner/CLI e testes anteriores como referência.
to_delete/comparativo_cpp_python.py preserva a planilha histórica.

## Pendências mantidas por orientação do autor

1. Dados: recursos de CC, pesos legados e validação das informações de oferta.
2. Revisão ampla de duplicação e manutenção fora do necessário ao novo fluxo.
3. Campanha definitiva de sintonia, transferência e comparação com solução
   manual/C++ só deve consolidar conclusões após confirmar os dados e pesos.
4. Resultados antigos pertencem ao modelo anterior. Não atualizar seus oráculos
   de trajetória para números novos sem identificar a versão experimental.

O capítulo de proposta documenta o modelo implementado. Resultados e conclusões
da dissertação não foram inventados a partir dos testes de software.

## Verificação executada

As cinco iniciais configuradas foram geradas com semente 42; todas as escolhidas
são completas e admissíveis. O vencedor nas cinco foi fo_gulosa_cpp.
O piloto ALNS de 30 iterações, semente 42 e PYTHONHASHSEED=0, reutilizou esses
arquivos e produziu:

| Instância | FO antes | FO depois | Aulas alteradas | Tempo ALNS (s) |
|---|---:|---:|---:|---:|
| ALG_20232 | 1635 | 1390 | 35 | 38,42 |
| ALG_20241 | 400 | 190 | 32 | 40,41 |
| VIX_20232 | 18 | 13 | 20 | 23,49 |
| VIX_20241 | 22 | 16 | 37 | 19,52 |
| toy_UFES | 6 | 6 | 0 | 0,91 |

Todas as finais foram admissíveis. Os registros estão em
outputs/execucoes/<instância>/20260907_210334_404377_seed42.json.
Os tempos são observados neste computador e neste piloto, não garantias de
custo de uma campanha. Trinta iterações são insuficientes para avaliar a
adaptação por segmentos B=100 ou concluir suficiência do orçamento final.

O target runner do irace também foi exercitado diretamente com três iterações
na toy e devolveu somente custo/tempo. O artigo e o capítulo de proposta
compilaram; pendências bibliográficas/editoriais e tabelas históricas do artigo
continuam identificadas no texto.
