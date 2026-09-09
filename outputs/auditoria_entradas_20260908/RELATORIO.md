# Auditoria das entradas — 08/09/2026

## Escopo e evidências

Foram lidos os sete TXT/CTT de `data/instances`, usando `montar_contexto` e as
regras locais canônicas. Nenhum arquivo de instância, configuração ou solver
foi alterado. Não foi executada uma nova busca. Foram criados somente estes
artefatos de auditoria. `resultado.json` registra hashes, contagens, pesos,
diagnósticos e a decomposição da baseline de semente 42.

O script `auditar.py` verifica leitura, referências e contagens via parser,
recursos elegíveis, opções locais por aula, conflitos entre fixações e condições
necessárias de alocação por emparelhamento bipartido: recurso/período global,
períodos por currículo, disciplina e professor com atribuição inequívoca.
Passar nesses testes não prova a existência de uma solução global nem confirma
que a entrada representa a oferta institucional real.

## Pesos: inconsistência confirmada

| Instância | Disciplinas/aulas | Salas/labs | PESOS_SOFT | Situação |
|---|---:|---:|---|---|
| ALG_20232 | 50/94 | 3/5 | seis explícitos | Sem bloqueio estático detectado |
| ALG_20241 | 43/79 | 2/5 | seis explícitos | Sem bloqueio estático detectado |
| ALG_20261 | 50/91 | 2/5 | ausente | Usa padrões; sem bloqueio estático detectado nesta versão |
| CC_20262 | 38/76 | 0/0 | seis explícitos | Inviável com os recursos atuais; dados provisórios |
| VIX_20232 | 33/65 | 8/3 | ausente | Usa padrões; 17 fixações explícitas de sala |
| VIX_20241 | 38/79 | 8/3 | ausente | Usa padrões |
| toy_UFES | 5/16 | 3/1 | seis explícitos | Pesos próprios; dois mínimos de dias inconsistentes |

Todos os sete arquivos têm `PESOS`, vetor posicional de 15 números. Nos seis
arquivos reais, o vetor é igual: nove valores -1, seguidos de
100, 5, 5, 100, 50, 1000. Na Toy, os seis finais são 1, 2, 1, 1, 3, 4.
Esse vetor é lido e armazenado, mas não determina os pesos da FO no pipeline.
Os -1 tampouco implementam a dureza: esta vem dos verificadores hard.

| Componente | ALG_20232, ALG_20241, CC_20262 | Padrão usado em VIX e ALG_20261 | Toy |
|---|---:|---:|---:|
| estabilidade_sala | 5 | 2 | 2 |
| estabilidade_horario | 5 | 3 | 1 |
| janelas_professor | 50 | 1 | 3 |
| compactacao_curriculo | 100 | 1 | 1 |
| optativas_turno | 100 | 1 | 1 |
| sobrecarga_professor | 1000 | 1 | 4 |

Implementação responsável:

- `timetable/parsing/parser_ctt.py::load_ctt`: lê `PESOS` e `PESOS_SOFT`
  separadamente; atribuição ao dicionário permite sobrescrever peso repetido.
- `timetable/parsing/validacao.py::validar_instancia`: valida nomes e valores
  presentes, mas não exige que os seis nomes estejam declarados.
- `timetable/experiments/pipeline.py::montar_contexto`, linha 112: usa padrões
  se não existir dicionário de pesos explícitos.
- `timetable/evaluation/f_objetivo.py::combinar_softs`, linha 36, e
  `timetable/evaluation/incremental.py`: usam peso 1 para chave ausente.

Reproduções isoladas em `ausente.ctt`, `parcial.ctt`, `duplicado.ctt`, geradas
da Toy e nunca usadas nas campanhas: todas foram aceitas. No caso parcial,
até o padrão de estabilidade de horário muda de 3 para 1. No duplicado,
o segundo valor de estabilidade_sala (999) prevalece. Resultado registrado
em `reproducoes_pesos.json`.

## Por que a tabela de FO parecia estranha

A FO é soma de penalidade bruta multiplicada pelo peso. Na inicial ALG_20232:
20 (sala) + 300 (janelas) + 115 (horário) + 200 (compactação) +
0 (optativas) + 1000 (sobrecarga) = 1635.

Na inicial VIX_20232: 0 + 3 + 6 + 9 + 0 + 0 = 18.
São escalas distintas, além de instâncias distintas.

Reponderação aritmética das mesmas grades salvas, semente 42, usando os pesos
ALG somente como ilustração (sem nova otimização e sem substituir resultados):

| Instância | FO original antes/depois | Mesma grade com pesos ALG |
|---|---|---|
| ALG_20232 | 1635 / 1295 | 1635 / 1295 |
| ALG_20241 | 400 / 140 | 400 / 140 |
| VIX_20232 | 18 / 11 | 1060 / 805 |
| VIX_20241 | 22 / 12 | 385 / 20 |

Esses valores são da semente 42, não médias. Uma busca com novos pesos pode
produzir outra grade, outro melhor construtivo e outro portfólio preferível.
Mesmo pesos iguais não tornam a FO entre instâncias uma medida normalizada
de dificuldade ou de qualidade: volumes e possibilidades também diferem.

## Qualidade dos dados e confirmações necessárias

### ALG_20232 e ALG_20241

Pesos completos. Nenhum recurso insuficiente para todas as opções de uma
disciplina, domínio local vazio, conflito obrigatório entre fixas ou gargalo
nos emparelhamentos verificados. Todas as disciplinas têm vínculo curricular.
Há soluções factíveis registradas na baseline; a adequação institucional dos
números de alunos, docentes e vínculos ainda depende da fonte original.

Docentes múltiplos são alternativas, não co-docência: INTROINFO e PROG1SI
em ALG_20232; FPW em ALG_20241. Confirmar essa interpretação com a oferta.

### ALG_20261

Faltam os seis pesos nomeados. Os antigos bloqueios de capacidade/turno/fixas
não foram reproduzidos no arquivo atual; S4 tem capacidade 70. Nenhum teste
necessário usado nesta auditoria falhou, mas não foi construída uma solução
para certificar factibilidade global.

SI_2 demanda dez aulas em dez períodos noturnos disponíveis; não existe folga
de períodos nesse currículo. CALCA, INGINST, MATDIS e TGS têm 70 alunos e só
cabem em S4: oito aulas compartilham esse recurso no turno noturno.
Confirmar capacidade, vagas, turno, disponibilidade efetiva e docentes
alternativos de FPW e ED2. A seção de indisponibilidades está vazia.

### VIX_20232 e VIX_20241

Não têm os pesos nomeados, embora tenham o vetor legado. Não foram detectados
os bloqueios estáticos examinados. As 17 salas explícitas de VIX_20232 são
compatíveis com os dados atuais e continuam obrigatórias.

Ambas têm zero indisponibilidades. O noturno é um único período, índice 6,
enquanto Mat e Vesp têm três períodos cada. Pode ser intencional, mas é preciso
confirmar a tradução dos horários reais para esses índices. VIX_20241 tem
35 aulas fixas, nenhuma com sala explícita; confirmar se a ausência é intencional.

### CC_20262 — bloqueada

Sem salas/laboratórios, as 76 aulas não têm opção de recurso admissível.
Mesmo tendo pesos completos, não pode produzir solução factível no modelo.
Também foram identificados:

- três disciplinas com zero alunos e docentes provisórios: ALGLIN_T05,
  CALC2_T02 e PROB_T11;
- todas as 38 disciplinas marcadas como sala comum, com comentário que deixa
  a classificação S/L pendente;
- AOC_T03 sem currículo: não recebe os conflitos e turnos decorrentes de
  vínculo curricular. Pode ser uma decisão, mas precisa de justificativa.

`docs/CC_20262_pendencias_ufes.md` documenta reposicionamento de encontros
08h–12h para 09h–13h (COMPSOC_T03 e TOPESW_T01). É uma transformação da fonte,
não dado confirmado nesta auditoria. Exige validação institucional. O mesmo
documento chama uma validação sem salas de viabilidade; isso não equivale à
factibilidade completa exigida pelo solver. O script de referência também
checa min_dias, que não é uma restrição ativa da FO atual.

### Toy

Pesos completos e próprios de teste. TecCos e Geotec declaram três aulas e
min_dias=4: impossível cumprir quatro dias com apenas três encontros atômicos.
Hoje min_dias é metadado, não restrição hard nem componente da FO; por isso
a instância continua factível no modelo implementado. Se o campo deve ser
uma exigência real, sua modelagem e esses dois valores precisam ser revistos.
Rosa/Scarlatti em TecCos são alternativas de professor.

### Limites comuns

Uma lista de indisponibilidades vazia é ausência de proibições no modelo, não
prova de disponibilidade real. O formato usa indisponibilidade por disciplina;
não há cadastro separado de calendário de sala/professor.
Todas as instâncias compartilham o catálogo de seis componentes, mas podem
não ativar todos. Vínculos optativos também impõem conflitos curriculares.
Encontros atômicos não garantem automaticamente blocos contíguos da oferta.

## Recomendação: um perfil explícito e obrigatório de pesos

Adotar `config/pesos_soft.toml` como fonte única dos seis pesos das campanhas
reais. Os valores precisam de decisão acadêmica/institucional, não inferência
do código. O vetor real existente sugere 5/5/50/100/100/1000 na ordem da tabela,
mas isto é uma proposta, não uma alteração aplicada.

Requisitos da implementação futura:

1. Exigir os seis nomes exatos; rejeitar ausência, duplicatas, desconhecidos,
   valores negativos ou não finitos. Zero, se permitido, deve ser explícito.
2. Nenhum fallback silencioso no pipeline, avaliador completo ou incremental.
3. Uma fonte efetiva por execução, sem mesclar perfil e pesos da instância.
   Na transição, detectar divergências e exigir modo explícito para reproduzir
   campanhas históricas. Preservar os originais antes de retirar seções legadas.
4. Registrar perfil, conteúdo resolvido e hash em todas as iniciais, resultados,
   campanhas de ablação e irace; congelar o perfil no início de cada campanha.
5. Nova execução usa o perfil atualizado; uma campanha em curso mantém sua
   cópia congelada. Regerar iniciais para comparar construtivos sob a nova FO.
6. Fixtures sintéticas podem declarar pesos próprios explicitamente para testar
   componentes; o perfil de testes não deve virar fallback de experimentos reais.

Se a preferência for manter os pesos por instância, a alternativa igualmente
válida é exigir os seis nomes em todo TXT/CTT e rejeitar a execução sem eles.
O arquivo comum reduz o risco de divergência entre instâncias.

## Consequência para o planejamento experimental

Definir pesos e corrigir os dados antes de promover resultados definitivos.
Baseline e ablação existentes continuam rastreáveis sob a FO que utilizaram;
não devem ser apresentadas como experimentos com uma ponderação comum que
ainda não foi aplicada. Reponderar grades é útil para diagnóstico, mas não
substitui reexecutar a busca com os pesos escolhidos.

O conteúdo exato do checkout do outro computador não foi inspecionado. Conferir
o manifesto, as instâncias e os pesos efetivos da sintonia antes de decidir
se os parâmetros podem ser reutilizados. Não foi interrompido ou modificado
o irace remoto. Se ele usa a mesma combinação de pesos, sua sintonia será
condicionada a ela e exigirá reavaliação depois da uniformização.
