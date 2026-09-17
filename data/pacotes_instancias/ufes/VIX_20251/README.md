# VIX_20251

Pacote de procedência da instância conjunta de Ciência da Computação e
Engenharia de Computação da UFES para 2025/1.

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
  impede a geração: os dados ausentes serão imputados e explicitamente
  identificados nos artefatos derivados.

## Decisões de modelagem

A planilha de optativas será usada como fonte de 2025/1, conforme confirmação
do autor, apesar de sua aba conservar o nome histórico
`Todas Optativas 20242`. O nome da aba não será alterado no original.

Quando uma oferta usada pela instância tiver `PROFESSOR NÃO DEFINIDO`, será
atribuído um identificador determinístico por departamento e por oferta. Neste
semestre, `MAT15925`, turma `05Nov`, receberá `PROF_MAT_01`. Uma segunda oferta
distinta sem professor do mesmo departamento receberia `PROF_MAT_02`.

Repetições da mesma disciplina/turma reutilizam o mesmo identificador. Ofertas
distintas não compartilham professor genérico, evitando conflitos docentes
artificiais.

Para as ofertas de HID/DEA e EPR sem relatório, serão preservados código,
turma, horário e vínculo curricular da grade. Cada oferta receberá professor
genérico distinto, será classificada como tipo `S`, terá a sala decidida pelo
solver e terá sua quantidade identificada como `alunos_imputados`. A imputação
usará o maior número de vagas ofertadas observado para a mesma disciplina nos
outros semestres disponíveis. A instância será classificada como contendo dados
imputados.

Para `ELE16011`, será usada a oferta oficial turma `06.1`, com 20 vagas e a
professora Eliete Maria de Oliveira Caldeira, vinculada ao currículo `EC_OPT`.
A turma `05` indicada na grade não será criada artificialmente.

Para Higiene e Segurança do Trabalho, os códigos `HID07777`, `DEA07777`,
`HID15964` e `HID16196` serão tratados como equivalentes. A instância preservará
`HID07777`, que é o código presente na grade de 2025/1; os demais códigos serão
usados somente como evidência equivalente para a imputação. Pela regra do maior
número de vagas ofertadas observado, serão imputados 45 alunos.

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
