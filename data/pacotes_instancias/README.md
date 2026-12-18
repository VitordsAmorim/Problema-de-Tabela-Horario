# Instâncias UFES e pacotes institucionais

Entradas do experimento UFES: `data/instances/ufes/`, `config/ufes/pesos_soft.toml` e os
pacotes desta pasta. Não inferir alterações em pesos, turnos, capacidade ou vínculos.
Uma falha do construtivo não prova inviabilidade da instância.

## Estado das instâncias

| Instância | Papel no protocolo | Estado |
|---|---|---|
| ALG_20232, ALG_20241 | Treino | Cadastro atual com laboratórios padronizados; preservar bytes e distinguir das campanhas históricas |
| ALG_20251 | Treino | 50 disciplinas, 91 aulas, 10 currículos, 21 fixações; testemunha completa e factível revalidada |
| ALG_20252 | Teste | 53 disciplinas, 99 aulas, 10 currículos, 27 fixações; testemunha completa e factível revalidada |
| VIX_20232, VIX_20241 | Treino | Cadastro atual de Vitória; fontes institucionais usadas na reconstrução Manual |
| toy_UFES | Controle funcional | Entrada corrente; a Toy da regressão tem fixture congelada própria |
| ALG_20261, ALG_20262 | Teste reservado | Versões aprovadas pelo autor por hash; preservar as premissas das entradas |
| VIX_20251 | Treino | Turma regular, períodos ímpares: 45 componentes, 9 perfis, 43 encontros fixos; três ofertas EPR com alunos imputados |
| VIX_20252 | Teste reservado | Turma regular, períodos pares: 36 componentes, 9 perfis, 30 encontros fixos; sem imputação |
| VIX_20261 | Teste reservado | Turma regular, períodos ímpares: 42 componentes, 9 perfis, 39 encontros fixos; divergências em `dados_derivados/diagnostico_fontes_20261.json` |
| VIX_20262 | Teste reservado | Turma regular, períodos pares: 37 componentes, 9 perfis, 30 encontros fixos; Física Experimental pela grade do DI; tipos S/L assumidos |

Treino e teste têm seis instâncias cada, com três de cada campus em cada grupo.
Os hashes das entradas estão no [protocolo UFES](../../config/ufes/protocolo.toml).
Para interpretar coletas anteriores, consultar os manifestos e os hashes da revisão
de cada campanha. O registro de auditoria está nas [decisões em aberto](../../docs/PENDENCIAS.md#decisões-em-aberto).

### Cadastro vigente

O conjunto [referencias_irace_treino_3x3](ufes/referencias_irace_treino_3x3/manifesto.json)
preserva as seis grades escolhidas por `fo_gulosa_cpp`, usadas na preparação VIX
do BRKGA de uma chave a 600 s. A campanha de 14 dias confere os hashes e a
factibilidade dessas grades e remede sua construção com a mesma semente no computador
da UFES. O ALNS parte da grade e o BRKGA lê suas aulas fixas. As sementes e os hashes
de cada arquivo estão no [perfil do professor](../../config/ufes/irace_professor_14dias.json).

| Recursos | Capacidade e alcance |
|---|---|
| `Sala104`, `Sala108`, `Sala201`, `Sala204`, `Sala207`, `Sala208` | 55, nas seis VIX |
| `Sala202`, `Sala206` | 40, nas seis VIX |
| `LabGrad1`, `LabGrad2`, `LabGrad3` | 44, 30 e 45, respectivamente, nas seis VIX |
| `LabGrad4` | 45, desde VIX_20241; ausente em VIX_20232 |
| `CT13_Sala2`, `CT13_Sala10` | 30 e 40, nas quatro VIX de 2025/2026 |
| `S9`, Alegre | 35 em 2023/2, 2024/1 e 2025/2; 40 em 2025/1, 2026/1 e 2026/2 |
| `lab2`, Alegre | 35 nas ALG, exceto ALG_20252, que conserva os 30 lugares recebidos |
| `lab3`, Alegre | 40 nas seis ALG; nomes `lab<n>` em minúsculas |

Os pacotes de VIX_20232 e VIX_20241 contêm as grades publicadas do DI, a referência
derivada e o manifesto para o cálculo [Manual](../../outputs/ufes/referencia_ufes/README.md);
não são geradores das instâncias. Valores de capacidade de versões anteriores não
substituem este cadastro. O histórico de decisões está no [CHANGELOG](../../CHANGELOG.md),
e os bytes anteriores em `data/instances_historicas/ufes/`, por versão. Não regenerar
essas entradas nem alterar iniciais históricas para fazer uma campanha antiga carregar.

Identificador de docente: `PRIMEIRO_ÚLTIMO` nome em maiúsculas, sem acento, igual em todos
os semestres (função `professor_token` do gerador comum). Homônimos nesse formato usam
`PRIMEIRO_PENÚLTIMO_ÚLTIMO` em todos os semestres (constante `HOMONIMOS`; hoje só `VINICIUS_MOTA`).
Docente não definido na fonte: `PROF_<DEP>_<NN>`, por oferta e por instância (não identifica a mesma
pessoa entre semestres). Nas VIX do ERI-ES, que só têm o primeiro nome, cada docente recebeu o
identificador das VIX novas quando o nome e a disciplina apontam um único docente do DI;
`JOAOPAULO`, `JOSE` e `VERUSKA` ficaram como estão por falta de evidência. Alegre usa o
primeiro nome, já igual entre semestres.

As quatro VIX novas representam só a turma regular do semestre: períodos da paridade
do semestre (ímpares no 1º, pares no 2º), a primeira
turma de cada curso CC/EC, com o subgrupo 1 nos laboratórios, sem optativas e com um perfil por
período (sem perfis A/B). Turmas conjuntas mantêm o total de alunos da sala física. Na VIX_20262,
`FIS13737` T05.1 segue o horário da grade do DI (sexta, 07h às 09h), não o do relatório, que
chocava com AOC em EC_4. O seletor é `selecionar_turma_regular` no gerador comum
(`VERSAO_TURMA_REGULAR = False` reproduz o recorte anterior). Para `VIX_20251`, o autor
confirmou o uso da planilha cuja aba ainda se chama `Todas Optativas 20242`.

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

### Verificação de Alegre em 2025

ALG_20251 pertence ao **treino** e ALG_20252 ao **teste** das próximas campanhas.
O conjunto UFES tem seis instâncias em cada grupo; a Toy permanece controle funcional.
As evidências de factibilidade das duas entradas permanecem válidas para seus hashes.
O nome de ALG_20251 é `ALG-2025-1` e seu `lab2` tem 35 lugares. Em ALG_20252,
o vínculo optativo com `TOPOC2`, ausente em CURSOS, foi removido por autorização do autor.
As entradas registram os seis pesos de `config/ufes/pesos_soft.toml`; o perfil externo
continua sendo a fonte obrigatória da ponderação efetiva.

A factibilidade das duas entradas foi comprovada com `fo_gulosa_cpp`, Python 3.11.9,
`PYTHONHASHSEED=0` e revalidação completa após reconstruir a grade e os índices.
As testemunhas e as tentativas anteriores estão em
`ufes/ALG_20251/dados_derivados/factibilidade.json` e
`ufes/ALG_20252/dados_derivados/factibilidade.json`, com hashes de entrada, modelo e pesos.
Essas testemunhas documentam a existência de grades factíveis. A preparação das iniciais
da sintonia ALNS no seu conjunto original de seis instâncias está documentada na
[sequência VIX](../../docs/EXPERIMENTOS.md#sequência-de-cinco-dias-por-método-na-vix).

```powershell
$env:PYTHONHASHSEED = "0"; $env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe scripts/manutencao/teste_rapido.py `
    --categoria factibilidade --algoritmo construtivo --finalidade diagnostico -- `
    python scripts/dados/verificar_factibilidade_ufes.py `
    data/instances/ufes/ALG_20251.txt data/instances/ufes/ALG_20252.txt `
    --sementes 42 43 44 45 46 --saida '{saida}/factibilidade.json'
```

As versões recebidas, antes das correções autorizadas, estão preservadas byte a byte em
`data/instances_historicas/ufes/v20261117_recebidas/`. Decisões e hashes originais constam
do [CHANGELOG](../../CHANGELOG.md). O gerador
`scripts/analises/gerar_tabela_instancias_ufes.py` mantém a caracterização compartilhada
pelo artigo e pela dissertação; `--conferir` detecta divergências sem escrever arquivos.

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

Pelo cadastro vigente, as turmas tipo L de 45 alunos (por exemplo `REDES_T01_02`,
`SO_T01_02` e `PAP_T01_02`, com quotas de CC e EC somadas) cabem em `LabGrad3` e
`LabGrad4`, mas não em `LabGrad1`.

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

`EPR07923 T06.1` da VIX_20262 e expansões curriculares A/B pertencem ao recorte histórico
de `v20261109`, fora da turma regular atual. Suas premissas e divergências permanecem
nos pacotes/fontes preservados e no CHANGELOG; não reaplicá-las ao cadastro atual.

## Fontes do VIX_20262

Fontes e hashes em `ufes/VIX_20262/manifesto_fontes.json`.
O JSON de Informática representa o relatório de 23/07/2026 e é a fonte efetiva;
o PDF recuperado é de 21/08/2026 e não o substitui. A planilha de optativas conserva a aba
`Todas Optativas 20242`. A turma regular aprovada para 2026/2 exclui as optativas.
Uma eventual ampliação do recorte para incluí-las exige confirmar a vigência da aba para
esse semestre.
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

Este comando avalia a **referência projetada** a partir do CSV e atribui os recursos
favorecendo a estabilidade de sala. A **referência Manual** do artigo e da dissertação
prioriza os locais publicados e já está concluída para os seis semestres de Vitória.
Em VIX_20262, por exemplo, a FO da referência projetada é 1.535 e a do Manual é 1.555.
As comparações com o Manual usam as mesmas entradas e pesos e conservam as premissas de
salas, malha de duas horas, perfis e vínculos. Em Alegre, os TXT recebidos do professor
Edmar estão em `ALG_20232/fontes_originais/` e `ALG_20241/fontes_originais/` sob `ufes/`.
As referências reconstruídas usam um professor por disciplina, pelo primeiro nome da
instância. A FO é 12.835 em 2023/2 e 9.175 em 2024/1. A referência de 2024/1 inclui
os ajustes de sala e de horário que resolvem os conflitos do TXT recebido.
[Resultados e premissas do Manual](../../outputs/ufes/referencia_ufes/README.md#grades-recebidas-de-alegre).
