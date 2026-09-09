# Avaliação e estudo de operadores — 09/09/2026

> **Registro datado de 09/09/2026. Não atualizar.**
> Estado atual: [EXECUCAO_WINDOWS](EXECUCAO_WINDOWS.md); pendências em
> [PENDENCIAS](PENDENCIAS.md).

A referência continua sendo ALNS reativo, com B=100, crédito compartilhado e
740 iterações. Nenhuma restrição ou peso foi alterado. O refinamento em duas
etapas continua percorrendo todas as aulas para melhorar somente a sala.

## Mudanças implementadas

- O JSON canônico separa `pontuacao_media_execucao` de `ultima_atualizacao`.
  Esta última contém intervalo, contagem, média observada (null se ausente),
  média utilizada, indicador de imputação, q, delta e epsilon.
- `prob_selecao` guarda a probabilidade vigente sem arredondamento adicional.
  Uma janela parcial não provoca atualização ao encerrar a busca.
- `pontuacao_candidata` na trajetória permite reconstruir todos os segmentos.
  Não foi criado um arquivo separado de estatísticas.
- Os quatro reparos específicos e o refinamento de salas usam o incremental
  quando habilitado. O modo completo continua sendo o oráculo para comparação.
- Cálculos internos de custos não verificam toda a factibilidade repetidamente.
  A avaliação completa da inicial, das candidatas e da final permanece ativa.
- A API suave `avaliar_componentes` não fornece `hard_ok`; não é certificado.

## Método para examinar operadores

Adota-se um **planejamento fatorial completo destrutivo × reparo**, bloqueado
por instância e semente. Cada célula executa um par fixo durante todo o orçamento,
partindo da mesma inicial. Uma rodada adicional usa o portfólio reativo completo.
Os fatores são identidades dos operadores, não indicadores de retirada.

A seleção reativa continua configurada nas células, mas, com somente um operador
de cada tipo, não há competição na seleção. O estudo mede desempenho de pares
fixos e compatibilidade, não contribuição marginal dentro do portfólio reativo.
Não há técnica universalmente superior: este desenho é útil justamente por
examinar a interação entre destruição e reparo que o crédito compartilhado oculta.

Para uma instância e uma semente, sejam y[d,r] as FOs finais. Calculam-se:

- efeito do destrutivo: média da linha menos média geral;
- efeito do reparo: média da coluna menos média geral;
- interação: y[d,r] menos média da linha menos média da coluna mais média geral;
- confronto com referência: y[d,r] menos FO do portfólio reativo.

Valores negativos favorecem o operador/par na medida correspondente. Efeitos são
calculados dentro de cada bloco e depois resumidos por instância, com média,
desvio amostral e número de sementes. Não se misturam escalas de instâncias.
Não são publicados p-valores nem alegações de significância automática.
Um bloco com célula ausente, rodada inválida ou orçamento incompleto fica fora
de todos os efeitos, com identificação explícita; a campanha fica incompleta.

A ordem de execução é embaralhada com semente experimental 20260909, independente
das sementes do solver, e fica congelada no manifesto. Todas as identidades dos
pares ficam registradas; os nomes `par_d00_r00` são apenas identificadores locais.

Base metodológica: [NIST, Full factorial designs](https://www.itl.nist.gov/div898/handbook/pri/section3/pri333.htm)
e [NIST, exemplo e randomização](https://www.itl.nist.gov/div898/handbook/pri/section3/pri3332.htm).

## Comandos — PowerShell na raiz

Primeiro gere iniciais da versão atual. O diretório configurado é novo, portanto
não sobrescreve as iniciais usadas nas campanhas anteriores:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
python -m timetable.cli --etapa construir --seed 42
python -m pytest -q
```

Verificação funcional do estudo completo em Toy (177 rodadas curtas):

```powershell
$saida = "outputs/campanhas/fatorial_toy_$(Get-Date -Format yyyyMMdd_HHmmss)"
python scripts/sensibilidade_operadores.py --modo verificacao --iters 3 --seeds 42 --processos 2 --saida $saida --fechar
```

Planeje o estudo de treinamento sem iniciar a parte pesada:

```powershell
$saida = "outputs/campanhas/fatorial_treino_$(Get-Date -Format yyyyMMdd_HHmmss)"
python scripts/sensibilidade_operadores.py --modo triagem --iters 740 --seeds 42 43 44 45 46 --processos 4 --saida $saida --somente-planejar
python "$saida/fontes/scripts/sensibilidade_operadores.py" --executar-manifesto "$saida/manifesto.json"
python scripts/fechar_campanha.py $saida --mover-originais
```

São (16×11+1)×2×5 = **1.770 rodadas**. O planejamento congelado não executa o
solver. Para iniciar e fechar automaticamente, omita `--somente-planejar` e
acrescente `--fechar` na primeira chamada. Não execute simultaneamente o perfil
de desempenho e outra campanha pesada. Para comparar tempos de pares com rigor,
use `--processos 1`; execução paralela disputa CPU e mede tempo sob concorrência.

O estudo de orçamento permanece disponível, também com fontes congeladas:

```powershell
$saida = "outputs/campanhas/orcamentos_$(Get-Date -Format yyyyMMdd_HHmmss)"
python scripts/estudo_reprodutivel.py --modo orcamentos --iters 200 740 1500 --seeds 42 43 44 45 46 --workers 4 --saida $saida --fechar
```

740 continua como referência, não como orçamento suficiente comprovado. A decisão
definitiva depende das curvas, custo e estabilidade entre sementes da nova versão.
Alterar B, crédito, memória ou alcance do refinamento será um estudo separado.

## Registro e publicação

Os estados, penalidades, pesos, parâmetros e trajetória ficam no JSON canônico
de cada rodada. O manifesto contém fontes, iniciais, sementes e matriz do estudo.
`resumo.json` contém os efeitos calculados a partir das rodadas. CSVs intermediários
só são produzidos com `--exportar-csv`. O fechamento gera um ZIP verificável e
um CSV consolidado externo; originais podem ir para `to_delete/campanhas`.

No artigo, apresentar método, limitações relevantes e tabelas consolidadas de
qualidade, tempo e efeitos após a execução. Na dissertação, detalhar a seleção,
validação e protocolo. O diagnóstico de desempenho fica no pacote de verificação;
não deve ser apresentado como resultado experimental definitivo.
Resultados antigos mantêm sua identificação histórica e não são renomeados
como se tivessem sido obtidos pelo novo método.

## Verificação entre versões

`scripts/verificar_otimizacao_avaliacao.py` registra ou compara versões em
processo sequencial, com a mesma inicial explicitamente fornecida pela referência:

```powershell
python scripts/verificar_otimizacao_avaliacao.py --saida outputs/referencia_avaliacao.json
# Depois de uma otimização que deva conservar as decisões:
python scripts/verificar_otimizacao_avaliacao.py --referencia outputs/referencia_avaliacao.json --saida outputs/comparacao_avaliacao.json
```

Essa ferramenta revalida a grade antiga intencionalmente para regressão entre
versões; não contorna a validação de compatibilidade da CLI de produção.
Compara todas as alocações, avaliações completas e campos históricos da trajetória.
Registra Python, plataforma, commit, hashes de fontes, pesos, parâmetros e semente.
Não sobrescreve arquivos existentes. Falha com código 1 se encontrar divergência.

Na verificação de 09/09, 200 iterações e seed 42, os três estágios de otimização
preservaram todas as decisões históricas em Toy e ALG_20232. FO final: 35 e 1375.
Tempos sequenciais observados (segundos):

| Instância | Antes | Reparos específicos | Sem hard redundante | Refinamento incremental |
|---|---:|---:|---:|---:|
| Toy | 1,888 | 0,779 | 0,760 | 0,857 |
| ALG_20232 | 44,892 | 64,046 | 37,422 | 35,093 |

A variação, inclusive a piora transitória em ALG, impede atribuir velocidade
definitiva a cada estágio com uma única medida. São verificações de regressão,
não estimativas publicáveis de aceleração. Arquivos de evidência em
`outputs/verificacao_avaliacao_20260909/`.

## Validação concluída

- Suíte completa: **352 testes aprovados**, em `testes.xml`.
- Depois, acrescentou-se a reconstrução da janela a partir do resultado real
  do solver: os **6 testes de seleção** passaram em `testes_selecao_final.xml`
  (cinco já pertenciam à suíte; 353 testes distintos verificados no total).
- Os quatro construtivos preservaram custos e factibilidade nas cinco instâncias;
  as cinco melhores grades regeneradas são idênticas às anteriores.
- CLI Toy, seed 42, 740/740 iterações: **FO 350 → 35**, factível, 12 aulas
  alteradas. Registro: `outputs/execucoes/toy_UFES/20260909_125136_356197_seed42.json`.
- Cruzamento Toy completo: **177/177 rodadas**, três iterações por rodada,
  todas factíveis e com orçamento completo. Pacote conferido:
  `outputs/arquivo/fatorial_verificacao_20260909.zip`. Isso testa o protocolo,
  não sustenta classificação científica dos operadores.
- Plano de treinamento congelado, **ainda não iniciado**:
  `outputs/campanhas/fatorial_treino_planejado_20260909/manifesto.json`.
- Perfil final isolado de ALG_20232, seed 42, 30 iterações: **1235 avaliações
  suaves completas**, ante 2941 do diagnóstico anterior. Tempo instrumentado
  total 7,58 s; 2,63 s em `avaliar_soft`. As verificações duras completas
  caíram de 928 para 32 (inicial, 30 candidatas e final). Não comparar esses tempos como estimativa
  definitiva de aceleração: o diagnóstico anterior teve concorrência de testes.
- Artigo compilado com **9 páginas**, dissertação com **28 páginas**. As páginas
  alteradas foram renderizadas e revisadas. Permanecem avisos preexistentes de
  pacotes/opções do modelo LaTeX da dissertação; não houve erro de compilação.
