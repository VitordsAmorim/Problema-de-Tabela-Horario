# Migração da estrutura UFES

Marco: UFES reorganizada, ALNS equivalente à referência e comparação institucional
preservada. Origem: commit `e923ed4`, Python 3.11.9, PYTHONHASHSEED=0.

Registro da migração concluída; instruções de uso corrente estão no
[guia Windows](EXECUCAO_WINDOWS.md) e no [protocolo experimental](EXPERIMENTOS.md).

## Plano e escopo

1. Registrar controles anteriores e corrigir o teste desatualizado da política Git.
2. Preparar resolução de caminhos e compatibilidade estrita de artefatos.
3. Isolar modelo, parsing, domínio, solução, restrições e FO em `problems/ufes`.
4. Agrupar construtivos e ALNS-UFES, sem modificar suas decisões ou aleatoriedade.
5. Organizar scripts, testes, configurações e dados; atualizar os consumidores ativos.
6. Comparar controles, testar o fluxo completo, conferir hashes e registrar no Git.

Não inclui implementar BRKGA, CPLEX ou ALNS-ITC. A pasta `alns/selecao` contém a
seleção dos operadores (atualmente reativa); não é um problema ou conjunto de dados.
CB-CTT é um problema separado, com espaço reservado e sem solver registrado.

## Referência anterior

A suíte inicial registrou 646 aprovações, quatro falhas e um skip. As quatro
expectativas de ignore exigiam versionar iniciais de qualquer campanha/piloto,
contrariando o commit `9904996` e a política de AGENTS.md. Foram corrigidas em
separado, acrescentando verificações positivas das iniciais de produção. Nenhuma
regra de ignore, restrição, FO ou expectativa de resultado do ALNS foi alterada.

Evidência: `outputs/testes/migracao_ufes_antes/falha/`.
Os controles comportamentais são produzidos por
`scripts/manutencao/verificar_migracao_ufes.py`, na área de testes. Eles incluem a
Toy de 740 iterações, quatro instâncias reais por 40 iterações, os quatro
construtivos Toy e uma autocomparação institucional identificada como controle sem
busca. Esta última não é resultado científico de um ALNS executado sobre VIX_20262.

Campanhas, iniciais, planos e fontes congeladas permanecem imutáveis. Mover um
arquivo científico não autoriza reescrever seus bytes ou atualizar seus manifestos.

## Pacotes e equivalência

O controle `migracao_ufes_pacotes/atual` confirmou igualdade dos estados completos,
trajetórias, componentes da FO, quatro construções Toy e relatório institucional.
Uma auditoria da AST confirmou lógica idêntica em 34 módulos após desconsiderar
imports e docstrings. A suíte intermediária teve 651 aprovações, um skip e apenas
um link documental quebrado pelo movimento, corrigido no mesmo lote.

O leitor aceita a assinatura anterior somente quando a assinatura atual corresponde
exatamente à versão certificada em `problems/ufes/compatibilidade.py`. Alterações
futuras nas fontes assinadas invalidam essa equivalência. As assinaturas reais
continuam diferentes e os registros antigos não são reescritos. Fontes assinadas
usam LF também no checkout Windows. `experiments/pipeline.py` permanece como
entrada mínima para os consumidores de snapshots antigos.

## Organização entregue

```text
timetable/
├── cli.py
├── core/                          # caminhos e ResultadoSolver
├── problems/
│   ├── ufes/
│   │   ├── models/, parsing/, expansion/, domain/
│   │   ├── constraints/, evaluation/, solution/
│   │   ├── contexto.py
│   │   ├── referencia_institucional.py
│   │   └── compatibilidade.py
│   └── itc2007/cb_ctt/             # reservado
├── solver/
│   ├── construtivos/ufes/
│   ├── alns/ufes/
│   ├── alns/selecao/
│   ├── brkga/                     # reservado
│   └── cplex/                     # reservado, somente UFES
├── experiments/
├── visualization/
└── utils/
config/ufes/
config/itc2007/cb_ctt/               # reservado
data/instances/{ufes,itc2007/cb_ctt}/
data/pacotes_instancias/ufes/
scripts/{dados,experimentos,analises,manutencao}/
tests/{ufes,solver,experiments,itc2007,fixtures}/
tuning/irace/
```

`utils/` conserva os auxiliares usados; eles não foram classificados como
compartilháveis entre problemas sem necessidade. O pacote `core/` não ganhou um
modelo genérico de disciplinas, salas ou penalidades. Os construtivos e o ALNS
UFES ainda utilizam diretamente o seu contexto, como antes.

Os nomes registrados nos resultados (`alns_proposto`, construtivos e operadores)
permanecem os mesmos. A CLI mantém as duas etapas explícitas. As bibliotecas
continuam declaradas no `pyproject.toml` e fixadas no mesmo `requirements-lock.txt`;
esta reorganização não atualizou dependências.

## Validação final

As seis etapas foram executadas. A suíte completa final passou com **654 testes,
zero falhas e zero skips**, em Python 3.11.9 e PYTHONHASHSEED=0. A separação dos
dados UFES eliminou os dois casos parametrizados que antes recebiam a pasta ITC
como se fosse uma instância (um deles era o skip inicial).

| Instância | Iterações | FO inicial | FO final antes/depois da migração | Aulas alteradas |
|---|---:|---:|---:|---:|
| Toy_UFES | 740 | 40 | 35 / 35 | 11 |
| ALG_20232 | 40 | 1685 | 1370 / 1370 | 38 |
| VIX_20232 | 40 | 565 | 155 / 155 | 32 |
| ALG_20241 | 40 | 400 | 235 / 235 | 32 |
| VIX_20241 | 40 | 285 | 55 / 55 | 36 |

Todas as soluções finais são factíveis. Sementes da construção e do ALNS: 42.
O controle Toy utiliza os parâmetros da referência congelada, incluindo
`razao_declinio=0.0476`. A CLI padrão usa taxa 0,97, piso 0,05 e produz FO 25
nas mesmas 740 iterações. Essa diferença de configuração não é uma regressão
introduzida pela migração; [como conferir os dois casos](EXECUCAO_WINDOWS.md#conferir-a-toy).
Teto de segurança: 2400 segundos; orçamento de iterações integralmente executado.
As comparações verificaram os estados completos, as trajetórias e os seis
componentes da FO, não apenas os totais. As quantidades de aulas alteradas são
em relação às iniciais, não diferenças introduzidas pela migração.

O [resumo verificável](validacao_migracao_ufes.json) registra componentes, hashes,
ambiente, orçamento e tempos observados. Tempos não foram exigidos iguais e não
constituem uma comparação de desempenho; houve verificações simultâneas.

A referência institucional VIX_20262 preservou 135 aulas factíveis e FO 6615 na
autocomparação de controle, com exportação Excel. A suíte também validou diferenças,
pesos fracionários, fórmulas e reexportação de resultados. Nenhuma conclusão sobre
ganho do ALNS em VIX_20262 foi produzida por esse controle.

Outras verificações concluídas:

- Preparador Windows em `-SomenteVerificar`: Python 3.11.9, R 4.6.1, irace 4.4.3,
  dependências do lock e cinco iniciais de produção válidas, sem reconstrução.
- `irace --check`: três chamadas reais pelo batch, duas iterações por avaliação,
  encerradas com `Check successful`. Não houve uma nova campanha de racing.
- Integridade dos 1.300 arquivos protegidos, incluindo dados, iniciais, campanhas e
  fixtures; arquivos versionados também conferidos contra os bytes do índice Git.
- Snapshots e iniciais das três campanhas anteriores lidos com seus próprios
  fontes congelados, sem modificações: `ensaio_irace_750`, `irace_oficial_2400` e
  `irace_oficial_2400_20260914_114827`.
- Execução e fechamento do estudo fatorial congelado, interrupção, rejeição de
  artefatos incompatíveis e exportação cobertos pela suíte completa.

O Windows bloqueou a promoção das pastas de duas suítes após o pytest terminar
com sucesso. Seus JUnits registraram zero falhas; a promoção foi concluída
separadamente após conferir o marcador gerenciado e o estado concluído. O R também
emitiu avisos de locale `C.UTF-8`, sem impedir o preparador ou o `--check`.

Evidências locais: `outputs/testes/migracao_ufes_referencia/atual/`,
`outputs/testes/migracao_ufes_estrutura/atual/`,
`outputs/testes/migracao_ufes_final_suite/atual/` e
`outputs/testes/irace_check/atual/`. Essas áreas são descartáveis; o resumo acima,
o script de controle e a referência Toy permanecem versionados.

## Compatibilidade e próximos passos

Os caminhos antigos da CLI são traduzidos somente quando o arquivo indicado está
ausente e corresponde a um caminho conhecido do projeto. Arquivos existentes,
fontes congelados e caminhos externos não são substituídos por outra entrada.
Os dois executores antigos `scripts/teste_rapido.py` e
`scripts/validar_fluxo_acervo.py` encaminham para `manutencao/`, preservando os
comandos citados nos registros anteriores.

Entradas, pesos e pacotes institucionais preservam seus bytes também no Git,
incluindo CRLF existentes. Por isso alguns diffs dos dados mostram alterações
de finais de linha em relação ao blob antigo, embora seus hashes locais continuem
idênticos aos registrados antes da migração. Não normalizar esses artefatos.

Campanhas anteriores continuam com fontes e planos antigos; campanhas novas usam
a árvore nova. O executor mantém a recusa de misturar snapshots distintos numa
mesma campanha. A equivalência de iniciais não autoriza essa mistura.

O próximo marco pode implementar um algoritmo por vez ou o parser/avaliador ITC,
com suas próprias regras e testes. BRKGA e CPLEX não foram implementados, e não há
registro de um solver ITC nem tentativa de tratar sua instância com as regras UFES.
