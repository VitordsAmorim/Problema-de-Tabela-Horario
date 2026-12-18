# Referência Manual das grades da UFES

O artigo para o ICCSA 2027 e a dissertação usam como referência Manual a FO da grade
institucional avaliada no modelo UFES. Para Vitória (CC e EC), há valores publicados para
2023/2, 2024/1, 2025/1, 2025/2, 2026/1 e 2026/2. O manifesto identifica por SHA-256
as instâncias, as grades, os pesos e as saídas. Para Alegre, o autor adotou as grades
reconstruídas de 2023/2 e 2024/1 a partir dos TXT enviados por Edmar.
[Grades recebidas de Alegre](#grades-recebidas-de-alegre).

## Resultado atual

Fonte: `resultados/fo_ufes.csv`. Pesos de `config/ufes/pesos_soft.toml`. As quatro VIX de
2025/2026 usam a turma regular: períodos da paridade do semestre, primeira turma de cada
curso, sem optativas, um perfil por período. VIX_20232 e VIX_20241 mantêm seu recorte próprio.
Cadastro vigente: LabGrad1
com 44 lugares, LabGrad2 com 30, LabGrad3 com 45 e LabGrad4 com 45 a partir de 2024/1.
TXT, CSV, Excel, valores LaTeX e manifesto usam a mesma avaliação no Python 3.11.9.
O manifesto registra a execução e os hashes. O artigo ICCSA, a dissertação e a versão
preservada do SBPO leem `resultados/valores_manual.tex`.

As ambiguidades de sala são decisões de reconstrução: escolhe-se um recurso admissível,
priorizando os locais publicados. Uma escolha automática não confirma o local histórico.
Nas quatro VIX de 2025/2026, os 312 encontros estão aprovados pela validação completa;
210 usam um local publicado (27 no lado escolhido de um par), 69 foram reatribuídos e
33 projetados no cadastro. Itens da antiga conferência que ficaram fora da turma regular
não integram essa solução. Esse recorte difere da exclusão de todas as subturmas decimais.

| Instância | FO | Factível | Janelas | Estab. horário | Compactação | Estab. sala | Aulas |
|---|---:|---|---:|---:|---:|---:|---:|
| VIX_20232 | 1170 | sim | 150 | 20 | 1000 | 0 | 65 |
| VIX_20241 | 945 | sim | 200 | 45 | 700 | 0 | 79 |
| VIX_20251 | 1560 | sim | 200 | 45 | 1300 | 15 | 87 |
| VIX_20252 | 1325 | sim | 100 | 25 | 1200 | 0 | 70 |
| VIX_20261 | 1295 | sim | 250 | 40 | 1000 | 5 | 83 |
| VIX_20262 | 1555 | sim | 300 | 35 | 1200 | 20 | 72 |

- Optativas no turno e sobrecarga do professor valem 0 nas seis. Todas as 456 aulas
  estão alocadas exatamente uma vez, sem violações hard.
- A referência projetada da VIX_20262 com salas estáveis (`construir_solucao_referencia`,
  teste `test_comparacao_referencia_ufes.py`) vale 1535: mesmas parcelas de tempo, estabilidade
  de sala 0 em vez de 20, porque aqui o MILP põe a fidelidade ao local publicado antes da
  estabilidade.

As saídas históricas estão em `historico/`, identificadas na tabela de conteúdo.
Valores e diagnósticos antigos ficam no [CHANGELOG](../../../CHANGELOG.md), sem
substituir a avaliação corrente nem permitir comparação entre entradas diferentes.

### Instâncias de treino VIX_20232 e VIX_20241

- São instâncias de treino (sintonia do irace): a FO da grade UFES nelas é descritiva e não
  sustenta conclusão de generalização.
- Elas não têm gerador nem `referencia_ufes.csv` de origem. O horário oficial sai de
  `referencia_vix_antigas.py`, a partir das planilhas "Horários e Locais" do DI de cada
  semestre, com a correspondência curso da instância para código e turma registrada no script
  e no `manifesto_fontes.json` de cada pacote (regras: turma única, turno do currículo ou
  docente do PDF de oferta do DI). As 21 aulas fixas de VIX_20232 e as 35 de VIX_20241 batem
  com as células publicadas.
- Em VIX_20232, COMPSOC_CC e COMPSOC_EC têm o docente JOSE na instância; na grade, a turma 01
  (seg/qua 15h-17h) é de outra professora. Pelo turno do currículo, COMPSOC_CC recebe essa
  turma e as duas janelas de JOSE na quarta (100 na FO) decorrem dessa simplificação da
  instância, que vale igualmente para o ALNS.

## Grades recebidas de Alegre

Em 17/12/2026, o professor Edmar enviou ao autor as grades de 2023/2 e 2024/1. Os pacotes
de cada instância preservam os bytes dos originais. Cada linha informa disciplina, recurso,
dia e horário, com índices a partir de zero. O TXT avaliado em Vitória contém também uma
quinta coluna com o professor. Para Alegre, o cadastro identifica o docente quando há um
único elegível. Nos demais encontros, o diagnóstico considera cada atribuição permitida
pelo modelo, mantendo os horários e os recursos recebidos.
[TXT de 2023/2](../../../data/pacotes_instancias/ufes/ALG_20232/fontes_originais/ALG_20232_SolManual.txt) ·
[TXT de 2024/1](../../../data/pacotes_instancias/ufes/ALG_20241/fontes_originais/ALG_20241_SolManual.txt).

| Referência adotada | Disciplinas | Aulas alocadas / previstas | Violações obrigatórias | FO |
|---|---:|---:|---:|---:|
| [ALG_20232](solucoes/ALG_20232.txt) | 50 | 94/94 | 0 | 12.685 |
| [ALG_20241](solucoes/ALG_20241.txt) | 43 | 79/79 | 0 | 9.175 |

Em 2023/2, a reconstrução conserva todos os dias, horários e recursos enviados. O cadastro
determina o docente de 90 encontros. Para os demais, o autor adotou Larice na quarta (5) e
Alex na sexta (4) em `INTROINFO`, e Dayan na segunda (5) e Edmar na quinta (5) em `PROG1SI`.
As 16 atribuições possíveis são factíveis no TXT original. As dez FOs distintas, de 11.535
a 12.885, decorrem de diferenças nas janelas e na sobrecarga docente.
[Docentes da instância](../../../data/instances/ufes/ALG_20232.txt) ·
[Diagnóstico e hashes das entradas](resultados/diagnostico_manual_alegre.json).

No TXT original de 2024/1, a sala S4 recebe simultaneamente `CIRCDIG` e `ALGNUM` na quinta no horário 2,
`LOGCOMP1` e `LINAUT` na quinta no 3, `CALCB` e `ALGNUM` na sexta no 2, e `ALGLIN` e
`LINAUT` na sexta no 3. `EMPRENDCC` aparece na terça no horário 2 e a instância a fixa na
quinta no 3. Essas cinco violações ocorrem em todas as atribuições de `FPW`, cujos encontros
de segunda e quarta no horário 4 admitem Gio ou Simone.
[Instância ALG_20241](../../../data/instances/ufes/ALG_20241.txt).

Para propor uma correção de 2024/1, foram comparadas as realocações que mudam o período
de `EMPRENDCC` e de apenas uma das duas aulas que ocupavam a S4 na quinta no horário 3.
As demais mudanças restringem-se à troca de sala nos quatro conflitos identificados.
Entre as 42 grades factíveis nesse recorte, uma única atingiu a menor FO, **9.175**,
nas quatro atribuições possíveis de `FPW`. Nela, `EMPRENDCC` vai para quinta no horário 3
e `LOGCOMP1` para sexta no horário 0, ambas na S4. A S9 recebe `ALGNUM` no horário 2
e `LINAUT` no horário 3, na quinta e na sexta. O autor adotou essa grade com Gio na
segunda e Simone na quarta, ambos no horário 4, em `FPW`. As 79 aulas ficam alocadas.
Os dois valores da tabela descrevem as reconstruções adotadas. A confirmação de Edmar
sobre a docência e os ajustes na oferta histórica continua em aberto.
[Grade corrigida](conferencia/proposta_ALG_20241.txt) ·
[Decisões por encontro](conferencia/ajustes_alegre.csv).

Para gerar os dois Excel de Alegre, execute na raiz
`.\.venv\Scripts\python.exe outputs/ufes/referencia_ufes/calcular_fo_ufes.py --atualizar-alegre --excel`.
O comando reutiliza a geração de Vitória e atualiza o CSV e as macros de referência dos
dois campi. Em Alegre, `publicada` no CSV de salas indica que o recurso coincide com o do
TXT recebido. Dia e horário são os índices desse TXT. As abas de cada Excel são
`Salas`, `Curriculos`, `Professores` e `Análise FO`.

Para conferir os dois originais na raiz do repositório, execute
`.\.venv\Scripts\python.exe scripts/analises/avaliar_manual_ufes.py`.
A opção `--grade INSTANCIA TXT` permite avaliar um arquivo com docentes explícitos.
`--saida ARQUIVO.json` grava as atribuições e os hashes em um novo arquivo. O comando
retorna 0 quando determina a FO Manual de todas as grades, e 1 quando alguma depende de
confirmação docente ou é infactível.
[Script de avaliação](../../../scripts/analises/avaliar_manual_ufes.py).

## Conteúdo

| Caminho | O que é |
|---|---|
| `calcular_fo_ufes.py` | Script principal: lê as matrizes, escolhe as salas, grava os TXT e avalia |
| `verificar_resultados.py` | Verificação independente e somente leitura de hashes, cobertura, horários, salas e FO |
| `referencia_vix_antigas.py` | Gera `referencia_ufes.csv` e `manifesto_fontes.json` dos pacotes VIX_20232 e VIX_20241 a partir das grades do DI |
| `solucoes/<instância>.txt` | Grade adotada, com uma linha por aula no formato `curso recurso dia horario professor` |
| `salas/<instância>.csv` | Recurso por encontro e evidência na matriz de Vitória ou no TXT de Alegre |
| `resultados/fo_ufes.csv` | FO, factibilidade, parcelas ponderadas e contagem de aulas por origem |
| `resultados/penalidades.csv` | Cada penalidade soft, com entidade, dia, horário e motivo |
| `resultados/valores_manual.tex` | Valores gerados, lidos pela versão SBPO preservada e pela dissertação; não editar à mão |
| `excel/UFES_<instância>.xlsx` | Planilha da referência Manual no layout das soluções do ALNS, gerada localmente com `--excel` |
| `historico/v20261109/` | Saídas das quatro VIX novas na versão de 09/11/2026 (antes da turma regular) |
| `historico/v20261111_lab2_20/` | Saídas de VIX_20232 e VIX_20241 com `Lab2` de 20 lugares (antes de 11/11/2026) |
| `sensibilidade_compactacao.py` | Reconta a compactação curricular da grade UFES e das execuções de uma campanha do ALNS em cinco variantes (somente leitura) |
| `resultados/sensibilidade_<campanha>*.csv` | Saídas do script acima: uma linha por solução e resumo por instância e variante |
| `resultados/manifesto.json` | Commit, assinatura do modelo, ambiente, pesos, hashes de entradas e saídas, MILP |
| `conferencia/conferencia_manual_ufes.xlsx` | Conferência manual de 04 e 05/11 (histórico; substituída por `salas/`; local, fora do Git como todo `.xlsx`) |

Entradas usadas, sem cópia: `data/instances/ufes/VIX_*.txt`,
`data/pacotes_instancias/ufes/VIX_*/referencia_ufes.csv` e
`data/pacotes_instancias/ufes/VIX_*/fontes_originais/grades/{CC,EC}_Alocacao_Oferta_*.xlsx`.
Os pacotes de VIX_20232 e VIX_20241 contêm as grades do DI, a referência derivada e o
manifesto de procedência. `referencia_vix_antigas.py` é uma ferramenta de preparação
das entradas; não faz parte do recálculo e não deve ser executada para conferir resultados.

## Como reproduzir

Da raiz do repositório, com o `.venv` do projeto (já tem `highspy` 1.15.1):

```powershell
$env:PYTHONHASHSEED = "0"; $env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py --excel
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\verificar_resultados.py
```

O cálculo gera `salas/`, `solucoes/`, `resultados/` e `excel/UFES_<instância>.xlsx`, com
o exportador de planilhas do projeto. A opção `--avaliar --excel` permite reavaliar os TXT
existentes, depois de conferir os hashes de todas as entradas e soluções da geração.
O manifesto identifica as planilhas geradas com `--excel`. No modo `--atualizar-alegre`,
os hashes das planilhas de Vitória são preservados da geração anterior.
O manifesto registra os hashes de todas as entradas e saídas, o ambiente e o estado do
código na geração atual. A reavaliação confere a identidade de curso, dia, horário e
professor com a referência e executa a validação completa do modelo. Uma referência
incompleta ou infactível interrompe o fluxo antes da publicação dos valores LaTeX.

Após o cálculo, compilar a dissertação em `Artigo_Dissertacao/dissertacao_mestrado`:

```powershell
latexmk -pdf dissertacao-vitor_amorim.tex
```

O PDF da dissertação é produzido em `build/`. As tabelas de resultados preliminares
da versão SBPO preservada e a tabela Manual da dissertação usam as mesmas macros para
a FO institucional. A preparação do manuscrito para o
[ICCSA 2027](../../../Artigo_Dissertacao/Artigo_ICCSA2027_AAMDA/README.md) tem seu próprio guia.

## Sensibilidade da compactação

`sensibilidade_compactacao.py` avalia a grade UFES e cada execução concluída de uma campanha do
ALNS com o avaliador do projeto e reconta só a compactação curricular; as outras parcelas não
mudam, e a FO de cada variante é a oficial menos o peso da compactação vezes a diferença de
aulas isoladas. Motivo: os perfis de turmas paralelas (expansão), de partição por conflito e os
grupos de optativas são artefatos de modelagem e podem pesar de forma desigual sobre a UFES e o
ALNS nas versões históricas com essas expansões. No recorte atual de turma regular,
as variantes coincidem por construção; não há essa pendência para fechar o Manual.

| Variante | Como conta as aulas isoladas |
|---|---|
| `oficial` | Soma sobre todos os perfis da instância UFES |
| `media` | Perfis de expansão com peso $1/|P_b|$ por período-base $b$ |
| `uma_vez` | Nos perfis de expansão, cada aula isolada conta uma vez por período-base |
| `sem_artef` | Oficial sem os perfis de partição e sem os grupos de optativas |
| `combinada` | `media` e `sem_artef` juntas |

Exemplo de leitura histórica, com as entradas correspondentes, da raiz:

```powershell
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\sensibilidade_compactacao.py `
    --campanha ufes_20_sementes_180s_20261109 `
    --dir-instancias data/instances_historicas/ufes/v20261109
```

- Com a campanha `em_andamento` o script não roda (retorno 2), para não disputar CPU com o
  ALNS; `--mesmo-em-andamento` força a leitura.
- Execuções cujo `instancia_sha256` difere do arquivo em `--dir-instancias` são ignoradas e
  contadas; FO recalculada diferente da registrada gera aviso. Para campanhas anteriores a
  09/11/2026 (`LabGrad2` com 30 lugares), passe `--dir-instancias` com as versões antigas.
- Saídas: `resultados/sensibilidade_<campanha>.csv` (FO por variante, isoladas por tipo de
  perfil, pares de disciplinas de grupos diferentes no mesmo horário) e
  `resultados/sensibilidade_<campanha>_resumo.csv` (FO UFES; média, desvio, mínimo e máximo do
  ALNS; razão UFES/ALNS; redução percentual; execuções do ALNS abaixo da UFES).

O resultado histórico de verificação do script está no CHANGELOG. Não constitui
comparação com as entradas atuais nem permite atribuir ganhos ao ALNS atual.

## Regras

1. Dia, horário e professor vêm de `referencia_ufes.csv` e nunca mudam. O script confere que
   cada TXT reproduz exatamente essa grade.
2. Sala de cada aula, sempre no cadastro da instância (10 salas e 4 laboratórios nas VIX
   novas; 8 salas nas antigas, com 3 laboratórios em 2023/2 e 4 em 2024/1),
   o mesmo universo do ALNS, inclusive para
   disciplinas de outros departamentos. Sala fixada na própria instância (RFt5, só em
   VIX_20232) é obrigatória. Os nomes atuais dos laboratórios são `LabGrad1..4`.
   MILP lexicográfico
   (HiGHS), em ordem de prioridade:
   1. menos aulas em recurso de tipo ou capacidade incompatível;
   2. mais aulas num local publicado (no par "Sala/Lab", qualquer lado conta);
   3. menor estabilidade de sala (recursos distintos menos 1, por curso);
   4. desempate pelo recurso de menor capacidade.
3. Origem registrada em `salas/*.csv`:
   - `publicada`: único local publicado, no cadastro e compatível;
   - `publicada_lado_do_par`: célula "Sala/Lab", lado compatível com o tipo;
   - `publicada_incompativel`: local publicado mantido apesar do tipo (nenhum caso desde 11/11/2026);
   - `reatribuida`: havia local publicado no cadastro, mas incompatível ou ocupado;
   - `projetada`: local fora do cadastro (CT1, CT2, CT12, CCE...) ou não informado;
   - `fixada_na_instancia`: sala fixada pela instância diferente do local publicado (FISEX em
     LabGrad3, publicado no CCE LabFisica, VIX_20232).
4. Avaliação pelo `Avaliador` do projeto, sem nenhuma alteração de código.

## Ressalvas

- Na versão turma regular há 69 aulas reatribuídas nas quatro VIX novas (25, 16, 13 e 15).
  A escolha respeita tipo, capacidade e ocupação no cadastro vigente. Não são violações
  da solução final; são diferenças documentadas em relação aos locais publicados.
- As reatribuições vêm das premissas da instância (tipo S/L por oferta, alunos = vagas
  ofertadas, cadastro restrito ao CT9 e CT13), não de erro da grade publicada.
- COMPSOC_T01 e COMPSOC_T04 (2026/2) aparecem na matriz na mesma sala e bloco (CT12 Sala 201,
  fora do cadastro). O relatório do DI mostra duas turmas com docentes distintos; cada uma
  recebe uma sala própria do cadastro.
- Nas instâncias antigas há 14 reatribuições em VIX_20232 e 5 em VIX_20241, usando o
  cadastro padronizado vigente. As capacidades anteriores pertencem às versões históricas.
- As planilhas do DI de 2023/2 e 2024/1 foram modificadas no Drive depois do semestre; são a
  última versão publicada.
- A pasta é versionada por exceção no `.gitignore`; arquivos `.xlsx` continuam fora do Git.

## Conclusão e limite de uso

A reconstrução Manual está concluída para seis entradas de Vitória e duas de Alegre.
As ambiguidades de sala foram resolvidas pelo critério autorizado de factibilidade,
com preferência pelos locais publicados. Não há confirmação individual de sala pendente
para calcular esses valores. A FO é exata para cada solução reconstruída, sob as premissas
da instância; sua interpretação como retrato da operação real depende dessas simplificações.

O processo não certifica a oferta completa fora do recorte. Também não certifica a qualidade
do ALNS: comparar exige execuções com os mesmos hashes de instância, modelo e pesos.
Essa comparação pertence à campanha experimental e não impede encerrar o cálculo Manual.
As versões históricas e a antiga planilha de conferência são evidências preservadas, não
pendências a responder. Estudos opcionais de sensibilidade não fazem parte deste fechamento.
