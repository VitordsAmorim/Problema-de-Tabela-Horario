# VIX_20261

Pacote de procedência da instância conjunta de Ciência da Computação e
Engenharia de Computação da UFES para 2026/1.

Instância preliminar, fora da campanha vigente. [Índice dos pacotes](../../README.md)
e [premissas institucionais](../../../../docs/DADOS_E_REFERENCIAS.md).

## Estado atual

As fontes originais foram fornecidas pelo autor e preservadas em 15/09/2026:

- grades de Ciência da Computação e Engenharia de Computação;
- planilha de optativas, cuja aba interna é `Todas Optativas 20261`;
- relatórios de oferta de INF, HID, ELE, EPR, STA, FIS e MAT.

Os sete PDFs identificam o semestre 2026/1 e foram emitidos em 29/03/2026.
Nomes locais, tamanhos e hashes SHA-256 constam em `manifesto_fontes.json`.
Os links de origem ainda não foram registrados e não devem ser inferidos.

## Artefatos gerados

- instância: `data/instances/ufes/VIX_20261.txt`;
- referência projetada: `referencia_ufes.csv`;
- extração de Informática: `dados_derivados/oferta_di_20261.json`;
- extração dos departamentos externos:
  `dados_derivados/oferta_externa_20261.json`;
- divergências e decisões: `dados_derivados/diagnostico_fontes_20261.json`.

A versão atual possui 78 cursos/componentes, 32 perfis curriculares, 10 salas,
4 laboratórios e 74 encontros fixos. Horário e professor das ofertas externas
são fixos; a sala continua sendo decisão do solver. As salas e laboratórios são
considerados disponíveis em todos os períodos, sem indisponibilidades docentes.

Ofertas efetivamente modeladas com `PROFESSOR NÃO DEFINIDO` passariam a usar
identificadores determinísticos por departamento e oferta, como
`PROF_MAT_01`. Nenhuma das 78 ofertas atualmente selecionadas para esta
instância necessita dessa substituição.

Os códigos `HID07777`, `DEA07777`, `HID15964` e `HID16196` são considerados
equivalentes de Higiene e Segurança do Trabalho. Em 2026/1, as ofertas oficiais
`DEA07777` e `HID15964` são modeladas como alternativas do grupo `HST` associado
ao código curricular `HID07777`.

## Estado da validação

`AOC_T01_02` (`INF16154`) reúne duas quotas da mesma aula: 45 vagas da turma 01
de Ciência da Computação e 10 vagas da turma 02 de Engenharia de Computação,
totalizando 55. As duas turmas têm o mesmo professor e os mesmos horários.

Conforme orientação de professores da UFES recebida pelo autor, as salas antes
cadastradas com capacidade 50 foram corrigidas para 55: `Sala104`, `Sala108`,
`Sala201`, `Sala204`, `Sala207` e `Sala208`. Com isso, `AOC_T01_02` cabe
exatamente nessas salas e a pendência de capacidade está encerrada.

Após a correção, o validador aprovou cobertura, capacidade, conflitos de
professor e currículo, horários fixos e turnos. A alocação de sala da referência
não é conferida porque a grade praticada não informa o recurso usado.

A instância permanece preliminar apenas quanto aos perfis sintéticos `EC_4A`,
`EC_4B`, `EC_6A` e `EC_6B`. O autor consultou professores da UFES e aguarda a
confirmação da composição dos grupos de alunos representados por esses perfis.

O gerador é `scripts/dados/gerar_instancia_cc_20261.py` e o validador é
`scripts/dados/validar_instancia_cc_20261.py`.
