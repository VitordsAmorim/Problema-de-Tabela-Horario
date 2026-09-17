# VIX_20251

Pacote de procedência da instância conjunta de Ciência da Computação e
Engenharia de Computação da UFES para 2025/1.

Instância preliminar, fora da campanha vigente. [Índice dos pacotes](../../README.md)
e [premissas institucionais](../../../../docs/DADOS_E_REFERENCIAS.md).

## Estado atual

As fontes originais fornecidas pelo autor foram organizadas e preservadas em
15/09/2026:

- grades de Ciência da Computação e Engenharia de Computação, ambas
  identificadas internamente como 2025/1;
- planilha denominada `Optativas - 2025_1`;
- relatórios de oferta de INF, ELE, STA, FIS e MAT.

Os cinco PDFs identificam o semestre 2025/1 e foram emitidos em 20/04/2025.
Nomes originais, nomes locais, tamanhos e hashes SHA-256 constam em
`manifesto_fontes.json`. Os links de origem ainda não foram registrados e não
devem ser inferidos.

## Ressalvas das fontes

- O lote recebido não contém relatórios de Engenharia Ambiental (HID/DEA) nem
  de Engenharia de Produção (EPR). Por decisão do autor, essa ausência não
  impediu a geração: os dados ausentes foram imputados e explicitamente
  identificados nos artefatos derivados.

## Decisões de modelagem

A planilha de optativas é usada como fonte de 2025/1, conforme confirmação
do autor, apesar de sua aba conservar o nome histórico
`Todas Optativas 20242`. O nome da aba foi preservado no original.

Quando uma oferta usada pela instância tem `PROFESSOR NÃO DEFINIDO`, é
atribuído um identificador determinístico por departamento e por oferta. Neste
semestre, `MAT15925`, turma `05Nov`, recebeu `PROF_MAT_01`. Uma segunda oferta
distinta sem professor do mesmo departamento receberia `PROF_MAT_02`.

Repetições da mesma disciplina/turma reutilizam o mesmo identificador. Ofertas
distintas não compartilham professor genérico, evitando conflitos docentes
artificiais.

Para as ofertas de HID/DEA e EPR sem relatório, foram preservados código,
turma, horário e vínculo curricular da grade. Cada oferta recebeu professor
genérico distinto, foi classificada como tipo `S`, tem a sala decidida pelo
solver e sua quantidade identificada como `alunos_imputados`. A imputação
usou o maior número de vagas ofertadas observado para a mesma disciplina nos
outros semestres disponíveis. A instância é classificada como contendo dados
imputados.

Para `ELE16011`, foi usada a oferta oficial turma `06.1`, com 20 vagas e a
professora Eliete Maria de Oliveira Caldeira, vinculada ao currículo `EC_OPT`.
A turma `05` indicada na grade não foi criada artificialmente.

Para Higiene e Segurança do Trabalho, os códigos `HID07777`, `DEA07777`,
`HID15964` e `HID16196` são tratados como equivalentes. A instância preserva
`HID07777`, que é o código presente na grade de 2025/1; os demais códigos foram
usados somente como evidência equivalente para a imputação. Pela regra do maior
número de vagas ofertadas observado, foram imputados 45 alunos.

## Artefatos gerados

Em 16/09/2026 foram gerados:

- `data/instances/ufes/VIX_20251.txt`, com 79 cursos/componentes, 37
  currículos/perfis e 79 encontros fixos de ofertas externas;
- `referencia_ufes.csv`, que projeta a grade institucional nos blocos do
  solver;
- `dados_derivados/oferta_di_20251.json`;
- `dados_derivados/oferta_externa_20251.json`, incluindo dez ofertas
  explicitamente imputadas;
- `dados_derivados/diagnostico_fontes_20251.json`, com as evidências e valores
  de cada imputação.

O validador aprovou cobertura, quantidade de aulas, conflitos de professor e
currículo, horários fixos, turnos e existência de recurso compatível. A sala
exata não é validada porque a referência não associa os encontros a recursos.

As ofertas imputadas são: `DEA07756` T05, `HID15930` T05, `HID07777` T05,
`EPR07923` T03, `EPR07935` T01/T02, `EPR07961` T01/T08, `EPR12990` T05.1 e
`EPR15969` T05.1.

## Pendência de modelagem

Conflitos internos presentes na própria grade exigiram perfis sintéticos para
`EC_1`, `EC_2`, `EC_4` e `EC_6`. A composição dos respectivos pares A/B ainda
deve ser avaliada antes de congelar a instância para uma campanha experimental.
