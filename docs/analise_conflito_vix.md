# Análise do conflito — instâncias VIX (aulas não-alocadas)

> Resumo do diagnóstico da inviabilidade estrutural de `VIX_20232` (4 aulas
> não-alocadas) e `VIX_20241` (6 não-alocadas). Complementa a nota do
> `CHANGELOG` ("Instâncias VIX — falhas estruturais de alocação").

## Método do diagnóstico

Para cada instância: parsing (`load_ctt`), expansão das aulas (`expandir_aulas`)
e construção dos domínios sob restrições fortes (`domain.dominios`); em seguida,
verificação de **conflitos entre as aulas-fixas** (RFt5) — pares de aulas fixadas
no mesmo horário que compartilham professor (choque de RFt2) ou sala (choque de
RFt3). Reproduzível a partir da raiz do projeto com o parser/domínio do próprio
código (nenhuma dependência do solver).

## Resultado: a inviabilidade está nos DADOS das aulas-fixas

O construtivo aciona a **cadeia de ejeção (explosão)** uma vez por aula que não
cabe, mas obtém **0 sucessos** (profundidade ilimitada). O motivo: as aulas
envolvidas são **fixas** (RFt5) e estão pré-fixadas em **conflito direto** entre
si — não há como movê-las nem abrir espaço. O número de conflitos coincide
exatamente com o número de aulas não-alocadas observado na execução.

### VIX_20232 — 4 não-alocadas (21 aulas fixas)

Quatro conflitos embutidos nas aulas-fixas:

| Tipo | Restrição | Recurso | Horário (dia, período) | Aulas fixadas em choque |
|---|---|---|---|---|
| Professor | RFt2 | DPTELE | (0, 2) | DAC, SEMB1 |
| Professor | RFt2 | DPTELE | (2, 0) | FISEX, AMSD |
| Sala | RFt3 | Sala201 | (1, 0) | ALGLIN, CELE2 |
| Sala | RFt3 | Sala201 | (3, 0) | ALGLIN, CELE2 |

→ 2 (professor) + 2 (sala) = **4 aulas impossíveis de coexistir** = as 4 não-alocadas.

### VIX_20241 — 6 não-alocadas (35 aulas fixas)

Seis conflitos de professor embutidos nas aulas-fixas (as colisões de "sala" ali
são sobre aulas-fixas **sem sala definida** — a sala é atribuída livremente pelo
solver — portanto não são o gargalo; o gargalo binding é o professor):

| Restrição | Professor | Horário (dia, período) | Aulas fixadas em choque | Excesso |
|---|---|---|---|---|
| RFt2 | DPTMAT | (0, 1) | CALC1_EC, CALC4_EC | 1 |
| RFt2 | DPTMAT | (2, 1) | CALC1_EC, CALC4_EC | 1 |
| RFt2 | DPTELE | (3, 0) | PLAB, EB1, SREAL | 2 |
| RFt2 | DPTELE | (4, 0) | CLOG, SS | 1 |
| RFt2 | DPTELE | (1, 0) | EB1, SREAL | 1 |

→ **6 aulas de professor em excesso** = as 6 não-alocadas.

## Causa-raiz e observação de modelagem

Os "professores" em conflito são **placeholders de departamento** (DPTELE =
Elétrica, DPTMAT = Matemática), e não docentes individuais. Como o modelo aplica
RFt2 ("aulas do mesmo professor não podem sobrepor") a esse placeholder, **duas
disciplinas distintas de um mesmo departamento fixadas no mesmo horário** viram
um choque de professor — mesmo que, na realidade, sejam lecionadas por docentes
diferentes. Ou seja, parte da inviabilidade é um **artefato de modelagem**
(departamento tratado como um único professor), não necessariamente um erro de
horário real.

## Verificação: os choques são reais ou artefato de modelagem?

Não há no projeto nenhum arquivo que mapeie as disciplinas de departamento a
docentes individuais (o `data/` contém apenas os `.txt` das instâncias e as
soluções C++). A verificação foi feita sobre a própria instância, e o resultado
**separa os 10 choques em dois grupos**:

**(a) Choques de PROFESSOR = artefato de modelagem (8 dos 10).** Evidências:

- A instância **nomeia docentes individuais** para a maioria das disciplinas
  (ex.: ANDRE, BOERES, GIOVANNI, ROSANE, RODOLFO, ZAMBOM…). Os placeholders
  `DPTELE`/`DPTMAT`/`DPTFIS`/`DPSEST` são usados só para um **subconjunto** — ou
  seja, o departamento é uma abstração deliberada quando o docente não foi
  especificado.
- Cada placeholder "leciona" muitas aulas: **DPTELE = 11** (VIX_20232);
  **DPTMAT = 16** e **DPTELE = 15** (VIX_20241) — impossível para um único
  docente. Isso confirma quantitativamente que são **agregados de departamento**,
  não pessoas.
- As disciplinas em choque são **cursos distintos** sob o mesmo departamento
  (DAC×SEMB1, FISEX×AMSD, CALC1_EC×CALC4_EC…). Aplicar RFt2 (mesmo docente não
  sobrepõe) a elas trata o departamento inteiro como um professor só — o que
  quase certamente **não corresponde a um choque real** (o departamento tem vários
  docentes).

**(b) Choques de SALA = conflito genuíno de dados (2 dos 10, só VIX_20232).**
ALGLIN (DPTMAT) e CELE2 (DPTELE) — cursos de **departamentos diferentes** — estão
fixados na **mesma Sala201, no mesmo horário**, em dois dias. Isso é uma **dupla
reserva de sala real** (RFt3): independe de docente e não é artefato — é um erro
nos dados das aulas-fixas que precisa ser corrigido.

**Conclusão:** dos 10 choques, **8 são artefato de modelagem** (departamento
tratado como docente único) e **2 são erro de dado real** (sala 201 duplicada).
Ambos são corrigíveis; nenhum indica limitação do algoritmo.

## Saídas metodológicas (para a dissertação)

1. **Corrigir os dados das aulas-fixas** de VIX_20232/20241 (remover os choques
   de horário) — se forem erros de digitação/coleta.
2. **Refinar o modelo de professor:** não aplicar RFt2 entre disciplinas distintas
   que compartilham apenas um placeholder de departamento; usar o docente real
   quando houver, ou marcar o placeholder como "não-exclusivo".
3. **Relaxar RFt5 (aulas-fixas)** apenas para as aulas em conflito, permitindo ao
   solver reposicioná-las.
4. **Reportar como inviável** sob a formulação atual, com esta análise como
   justificativa — é um resultado legítimo (a cadeia de ejeção com profundidade
   ilimitada acionou N vezes e obteve 0 sucessos porque o conflito está nos dados).

Recomendação: seguir com (2) e/ou (1); ambas transformam VIX em instâncias
viáveis e removem um artefato que hoje mascara a qualidade do método nessas duas
instâncias.
