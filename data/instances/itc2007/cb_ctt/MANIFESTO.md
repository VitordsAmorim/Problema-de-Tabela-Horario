# Instâncias CB-CTT do ITC-2007 (comp01 a comp21)

Gravado em 2026-09-17 por uma sessão assistida. Este arquivo é registro de proveniência, não fonte científica.

## PROVENIÊNCIA: LEIA ANTES DE USAR

**Estes arquivos NÃO foram baixados do endereço oficial.**

O host oficial

    https://www.eeecs.qub.ac.uk/itc2007/curriculmcourse/initialdatasets/compNN.ctt

respondeu 403 (bloqueio de política de rede) em todas as 21 URLs, a partir do ambiente
de onde o download foi feito. A fonte efetivamente usada foi o espelho:

    https://raw.githubusercontent.com/Docheinstein/itc2007-cct/master/datasets/compNN.ctt

Antes de usar estas instâncias em qualquer experimento que vá para o artigo ou a
dissertação, baixe os 21 arquivos do endereço oficial e confira contra os SHA-256
da tabela abaixo. Enquanto essa conferência não for feita, trate os arquivos como
provisórios.

Conferência no Windows (PowerShell), dentro desta pasta:

```powershell
Get-ChildItem comp*.ctt | Get-FileHash -Algorithm SHA256 |
  Select-Object @{n='Arquivo';e={Split-Path $_.Path -Leaf}}, Hash | Sort-Object Arquivo
```

Conferência no Linux/WSL:

```bash
sha256sum comp*.ctt
```

## Validação já executada

Para os 21 arquivos foi verificado, e todos passaram:

- as seções `COURSES:`, `ROOMS:`, `CURRICULA:` e `UNAVAILABILITY_CONSTRAINTS:` existem;
- o número de linhas de cada seção bate com a contagem declarada no cabeçalho
  (`Courses`, `Rooms`, `Curricula`, `Constraints`);
- o arquivo termina com `END.`;
- nenhum arquivo tem CRLF; todos usam LF.

Isso valida a **forma**. Não valida que o conteúdo seja idêntico ao oficial: só o
SHA-256 conferido contra o download oficial faz isso.

### Divergência observada entre os arquivos

Na seção `ROOMS:`, comp01 a comp14 separam nome e capacidade por TABULAÇÃO, e
comp15 a comp21 separam por ESPAÇO. A contagem por arquivo está na coluna `tabs`
da tabela. Pode ser característica original do conjunto (comp15-comp21 foram
publicadas depois, como instâncias ocultas da competição) ou normalização feita
pelo espelho. **Consequência prática: o parser precisa tratar espaço e tabulação
como separadores equivalentes.** Use `str.split()` sem argumento, nunca `split(' ')`.

## Tabela

| Arquivo | Name | Cursos | Salas | Dias | Per/dia | Currículos | Constraints | Bytes | tabs | SHA-256 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| comp01.ctt | Fis0506-1 | 30 | 6 | 5 | 6 | 14 | 53 | 1629 | 6 | `916ed31b48e8c0b58d923817c5d5ebae52434ee5dfd9fa0f5931cee41dd1939b` |
| comp02.ctt | Ing0203-2 | 82 | 16 | 5 | 5 | 70 | 513 | 9114 | 16 | `fe9c4b257fd4a0bdcaa89f56798c172aadeca122437af91902e3950f677e764f` |
| comp03.ctt | Ing0304-1 | 72 | 16 | 5 | 5 | 68 | 382 | 9635 | 16 | `70941b6dcdab1e7ad06e0dc95b85c1f202ef0af5130a036c9587890fcaa7073e` |
| comp04.ctt | Ing0405-3 | 79 | 18 | 5 | 5 | 57 | 396 | 7206 | 18 | `cd54f1ebf98adac87ef847afef60196cca29ab890df8b23c0999a6d606798b78` |
| comp05.ctt | Let0405-1 | 54 | 9 | 6 | 6 | 139 | 771 | 17897 | 9 | `2c7f1f16c0668345caef6fc9cc9441088a67d4feb3d09a450673a40f42a99ffd` |
| comp06.ctt | Ing0506-1 | 108 | 18 | 5 | 5 | 70 | 632 | 10821 | 18 | `b97ce85ad154b3a4838d3e7a6b42622381751c3eef90b423a38e71ff78935586` |
| comp07.ctt | Ing0607-2 | 131 | 20 | 5 | 5 | 77 | 667 | 11834 | 20 | `547dcd5e439280a2f2d9a6fc48eec38d55689c76d5617286c932ba0509ef3d90` |
| comp08.ctt | Ing0607-3 | 86 | 18 | 5 | 5 | 61 | 478 | 8215 | 18 | `85ad0702b60b29df4a306c62f2e9b330ee48679f45d8212d3bdef14744daa1e5` |
| comp09.ctt | Ing0304-3 | 76 | 18 | 5 | 5 | 75 | 405 | 7683 | 18 | `8cc04847bfbbb3370aaeab806a4e4b87ceeb58dda7007d5aa57e9825389b7ea1` |
| comp10.ctt | Ing0405-2 | 115 | 18 | 5 | 5 | 67 | 694 | 11528 | 18 | `c58f3077654f58c49714cbe6ede5793ddc25c46e0357162e73c26152cefc86f8` |
| comp11.ctt | Fis0506-2 | 30 | 5 | 5 | 9 | 13 | 94 | 2071 | 5 | `ff1f4d56a494f59e6733770558bf0fd2ea4cf4de8df6c780c0a637fa333455d2` |
| comp12.ctt | Let0506-2 | 88 | 11 | 6 | 6 | 150 | 1368 | 29008 | 11 | `051771eb6eb4861553c2b6140013010392d44e409c0695b59271f13900ffb211` |
| comp13.ctt | Ing0506-3 | 82 | 19 | 5 | 5 | 66 | 468 | 8194 | 19 | `a32bfff48fd0deced4aa380baaa855f4974d06630abaed23790597f16e751de3` |
| comp14.ctt | Ing0708-1 | 85 | 17 | 5 | 5 | 60 | 486 | 8556 | 17 | `4a831ed04ae6e84e93eb36719d073063dc70585fc2744e5341f1cad55ea8fbe0` |
| comp15.ctt | Ing0203-1 | 72 | 16 | 5 | 5 | 68 | 382 | 10053 | 0 | `0c6d38c18afb6d8edfb8964f7345e787f17c492bda1d5d995bed436722e21fe9` |
| comp16.ctt | Ing0607-1 | 108 | 20 | 5 | 5 | 71 | 518 | 10251 | 0 | `5e18801fce5c63de1764684f316b28ff9f8f5a1e3d20e81c86e80baa12ea80aa` |
| comp17.ctt | Ing0405-1 | 99 | 17 | 5 | 5 | 70 | 548 | 10312 | 0 | `3501f98bbc7c7e3b4bccfc088feb8d7b117ce186cfb69d223fab18428886bfb6` |
| comp18.ctt | Let0304-1 | 47 | 9 | 6 | 6 | 52 | 594 | 17702 | 0 | `af887ddc88e5a3b7b3e5298617e7e5b7f65cd6b069a0616fbf5723afa79d884d` |
| comp19.ctt | Ing0203-3 | 74 | 16 | 5 | 5 | 66 | 475 | 8644 | 0 | `e09401452e8418b0eeda25d387e824f35c23ab97acc21fb5471e71bb3225266a` |
| comp20.ctt | Ing0506-2 | 121 | 19 | 5 | 5 | 78 | 691 | 12746 | 0 | `401a111aa480b5dab23291ee9c3cde702c6b5b4550d28671f16463c81aa11711` |
| comp21.ctt | Ing0304-2 | 94 | 18 | 5 | 5 | 78 | 463 | 9435 | 0 | `304a88f77d7620d521a123b49ada4459e533cce3a1398be40af47076d250f45a` |

## Formulação

Estes arquivos são o **Track 3 do ITC-2007, Curriculum-Based Course Timetabling**,
instâncias reais da Universidade de Udine. Não confundir com o Track 1
(Examination Timetabling, arquivos `.exam`) nem com o Track 2
(Post Enrolment based Course Timetabling, arquivos `.tim`): são problemas
distintos, com entidades e restrições diferentes, não três conjuntos de dados do
mesmo problema.

O CB-CTT admite variantes de restrições soft catalogadas como UD1 a UD5. A
competição ITC-2007 usou a **UD2**. Qualquer resultado reportado sobre estas
instâncias deve declarar a variante usada, sob pena de não ser comparável com a
literatura. Os pesos da UD2 são:

| Soft (CB-CTT/UD2) | Peso | O que conta |
|---|---:|---|
| RoomCapacity | 1 | por aluno acima da capacidade da sala, por aula |
| MinimumWorkingDays | 5 | por dia abaixo do mínimo exigido para a disciplina |
| CurriculumCompactness | 2 | por aula isolada no currículo, em um dia |
| RoomStability | 1 | por sala extra além da primeira, por disciplina |

### Aviso sobre reuso de nomes

Os componentes soft do CB-CTT **não** são os mesmos do modelo UFES, mesmo quando o
nome se parece. `CurriculumCompactness` (peso 2) e `compactacao_curriculo` (peso
100) contam coisas diferentes, assim como `RoomStability` (peso 1) e
`estabilidade_sala` (peso 5). O CB-CTT também não tem laboratório, turno, aula
fixa, janelas de professor, sobrecarga docente nem optativas fora do turno.
Prefixe os identificadores (`itc.` e `ufes.`) para que um somatório não misture as
duas escalas.

## Pendente

- [ ] Conferir os 21 SHA-256 contra o download oficial do QUB.
- [ ] Implementar parser `.ctt` (CB-CTT) tratando espaço e tab como separadores.
- [ ] Implementar avaliador UD2 e validar contra solução publicada de custo conhecido.
- [ ] Registrar limitantes inferiores e melhores valores conhecidos por instância,
      com fonte, para poder reportar gap em vez de custo absoluto.
