# Instâncias CB-CTT do ITC-2007 (comp01 a comp21 e Toy didática)

## Toy didática

`toy.ctt` é o exemplo `ToyExample` apresentado na
[documentação oficial do formato de entrada](https://www.eeecs.qub.ac.uk/itc2007/curriculmcourse/course_curriculm_index_files/Inputformat.htm).
Foi baixado em 06/10/2026 do
[espelho com revisão fixa](https://raw.githubusercontent.com/Docheinstein/itc2007-cct/2b95572a3790154a43f50d1c057d853dc11203f8/datasets/toy.ctt),
preservando seus 401 bytes, finais LF e quebra final. Os 76 tokens são idênticos aos
do exemplo da página oficial; somente espaços e quebras de linha diferem.

- SHA-256: `a3591aff236ad33b38bea48a747e36806c1d84c43d86fd9a4b880552c50ca89e`.
- 4 disciplinas, 16 aulas, 4 professores, 2 salas (32 e 50 lugares), 5 dias,
  4 períodos por dia, 2 currículos e 8 indisponibilidades.
- Uso didático e testes de integração. Não integra treino, validação ou avaliação
  das 21 instâncias de competição; o protocolo permanece inalterado.
- A grade demonstrativa da página oficial é propositalmente inviável e não foi
  adotada como inicial. A inicial é produzida e validada pelo construtivo do projeto.

## Proveniência: verificada

Os 21 arquivos desta pasta foram **baixados do endereço oficial da competição**:

    https://www.eeecs.qub.ac.uk/itc2007/curriculmcourse/initialdatasets/compNN.ctt

Download manual feito por Vitor Amorim em 2026-09-17, arquivo por arquivo, pelo navegador.
Os bytes desta pasta são exatamente os bytes servidos por aquele endereço: nenhuma
conversão de fim de linha, nenhuma renormalização, nenhuma reescrita.

Uma cópia anterior, de um espelho no GitHub (`Docheinstein/itc2007-cct`), foi comparada
arquivo a arquivo com o download oficial: nenhuma linha de conteúdo divergiu nas 21; o
espelho só havia convertido CRLF em LF (e acrescentado uma quebra após `END.`) em comp01 a
comp07. Os arquivos desta pasta e os hashes abaixo são os oficiais.

## Formato: dois detalhes que o parser precisa tratar

Ambos são característica **original** do conjunto oficial, não artefato de cópia.

**1. Fim de linha misto.** comp01 a comp07 usam CRLF; comp08 a comp21 usam LF. Em
Python, `open()` em modo texto normaliza sozinho; em leitura binária, trate os dois.
Atenção também ao parsear o cabeçalho com regex `re.M`: `$` não consome o `\r`, então
normalize antes ou inclua `\r?` no padrão. O `.gitattributes` marca `*.ctt` como binário
para o Git não reescrever os finais de linha e invalidar os hashes.

**2. Separador na seção `ROOMS:` varia.** comp01 a comp14 separam nome e capacidade
por TAB; comp15 a comp21 separam por espaço. A coluna `tabs` mostra a contagem por
arquivo. Use `str.split()` sem argumento, **nunca** `split(' ')`.

## Validação estrutural

Verificado nos 21, todos aprovados: as seções `COURSES:`, `ROOMS:`, `CURRICULA:` e
`UNAVAILABILITY_CONSTRAINTS:` existem; o número de linhas de cada seção bate com a
contagem declarada no cabeçalho; o arquivo termina com `END.`.

## Tabela

| Arquivo | Name | Cursos | Salas | Dias | Per/dia | Currículos | Constraints | Bytes | CRLF | tabs | SHA-256 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| comp01.ctt | Fis0506-1 | 30 | 6 | 5 | 6 | 14 | 53 | 1748 | 120 | 6 | `4b50e0777c3f09d60e4265d72857ce82cfa2a4de4faff344ebdfe66d783ef0ba` |
| comp02.ctt | Ing0203-2 | 82 | 16 | 5 | 5 | 70 | 513 | 9811 | 698 | 16 | `08030874e0fb191498d7c8dfdce8aeaab9037e40e9b9c8f190cc95d468c3df43` |
| comp03.ctt | Ing0304-1 | 72 | 16 | 5 | 5 | 68 | 382 | 10190 | 555 | 16 | `3b4cb1e7affdb5340be402001821c9fce050ad2b7d90e80e434aa04992dc9559` |
| comp04.ctt | Ing0405-3 | 79 | 18 | 5 | 5 | 57 | 396 | 7773 | 567 | 18 | `15230ad653ad40d4b6afd4869c966308db01ca81436f3de57b69cc1c812b2b78` |
| comp05.ctt | Let0405-1 | 54 | 9 | 6 | 6 | 139 | 771 | 18887 | 990 | 9 | `01aba3044ca55ff049774c57f468e72cacedd2067890ef062f79f408514f7de1` |
| comp06.ctt | Ing0506-1 | 108 | 18 | 5 | 5 | 70 | 632 | 11666 | 845 | 18 | `6cc5a37b72fd24b22bbc62323299b9cf888f1b7472f2e126298b5e997f017727` |
| comp07.ctt | Ing0607-2 | 131 | 20 | 5 | 5 | 77 | 667 | 12746 | 912 | 20 | `f2d6f2e71a64265fb39f3bc6e0cc64824cc3e2c61ca86dd9bd5d372db63d8776` |
| comp08.ctt | Ing0607-3 | 86 | 18 | 5 | 5 | 61 | 478 | 8215 | 0 | 18 | `85ad0702b60b29df4a306c62f2e9b330ee48679f45d8212d3bdef14744daa1e5` |
| comp09.ctt | Ing0304-3 | 76 | 18 | 5 | 5 | 75 | 405 | 7683 | 0 | 18 | `8cc04847bfbbb3370aaeab806a4e4b87ceeb58dda7007d5aa57e9825389b7ea1` |
| comp10.ctt | Ing0405-2 | 115 | 18 | 5 | 5 | 67 | 694 | 11528 | 0 | 18 | `c58f3077654f58c49714cbe6ede5793ddc25c46e0357162e73c26152cefc86f8` |
| comp11.ctt | Fis0506-2 | 30 | 5 | 5 | 9 | 13 | 94 | 2071 | 0 | 5 | `ff1f4d56a494f59e6733770558bf0fd2ea4cf4de8df6c780c0a637fa333455d2` |
| comp12.ctt | Let0506-2 | 88 | 11 | 6 | 6 | 150 | 1368 | 29008 | 0 | 11 | `051771eb6eb4861553c2b6140013010392d44e409c0695b59271f13900ffb211` |
| comp13.ctt | Ing0506-3 | 82 | 19 | 5 | 5 | 66 | 468 | 8194 | 0 | 19 | `a32bfff48fd0deced4aa380baaa855f4974d06630abaed23790597f16e751de3` |
| comp14.ctt | Ing0708-1 | 85 | 17 | 5 | 5 | 60 | 486 | 8556 | 0 | 17 | `4a831ed04ae6e84e93eb36719d073063dc70585fc2744e5341f1cad55ea8fbe0` |
| comp15.ctt | Ing0203-1 | 72 | 16 | 5 | 5 | 68 | 382 | 10053 | 0 | 0 | `0c6d38c18afb6d8edfb8964f7345e787f17c492bda1d5d995bed436722e21fe9` |
| comp16.ctt | Ing0607-1 | 108 | 20 | 5 | 5 | 71 | 518 | 10251 | 0 | 0 | `5e18801fce5c63de1764684f316b28ff9f8f5a1e3d20e81c86e80baa12ea80aa` |
| comp17.ctt | Ing0405-1 | 99 | 17 | 5 | 5 | 70 | 548 | 10312 | 0 | 0 | `3501f98bbc7c7e3b4bccfc088feb8d7b117ce186cfb69d223fab18428886bfb6` |
| comp18.ctt | Let0304-1 | 47 | 9 | 6 | 6 | 52 | 594 | 17702 | 0 | 0 | `af887ddc88e5a3b7b3e5298617e7e5b7f65cd6b069a0616fbf5723afa79d884d` |
| comp19.ctt | Ing0203-3 | 74 | 16 | 5 | 5 | 66 | 475 | 8644 | 0 | 0 | `e09401452e8418b0eeda25d387e824f35c23ab97acc21fb5471e71bb3225266a` |
| comp20.ctt | Ing0506-2 | 121 | 19 | 5 | 5 | 78 | 691 | 12746 | 0 | 0 | `401a111aa480b5dab23291ee9c3cde702c6b5b4550d28671f16463c81aa11711` |
| comp21.ctt | Ing0304-2 | 94 | 18 | 5 | 5 | 78 | 463 | 9435 | 0 | 0 | `304a88f77d7620d521a123b49ada4459e533cce3a1398be40af47076d250f45a` |

Reconferir a qualquer momento, nesta pasta:

```powershell
Get-ChildItem comp*.ctt | Get-FileHash -Algorithm SHA256 |
  Select-Object @{n='Arquivo';e={Split-Path $_.Path -Leaf}}, Hash | Sort-Object Arquivo
```

## Formulação

Estes arquivos são o **Track 3 do ITC-2007, Curriculum-Based Course Timetabling**,
instâncias reais da Universidade de Udine. Não confundir com o Track 1 (Examination
Timetabling, `.exam`) nem com o Track 2 (Post Enrolment based Course Timetabling,
`.tim`): são problemas distintos, não três conjuntos de dados do mesmo problema.

O CB-CTT admite variantes de softs catalogadas como UD1 a UD5. A competição usou a
**UD2**. Todo resultado reportado sobre estas instâncias deve declarar a variante,
sob pena de não ser comparável com a literatura. Pesos da UD2:

| Soft (CB-CTT/UD2) | Peso | O que conta |
|---|---:|---|
| RoomCapacity | 1 | por aluno acima da capacidade da sala, por aula |
| MinimumWorkingDays | 5 | por dia abaixo do mínimo exigido para a disciplina |
| CurriculumCompactness | 2 | por aula isolada no currículo, em um dia |
| RoomStability | 1 | por sala extra além da primeira, por disciplina |

### Não reutilizar nomes de componentes soft

Os softs do CB-CTT **não** são os do modelo UFES, mesmo quando o nome se parece.
`CurriculumCompactness` (peso 2) e `compactacao_curriculo` (peso 100) contam coisas
diferentes; o mesmo vale para `RoomStability` (1) e `estabilidade_sala` (5). O CB-CTT
também não tem laboratório, turno, aula fixa, janelas de professor, sobrecarga docente
nem optativas fora do turno. Prefixe os identificadores (`itc.` e `ufes.`) para que
nenhum somatório misture as duas escalas.

## Checklist

- [x] Conferir os 21 arquivos contra o download oficial do QUB (conteúdo idêntico nos 21).
- [x] Preservar os bytes oficiais (`*.ctt binary` no `.gitattributes`).
- [x] Parser `.ctt` com espaço e TAB como separadores equivalentes
      (`timetable/problems/itc2007/cb_ctt/`).
- [x] Avaliador UD2 conferido parcela a parcela contra o validador oficial
      (`tests/itc2007/`, `tests/fixtures/itc2007/validator.cc`).
- [ ] Registrar limitantes inferiores e melhores valores conhecidos por instância, com fonte,
      para reportar gap em vez de custo absoluto. A tese de Edmar Hell Kampke
      (`docs/referencias/`) é ponto de partida.
