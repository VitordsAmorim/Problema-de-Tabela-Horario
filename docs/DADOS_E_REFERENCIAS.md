# Dados institucionais e referência UFES

Revisado em 17/09/2026. Não inferir alterações em pesos, turnos, capacidade ou vínculos.
As quatro instâncias adotadas para treino/teste são descritas em [experimentos](EXPERIMENTOS.md).
ALG_20261 e os quatro pacotes VIX de 2025/2026 continuam fora da campanha vigente;
as ressalvas e confirmações necessárias estão descritas abaixo.
Uma falha do construtivo não prova inviabilidade matemática.

Para os pacotes de 2025, o autor confirmou que a planilha cuja
aba ainda se chama `Todas Optativas 20242` deve ser usada em `VIX_20251` e que
`ELE16013`, turma 02, na grade de EC de 2025/2 representa `INF16013`, turma 02.

## Entradas que precisam ser preservadas

`data/instances/ufes/`, `config/ufes/pesos_soft.toml` e os pacotes em
`data/pacotes_instancias/ufes/` são entradas do experimento, mesmo quando parte deles
é gerada por scripts.
Não são cache. Em particular, o JSON `oferta_di_20262.json` é a fonte efetiva usada na
instância: ele representa um relatório de 23/07/2026, enquanto o PDF recuperado do mesmo
link em setembro foi emitido em 21/08/2026. Não o apagar nem o substituir presumindo que
toda extração seja reproduzível.
Congelar os bytes e hashes utilizados em cada campanha.

## ALG_20261: confirmações necessárias

- Confirmar se o noturno realmente tem dois horários por dia; três currículos ocupam toda
  essa malha nos dados registrados.
- Confirmar o número de alunos de `REDESCOMP` e a capacidade disponível: o diagnóstico
  existente aponta 40 alunos frente a 30 lugares no `lab2`.
- Confirmar se as fixações de `PROG1MAT` são imutáveis ou podem ser renegociadas.

As respostas podem exigir nova entrada e nova inicial. Não alterar a versão usada por
campanha anterior. Não há necessidade de incluir esta instância para executar o protocolo
atual de duas instâncias de treino e duas de teste.

## VIX_20251: construção preliminar com imputações

A instância contém 79 cursos/componentes, 37 currículos/perfis e 79 encontros
fixos de ofertas externas. Como o lote de 2025/1 não contém os relatórios HID/DEA
e EPR, dez ofertas foram reconstruídas com código, turma, horário e currículo da
grade. Cada uma usa professor genérico distinto, tipo `S`, sala decidida pelo
solver e o maior número de vagas observado para a disciplina nos relatórios de
2025/2, 2026/1 e 2026/2. Para HST, a busca considera os quatro códigos
equivalentes aprovados pelo autor.

O arquivo `dados_derivados/diagnostico_fontes_20251.json` registra cada valor e
todas as evidências consultadas. A validação estrutural foi aprovada. Permanecem
para avaliação os perfis sintéticos de `EC_1`, `EC_2`, `EC_4` e `EC_6`.

## VIX_20252: construção preliminar

A instância contém 73 cursos/componentes, 33 currículos/perfis e 65 encontros
fixos de ofertas externas. Não houve imputação de quantidade. A ocorrência
`ELE16013` T02 da grade foi conciliada como `INF16013` T02, conforme decisão do
autor, e `MAT15925` T11 usa `PROF_MAT_01`.

A validação estrutural foi aprovada. Permanecem para avaliação os perfis
sintéticos de `CC_3`, `EC_3`, `EC_5` e `EC_7`.

## VIX_20261: construção preliminar

As fontes de 2026/1 foram preservadas em `data/pacotes_instancias/ufes/VIX_20261/` e deram
origem à instância, à referência projetada e às extrações auditáveis. O arquivo
`dados_derivados/diagnostico_fontes_20261.json` registra as divergências de
código ou turma reconciliadas entre matrizes, planilha de optativas e relatórios.

`AOC_T01_02` (`INF16154`) soma 55 vagas das quotas de CC e EC. Por orientação
de professores da UFES recebida pelo autor, as seis salas das instâncias VIX
novas que estavam cadastradas com capacidade 50 foram corrigidas para 55. A
referência projetada de `VIX_20261` passou na validação estrutural após essa
correção. Permanece pendente apenas a confirmação institucional da composição
dos perfis sintéticos `EC_4A`, `EC_4B`, `EC_6A` e `EC_6B`.

A correção de capacidade vale para `VIX_20251`, `VIX_20252`, `VIX_20261` e
`VIX_20262`. `VIX_20232` e `VIX_20241` permanecem congeladas nos
bytes usados pelas campanhas anteriores; qualquer atualização delas deve gerar
novas versões, sem substituir as entradas experimentais históricas.

## VIX_20262: oferta conjunta CC/EC

A instância `data/instances/ufes/VIX_20262.txt` passou a representar conjuntamente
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
com tipo e capacidade. Por decisão do autor, as 10 salas e os 4 laboratórios
são considerados disponíveis em todos os períodos; a alocação do recurso é
decisão do solver, inclusive para as disciplinas externas.

## Fontes

| Arquivo | Uso |
|---|---|
| `data/pacotes_instancias/ufes/VIX_20262/fontes_originais/grades/CC_Alocacao_Oferta_2026_2.xlsx` | períodos, turmas e indicações Sala/Lab de CC |
| `data/pacotes_instancias/ufes/VIX_20262/fontes_originais/grades/EC_Alocacao_Oferta_2026_2.xlsx` | períodos, turmas e indicações Sala/Lab de EC |
| `data/pacotes_instancias/ufes/VIX_20262/fontes_originais/grades/Optativas_2026_2.xlsx` | arquivo do link de optativas; a aba interna ainda se chama `Todas Optativas 20242` e requer conferência antes de uso específico para 2026/2 |
| `data/pacotes_instancias/ufes/VIX_20262/fontes_originais/ofertas_departamentos/INF_Oferta_2026_2.pdf` | relatório de Informática recuperado, emitido em 21/08/2026; não substitui o derivado congelado de 23/07/2026 |
| `data/pacotes_instancias/ufes/VIX_20262/fontes_originais/ofertas_departamentos/{HID,ELE,EPR,STA,FIS,MAT}_Oferta_2026_2.pdf` | relatórios departamentais originais recuperados dos links registrados |
| `data/pacotes_instancias/ufes/VIX_20262/dados_derivados/oferta_di_20262.json` | professor, oferta e horário das disciplinas do Departamento de Informática |
| `data/pacotes_instancias/ufes/VIX_20262/dados_derivados/oferta_externa_20262.json` | extração auditável dos relatórios de ELE, EPR, FIS, HID, MAT e STA |
| `config/ufes/pesos_soft.toml` | fonte operacional dos pesos suaves |

Em todos os registros, `alunos` corresponde à coluna **Ofertadas**. As colunas
Aumentadas, Ocupadas e Disponíveis não são usadas.

### Professores não definidos

Quando um relatório registra `PROFESSOR NÃO DEFINIDO`, cada oferta distinta
recebe um identificador determinístico e sequencial dentro do departamento,
como `PROF_MAT_01` e `PROF_MAT_02`. Repetições da mesma disciplina, turma e
horário reutilizam o identificador; ofertas distintas não compartilham o mesmo
professor genérico. Essa regra evita criar conflitos falsos entre docentes cuja
identidade institucional ainda não foi publicada.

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
períodos foram particionados em dois grupos livres de conflito. Os componentes comuns e os grupos da mesma oferta são mantidos coerentes.

## Confirmações institucionais necessárias

1. Confirmar os perfis reais de alunos nos períodos que contêm componentes
   distintos simultâneos (`CC_3`, `EC_3`, `EC_4` e `EC_7`).
2. Confirmar tipos S/L das disciplinas que não possuem indicação inequívoca na
   matriz. Nenhuma inferência geral foi feita.

Não são pendências desta instância: indisponibilidades docentes não serão
modeladas; todas as salas e laboratórios ficam disponíveis durante o horizonte;
e salas citadas nas ofertas externas não são fixas. Apenas horário e professor
das ofertas externas permanecem fixados.

## Regeneração e validação

Regenerar somente depois de validar as decisões e preservar as entradas utilizadas por
experimentos anteriores. O gerador dá precedência ao derivado congelado de Informática e
reescreve a instância e a referência; não é uma verificação somente de leitura. Não executá-lo
durante uma campanha que dependa desses dados. O validador pode ser usado separadamente para
conferir os arquivos existentes.

```powershell
.\.venv\Scripts\python.exe scripts/dados/gerar_instancia_cc_20262.py
.\.venv\Scripts\python.exe scripts/dados/validar_instancia_cc_20262.py
```

Saídas:

- `data/instances/ufes/VIX_20262.txt`;
- `data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv`.


## Comparação com a grade oficial

O comando usa o avaliador canônico para comparar a referência projetada com uma execução
ALNS compatível. Exige soluções completas e factíveis sob as mesmas regras e pesos.
Se não houver registro ALNS compatível, falha; não executa uma busca automaticamente.

```powershell
.\.venv\Scripts\python.exe scripts/analises/avaliar_referencia_ufes.py `
    data/instances/ufes/VIX_20262.txt `
    data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv `
    --resultado-alns outputs/testes/alns/atual/resultados/VIX_20262/ultimo.json
```

O exemplo exige uma execução ALNS de VIX_20262 salva nesse caminho; ajustar a origem
ao registro que se pretende comparar. O resultado Toy não serve para essa comparação.
Omitir `--resultado-alns` permite a procura automática de um registro compatível;
informá-lo explicitamente torna a origem da tabela inequívoca.
Sem `--saida`, o destino é descartável em
`outputs/testes/comparacao_ufes/atual`; `--saida arquivo.xlsx` preserva explicitamente e recusa
sobrescrita. Por padrão gera JSON e Excel. `--diagnosticos` habilita nove prévias
tabulares PNG (até 35 linhas por aba) e `inspecao.json`. São recortes dos valores
salvos; gráficos e formatação condicional devem ser consultados no XLSX.
O relatório detalha componente, entidade, período, peso e motivo; as ocorrências devem somar
o valor da avaliação. Não se precisa gerar prévias para cada execução.

Desde 16/09/2026, a exportação roda inteiramente em Python, com XlsxWriter fixado
no `requirements-lock.txt`. As nove abas, o gráfico de componentes e as fórmulas
incluem os valores calculados no momento da exportação; leitores sem recálculo
conseguem consultar os resultados. O exportador confere peso × penalidade,
totais e reduções contra o JSON antes de salvar. O relatório detalhado é um
retrato da avaliação: para mudar pesos e manter ocorrências/JSON coerentes,
gerar uma nova comparação pelo avaliador, em vez de editar somente o Excel.
O antigo script JavaScript e a exigência de Node/runtime do Codex foram removidos.

O CSV institucional não contém as salas reais. A atribuição de recursos admissível criada
para a referência favorece sua estabilidade de sala e não mede exatamente esse componente
institucional. Usar a expressão **referência projetada**. Confirmar salas e disponibilidade,
efeito da malha de duas horas, perfis de alunos, vínculos e ocorrências antes de conclusões.

A antiga comparação 19.615 versus 1.725 precede a correção de sobrecarga e não sustenta uma
conclusão sobre a formulação atual. Nem esse valor nem uma reavaliação intermediária isolada
substituem nova comparação com modelo, dados e pesos congelados e múltiplas sementes.
As fontes oficiais também devem acompanhar o pacote científico.

Na migração, a exportação foi validada com autocomparação da referência VIX_20262:
135 aulas factíveis, FO 6615 em ambos os lados. Esse controle não mede melhoria do
ALNS. Para uma tabela científica, usar uma busca real e conservar seus parâmetros,
semente e orçamento junto da referência projetada.

## Bibliografia

O [índice de PDFs locais](referencias/README.md) identifica os trabalhos de base.
A [fundamentação dos parâmetros](espaco_de_busca.md) distingue valores publicados de
intervalos escolhidos para este projeto. Não apresentar heurística inspirada em outro
trabalho como reprodução integral sem comprovação de equivalência.
