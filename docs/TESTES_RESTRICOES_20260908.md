> Registro da auditoria anterior às correções. Os dois defeitos abaixo foram corrigidos
> sem relaxar seus contratos; a suíte final teve 234 aprovados e 1 xfail.
> Evidências atuais: [ATUALIZACAO_20260908.md](ATUALIZACAO_20260908.md).

# Testes de contratos das restrições — 08/09/2026

Foram adicionados 125 casos parametrizados em
`tests/test_restricoes_contratos.py`, sem alteração dos algoritmos, configuração
de produção ou expectativas dos testes existentes. As instâncias sintéticas
têm até quatro aulas, com posições explícitas e sem sorteios.

## Cobertura

| Grupo | Casos e verificações |
| --- | --- |
| Professor | Sem conflito, exatamente um conflito, dias distintos, elegibilidade e professores alternativos |
| Currículo | Sem conflito e conflito único, incluindo vínculo optativo; regressão de vínculo repetido |
| Recurso | Ocupação exclusiva, conflito único e regressão de código compartilhado entre sala/laboratório |
| Disciplina | Conflito entre aulas da mesma disciplina com professores diferentes |
| Tipo/capacidade | Compatibilidade, incompatibilidade única, demanda abaixo/igual/acima da capacidade |
| Indisponibilidade | Candidato permitido/proibido e impossibilidade de domínio para fixa indisponível |
| Aulas fixas | Período fixo, sala fixa e liberdade de sala quando só o período é fixado |
| Turnos | União dos turnos obrigatórios, limites inclusivos e intervalo entre turnos proibido |
| Horizonte/completude | Primeiro/último período válido, limites externos, uma aula faltante e duplicação proibida |
| Estabilidade de sala | Zero, uma e duas unidades de penalidade |
| Estabilidade de horário | Repetição entre dias, uma unidade de penalidade e empate de frequência modal |
| Janelas v3 | Aula única isenta, adjacência, exatamente uma isolada, duas isoladas e blocos separados |
| Compactação | Bloco adjacente, aula isolada, início/fim do dia e ausência de adjacência entre dias |
| Optativas por turno | Limites do turno, uma ocorrência, contagem por currículo e isenção quando obrigatória em outro currículo |
| Sobrecarga | Dupla jornada, transição entre dias, ausência de fechamento semanal e turno único |
| Movimentos | Relocate permitido/proibido; swap válido/inválido, ambas as ordens, rollback e preservação dos índices |
| Delta/FO | Deltas positivos e negativos, repetição da sondagem sem efeitos residuais e seis componentes com pesos distintos |

Os testes de restrições duras comparam o número esperado de violações (zero ou
um) da checagem incremental com a avaliação completa de todas as aulas. Os
índices auxiliares são apagados antes da checagem completa para verificar sua
independência. Completude é testada separadamente: durante a inserção, as aulas
pendentes não representam um conflito local da candidata.

## Limites da interface existente

A produção não expõe uma função `tentar_relocate`. O teste remove uma aula,
chama a geração real de candidatos do ALNS e verifica que o destino inválido
é excluído. Em seguida, restaura a origem e compara todos os índices. Não foi
criado um operador novo para os testes.

O swap completo troca dois pares período/recurso e mantém os professores.
São testadas rejeições por capacidade, tipo, indisponibilidade, fixação, turno,
professor e currículo, inclusive quando a falha ocorre no segundo lado da
troca. Também há casos de mesma aula e aula ausente.

As funções suaves não possuem um avaliador incremental especializado. O ALNS
calcula `_custo_insercao_alns` inserindo temporariamente, reavaliando a FO e
desfazendo a inserção. Os testes verificam esse delta contra valores manuais
e a avaliação completa, além de validar a restauração do estado. Isso não
constitui uma medição de desempenho incremental.

No exemplo com seis componentes ativos, os pesos são 2, 3, 5, 7, 11 e 13.
As penalidades finais são 1, 2, 3, 3, 2 e 1, respectivamente. A FO esperada é
79; antes da última inserção, 40; o delta esperado é 39. Os três valores são
constantes do teste, não resultados calculados pelo código sob teste.

## Execução e resultado

Na raiz do projeto, com o Python 3.11.9 da `.venv`:

```powershell
$env:PYTHONHASHSEED = "0"
$env:PYTHONIOENCODING = "utf-8"
.\.venv\Scripts\python.exe -m pytest -q --tb=short --junitxml=outputs/testes_restricoes_20260908/junit.xml
```

Resultado da suíte completa: **205 passed, 2 failed, 1 xfailed em 20,26 s**.
Dos casos novos, **123 passaram e 2 falharam**.

Os dois testes novos com falha são regressões da auditoria:

1. `test_parser_nao_admite_entrada_que_cria_falso_conflito[vinculo_repetido]`:
   o parser aceita uma disciplina obrigatória e optativa no mesmo currículo;
   a validação acusa conflito curricular da aula consigo mesma.
2. `test_parser_nao_admite_entrada_que_cria_falso_conflito[identidade_recurso]`:
   o parser aceita sala e laboratório de mesmo código; a validação confunde
   as identidades e acusa ocupação dupla.

O contrato desses testes aceita rejeição explícita da entrada ambígua; caso ela
seja aceita, exige uma interpretação sem falso conflito. Nenhum dos dois foi
marcado como `xfail`, ignorado ou modificado para aceitar o defeito. Por isso
o comando termina com código de saída 1 até a correção do código de produção.

A marca `xfail` restante já existia para `VIX_20262.txt`, sem recursos cadastrados.
Ela foi preservada.

Registros completos:

- `outputs/testes_restricoes_20260908/pytest.log`
- `outputs/testes_restricoes_20260908/junit.xml`

Para executar somente os casos novos:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_restricoes_contratos.py -q --tb=short
```
