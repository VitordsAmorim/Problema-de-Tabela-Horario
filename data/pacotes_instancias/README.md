# Instâncias UFES e pacotes institucionais

Entradas do experimento UFES: `data/instances/ufes/`, `config/ufes/pesos_soft.toml` e os
pacotes desta pasta. Não inferir alterações em pesos, turnos, capacidade ou vínculos.
Uma falha do construtivo não prova inviabilidade da instância.

## Estado das instâncias

| Instância | Papel no protocolo | Estado |
|---|---|---|
| ALG_20232, ALG_20241, VIX_20232, VIX_20241 | Treino do cenário vigente | Congeladas nos bytes usados pelas campanhas; não sobrescrever |
| toy_UFES | Controle funcional e regressão | Congelada |
| ALG_20261 | Fora da campanha | Aguarda as confirmações abaixo |
| ALG_20262 | Fora da campanha | Procedência não documentada aqui; mudou em 18/09 durante a preparação de um piloto (motivo em `outputs/ufes/alns/parciais/sintonia/piloto_irace_1480_4inst_20260918*/estado.json`) |
| VIX_20251 | Fora da campanha | Preliminar: dez ofertas HID/DEA e EPR imputadas (`dados_derivados/diagnostico_fontes_20251.json`); perfis sintéticos `EC_1A/B`, `EC_2A/B`, `EC_4A/B`, `EC_6A/B` |
| VIX_20252 | Fora da campanha | Preliminar, sem imputação; `ELE16013` T02 conciliada como `INF16013` T02; perfis `CC_3A/B`, `EC_3A/B`, `EC_5A/B`, `EC_7A/B` |
| VIX_20261 | Fora da campanha | Preliminar; divergências conciliadas em `dados_derivados/diagnostico_fontes_20261.json`; perfis `EC_4A/B`, `EC_6A/B` |
| VIX_20262 | Fora da campanha | Oferta conjunta CC/EC (69 disciplinas, 31 currículos, 10 salas e 4 laboratórios, 53 encontros fixos externos, 5 dias × 6 blocos de 2 h); perfis `CC_3`, `EC_3`, `EC_4`, `EC_7` e tipos S/L sem indicação inequívoca |

As VIX novas têm validação estrutural aprovada, mas são preliminares até as confirmações
institucionais e não devem ser congeladas para campanha antes disso. Para `VIX_20251`, o autor
confirmou o uso da planilha cuja aba ainda se chama `Todas Optativas 20242`. As salas `Sala104`,
`Sala108`, `Sala201`, `Sala204`, `Sala207` e `Sala208` têm capacidade 55 nas quatro VIX novas,
por orientação de professores da UFES; `VIX_20232` e `VIX_20241` não foram alteradas.

## Confirmações institucionais pendentes

1. Perfis reais de alunos nos períodos com componentes distintos simultâneos (lista por
   instância na tabela acima). As fontes não dizem quais grupos cursam cada combinação.
2. Tipos S/L das disciplinas sem indicação inequívoca na matriz (VIX_20262).
3. ALG_20261: se o noturno tem mesmo dois horários por dia (três currículos ocupam toda essa
   malha); alunos de `REDESCOMP` frente aos 30 lugares do `lab2` (diagnóstico aponta 40); se
   as fixações de `PROG1MAT` são imutáveis.

As respostas podem exigir nova entrada e nova inicial; nunca alterar a versão usada por uma
campanha anterior.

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
Estrutura esperada:

```text
VIX_AAAAS/
├── README.md
├── manifesto_fontes.json
├── referencia_ufes.csv
├── fontes_originais/
│   ├── grades/
│   └── ofertas_departamentos/
└── dados_derivados/
```

`referencia_ufes.csv` representa a grade institucional projetada em aulas
atômicas do modelo. Ela é usada para validação e comparação com o solver; não é
uma solução produzida pelo ALNS.

`referencia_ufes.csv` é a grade institucional projetada em aulas atômicas do modelo, usada para
validação e comparação; não é solução do ALNS. Os manifestos preservam os caminhos da
preparação original.

SHA-256 da referência operacional existente:

- `ufes/VIX_20251/referencia_ufes.csv`:
  `d5efcdaa531e120421eedb003ffd90fb6434b89cb75d1cb1f2445ff7a6a65366`.
- `ufes/VIX_20252/referencia_ufes.csv`:
  `666994595591545d814b1f4895e7f86bee7d18c0a1b66ee703a740a296c86db5`.
- `ufes/VIX_20261/referencia_ufes.csv`:
  `4c724a99c9d133393bd95d8ee03e9d8d6e21271c7d41ad537c2185b7814845ea`.
- `ufes/VIX_20262/referencia_ufes.csv`:
  `80e5f4c490cb7c476ba66a9713d65f3f69c9faead57eb510e1b2d8f554972ff3`.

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

## Fontes do VIX_20262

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
    --resultado-alns outputs/ufes/alns/testes/sanidade/atual/resultados/VIX_20262/ultimo.json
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
