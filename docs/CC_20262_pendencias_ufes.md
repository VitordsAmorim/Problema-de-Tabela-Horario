# Instância conjunta CC/EC 2026/2: decisões e pendências

Atualização: 09/09/2026.

## Estado atual

A instância `data/instances/VIX_20262.txt` passou a representar conjuntamente
Ciência da Computação (CC) e Engenharia de Computação (EC), mantendo currículos
separados, como ocorre com CC e SI em `ALG_20241.txt`.

- 69 cursos/componentes;
- 31 currículos/perfis de aluno;
- 10 salas e 4 laboratórios;
- 53 encontros fixos de disciplinas externas;
- 5 dias × 6 blocos de duas horas;
- nenhuma indisponibilidade docente nesta versão.

A grade de referência gerada passou na validação estrutural, de conflitos de
professor e currículo, de horários fixos e de existência de recurso compatível
com tipo e capacidade. A disponibilidade temporal dos recursos ainda precisa
ser confirmada antes de uma campanha experimental.

## Fontes

| Arquivo | Uso |
|---|---|
| `data/CC_Alocação_Oferta - 2026_2 - Ciência da Computação.xlsx` | períodos, turmas e indicações Sala/Lab de CC |
| `data/EC_Alocação_Oferta - 2026_2 - Engenharia de Computação.xlsx` | períodos, turmas e indicações Sala/Lab de EC |
| `data/informatica.pdf` e `data/oferta_di_20262.json` | professor, oferta e horário das disciplinas do Departamento de Informática |
| `data/oferta_externa_20262.json` | extração auditável dos relatórios de ELE, EPR, FIS, HID, MAT e STA |
| `config/pesos_soft.toml` | fonte operacional dos pesos suaves |

Em todos os registros, `alunos` corresponde à coluna **Ofertadas**. As colunas
Aumentadas, Ocupadas e Disponíveis não são usadas.

## Decisões de modelagem já aplicadas

### Instância conjunta e aulas compartilhadas

Uma oferta com mesmo código, professor e horário, mas quotas separadas para CC
e EC, é uma única aula compartilhada. As vagas são somadas e o evento é ligado
aos currículos dos dois cursos. Isso evita criar um conflito falso no qual o
mesmo professor apareceria ministrando duas aulas simultâneas.

Exemplos: `INF15927` turmas 01+02 tem 40 vagas; `STA15932` turmas 05+11 tem
50 vagas. Quando horários ou professores diferem, as turmas continuam sendo
eventos distintos.

### Sala e laboratório

Quando a célula da matriz diz explicitamente `Sala ... / Lab...`, todas as aulas
da turma são do tipo `L`. Não há mais desdobramento em componentes `_S` e `_L`.

Exemplo: `INF16190` produz somente `PIC1_T01`, com dois encontros semanais,
40 alunos, o mesmo professor e tipo `L`. A regra foi aplicada a todas as células
com essa indicação explícita, sem inferir laboratório apenas pela natureza
aparente de outras disciplinas.

`LabGrad1` e `LabGrad4` tiveram a capacidade atualizada de 44 para 45 por
decisão do autor. Com isso, `REDES_T01_02` e `SO_T01_02`, ambos com 45
alunos após a soma das quotas de CC e EC, passaram a possuir recurso admissível.

`FIS13737` foi marcado como laboratório porque a própria oferta é Laboratório
de Física. Para os casos especiais:

- `ELE15940`: as duas quotas possuem o mesmo professor e, após a projeção na
  malha de 2h, o mesmo conjunto de horários. Foram reunidas em uma oferta de
  36 alunos, inteiramente do tipo `L`;
- `ELE15942`: o encontro comum e os dois grupos alternativos foram preservados
  para não criar conflito falso de professor, mas todos são do tipo `L`.

### Intervalos ímpares na malha de 2h

Aulas externas ocupam todos os blocos de 2h que interceptam o intervalo real.
Assim, por exemplo:

- `HID15930`, 14h–17h, ocupa 13h–15h e 15h–17h;
- `HID16196`, 09h–12h, ocupa 09h–11h e 11h–13h.

Isso é conservador: pode bloquear até uma hora adicional, mas evita alterar o
código para uma malha de 1h.

Permanece a decisão anterior para encontros internos de 08h–12h de
`INF16159` turmas 02/03 e `INF17421` turma 01: são deslocados para 09h–13h,
preservando dois blocos, em vez de ocupar três blocos por interseção.

### `EPR07923`

Por decisão do autor, `EPR07923`, turma 06.1, é mantida como optativa oferecida
à Engenharia de Computação no 9º período:

- 40 ofertadas;
- professora Rita de Cassia Feroni;
- Seg/Qua 07h–09h;
- horário e professora fixos por ser oferta externa.

A divergência permanece registrada: o relatório de Produção associa esse
horário a `EPR15969`, não a `EPR07923`. A instância segue deliberadamente o
código informado pelo autor.

### Perfis curriculares

Turmas paralelas são expandidas em perfis de aluno. Em `CC_3`, `EC_3`, `EC_4`
e `EC_7`, as próprias matrizes contêm componentes distintos simultâneos. Como
as fontes não dizem quais grupos de alunos cursam cada combinação, esses
períodos foram particionados em dois grupos livres de conflito. Componentes
os componentes comuns e os grupos da mesma oferta são mantidos coerentes.

## Pendências restantes

1. Confirmar os perfis reais de alunos nos períodos que contêm componentes
   distintos simultâneos (`CC_3`, `EC_3`, `EC_4` e `EC_7`).
2. Confirmar a disponibilidade temporal das 10 salas e 4 laboratórios. As
   capacidades estão cadastradas, mas disponibilidade não foi fornecida.
3. Confirmar tipos S/L das disciplinas que não possuem indicação inequívoca na
   matriz. Nenhuma inferência geral foi feita.
4. Informar indisponibilidades docentes quando essa camada passar a fazer
   parte da instância.
5. Revisar se salas explícitas das ofertas externas devem ser fixadas. Nesta
   versão, apenas horário e professor são fixos; o recurso pode ser escolhido
   entre os admissíveis do tipo e capacidade necessários.

## Regeneração e validação

```powershell
python scripts/gerar_instancia_cc_20262.py
python scripts/validar_instancia_cc_20262.py
```

Saídas:

- `data/instances/VIX_20262.txt`;
- `outputs/solucoes/VIX_20262/referencia_ufes.csv`.
