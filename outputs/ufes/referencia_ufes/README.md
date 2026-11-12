# Referência UFES: FO das grades publicadas no portal

Finalidade: calcular, com a função objetivo atual do projeto, o valor das grades de horário
que a UFES ofertou em Vitória (CC e EC) em 2023/2, 2024/1, 2025/1, 2025/2, 2026/1 e 2026/2.
É a coluna
"Manual" da tabela UFES do artigo. Tudo o que serve a esse cálculo está nesta pasta; as
entradas ficam nos pacotes de instância e são identificadas por SHA-256 no manifesto.

## Resultado (11/11/2026)

Fonte: `resultados/fo_ufes.csv`. Pesos de `config/ufes/pesos_soft.toml`. Instâncias na versão
turma regular de 11/11/2026: períodos da paridade do semestre, primeira turma de cada curso,
sem optativas, um perfil por período (ver `CHANGELOG.md`).

| Instância | FO | Factível | Janelas | Estab. horário | Compactação | Estab. sala | Aulas |
|---|---:|---|---:|---:|---:|---:|---:|
| VIX_20251 | 1550 | sim | 200 | 45 | 1300 | 5 | 87 |
| VIX_20252 | 1325 | sim | 100 | 25 | 1200 | 0 | 70 |
| VIX_20261 | 1295 | sim | 250 | 40 | 1000 | 5 | 83 |
| VIX_20262 | 1550 | sim | 300 | 35 | 1200 | 15 | 72 |

- Optativas no turno e sobrecarga do professor valem 0 nas quatro.
- A referência projetada da VIX_20262 com salas estáveis (`construir_solucao_referencia`,
  teste `test_comparacao_referencia_ufes.py`) vale 1535: mesmas parcelas de tempo, estabilidade
  de sala 0 em vez de 15, porque aqui o MILP põe a fidelidade ao local publicado antes da
  estabilidade.
- Na versão de 09/11/2026 as mesmas grades valiam 9895, 8170, 7645 e 6640. A queda vem sobretudo
  da compactação (8400 para 1300 em 2025/1): ela somava aulas isoladas em 31 a 37 perfis
  (expansões A/B, partições e grupos de optativas) e agora soma em 9. Há também menos aulas
  (149 para 87 em 2025/1). Os valores não são comparáveis entre versões.

### Versão de 09/11/2026 (histórico)

Saídas preservadas em `historico/v20261109/` (TXT, salas, resultados; planilhas locais), sobre as
instâncias de `data/instances_historicas/ufes/v20261109`, com `LabGrad2` em 40 lugares.

| Instância | FO | Factível | Janelas | Estab. horário | Compactação | Estab. sala | Projeção antiga |
|---|---:|---|---:|---:|---:|---:|---:|
| VIX_20251 | 9895 | sim | 1400 | 75 | 8400 | 20 | 9875 |
| VIX_20252 | 8170 | sim | 600 | 70 | 7500 | 0 | 8170 |
| VIX_20261 | 7645 | sim | 1050 | 85 | 6500 | 10 | IF |
| VIX_20262 | 6640 | sim | 850 | 65 | 5700 | 25 | 6615 |

"Projeção antiga" é o valor de `construir_solucao_referencia`, que inventa uma sala estável por
curso, na versão com LabGrad2 de 30 lugares. As parcelas de tempo são idênticas; só a
estabilidade de sala muda.

### Instâncias de treino VIX_20232 e VIX_20241 (11/11/2026)

Mesma régua, nas instâncias do ERI-ES com o `Lab2` corrigido para 40 lugares em 11/11/2026
(única alteração; ver `CHANGELOG.md`). Fonte: `resultados/fo_ufes.csv`.

| Instância | FO | Factível | Janelas | Estab. horário | Compactação | Estab. sala |
|---|---:|---|---:|---:|---:|---:|
| VIX_20232 | 1170 | sim | 150 | 20 | 1000 | 0 |
| VIX_20241 | 945 | sim | 200 | 45 | 700 | 0 |

- São instâncias de treino (sintonia do irace): a FO da grade UFES nelas é descritiva e não
  sustenta conclusão de generalização.
- Elas não têm gerador nem `referencia_ufes.csv` de origem. O horário oficial sai de
  `referencia_vix_antigas.py`, a partir das planilhas "Horários e Locais" do DI de cada
  semestre, com a correspondência curso da instância para código e turma registrada no script
  e no `manifesto_fontes.json` de cada pacote (regras: turma única, turno do currículo ou
  docente do PDF de oferta do DI). As 21 aulas fixas de VIX_20232 e as 35 de VIX_20241 batem
  com as células publicadas.
- Até 11/11/2026, com o `Lab2` em 20 lugares, VIX_20241 tinha 1 violação inevitável (FO 950):
  na segunda 11h-13h há três aulas tipo L de 40 alunos (PIC2 e PLAB fixadas, ED_EC da grade)
  e só Lab1 e Lab3 tinham 40 lugares. Na grade real essa aula de ED é em sala comum e o PLab usa
  laboratório do CT2. Com o `Lab2` em 40, as três cabem e a grade é factível. Saídas da versão
  anterior em `historico/v20261111_lab2_20/`.
- Em VIX_20232, COMPSOC_CC e COMPSOC_EC têm o docente JOSE na instância; na grade, a turma 01
  (seg/qua 15h-17h) é de outra professora. Pelo turno do currículo, COMPSOC_CC recebe essa
  turma e as duas janelas de JOSE na quarta (100 na FO) decorrem dessa simplificação da
  instância, que vale igualmente para o ALNS.

## Conteúdo

| Caminho | O que é |
|---|---|
| `calcular_fo_ufes.py` | Script principal: lê as matrizes, escolhe as salas, grava os TXT e avalia |
| `referencia_vix_antigas.py` | Gera `referencia_ufes.csv` e `manifesto_fontes.json` dos pacotes VIX_20232 e VIX_20241 a partir das grades do DI |
| `solucoes/VIX_*.txt` | A solução da UFES: uma linha por aula, `curso recurso dia horario professor` |
| `salas/VIX_*.csv` | Por aula: sala escolhida, origem da escolha, locais publicados e célula da matriz |
| `resultados/fo_ufes.csv` | FO, factibilidade, parcelas ponderadas e contagem de aulas por origem |
| `resultados/penalidades.csv` | Cada penalidade soft, com entidade, dia, horário e motivo |
| `excel/UFES_VIX_*.xlsx` | Planilha no layout das soluções do ALNS: Salas, Curriculos, Professores e Análise FO, com o nome do currículo por extenso (gerada com `--excel`; fora do Git) |
| `historico/v20261109/` | Saídas das quatro VIX novas na versão de 09/11/2026 (antes da turma regular) |
| `historico/v20261111_lab2_20/` | Saídas de VIX_20232 e VIX_20241 com `Lab2` de 20 lugares (antes de 11/11/2026) |
| `sensibilidade_compactacao.py` | Reconta a compactação curricular da grade UFES e das execuções de uma campanha do ALNS em cinco variantes (somente leitura) |
| `resultados/sensibilidade_<campanha>*.csv` | Saídas do script acima: uma linha por solução e resumo por instância e variante |
| `resultados/manifesto.json` | Commit, assinatura do modelo, ambiente, pesos, hashes de entradas e saídas, MILP |
| `conferencia/conferencia_manual_ufes.xlsx` | Conferência manual de 04 e 05/11 (histórico; substituída por `salas/`; local, fora do Git como todo `.xlsx`) |

Entradas usadas, sem cópia: `data/instances/ufes/VIX_*.txt`,
`data/pacotes_instancias/ufes/VIX_*/referencia_ufes.csv` e
`data/pacotes_instancias/ufes/VIX_*/fontes_originais/grades/{CC,EC}_Alocacao_Oferta_*.xlsx`.
Os pacotes de VIX_20232 e VIX_20241 foram criados em 10/11/2026 só com as grades do DI, a
referência derivada e o manifesto de procedência.

## Como reproduzir

Da raiz do repositório, com o `.venv` do projeto (já tem `highspy` 1.15.1):

```powershell
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\referencia_vix_antigas.py
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py --avaliar
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py --avaliar --excel
```

O primeiro só é necessário se as grades de 2023/2 ou 2024/1 mudarem. O segundo gera `salas/`,
`solucoes/` e `resultados/`. O terceiro só reavalia os TXT existentes. O quarto também exporta `excel/UFES_<instância>.xlsx` com o mesmo exportador das planilhas
do ALNS (`timetable/visualization/export_pipeline.py`, `exportar_excel_horarios`).
Duas gerações seguidas produziram TXT e CSV byte a byte idênticos. Em 11/11/2026 a geração
e as planilhas rodaram na VM Linux do autor (Python 3.11.17, HiGHS 1.15.1, commit registrado no
manifesto, sem código alterado). Rodar de novo no `.venv` do Windows (Python 3.11.9) atualiza
commit e ambiente no manifesto.

## Sensibilidade da compactação

`sensibilidade_compactacao.py` avalia a grade UFES e cada execução concluída de uma campanha do
ALNS com o avaliador do projeto e reconta só a compactação curricular; as outras parcelas não
mudam, e a FO de cada variante é a oficial menos o peso da compactação vezes a diferença de
aulas isoladas. Motivo: os perfis de turmas paralelas (expansão), de partição por conflito e os
grupos de optativas são artefatos de modelagem e podem pesar de forma desigual sobre a UFES e o
ALNS (doc de projeto `claude/perfis_curriculares_justica_20261110.md`).

| Variante | Como conta as aulas isoladas |
|---|---|
| `oficial` | Soma sobre todos os perfis (FO atual, semântica do ITC-2007) |
| `media` | Perfis de expansão com peso $1/|P_b|$ por período-base $b$ |
| `uma_vez` | Nos perfis de expansão, cada aula isolada conta uma vez por período-base |
| `sem_artef` | Oficial sem os perfis de partição e sem os grupos de optativas |
| `combinada` | `media` e `sem_artef` juntas |

Depois que a campanha terminar, da raiz do repositório:

```powershell
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\sensibilidade_compactacao.py --campanha ufes_20_sementes_180s_20261109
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

Teste de 10/11/2026 na campanha antiga `ufes_20_sementes_1480` (7 execuções por instância,
instâncias antigas com SHA-256 conferido, nenhuma FO divergente). Reproduz a análise manual
anterior. Razão entre a FO da UFES e a média do ALNS, calculada pelo script:

| Instância | oficial | media | uma_vez | sem_artef | combinada |
|---|---:|---:|---:|---:|---:|
| VIX_20251 | 3,63 | 4,10 | 3,59 | 2,75 | 2,74 |
| VIX_20252 | 4,07 | 4,01 | 4,03 | 3,04 | 2,75 |
| VIX_20261 | 4,29 | 4,29 | 3,71 | 3,82 | 3,63 |
| VIX_20262 | 4,03 | 3,87 | 3,79 | 4,50 | 4,26 |

O ALNS fica abaixo da UFES nas 7 execuções, em todas as variantes. A direção é robusta; a
magnitude varia de 2,7 a 4,5 vezes, e a maior queda vem de retirar partição e optativas em
2025/1 e 2025/2. Esses números são da campanha antiga e servem só como teste do script; a
comparação do artigo usa a campanha nova.

## Regras

1. Dia, horário e professor vêm de `referencia_ufes.csv` e nunca mudam. O script confere que
   cada TXT reproduz exatamente essa grade.
2. Sala de cada aula, sempre no cadastro da instância (10 salas e 4 laboratórios nas VIX
   novas; 8 salas e 3 laboratórios nas antigas), o mesmo universo do ALNS, inclusive para
   disciplinas de outros departamentos. Sala fixada na própria instância (RFt5, só em
   VIX_20232) é obrigatória. Nas instâncias antigas, `LabGrad1` e `LabGrad3` da grade
   correspondem a `Lab1` e `Lab3`. MILP lexicográfico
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
     Lab3, publicado no CCE LabFisica, VIX_20232).
4. Avaliação pelo `Avaliador` do projeto, sem nenhuma alteração de código.

## Ressalvas

- Até 09/11/2026 o `LabGrad2` tinha 30 lugares e VIX_20261 tinha 1 violação hard (RFt6):
  na quarta 15h-17h havia 4 aulas tipo L de 40 alunos para 3 laboratórios com 40 lugares ou
  mais. Com a capacidade confirmada pelos professores (40), as quatro grades ficaram factíveis.
- Na versão turma regular há 75 aulas reatribuídas nas quatro VIX novas (28, 16, 14 e 17).
  São 18 por capacidade de sala comum (Sala202 e Sala206 com 40 lugares, CT13_Sala2 com 30,
  para turmas de 40 a 50 vagas). As outras 57 são por tipo S/L: aula tipo L publicada em sala
  comum, ou tipo S publicada em laboratório. Não são violações; a capacidade dessas salas pode
  ser confirmada com os professores.
- As reatribuições vêm das premissas da instância (tipo S/L por oferta, alunos = vagas
  ofertadas, cadastro restrito ao CT9 e CT13), não de erro da grade publicada.
- COMPSOC_T01 e COMPSOC_T04 (2026/2) aparecem na matriz na mesma sala e bloco (CT12 Sala 201,
  fora do cadastro). O relatório do DI mostra duas turmas com docentes distintos; cada uma
  recebe uma sala própria do cadastro.
- Nas instâncias antigas as reatribuições têm as mesmas causas: tipo L em disciplinas que a
  grade põe em sala comum, Sala202 com 35 lugares e, em VIX_20241, Sala104 com 20 lugares para
  turmas de 40 (22 aulas em VIX_20232 e 24 em VIX_20241).
- As planilhas do DI de 2023/2 e 2024/1 foram modificadas no Drive depois do semestre; são a
  última versão publicada.
- A pasta é versionada por exceção no `.gitignore`; arquivos `.xlsx` continuam fora do Git.

## Status

- [x] Extração dos locais publicados (8 matrizes CC/EC)
- [x] Alocação de salas com ótimo comprovado nas quatro instâncias
- [x] Soluções em TXT e FO calculada com o avaliador atual
- [x] Conferência: parcelas de tempo iguais às da projeção antiga; hashes das entradas registrados no manifesto
- [x] Instâncias VIX revisadas com `LabGrad2` = 40 (09/11/2026); 41 testes de instância e referência passam
- [x] Instâncias VIX novas na versão turma regular (11/11/2026); FO e planilhas recalculadas, saídas antigas em `historico/v20261109/`
- [ ] Rodar construtivo, iniciais e ALNS na versão turma regular antes de comparar
- [x] Comentário de procedência em `tabela_horario.tex` aponta esta pasta
- [x] Pasta versionada no Git (exceção no `.gitignore`)
- [x] Atualizar os valores da coluna Manual na tabela do artigo (Tabela 6, $f_M$)
- [x] Script de sensibilidade da compactação criado e testado na campanha antiga
- [ ] (Opcional) Sensibilidade na campanha `ufes_20_sementes_180s_20261109`, que usou a versão de 09/11/2026: passar `--dir-instancias data/instances_historicas/ufes/v20261109`. Na versão turma regular as cinco variantes coincidem por construção (um perfil por período, sem partição nem optativas)
- [x] Grades de VIX_20232 e VIX_20241 extraídas das planilhas do DI, FO calculada e planilhas Excel geradas (10/11/2026)
- [x] VIX_20241 factível com `Lab2` = 40 (11/11/2026); Tabela 6 atualizada
- [ ] Rodar uma vez no `.venv` do Windows (roteiro em `RETOMADA_CAMPANHA_UFES.md`)
