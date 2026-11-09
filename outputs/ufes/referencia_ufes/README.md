# Referência UFES: FO das grades publicadas no portal

Finalidade: calcular, com a função objetivo atual do projeto, o valor das grades de horário
que a UFES ofertou em Vitória (CC e EC) em 2025/1, 2025/2, 2026/1 e 2026/2. É a coluna
"Manual" da tabela UFES do artigo. Tudo o que serve a esse cálculo está nesta pasta; as
entradas ficam nos pacotes de instância e são identificadas por SHA-256 no manifesto.

## Resultado (09/11/2026)

Fonte: `resultados/fo_ufes.csv`. Pesos de `config/ufes/pesos_soft.toml`. Instâncias na versão
de 09/11/2026, com `LabGrad2` em 40 lugares (ver `CHANGELOG.md`).

| Instância | FO | Factível | Janelas | Estab. horário | Compactação | Estab. sala | Projeção antiga |
|---|---:|---|---:|---:|---:|---:|---:|
| VIX_20251 | 9895 | sim | 1400 | 75 | 8400 | 20 | 9875 |
| VIX_20252 | 8170 | sim | 600 | 70 | 7500 | 0 | 8170 |
| VIX_20261 | 7645 | sim | 1050 | 85 | 6500 | 10 | IF |
| VIX_20262 | 6640 | sim | 850 | 65 | 5700 | 25 | 6615 |

Optativas no turno e sobrecarga do professor valem 0 nas quatro. "Projeção antiga" é o valor
de `construir_solucao_referencia`, que inventa uma sala estável por curso, na versão anterior das
instâncias (LabGrad2 com 30 lugares). As parcelas de
tempo são idênticas; só a estabilidade de sala muda, porque agora as salas seguem a grade.

## Conteúdo

| Caminho | O que é |
|---|---|
| `calcular_fo_ufes.py` | Único script: lê as matrizes, escolhe as salas, grava os TXT e avalia |
| `solucoes/VIX_*.txt` | A solução da UFES: uma linha por aula, `curso recurso dia horario professor` |
| `salas/VIX_*.csv` | Por aula: sala escolhida, origem da escolha, locais publicados e célula da matriz |
| `resultados/fo_ufes.csv` | FO, factibilidade, parcelas ponderadas e contagem de aulas por origem |
| `resultados/penalidades.csv` | Cada penalidade soft, com entidade, dia, horário e motivo |
| `resultados/manifesto.json` | Commit, assinatura do modelo, ambiente, pesos, hashes de entradas e saídas, MILP |
| `conferencia/conferencia_manual_ufes.xlsx` | Conferência manual de 04 e 05/11 (histórico; substituída por `salas/`; local, fora do Git como todo `.xlsx`) |

Entradas usadas, sem cópia: `data/instances/ufes/VIX_*.txt`,
`data/pacotes_instancias/ufes/VIX_*/referencia_ufes.csv` e
`data/pacotes_instancias/ufes/VIX_*/fontes_originais/grades/{CC,EC}_Alocacao_Oferta_*.xlsx`.

## Como reproduzir

Da raiz do repositório, com o `.venv` do projeto (já tem `highspy` 1.15.1):

```powershell
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py
.\.venv\Scripts\python.exe outputs\ufes\referencia_ufes\calcular_fo_ufes.py --avaliar
```

O primeiro gera `salas/`, `solucoes/` e `resultados/`. O segundo só reavalia os TXT existentes.
Duas gerações seguidas produziram TXT e CSV byte a byte idênticos.

## Regras

1. Dia, horário e professor vêm de `referencia_ufes.csv` e nunca mudam. O script confere que
   cada TXT reproduz exatamente essa grade.
2. Sala de cada aula, sempre no cadastro da instância (10 salas e 4 laboratórios), o mesmo
   universo do ALNS, inclusive para disciplinas de outros departamentos. MILP lexicográfico
   (HiGHS), em ordem de prioridade:
   1. menos aulas em recurso de tipo ou capacidade incompatível;
   2. mais aulas num local publicado (no par "Sala/Lab", qualquer lado conta);
   3. menor estabilidade de sala (recursos distintos menos 1, por curso);
   4. desempate pelo recurso de menor capacidade.
3. Origem registrada em `salas/*.csv`:
   - `publicada`: único local publicado, no cadastro e compatível;
   - `publicada_lado_do_par`: célula "Sala/Lab", lado compatível com o tipo;
   - `publicada_incompativel`: local publicado mantido apesar do tipo (nenhuma aula na versão atual);
   - `reatribuida`: havia local publicado no cadastro, mas incompatível ou ocupado;
   - `projetada`: local fora do cadastro (CT1, CT2, CT12, CCE...) ou não informado.
4. Avaliação pelo `Avaliador` do projeto, sem nenhuma alteração de código.

## Ressalvas

- Até 09/11/2026 o `LabGrad2` tinha 30 lugares e VIX_20261 tinha 1 violação hard (RFt6):
  na quarta 15h-17h havia 4 aulas tipo L de 40 alunos para 3 laboratórios com 40 lugares ou
  mais. Com a capacidade confirmada pelos professores (40), as quatro grades são factíveis e
  a FO não mudou. Na versão atual POO_T01_02 vai para LabGrad4 nesse bloco (`reatribuida`).
- Restam 20 aulas reatribuídas por capacidade de sala comum (Sala202 e Sala206 com 40 lugares,
  CT13_Sala2 com 30, para turmas de 32 a 50 vagas) e as reatribuídas por tipo S/L. Não são
  violações; a capacidade dessas salas pode ser confirmada com os professores.
- As reatribuições vêm das premissas da instância (tipo S/L por oferta, alunos = vagas
  ofertadas, cadastro restrito ao CT9 e CT13), não de erro da grade publicada.
- COMPSOC_T01 e COMPSOC_T04 (2026/2) aparecem na matriz na mesma sala e bloco (CT12 Sala 201,
  fora do cadastro). O relatório do DI mostra duas turmas com docentes distintos; cada uma
  recebe uma sala própria do cadastro.
- A pasta é versionada por exceção no `.gitignore`; arquivos `.xlsx` continuam fora do Git.

## Status

- [x] Extração dos locais publicados (8 matrizes CC/EC)
- [x] Alocação de salas com ótimo comprovado nas quatro instâncias
- [x] Soluções em TXT e FO calculada com o avaliador atual
- [x] Conferência: parcelas de tempo iguais às da projeção antiga; hashes das entradas registrados no manifesto
- [x] Instâncias VIX revisadas com `LabGrad2` = 40 (09/11/2026); 41 testes de instância e referência passam
- [ ] Rodar construtivo, iniciais e ALNS na versão nova das instâncias antes de comparar
- [x] Comentário de procedência em `tabela_horario.tex` aponta esta pasta
- [x] Pasta versionada no Git (exceção no `.gitignore`)
- [ ] Atualizar os valores da coluna Manual na tabela do artigo
- [ ] Rodar uma vez no `.venv` do Windows (roteiro em `RETOMADA_CAMPANHA_UFES.md`)
