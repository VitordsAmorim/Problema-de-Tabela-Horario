# Instâncias UFES e pacotes institucionais

Entradas do experimento UFES: `data/instances/ufes/`, `config/ufes/pesos_soft.toml` e os
pacotes desta pasta. Não inferir alterações em pesos, turnos, capacidade ou vínculos.
Uma falha do construtivo não prova inviabilidade da instância.

## Estado das instâncias

| Instância | Papel no protocolo | Estado |
|---|---|---|
| ALG_20232, ALG_20241 | Treino do cenário vigente | Congeladas nos bytes usados pelas campanhas; não sobrescrever |
| VIX_20232, VIX_20241 | Treino do cenário vigente | Cadastro de Vitória padronizado em 11/11/2026 e laboratórios renomeados para `LabGrad1..3` (versões anteriores em `data/instances_historicas/ufes/v20261111_lab2_20` e `v20261111_pre_padronizacao`) |
| toy_UFES | Controle funcional e regressão | Congelada |
| ALG_20261, ALG_20262 | Teste reservado | Versões aprovadas pelo autor por hash; preservar as premissas das entradas |
| VIX_20251 | Teste reservado | Turma regular, períodos ímpares: 45 componentes, 9 perfis, 43 encontros fixos; três ofertas EPR com alunos imputados |
| VIX_20252 | Teste reservado | Turma regular, períodos pares: 36 componentes, 9 perfis, 30 encontros fixos; sem imputação |
| VIX_20261 | Teste reservado | Turma regular, períodos ímpares: 42 componentes, 9 perfis, 39 encontros fixos; divergências em `dados_derivados/diagnostico_fontes_20261.json` |
| VIX_20262 | Teste reservado | Turma regular, períodos pares: 37 componentes, 9 perfis, 30 encontros fixos; Física Experimental pela grade do DI; tipos S/L assumidos |

`VIX_20232` e `VIX_20241` têm, desde 10/11/2026, pacote só com a grade UFES publicada (planilhas
do DI), a referência derivada e o manifesto; o pacote não gera nem altera a instância e serve para
calcular a FO da oferta institucional em `outputs/ufes/referencia_ufes/`. Em 11/11/2026 o `Lab2`
(LabGrad2 do CT9) dessas duas instâncias passou de 20 para 40 lugares, pela confirmação de
professores de 09/11/2026; com 20 lugares a grade de 2024/1 tinha uma violação RFt6 inevitável.
Sintonia e campanhas anteriores usaram a versão com 20 lugares. No mesmo dia essa correção foi
substituída pela padronização do cadastro descrita abaixo.

As seis entradas de teste têm aprovação do autor por hash em
[protocolo UFES](../../config/ufes/protocolo.toml). O autor declarou que verificações
anteriores nas duas máquinas não influenciaram parâmetros, operadores, métodos ou orçamento.
Essa aprovação não transforma perfis sintéticos ou imputações em dados observados.
Para `VIX_20251`, o autor
confirmou o uso da planilha cuja aba ainda se chama `Todas Optativas 20242`. As salas `Sala104`,
`Sala108`, `Sala201`, `Sala204`, `Sala207` e `Sala208` têm capacidade 55 nas quatro VIX novas,
por orientação de professores da UFES.
Em 11/11/2026, com o cadastro de Vitória informado pela professora, todas as VIX (treino e teste)
passaram a usar as mesmas capacidades: `Sala104`, `Sala108`, `Sala201`, `Sala204`, `Sala207` e `Sala208` com 55 lugares; `Sala202` e `Sala206` com 40; `LabGrad1` 44, `LabGrad2` 30, `LabGrad3` 40; só de 2025/1 a 2026/2, `LabGrad4` 45, `CT13_Sala2` 30 e `CT13_Sala10` 40. Nas VIX de treino, `Lab1`, `Lab2` e `Lab3`
foram renomeados para `LabGrad1`, `LabGrad2` e `LabGrad3` (inclusive a sala fixada de FISEX em
VIX_20232). Isso substitui o valor 40 do `LabGrad2` adotado em 09/11/2026 (ver abaixo) e o 45 do
`LabGrad1`; o autor confirmou `LabGrad2` com 30 lugares como valor final. Em Alegre, `S9` passou
a 40 em ALG_20262, como em ALG_20261; em 2023/2 e 2024/1 a capacidade era menor (35). Também em Alegre,
`lab2` tem 35 lugares e `lab3` 40 em todas as instâncias, e o `Lab7` de ALG_20241 foi renomeado para
`lab7` (padrão `lab<n>` em minúsculas). Depois, no mesmo dia: `LabGrad3` com 45 lugares em todas as
VIX e `LabGrad4` (45) também em VIX_20241 (existe de 2024/1 em diante; VIX_20232 não o tem).
Versões anteriores em `data/instances_historicas/ufes/v20261111_pre_padronizacao`,
`v20261111_alegre_labs` e `v20261111_professores_labs`.

Identificador de docente (11/11/2026): `PRIMEIRO_ÚLTIMO` nome em maiúsculas, sem acento, igual em todos
os semestres (função `professor_token` do gerador comum). Homônimos nesse formato usam
`PRIMEIRO_PENÚLTIMO_ÚLTIMO` em todos os semestres (constante `HOMONIMOS`; hoje só `VINICIUS_MOTA`).
Docente não definido na fonte: `PROF_<DEP>_<NN>`, por oferta e por instância (não identifica a mesma
pessoa entre semestres). Nas VIX do ERI-ES, que só têm o primeiro nome, cada docente recebeu o
identificador das VIX novas quando o nome e a disciplina apontam um único docente do DI (lista no
CHANGELOG); `JOAOPAULO`, `JOSE` e `VERUSKA` ficaram como estão por falta de evidência. Alegre usa o
primeiro nome, já igual entre semestres.
Em 09/11/2026, por confirmação de professores da UFES, `LabGrad2` passou de 30 para 40 lugares
nas quatro VIX novas (constante `LABS` do gerador comum e uma linha em cada TXT), com nova
aprovação por hash no protocolo. Campanhas anteriores a essa data usaram 30 lugares; os hashes
antigos estão no [CHANGELOG](../../CHANGELOG.md).
Em 11/11/2026, por decisão do autor, as quatro VIX novas passaram a representar só a turma
regular do semestre: períodos da paridade do semestre (ímpares no 1º, pares no 2º), a primeira
turma de cada curso CC/EC, com o subgrupo 1 nos laboratórios, sem optativas e com um perfil por
período (sem perfis A/B). Turmas conjuntas mantêm o total de alunos da sala física. Na VIX_20262,
`FIS13737` T05.1 segue o horário da grade do DI (sexta, 07h às 09h), não o do relatório, que
chocava com AOC em EC_4. O seletor é `selecionar_turma_regular` no gerador comum
(`VERSAO_TURMA_REGULAR = False` reproduz a versão anterior). A versão de 09/11/2026 está em
`data/instances_historicas/ufes/v20261109`, com as referências projetadas correspondentes.

## Premissas a revisar se houver alteração das entradas

1. Recorte da turma regular nas VIX novas: alunos de turmas não regulares, de optativas e dos
   períodos fora da paridade do semestre não estão representados, mas ocupam salas e docentes
   na oferta real. A FO de uma grade dessas instâncias não é a FO da oferta completa.
2. Tipos S/L das disciplinas sem indicação inequívoca na matriz (VIX_20262).
3. ALG_20261: se o noturno tem mesmo dois horários por dia (três currículos ocupam toda essa
   malha); alunos de `REDESCOMP` frente aos 35 lugares do `lab2` (diagnóstico aponta 40); se
   as fixações de `PROG1MAT` são imutáveis.

Uma revisão dessas premissas exige nova entrada, aprovação por hash e inicial;
nunca alterar a versão usada por uma campanha anterior.

## Entradas que precisam ser preservadas

`data/instances/ufes/`, `config/ufes/pesos_soft.toml` e os pacotes em
`data/pacotes_instancias/ufes/` são entradas do experimento, mesmo quando parte deles
é gerada por scripts.
Não são cache. Em particular, o JSON `oferta_di_20262.json` é a fonte efetiva usada na
instância: ele representa um relatório de 23/07/2026, enquanto o PDF recuperado do mesmo
link em setembro foi emitido em 21/08/2026. Não o apagar nem o substituir presumindo que
toda extração seja reproduzível.
Congelar os bytes e hashes utilizados em cada campanha.

## Estrutura de um pacote

Cada subpasta `ufes/VIX_AAAAS` reúne fontes originais, dados derivados, manifesto de
procedência, decisões de modelagem e a grade UFES projetada na malha do solver.
Conteúdo: `manifesto_fontes.json`, `referencia_ufes.csv`, `fontes_originais/`
e `dados_derivados/`. O CSV é referência institucional projetada, não solução ALNS;
hashes e origens estão nos manifestos. Não duplicar suas listas neste guia.

Procedência de cada semestre: [2025/1](ufes/VIX_20251/README.md),
[2025/2](ufes/VIX_20252/README.md), [2026/1](ufes/VIX_20261/README.md) e
[2026/2](ufes/VIX_20262/README.md).

## Decisões de modelagem aplicadas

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
da turma são do tipo `L`, sem desdobrar componentes `_S` e `_L`.

Exemplo: `INF16190` produz somente `PIC1_T01`, com dois encontros semanais,
40 alunos, o mesmo professor e tipo `L`. A regra foi aplicada a todas as células
com essa indicação explícita, sem inferir laboratório apenas pela natureza
aparente de outras disciplinas.

Desde 11/11/2026, `LabGrad1` tem 44 lugares e `LabGrad3` e `LabGrad4` têm 45 (cadastro informado
pela professora). As turmas tipo L de 45 alunos (por exemplo `REDES_T01_02`, `SO_T01_02` e
`PAP_T01_02`, com as quotas de CC e EC somadas) cabem em `LabGrad3` e `LabGrad4`. Até então,
`LabGrad1` e `LabGrad4` tinham 45 por decisão do autor.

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

- `HID15930`, 14h-17h, ocupa 13h-15h e 15h-17h;
- `HID16196`, 09h-12h, ocupa 09h-11h e 11h-13h.

Isso é conservador: pode bloquear até uma hora adicional, mas evita alterar o
código para uma malha de 1h.

Exceção: encontros internos de 08h-12h de `INF16159` turmas 02/03 e `INF17421`
turma 01 são deslocados para 09h-13h, preservando dois blocos, em vez de ocupar três
blocos por interseção.

### `EPR07923`

Válido para a versão de 09/11/2026 (optativa, fora da versão turma regular). Por decisão do autor, `EPR07923`, turma 06.1, é mantida como optativa oferecida
à Engenharia de Computação no 9º período:

- 40 ofertadas;
- professora Rita de Cassia Feroni;
- Seg/Qua 07h-09h;
- horário e professora fixos por ser oferta externa.

A divergência permanece registrada: o relatório de Produção associa esse
horário a `EPR15969`, não a `EPR07923`. A instância segue deliberadamente o
código informado pelo autor.

### Perfis curriculares

Válido para a versão de 09/11/2026; a versão turma regular tem um perfil por período. Turmas paralelas são expandidas em perfis de aluno. Em `CC_3`, `EC_3`, `EC_4`
e `EC_7`, as próprias matrizes contêm componentes distintos simultâneos. Como
as fontes não dizem quais grupos de alunos cursam cada combinação, esses
períodos foram particionados em dois grupos livres de conflito. Os componentes comuns e os grupos da mesma oferta são mantidos coerentes.

## Fontes do VIX_20262

Fontes e hashes em `ufes/VIX_20262/manifesto_fontes.json`.
O JSON de Informática representa o relatório de 23/07/2026 e é a fonte efetiva;
o PDF recuperado é de 21/08/2026 e não o substitui. A aba de optativas continua
`Todas Optativas 20242`, pendente de confirmação para 2026/2.
`alunos` corresponde a **Ofertadas**, não Aumentadas, Ocupadas ou Disponíveis.

### Professores não definidos

Quando um relatório registra `PROFESSOR NÃO DEFINIDO`, cada oferta distinta
recebe um identificador determinístico e sequencial dentro do departamento,
como `PROF_MAT_01` e `PROF_MAT_02`. Repetições da mesma disciplina, turma e
horário reutilizam o identificador; ofertas distintas não compartilham o mesmo
professor genérico. Essa regra evita criar conflitos falsos entre docentes cuja
identidade institucional ainda não foi publicada.

## Regenerar e validar o VIX_20262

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

Compara a referência projetada com uma execução ALNS compatível pelo avaliador canônico.
Exige soluções completas e factíveis sob as mesmas regras e pesos; sem registro ALNS
compatível, falha e não executa busca.

```powershell
.\.venv\Scripts\python.exe scripts/analises/avaliar_referencia_ufes.py `
    data/instances/ufes/VIX_20262.txt `
    data/pacotes_instancias/ufes/VIX_20262/referencia_ufes.csv `
    --resultado-alns .tmp/testes/ufes/alns/sanidade/atual/resultados/VIX_20262/ultimo.json
```

Ajustar `--resultado-alns` ao registro que se quer comparar; omitido, o script procura um
compatível. Sem `--saida`, grava no slot de teste `comparacao_ufes`; `--saida arquivo.xlsx`
preserva e recusa sobrescrita. Gera JSON e Excel (nove abas, gráfico e fórmulas com valores
calculados, conferidos contra o JSON antes de salvar); `--diagnosticos` acrescenta prévias PNG
tabulares e `inspecao.json`. Para mudar pesos, gerar nova comparação em vez de editar o Excel.

O CSV institucional não contém as salas reais: a atribuição de recursos criada para a
referência favorece sua estabilidade de sala. Usar a expressão **referência projetada** e
confirmar salas, malha de duas horas, perfis e vínculos antes de conclusões. Uma tabela
científica exige busca real com parâmetros, sementes e orçamento conservados junto da referência.
