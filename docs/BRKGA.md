# BRKGA clássico para UFES e ITC

Implementação de 19/09/2026. A CLI seleciona problema e método independentemente.
O padrão continua UFES + ALNS; `--metodo brkga` ativa o novo método.
Esta é uma referência inicial sem sintonia, busca local, múltiplas populações,
path relinking ou hibridização. Sua implementação correta não implica competitividade.

## Separação e reaproveitamento

| Módulo em `timetable/` | Responsabilidade |
|---|---|
| `solver/brkga/motor.py` | População, classificação, elitismo, cruzamento, mutantes, orçamento |
| `solver/brkga/ufes.py` | Decodificação com domínios e avaliações canônicas UFES |
| `solver/brkga/itc2007.py` | Decodificação com domínio e custos CB-CTT/UD2 |
| `problems/itc2007/cb_ctt/operacoes.py` | Ocupação, domínios e deltas de inserção ITC |
| `experiments/brkga.py`, `brkga_cli.py` | Execução, procedência e seleção explícita |
| `experiments/brkga_registros.py` | Envelope BRKGA na coleção SQLite comum |

As operações ITC foram movidas do construtivo, mantendo seu import anterior compatível.
A assinatura de pedidos novos inclui o hash dessas operações. As iniciais anteriores
continuam sendo carregadas por suas identidades e hashes originais, com avaliação completa.
O modelo e o construtivo UFES não foram alterados, nem o controle congelado do ALNS.
O BRKGA reutiliza o avaliador, domínios, operações de solução e persistência;
não reutiliza seleção reativa, Simulated Annealing, destrutivos ou reparos ALNS.

## Restrições distintas

| Aspecto | UFES | ITC-2007 CB-CTT/UD2 |
|---|---|---|
| Capacidade da sala | Hard; insuficiente não entra no domínio | Soft, peso 1 por aluno excedente/aula |
| Mínimo de dias | Apenas metadado | Soft, peso 5 por dia faltante/disciplina |
| Professor | Elegibilidade e docente da referência para fixas | Professor dado pela disciplina |
| Turnos, tipo de recurso e fixações | Regras hard UFES preservadas | Ausentes |
| Compactação curricular | Componente UFES canônico | Peso 2 por aula isolada/currículo |
| Estabilidade de sala | Peso operacional UFES | Peso 1 por sala adicional/disciplina |
| Outras softs | Estabilidade de horário, janelas do professor, sobrecarga, optativas no turno | Ausentes |

UFES carrega os seis pesos de `config/ufes/pesos_soft.toml`. Não se pode substituir
essas regras por uma FO ITC com componentes desligados. Ambas exigem todas as aulas,
ausência de conflitos e verificação completa da solução final.

## Cromossomo, decodificação e motor

Cada cromossomo possui `2 × número de aulas` chaves reais em `[0,1)`.
As aulas têm ordem estável por identificador. O primeiro bloco atribui prioridades;
o segundo escolhe uma posição na lista restrita de candidatos (RCL) da mesma aula.
O tamanho inicial da RCL é 3. Empates são resolvidos por identificadores/horários,
sem sorteios dentro da avaliação.

O ITC escolhe a disciplina mais restrita pela folga de períodos, grau de conflito
e prioridade, e considera todas as salas livres, inclusive pequenas. A RCL contém
as inserções de menor delta UD2. A UFES prioriza fixas e aulas com menor domínio
disponível; sua RCL usa o avaliador incremental canônico, incluindo as seis softs.
Não há ejeções, reinícios ou reparos ocultos. Se uma aula não couber, fica faltante.
O mesmo cromossomo, instância, configuração e referência produz a mesma solução
quando a decodificação termina; avaliação interrompida não recebe fitness.

A classificação é lexicográfica: `(não factível, outras violações hard, faltantes, FO)`.
A FO continua sendo a soma oficial de softs; não recebe uma penalidade artificial
por aulas faltantes. Nos decodificadores atuais, outras violações devem ser zero.
Toda avaliação concluída passa pelo verificador completo independente. A melhor
factível é mantida à parte e validada novamente antes de publicar. Sem factível,
o registro contém `depois: null`, métricas e estado `sem_solucao_admissivel`.

Com população `p`, são preservadas `max(1, floor(p × fração_elite))` elites;
`floor(p × fração_mutantes)` indivíduos novos recebem chaves uniformes independentes.
Os demais são filhos de um pai elite e um não elite, escolhidos uniformemente.
Cada gene herda o alelo elite com probabilidade `rho > 0,5`. Elites não são
reavaliadas. Inicialmente são avaliados `p` indivíduos; cada geração completa
avalia `p − elites` indivíduos. Uma geração parcial pode melhorar a incumbente,
mas não é contada como geração concluída.

Configurações independentes: `config/ufes/brkga.toml` e
`config/itc2007/cb_ctt/brkga.toml`. Valores iniciais: população 30, 30 gerações,
elite 0,2, mutantes 0,1 e rho 0,7. Não são valores sintonizados.

## Execução

PowerShell, na raiz, Python 3.11.9:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m timetable.cli --problema itc --metodo brkga `
    data/instances/itc2007/cb_ctt/comp01.ctt --seed 7 --populacao 12 --geracoes 5
```

ITC não requer inicial ALNS. A geração da população faz parte do próprio BRKGA.
Na UFES com aulas fixas, preparar explicitamente uma referência compatível:

```powershell
.\.venv\Scripts\python.exe -m timetable.cli data/instances/ufes/toy_UFES.ctt `
    --etapa construir --seed 42
if ($LASTEXITCODE -ne 0) { throw "Falha na referência UFES." }
.\.venv\Scripts\python.exe -m timetable.cli --problema ufes --metodo brkga `
    data/instances/ufes/toy_UFES.ctt --seed 7 --populacao 12 --geracoes 5 `
    --referencia-fixas outputs/ufes/iniciais/testes/sanidade/atual/iniciais/toy_UFES/melhor.json `
    --seed-referencia 42 --excel
```

A referência é validada integralmente, mantida sem alteração e identificada por
caminho, hash, instância, modelo, pesos e semente. Período e professor das fixas
continuam os da referência; sala explícita permanece obrigatória. Sala não explícita
pode mudar dentro do domínio admissível. Não se converte a grade de referência em
indivíduo nem se exige uma mesma população inicial para comparar com o ALNS.

Na UFES, `--excel` salva `BRKGA_<instancia>.xlsx` na pasta `excel/` do teste ou da campanha,
com uma única grade: a melhor solução final completamente factível do BRKGA. A opção
`--dir-excel PASTA` grava esse arquivo em outra pasta; use uma das duas opções por vez.
Se nenhuma solução factível for encontrada, o registro é preservado e nenhum Excel é
gerado. A exportação Excel não se aplica ao ITC. O arquivo usa o mesmo layout UFES
do ALNS e é revalidado antes de ser escrito.
Os próximos Excel ALNS e CPLEX usam `ALNS_<instancia>.xlsx` e
`CPLEX_<instancia>.xlsx`; os arquivos históricos não são renomeados.

`--criterio-parada tempo --tempo-max-s 60` executa até o limite de tempo,
independentemente de `--geracoes`. Esse orçamento inclui criação/avaliação da
população e validações; a preparação de domínios é medida separadamente.
O limite é cooperativo, portanto a validação em andamento pode gerar pequeno excedente.
A pré-validação feita pela CLI também tem tempo próprio e entra no total registrado.
Com critério `geracoes`, o tempo é teto de segurança: atingir o teto antes das gerações
solicitadas registra orçamento incompleto, conserva a melhor factível e retorna falha.
Ctrl+C também conserva a melhor factível já validada. Seeds fixas reproduzem a
evolução com orçamento de gerações concluído; parada por tempo não garante trajetória igual.

## Armazenamento e comparação

Testes usam `outputs/<ufes|itc>/brkga/testes/sanidade/atual/`. `--preservar NOME`
exige revisão commitada, declara a tarefa e executa o cache isolado, reutilizando
as políticas do catálogo. Nenhum commit é criado implicitamente.
Campanhas preservadas BRKGA usam `finalidade=piloto` por padrão e ficam em
`outputs/<ufes|itc>/brkga/completas/pilotos/NOME/` quando concluídas.
`--finalidade avaliacao_final` é uma escolha explícita para um protocolo final
definido após a sintonia. `completas` significa orçamento cumprido, não factibilidade.
São guardados manifesto, metadados de estado e uma `resultados/colecao.sqlite3`:
configurações compartilhadas, resultados, componentes da FO e uma grade mínima
por execução factível. Não há fontes, ZIP, população salva ou JSON por indivíduo.
`--perfil-saida diagnostico` acrescenta trajetória por geração e melhor cromossomo.
O perfil compacto guarda métricas de diversidade e melhorias, sem trajetória completa.

`listar_registros` e `ler_registro` atendem ambos os métodos. A consulta existente
`scripts/analises/consultar_resultado.py` lista e reavalia registros BRKGA, e
`--exportar-itc CAMINHO` exporta a grade oficial sob demanda. O exportador Excel UFES
também aceita registros BRKGA. Figuras, planilhas e populações não são geradas por padrão.
Gerações, avaliações iniciadas/concluídas e tempos têm campos próprios; não são
renomeados para iterações ALNS. Grades de indivíduos incompletos nunca são publicadas.

`scripts/experimentos/brkga_piloto.py` compara os fluxos na Toy congelada UFES e
comp01/02 do treino, sementes 7/11/19, com iniciais ALNS previamente salvas.
Ele usa orçamentos próprios e registra essa diferença: 740 iterações UFES,
60 iterações ITC e BRKGA com população 12 e 5 gerações (62 avaliações).
É um piloto de integração, sem equivalência de tempo e sem conclusão de superioridade.
Não cria iniciais implicitamente nem seleciona parâmetros no conjunto final.

Para a comparação científica posterior: congelar código e protocolos; usar várias
sementes, mesmo ambiente e limite de tempo; contabilizar preparação e custo de gerar
iniciais/população, além de relatar o tempo de busca; comparar factibilidade, FO por
componente, distribuição dos resultados e curvas de melhoria. Investigar a codificação
e sua diversidade antes de adicionar hibridização. No ITC, manter comp01–07 para treino,
comp08–14 para validação e comp15–21 exclusivamente para avaliação final.
Uma eventual busca local será outra variante, com seu custo contabilizado.

Os testes em `tests/solver/test_brkga.py` e `tests/experiments/test_execucao_brkga.py`
verificam evolução clássica, determinismo, diversidade, factibilidade, fixações,
orçamentos, coleção, revisão isolada e exportações. As oito parcelas hard/soft
de soluções decodificadas nas 21 entradas ITC são comparadas ao validador oficial;
essa verificação de correção não escolhe parâmetros pela qualidade do conjunto final.
