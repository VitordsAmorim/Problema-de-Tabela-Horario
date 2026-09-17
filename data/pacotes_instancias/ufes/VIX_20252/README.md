# VIX_20252

Pacote de procedência da instância conjunta de Ciência da Computação e
Engenharia de Computação da UFES para 2025/2.

Instância preliminar, fora da campanha vigente. [Índice dos pacotes](../../README.md)
e [premissas institucionais](../../../../docs/DADOS_E_REFERENCIAS.md).

## Estado atual

As fontes originais fornecidas pelo autor foram organizadas e preservadas em
15/09/2026:

- grades de Ciência da Computação e Engenharia de Computação, ambas
  identificadas internamente como 2025/2;
- planilha de optativas, cuja aba interna é `Todas Optativas 20252`;
- relatórios de oferta de INF, HID, ELE, EPR, STA, FIS e MAT.

Os sete PDFs identificam o semestre 2025/2 e foram emitidos em 13/10/2025.
Nomes originais, nomes locais, tamanhos e hashes SHA-256 constam em
`manifesto_fontes.json`. Os links de origem ainda não foram registrados e não
devem ser inferidos.

## Decisões de modelagem

A ocorrência `ELE16013`, turma `02`, na aba `OPT` da grade de Engenharia de
Computação foi interpretada como `INF16013`, turma `02`. A disciplina é de
Informática; o relatório de INF e o conteúdo `Lógica para Computação II`
concordam com esse código.

Quando uma oferta usada pela instância tem `PROFESSOR NÃO DEFINIDO`, é
atribuído um identificador determinístico por departamento e por oferta. Neste
semestre, `MAT15925`, turma `11`, recebeu `PROF_MAT_01`. Uma segunda oferta
distinta sem professor do mesmo departamento receberia `PROF_MAT_02`.

Repetições da mesma disciplina/turma reutilizam o mesmo identificador. Ofertas
distintas não compartilham professor genérico, evitando conflitos docentes
artificiais.

## Artefatos gerados

Em 16/09/2026 foram gerados:

- `data/instances/ufes/VIX_20252.txt`, com 73 cursos/componentes, 33
  currículos/perfis e 65 encontros fixos de ofertas externas;
- `referencia_ufes.csv`;
- `dados_derivados/oferta_di_20252.json`;
- `dados_derivados/oferta_externa_20252.json`;
- `dados_derivados/diagnostico_fontes_20252.json`.

O validador aprovou cobertura, quantidade de aulas, conflitos de professor e
currículo, horários fixos, turnos e existência de recurso compatível. A sala
exata não é validada porque a referência não associa os encontros a recursos.
Não houve imputação de quantidade neste semestre.

## Pendência de modelagem

Conflitos internos presentes na própria grade exigiram perfis sintéticos para
`CC_3`, `EC_3`, `EC_5` e `EC_7`. A composição dos respectivos pares A/B ainda
deve ser avaliada antes de congelar a instância para uma campanha experimental.
