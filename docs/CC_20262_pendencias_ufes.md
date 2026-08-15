# Instância CC_20262 — pendências a confirmar com a coordenação da UFES

Curso de Ciência da Computação, semestre 2026/2.

> **Escopo (decisão de 2026-08-13): FORA do experimento por enquanto.**
> A instância ainda está em construção — bloqueada pelo dado de salas/laboratórios
> (§1). Os experimentos da versão-base rodam sobre as 5 instâncias do COMP-UFES
> (toy_UFES, ALG_20232, ALG_20241, VIX_20232, VIX_20241). CC_20262 entra só depois
> de a coordenação responder e a instância ficar resolvível.

## Fontes utilizadas

| Fonte | Papel |
|---|---|
| `data/CC_Alocação_Oferta - 2026_2 - Ciência da Computação.xlsx` | Única fonte do **período** de cada turma → base dos currículos |
| `data/informatica.pdf` — *Oferta de Disciplinas por Departamento (Modelo Ufes)*, Depto. de Informática, emitido em 23/07/2026 | Fonte primária de **professor, vagas e horário** |
| `data/oferta_di_20262.json` | Cache versionado da extração do PDF (87 turmas, 10 cursos) |

**Validação cruzada:** as 33 turmas do Departamento de Informática presentes na
planilha têm horário **idêntico** no PDF. As 3 restantes (`MAT15931`,
`MAT15932`, `STA15932`) não constam do PDF — são de departamentos externos.

## Estado atual da instância

38 cursos · 14 currículos · 22 professores · 6 aulas fixas · 5 dias × 6 horários de 2h.

`scripts/validar_instancia_cc_20262.py` confirma que a **grade praticada pela
UFES é uma solução viável da instância** (exceto pela restrição de sala, não
verificável). Ela serve, portanto, de baseline de comparação.

---

## 1. Salas e laboratórios — BLOQUEANTE

Nenhuma das duas fontes informa sala: a planilha traz `CT? - Sala ?` em todas as
células e o relatório do departamento não possui coluna de sala.

As seções `SALAS:` e `LABS:` da instância estão **vazias**, o que a torna
tecnicamente não resolvível até o dado chegar.

**Perguntar:**

- Quais salas e laboratórios ficam disponíveis para o curso, com **código
  (prédio + número) e capacidade**?
- Há salas de uso exclusivo do Departamento de Informática ou todas são
  compartilhadas com outros departamentos do CT?

Ao receber, basta preencher `SALAS_UFES` e `LABS_UFES` em
`scripts/gerar_instancia_cc_20262.py` e regerar.

## 2. Quais disciplinas exigem laboratório

Nenhuma fonte distingue sala comum de laboratório. Todas as 38 disciplinas
estão marcadas como tipo `S` (sala).

**Perguntar:** quais disciplinas precisam de laboratório de informática?
(Candidatas naturais: Programação I e II, POO, Estruturas de Dados, Técnicas de
Busca e Ordenação, Banco de Dados I, Redes, Computação Gráfica, Mobile,
Introdução à Ciência de Dados, Sistemas Orientados a Eventos.)

Preencher em `DISCIPLINAS_LABORATORIO`.

## 3. Disciplinas de departamentos externos

Estão na grade de Ciência da Computação, mas fora do relatório do
Departamento de Informática — sem professor e sem nº de alunos:

| Código | Sigla | Horário na planilha |
|---|---|---|
| `MAT15931` turma 02 | Calc2 | Seg e Qua, 13h-15h |
| `MAT15932` turma 05 | AlgLin | Ter e Qui, 07h-09h |
| `STA15932` turma 11 | Prob | Seg e Qua, 11h-13h |

Estão modeladas como **aulas fixas** (o Departamento de Informática não controla
esses horários), com professor `PROF_EXTERNO_01..03` e 0 alunos.

**Perguntar:** professor responsável e nº de vagas de cada uma. Confirmar
também se os horários são de fato imutáveis.

## 4. Encontros de 4h começando às 8h

Dois encontros não se encaixam na malha de 2h iniciada às 7h:

| Disciplina | Turma | Horário no PDF |
|---|---|---|
| `INF16159` Computação e Sociedade | 03 | **Sexta, 08h-12h** |
| `INF17421` Tópicos em Engenharia de Software | 01 | **Quarta, 08h-12h** |

Ambos foram reposicionados para **09h-13h** (horários 1 e 2) para caber no
modelo, preservando dia e duração.

**Perguntar:** o início às 8h é intencional? Se sim, a granularidade do modelo
precisa mudar (blocos de 1h) ou esses encontros precisam de tratamento especial.

## 5. Turmas no PDF que não estão na planilha

| Código | Turma | Professor | Horário | Tratamento adotado |
|---|---|---|---|---|
| `INF16154` Arquitetura e Organização de Computadores | 03 | Jadir Eduardo Souza Lucas | Ter e Qui, 07h-09h | Incluída **sem currículo** (ver item 6) |
| `INF17407` Meta-heurísticas | 01 | Maria Claudia Silva Boeres | Seg e Qua, 17h-19h | Optativa, grupo `CC_OPTA` |
| `INF17421` Tópicos em Engenharia de Software | 01 | Monalessa Perini Barcellos | Qua, 08h-12h | Optativa, grupo `CC_OPTA` |

**Perguntar:** a planilha está desatualizada em relação ao PDF, ou essas turmas
foram deliberadamente omitidas da grade sugerida?

Excluídas da instância por não terem horário: `INF16186` Estágio Supervisionado,
`INF16187` TCC I, `INF16188` TCC II.

## 6. `INF16154` turma 03 conflita com AlgLin

A turma 03 de Arquitetura e Organização de Computadores está em **Ter e Qui,
07h-09h**, exatamente o horário de `MAT15932` AlgLin turma 05 — a outra
disciplina do 3º período nesse horário. Nenhuma combinação viável de turmas do
3º período a acomoda.

Foi incluída na instância **sem vínculo de currículo** (ainda compete por
professor e sala, mas não gera conflito de currículo).

**Perguntar:** a que perfil de aluno essa turma se destina? Alunos fora de fase
que já cursaram AlgLin?

## 7. Optativas simultâneas

`INF16022` Segurança em Computação e `INF17407` Meta-heurísticas estão **ambas
em Seg e Qua, 17h-19h**. Como o modelo aplica conflito de currículo também às
optativas, elas foram separadas em dois grupos (`CC_OPTA` e `CC_OPTB`).

**Perguntar:** é aceitável que duas optativas colidam, ou a coordenação procura
evitar isso?

## 8. Turmas paralelas no mesmo período

A planilha coloca na mesma aba turmas paralelas da mesma disciplina:

- 4º período: POO turmas 01 e 04; TBO turmas 01 e 03
- 6º período: Computação e Sociedade turmas 01 e 03

Como nenhum aluno cursa duas turmas da mesma disciplina, cada período foi
expandido em um currículo por combinação de turmas (`CC_4A`..`CC_4D`,
`CC_6A`/`CC_6B`) — cada um representando um perfil de aluno.

**Perguntar:** confirmar essa leitura, e se as turmas paralelas de fato precisam
ficar em horários distintos (para permitir troca de turma).

## 9. Indisponibilidades de professores

Nenhuma declarada. **Perguntar:** há dias/horários em que professores não podem
ministrar aula (outro vínculo, atividade administrativa, deslocamento entre
campi)?

---

## Regenerar a instância

```bash
python scripts/gerar_instancia_cc_20262.py   # gera a instância e a grade real
python scripts/validar_instancia_cc_20262.py # confere se a grade real segue viável
```

Saídas: a instância em `data/instances/CC_20262.txt` e a grade real da UFES em
`outputs/solucoes/CC_20262/referencia_ufes.csv`. O gerador imprime no terminal
todos os avisos de modelagem — os mesmos registrados neste documento.
