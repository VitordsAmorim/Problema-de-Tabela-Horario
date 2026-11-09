# Contexto do notebook BRKGA Toy UFES

Este arquivo reúne as observações de ambiente, execução e manutenção do
[notebook](brkga_toy_passo_a_passo.ipynb). As explicações de estudo ficam no notebook,
em primeira pessoa, com exemplos e prints. Esta memória não substitui os guias do projeto.

## Finalidade e limites

O notebook é um exercício didático, não uma campanha ou comparação experimental.
Usa somente a Toy UFES, sem executar ALNS ou utilizar instâncias reservadas.
Não altera o código dos algoritmos, os pesos, as entradas nem as iniciais de produção.
Os tempos impressos correspondem à busca observada e não fundamentam comparações
de desempenho. Os parâmetros do exemplo não são parâmetros sintonizados.

A referência de fixações é preparada explicitamente com apenas
`guloso_restricao_mrv_lcv`, semente 42. É salva com manifesto em um diretório temporário,
recarregada pelo validador do projeto e mantida em memória após a remoção do temporário.
Essa preparação não seleciona o melhor entre os quatro construtivos da CLI.
A referência não é convertida em cromossomo nem adicionada à população.

A Toy corrente difere da Toy congelada das regressões. Não comparar diretamente o custo
dessa referência com o controle ALNS, nem editar iniciais antigas para aceitar diferenças.
As grades e populações didáticas ficam em memória; os prints ficam salvos no notebook.

## Ambiente e kernel

O interpretador é Python **3.11.9**, na `.venv` da raiz deste projeto.
O kernel registrado é **BRKGA Toy — Python 3.11.9 (.venv)**,
com nome interno `ufes-brkga-toy`.

No VS Code: seletor de kernel → selecionar outro kernel → kernels Jupyter → kernel nomeado.
Também é possível selecionar diretamente `.venv/Scripts/python.exe` deste projeto.
O nome genérico `.venv (3.11.9)` pode identificar outro ambiente: conferir o caminho completo.
A `.venv` do projeto `wave` é diferente e não atende à checagem do notebook.

Para preparar o kernel em outra máquina, executar na raiz, fora de campanhas em execução:

```powershell
.\.venv\Scripts\python.exe -m pip install -c requirements-lock.txt ipykernel
.\.venv\Scripts\python.exe -m ipykernel install --user --name ufes-brkga-toy `
    --display-name "BRKGA Toy — Python 3.11.9 (.venv)" `
    --env PYTHONHASHSEED 0 --env PYTHONUTF8 1
```

O registro do kernel aponta para a `.venv` existente; não cria outro ambiente virtual.
`ipykernel` é suporte de interface, instalado respeitando as restrições do lock.
O kernel nomeado inicia com `PYTHONHASHSEED=0` e `PYTHONUTF8=1`.
Ao usar o interpretador diretamente, configurar essas variáveis antes de iniciar o kernel.
Definir `PYTHONHASHSEED` dentro de uma célula não reinicializa o hash do processo.

Alternativa sem Jupyter, executada na raiz:

```powershell
.\.venv\Scripts\python.exe notebooks/brkga_toy/executar_sem_jupyter.py
```

O [auxiliar](executar_sem_jupyter.py) executa as células, imprime o progresso e atualiza
as saídas no notebook. Ele configura as variáveis de ambiente ao relançar o processo,
quando necessário. Não exige pacotes adicionais de Jupyter.

## Estado e sequência das células

Executar de cima para baixo. A preparação do ambiente e os imports do projeto ficam
em células separadas para manter os imports no início de cada célula e evitar Ruff E402.
Cada célula de código contém prints dos resultados. O notebook não exibe listagens
do código-fonte das funções; os links para consulta ficam ao final deste arquivo.

O decoder didático modifica uma grade parcial. Ao alterar uma célula anterior, reiniciar
o kernel e executar novamente desde o início. A célula 6.6 é uma exceção intencional:
pode ser repetida para avançar uma aula por vez. A seção 6.8 depende das seções 1 a 6.7;
as análises de cruzamento dependem do primeiro filho da seção 11; a evolução depende
da execução oficial da seção 13.

Os exemplos numéricos dos textos correspondem à configuração padrão: população 10,
três gerações, elite 0,2, mutantes 0,1, probabilidade elite 0,7, semente BRKGA 7,
lista restrita de tamanho 3 e sem limite de tempo. Mudanças nesses parâmetros podem
mudar os números; as células calculam as tabelas a partir dos resultados da execução.

## Modelo e interpretação

O encoder é o esquema de representação: dois genes por aula, em blocos separados.
Não há uma função inversa que converta uma grade em um cromossomo único.
As aulas são ordenadas textualmente por identificador.
O decoder usa as funções canônicas de restrições e avaliação, sem sorteios internos.

Na UFES, capacidade é restrição obrigatória; `min_dias_trabalho` é metadado.
Os vínculos optativos também participam dos conflitos simultâneos.
Os pesos operacionais vêm de
[config/ufes/pesos_soft.toml](../../config/ufes/pesos_soft.toml).
O custo retornado por `objetivo_insercao` é o total da solução parcial após inserir,
embora a implementação use deltas internamente. Faltantes são registrados separadamente.

A referência preserva o professor das aulas fixas; seus horários são determinados
pelas fixações da instância. Sala explícita também é obrigatória. Sem sala explícita,
o recurso pode variar entre os candidatos admissíveis. Somente grades completas,
aprovadas pelo avaliador completo, são tratadas como soluções finais factíveis.

## Conferências e manutenção

O notebook verifica a construção por etapas contra o decoder real e compara todos os
cromossomos e resultados da primeira geração manual com o início da busca oficial.
A visualização dos sorteios do cruzamento usa uma cópia do estado do gerador.
As inspeções adicionais não alteram a sequência de sorteios nem a população do motor.

A inspeção das listas do cruzamento recupera a grade parcial pela ordem de inserção
de `solucao.alocacoes`. Isso depende do decoder atual manter essa ordem e não realocar
aulas. Se esse comportamento mudar, revisar a inspeção. Ela recalcula os custos com
as funções canônicas e confere a escolha observada.

A recuperação das populações usa o fluxo de avaliações da busca por gerações completa:
população inicial, depois mutantes e filhos em cada geração. Não é um leitor genérico
de campanhas interrompidas. Os identificadores I01, I02 etc. identificam avaliações
novas, e as elites copiadas preservam o identificador. As contagens, a diversidade e
os eventos de melhoria são conferidos com a trajetória e o histórico oficiais.

O motor guarda uma cópia da melhor factível e a substitui apenas por melhora estrita.
Empates na população são resolvidos pelos cromossomos; não implicam troca da cópia
guardada. O notebook distingue identidade do indivíduo, cromossomo e grade.

O hash da referência temporária inclui sua data de criação e pode mudar entre execuções.
O commit registrado, sozinho, não comprova fontes limpas; o checkout pode ter alterações.
Os hashes impressos identificam os dados e as fontes usados naquela execução.

Ao alterar o código das células, executar o notebook inteiro no kernel da `.venv`, conferir
as asserções e manter o Ruff aprovado. Em uma revisão só de Markdown, conferir que as
células de código e suas saídas permaneceram idênticas; não é necessário repetir a busca.
Preservar edições do usuário e reler o arquivo antes de gravar.

## Fontes do projeto

- [Guia BRKGA e MILP](../../docs/BRKGA_E_CPLEX.md)
- [Modelo UFES](../../docs/MODELO_E_ALGORITMO.md)
- [Execução no Windows](../../docs/EXECUCAO_WINDOWS.md)
- [Decoder UFES](../../timetable/solver/brkga/ufes.py)
- [Motor BRKGA](../../timetable/solver/brkga/motor.py)
- [Contexto de entrada](../../timetable/problems/ufes/contexto.py)
